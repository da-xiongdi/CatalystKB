"""Bind the live A01/A03 resolver to the same local operator as Cat_AI."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from catalystkb import release_local as local
from catalystkb.contracts import Ref
from catalystkb.offline import decode, encoded
from verify_candidate import hashes, package_rows, sha, snapshot
from verify_production_admission import (
    CAT, HISTORY, K5, PACKAGE, POLICY, PURPOSE, RELEASE, ROLE, ROOT,
    disposition, lookup, release_key, required_assets,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    started = monotonic()
    previous_path = HISTORY.parent / "production_admission_trials.json"
    previous = decode(previous_path.read_bytes())
    assert previous["policy_sha256"] == sha(HISTORY.parent / "production_admission_policy.md")
    assert all(previous["candidate"][key] == value for key, value in RELEASE.items())
    assert hashes(PACKAGE) == previous["candidate"]["files_including_manifest"]
    frozen = decode((HISTORY / "candidate_verification.json").read_bytes())
    archived = {Path(path): files for path, files in frozen["history_hashes_before_and_after"].items()}
    assert all(hashes(path) == files for path, files in archived.items())
    members = lookup(package_rows(PACKAGE))
    assert members == lookup(package_rows(K5)) and len(members) == 546
    existing = decode((HISTORY / "import_receipt.json").read_bytes())
    assert all(existing[key] == value for key, value in RELEASE.items())
    database = Path(existing["catalog"])
    synthetic_db = database.with_name("synthetic-releases.sqlite")
    catalogs = {path: snapshot(path) for path in (database, synthetic_db)}
    assert lookup([decode(row[-1]) for row in catalogs[database][1] if row[0] == RELEASE["release_id"]]) == members

    commands = []
    environment = {name: value for name, value in os.environ.items() if name.upper() != "VIRTUAL_ENV"}

    def call(cwd, argv, exit_code=0, reason=None):
        result = subprocess.run(argv, cwd=cwd, env=environment, capture_output=True, encoding="utf-8")
        assert result.returncode == exit_code, (argv, result.returncode, result.stderr)
        assert reason is None or reason in result.stderr, result.stderr
        commands.append({"cwd": str(cwd), "argv": argv, "exit": result.returncode, "stderr": result.stderr.strip()})
        return result.stdout.strip()

    identity_command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                        "[Security.Principal.WindowsIdentity]::GetCurrent().User.Value"]
    cat_actor = call(CAT, identity_command)
    kb_actor = call(ROOT, identity_command)
    assert cat_actor.startswith("S-1-") and cat_actor == kb_actor
    actor_digest = sha256((RELEASE["manifest_sha256"] + ":" + cat_actor).encode()).hexdigest()

    uv = ["uv", "run", "--locked", "--offline", "--no-sync"]
    environments = {}
    for label, project, module_name in (("catalystkb", ROOT, "catalystkb"), ("cat_ai", CAT, "catalyst_ai")):
        call(project, ["uv", "lock", "--check", "--offline"])
        head = call(project, ["git", "rev-parse", "HEAD"])
        interpreter = decode(call(project, [*uv, "python", "-X", "utf8", "-c",
            "import json, sys; print(json.dumps(dict(python=sys.version, executable=sys.executable)))"]))
        module = project / "src" / module_name
        current = interpreter | {"git_head": head, "lock_sha256": sha(project / "uv.lock"),
                                 "source_sha256": local.digest({p.relative_to(module).as_posix(): sha(p)
                                                                for p in module.rglob("*.py")})}
        assert all(current[key] == previous["environments"][label][key]
                   for key in ("executable", "lock_sha256", "source_sha256"))
        environments[label] = current
    config = database.parents[2] / "config.yaml"
    ingest = [*uv, "catalyst-ai", "--config", str(config), "ingest", "--adapter", "catalystkb-local",
              "--dry-run", "--input"]
    positive = decode(call(CAT, [*ingest, str(PACKAGE), "--purpose", local.PURPOSE]))
    assert positive["status"] == "dry_run" and positive["rows"] == existing["rows"]
    assert all(positive[key] == value for key, value in RELEASE.items())

    # The normal CatalystKB entry reopens and hashes the two registered originals,
    # checks every locator and compares the reconstructed candidate byte for byte.
    resolver = [*uv, "catalystkb", "release"]
    verified = decode(call(ROOT, [*resolver, "candidate", "validate", str(PACKAGE)]))
    assert verified == RELEASE | {"contract_version": "0.3-m4-local", "members": 546, "resolved_evidence": 87}
    resolved_examples = []
    evidence = previous["evidence"]
    prior_by_anchor = {Ref.model_validate(item["evidence_ref"]): item for item in evidence}
    parent_id = decode((K5 / "manifest.json").read_bytes())["release_id"]
    for family, channel in (("A01", "K2"), ("A03", "K3")):
        consumer_row = next(row for row in positive["rows"]
                            if (row["source_family"], row["channel"]) == (family, channel))
        target = Ref.model_validate(consumer_row["member_ref"])
        queried = decode(call(ROOT, [*resolver, "query", str(K5), "--channel", channel, "--family", family,
                                     "--source-key", consumer_row["source_key"]]))
        assert queried["release_id"] == parent_id and queried["count"] == 1
        assert lookup(queried["rows"]) == {target: members[target]}
        sample = prior_by_anchor[Ref.model_validate(members[target].payload["evidence_refs"][0])]
        resolved = decode(call(ROOT, [*resolver, "resolve", str(K5), sample["evidence_ref"]["id"]]))
        assert resolved == {"release_id": parent_id, "doi": consumer_row["source_doi"],
                            "asset_sha256": sample["asset_sha256"], "locator": sample["locator"]}
        resolved_examples.append({"family": family, "channel": channel, "member_ref": consumer_row["member_ref"],
                                  "source_key": consumer_row["source_key"], "evidence_ref": sample["evidence_ref"],
                                  **resolved})
    call(ROOT, [*resolver, "resolve", str(K5), "00000000-0000-0000-0000-000000000000"], 1,
         "evidence is not in the scoped package")
    inaccessible = database.parents[3] / "unreachable_evidence"
    call(CAT, [*ingest, str(inaccessible), "--purpose", "synthetic_only", "--fixture-manifest-sha256",
               sha(inaccessible / "manifest.json")], 1, "evidence is inaccessible")
    call(CAT, [*ingest, str(PACKAGE), "--purpose", PURPOSE], 1, "requires explicit --purpose")

    # The candidate validator reconstructed precisely this complete evidence set.
    assert set(prior_by_anchor) == {key for key in members if key.record_type == "Evidence"}
    probed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    access = {key: (ROLE, asset, digest, "current_reachable")
              for key, (asset, digest) in required_assets(members, prior_by_anchor).items()}
    rows = []
    for row in previous["rows"]:
        target = Ref.model_validate(row["member_ref"])
        anchors = required_assets(members, map(Ref.model_validate, row["evidence_refs"]))
        assert row["evidence_refs"] == members[target].payload["evidence_refs"]
        checks = row["checks"] | {"original_fingerprint_current": True}
        trial = disposition(release_key(RELEASE), target, anchors, checks, {}, scope=PURPOSE)
        assert trial["reasons"] == [reason for reason in row["formal"]["reasons"]
                                    if reason != "original_fingerprint_current_unverified"]
        # Use the verified probe as a what-if input for the same account taking the formal role.
        conditional = disposition(release_key(RELEASE), target, anchors, checks,
                                  {"role": ROLE, "role_verified": True, "access": access}, scope=PURPOSE)
        assert conditional["reasons"] == [reason for reason in trial["reasons"] if reason not in {
            "formal_recipient_role_unverified", "formal_evidence_access_unverified_or_denied"}]
        rows.append({**row, "checks": checks, "same_account_evidence_access": "passed",
                     "formal_before_probe": row["formal"], "formal": trial,
                     "if_same_account_formally_approved_with_same_access": conditional})
    assert len(rows) == 51 and all(snapshot(path) == before for path, before in catalogs.items())
    assert all(hashes(path) == files for path, files in archived.items())
    probed_evidence = []
    for item in evidence:
        entry = dict(item)
        entry["formal_access_before_probe"] = entry.pop("formal_access")
        entry["local_original"] = "fingerprint_verified"
        entry["same_account_probe_access"] = "current_reachable"
        probed_evidence.append(entry)
    report = {"candidate": verified, "policy": POLICY, "policy_sha256": previous["policy_sha256"],
              "authorization": "docs/decision_log.md#m4-同账号原件回查授权",
              "prior_trials_sha256": sha(previous_path), "same_windows_account": True,
              "account_sid_digest_bound_to_manifest": actor_digest, "checked_at_utc": probed_at,
              "rows": rows, "evidence": probed_evidence,
              "resolver_examples": resolved_examples, "commands": commands,
              "summary": {"verified_originals": 2, "resolved_evidence": len(access), "records_access_passed": len(rows),
                          "formal": dict(Counter(row["formal"]["disposition"] for row in rows))},
              "environments": environments, "python": sys.executable,
              "unchanged_packages_and_catalogs": True, "api_calls": 0,
              "elapsed_seconds": round(monotonic() - started, 2)}
    with args.output.open("xb") as stream:
        stream.write(encoded(report))
    print(encoded(report["summary"]).decode().strip())


if __name__ == "__main__":
    main()
