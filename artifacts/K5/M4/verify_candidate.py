"""Reproduce the isolated M4 admission, synthetic lifecycle and feedback exercise."""

import argparse
from collections import Counter
from contextlib import closing
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from time import monotonic

from catalystkb import release_candidate as candidate
from catalystkb import release_local as local
from catalystkb.contracts import Ref
from catalystkb.offline import decode, encoded, fingerprint

ROOT = Path(__file__).resolve().parents[3]
K0 = ROOT / "artifacts/K0/K0-03/preview-final/package"
K5 = ROOT / ".catalystkb/k5-01/releases" / candidate.BASE_ID
KEYS = ("record_type", "id", "revision_id")


def sha(path):
    return fingerprint(path.read_bytes())["sha256"]


def hashes(path):
    return {f.relative_to(path).as_posix(): sha(f) for f in path.rglob("*") if f.is_file()}


def ref(member):
    return {name: member[name] for name in KEYS}


def package_rows(package):
    return [decode(line) for path in sorted(package.glob("*.jsonl"))
            for line in path.read_bytes().splitlines()]


def snapshot(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        return (db.execute("SELECT * FROM release ORDER BY id").fetchall(),
                db.execute("SELECT * FROM member ORDER BY release_id, record_type, id, revision_id").fetchall())


def backup(source, target):
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as read, closing(sqlite3.connect(target)) as write:
        read.backup(write)


def synthetic_rows(original, value, claim):
    rows = []

    def add(kind, name, payload, *, current=False):
        stable = local.identity(kind, "m4-fixture:" + name)
        result = {"record_type": kind, "id": str(stable),
                  "revision_id": str(local.identity(str(stable), local.digest(payload)))}
        rows.append(result | {"member_role": "current" if current else "dependency_only", "payload": payload})
        return result

    source = add("Source", "source", {"family": "S01", "doi": candidate.FIXTURE_SOURCES["S01"],
                                     "license": "synthetic_fixture"})
    version = add("SourceVersion", "source", {"source_ref": source})
    asset = add("Asset", "fixture", {"source_version_ref": version, "sha256": sha(original),
                                    "access_mode": "authorized_resolver", "ir_run": "0" * 32})
    text = original.read_text(encoding="utf-8")
    for kind, key, literal, fields, paths in [
        ("ReportedMeasure", "S01-measure", f"reference={value}", {
            "metric": "CO2 conversion", "role": "measured", "window": "fixture",
            "quantity": {"raw_literal": value, "value": value, "raw_unit": "%"},
        }, ["/fields/quantity/raw_literal", "/fields/metric"]),
        ("ScopedClaim", "S01-claim", "claim=placeholder", {
            "subject": "synthetic catalyst", "claim": "placeholder", "attribution": "fixture",
        }, ["/fields/claim"]),
    ]:
        if kind == "ScopedClaim" and not claim:
            continue
        start = text.index(literal)
        span = [start, start + len(literal)]
        assert text[slice(*span)] == literal
        evidence = add("Evidence", key, {"asset_ref": asset, "locator_version": "k5-local-ir-anchor-0.1",
                                         "locator": {"page": 1, "block": "#/texts/0", "span": span}})
        payload = {"source_version_ref": version, "source_key": key, "evidence_refs": [evidence],
                   "fields": fields}
        target = add(kind, key, payload, current=True)
        for path in paths:
            add("FieldEvidence", key + path, {"target_ref": target, "evidence_ref": evidence, "field_path": path})
        runs = [add("Run", key + role, {"kind": role, "fingerprint": local.digest([role, target])})
                for role in ("source_review", "deterministic")]
        add("ReviewDecision", key, {"target_ref": target, "evidence_refs": [evidence], "runs": runs,
                                    "upstream_revision": local.digest(target), "authority_kind": "historical_gate",
                                    "upstream_lineage": {"scope": "synthetic_fixture"},
                                    "projection_sha256": local.digest(payload), "policy": "m4-synthetic-check-1",
                                    "purpose": "synthetic_only", "disposition": "release"})
    return rows


def write_fixture(path, template, rows, changes, parent=None, *, inaccessible=False):
    files = {name: b"".join(encoded(row) for row in rows if local.FILES[row["record_type"]] == name)
             for name in set(local.FILES.values())}
    files.update({name: (template / name).read_bytes() for name in (local.SCHEMA, local.VOCAB)})
    checks = candidate.evidence_checks({Ref.model_validate(ref(row)): local.Member.model_validate(row)
                                        for row in rows})
    if inaccessible:
        checks[0]["status"] = "inaccessible"
    manifest, files = candidate.package_files(files, parent=parent, changes=changes,
                                             checks=checks, synthetic=True)
    for name, content in files.items():
        destination = path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(content)
    return candidate.descriptor(manifest["release_id"], sha(path / "manifest.json"))


def get(rows, kind):
    return next(row for row in rows if row["record_type"] == kind)


def main():
    parser = argparse.ArgumentParser()
    for argument in ("cat-ai", "run-dir", "package", "evidence"):
        parser.add_argument("--" + argument, type=Path, required=True)
    args = parser.parse_args()
    work, cat, package, evidence = [p.resolve() for p in (args.run_dir, args.cat_ai, args.package, args.evidence)]
    work.mkdir(parents=True)
    evidence.mkdir(parents=True)
    commands, outcomes = [], []
    started = monotonic()
    immutable = {p: hashes(p) for p in (K0, K5, package)}

    def call(cwd, *argv, expected=0, reason=None, uv=True, json_output=True):
        command = (["uv", "run", "--locked", "--offline", "--no-sync"] if uv else []) + list(map(str, argv))
        environment = {name: value for name, value in os.environ.items() if name.upper() != "VIRTUAL_ENV"}
        result = subprocess.run(command, cwd=cwd, env=environment, capture_output=True, encoding="utf-8")
        commands.append({"cwd": str(cwd), "argv": command, "exit": result.returncode, "stderr": result.stderr.strip()})
        assert result.returncode == expected, (command, result.returncode, result.stderr)
        if reason:
            assert reason in result.stderr, (reason, result.stderr)
        return json.loads(result.stdout) if json_output and result.stdout.strip() else result.stdout.strip()

    def save(name, value):
        with (evidence / f"{name}.json").open("xb") as stream:
            stream.write(encoded(value))

    def config(path):
        path.mkdir(exist_ok=True)
        location = path / "config.yaml"
        research = path / "research.sqlite"
        data = path / "data"
        location.write_bytes(encoded({"database": str(research), "data_dir": str(data),
                                      "report_dir": str(path / "reports")}))
        return location, research, data / "catalystkb-local"

    def ingest(settings, path, *, purpose="local_exploration", pin=None, dry=False, reason=None):
        flags = ["--fixture-manifest-sha256", pin] if pin else []
        if dry:
            flags.append("--dry-run")
        return call(cat, "catalyst-ai", "--config", settings, "ingest", "--adapter", "catalystkb-local",
                    "--input", path, "--purpose", purpose, *flags, expected=1 if reason else 0, reason=reason)

    def fixture(settings, path, identity, reason=None):
        return ingest(settings, path, purpose="synthetic_only", pin=identity["manifest_sha256"], reason=reason)

    def readback(database, receipt, expected_package):
        releases, rows = snapshot(database)
        release_id = receipt["release_id"]
        stored = json.loads(dict(releases)[release_id])
        assert stored == {k: v for k, v in receipt.items() if k not in {"status", "inserted_members"}}
        content = [json.loads(row[-1]) for row in rows if row[0] == release_id]
        assert sorted(map(encoded, content)) == sorted(map(encoded, package_rows(expected_package)))
        return content

    def failure(label, settings, path, reason, database, *, pin=None, purpose="local_exploration"):
        before = snapshot(database) if database.exists() else None
        ingest(settings, path, purpose=purpose, pin=pin, reason=reason)
        assert (snapshot(database) if database.exists() else None) == before
        outcomes.append({"scenario": label, "command_index": len(commands) - 1,
                         "unchanged_release_and_member_rows": True,
                         "before_counts": [len(rows) for rows in before] if before is not None else None})

    versions = {}
    for label, project in (("catalystkb", ROOT), ("cat_ai", cat)):
        call(project, "uv", "lock", "--check", "--offline", uv=False)
        distribution = "catalystkb" if label == "catalystkb" else "catalyst-ai"
        version = call(project, "python", "-X", "utf8", "-c",
                       "import sys,json,importlib.metadata as m; print(json.dumps(dict("
                       f"python=sys.version, executable=sys.executable, package=m.version('{distribution}'))))")
        head = call(project, "git", "rev-parse", "HEAD", uv=False, json_output=False)
        status = call(project, "git", "status", "--short", "--branch", "-uno", uv=False, json_output=False)
        module = project / "src" / ("catalystkb" if label == "catalystkb" else "catalyst_ai")
        versions[label] = version | {"git_head": head, "tracked_status": status,
                                     "lock_sha256": sha(project / "uv.lock"),
                                     "source_sha256": local.digest({p.relative_to(module).as_posix(): sha(p)
                                                                    for p in module.rglob("*.py")})}
    checked = call(ROOT, "catalystkb", "release", "candidate", "validate", package)
    assert checked["manifest_sha256"] == immutable[package]["manifest.json"]
    rebuild = work / "deterministic-copy"
    assert call(ROOT, "catalystkb", "release", "candidate", "build", rebuild) == {
        k: checked[k] for k in ("release_id", "manifest_sha256")
    }
    assert hashes(rebuild) == immutable[package]
    settings, research, catalogs = config(work / "consumer")
    db = catalogs / "releases.sqlite"
    call(cat, "catalyst-ai", "--config", settings, "init")
    research_hash = sha(research)
    preview = ingest(settings, package, dry=True)
    assert preview["status"] == "dry_run" and not db.exists()
    real = ingest(settings, package)
    assert real["status"] == "imported" and real["inserted_members"] == checked["members"] == 546
    content = readback(db, real, package)
    assert real["resolved_evidence"] == checked["resolved_evidence"]
    assert sorted(map(encoded, content)) == sorted(map(encoded, package_rows(K5)))
    breakdown = Counter((r["channel"], r["source_family"]) for r in real["rows"])
    assert breakdown == {("K2", "A01"): 24, ("K2", "A03"): 8, ("K3", "A01"): 10, ("K3", "A03"): 9}
    assert real["research_eligible"] is False and real["counts"] == {
        channel: dict(received=count, restricted=count, excluded_from_import=0, excluded_from_research=count)
        for channel, count in (("K2", 32), ("K3", 19))
    }
    save("import_receipt", real)
    prior = snapshot(db)
    assert ingest(settings, package)["status"] == "reused" and snapshot(db) == prior
    original_read = ingest(settings, K5)
    readback(db, original_read, K5)
    assert original_read["mapping_version"] == "catalystkb-local-1"
    assert original_read["rows"] == real["rows"]
    assert ingest(settings, K5)["status"] == "reused"
    save("legacy_import_receipt", original_read)
    call(ROOT, "catalystkb", "release", "validate", K0)

    fresh, _, empty_catalog = config(work / "rejection")
    bad = work / "damaged"
    shutil.copytree(package, bad)
    observations = bad / "observations.jsonl"
    observations.write_bytes(observations.read_bytes() + b"\n")
    for tests, target in ((settings, db), (fresh, empty_catalog / db.name)):
        failure("damaged_member", tests, bad, "SHA-256, size or row count mismatch", target)
        failure("training_forbidden", tests, package, "requires explicit --purpose", target, purpose="training")
        failure("evaluation_forbidden", tests, package, "requires explicit --purpose", target, purpose="evaluation")
    rollback, _, rollback_catalog = config(work / "rollback")
    rollback_catalog.mkdir(parents=True)
    rollback_db = rollback_catalog / db.name
    with closing(sqlite3.connect(db)) as source, closing(sqlite3.connect(rollback_db)) as target:
        for (sql,) in source.execute("SELECT sql FROM sqlite_schema WHERE type='table' ORDER BY rowid"):
            target.execute(sql)
        target.execute("""CREATE TRIGGER reject_tenth BEFORE INSERT ON member
            WHEN (SELECT count(*) FROM member) = 10
            BEGIN SELECT RAISE(ABORT, 'M4 injected partial write failure'); END""")
        target.commit()
    failure("partial_write_rollback", rollback, package, "M4 injected partial write failure", rollback_db)
    assert snapshot(rollback_db) == ([], [])
    with closing(sqlite3.connect(rollback_db)) as target, target:
        target.execute("DROP TRIGGER reject_tenth")
    assert ingest(rollback, package)["inserted_members"] == 546

    original = work / "fixture.txt"
    original.write_bytes(b"reference=20; reference=22; claim=placeholder\n")
    base_path, corrected_path, withdrawn_path = [work / name for name in ("baseline", "corrected", "withdrawn")]
    base_rows = synthetic_rows(original, "20", True)
    base_changes = [{"action": "initial", "reason": "synthetic baseline"}]
    base_id = write_fixture(base_path, package, base_rows, base_changes)
    synthetic_db = catalogs / "synthetic-releases.sqlite"
    baseline = fixture(settings, base_path, base_id)
    readback(synthetic_db, baseline, base_path)
    save("synthetic-baseline-identity", base_id)
    feedback_script = Path(__file__).with_name("cat_ai_feedback.py")
    request_path, response_path, ack_path = [evidence / name for name in ("feedback.json", "disposition.json", "feedback-ack.json")]
    call(cat, "python", "-X", "utf8", feedback_script, synthetic_db, request_path,
         evidence / "synthetic-baseline-identity.json")
    request = decode(request_path.read_bytes())
    old = get(base_rows, "ReportedMeasure")
    assert request["release"] == base_id and request["target_ref"] == ref(old)
    assert request["purpose"] == "synthetic_only" and request["field_path"] == "/fields/quantity/raw_literal"
    assert request["evidence_ref"] in old["payload"]["evidence_refs"] and request["source_key"] == old["payload"]["source_key"]
    assert "reference=22" in original.read_text(encoding="utf-8")
    corrected_rows = synthetic_rows(original, "22", True)
    replacement = get(corrected_rows, "ReportedMeasure")
    assert old["id"] == replacement["id"] and old["revision_id"] != replacement["revision_id"]
    assert request["suggested_literal"] == replacement["payload"]["fields"]["quantity"]["raw_literal"]
    correction = [{"action": "replace", "target_ref": ref(old), "replacement_ref": ref(replacement),
                   "reason": "synthetic fixture reference checked"}]
    corrected_id = write_fixture(corrected_path, package, corrected_rows, correction, base_id)
    for label, mutate, reason in [
        ("wrong_revision_review", lambda rows: get(rows, "ReviewDecision")["payload"].update(target_ref=ref(old)),
         "dangling release reference"),
        ("old_quality_policy", lambda rows: get(rows, "ReviewDecision")["payload"].update(policy=local.POLICY),
         "record review, projection, or evidence mismatch"),
        ("missing_check_run", lambda rows: get(rows, "ReviewDecision")["payload"]["runs"].pop(),
         "record review, projection, or evidence mismatch"),
        ("quality_wrong_purpose", lambda rows: get(rows, "ReviewDecision")["payload"].update(purpose="local_exploration"),
         "record review, projection, or evidence mismatch"),
        ("invalid_locator_schema", lambda rows: get(rows, "Evidence")["payload"]["locator"].update(page="1"),
         "cross-source or unusable evidence locator"),
        ("indirect_disallowed_source", lambda rows: get(rows, "Source")["payload"].update(family="S99"),
         "source scope or license mismatch"),
    ]:
        path = work / label
        invalid = deepcopy(corrected_rows)
        mutate(invalid)
        identity = write_fixture(path, package, invalid, correction, base_id)
        failure(label, settings, path, reason, synthetic_db, pin=identity["manifest_sha256"], purpose="synthetic_only")
    invalid = deepcopy(corrected_rows)
    extra_version = deepcopy(get(invalid, "SourceVersion"))
    extra_version["revision_id"] = str(local.identity("m4-fixture","other-source-version"))
    invalid.append(extra_version)
    get(invalid, "Asset")["payload"]["source_version_ref"] = ref(extra_version)
    loose_dependency = deepcopy(corrected_rows)
    unrelated_run = deepcopy(get(loose_dependency, "Run"))
    unrelated_run["id"] = str(local.identity("m4-fixture", "unattached-run"))
    loose_dependency.append(unrelated_run)
    changed_asset = deepcopy(corrected_rows)
    get(changed_asset, "Asset")["payload"]["sha256"] = "1" * 64
    changed_claim_support = deepcopy(corrected_rows)
    claim_review, = (row for row in changed_claim_support if row["record_type"] == "ReviewDecision"
                     and row["payload"]["target_ref"]["record_type"] == "ScopedClaim")
    claim_review["payload"]["upstream_lineage"]["note"] = "undeclared fixture change"
    claim_review["revision_id"] = str(local.identity("m4-fixture", "changed-claim-review"))
    for label, rows, parent, options, reason in [
        ("cross_source_evidence", invalid, base_id, {}, "cross-source or unusable evidence locator"),
        ("unattached_dependency", loose_dependency, base_id, {}, "unattached synthetic dependency"),
        ("reused_dependency_revision", changed_asset, base_id, {}, "changes an existing exact revision"),
        ("undeclared_provenance_change", changed_claim_support, base_id, {},
         "provenance changed without a new current revision"),
        ("unreachable_evidence", corrected_rows, base_id, {"inaccessible": True}, "evidence is inaccessible"),
        ("wrong_parent_checkpoint", corrected_rows, base_id | {"manifest_sha256": "0" * 64}, {}, "differs from local history"),
    ]:
        path = work / label
        identity = write_fixture(path, package, rows, correction, parent, **options)
        failure(label, settings, path, reason, synthetic_db, pin=identity["manifest_sha256"], purpose="synthetic_only")
    fixed = fixture(settings, corrected_path, corrected_id)
    readback(synthetic_db, fixed, corrected_path)
    save("disposition", {"feedback_id": request["feedback_id"], "status": "corrected", "release": corrected_id,
                         "target_ref": ref(old), "replacement_ref": ref(replacement),
                         "reason": correction[0]["reason"]})
    call(cat, "python", "-X", "utf8", feedback_script, synthetic_db, request_path,
         evidence / "synthetic-baseline-identity.json", "--response", response_path, "--ack", ack_path)

    withdrawn_rows = synthetic_rows(original, "22", False)
    withdrawal = [{"action": "withdraw", "target_ref": ref(get(corrected_rows, "ScopedClaim")),
                   "reason": "synthetic claim retired with its exclusive evidence and review edges"}]
    bad_withdraw = work / "orphaned-withdrawal"
    orphan = corrected_rows.copy()
    orphan.remove(get(orphan, "ScopedClaim"))
    orphan_id = write_fixture(bad_withdraw, package, orphan, withdrawal, corrected_id)
    failure("orphaned_withdrawal", settings, bad_withdraw, "dangling release reference", synthetic_db,
            pin=orphan_id["manifest_sha256"], purpose="synthetic_only")
    stale = work / "stale-parent"
    stale_id = write_fixture(stale, package, withdrawn_rows, withdrawal, base_id)
    failure("stale_parent", settings, stale, "differs from local history", synthetic_db,
            pin=stale_id["manifest_sha256"], purpose="synthetic_only")
    withdrawal_id = write_fixture(withdrawn_path, package, withdrawn_rows, withdrawal, corrected_id)
    withdrawn = fixture(settings, withdrawn_path, withdrawal_id)
    assert len(readback(synthetic_db, withdrawn, withdrawn_path)) < len(corrected_rows)
    assert withdrawn["counts"]["K3"]["received"] == 0
    checkpoints = [(base_path, base_id, baseline), (corrected_path, corrected_id, fixed),
                   (withdrawn_path, withdrawal_id, withdrawn)]
    for path, identity, _ in checkpoints:
        assert fixture(settings, path, identity)["status"] == "reused"

    complete = snapshot(synthetic_db)
    feedback_files = {path.name: sha(path) for path in (request_path, response_path, ack_path)}
    checkpoint = withdrawal_id | {"content_sha256": local.digest(complete), "members": len(withdrawn_rows),
                                  "feedback_sha256": feedback_files}
    save("checkpoint", checkpoint)
    saved_db = work / "synthetic-backup.sqlite"
    backup(synthetic_db, saved_db)
    restore, _, restore_catalogs = config(work / "restore")
    missing_db = restore_catalogs / synthetic_db.name
    assert not missing_db.exists()
    fixture(restore, withdrawn_path, withdrawal_id, "differs from local history")
    if missing_db.exists():
        with closing(sqlite3.connect(missing_db.as_uri() + "?mode=ro", uri=True)) as db_missing:
            assert db_missing.execute("SELECT name FROM sqlite_schema WHERE type='table'").fetchall() == []
    truncated_db = work / "truncated-copy.sqlite"
    backup(saved_db, truncated_db)
    with closing(sqlite3.connect(truncated_db)) as truncated, truncated:
        truncated.execute("DELETE FROM member WHERE release_id = ?", (withdrawal_id["release_id"],))
        truncated.execute("DELETE FROM release WHERE id = ?", (withdrawal_id["release_id"],))
    assert local.digest(snapshot(truncated_db)) != checkpoint["content_sha256"]
    restored, _, restored_catalogs = config(work / "restored-checkpoint")
    restored_catalogs.mkdir(parents=True)
    restored_db = restored_catalogs / synthetic_db.name
    backup(saved_db, restored_db)
    assert local.digest(snapshot(restored_db)) == checkpoint["content_sha256"]
    for path, identity, _ in checkpoints:
        assert fixture(restored, path, identity)["status"] == "reused"
    assert snapshot(restored_db) == complete
    restored_ack = work / "restored-feedback-ack.json"
    call(cat, "python", "-X", "utf8", feedback_script, restored_db, request_path,
         evidence / "synthetic-baseline-identity.json", "--response", response_path, "--ack", restored_ack)
    assert sha(restored_ack) == checkpoint["feedback_sha256"][ack_path.name]
    research_status = call(cat, "catalyst-ai", "--config", settings, "status")
    assert sha(research) == research_hash and all(count == 0 for count in research_status["counts"].values())
    assert all(hashes(path) == checks for path, checks in immutable.items())
    for name, receipt in (("baseline", baseline), ("corrected", fixed), ("withdrawn", withdrawn)):
        save("synthetic-" + name + "-receipt", receipt)
    save("candidate_verification", {"candidate": checked, "versions": versions, "api_calls": 0,
                                    "history_hashes_before_and_after": {str(path): checks for path, checks in immutable.items()},
                                    "research_catalog_sha256_before_and_after": research_hash,
                                    "research_status": research_status, "negative_cases": outcomes,
                                    "recovery": {"missing_catalog_rejected": True, "truncated_catalog_mismatch": True,
                                                 "restored": str(restored_db), "checked_release_count": 3},
                                    "commands": commands, "elapsed_seconds": round(monotonic() - started, 2)})
    print(json.dumps({"candidate": checked, "negative_cases": len(outcomes), "synthetic_checkpoint": checkpoint}))


if __name__ == "__main__":
    main()
