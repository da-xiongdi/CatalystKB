"""Exercise the actual Cat_AI entry and independently check every released answer."""

import argparse
from collections import Counter
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from catalystkb import release_formal as formal
from catalystkb.offline import decode, encoded
from catalystkb.release_local import digest
from verify_candidate import backup, hashes, package_rows, ref, sha, snapshot
from verify_production_admission import CAT, HISTORY, ROOT

WORK = CAT / "artifacts/reports/m4-formal-query-20261204-final"
CONFIG = CAT / "configs/catalystkb-m4-local.yaml"
BUNDLE = ROOT / ".catalystkb/m4-formal-query-20261204"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    started = monotonic()
    package = BUNDLE / "package"
    manifest = decode((package / "manifest.json").read_bytes())
    identity = {"release_id": manifest["release_id"], "manifest_sha256": sha(package / "manifest.json")}
    grant = decode((CAT / "configs/catalystkb-formal-query.json").read_bytes())
    assert identity["manifest_sha256"] == grant["manifest_sha256"]
    assert sha(BUNDLE / "access-receipt.json") == grant["receipt_sha256"]
    archived = decode((HISTORY / "candidate_verification.json").read_bytes())
    immutable = {Path(path): value for path, value in archived["history_hashes_before_and_after"].items()}
    immutable[BUNDLE] = hashes(BUNDLE)
    assert all(hashes(path) == value for path, value in immutable.items())
    baseline = ROOT / formal.BASELINE
    content = package_rows(baseline)
    key = lambda envelope: tuple(ref(envelope).values())
    scientific = {key(row): row for row in content if row["member_role"] == "current"}
    decisions = decode((package / "admissions.json").read_bytes())
    assert len(decisions) == len(scientific) == 51 and {key(d["target_ref"]) for d in decisions} == set(scientific)

    commands = []
    environment = {name: value for name, value in os.environ.items() if name.upper() != "VIRTUAL_ENV"}
    uv = ["uv", "run", "--locked", "--offline", "--no-sync"]

    def call(cwd, command, expected=0, *, reason=None):
        result = subprocess.run(command, cwd=cwd, env=environment, capture_output=True, encoding="utf-8")
        commands.append({"cwd": str(cwd), "argv": command, "exit": result.returncode, "stderr": result.stderr.strip()})
        assert result.returncode == expected, (command, result.returncode, result.stderr)
        assert reason is None or reason in result.stderr, (reason, result.stderr)
        return result.stdout.strip()

    def run(config, *command, expected=0, reason=None):
        output = call(CAT, [*uv, "catalyst-ai", "--config", str(config), *map(str, command)], expected, reason=reason)
        if expected:
            assert not output
            return None
        return decode(output)

    def import_bundle(bundle, *, settings=CONFIG, purpose=formal.PURPOSE, dry_run=False, expected=0, reason=None):
        cli = ["ingest", "--adapter", "catalystkb-local", "--input", str(bundle), "--purpose", purpose]
        if dry_run:
            cli.append("--dry-run")
        return run(settings, *cli, expected=expected, reason=reason)

    def query(channel, *filters, settings=CONFIG, expected=0, reason=None):
        return run(settings, "catalystkb-query", "--input", package, "--channel", channel, *filters,
                   expected=expected, reason=reason)

    environments = {}
    for project, module_name in ((ROOT, "catalystkb"), (CAT, "catalyst_ai")):
        call(project, ["uv", "lock", "--check", "--offline"])
        module = project / "src" / module_name
        environments[project.name] = decode(call(project, [*uv, "python", "-X", "utf8", "-c",
            "import json,sys; print(json.dumps(dict(executable=sys.executable,python=sys.version)))"])) | {
                "lock_sha256": sha(project / "uv.lock"), "git_head": call(project, ["git", "rev-parse", "HEAD"]),
                "source_sha256": digest({p.relative_to(module).as_posix(): sha(p) for p in module.rglob("*.py")})}
    call(CAT, [*uv, "python", "-X", "utf8", "-c",
               "from catalyst_ai.sources.catalystkb_formal import local; "
               "assert len({local.canonical([True]), local.canonical([1]), local.canonical([1.0])}) == 3"])

    run(CONFIG, "init")
    research = WORK / "research.sqlite"
    research_digest = sha(research)
    catalog = WORK / "data/catalystkb-local/formal-query-releases.sqlite"
    prior = snapshot(catalog) if catalog.exists() else None
    dry = import_bundle(package, dry_run=True)
    assert dry["status"] == "dry_run" and (snapshot(catalog) if catalog.exists() else None) == prior
    legacy = import_bundle(baseline, purpose="local_exploration", dry_run=True)
    assert legacy["status"] == "dry_run" and legacy["release_id"] == formal.BASELINE_ID
    receipt = import_bundle(package)
    assert receipt["status"] == ("reused" if prior else "imported") and not receipt["research_eligible"]
    assert all(row["use"] == formal.PURPOSE and row["research_exclusion_reason"] == "no_features_training_evaluation"
               for row in receipt["rows"])
    assert all(receipt[name] == value for name, value in identity.items())
    saved = snapshot(catalog)
    assert sorted(encoded(decode(row[-1])) for row in saved[1] if row[0] == identity["release_id"]) == sorted(map(encoded, content))
    assert import_bundle(package)["status"] == "reused" and snapshot(catalog) == saved

    answers = {}
    for channel, count in (("K2", 32), ("K3", 19)):
        result = query(channel)
        assert result["count"] == count and all(result[name] == value for name, value in identity.items())
        assert result["purpose"] == formal.PURPOSE and result["restrictions"] == formal.RESTRICTIONS
        for row in result["rows"]:
            record = scientific[key(row["member_ref"])]
            assert row["use"] == formal.PURPOSE and row["research_exclusion_reason"] == "no_features_training_evaluation"
            assert {name: row[name] for name in ("source_key", "source_version_ref", "fields", "evidence_refs")} == {
                name: record["payload"][name] for name in ("source_key", "source_version_ref", "fields", "evidence_refs")}
        answers[channel] = result["rows"]
    assert {key(row["member_ref"]) for rows in answers.values() for row in rows} == set(scientific)
    assert Counter((c, r["source_family"]) for c, rows in answers.items() for r in rows) == {
        ("K2", "A01"): 24, ("K2", "A03"): 8, ("K3", "A01"): 10, ("K3", "A03"): 9}
    for channel, family in (("K2", "A01"), ("K3", "A03")):
        row = next(row for row in answers[channel] if row["source_family"] == family and "conditions" in row["fields"])
        filters = ("--family", family, "--source-key", row["source_key"])
        assert query(channel, *filters, "--conditions-json", encoded(row["fields"]["conditions"]).decode().strip())["rows"] == [row]
        assert query(channel, *filters, "--conditions-json", '{"out_of_scope":[]}' if channel == "K2" else '["out_of_scope"]')["count"] == 0

    call(ROOT, [*uv, "catalystkb", "release", "formal-build", str(ROOT.parent / "m4-outside-scope-probe")], 1,
         reason="formal admission output must be within the CatalystKB workspace")
    negatives = ["formal_output_outside_workspace"]
    for name, bundle, purpose, reason in (
        ("prior_bundle_for_formal_use", baseline, formal.PURPOSE, "invalid formal package members"),
        ("formal_bundle_for_training", package, "training", "requires explicit --purpose"),
        ("formal_bundle_for_exploration", package, "local_exploration", "manifest SHA-256 differs from local authorization"),
    ):
        import_bundle(bundle, purpose=purpose, dry_run=True, expected=1, reason=reason)
        negatives.append(name)
    with TemporaryDirectory(dir=WORK, prefix="m4-query-check-") as private:
        scratch = Path(private)
        alternate_grant = scratch / "grant.json"
        grant_probe = (
            "import sys; from pathlib import Path; "
            "from catalyst_ai.sources import catalystkb_formal as formal; "
            "from catalyst_ai.cli import main; formal.GRANT=Path(sys.argv[1]); "
            "raise SystemExit(main(sys.argv[2:]))"
        )
        for name, state, reason in (
            ("missing_authorization", None, "formal release validation failed"),
            ("revoked_authorization", grant | {"enabled": False}, "formal grant is invalid or disabled"),
            ("authorization_for_other_account", grant | {"account_sha256": "0" * 64}, "formal account authorization failed"),
        ):
            if state is not None:
                alternate_grant.write_bytes(encoded(state))
            call(CAT, [*uv, "python", "-X", "utf8", "-c", grant_probe, str(alternate_grant),
                       "--config", str(CONFIG), "catalystkb-query", "--input", str(package), "--channel", "K2"], 1,
                 reason=reason)
            negatives.append(name)
        for file, name, reason in (
            ("package/admissions.json", "changed_decisions", "formal admissions fingerprint mismatch"),
            ("access-receipt.json", "changed_access_receipt", "formal access receipt authorization failed"),
        ):
            replica = scratch / name
            shutil.copytree(BUNDLE, replica)
            with (replica / file).open("ab") as stream:
                stream.write(b"\n")
            import_bundle(replica / "package", dry_run=True, expected=1, reason=reason)
            negatives.append(name)
        recovered = scratch / "restored"
        restored = recovered / "data/catalystkb-local/formal-query-releases.sqlite"
        restored.parent.mkdir(parents=True)
        replay_config = recovered / "config.yaml"
        replay_config.write_bytes(encoded({"database": str(recovered / "research.sqlite"),
            "data_dir": str(recovered / "data"), "report_dir": str(recovered / "reports")}))
        backup(catalog, restored)
        assert snapshot(restored) == saved and query("K2", settings=replay_config)["rows"] == answers["K2"]
        with closing(sqlite3.connect(restored)) as db, db:
            db.execute("DELETE FROM member WHERE rowid = (SELECT min(rowid) FROM member)")
        query("K2", settings=replay_config, expected=1, reason="stored formal release mismatch")
        negatives.append("truncated_restored_catalog")

    assert snapshot(catalog) == saved and sha(research) == research_digest
    status = run(CONFIG, "status")
    assert all(value == 0 for value in status["counts"].values())
    assert all(hashes(path) == value for path, value in immutable.items())
    result = {"candidate": identity, "access_receipt_sha256": grant["receipt_sha256"],
              "consumer": receipt, "queries": {c: [row["member_ref"] for row in rows] for c, rows in answers.items()},
              "negative_cases": negatives, "exact_condition_query_cases": 4, "json_type_comparison_checked": True,
              "checkpoint_sha256": digest(saved),
              "recovered_catalog_query_verified": True, "research_status": status, "commands": commands,
              "environments": environments, "elapsed_seconds": round(monotonic() - started, 2), "api_calls": 0}
    with args.output.open("xb") as stream:
        stream.write(encoded(result))
    print(encoded(identity | {"queried": {c: len(rows) for c, rows in answers.items()}, "rejections": negatives}).decode())


if __name__ == "__main__":
    main()
