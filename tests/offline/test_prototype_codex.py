from copy import deepcopy

import pytest

from catalystkb import prototype_codex
from catalystkb.offline import decode, encoded, offline_network
from catalystkb.prototype_codex import CodexPilot


def test_named_codex_run_cannot_drop_a_known_omission_during_reverification(tmp_path, monkeypatch):
    # Create an archived 0.3 task graph, then replay under the current defaults.
    current_policy = prototype_codex.coverage_policy
    monkeypatch.setattr(prototype_codex, "coverage_policy", lambda channel, stage:
                        prototype_codex.K3_COVERAGE if stage in {"verify", "correct"} else None)
    monkeypatch.chdir(tmp_path)
    paragraph = "Activity fell. Products changed."
    monkeypatch.setattr(prototype_codex.Pilot, "manifest", lambda self: ({
        "lineage": {"A04": {"asset_ref": {"revision_id": "synthetic"}}},
        "fragments": {"p": {"asset": "A04", "page": 11, "block": "#/text", "row": None,
                            "text": paragraph, "record_id": "anchor"}},
    }, prototype_codex.MANIFEST))
    candidate = {"anchor": "p", "kind": "claim", "origin": "author", "stance": "descriptive", "facts": [
        {"key": "subject", "src": "p", "col": None, "quote": "Activity"},
        {"key": "claim", "src": "p", "col": None, "quote": "Activity fell"},
    ]}
    base = {
        "candidates": [{"row": 0, "status": "supported", "refs": ["p"], "issues": []}],
        "sources": [{"src": "p", "status": "covered", "refs": [0]}],
        "claims": [{"src": "p", "col": None, "quote": "Activity fell",
                    "status": "covered", "row": 0, "reason": None}],
    }
    missed = {"src": "p", "col": None, "quote": "Products changed",
              "status": "omission", "row": None, "reason": None}
    with offline_network():
        run = "k3-coverage"
        pilot = CodexPilot(tmp_path, run)

        def stage(step, result):
            assert prototype_codex.main(["stage", "k3", step, "--run", run]) == 0
            pilot.path(f"k3-{step}.result.json").write_bytes(encoded(result))

        def replay(step):
            return prototype_codex.main(["replay", "k3", step, "--run", run])

        stage("extract", {"rows": [candidate]})
        source_review = base | {"sources": [{"src": "p", "status": "omission", "refs": [0]}],
                                "claims": base["claims"] + [missed]}
        stage("verify", source_review)
        assert replay("verify") == 2
        assert pilot.replay("k3", "verify")["check"]["claim_status"] == {"covered": 1, "omission": 1}
        invalid = source_review | {"claims": base["claims"] + [missed | {"status": "covered", "row": 0}]}
        pilot.path("k3-verify.result.json").write_bytes(encoded(invalid))
        with pytest.raises(ValueError, match="distinct supported candidate"):
            pilot.replay("k3", "verify")
        pilot.path("k3-verify.result.json").write_bytes(encoded(source_review))
        stage("correct", {"rows": [candidate]})
        stage("reverify", base)
        assert replay("reverify") == 2
        missing = pilot.replay("k3", "reverify")["check"]["missing_source_inventory"]
        assert missing == [["p", None, 15, 31]]
        stage("correct2", {"rows": [candidate]})
        correction = decode(pilot.path("k3-correct2.task.json").read_bytes())
        assert correction["payload"]["review"]["claims"] == [missing[0] + ["unchecked", None]]
        stage("reverify2", base)
        monkeypatch.setattr(prototype_codex, "coverage_policy", current_policy)
        assert replay("reverify2") == 2
        assert pilot.replay("k3", "reverify2")["check"]["missing_source_inventory"] == missing


def test_staged_codex_review_binds_candidate_revision_and_excludes_review_context(tmp_path, monkeypatch):
    monkeypatch.setattr(prototype_codex, "coverage_policy", lambda channel, stage: None)
    monkeypatch.setattr(prototype_codex.Pilot, "manifest", lambda self: ({
        "lineage": {"A04": {"asset_ref": {"revision_id": "synthetic"}}},
        "fragments": {"st": {"asset": "A04", "page": 11, "block": "#/text", "row": None,
                             "text": "Sample declined", "record_id": "anchor"}},
    }, prototype_codex.MANIFEST))
    with offline_network():
        pilot = CodexPilot(tmp_path)
        (tmp_path / ".catalystkb").mkdir()
        pilot.stage("k3", "extract")
        row = {"anchor": "st", "kind": "claim", "origin": "author", "stance": "negative", "facts": [
            {"key": "subject", "src": "st", "col": None, "quote": "Sample"},
            {"key": "claim", "src": "st", "col": None, "quote": "Sample declined"},
        ]}
        result = pilot.path("k3-extract.result.json")
        result.write_bytes(encoded({"rows": [row]}))
        parent = pilot.replay("k3", "extract")["revision_sha256"]
        first = pilot.stage("k3", "verify")
        assert pilot.stage("k3", "verify") == first
        task = decode(pilot.path("k3-verify.task.json").read_bytes())
        assert task["parents"] == [parent]
        assert set(task["payload"]) == {"revisions", "source", "candidates"}
        assert task["payload"]["candidates"][0][4][1][-2:] == [0, 15]
        pilot.stage("k3", "align")
        row["stance"] = "mixed"
        pilot.path("k3-align.result.json").write_bytes(encoded({"rows": [row]}))
        assert pilot.stage("k3", "verify") == first
        result.write_bytes(encoded({"rows": [row]}))
        with pytest.raises(ValueError, match="initial candidate fingerprint mismatch"):
            pilot.stage("k3", "verify")


def test_scoped_k3_claims_keep_conditions_and_cited_evidence_across_reverification(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    original_quote = "The catalyst remained active."
    texts = {"p": original_quote + " The log repeated catalyst remained active.",
             "air": "measured in air", "argon": "measured in argon",
             "gap": "The initial phase might persist."}
    monkeypatch.setattr(prototype_codex.Pilot, "manifest", lambda self: ({
        "lineage": {"A04": {"asset_ref": {"revision_id": "synthetic"}}},
        "fragments": {key: {"asset": "A04", "page": 11, "block": f"#/{key}", "row": None,
                            "text": text, "record_id": key} for key, text in texts.items()},
    }, prototype_codex.MANIFEST))
    run = "scoped-regression"
    pilot = CodexPilot(tmp_path, run)

    def ev(src, quote):
        return {"src": src, "col": None, "quote": quote}

    def fact(key, src, quote, start=None):
        return ev(src, quote) | {"key": key, "start": start}

    def store(step, result):
        pilot.path(f"k3-{step}.result.json").write_bytes(encoded(result))

    with offline_network():
        command = ["--run", run]
        prototype_codex.main(["stage", "k3", "census", *command])
        assert set(decode(pilot.path("k3-census.task.json").read_bytes())["payload"]) == {"family", "source"}
        targets = [ev("p", original_quote) | {"id": src, "subject": "catalyst", "meaning": "retained activity",
                   "conditions": [ev(src, texts[src])], "origin": "author", "stance": "supportive",
                   "status": "known", "reason": None} for src in ("air", "argon")]
        targets.append(ev("gap", texts["gap"]) | {"id": "phase", "subject": "initial phase", "meaning": "phase",
                       "conditions": [], "origin": "unknown", "stance": "unknown", "status": "unknown",
                       "reason": "identity unavailable"})
        store("census", {"family": "M2", "claims": targets, "unchecked": [], "scope_notes": []})
        assert prototype_codex.main(["seal", "k3", "census", *command]) == 0
        census = pilot.census_lock()
        locked = census["check"]["claim_evidence"]
        assert len({entry["evidence_id"] for entry in locked}) == 3
        prototype_codex.main(["stage", "k3", "extract", *command])
        rows = [{"anchor": "p", "kind": "claim", "origin": "author", "stance": "supportive", "facts": [
                 fact("subject", "p", "catalyst", 4), fact("claim", "p", "remained active", 13),
                 fact("condition", src, texts[src])
                 ]} for src in ("air", "argon")]
        store("extract", {"rows": rows})
        records = pilot.replay("k3", "extract")["check"]["record_ids"]
        assert len(set(records)) == 2
        prototype_codex.main(["stage", "k3", "verify", *command])
        task = decode(pilot.path("k3-verify.task.json").read_bytes())
        assert task["parents"][1] == census["revision_sha256"]
        assert {item["evidence_id"] for item in task["payload"]["source_inventory"]} == {
            item["evidence_id"] for item in locked}
        claims = [{key: target[key] for key in ("src", "col", "quote", "conditions", "origin")} | {
                  "evidence_id": item["evidence_id"], "status": "covered", "row": index, "reason": None}
                  for index, (item, target) in enumerate(zip(locked, targets, strict=True))]
        claims[-1].update(status="unresolved", row=None, reason="ambiguous_evidence")
        result = {"claims": claims, "candidates": [
                  {"row": i, "status": "supported", "refs": ["p", src], "issues": []}
                  for i, src in enumerate(("air", "argon"))], "sources": [
                  {"src": src, "status": {"p": "covered", "gap": "unresolved"}.get(src, "context_only"),
                   "refs": [0, 1] if src == "p" else []} for src in texts]}
        swapped = deepcopy(result)
        swapped["claims"][0]["row"], swapped["claims"][1]["row"] = 1, 0
        store("verify", swapped)
        with pytest.raises(ValueError, match="mismatched condition evidence"):
            pilot.replay("k3", "verify")
        bad_ref = deepcopy(result)
        bad_ref["candidates"][0]["refs"] = ["p"]
        store("verify", bad_ref)
        with pytest.raises(ValueError, match="lacks cited evidence"):
            pilot.replay("k3", "verify")
        bad_origin = deepcopy(result)
        bad_origin["claims"][0]["origin"] = "cited"
        store("verify", bad_origin)
        with pytest.raises(ValueError, match="locked source scope"):
            pilot.replay("k3", "verify")
        store("verify", result)
        assert prototype_codex.main(["replay", "k3", "verify", *command]) == 2
        prototype_codex.main(["stage", "k3", "correct", *command])
        store("correct", {"rows": rows[:1]})
        with pytest.raises(ValueError, match="changed a supported candidate"):
            pilot.replay("k3", "correct")
        store("correct", {"rows": rows})
        prototype_codex.main(["stage", "k3", "reverify", *command])
        revised = deepcopy(result)
        revised["claims"][0]["quote"] = "catalyst remained active"
        store("reverify", revised)
        check = pilot.replay("k3", "reverify")["check"]
        assert check["missing_source_inventory"] == [] and check["claim_status"] == {"covered": 2, "unresolved": 1}
        revised_location = check["claim_evidence"][0]
        assert revised_location["evidence_id"] == locked[0]["evidence_id"]
        assert revised_location["quote"] == original_quote
        assert revised_location["reviewed_location"]["quote"] == "catalyst remained active"
        altered = decode(pilot.path("k3-census.result.json").read_bytes())
        altered["claims"][0]["meaning"] = "changed after seal"
        store("census", altered)
        with pytest.raises(ValueError, match="differs from its lock"):
            pilot.replay("k3", "verify")
