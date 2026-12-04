from hashlib import sha256
import json
from uuid import NAMESPACE_URL, uuid5

import pytest

from catalystkb.cli import main
from catalystkb.offline import MockProvider, decode, encoded
from catalystkb.prototype import SI_BODY, TABLE_3, check_channel, reported_quantity


RUN = "a" * 32


@pytest.fixture
def synthetic_ir(tmp_path, monkeypatch):
    """A source-pair of invented text for the unmodified K1 reader and K2/K3 CLI."""
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / ".catalystkb/k1-03" / RUN
    folder.mkdir(parents=True)

    def ref(kind, name):
        return {
            "record_type": kind,
            "id": str(uuid5(NAMESPACE_URL, name)),
            "revision_id": str(uuid5(NAMESPACE_URL, name + "-r1")),
        }

    pdf = {"page": 1, "bbox": [0, 0, 10, 10]}
    ooxml = {"part": "word/document.xml", "path": "/w:document[1]/w:body[1]"}

    def table(id_, header, rows, fragment, **meta):
        return {
            "id": id_, "kind": "table", "text": "", "fragments": [fragment],
            "row_count": meta.pop("row_count", len(rows) + 1), "header_rows": [0],
            "cells": [
                {"row": row, "column": col, "row_span": 1, "column_span": 1,
                 "text": literal, "fragments": [fragment]}
                for row, data in ({0: header} | rows).items()
                for col, literal in enumerate(data)
            ],
            **meta,
        }

    def block(id_, text, fragment, *, kind="text", **meta):
        return {"id": id_, "kind": kind, "text": text, "fragments": [fragment], **meta}

    entries = {}
    source = ref("SourceVersion", "paper")
    for alias, role in (("A04", "main"), ("A02", "si")):
        main_asset = alias == "A04"
        binding = {"asset_ref": ref("Asset", alias), "asset_sha256": "f" * 64,
                   "source_version_ref": source, "role": role}
        if main_asset:
            blocks = [
                table(TABLE_3, ["Sample", "Method", "Feed", "Temperature", "Pressure (MPa)",
                                "Flow", "Conversion (%)", "Selectivity (%)", "Attribution"],
                      {1: ["X", "M", "3", "200", "2", "F", "3.00", "80", "Source A"],
                       2: ["X", "M", "3", "200", "5", "F", "9.00", "70", "Source A"],
                       17: ["Other", "PI", "3", "200", "5–7", "F", "−", "70–80", "Source B"]},
                      pdf, row_count=18, caption_ids=["#/texts/552"]),
                table("#/tables/0", ["Sample", "Diameter a (nm)"],
                      {1: ["X", "4.0"]}, pdf, footnote_ids=["#/texts/91", "#/texts/92"]),
                block("#/texts/91", "a Calculated by method A.", pdf, kind="footnote",
                      associated_block_ids=["#/tables/0"]),
                block("#/texts/92", "b Calculated by method B.", pdf, kind="footnote",
                      associated_block_ids=["#/tables/0"]),
                block("#/texts/552", "Table comparison.", pdf, kind="caption",
                      associated_block_ids=[TABLE_3]),
                block("#/texts/554", "After 100 h, the observed signal fell.", pdf),
            ]
        else:
            binding["main_asset"] = "A04"
            blocks = [
                table(f"{SI_BODY}/w:tbl[1]", ["Name", "A (%)", "B (%)"],
                      {1: ["X", "10", "90"]}, ooxml),
                block(f"{SI_BODY}/w:p[6]", "An experimental setup.", ooxml),
            ]
        document = binding | {
            "asset": alias, "ir_version": "0.2", "locator_version": "k1-source-1",
            "format": "pdf" if main_asset else "docx", "blocks": blocks,
            "pages": [{"page": 1, "width": 100, "height": 100, "links": []}] if main_asset else [],
        }
        data = encoded(document)
        (folder / f"{alias}.json").write_bytes(data)
        entries[alias] = binding | {"state": "ready", "ir_sha256": sha256(data).hexdigest()}
    (folder / "batch.json").write_bytes(encoded({
        "run_id": RUN, "ir_version": "0.2", "locator_version": "k1-source-1",
        "state": "finished", "asset_count": 2, "ready": 2, "assets": entries,
    }))
    return tmp_path


def attempt(root, report):
    return root / ".catalystkb/k2-k3" / f"{report['attempt_id']}.json"


def call(capsys, *args, exit_code=0):
    assert main(["prototype-run", RUN, *args]) == exit_code
    captured = capsys.readouterr()
    assert not captured.err
    return json.loads(captured.out)


def test_private_cli_joins_at_source_grain_and_replays(synthetic_ir, capsys):
    summary = call(capsys)
    assert summary["counts"]["experiment"]["passed"] == 5
    assert summary["counts"]["knowledge"]["passed"] == 3
    assert all(text not in encoded(summary) for text in (b"Method", b"experimental setup"))
    detail = decode(attempt(synthetic_ir, summary).read_bytes())
    exp = detail["channels"]["experiment"]["candidates"]
    first, second, last, main_characterization, si_characterization = exp
    assert first["sample"]["raw_literal"] == second["sample"]["raw_literal"] == "X"
    assert len({row["id"] for row in exp}) == 5
    assert first["id"] != second["id"]
    for row, pressure, value in ((first, "2", "3.00"), (second, "5", "9.00")):
        assert row["conditions"]["pressure"]["quantity"]["raw_unit"] == "MPa"
        assert row["conditions"]["pressure"]["quantity"]["value"] == pressure
        assert row["performance"]["co2_conversion"]["quantity"]["value"] == value
        assert row["sampling_window"] == {"status": "unknown", "literal": None, "evidence": None}
    assert last["conditions"]["pressure"]["quantity"]["upper"] == "7"
    missing = last["performance"]["co2_conversion"]["quantity"]
    assert (missing["value"], missing["raw_literal"], missing["missing_reason"]) == (None, "−", "unknown")
    note = detail["evidence"][main_characterization["characterization"]["footnote_evidence"]]
    assert note["block_id"] == "#/texts/91"
    assert si_characterization["reaction_record_id"] is None
    assert si_characterization["availability_stage"] == "unknown"
    claims = detail["channels"]["knowledge"]["candidates"]
    assert [ref["id"] for ref in claims[0]["related_experiments"]] == [row["id"] for row in exp[:3]]
    assert claims[1]["scope"]["literal"] == "100 h"
    assert claims[2]["scope"]["status"] == "unknown"
    si_evidence = detail["evidence"][claims[2]["evidence"]]
    assert si_evidence["asset"] == "A02"
    assert si_evidence["fragments"][0]["anchor_type"] == "non_pdf"
    again = call(capsys)
    assert again["attempt_id"] != summary["attempt_id"]
    for key in ("evidence_sha256", "response_sha256", "result_sha256"):
        assert again[key] == summary[key]


def test_challenge_quarantines_then_corrects_without_overwrite(synthetic_ir, capsys):
    challenge = call(capsys, "--case", "challenge", exit_code=2)
    old_path = attempt(synthetic_ir, challenge)
    old_data = old_path.read_bytes()
    detail = decode(old_data)
    exp = detail["channels"]["experiment"]
    claims = detail["channels"]["knowledge"]
    assert exp["matched_offsets"] == [0, 4] and claims["matched_offsets"] == [0]
    assert len(exp["rejected"]) == 3 and len(claims["rejected"]) == len(claims["missing"]) == 1
    assert "/conditions/pressure/value_evidence" in exp["rejected"][0]["fields"]
    assert "/performance/co2_conversion/quantity/value" in exp["rejected"][1]["fields"]
    assert exp["rejected"][2]["fields"] == ["/characterization/footnote_evidence"]
    assert "/scope/status" in claims["rejected"][0]["fields"]
    corrected = call(capsys, "--previous", challenge["attempt_id"])
    assert corrected["previous_attempt"] == challenge["attempt_id"]
    assert old_path.read_bytes() == old_data
    assert corrected["counts"]["knowledge"]["passed"] == 3


def test_modified_ir_and_tampered_history_fail_closed(synthetic_ir, capsys):
    failed = call(capsys, "--case", "challenge", exit_code=2)
    path = attempt(synthetic_ir, failed)
    detail = decode(path.read_bytes())
    detail["channels"]["knowledge"]["rejected"] = []
    detail["result_sha256"] = sha256(encoded(detail["channels"])).hexdigest()
    detail["counts"]["knowledge"]["rejected"] = 0
    path.write_bytes(encoded(detail))
    assert main(["prototype-run", RUN, "--previous", failed["attempt_id"]]) == 1
    assert json.loads(capsys.readouterr().err)["code"] == "ValueError"
    asset = synthetic_ir / f".catalystkb/k1-03/{RUN}/A02.json"
    asset.write_bytes(asset.read_bytes() + b" ")
    assert main(["prototype-run", RUN]) == 1
    assert json.loads(capsys.readouterr().err)["code"] == "ValueError"


def test_mock_explicit_time_units_and_unknown_conflicting_claims():
    exp = [{
        "id": "point-1",
        "sampling_window": {"status": "explicit", "literal": "30 min at steady state", "evidence": "time-e"},
        "performance": {"quantity": reported_quantity("4.00", "%")},
    }]
    claims = [
        {"id": "assertion-a", "author_text": "X promotes Y.", "scope": {"status": "unknown"},
         "author_stance": "support", "conflict_id": "unresolved-1", "evidence": "a"},
        {"id": "assertion-b", "author_text": "X does not promote Y.", "scope": {"status": "unknown"},
         "author_stance": "oppose", "conflict_id": "unresolved-1", "evidence": "b"},
    ]
    provider = MockProvider.from_bytes(encoded({"experiment": exp, "knowledge": claims}))
    matched = check_channel("knowledge", claims, provider, {})
    assert matched["candidates"] == claims and matched["matched_offsets"] == [0, 1]

    wrong = decode(encoded(exp))
    wrong[0]["sampling_window"]["literal"] = "30 h"
    wrong[0]["performance"]["quantity"].update(raw_unit="fraction", value="0.04")
    provider = MockProvider.from_bytes(encoded({"experiment": wrong, "knowledge": claims[:1]}))
    rejected = check_channel("experiment", exp, provider, {})["rejected"]
    assert set(rejected[0]["fields"]) == {
        "/sampling_window/literal", "/performance/quantity/raw_unit", "/performance/quantity/value",
    }
    assert check_channel("knowledge", claims, provider, {})["missing"] == ["assertion-b"]


def test_duplicate_invalid_rows_and_failed_channel_are_counted():
    class PartlyFailed:
        def extract(self, channel, evidence):
            if channel == "knowledge":
                def broken_stream():
                    yield b'{"id":"b"}'
                    raise ConnectionError("simulated outage")

                return broken_stream()
            return [b'{"id":"a"}', b'{"id":"a"}', b'{"id":{"malformed":1}}', b'{"id":']

    exp = check_channel("experiment", [{"id": "a"}], PartlyFailed(), {})
    assert exp["returned"] == 4 and not exp["matched_offsets"]
    assert [row["fields"][0] for row in exp["rejected"]] == [
        "duplicate_identity", "duplicate_identity", "unknown_or_invalid_identity", "unknown_or_invalid_identity",
    ]
    knowledge = check_channel("knowledge", [{"id": "b"}], PartlyFailed(), {})
    assert knowledge["provider_error"] and knowledge["missing"] == ["b"]


@pytest.mark.parametrize("dash", ["-", "\u2013", "\u2014", "\u2212"])
def test_quantity_keeps_source_dash_and_decimal_precision(dash):
    assert reported_quantity(dash, "%")["raw_literal"] == dash
    assert reported_quantity(dash, "%")["value_kind"] == "missing"
    interval = reported_quantity(f" -2.00 {dash} -1.0 ", "%")
    assert (interval["raw_literal"], interval["lower"], interval["upper"]) == (
        f" -2.00 {dash} -1.0 ", "-2.00", "-1.0",
    )
