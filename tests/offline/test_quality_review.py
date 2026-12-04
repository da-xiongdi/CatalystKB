import pytest

from catalystkb.quality_review import check, decide


@pytest.fixture()
def candidate():
    return {"id": "candidate", "source_revision": "source-1", "evidence": [{"id": "locator-1"}], "value": "5"}


def findings(candidate, source_state="supported", deterministic_state="supported"):
    return [
        check(candidate, "source_review", source_state, "a" * 64),
        check(candidate, "deterministic", deterministic_state, "b" * 64),
    ]


def test_local_release_requires_both_checks_on_current_revision(candidate):
    checks = findings(candidate)
    assert decide(candidate, checks)["disposition"] == "release"

    for changed in (candidate | {"value": "6"}, candidate | {"source_revision": "source-2"}):
        decision = decide(changed, checks)
        assert decision["disposition"] == "isolate"
        assert decision["target_revision"] != checks[0]["target_revision"]
    assert decide(candidate, checks, purpose="formal_release")["disposition"] == "isolate"


@pytest.mark.parametrize(
    ("source_state", "deterministic_state", "expected"),
    [("unsupported", "supported", "reject"), ("supported", "unsupported", "reject"),
     ("unknown", "supported", "isolate"), ("supported", "failed", "isolate")],
)
def test_negative_unknown_and_failed_states(candidate, source_state, deterministic_state, expected):
    assert decide(candidate, findings(candidate, source_state, deterministic_state))["disposition"] == expected


def test_missing_duplicate_or_same_run_cannot_release(candidate):
    source, deterministic = findings(candidate)
    assert decide(candidate, [source])["disposition"] == "isolate"
    assert decide(candidate, [source, deterministic, source])["disposition"] == "isolate"
    assert decide(candidate, [source, deterministic | {"run_sha256": "a" * 64}])["disposition"] == "isolate"
    assert decide(candidate, [source, deterministic | {"run_sha256": "invalid"}])["disposition"] == "isolate"


def test_candidate_without_replayable_evidence_remains_isolated(candidate):
    stripped = candidate | {"evidence": []}
    assert decide(stripped, findings(stripped))["disposition"] == "isolate"
