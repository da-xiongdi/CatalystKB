"""Private offline K2/K3 candidate validation against a declared IR slice."""
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4, uuid5

from catalystkb.contracts import Quantity
from catalystkb.document_ir import DocumentReader, _atomic, _owned, _sha256
from catalystkb.offline import CHANNELS, MockProvider, decode, encoded, offline_network

VERSION = "0.1-offline"
TABLE_3 = "#/tables/2"
TABLE_3_CAPTION = "#/texts/552"
SI_BODY = "word/document.xml#/w:document[1]/w:body[1]"
NUMBER = r"[+-]?[0-9]+(?:\.[0-9]+)?"
DASHES = "-\u2013\u2014\u2212"
ATTEMPT = re.compile(r"[0-9a-f]{32}")


class SourceSlice:
    """Resolve existing Document IR evidence IDs for one main/SI source revision."""

    def __init__(self, reader):
        self.reader = reader
        if reader.manifest["state"] != "finished":
            raise ValueError("prototype requires a finished Document IR batch")
        self.assets = {alias: reader.document(alias) for alias in ("A04", "A02")}
        main, si = self.assets.values()
        self.source = main["source_version_ref"]
        if (main["role"], si["role"], si["main_asset"], si["source_version_ref"]) != (
            "main", "si", "A04", self.source
        ) or main["asset_ref"]["id"] == si["asset_ref"]["id"]:
            raise ValueError("prototype requires the registered A04/A02 source pair")
        self.evidence = {}
        self.addresses = {}

    def locate(self, asset, block, cell=None):
        address = (asset, block, cell)
        if address not in self.addresses:
            evidence = self.reader.evidence(asset, block, cell=cell)
            if cell is not None and (
                evidence["locator_grain"] != "cell"
                or (evidence["evidence"]["row"], evidence["evidence"]["column"]) != cell
            ):
                raise ValueError("prototype requires a distinct source cell")
            key = evidence["evidence_id"]
            self.addresses[address] = key
            self.evidence[key] = evidence
        return self.addresses[address]

    def text(self, key):
        return self.evidence[key]["evidence"]["text"]

    def record_id(self, anchor):
        return str(uuid5(UUID(self.source["id"]), encoded(["prototype", anchor]).decode()))

    def lineage(self):
        return {
            alias: {
                "asset_ref": item["asset_ref"],
                "asset_sha256": item["asset_sha256"],
                "ir_sha256": self.reader.manifest["assets"][alias]["ir_sha256"],
                "ir_version": item["ir_version"],
                "locator_version": item["locator_version"],
            }
            for alias, item in self.assets.items()
        }


def reported_quantity(literal, unit):
    text = literal.strip()
    interval = re.fullmatch(rf"({NUMBER})\s*[{re.escape(DASHES + '~')}]\s*({NUMBER})", text)
    fields = {"value_kind": "missing", "missing_reason": "unknown"}
    if re.fullmatch(NUMBER, text):
        fields = {"value_kind": "exact", "value": Decimal(text)}
    elif interval:
        fields = {"value_kind": "range", "lower": Decimal(interval[1]), "upper": Decimal(interval[2])}
    elif len(text) != 1 or text not in DASHES:
        raise ValueError("unsupported literal in the frozen probe")
    return Quantity(
        raw_literal=literal, raw_unit=unit, normalization_status="as_reported", **fields
    ).model_dump(mode="json")


def table_field(source, asset, table, row, column, unit=None):
    value_id = source.locate(asset, table, (row, column))
    header_id = source.locate(asset, table, (0, column))
    header = source.text(header_id)
    literal = source.text(value_id)
    field = {"raw_literal": literal, "header": header, "value_evidence": value_id,
             "header_evidence": header_id}
    if unit is not None:
        if unit not in header:
            raise ValueError("probe unit absent from source header")
        field["quantity"] = reported_quantity(literal, unit)
    return field


def comparison(source, row):
    def field(column, unit=None):
        return table_field(source, "A04", TABLE_3, row, column, unit)

    sample = field(0)
    return {
        "id": source.record_id(sample["value_evidence"]),
        "record_kind": "comparison_row",
        "sample": sample,
        "sample_instance_status": "unresolved",
        "conditions": {"pressure": field(4, "MPa"),
                       "other_reported_columns": [field(col) for col in (2, 3, 5)]},
        "performance": {"co2_conversion": field(6, "%"), "methanol_selectivity": field(7, "%")},
        "metric_basis": None,
        "sampling_window": {"status": "unknown", "literal": None, "evidence": None},
        "method": field(1),
        "attribution": field(8),
        "caption_evidence": source.locate("A04", TABLE_3_CAPTION),
    }


def characterization(source, asset, table, column, unit, footnote=None):
    sample = table_field(source, asset, table, 1, 0)
    field = table_field(source, asset, table, 1, column, unit)
    if footnote is not None:
        table_key = source.locate(asset, table)
        note = source.evidence[footnote]["evidence"]
        table_notes = source.evidence[table_key]["evidence"]["footnote_ids"]
        words = note["text"].split(maxsplit=1)
        if (not words or note["id"] not in table_notes or table not in note["associated_block_ids"]
                or not re.search(rf"\b{re.escape(words[0])}\s*\({re.escape(unit)}\)", field["header"])):
            raise ValueError("characterization footnote association changed")
    return {
        "id": source.record_id(sample["value_evidence"]),
        "record_kind": "characterization_row",
        "sample": sample,
        "sample_instance_status": "unresolved",
        "characterization": field | {"footnote_evidence": footnote},
        "reaction_record_id": None,
        "availability_stage": "unknown",
    }


def author_text(source, asset, block, *, context=None, related=()):
    key = source.locate(asset, block)
    evidence = source.evidence[key]["evidence"]
    literal = evidence.get("original_text", evidence["text"])
    if not literal.strip() or (context is not None and context not in literal):
        raise ValueError("prototype author text or context missing")
    return {
        "id": source.record_id(key),
        "author_text": literal,
        "scope": {"status": "descriptive" if context is not None else "unknown",
                  "literal": context, "evidence": key if context is not None else None},
        "author_stance": "unassessed",
        "conflict_status": "unassessed",
        "evidence": key,
        "related_experiments": [
            {"id": item["id"], "relation": "table_context"} for item in related
        ],
    }


def probe_rows(source):
    table = source.evidence[source.locate("A04", TABLE_3)]["evidence"]
    caption = source.evidence[source.locate("A04", TABLE_3_CAPTION)]["evidence"]
    if (table["header_rows"] != [0] or table["row_count"] != 18
            or TABLE_3_CAPTION not in table["caption_ids"] or TABLE_3 not in caption["associated_block_ids"]):
        raise ValueError("comparison table no longer matches the frozen probe")
    comparison_rows = [comparison(source, row) for row in (1, 2, 17)]
    first, second, last = comparison_rows
    if (first["sample"]["raw_literal"] != second["sample"]["raw_literal"]
            or [item["conditions"]["pressure"]["quantity"]["value"] for item in (first, second)] != ["2", "5"]
            or last["performance"]["co2_conversion"]["quantity"]["value_kind"] != "missing"):
        raise ValueError("comparison rows no longer match the M1 pressure and missing-value probes")
    return {
        "experiment": comparison_rows + [
            characterization(source, "A04", "#/tables/0", 1, "nm",
                             source.locate("A04", "#/texts/91")),
            characterization(source, "A02", f"{SI_BODY}/w:tbl[1]", 2, "%"),
        ],
        "knowledge": [
            author_text(source, "A04", TABLE_3_CAPTION, related=comparison_rows),
            author_text(source, "A04", "#/texts/554", context="100 h"),
            author_text(source, "A02", f"{SI_BODY}/w:p[6]"),
        ],
    }


def fixture_bytes(expected, case):
    response = decode(encoded(expected))
    if case == "challenge":
        exp, knowledge = response["experiment"], response["knowledge"]
        exp[1]["conditions"]["pressure"] = exp[0]["conditions"]["pressure"]
        exp[2]["performance"]["co2_conversion"]["quantity"].update(
            value_kind="exact", value="0", missing_reason=None
        )
        exp[3]["characterization"]["footnote_evidence"] = None
        knowledge[1]["scope"] = {"status": "explicit", "literal": "100 h", "evidence": None}
        knowledge.pop()
    elif case != "baseline":
        raise ValueError("unknown prototype fixture case")
    return encoded(response)


def differences(expected, observed, path=""):
    """Return field paths only so diagnostics never echo source or provider text."""
    if isinstance(expected, dict) and isinstance(observed, dict):
        return [
            field
            for key in expected
            for field in (differences(expected[key], observed[key], f"{path}/{key}")
                          if key in observed else [f"{path}/{key}"])
        ] + ([f"{path}/<unexpected_field>"] if observed.keys() - expected.keys() else [])
    return [] if encoded(expected) == encoded(observed) else [path]


def check_channel(channel, expected, provider, evidence):
    expected_by_id = {row["id"]: row for row in expected}
    if len(expected_by_id) != len(expected):
        raise ValueError("duplicate probe identity")
    try:
        raw_rows = list(provider.extract(channel, evidence))
    except Exception:  # Provider failures stay isolated from the sibling channel.
        return {"expected": len(expected), "returned": 0, "passed": 0, "missing": list(expected_by_id),
                "rejected": [], "matched_offsets": [], "candidates": [], "provider_error": True}

    rows = []
    for raw in raw_rows:
        try:
            row = decode(raw) if isinstance(raw, bytes) else None
        except ValueError:
            row = None
        rows.append(row if isinstance(row, dict) else {})
    ids = [row.get("id") if isinstance(row.get("id"), str) else None for row in rows]
    counts = Counter(ids)
    rejected = []
    matched = []
    for offset, (record_id, row) in enumerate(zip(ids, rows, strict=True)):
        if record_id not in expected_by_id:
            errors = ["unknown_or_invalid_identity"]
        elif counts[record_id] != 1:
            errors = ["duplicate_identity"]
        else:
            errors = differences(expected_by_id[record_id], row)
        if errors:
            rejected.append({"offset": offset, "fields": errors})
        else:
            matched.append(offset)
    return {
        "expected": len(expected),
        "returned": len(rows),
        "passed": len(matched),
        "missing": [record_id for record_id in expected_by_id if counts[record_id] == 0],
        "rejected": rejected,
        "matched_offsets": matched,
        "candidates": rows,
        "provider_error": False,
    }


def _attempt_path(root, attempt):
    if not ATTEMPT.fullmatch(attempt):
        raise ValueError("invalid prototype attempt ID")
    private = root / ".catalystkb"
    return _owned(private / "k2-k3" / f"{attempt}.json", private)


def _summarize(channels):
    return {
        name: {**{key: report[key] for key in ("expected", "returned", "passed", "provider_error")},
               "missing": len(report["missing"]), "rejected": len(report["rejected"])}
        for name, report in channels.items()
    }


def _evaluate(source, expected, case):
    provider = MockProvider.from_bytes(fixture_bytes(expected, case))
    reports = {channel: check_channel(channel, expected[channel], provider, source.evidence)
               for channel in CHANNELS}
    return _sha256(provider.source_bytes), reports


def _verify_prior(root, previous, source, lineage, expected):
    prior = decode(_attempt_path(root, previous).read_bytes())
    channels = prior["channels"]
    if (prior["attempt_id"], prior["version"], prior["case"], prior["lineage"],
            prior["source_version_ref"], prior["failed"]) != (
                previous, VERSION, "challenge", lineage, source.source, True
    ):
        raise ValueError("correction needs a failed challenge on the same source revision and IR")
    response_digest, expected_reports = _evaluate(source, expected, "challenge")
    if (prior["result_sha256"] != _sha256(encoded(channels))
            or prior["response_sha256"] != response_digest
            or prior["evidence_sha256"] != _sha256(encoded(source.evidence))
            or prior["evidence_sha256"] != _sha256(encoded(prior["evidence"]))
            or encoded(channels) != encoded(expected_reports)
            or prior["counts"] != _summarize(expected_reports)):
        raise ValueError("failed attempt audit fingerprint mismatch")


def run(root: Path, ir_run: str, case: str, previous: str | None = None):
    with offline_network():
        source = SourceSlice(DocumentReader(root, ir_run))
        expected = probe_rows(source)
        lineage = source.lineage()
        if previous is not None:
            if case != "baseline":
                raise ValueError("a correction must use the baseline fixture")
            _verify_prior(root, previous, source, lineage, expected)
        response_digest, channels = _evaluate(source, expected, case)
        failed = any(report["rejected"] or report["missing"] or report["provider_error"]
                     for report in channels.values())
        summary = {
            "attempt_id": uuid4().hex,
            "previous_attempt": previous,
            "ir_run": ir_run,
            "version": VERSION,
            "case": case,
            "provider": "fixed_mock",
            "scope": "private_engineering_only",
            "failed": failed,
            "lineage": lineage,
            "source_version_ref": source.source,
            "response_sha256": response_digest,
            "evidence_sha256": _sha256(encoded(source.evidence)),
            "result_sha256": _sha256(encoded(channels)),
            "counts": _summarize(channels),
        }
        path = _attempt_path(root, summary["attempt_id"])
        path.parent.mkdir(exist_ok=True)
        _atomic(path, encoded(summary | {"channels": channels, "evidence": source.evidence}), exclusive=True)
    return summary
