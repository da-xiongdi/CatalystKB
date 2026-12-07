"""Freeze the authorized, single-account M4 query admission as a separate bundle."""

from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from os.path import abspath
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from catalystkb import release_candidate as candidate, release_local as local
from catalystkb.contracts import Ref
from catalystkb.offline import decode, encoded, fingerprint, is_link


VERSION = "0.4-m4-query"
PURPOSE = "structured_source_query"
SCOPE = "m4-a01-a03-formal-local"
POLICY = "m4-production-admission-draft-0.1"
POLICY_SHA256 = "969f1a8909f231d114115edfb05df2936b115692e00c8344fd9e131af64e3a9e"
AUTHORIZATION = "docs/decision_log.md#m4-同账号正式只读查询授权"
ACCESS_EVIDENCE_SHA256 = "191c03923cf4bfd2710f7d6d2fc3b3c884eb4224ad2640491430ea1d9fc1735a"
BASELINE_ID = "06700027-ddfc-5ada-918f-2c30cfe44e51"
BASELINE_SHA256 = "02db1b2aac8bc22e019aceb28e5e7e41f976e906b026d89430ecf61bb9eca2be"
BASELINE = ".catalystkb/m4-candidate-20261204-v2/package"
RESTRICTIONS = ["same_account_local_read_only", "no_features_training_evaluation"]


def authorized_account(root):
    artifacts = root / "artifacts/K5/M4"
    if fingerprint((artifacts / "production_admission_policy.md").read_bytes())["sha256"] != POLICY_SHA256:
        raise ValueError("approved production policy changed")
    proof_bytes = (artifacts / "same_account_access_20261204.json").read_bytes()
    if fingerprint(proof_bytes)["sha256"] != ACCESS_EVIDENCE_SHA256:
        raise ValueError("approved same-account access evidence changed")
    proof = decode(proof_bytes)
    try:
        sid = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                              "[Security.Principal.WindowsIdentity]::GetCurrent().User.Value"],
                             capture_output=True, encoding="utf-8", timeout=20, check=False)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("current Windows account check timed out") from exc
    account = sha256((BASELINE_SHA256 + ":" + sid.stdout.strip()).encode()).hexdigest()
    if sid.returncode or not sid.stdout.strip().startswith("S-1-") or (
        account != proof["account_sid_digest_bound_to_manifest"]
    ):
        raise ValueError("current Windows account differs from the approved local role")
    return account


def build(root, destination):
    """Open the registered originals and admit the exact previously reviewed members."""
    destination = Path(abspath(destination))
    workspace = root.resolve()
    if not destination.is_relative_to(workspace) or not destination.resolve().is_relative_to(workspace):
        raise ValueError("formal admission output must be within the CatalystKB workspace")
    if destination.exists() or is_link(destination):
        raise ValueError("formal admission output must be a new directory")
    account = authorized_account(root)
    baseline, baseline_files, members = candidate.trusted_candidate(root)
    local.compare_package(root / BASELINE, baseline_files)
    parent = candidate.descriptor(baseline["release_id"], fingerprint(baseline_files["manifest.json"])["sha256"])
    if parent != candidate.descriptor(BASELINE_ID, BASELINE_SHA256):
        raise ValueError("production admission parent differs from the authorized candidate")
    decisions = []
    for member in members.values():
        if member.record_type != "ReviewDecision":
            continue
        prior = local.ReviewDecision.model_validate(member.payload)
        record = members[prior.target_ref]
        if record.member_role != "current":
            raise ValueError("only a current scientific revision can be admitted")
        decisions.append({"target_ref": prior.target_ref.model_dump(mode="json"),
                          "review_ref": local.reference(member).model_dump(mode="json"),
                          "source_version_ref": record.payload["source_version_ref"],
                          "projection_sha256": prior.projection_sha256,
                          "evidence_refs": record.payload["evidence_refs"], "runs": member.payload["runs"],
                          "policy": POLICY, "purpose": PURPOSE, "authorization": AUTHORIZATION,
                          "disposition": "release", "reasons": [], "restrictions": RESTRICTIONS})
    if Counter(row["target_ref"]["record_type"] for row in decisions) != {"ReportedMeasure": 32, "ScopedClaim": 19}:
        raise ValueError("production admission must cover exactly the authorized cohort")
    if {Ref.model_validate(row["target_ref"]) for row in decisions} != {
        ref for ref, member in members.items() if member.member_role == "current"
    }:
        raise ValueError("production decisions do not uniquely cover all current revisions")
    decisions.sort(key=lambda row: (row["target_ref"]["record_type"], row["target_ref"]["id"]))
    body = encoded(decisions)
    attributes = {"contract_version": VERSION, "purpose": PURPOSE, "scope": SCOPE, "previous": parent,
                  "policy": POLICY, "policy_sha256": POLICY_SHA256, "authorization": AUTHORIZATION,
                  "account_sha256": account, "files": [dict(path="admissions.json", **fingerprint(body))]}
    manifest = attributes | {"release_id": str(local.identity("m4-formal-query", local.digest(attributes)))}
    files = {"admissions.json": body, "manifest.json": encoded(manifest)}
    identity = candidate.descriptor(manifest["release_id"], fingerprint(files["manifest.json"])["sha256"])
    access = decode(baseline_files["access.json"])
    asset_count = sum(ref.record_type == "Asset" for ref in members)
    if len(access) != 87 or asset_count != 2:
        raise ValueError("formal access checks differ from the approved original and evidence scope")
    receipt = identity | {"account_sha256": account, "baseline": parent, "policy_sha256": POLICY_SHA256,
                          "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          "resolved_evidence": access, "asset_count": asset_count}
    receipt_bytes = encoded(receipt)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix=".m4-formal-") as temporary:
        stage = Path(temporary) / "admission"
        package = stage / "package"
        package.mkdir(parents=True)
        for name, content in files.items():
            (package / name).write_bytes(content)
        (stage / "access-receipt.json").write_bytes(receipt_bytes)
        local.compare_package(package, files)
        stage.rename(destination)
    return identity | {"purpose": PURPOSE, "admitted": len(decisions), "evidence": len(access),
                       "receipt_sha256": fingerprint(receipt_bytes)["sha256"], "account_sha256": account}
