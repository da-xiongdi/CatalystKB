"""Run the K5-03 lifecycle through the CLI with deterministic synthetic changes."""

import argparse
from contextlib import closing
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from uuid import NAMESPACE_URL, uuid5


ROOT = Path(__file__).resolve().parents[3]
OLD_K0 = ROOT / "artifacts/K0/K0-03/preview-final/package"
K5_ID = "0ecb6788-7850-5caa-9c21-354415ea4f80"
OLD_K5 = ROOT / ".catalystkb/k5-01/releases" / K5_ID
OLD_HASHES = {
    "K0": "e5b5283bf63d93cce9ed253ec915b7846f77ed291b594da4f08e00600e357322",
    "K5": "2bd0745a103e54bb28fd186ac57a7a65bfcc8df0d30f7f687757d5df95370f4c",
}
CONVERSION = "237aa03a-d3ec-5fa5-923c-6e9ca47a4bad"
YIELD = "6d80cf7e-1a66-55e1-a12e-3cf4829b92ea"
CLAIM = "5b05f7b7-5f67-5ee9-aa13-805bd4c0a052"
REF_FIELDS = ("record_type", "id", "revision_id")


def ref(row):
    return {field: row[field] for field in REF_FIELDS}


def file_hashes(path):
    return {file.relative_to(path).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
            for file in sorted(path.rglob("*")) if file.is_file()}


def quantity(member, value):
    member["payload"]["quantity"].update(raw_literal=value, value=value)


def correction(member, transform):
    replacement = deepcopy(member)
    replacement["revision_id"] = str(uuid5(NAMESPACE_URL, "catalystkb:k5-03:fixture:" + member["id"]))
    transform(replacement)
    return {"action": "replace", "target_ref": ref(member), "replacement": replacement,
            "reason": "synthetic fixture correction"}


def amendments(rows):
    indexed = {member["id"]: member for member in rows}
    conversion = correction(indexed[CONVERSION], lambda member: quantity(member, "22"))
    output = correction(indexed[YIELD], lambda member: quantity(member, "11"))
    replacements = {change["target_ref"]["id"]: ref(change["replacement"])
                    for change in (conversion, output)}

    def update_derivation(member):
        data = member["payload"]
        data["output_ref"] = replacements[YIELD]
        for source in data["inputs"]:
            if source["input_ref"]["id"] == CONVERSION:
                source["input_ref"] = replacements[CONVERSION]

    derivation, = (m for m in rows if m["record_type"] == "Derivation"
                   and m["payload"]["output_ref"]["id"] == YIELD)
    changes = [conversion, output, correction(derivation, update_derivation)]
    for member in rows:
        if member["record_type"] in {"FieldEvidence", "SourceDependency"}:
            target = member["payload"]["target_ref"]["id"]
            if target in replacements:
                changes.append(correction(member, lambda revised: revised["payload"].update(
                    target_ref=replacements[target])))
    return changes


def withdrawals(rows):
    targets = [member for member in rows if member["id"] == CLAIM or any(
        member["payload"].get(field, {}).get("id") == CLAIM for field in ("claim_ref", "target_ref")
    )]
    return [{"action": "withdraw", "target_ref": ref(member), "reason": "synthetic fixture withdrawal"}
            for member in targets]


def delta(parent, changes):
    return {"contract_version": "k5-03-synthetic-1", "purpose": "synthetic_only",
            "parent_release_id": parent["release_id"],
            "parent_manifest_sha256": parent["manifest_sha256"], "changes": changes}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    from catalystkb.release_lifecycle import _database

    database = _database(ROOT, args.catalog)
    restored_name = f"{args.catalog}-restored"
    restored_db = _database(ROOT, restored_name)
    if database.exists() or restored_db.exists() or args.evidence.exists():
        raise ValueError("verification needs a fresh catalog and evidence path")
    started = monotonic()
    commands = []
    failed = []

    def call(*argv, expect=0):
        command = ["uv", "run", "--locked", "--offline", "--no-sync", "catalystkb", "release",
                   *map(str, argv)]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, encoding="utf-8")
        commands.append({"argv": command, "exit": result.returncode, "stderr": result.stderr.strip()})
        assert result.returncode == expect, (command, result.returncode, result.stderr)
        return json.loads(result.stdout if expect == 0 else result.stderr)

    def lifecycle(*argv, expect=0):
        return call("lifecycle", "--catalog", args.catalog, *argv, expect=expect)

    def journal():
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
            assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            return db.execute("SELECT manifest FROM release_journal ORDER BY sequence").fetchall()

    packages = {"K0": OLD_K0, "K5": OLD_K5}
    hashes = {name: file_hashes(path) for name, path in packages.items()}
    assert {name: files["manifest.json"] for name, files in hashes.items()} == OLD_HASHES
    original = {name: call("validate", path) for name, path in packages.items()}
    assert original["K5"]["records"] == {"ReportedMeasure": 32, "ScopedClaim": 19}
    base = lifecycle("replay")
    assert base["release_id"] == original["K0"]["release_id"] and base["members"] == 37
    assert not database.exists()
    changes = amendments(base["rows"])

    with TemporaryDirectory(prefix="k5-03-deltas-") as folder:
        def put(name, value):
            path = Path(folder) / f"{name}.json"
            path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
            return path

        def reject(label, value, detail, unchanged):
            result = lifecycle("apply", put(label, value), expect=1)
            assert detail in result["detail"], result
            assert lifecycle("replay") == unchanged
            failed.append({"scenario": label, "error": result, "current_release_id": unchanged["release_id"]})

        wrong_hash = delta(base, changes) | {"parent_manifest_sha256": "f" * 64}
        reject("wrong-parent-hash", wrong_hash, "parent release or manifest hash", base)
        reject("missing-dependent-revision", delta(base, changes[:1]), "missing dependency revision", base)
        wrong_yield = deepcopy(changes)
        quantity(wrong_yield[1]["replacement"], "12")
        reject("wrong-derived-value", delta(base, wrong_yield), "yield value mismatch", base)
        correction_path = put("correction", delta(base, changes))
        corrected = lifecycle("apply", correction_path)
        assert corrected["status"] == "applied" and corrected["members"] == 37
        after_correction = lifecycle("replay")
        updated = {m["id"]: m for m in after_correction["rows"]}
        assert updated[CONVERSION]["payload"]["quantity"]["value"] == "22"
        assert updated[YIELD]["payload"]["quantity"]["value"] == "11"
        assert all(updated[c["target_ref"]["id"]] == c["replacement"] for c in changes)
        assert lifecycle("apply", correction_path) == corrected | {"status": "reused"}
        assert len(journal()) == 1
        original_conversion = next(m for m in base["rows"] if m["id"] == CONVERSION)
        reused_old = correction(updated[CONVERSION], lambda m: quantity(m, "23"))
        reused_old["replacement"]["revision_id"] = original_conversion["revision_id"]
        reject("reused-prior-revision", delta(corrected, [reused_old]), "unused revision", after_correction)

        removal = withdrawals(after_correction["rows"])
        only_claim = [change for change in removal if change["target_ref"]["id"] == CLAIM]
        reject("withdrawal-with-live-dependency", delta(corrected, only_claim),
               "missing dependency revision", after_correction)
        withdraw_path = put("withdrawal", delta(corrected, removal))
        before_failure = journal()
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("""CREATE TRIGGER injected_failure AFTER INSERT ON release_journal
                         BEGIN SELECT RAISE(ABORT, 'K5-03 injected journal write failure'); END""")
        failure = lifecycle("apply", withdraw_path, expect=1)
        assert failure["code"] == "IntegrityError"
        assert journal() == before_failure and lifecycle("replay") == after_correction
        failed.append({"scenario": "write-failure-after-insert", "error": failure,
                       "current_release_id": corrected["release_id"], "extra_rows": 0})
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("DROP TRIGGER injected_failure")

        withdrawn = lifecycle("apply", withdraw_path)
        assert withdrawn["status"] == "applied" and len(journal()) == 2
        assert lifecycle("apply", withdraw_path) == withdrawn | {"status": "reused"}
        head = lifecycle("replay")
        removed_ids = {change["target_ref"]["id"] for change in removal}
        assert head["rows"] == [m for m in after_correction["rows"] if m["id"] not in removed_ids]
        assert head["members"] == 37 - len(removed_ids) and CLAIM in removed_ids
        for expected, previous in ((after_correction, corrected), (base, base)):
            assert lifecycle("replay", "--release-id", previous["release_id"],
                             "--expected-manifest-sha256", previous["manifest_sha256"]) == expected
        reject("stale-correction-after-withdrawal", delta(base, changes),
               "parent release or manifest hash", head)
        assert len(journal()) == 2

        checkpoint = Path(folder) / "checkpoint.sqlite"
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as source, closing(
                sqlite3.connect(checkpoint)) as backup:
            source.backup(backup)
        bad = call("lifecycle", "--catalog", restored_name, "replay",
                   "--expected-manifest-sha256", head["manifest_sha256"], expect=1)
        assert "differs from expected checkpoint" in bad["detail"] and not restored_db.exists()
        failed.append({"scenario": "missing-catalog-with-checkpoint", "error": bad})
        with closing(sqlite3.connect(checkpoint.as_uri() + "?mode=ro", uri=True)) as backup, closing(
                sqlite3.connect(restored_db)) as target:
            backup.backup(target)
        restored = call("lifecycle", "--catalog", restored_name, "replay", "--release-id", head["release_id"],
                        "--expected-manifest-sha256", head["manifest_sha256"])
        assert restored == head

    assert {name: call("validate", path) for name, path in packages.items()} == original
    assert {name: file_hashes(path) for name, path in packages.items()} == hashes
    evidence = {"original_replay": original, "old_file_hashes_before_and_after": hashes,
                "catalog": str(database), "restored_catalog": str(restored_db),
                "restored_head_manifest_sha256": restored["manifest_sha256"],
                "base_id": base["release_id"], "base_members": base["members"],
                "correction": corrected, "withdrawal": withdrawn, "verified_journal_entries": 2,
                "failed_cases": failed, "commands": commands, "project_api_calls": 0,
                "elapsed_seconds": round(monotonic() - started, 2)}
    with args.evidence.open("x", encoding="utf-8") as stream:
        json.dump(evidence, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"original_replay": original, "correction_id": corrected["release_id"],
                      "withdrawal_id": withdrawn["release_id"], "current_count": head["members"],
                      "rejected": len(failed), "evidence": str(args.evidence)}))


if __name__ == "__main__":
    main()
