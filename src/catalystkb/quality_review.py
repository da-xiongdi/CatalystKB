"""Revision-bound decisions for the K4 local exploration pilot."""

from catalystkb.document_ir import _sha256
from catalystkb.offline import encoded


POLICY = "k4-local-exploration-0.1"
PURPOSE = "local_exploration"
CHECKS = {"source_review", "deterministic"}
STATES = {"supported", "unsupported", "unknown", "failed"}


def valid_digest(value):
    return (isinstance(value, str) and len(value) == 64
            and all(character in "0123456789abcdef" for character in value))


def revision(candidate):
    return _sha256(encoded(candidate))


def check(candidate, kind, state, run_sha256, *, reasons=()):
    if kind not in CHECKS or state not in STATES:
        raise ValueError("unknown review check or state")
    if not valid_digest(run_sha256):
        raise ValueError("invalid check run fingerprint")
    return {
        "kind": kind, "state": state, "run_sha256": run_sha256,
        "target_revision": revision(candidate), "source_revision": candidate["source_revision"],
        "purpose": PURPOSE, "reasons": list(reasons),
    }


def decide(candidate, checks, *, purpose=PURPOSE):
    """Evaluate the current revision, keeping historical checks usable for replay."""
    candidate_revision = revision(candidate)
    reasons = []
    by_kind = {}
    for finding in checks:
        kind = finding["kind"]
        if kind not in CHECKS or kind in by_kind:
            reasons.append("missing_or_ambiguous_check")
            continue
        by_kind[kind] = finding
        if (finding["target_revision"] != candidate_revision
                or finding["source_revision"] != candidate["source_revision"]
                or finding["purpose"] != purpose
                or finding["state"] not in STATES
                or not valid_digest(finding.get("run_sha256"))):
            reasons.append("check_scope_or_revision_mismatch")
    if by_kind.keys() != CHECKS:
        reasons.append("missing_or_ambiguous_check")
    elif len({row.get("run_sha256") for row in by_kind.values() if valid_digest(row.get("run_sha256"))}) != len(CHECKS):
        reasons.append("checks_require_distinct_runs")
    if purpose != PURPOSE:
        reasons.append("purpose_outside_policy")
    if not candidate.get("evidence"):
        reasons.append("missing_evidence")
    if reasons:
        disposition = "isolate"
    elif any(row["state"] == "unsupported" for row in by_kind.values()):
        disposition = "reject"
    elif all(row["state"] == "supported" for row in by_kind.values()):
        disposition = "release"
    else:
        disposition = "isolate"
    return {
        "policy": POLICY, "purpose": purpose, "target_revision": candidate_revision,
        "source_revision": candidate["source_revision"], "disposition": disposition,
        "reasons": sorted(set(reasons)), "checks": list(by_kind.values()),
    }
