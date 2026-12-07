"""Read-only replay and trials for the draft M4 production admission rule."""

import argparse
from collections import Counter, defaultdict
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic

from catalystkb import release_candidate as candidate, release_local as local
from catalystkb.contracts import Ref, refs
from catalystkb.offline import decode, encoded, fingerprint
from catalystkb.release_inputs import collect
from verify_candidate import K5, ROOT, hashes, package_rows, ref, sha, snapshot

CAT = Path("D:/work/Cat_AI")
PACKAGE = ROOT / ".catalystkb/m4-candidate-20261204-v2/package"
HISTORY = Path(__file__).resolve().parent / "candidate-20261204-final"
RELEASE = candidate.descriptor("06700027-ddfc-5ada-918f-2c30cfe44e51",
                               "02db1b2aac8bc22e019aceb28e5e7e41f976e906b026d89430ecf61bb9eca2be")
POLICY = "m4-production-admission-draft-0.1"
ROLE = "approved_cat_ai_readonly_research_reviewer"
PURPOSE = "structured_source_query"
KINDS = {"ReportedMeasure", "ScopedClaim"}


def lookup(rows):
    result = {Ref.model_validate(ref(row)): local.Member.model_validate(row) for row in rows}
    assert len(result) == len(rows)
    return result


def describe(reference):
    return reference.model_dump(mode="json")


def release_key(identity):
    return identity["release_id"], identity["manifest_sha256"]


def required_assets(members, evidence):
    assets = {}
    for anchor in evidence:
        asset = Ref.model_validate(members[anchor].payload["asset_ref"])
        assets[anchor] = asset, members[asset].payload["sha256"]
    return assets


def disposition(release, target, evidence, checks, admission, *, scope, historical=False):
    """Evaluate normalized, verified facts. This rehearsal accepts no real release grants."""
    reasons = []
    for name in ("exact_revision", "independent_source_review", "deterministic", "evidence_closure", "source_closure"):
        if checks.get(name) != "supported":
            reasons.append(name + "_not_supported")
    if not checks.get("original_fingerprint_current"):
        reasons.append("original_fingerprint_current_unverified")
    if admission.get("role") != ROLE or not admission.get("role_verified"):
        reasons.append("formal_recipient_role_unverified")
    if not admission.get("disclosure_approved"):
        reasons.append("formal_field_disclosure_unapproved")
    access = admission.get("access", {})
    if not evidence or any(access.get(anchor) != (ROLE, asset, sha256, "current_reachable")
                           for anchor, (asset, sha256) in evidence.items()):
        reasons.append("formal_evidence_access_unverified_or_denied")
    if scope != PURPOSE or not admission.get("purpose_approved"):
        reasons.append("formal_use_unapproved_or_outside_policy")
    if not admission.get("policy_approved"):
        reasons.append("formal_policy_unapproved")
    if admission.get("decision") != (release, target, POLICY, scope, ROLE):
        reasons.append("formal_decision_missing_or_wrong_binding")
    if admission.get("withdrawn") and not historical:
        reasons.append("withdrawn_from_current_view")
    return {"disposition": "isolate" if reasons else "proposed_release", "reasons": reasons}


def verify_frozen_lineage(members):
    data = collect(ROOT)
    assert local.digest(data) == local.APPROVED_PROJECTION
    state = local.Assembly(ROOT)
    history = state.registry.history(*state.registry_scope)
    sources = {}
    originals = {}
    for family, source in data["sources"].items():
        source_ref = Ref.model_validate(source["source_version_ref"])
        asset_ref = Ref.model_validate(source["asset_ref"])
        registered = next(entry for entry in reversed(history)
                          if entry["kind"] == "asset" and entry["ref"] == source["asset_ref"])
        assert registered["state"] == "available" and registered["sha256"] == source["asset_sha256"]
        assert registered["source_version_ref"] == source["source_version_ref"]
        assert source["license"] in registered["approval"]["license_evidence"]
        path = (state.registry.directory / "frozen" / registered["sha256"] if registered.get("frozen")
                else Path(registered["path"]))
        # Determine the boundary before opening or resolving the registered original.
        if any(path.is_relative_to(root) for root in (ROOT, CAT)) and any(
            path.resolve().is_relative_to(root) for root in (ROOT, CAT)
        ):
            original, = state.registry.parser_inputs(*state.registry_scope, revision=str(asset_ref.revision_id))
            assert original["sha256"] == registered["sha256"]
            originals[family] = "reachable_for_existing_catalystkb_operator"
        else:
            originals[family] = "registered_original_outside_authorized_workspaces_unprobed"
        ir = state.reader(source["ir_run"]).manifest["assets"][family]
        assert (ir["asset_ref"], ir["source_version_ref"], ir["asset_sha256"]) == (
            source["asset_ref"], source["source_version_ref"], source["asset_sha256"])
        origin = state.add("Source", source["doi"], {"family": family, "doi": source["doi"],
                                                     "license": source["license"]})
        state.add("SourceVersion", "", {"source_ref": origin}, fixed=source_ref)
        state.add("Asset", "", {"source_version_ref": source_ref, "sha256": source["asset_sha256"],
                                "ir_run": source["ir_run"]}, fixed=asset_ref)
        sources[family] = (source_ref, asset_ref)
    for row in data["records"]:
        state.add_record(row, sources, data["sources"])
    assert state.members == members
    local.validate_closure(members)
    return originals, local.digest(data)


def trial_rows(members, originals, existing):
    by_target = defaultdict(list)
    for key, member in members.items():
        if key.record_type in {"ReviewDecision", "FieldEvidence"}:
            by_target[Ref.model_validate(member.payload["target_ref"])].append(key)
    evidence, results = {}, []
    for row in existing["rows"]:
        target = Ref.model_validate(row["member_ref"])
        record = members[target]
        review = members[Ref.model_validate(row["review_ref"])].payload
        linked = [Ref.model_validate(item) for item in record.payload["evidence_refs"]]
        assert record.member_role == "current" and target.record_type in KINDS
        assert row["source_key"] == record.payload["source_key"] and len(linked) == row["evidence_count"]
        assert review["target_ref"] == row["member_ref"] and review["upstream_revision"] == row["upstream_revision"]
        assert review["purpose"] == existing["purpose"] == local.PURPOSE
        assert record.payload["source_version_ref"] == row["source_version_ref"]
        closure = set()
        pending = [target, *by_target[target]]
        while pending:
            current = pending.pop()
            if current not in closure:
                closure.add(current)
                pending.extend(refs(local.PAYLOADS[current.record_type].model_validate(members[current].payload)))
        assert {r for r in closure if r.record_type == "SourceVersion"} == {
            Ref.model_validate(row["source_version_ref"])}
        assert {r for r in closure if r.record_type == "Evidence"} == set(linked)
        source, = (members[r].payload for r in closure if r.record_type == "Source")
        family = source["family"]
        assert candidate.REAL_SOURCES[family] == row["source_doi"] == source["doi"]
        assert family == row["source_family"]
        for item in linked:
            payload = members[item].payload
            asset = members[Ref.model_validate(payload["asset_ref"])].payload
            entry = evidence.setdefault(item, {"evidence_ref": describe(item), "asset_ref": payload["asset_ref"],
                                               "source_family": family, "asset_sha256": asset["sha256"],
                                               "locator": payload["locator"], "local_ir_anchor": "verified",
                                               "local_original": originals[family],
                                               "formal_access": "no_approved_recipient_or_resolver_test",
                                               "affected_records": []})
            entry["affected_records"].append(row["member_ref"])
        checks = dict.fromkeys(("exact_revision", "independent_source_review", "deterministic",
                                "evidence_closure", "source_closure"), "supported")
        checks["original_fingerprint_current"] = originals[family] == "reachable_for_existing_catalystkb_operator"
        results.append({"source_key": row["source_key"], "channel": row["channel"], "family": family,
                        "member_ref": row["member_ref"], "source_version_ref": row["source_version_ref"],
                        "role": row["reported_role"], "review_ref": row["review_ref"],
                        "upstream_revision": review["upstream_revision"], "authority_kind": review["authority_kind"],
                        "projection_sha256": review["projection_sha256"], "quality_inputs_purpose": review["purpose"],
                        "quality_runs": [describe(r) | {"run": members[r].payload}
                                         for r in map(Ref.model_validate, review["runs"])],
                        "dependency_counts": dict(Counter(r.record_type for r in closure - {target})),
                        "evidence_refs": [describe(r) for r in linked], "checks": checks,
                        "formal": disposition(release_key(RELEASE), target, required_assets(members, linked), checks,
                                              {}, scope=PURPOSE),
                        "existing_local": {"disposition": "restricted", "use": row["use"],
                                           "reason": row["research_exclusion_reason"]}})
    assert len(results) == len({Ref.model_validate(r["member_ref"]) for r in results}) == 51
    assert set(evidence) == {r for r in members if r.record_type == "Evidence"} and len(evidence) == 87
    return results, list(evidence.values())


def policy_cases(work):
    base = lookup(package_rows(work / "baseline"))
    corrected = lookup(package_rows(work / "corrected"))
    withdrawn = lookup(package_rows(work / "withdrawn"))
    old, = [key for key in base if key.record_type == "ReportedMeasure"]
    new, = [key for key in corrected if key.record_type == "ReportedMeasure"]
    claim, = [key for key in corrected if key.record_type == "ScopedClaim"]
    assert old.id == new.id and old.revision_id != new.revision_id and claim not in withdrawn
    evidence = required_assets(corrected, map(Ref.model_validate, corrected[new].payload["evidence_refs"]))
    claim_evidence = required_assets(corrected, map(Ref.model_validate, corrected[claim].payload["evidence_refs"]))
    checks = dict.fromkeys(("exact_revision", "independent_source_review", "deterministic",
                            "evidence_closure", "source_closure"), "supported") | {"original_fingerprint_current": True}
    corrected_id = release_key(decode((HISTORY / "synthetic-corrected-receipt.json").read_bytes()))
    baseline_id = release_key(decode((HISTORY / "synthetic-baseline-receipt.json").read_bytes()))

    def access_grants(anchors, status="current_reachable", role=ROLE):
        return {anchor: (role, asset, digest, status) for anchor, (asset, digest) in anchors.items()}

    allowed = {"role": ROLE, "role_verified": True, "disclosure_approved": True, "purpose_approved": True,
               "policy_approved": True, "access": access_grants(evidence),
               "decision": (corrected_id, new, POLICY, PURPOSE, ROLE)}
    outcomes = []

    def case(name, expected=None, *, check_updates=None, updates=None, target=new, anchors=evidence,
             scope=PURPOSE, historical=False):
        result = disposition(corrected_id, target, anchors, checks | (check_updates or {}), allowed | (updates or {}),
                             scope=scope, historical=historical)
        assert result == {"disposition": "isolate" if expected else "proposed_release",
                          "reasons": [expected] if expected else []}, (name, result)
        outcomes.append({"case": name, **result})

    case("approved_role_and_corrected_revision")
    case("missing_role", "formal_recipient_role_unverified", updates={"role_verified": False})
    case("wrong_role", "formal_recipient_role_unverified", updates={"role": "local_operator_only"})
    case("locator_field_denied", "formal_field_disclosure_unapproved", updates={"disclosure_approved": False})
    for status in ("denied", "unreachable", "publisher_attestation_only", "expired", "revoked"):
        case(status, "formal_evidence_access_unverified_or_denied", updates={"access": access_grants(evidence, status)})
    case("different_evidence_revision", "formal_evidence_access_unverified_or_denied",
         updates={"access": access_grants(claim_evidence)})
    case("receipt_for_other_role", "formal_evidence_access_unverified_or_denied",
         updates={"access": access_grants(evidence, role="issuer_only")})
    case("asset_fingerprint_mismatch", "formal_evidence_access_unverified_or_denied",
         updates={"access": access_grants({anchor: (asset, "0" * 64) for anchor, (asset, _) in evidence.items()})})
    case("one_of_two_required_anchors_missing", "formal_evidence_access_unverified_or_denied",
         anchors=evidence | claim_evidence)
    case("current_original_unverified", "original_fingerprint_current_unverified",
         check_updates={"original_fingerprint_current": False})
    case("unsupported_source_review", "independent_source_review_not_supported",
         check_updates={"independent_source_review": "unsupported"})
    case("deterministic_failure", "deterministic_not_supported", check_updates={"deterministic": "failed"})
    case("open_evidence_chain", "evidence_closure_not_supported", check_updates={"evidence_closure": "failed"})
    case("indirect_source_outside_scope", "source_closure_not_supported", check_updates={"source_closure": "failed"})
    case("policy_not_approved", "formal_policy_unapproved", updates={"policy_approved": False})
    case("old_decision_after_correction", "formal_decision_missing_or_wrong_binding",
         updates={"decision": (corrected_id, old, POLICY, PURPOSE, ROLE)})
    case("decision_uses_wrong_release", "formal_decision_missing_or_wrong_binding",
         updates={"decision": (baseline_id, new, POLICY, PURPOSE, ROLE)})
    case("decision_uses_local_policy", "formal_decision_missing_or_wrong_binding",
         updates={"decision": (corrected_id, new, local.POLICY, PURPOSE, ROLE)})
    case("training_scope", "formal_use_unapproved_or_outside_policy", scope="training",
         updates={"decision": (corrected_id, new, POLICY, "training", ROLE)})
    claim_grant = {"withdrawn": True, "decision": (corrected_id, claim, POLICY, PURPOSE, ROLE),
                   "access": access_grants(claim_evidence)}
    case("withdrawn_current", "withdrawn_from_current_view", target=claim, anchors=claim_evidence, updates=claim_grant)
    case("withdrawn_history_with_current_grant", target=claim, anchors=claim_evidence, updates=claim_grant, historical=True)
    case("checkpoint_does_not_restore_access_grant", "formal_evidence_access_unverified_or_denied",
         target=claim, anchors=claim_evidence, updates=claim_grant | {"access": {}}, historical=True)
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    started = monotonic()
    frozen = decode((HISTORY / "candidate_verification.json").read_bytes())
    assert frozen["api_calls"] == 0
    archived = {Path(path): files for path, files in frozen["history_hashes_before_and_after"].items()}
    assert all(hashes(path) == files for path, files in archived.items())
    manifest = candidate.Manifest.model_validate_json((PACKAGE / "manifest.json").read_bytes())
    assert candidate.descriptor(str(manifest.release_id), sha(PACKAGE / "manifest.json")) == RELEASE
    assert manifest.contract_version == candidate.VERSION and manifest.purpose == local.PURPOSE
    assert manifest.profile["sources"] == candidate.REAL_SOURCES and not manifest.profile["research_eligible"]
    members = lookup(package_rows(PACKAGE))
    assert len(members) == 546 and members == lookup(package_rows(K5))
    access = decode((PACKAGE / "access.json").read_bytes())
    assert access == candidate.evidence_checks(members)
    originals, projection = verify_frozen_lineage(members)
    existing = decode((HISTORY / "import_receipt.json").read_bytes())
    assert all(existing[k] == v for k, v in RELEASE.items())
    database = Path(existing["catalog"])
    releases, rows = snapshot(database)
    assert decode(dict(releases)[RELEASE["release_id"]]) == {
        k: v for k, v in existing.items() if k not in {"status", "inserted_members"}}
    assert lookup([decode(row[-1]) for row in rows if row[0] == RELEASE["release_id"]]) == members
    work = database.parents[3]
    config = database.parents[2] / "config.yaml"
    restored = Path(frozen["recovery"]["restored"])
    checkpoint = decode((HISTORY / "checkpoint.json").read_bytes())
    synthetic_snapshot = snapshot(restored)
    assert local.digest(synthetic_snapshot) == checkpoint["content_sha256"]
    assert local.digest(snapshot(work / "truncated-copy.sqlite")) != checkpoint["content_sha256"]
    assert all(sha(HISTORY / name) == expected for name, expected in checkpoint["feedback_sha256"].items())
    synthetic_db = database.with_name("synthetic-releases.sqlite")
    assert snapshot(synthetic_db) == synthetic_snapshot
    for name in ("baseline", "corrected", "withdrawn"):
        receipt = decode((HISTORY / f"synthetic-{name}-receipt.json").read_bytes())
        assert receipt["manifest_sha256"] == sha(work / name / "manifest.json")
        assert lookup([decode(r[-1]) for r in synthetic_snapshot[1] if r[0] == receipt["release_id"]]) == lookup(
            package_rows(work / name))
    results, evidence = trial_rows(members, originals, existing)
    cases = policy_cases(work)

    commands = []
    environment = {name: value for name, value in os.environ.items() if name.upper() != "VIRTUAL_ENV"}

    def call(cwd, argv, expected=0, reason=None):
        result = subprocess.run(argv, cwd=cwd, env=environment, capture_output=True, encoding="utf-8")
        assert result.returncode == expected, (argv, result.returncode, result.stderr)
        assert reason is None or reason in result.stderr, result.stderr
        commands.append({"cwd": str(cwd), "argv": argv, "exit": result.returncode, "stderr": result.stderr.strip()})
        return result.stdout

    environments = {}
    for label, root in (("catalystkb", ROOT), ("cat_ai", CAT)):
        call(root, ["uv", "lock", "--check", "--offline"])
        head = call(root, ["git", "rev-parse", "HEAD"]).strip()
        python = decode(call(root, ["uv", "run", "--locked", "--offline", "--no-sync", "python", "-X", "utf8", "-c",
                                    "import json, sys; print(json.dumps(dict(python=sys.version, executable=sys.executable)))"]))
        module = root / "src" / ("catalyst_ai" if label == "cat_ai" else "catalystkb")
        code_hash = local.digest({p.relative_to(module).as_posix(): sha(p) for p in module.rglob("*.py")})
        environments[label] = python | {"git_head": head, "lock_sha256": sha(root / "uv.lock"),
                                       "source_sha256": code_hash,
                                       "source_matches_archived_run": code_hash == frozen["versions"][label]["source_sha256"]}
    command = ["uv", "run", "--locked", "--offline", "--no-sync", "catalyst-ai", "--config", str(config),
               "ingest", "--adapter", "catalystkb-local", "--dry-run", "--input"]
    positive = decode(call(CAT, [*command, str(PACKAGE), "--purpose", local.PURPOSE]))
    assert positive["status"] == "dry_run" and positive["rows"] == existing["rows"]
    call(CAT, [*command, str(PACKAGE), "--purpose", PURPOSE], 1, "requires explicit --purpose")
    inaccessible = work / "unreachable_evidence"
    call(CAT, [*command, str(inaccessible), "--purpose", "synthetic_only", "--fixture-manifest-sha256",
               sha(inaccessible / "manifest.json")], 1, "evidence is inaccessible")
    assert snapshot(database) == (releases, rows) and snapshot(synthetic_db) == synthetic_snapshot
    assert all(hashes(path) == files for path, files in archived.items())
    report = {"candidate": RELEASE | {"contract_version": manifest.contract_version, "members": len(members),
                                      "files_including_manifest": archived[PACKAGE]},
              "policy": POLICY, "policy_sha256": sha(HISTORY.parent / "production_admission_policy.md"),
              "frozen_projection_sha256": projection, "local_original_access": originals,
              "formal_role": {"proposed": ROLE, "approved": False, "access_test_with_role": "blocked"},
              "summary": {"formal": dict(Counter(r["formal"]["disposition"] for r in results)),
                          "existing_local": dict(Counter(r["existing_local"]["disposition"] for r in results)),
                          "evidence": dict(Counter(r["source_family"] for r in evidence)),
                          "rows_by_family_and_channel": dict(Counter(f"{r['family']}/{r['channel']}" for r in results))},
              "rows": results, "evidence": evidence, "policy_cases_synthetic": cases,
              "historical_checkpoint": checkpoint, "historical_verification_sha256": sha(HISTORY / "candidate_verification.json"),
              "cat_ai_readback_and_dry_run": True, "unchanged_packages_and_catalogs": True,
              "commands": commands, "environments": environments, "python": sys.executable, "api_calls": 0,
              "elapsed_seconds": round(monotonic() - started, 2)}
    with args.output.open("xb") as stream:
        stream.write(encoded(report))
    print(encoded(report["summary"]).decode().strip())


if __name__ == "__main__":
    main()
