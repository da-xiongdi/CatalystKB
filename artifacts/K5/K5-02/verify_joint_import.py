"""Exercise the producer and Cat_AI CLI with the authorized local release."""

import argparse
import hashlib
import json
import shutil
import sqlite3
import subprocess
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

ROOT = Path(__file__).resolve().parents[3]
RELEASE_ID = "0ecb6788-7850-5caa-9c21-354415ea4f80"
MANIFEST = "2bd0745a103e54bb28fd186ac57a7a65bfcc8df0d30f7f687757d5df95370f4c"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package_hashes(package):
    return {p.relative_to(package).as_posix(): sha(p) for p in package.rglob("*") if p.is_file()}


def snapshot(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        return (
            db.execute("SELECT * FROM release ORDER BY id").fetchall(),
            db.execute("SELECT * FROM member ORDER BY release_id, record_type, id, revision_id").fetchall(),
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cat-ai", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True, help="new local run directory")
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    cat_ai = args.cat_ai.resolve()
    package = ROOT / ".catalystkb/k5-01/releases" / RELEASE_ID
    run_dir = args.run_dir.resolve()
    assert not run_dir.is_relative_to(package)
    run_dir.mkdir(parents=True)
    evidence = args.evidence.resolve()
    assert not evidence.is_relative_to(package)
    before = package_hashes(package)
    assert before["manifest.json"] == MANIFEST
    started = monotonic()
    commands = []

    def call(cwd, *argv, expected=0):
        command = ["uv", "run", "--locked", "--offline", "--no-sync", *map(str, argv)]
        result = subprocess.run(command, cwd=cwd, capture_output=True, encoding="utf-8")
        commands.append({"cwd": str(cwd), "argv": command, "exit": result.returncode,
                         "stderr": result.stderr.strip()})
        assert result.returncode == expected, (command, result.returncode, result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else None

    def configuration(directory):
        config = directory / "config.yaml"
        catalog = directory / "research.sqlite"
        data = directory / "data"
        config.write_text(json.dumps({"database": str(catalog), "data_dir": str(data),
                                      "report_dir": str(directory / "reports")}), encoding="utf-8")
        return config, catalog, data / "catalystkb-local/releases.sqlite"

    def ingest(config, source=package, purpose="local_exploration", *, expected=0, extra=()):
        return call(
            cat_ai, "catalyst-ai", "--config", config, "ingest", "--adapter", "catalystkb-local",
            "--input", source, "--purpose", purpose, *extra, expected=expected
        )

    producer = call(ROOT, "catalystkb", "release", "validate", package)
    config, research, local = configuration(run_dir)
    call(cat_ai, "catalyst-ai", "--config", config, "init")
    research_before = sha(research)
    preview = ingest(config, extra=("--dry-run",))
    assert preview["status"] == "dry_run" and not local.exists()
    receipt = ingest(config)
    assert receipt["status"] == "imported" and receipt["inserted_members"] == 546
    assert receipt["counts"] == {
        channel: {"received": count, "restricted": count, "excluded_from_import": 0,
                  "excluded_from_research": count} for channel, count in (("K2", 32), ("K3", 19))
    }
    persisted = snapshot(local)
    assert len(persisted[0]) == 1 and len(persisted[1]) == 546
    assert json.loads(persisted[0][0][1])["rows"] == receipt["rows"]
    members = {(kind, rid, rev): json.loads(value) for _, kind, rid, rev, value in persisted[1]}

    def lookup(ref):
        return members[ref["record_type"], ref["id"], ref["revision_id"]]["payload"]

    expected_members = [json.loads(line) for file in package.glob("*.jsonl")
                        for line in file.read_text(encoding="utf-8").splitlines()]
    assert all(members[m["record_type"], m["id"], m["revision_id"]] == m for m in expected_members)
    by_source = Counter()
    for row in receipt["rows"]:
        member = lookup(row["member_ref"])
        assert member["source_key"] == row["source_key"]
        assert member["source_version_ref"] == row["source_version_ref"]
        decision = lookup(row["review_ref"])
        assert decision["target_ref"] == row["member_ref"]
        assert decision["upstream_revision"] == row["upstream_revision"]
        assert lookup(row["source_version_ref"])["source_ref"] == row["source_ref"]
        assert lookup(row["source_ref"])["doi"] == row["source_doi"]
        for ref in member["evidence_refs"]:
            assert lookup(lookup(ref)["asset_ref"])["source_version_ref"] == row["source_version_ref"]
        by_source.update([(row["channel"], row["source_family"], row["reported_role"])])

    samples = []
    for source_key in ("A01-r6-c1", "EXT-A03-01"):
        row = next(row for row in receipt["rows"] if row["source_key"] == source_key)
        ref = lookup(row["member_ref"])["evidence_refs"][0]
        located = call(ROOT, "catalystkb", "release", "resolve", package, ref["id"])
        assert located["doi"] == row["source_doi"]
        assert located["locator"] == lookup(ref)["locator"]
        assert located["asset_sha256"] == lookup(lookup(ref)["asset_ref"])["sha256"]
        samples.append({"source_key": source_key, "evidence_ref": ref, **located})

    rerun = ingest(config)
    assert rerun["status"] == "reused" and rerun["inserted_members"] == 0
    assert snapshot(local) == persisted
    failed = []
    with TemporaryDirectory(prefix="reject-", dir=run_dir) as work:
        scratch = Path(work)
        fresh_config, fresh_research, fresh_db = configuration(scratch)
        intact = scratch / "intact"
        shutil.copytree(package, intact)
        broken = scratch / "package"
        shutil.copytree(package, broken)
        measures = broken / "observations.jsonl"
        measures.write_bytes(measures.read_bytes() + b"\n")
        missing = scratch / "missing-evidence"
        shutil.copytree(package, missing)
        (missing / "evidence.jsonl").unlink()
        for label, candidate, purpose, reason in (
            ("tampered_member", broken, "local_exploration", "SHA-256, size or row count mismatch"),
            ("wrong_purpose", intact, "training", "requires explicit --purpose local_exploration"),
            ("missing_evidence_file", missing, "local_exploration", "missing release files"),
        ):
            for database_state, selected_config in (("fresh", fresh_config), ("populated", config)):
                ingest(selected_config, candidate, purpose, expected=1)
                assert reason in commands[-1]["stderr"]
                assert not fresh_db.exists() and not fresh_research.exists()
                assert snapshot(local) == persisted
                failed.append({"scenario": label, "catalog": database_state,
                               "partial_records": 0, "command_index": len(commands) - 1})

        fresh_db.parent.mkdir(parents=True)
        with closing(sqlite3.connect(local)) as source, closing(sqlite3.connect(fresh_db)) as target:
            for (sql,) in source.execute("SELECT sql FROM sqlite_master WHERE type='table' ORDER BY rowid"):
                target.execute(sql)
            target.execute("""CREATE TRIGGER fail_after_ten BEFORE INSERT ON member
                WHEN (SELECT count(*) FROM member) = 10
                BEGIN SELECT RAISE(ABORT, 'K5-02 injected member write failure'); END""")
            target.commit()
        ingest(fresh_config, expected=1)
        assert "K5-02 injected member write failure" in commands[-1]["stderr"]
        assert snapshot(fresh_db) == ([], [])
        failed.append({"scenario": "transaction_write_failure", "catalog": "empty_initialized",
                       "partial_records": 0, "command_index": len(commands) - 1})

    status = call(cat_ai, "catalyst-ai", "--config", config, "status")
    assert sha(research) == research_before and all(count == 0 for count in status["counts"].values())
    assert package_hashes(package) == before
    receipt["verification"] = {
        "producer": producer, "package_hashes_before_and_after": before, "research_status": status,
        "research_catalog_sha256_before_and_after": research_before, "commands": commands,
        "source_breakdown": [{"channel": ch, "family": family, "role": role, "count": count}
                             for (ch, family, role), count in by_source.items()],
        "resolved_samples": samples, "replay_inserted_members": rerun["inserted_members"],
        "failures": failed, "verified_stored_members": len(members),
        "elapsed_seconds": round(monotonic() - started, 2),
    }
    with evidence.open("x", encoding="utf-8") as output:
        json.dump(receipt, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps({"counts": receipt["counts"], "catalog": str(local),
                      "evidence": str(evidence)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
