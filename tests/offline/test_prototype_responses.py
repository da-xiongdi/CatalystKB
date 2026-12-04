"""Synthetic transport tests exercise the private CLI without network access."""
from copy import deepcopy
from pathlib import Path

import pytest

from catalystkb.cli import main
from catalystkb.offline import decode, encoded, offline_network
from catalystkb import prototype_responses as responses


def candidate(src, kind, facts, origin="author"):
    return {"anchor": src, "kind": kind, "origin": origin, "stance": "descriptive",
            "facts": [{"key": key, "src": src, "col": col, "quote": quote} for key, col, quote in facts]}


EXPERIMENTS = [
    candidate("t1", "experiment", [("sample", 0, "shared label"), ("condition", 1, "2 MPa")]),
    candidate("t2", "experiment", [("sample", 0, "shared label"), ("condition", 1, "5 MPa")]),
]
CLAIMS = [candidate("st", "claim", [("subject", None, "Sample"), ("claim", None, "Sample declined")])]
SECOND_CLAIM = "Sample recovered after treatment"
TWO_CLAIMS = CLAIMS + [candidate("st", "claim", [("subject", None, "Sample"), ("claim", None, SECOND_CLAIM)])]
SCOPED_CLAIMS = [{**row, "facts": [{**fact, "start": (index * 17 if fact["key"] == "subject" else None)}
                                    for fact in row["facts"]]} for index, row in enumerate(TWO_CLAIMS)]


def envelope(value, **updates):
    return encoded({
        "id": "resp_mock", "status": "completed", "service_tier": "default", "model": responses.MODEL,
        "reasoning": {"effort": "medium"},
        "usage": {"input_tokens": 2000, "output_tokens": 400,
                  "input_tokens_details": {"cached_tokens": 20, "cache_write_tokens": 40},
                  "output_tokens_details": {"reasoning_tokens": 100}},
        "output": [{"type": "message", "content": [{"type": "output_text", "text": encoded(value).decode()}]}],
    } | updates)


def review(body, *, omit_second=False):
    payload = decode(body["input"])
    source = payload["source"]
    candidates = payload["candidates"]
    checks = []
    for src in source:
        refs = [index for index, row in enumerate(candidates) if row[0] == src]
        status = "covered" if refs else ("omission" if src == "t2" and candidates[0][1] == "experiment"
                                         else "context_only")
        checks.append({"src": src, "status": status, "refs": refs})
    result = {"sources": checks, "candidates": [{"row": index, "status": "supported", "refs": [row[0]], "issues": []}
                                               for index, row in enumerate(candidates)]}
    if "claims" in body["text"]["format"]["schema"]["properties"]:
        claims = []
        for index, row in enumerate(candidates):
            _, src, col, start, end = next(fact for fact in row[4] if fact[0] == "claim")
            claims.append({"src": src, "col": col, "quote": source[src][-1][start:end],
                           "status": "covered", "row": index, "reason": None})
        if omit_second:
            claims.append({"src": "st", "col": None, "quote": SECOND_CLAIM,
                           "status": "omission", "row": None, "reason": None})
            next(item for item in checks if item["src"] == "st")["status"] = "omission"
        if body["text"]["format"]["name"] == "ScopedReview":
            by_span = {tuple(item["span"]): item["evidence_id"] for item in payload.get("source_inventory", [])}
            for claim in claims:
                text = source[claim["src"]][-1]
                start = text.index(claim["quote"])
                evidence_id = by_span.get((claim["src"], None, start, start + len(claim["quote"])))
                claim.update(evidence_id=evidence_id, conditions=[], origin="author")
        result["claims"] = claims
    return result


@pytest.fixture
def pilot(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    fragment_text = {"t1": ["shared label", "2 MPa"], "t2": ["shared label", "5 MPa"],
                     "st": f"Sample declined. {SECOND_CLAIM}."}
    manifest = {"ir_run": "mock", "lineage": {"A04": {"asset_ref": {"revision_id": "synthetic"}}},
                "fragments": {src: {"asset": "A04", "page": 11, "block": f"#/{src}", "row": None,
                                    "text": text, "record_id": src} for src, text in fragment_text.items()}}
    monkeypatch.setattr(responses, "freeze_payload", lambda root, ir: manifest)
    with offline_network():
        assert main(["prototype-responses", "freeze", "mock"]) == 0
        yield responses.Pilot(Path.cwd())


def authorize(pilot, monkeypatch):
    permit = {"manifest_sha256": pilot.manifest()[1], "region": "global", "retention": "standard",
              "project": "proj_synthetic", "account_evidence": "mock", "retention_evidence": "mock",
              "region_evidence": "mock"}
    pilot.path("project.json").write_bytes(encoded(permit))
    monkeypatch.setenv("OPENAI_PROJECT_ID", "proj_synthetic")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-secret")


def test_six_step_cli_omission_revision_and_replay(pilot, monkeypatch, capsys):
    authorize(pilot, monkeypatch)
    calls = []

    def transport(host, project, secret, raw, request):
        assert host == "api.openai.com" and project == "proj_synthetic" and secret == "synthetic-secret"
        body = decode(raw)
        assert body["model"] == responses.MODEL and body["reasoning"] == {"effort": "medium"}
        assert body["max_output_tokens"] == 3000 and body["store"] is False and body["service_tier"] == "default"
        assert "synthetic-secret" not in raw.decode()
        assert "previous_response_id" not in body
        calls.append(request)
        if request.endswith(("-verify", "-reverify")):
            assert "review" not in decode(body["input"])
            value = review(body)
        elif request.endswith("k2-extract"):
            value = {"rows": EXPERIMENTS[:1]}
        elif request.endswith("k3-extract"):
            value = {"rows": SCOPED_CLAIMS[:1]}
        else:
            assert decode(body["input"])["review"]["sources"] == [["t2", "omission", []]]
            value = {"rows": EXPERIMENTS}
        return 200, "req_mock", envelope(value)

    monkeypatch.setattr(responses, "openai_transport", transport)
    for step, expected in zip(responses.STEPS, (2, 0, 2, 0, 0, 0), strict=True):
        extra = ["--target", "k2"] if step == "correct" else []
        assert main(["prototype-responses", "send", step, *extra]) == expected
    assert main(["prototype-responses", "send", "reverify"]) == 1
    capsys.readouterr()
    assert main(["prototype-responses", "report"]) == 0
    report = decode(capsys.readouterr().out)
    steps = report["steps"]
    assert len(calls) == report["reserved"] == 6
    assert steps["k2-extract"]["check"]["missing_rows"] == ["t2"]
    assert steps["k2-verify"]["check"]["source_status"]["omission"] == 1
    assert steps["reverify"]["reservation"]["response_link"] == steps["correct"]["revision"]
    assert steps["correct"]["check"]["record_ids"] == ["t1", "t2"]
    assert steps["reverify"]["telemetry"]["estimated_cost_usd"] == "0.0003992"
    assert steps["reverify"]["failed"] is False
    assert report["channels"] == {"k2": "verified", "k3": "verified"}
    pilot.path("k2-extract.response.json").write_bytes(b"{}")
    assert main(["prototype-responses", "report"]) == 1


def test_k3_cli_revisits_source_claim_omitted_from_a_covered_paragraph(pilot, monkeypatch, capsys):
    authorize(pilot, monkeypatch)
    omitted_span = ["st", None, 17, 17 + len(SECOND_CLAIM)]

    def transport(host, project, secret, raw, request):
        body = decode(raw)
        payload = decode(body["input"])
        if request.endswith("k2-extract"):
            value = {"rows": EXPERIMENTS}
        elif request.endswith("k3-extract"):
            value = {"rows": SCOPED_CLAIMS[:1]}
        elif request.endswith("k3-verify"):
            assert "source_inventory" not in payload
            value = review(body, omit_second=True)
        elif request.endswith("-correct"):
            gap, = payload["review"]["claims"]
            assert gap["span"] == omitted_span and gap["status"] == "omission"
            value = {"rows": SCOPED_CLAIMS}
        else:
            if request.endswith("-reverify"):
                assert "review" not in payload
                assert [item["span"] for item in payload["source_inventory"]] == [["st", None, 0, 15], omitted_span]
            value = review(body)
        return 200, "req_mock", envelope(value)

    monkeypatch.setattr(responses, "openai_transport", transport)
    for step, expected in zip(responses.STEPS, (0, 0, 0, 2, 0, 0), strict=True):
        extra = ["--target", "k3"] if step == "correct" else []
        assert main(["prototype-responses", "send", step, *extra]) == expected
    capsys.readouterr()
    assert main(["prototype-responses", "report"]) == 0
    report = decode(capsys.readouterr().out)
    assert report["channels"] == {"k2": "verified", "k3": "verified"}
    assert report["steps"]["k3-verify"]["check"]["claim_status"] == {"covered": 1, "omission": 1}
    assert report["steps"]["reverify"]["check"]["claim_status"] == {"covered": 2}
    assert report["steps"]["reverify"]["check"]["missing_source_inventory"] == []


@pytest.mark.parametrize("policy", [None, responses.K3_COVERAGE])
def test_old_reservation_replays_fragment_review(pilot, monkeypatch, policy):
    authorize(pilot, monkeypatch)

    def transport(host, project, secret, raw, request):
        body = decode(raw)
        return 200, "req_mock", envelope(review(body) if request.endswith("-verify") else {"rows": CLAIMS})

    with monkeypatch.context() as legacy:
        legacy.setattr(responses, "coverage_policy", lambda channel, stage: policy if stage == "verify" else None)
        assert not pilot.send("k3-extract", transport=transport)["check"]["failed"]
        result = pilot.send("k3-verify", transport=transport)
    assert not result["check"]["failed"]
    assert result["reservation"].get("coverage_policy") == policy
    assert pilot.report()["steps"]["k3-verify"]["check"] == result["check"]


def test_k3_coverage_locates_a_repeated_literal_in_the_selected_claim_span():
    text = "Sample declined in air. Sample declined in argon."
    manifest = {"fragments": {"st": {"text": text, "record_id": "synthetic"}}}
    supported = candidate("st", "claim", [
        ("subject", None, "Sample"), ("claim", None, "Sample declined"), ("condition", None, "in argon")
    ])
    prior = {"result": {"rows": [supported]}, "check": {"failed": False}}
    result = {
        "candidates": [{"row": 0, "status": "supported", "issues": [], "refs": ["st"]}],
        "sources": [{"src": "st", "status": "omission", "refs": [0]}],
        "claims": [
            {"src": "st", "col": None, "quote": "Sample declined in air", "status": "omission",
             "row": None, "reason": None},
            {"src": "st", "col": None, "quote": "Sample declined in argon", "status": "covered",
             "row": 0, "reason": None},
        ],
    }
    check = responses.validate_result(manifest, "k3", "verify", result, prior, coverage=responses.K3_COVERAGE)
    assert check["claim_status"] == {"covered": 1, "omission": 1}
    mismatch = deepcopy(result)
    mismatch["sources"][0]["status"] = "covered"
    with pytest.raises(responses.PilotError, match="differs from claim inventory"):
        responses.validate_result(manifest, "k3", "verify", mismatch, prior, coverage=responses.K3_COVERAGE)
    unresolved = deepcopy(result)
    unresolved["claims"][0].update(status="unresolved", reason="missing_scope")
    unresolved["sources"][0]["status"] = "unresolved"
    check = responses.validate_result(manifest, "k3", "verify", unresolved, prior, coverage=responses.K3_COVERAGE)
    assert check["failed"] and check["claim_status"] == {"covered": 1, "unresolved": 1}
    unresolved["claims"][0]["reason"] = None
    with pytest.raises(responses.PilotError, match="invalid source claim evidence reason"):
        responses.validate_result(manifest, "k3", "verify", unresolved, prior, coverage=responses.K3_COVERAGE)


def test_scoped_review_requires_attribution_and_preserves_unknown():
    text = "The reference [7] reported Sample declined."
    manifest = {"fragments": {"st": {"text": text, "record_id": "synthetic"}}}
    row = deepcopy(SCOPED_CLAIMS[0])
    row["facts"][0]["start"] = None
    row["origin"] = "cited"
    result = {
        "candidates": [{"row": 0, "status": "supported", "issues": [], "refs": ["st"]}],
        "sources": [{"src": "st", "status": "covered", "refs": [0]}],
        "claims": [{"src": "st", "col": None, "quote": text, "status": "covered", "row": 0, "reason": None,
                    "evidence_id": None, "conditions": [], "origin": "cited"}],
    }

    def verify():
        prior = {"result": {"rows": [row]}, "check": {"failed": False}}
        return responses.validate_result(manifest, "k3", "verify", result, prior, coverage=responses.K3_SCOPED)

    with pytest.raises(responses.PilotError, match="lacks an attribution literal"):
        verify()
    row["facts"].append({"key": "reference", "src": "st", "col": None, "quote": "[7]", "start": None})
    assert verify()["claim_status"] == {"covered": 1}
    row["origin"] = "unknown"
    result["claims"][0]["origin"] = "unknown"
    with pytest.raises(responses.PilotError, match="claim evidence or attribution"):
        verify()
    result["claims"][0].update(status="unresolved", row=None, reason="ambiguous_evidence")
    result["candidates"][0].update(status="unresolved", issues=["origin"])
    result["sources"][0].update(status="unresolved", refs=[])
    assert verify()["claim_status"] == {"unresolved": 1}


def test_preflight_and_transport_timeout_stay_isolated(pilot, monkeypatch):
    def timeout(*args):
        raise TimeoutError

    monkeypatch.setattr(responses, "openai_transport", timeout)
    assert main(["prototype-responses", "send", "k2-extract"]) == 1
    assert pilot.report()["reserved"] == 0
    authorize(pilot, monkeypatch)
    monkeypatch.setattr(responses, "INPUT_LIMIT", 1)
    assert main(["prototype-responses", "send", "k2-extract"]) == 1
    assert pilot.report()["reserved"] == 0
    monkeypatch.setattr(responses, "INPUT_LIMIT", 8000)
    assert main(["prototype-responses", "send", "k2-extract"]) == 2
    assert main(["prototype-responses", "send", "k2-verify"]) == 1
    assert main(["prototype-responses", "send", "k2-extract"]) == 1
    assert pilot.send("k3-extract", transport=lambda *args: (
        200, None, envelope({"rows": SCOPED_CLAIMS[:1]})))["error"] is None
    report = pilot.report()
    assert report["reserved"] == 2
    assert report["steps"]["k2-extract"]["error"] == "transport_failure"
    assert report["steps"]["k3-extract"]["failed"] is False
    assert main(["prototype-responses", "report"]) == 2


def test_schema_science_checks_and_incomplete_response(pilot):
    manifest, _ = pilot.manifest()

    def parse(raw):
        return responses.parse_response(raw, manifest, "k2", "extract", None, 1)

    bad = deepcopy(EXPERIMENTS)
    bad[1]["facts"][1]["quote"] = "2 MPa"
    assert parse(envelope({"rows": bad}))["error"] == "fact quote outside frozen fragment"
    assert parse(envelope({"rows": EXPERIMENTS * 2}))["error"] == "duplicate candidate identity"
    assert parse(envelope({"rows": EXPERIMENTS, "extra": True}))["error"] == "invalid_response_schema_or_usage"
    assert parse(envelope({"rows": EXPERIMENTS}, status="incomplete"))["error"] == "response_incomplete_or_failed"
    actual = parse(envelope({"rows": EXPERIMENTS}))
    incomplete = {"sources": [], "candidates": []}
    evaluation = responses.parse_response(envelope(incomplete), manifest, "k2", "verify", actual, 1)
    assert evaluation["error"] == "review denominator mismatch"
    usage = decode(envelope({"rows": EXPERIMENTS}))["usage"]
    usage["output_tokens"] = 3001
    assert parse(envelope({"rows": EXPERIMENTS}, usage=usage))["error"] == "token_limit_violation"


def test_interrupt_spends_one_slot_and_does_not_block_sibling(pilot, monkeypatch):
    authorize(pilot, monkeypatch)

    def interrupted(*args):
        raise KeyboardInterrupt

    monkeypatch.setattr(responses, "openai_transport", interrupted)
    assert main(["prototype-responses", "send", "k2-extract"]) == 130
    assert main(["prototype-responses", "send", "k2-extract"]) == 1
    assert main(["prototype-responses", "report"]) == 2
    assert pilot.report()["steps"]["k2-extract"]["error"] == "interrupted_after_reservation"
    assert pilot.send("k3-extract", transport=lambda *args: (
        200, None, envelope({"rows": SCOPED_CLAIMS[:1]})))["error"] is None
