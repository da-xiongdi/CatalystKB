"""Deterministic dispatch for frozen screening batches.

An adapter supplies batch execution and verified read-only replay. The adapter
and its batch stores own provider authorization, attempt limits, and receipts.
"""

import argparse
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sqlite3
from threading import Event, Lock
import time

from catalystkb.literature import _json
from catalystkb.screening_run import _writer_lock


_APPLICATION_ID = 0x434B4244
_LIMITS = {"service_limit", "budget_exhausted"}


def _is_sha256(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


@dataclass(frozen=True)
class BatchResult:
    status: str
    run_id: str
    database_sha256: str
    limit_event_sha256: str | None = None

    def __post_init__(self):
        if (self.status not in {"complete", *_LIMITS} or not _is_sha256(self.run_id)
                or not _is_sha256(self.database_sha256)):
            raise ValueError("invalid batch result")
        if self.status in _LIMITS and not _is_sha256(self.limit_event_sha256):
            raise ValueError("limit result requires a durable event SHA-256")
        if self.status == "complete" and self.limit_event_sha256 is not None:
            raise ValueError("completion cannot declare a limit event")


@dataclass(frozen=True)
class BatchInspection:
    run_id: str
    result: BatchResult | None = None
    limit_events: frozenset[str] = frozenset()

    def __post_init__(self):
        if not _is_sha256(self.run_id) or any(not _is_sha256(value) for value in self.limit_events):
            raise ValueError("invalid inspected batch identity or limit history")
        if self.result is not None and (self.result.run_id != self.run_id
                or (self.result.status in _LIMITS and self.result.limit_event_sha256 not in self.limit_events)):
            raise ValueError("batch result differs from inspected run or limit history")


def _bind(db, plan_sha256, batches):
    binding = _json({"plan_sha256": plan_sha256, "batches": batches})
    app = db.execute("PRAGMA application_id").fetchone()[0]
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if (app, version) == (_APPLICATION_ID, 1):
        if db.execute("SELECT binding FROM dispatch_plan").fetchall() != [(binding,)]:
            raise ValueError("dispatch journal belongs to a different frozen plan or batch list")
        return
    objects = db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
    if app or version or objects:
        raise ValueError("not a supported screening dispatch journal")
    with db:
        db.execute("BEGIN")
        db.execute("CREATE TABLE dispatch_plan (binding TEXT NOT NULL)")
        db.execute("""CREATE TABLE dispatch_event (
            seq INTEGER PRIMARY KEY, time REAL NOT NULL, batch TEXT,
            status TEXT NOT NULL, run_id TEXT, database_sha256 TEXT,
            limit_event_sha256 TEXT, detail TEXT
        )""")
        db.execute("INSERT INTO dispatch_plan VALUES (?)", (binding,))
        db.execute(f"PRAGMA application_id = {_APPLICATION_ID}")
        db.execute("PRAGMA user_version = 1")


def _record(db, status, batch=None, result=None, detail=None):
    with db:
        db.execute("INSERT INTO dispatch_event(time,batch,status,run_id,database_sha256,limit_event_sha256,detail) "
                   "VALUES (?,?,?,?,?,?,?)",
                   (time.time(), batch, status, result.run_id if result else None,
                    result.database_sha256 if result else None, result.limit_event_sha256 if result else None, detail))


def _pause_reason(db):
    latest = db.execute("SELECT status FROM dispatch_event "
                        "WHERE status IN ('service_limit','budget_exhausted','local_error','resumed') "
                        "ORDER BY seq DESC LIMIT 1").fetchone()
    return latest[0] if latest and latest[0] != "resumed" else None


def dispatch_progress(journal_path):
    """Read a consistent dispatch snapshot without acquiring the writer lock."""
    uri = Path(journal_path).resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("BEGIN")
        if (db.execute("PRAGMA application_id").fetchone()[0] != _APPLICATION_ID
                or db.execute("PRAGMA user_version").fetchone()[0] != 1):
            raise ValueError("not a supported screening dispatch journal")
        plan = json.loads(db.execute("SELECT binding FROM dispatch_plan").fetchone()[0])
        latest = dict(db.execute(
            "SELECT batch,status FROM dispatch_event WHERE batch IS NOT NULL ORDER BY seq"
        ))
        counts = Counter(latest.get(batch, "queued") for batch in plan["batches"])
        remaining = len(plan["batches"]) - counts["complete"]
        return {"plan_sha256": plan["plan_sha256"], "counts": dict(counts),
                "total_batches": len(plan["batches"]), "remaining_batches": remaining,
                "pause_reason": _pause_reason(db) if remaining else None}


def _inspect(inspect_batch, batch, known_limits):
    inspected = inspect_batch(batch)
    if inspected is not None and not isinstance(inspected, BatchInspection):
        raise ValueError("inspection must return a verified batch inspection or None")
    if known_limits and (inspected is None or set(known_limits.values()) != {inspected.run_id}
                         or not known_limits.keys() <= inspected.limit_events):
        raise ValueError(f"previous limit checkpoint is missing or differs: {batch}")
    return inspected.result if inspected is not None else None


def _pending(db, batches, inspect_batch):
    sealed, limits = {}, {}
    for batch, status, run_id, digest, event_sha256 in db.execute(
        "SELECT batch,status,run_id,database_sha256,limit_event_sha256 FROM dispatch_event "
        "WHERE status IN ('complete','service_limit','budget_exhausted')"
    ):
        result = BatchResult(status, run_id, digest, event_sha256)
        if batch not in batches or batch in sealed:
            raise ValueError("dispatch journal contains an unknown or already completed batch")
        if status == "complete":
            sealed[batch] = result
        else:
            limits.setdefault(batch, {})[event_sha256] = run_id
    pending = []
    for batch in batches:
        known_limits = limits.get(batch, {})
        result = _inspect(inspect_batch, batch, known_limits)
        if batch in sealed and result != sealed[batch]:
            raise ValueError(f"previously completed batch is missing or differs: {batch}")
        if result is None or result.status in _LIMITS:
            pending.append(batch)
        if result is not None and batch not in sealed and result.limit_event_sha256 not in known_limits:
            # The batch can commit a completion or limit before dispatch records it.
            _record(db, result.status, batch, result, detail="recovered_by_inspection")
            if result.status in _LIMITS:
                limits.setdefault(batch, {})[result.limit_event_sha256] = result.run_id
    return pending, limits


def _execute(db, pending, workers, run_batch, inspect_batch, limits):
    stop, admission = Event(), Lock()
    queue = iter(pending)
    active = {}

    def run(batch):
        try:
            result = run_batch(batch)
            if not isinstance(result, BatchResult):
                raise ValueError("batch adapter must return BatchResult")
            if result.status in _LIMITS:
                with admission:
                    stop.set()
            if _inspect(inspect_batch, batch, limits.get(batch, {})) != result:
                raise ValueError("batch result must match read-only inspection")
        except Exception as exc:
            with admission:
                stop.set()
            return None, type(exc).__name__
        return result, None

    with ThreadPoolExecutor(max_workers=min(workers, len(pending))) as pool:
        def submit():
            with admission:
                batch = None if stop.is_set() else next(queue, None)
                if batch is not None:
                    _record(db, "submitted", batch)
                    active[pool.submit(run, batch)] = batch

        for _ in range(min(workers, len(pending))):
            submit()
        while active:
            done, _ = wait(active, return_when=FIRST_COMPLETED)
            for future in done:
                batch = active.pop(future)
                result, error = future.result()
                _record(db, result.status if result else "local_error", batch, result, error)
            for _ in done:
                submit()
    return stop.is_set()


def dispatch_batches(journal_path, *, plan_sha256, batches, workers, run_batch,
                     inspect_batch, resume_evidence=None):
    """Execute bounded, independently stored batches under a single dispatcher.

    The adapter verifies the plan and batch membership before invoking this
    function. `inspect_batch` is read-only and returns the existing run and its
    durable limit event identities, or None if there is no existing run. Each
    event digest must be stable across legitimate continuation of the batch.
    `run_batch` resumes the original batch and its persisted attempt counts.
    On a limit or local error, the caller verifies the recovery condition and
    supplies its evidence before new submissions.
    """
    batches = tuple(batches)
    if (not _is_sha256(plan_sha256) or not batches
            or any(not isinstance(batch, str) or not batch.strip() for batch in batches)
            or len(set(batches)) != len(batches)):
        raise ValueError("a frozen plan SHA-256 and unique batch names are required")
    if type(workers) is not int or workers < 1:
        raise ValueError("worker limit must be a positive integer")
    if resume_evidence is not None and (not isinstance(resume_evidence, str) or not resume_evidence.strip()):
        raise ValueError("resume evidence must be a nonempty reference")
    path = Path(journal_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _writer_lock(path), closing(sqlite3.connect(path)) as db:
        _bind(db, plan_sha256, batches)
        pending, limits = _pending(db, batches, inspect_batch)
        if not pending:
            return {"status": "complete", "total_batches": len(batches), "remaining_batches": 0}
        if _pause_reason(db):
            if resume_evidence is None:
                return {"status": "paused", "total_batches": len(batches), "remaining_batches": len(pending)}
            _record(db, "resumed", detail=resume_evidence)
        paused = _execute(db, pending, workers, run_batch, inspect_batch, limits)
        remaining = len(batches) - db.execute(
            "SELECT COUNT(*) FROM dispatch_event WHERE status='complete'"
        ).fetchone()[0]
        return {"status": "paused" if paused else "complete", "total_batches": len(batches),
                "remaining_batches": remaining}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Show progress from a screening dispatch journal.")
    parser.add_argument("journal", type=Path)
    print(_json(dispatch_progress(parser.parse_args().journal)))
