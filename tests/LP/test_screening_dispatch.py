from contextlib import closing
from hashlib import sha256
import json
import sqlite3
import subprocess
import sys
from threading import Barrier, Event
from types import SimpleNamespace

import pytest

from catalystkb import lp04_predict_v3_1 as prediction, lp04_screening_v3_1 as policy
from catalystkb.screening_dispatch import BatchInspection, BatchResult, dispatch_batches
from test_lp04_predict_v2 import manifest_args
from test_lp04_screening_v3 import frozen, judgment
from test_screening import intake


def digest(value):
    return sha256(value).hexdigest()


def result(batch, status="complete"):
    event = digest(f"{batch}:limit".encode()) if status != "complete" else None
    return BatchResult(status, digest(batch.encode()), digest(f"{batch}:{status}".encode()), event)


def store(stored, batch, receipt):
    history = set(stored[batch].limit_events) if batch in stored else set()
    if receipt.limit_event_sha256 is not None:
        history.add(receipt.limit_event_sha256)
    stored[batch] = BatchInspection(receipt.run_id, receipt, frozenset(history))
    return receipt


def statuses(journal):
    with closing(sqlite3.connect(journal)) as db:
        return db.execute("SELECT batch,status FROM dispatch_event ORDER BY seq").fetchall()


def test_limit_stops_submissions_and_drains_active_batches(tmp_path):
    journal = tmp_path / "dispatch.sqlite3"
    both_started = Barrier(2, timeout=10)
    limit_seen = Event()
    stored, runs = {}, []

    def inspect(batch):
        checkpoint = stored.get(batch)
        if checkpoint and checkpoint.result.status == "service_limit":
            limit_seen.set()
        return checkpoint

    def run(batch):
        runs.append(batch)
        if batch in ("a", "b") and runs.count(batch) == 1:
            both_started.wait()
            if batch == "a":
                return store(stored, batch, result(batch, "service_limit"))
            assert limit_seen.wait(10)
        return store(stored, batch, result(batch))

    options = dict(plan_sha256=digest(b"plan"), batches=("a", "b", "c", "d"), workers=2,
                   run_batch=run, inspect_batch=inspect)
    first = dispatch_batches(journal, **options)
    assert first == {"status": "paused", "total_batches": 4, "remaining_batches": 3}
    assert sorted(runs) == ["a", "b"]
    assert ("a", "service_limit") in statuses(journal) and ("b", "complete") in statuses(journal)
    original = journal.read_bytes()
    progress = json.loads(subprocess.check_output(
        [sys.executable, "-m", "catalystkb.screening_dispatch", str(journal)], text=True
    ))
    assert progress["counts"] == {"complete": 1, "queued": 2, "service_limit": 1}
    assert progress["pause_reason"] == "service_limit" and progress["remaining_batches"] == 3
    assert journal.read_bytes() == original
    assert dispatch_batches(journal, **options) == first
    assert sorted(runs) == ["a", "b"]

    complete = dispatch_batches(journal, **options, resume_evidence="synthetic quota reset")
    assert complete["status"] == "complete" and complete["remaining_batches"] == 0
    assert sorted(runs) == ["a", "a", "b", "c", "d"]
    assert dispatch_batches(journal, **options) == complete
    assert len(runs) == 5


@pytest.mark.parametrize("checkpoint_status", ["complete", "service_limit", "budget_exhausted"])
def test_recovers_batch_receipt_missing_from_dispatch_journal(tmp_path, checkpoint_status):
    journal = tmp_path / "dispatch.sqlite3"
    stored = {}

    def interrupted(batch):
        store(stored, batch, result(batch, checkpoint_status))
        raise RuntimeError("crash after batch checkpoint before dispatch receipt")

    options = dict(plan_sha256=digest(b"plan"), batches=("a",), workers=1, inspect_batch=stored.get)
    assert dispatch_batches(journal, **options, run_batch=interrupted)["status"] == "paused"

    def unexpected(batch):
        pytest.fail(f"unexpected new submission: {batch}")

    recovered = dispatch_batches(journal, **options, run_batch=unexpected)
    assert recovered["status"] == ("complete" if checkpoint_status == "complete" else "paused")
    assert statuses(journal)[-1] == ("a", checkpoint_status)
    if checkpoint_status != "complete":
        def resumed(batch):
            return store(stored, batch, result(batch))

        assert dispatch_batches(journal, **options, run_batch=resumed,
                                resume_evidence="synthetic verified capacity")["status"] == "complete"


def test_rejects_changed_plan_and_changed_completed_seal(tmp_path):
    journal = tmp_path / "dispatch.sqlite3"
    stored = {}
    receipt = store(stored, "a", result("a"))

    def unexpected(batch):
        pytest.fail(f"unexpected new submission: {batch}")

    options = dict(plan_sha256=digest(b"plan"), batches=("a",), workers=1, run_batch=unexpected,
                   inspect_batch=stored.get)
    assert dispatch_batches(journal, **options)["status"] == "complete"
    with pytest.raises(ValueError, match="different frozen plan"):
        dispatch_batches(journal, **(options | {"plan_sha256": digest(b"other")}))
    store(stored, "a", BatchResult("complete", receipt.run_id, digest(b"changed database")))
    with pytest.raises(ValueError, match="missing or differs"):
        dispatch_batches(journal, **options)


def test_limit_resume_rejects_missing_rollback_and_replaced_batch(tmp_path):
    journal = tmp_path / "dispatch.sqlite3"
    receipt = result("a", "service_limit")
    stored = {}
    calls = []

    def run(batch):
        calls.append(batch)
        return store(stored, batch, receipt if len(calls) == 1 else result(batch))

    options = dict(plan_sha256=digest(b"plan"), batches=("a",), workers=1, run_batch=run,
                   inspect_batch=stored.get)
    assert dispatch_batches(journal, **options)["status"] == "paused"
    for after_failure in (None, BatchInspection(receipt.run_id), BatchInspection(
        digest(b"other run"), limit_events=frozenset({receipt.limit_event_sha256})
    )):
        stored["a"] = after_failure
        with pytest.raises(ValueError, match="previous limit checkpoint is missing or differs"):
            dispatch_batches(journal, **options, resume_evidence="simulated reset")
    assert calls == ["a"]
    # A legitimate continuation changes the database bytes but retains the limit event.
    stored["a"] = BatchInspection(receipt.run_id, limit_events=frozenset({receipt.limit_event_sha256}))
    assert dispatch_batches(journal, **options, resume_evidence="simulated reset")["status"] == "complete"
    assert calls == ["a", "a"]


def test_local_error_pauses_fresh_submissions_on_restart(tmp_path):
    journal = tmp_path / "dispatch.sqlite3"
    stored, calls = {}, []

    def run(batch):
        calls.append(batch)
        if len(calls) == 1:
            raise OSError("fixture error")
        return store(stored, batch, result(batch))

    options = dict(plan_sha256=digest(b"plan"), batches=("a", "b"), workers=1, run_batch=run,
                   inspect_batch=stored.get)
    assert dispatch_batches(journal, **options)["status"] == "paused"
    assert dispatch_batches(journal, **options)["status"] == "paused"
    assert calls == ["a"]
    assert dispatch_batches(journal, **options, resume_evidence="fixture repaired")["status"] == "complete"
    assert calls == ["a", "a", "b"]


def test_refuses_unrelated_database(tmp_path):
    path = tmp_path / "registry.sqlite3"
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE registry (id TEXT)")
    original = path.read_bytes()
    with pytest.raises(ValueError, match="not a supported"):
        dispatch_batches(path, plan_sha256=digest(b"plan"), batches=("a",), workers=1,
                         inspect_batch=lambda _: None, run_batch=result)
    assert path.read_bytes() == original


def test_v31_synthetic_runner_keeps_attempt_count_on_resume(intake, tmp_path):
    inputs = [frozen(*intake)]
    frame = json.loads(manifest_args(inputs)["manifest_bytes"])
    frame.update(screening_protocol=policy.VERSION, screening_protocol_sha256=digest(policy.PROTOCOL.read_bytes()))
    manifest = json.dumps(frame).encode()
    binary = tmp_path / "synthetic-codex.exe"
    binary.write_bytes(b"synthetic binary")
    path = tmp_path / "batch.sqlite3"
    calls = []

    def invoke(command, **options):
        calls.append(command)
        if len(calls) == 1:
            events = [{"type": "turn.failed", "error": {"message": "usage limit"}}]
        else:
            raw = judgment(inputs[0].versions[0], [("relevant", "thermal", "present")])
            events = [
                {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(raw)}},
                {"type": "turn.completed", "usage": {"input_tokens": 12, "output_tokens": 5}},
            ]
        return SimpleNamespace(returncode=0, stdout="\n".join(map(json.dumps, events)).encode(), stderr=b"")

    def inspect(_):
        if not path.exists():
            return None
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            events = db.execute("SELECT kind,data FROM events ORDER BY seq").fetchall()
            (run_id,) = db.execute("SELECT id FROM run").fetchone()
        kind, data = events[-1]
        limits = frozenset(digest(event.encode()) for event_kind, event in events
                           if event_kind == "finished"
                           and json.loads(event)["outcome"].get("error") == "service_limit")
        if kind == "complete":
            receipt = BatchResult("complete", run_id, prediction.replay_batch(path, manifest)["database_sha256"])
            return BatchInspection(run_id, receipt, limits)
        if kind == "finished" and json.loads(data)["outcome"].get("error") == "service_limit":
            receipt = BatchResult("service_limit", run_id, digest(path.read_bytes()), digest(data.encode()))
            return BatchInspection(run_id, receipt, limits)
        return BatchInspection(run_id, limit_events=limits)

    def run(batch):
        prediction.run_batch(path, binary, inputs, manifest, invoke=invoke)
        return inspect(batch).result

    path = path.resolve()
    journal = tmp_path / "dispatch.sqlite3"
    options = dict(plan_sha256=digest(manifest), batches=("a",), workers=1, run_batch=run, inspect_batch=inspect)
    assert dispatch_batches(journal, **options)["status"] == "paused"
    assert dispatch_batches(journal, **options)["status"] == "paused"
    assert len(calls) == 1
    assert dispatch_batches(journal, **options, resume_evidence="synthetic quota reset")["status"] == "complete"
    assert len(calls) == 2
    replay = prediction.replay_batch(path, manifest)
    assert replay["counts"] == {"include": 1}
    assert replay["usage"]["started"] == 2 and replay["usage"]["failed_validation_or_execution"] == 1
    assert replay["usage"]["reported_usage"] == {"input_tokens": 12, "output_tokens": 5}
    assert dispatch_batches(journal, **options)["status"] == "complete"
    assert len(calls) == 2
