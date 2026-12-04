"""Repair and verify the frozen K4-03 probe without a project API call."""

from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
from statistics import median
import sys
import unicodedata

from catalystkb.document_ir import _atomic, _sha256
from catalystkb.offline import decode, encoded
from catalystkb.prototype import reported_quantity
from catalystkb.prototype_codex import CodexPilot
from catalystkb.quality_review import check, decide, revision


TASK = Path(__file__).resolve().parent
ROOT = TASK.parents[2]
OUT = ROOT / ".catalystkb/k4-03"
K402 = ROOT / ".catalystkb/k4-02"
AUDIT = K402 / "model-audit"
VERSION = "k4-targeted-repair-0.1"
LOCATOR = "k4-pdf-native-grid-0.1"
NUMBER = re.compile(r"[+−-]?\d+(?:[.,]\d+)?\Z")
K3_GAPS = {"A01": {"A01-P-007": "K3-3"},
           "A03": {f"A03-P-{index:03d}": target for index, target in
                   zip((9, 10, 12, 13, 14, 16, 17), ("t9", "t10", "t11", "t12", "t13", "t14", "t15"), strict=True)}}


def read(path):
    return decode(path.read_bytes())


def digest(path):
    return _sha256(path.read_bytes())


def lock(path, data):
    raw = encoded(data)
    try:
        _atomic(path, raw, exclusive=True)
    except FileExistsError:
        if path.read_bytes() != raw:
            raise ValueError(f"locked artifact differs: {path.name}") from None
    return _sha256(raw)


def literal(text):
    return "".join(unicodedata.normalize("NFKC", text).split()).replace("−", "-")


def bbox(words):
    if not words:
        raise ValueError("physical evidence box has no words")
    coords = [word["bbox"] for word in words]
    return [min(p[0] for p in coords), min(p[1] for p in coords),
            max(p[2] for p in coords), max(p[3] for p in coords)]


def mid(word, axis):
    position = word["bbox"]
    return (position[axis] + position[axis + 2]) / 2


def grid_lines(words):
    lines = []
    for word in sorted(words, key=lambda w: (mid(w, 1), mid(w, 0))):
        center = mid(word, 1)
        if not lines or center - lines[-1][0] > 2:
            lines.append((center, []))
        lines[-1][1].append(word)
    rows = []
    for center, line in lines:
        values = sorted((w for w in line if NUMBER.fullmatch(literal(w["text"]))),
                        key=lambda w: mid(w, 0))
        if len(values) == 3:
            rows.append((center, line, values))
    return rows


def frozen_source():
    config = read(TASK.parent / "K4-02/evaluation_config.json")
    path = K402 / "source/payload.json"
    if digest(path) != config["payload_sha256"]:
        raise ValueError("original frozen packet changed")
    return read(path), config["payload_sha256"]


def evidence(source, grid, block, row, column, kind, coords):
    pointer = {
        "locator_version": LOCATOR, "asset_revision": source["asset_revision"],
        "source_revision": source["source_version"], "page": grid["page"], "block": block,
        "physical_row": row, "physical_column": column, "field": kind,
        "bbox": coords, "bbox_origin": "top_left", "bbox_unit": "pt",
    }
    return pointer | {"evidence_id": _sha256(encoded(pointer))}


def matched_window(layout, blocks):
    window = layout["window"]
    note = blocks[window["note_block"]]
    interval = re.search(r"\b(\d+)\s*(?:h\s*)?(?:to|and|[−–—-])\s*(\d+)\s*h\b", note["text"], re.I)
    if (note["role"] != "table_footnote" or not interval
            or not re.search(r"averag|mean", note["text"], re.I)
            or (window["start"], window["end"]) != interval.groups()
            or window["unit"] not in {"h", "h on stream"}
            or window["meaning"] not in {"mean", "average"}):
        raise ValueError("measured time window cannot replay to the frozen footnote")
    return window, note


def condition_quantity(raw, row):
    if ("ghsv" in literal(row["metric"]).casefold()
            and re.fullmatch(r"\d{1,3}(?:,\d{3})+", raw)):
        value = reported_quantity(raw.replace(",", ""), row["unit"])
        return value | {"raw_literal": raw, "literal_transform": "remove_english_thousands_separator"}
    return reported_quantity(raw, row["unit"])


def sections(words):
    result = {}
    for role in ("measured", "predicted"):
        markers = [word for word in words if literal(word["text"]).casefold() == role]
        if len(markers) != 1:
            raise ValueError(f"no unique original {role} heading")
        center = mid(markers[0], 1)
        label = [word for word in words if 0 < mid(word, 1) - center < 14
                 and literal(word["text"]).casefold().startswith("performance")]
        if len(label) != 1:
            raise ValueError(f"no identifiable original {role} performance section")
        result[role] = (mid(label[0], 1), bbox([markers[0], *label]))
    if result["measured"][0] >= result["predicted"][0]:
        raise ValueError("native performance sections are out of order")
    return result


def row_label(row, line, leftmost_value):
    words = sorted((word for word in line if word["bbox"][2] <= leftmost_value["bbox"][0]),
                   key=lambda word: mid(word, 0))
    text = literal("".join(word["text"] for word in words))
    expected = literal(row["metric"] + (f"({row['unit']})" if row["unit"] else ""))
    if text != expected:
        raise ValueError(f"physical row {row['physical_row']} metric or unit differs from native label")
    return bbox(words)


def build_k2(source, grid, layout, payload_sha256):
    if ((source["asset_revision"], source["source_version"], source["table_image"]["page"])
            != (grid["asset_revision"], grid["source_revision"], grid["page"])
            or source["table_image"]["sha256"] != grid["crop_sha256"]
            or payload_sha256 != grid["source_payload_sha256"]
            or (layout["family"], layout["physical_page"], layout["table_block"])
            != ("A01", grid["page"], grid["table_block"])):
        raise ValueError("table, crop or source revision mismatch")
    blocks = {block["id"]: block for block in source["blocks"]}
    window, note = matched_window(layout, blocks)
    note_box, = note["fragments"]
    if note_box["page"] != grid["page"]:
        raise ValueError("footnote points to another physical page")
    rows = grid_lines(grid["words"]["table"])
    performance = sections(grid["words"]["table"])
    visual = [row for row in layout["rows"]
              if all(NUMBER.fullmatch(literal(value)) for value in row["cells"])]
    if (len(rows) != len(visual) or len(layout["condition_headers"]) != 3
            or [row["physical_row"] for row in layout["rows"]] != list(range(1, len(rows) + 3))):
        raise ValueError("native and visual table structures disagree")
    centers = [median(mid(values[column], 0) for _, _, values in rows) for column in range(3)]
    borders = [min(centers) - (centers[1] - centers[0]) / 2, (centers[0] + centers[1]) / 2,
               (centers[1] + centers[2]) / 2, grid["table_bbox"][2]]
    header_boxes = []
    for index, header in enumerate(layout["condition_headers"]):
        words = sorted((word for word in grid["words"]["table"] if mid(word, 1) < rows[0][0]
                        and borders[index] <= mid(word, 0) < borders[index + 1]),
                       key=lambda word: (mid(word, 1), mid(word, 0)))
        if literal(header).casefold() not in literal("".join(w["text"] for w in words)).casefold():
            raise ValueError(f"visual column {index + 1} heading disagrees with native table")
        header_boxes.append(bbox(words))
    all_rows = []
    for row_index, (row, (height, line, values)) in enumerate(zip(visual, rows, strict=True), start=1):
        if len(row["cells"]) != 3 or [literal(w["text"]) for w in values] != [literal(v) for v in row["cells"]]:
            raise ValueError(f"physical row {row['physical_row']} differs from native values")
        physical_role = ("predicted" if height > performance["predicted"][0] else
                         "measured" if height > performance["measured"][0] else "condition")
        expected_physical_row = row_index + (physical_role != "condition") + (physical_role == "predicted")
        if row["role"] != physical_role or row["physical_row"] != expected_physical_row:
            raise ValueError(f"physical row {row['physical_row']} is in another source section")
        label = row_label(row, line, values[0])
        if any(not borders[index] <= mid(w, 0) < borders[index + 1] for index, w in enumerate(values)):
            raise ValueError("value shifted across physical columns")
        all_rows.append((row, values, label))
    conditions = {
        index: [{
            "metric": r["metric"], "quantity": condition_quantity(values[index]["text"], r),
            "evidence": evidence(source, grid, layout["table_block"], r["physical_row"],
                                 index + 1, "operating_condition", values[index]["bbox"]),
            "label_evidence": evidence(source, grid, layout["table_block"], r["physical_row"],
                                       0, "condition_metric_and_unit", label),
        } for r, values, label in all_rows if r["role"] == "condition"]
        for index in range(3)
    }
    records = []
    for row, values, label in all_rows:
        role = row["role"]
        if role == "condition":
            continue
        for index, value in enumerate(values):
            physical = row["physical_row"]
            pointers = [
                evidence(source, grid, layout["table_block"], physical, index + 1, "value", value["bbox"]),
                evidence(source, grid, layout["table_block"], physical, 0, "metric_and_unit", label),
                evidence(source, grid, layout["table_block"], 0, index + 1, "condition_header", header_boxes[index]),
                evidence(source, grid, layout["table_block"], None, 0, f"{role}_section", performance[role][1]),
            ]
            if role == "measured":
                pointers.append(evidence(source, grid, note["id"], None, None,
                                         "measured_average_note", note_box["bbox"]))
            records.append({
                "id": f"A01-r{physical}-c{index + 1}", "family": "A01", "channel": "K2",
                "source_revision": source["source_version"], "asset_revision": source["asset_revision"],
                "group": layout["condition_headers"][index], "metric": row["metric"], "method": role,
                "quantity": reported_quantity(value["text"], row["unit"]), "conditions": conditions[index],
                "window": window if role == "measured" else None, "evidence": pointers,
                "limitations": ["article_reported_observation", "external_experiment_identity_unresolved"],
            })
    return records


def stage():
    packet, source_sha256 = frozen_source()
    geometry, layout = OUT / "a01-native-grid.json", OUT / "a01-layout.json"
    candidates = build_k2(packet["sources"]["A01"], read(geometry), read(layout), source_sha256)
    proposal = {
        "version": VERSION, "source_payload_sha256": source_sha256, "geometry_sha256": digest(geometry),
        "layout_sha256": digest(layout),
        "candidates": [{"revision_sha256": revision(item), "record": item} for item in candidates],
    }
    sha = lock(OUT / "a01-k2-proposed.json", proposal)
    print(json.dumps({"candidates": len(candidates), "proposal_sha256": sha}))


def checked_file(path, expected):
    if digest(path) != expected:
        raise ValueError(f"historical input differs: {path.name}")
    return read(path)


def final_k2(packet, source_sha256):
    proposal_path = OUT / "a01-k2-proposed.json"
    proposal_sha256 = digest(proposal_path)
    proposal = read(proposal_path)
    grid = checked_file(OUT / "a01-native-grid.json", proposal["geometry_sha256"])
    layout = checked_file(OUT / "a01-layout.json", proposal["layout_sha256"])
    corrected = build_k2(packet["sources"]["A01"], grid, layout, source_sha256)
    if proposal["source_payload_sha256"] != source_sha256 or proposal["candidates"] != [
        {"revision_sha256": revision(record), "record": record} for record in corrected
    ]:
        raise ValueError("proposed revision differs from deterministic replay")
    opinion_path = OUT / "a01-k2-review.json"
    opinion = read(opinion_path)
    if opinion["proposal_sha256"] != proposal_sha256 or not opinion.get("visual_checked"):
        raise ValueError("independent review did not bind the proposed native-grid revisions")
    by_id = {row["id"]: row for row in opinion["checks"]}
    if len(by_id) != len(opinion["checks"]) or set(by_id) != {row["id"] for row in corrected}:
        raise ValueError("visual review did not account for every corrected value")
    evaluated = []
    check_fingerprint = _sha256(encoded({
        "policy": VERSION, "geometry": proposal["geometry_sha256"], "layout": proposal["layout_sha256"],
        "source": source_sha256, "replayed_candidate_packet": proposal_sha256,
    }))
    for record in corrected:
        finding = by_id[record["id"]]
        if finding["revision_sha256"] != revision(record):
            raise ValueError("visual finding is attached to a different candidate revision")
        source_check = check(record, "source_review", finding["state"], digest(opinion_path),
                             reasons=[finding["reason"]])
        deterministic = check(record, "deterministic", "supported", check_fingerprint)
        evaluated.append({"record": record, "decision": decide(record, (source_check, deterministic))})
    return evaluated


def frozen_audit(source_sha256):
    public_run = read(TASK.parent / "K4-02/model_audit_run.json")
    if public_run["source_payload"]["sha256"] != source_sha256:
        raise ValueError("the independent source audit used another payload revision")
    recorded = {entry["file"]: entry["sha256"] for entry in public_run["artifact_hashes"]}
    previous_run = read(TASK.parent / "K4-02/run_record.json")
    candidate_hashes = {entry["name"]: entry["sha256"] for entry in previous_run["run_artifacts"]}
    previous = {scheme: checked_file(K402 / "runs" / name, candidate_hashes[name])["records"]
                for scheme, name in (("A", "a-full.json"), ("C", "c1-r2.json"))}
    mapping = checked_file(AUDIT / "mapping.json", public_run["custodian_mapping_sha256"])
    by_plan = {(row["plan"], row["id"]): row for row in mapping["exposures"]}
    book = checked_file(AUDIT / "book-final.json", recorded["book-final.json"])
    opinions = {(row["plan"], row["id"]): row for row in book["candidates"]}
    frames = {}
    for family in ("A01", "A03"):
        file = f"{family}-candidates.json"
        frame = checked_file(AUDIT / file, recorded[file])
        frames[family] = {row["id"]: row for row in frame["candidates"]}
    return previous, mapping, by_plan, opinions, frames, recorded


def historical_id(scheme, ident):
    from uuid import UUID, uuid5

    return str(uuid5(UUID("557555e9-d161-4b7a-b239-3667b043ac77"), f"candidate/{scheme}/{ident}"))


def original_locator_replays(record, source):
    blocks = {block["id"]: block for block in source["blocks"]}
    if not record["evidence"]:
        return False
    for pointer in record["evidence"]:
        block = blocks.get(pointer.get("block"))
        if not block or not block["fragments"]:
            return False
        row, col = pointer.get("row"), pointer.get("col")
        if row is None and col is None:
            continue
        if type(row) is not int or type(col) is not int or not any(
            cell["row"] <= row < cell["row"] + cell["row_span"]
            and cell["col"] <= col < cell["col"] + cell["col_span"]
            for cell in block.get("cells", [])
        ):
            return False
    return True


def decide_historical(packet, previous, mapping, audits, opinions, frames, recorded):
    evaluated = {}
    for scheme, raw_records in previous.items():
        stage_results = []
        for raw in raw_records:
            family = raw["family"]
            if raw["channel"] != "K3" and not (family == "A03" and scheme == "C"):
                continue
            historical = historical_id(scheme, raw["id"])
            key = (mapping["plans"][scheme], historical)
            trace = audits[key]
            opinion = opinions[key]
            masked = frames[family][trace["masked_id"]]
            if any(raw.get(k) != value for k, value in masked.items() if k != "id"):
                raise ValueError("scientific content differs from the independently audited frame")
            source = packet["sources"][family]
            record = {
                "id": raw["id"], "source_revision": source["source_version"],
                "asset_revision": source["asset_revision"], "family": family, "channel": raw["channel"],
                "scientific_record": raw, "evidence": raw["evidence"],
                "limitations": ["local_article_reported_scope"],
            }
            supported = opinion["support"] == "correct" and opinion["eligible"] == "yes"
            state = "supported" if supported else "unsupported" if opinion["support"] == "wrong" else "unknown"
            source_check = check(record, "source_review", state, recorded["book-final.json"],
                                 reasons=["frozen_independent_model_audit"])
            locator_valid = original_locator_replays(record, source)
            if locator_valid != trace["address_valid_in_frozen_ir"]:
                raise ValueError("independently audited locator does not replay on the current source")
            deterministic = check(
                record, "deterministic",
                "supported" if locator_valid else "unsupported",
                recorded[f"{family}-candidates.json"], reasons=["exact_historical_content_and_locator_replay"],
            )
            stage_results.append({
                "record": record, "decision": decide(record, (source_check, deterministic)),
                "previous_disposition": trace["disposition"], "audit_target": opinion["target"], "audit_state": state,
            })
        evaluated[scheme] = stage_results
    return evaluated


def evaluate(k2, historical, audit_hashes):
    reference = checked_file(AUDIT / "A01-targets-v2.json", audit_hashes["A01-targets-v2.json"])
    targets = {row["id"]: row for row in reference["targets"] if row["channel"] == "K2"}
    aligned = set()
    k2_wrong_release = 0
    for item in k2:
        if item["decision"]["disposition"] != "release":
            continue
        row = item["record"]
        # The historical reference uses the short group name. Preserve the
        # source column heading and its note marker in the repaired record.
        short_group = re.sub(r"\s+condition(?:\[[a-z]\])?\Z", "", row["group"], flags=re.I)
        key = f"{row['method'].capitalize()}-{short_group}-{literal(row['metric'])}"
        target = targets.get(key)
        if (not target or key in aligned or literal(target["value"]) != literal(row["quantity"]["raw_literal"])
                or literal(target["unit"] or "") != literal(row["quantity"]["raw_unit"] or "")):
            k2_wrong_release += 1
        else:
            aligned.add(key)
    a03 = [item for item in historical["C"] if item["record"]["channel"] == "K2"]
    retained = sum(x["decision"]["disposition"] == "release" and x["audit_state"] == "supported" for x in a03)
    past_table_wrong = sum(x["decision"]["disposition"] == "release" and x["audit_state"] != "supported" for x in a03)
    k3 = [item for item in historical["C"] if item["record"]["channel"] == "K3"]
    supported = {x["audit_target"] for x in k3 if x["audit_state"] == "supported"
                 and x["decision"]["disposition"] == "release"}
    k3_wrong_release = sum(x["decision"]["disposition"] == "release" and x["audit_state"] != "supported" for x in k3)
    a_wrong = [x for x in historical["A"] if x["record"]["channel"] == "K3" and x["audit_state"] == "unsupported"]
    return {
        "A01_K2": {"targets": len(targets), "correct_release": len(aligned), "false_release": k2_wrong_release,
                   "dispositions": dict(Counter(x["decision"]["disposition"] for x in k2))},
        "A03_K2": {"targets": 8, "correct_release": retained, "false_release": past_table_wrong},
        "K3": {"targets": 10, "correct_release": len(supported), "false_release": k3_wrong_release,
               "dispositions": dict(Counter(x["decision"]["disposition"] for x in k3)),
               "original_A_known_wrong": len(a_wrong),
               "original_A_known_wrong_blocked": sum(x["decision"]["disposition"] != "release" for x in a_wrong)},
    }


def replay():
    packet, source_sha256 = frozen_source()
    k2 = final_k2(packet, source_sha256)
    previous, mapping, audits, opinions, frames, recorded = frozen_audit(source_sha256)
    historical = decide_historical(packet, previous, mapping, audits, opinions, frames, recorded)
    summary = evaluate(k2, historical, recorded)
    state = {
        "version": VERSION, "frozen_source_sha256": source_sha256,
        "source_review_sha256": digest(OUT / "a01-k2-review.json"),
        "historical_audit_sha256": recorded["book-final.json"], "summary": summary,
        "corrected_A01_K2": k2, "historical_replay": historical,
    }
    sha = lock(OUT / "repair-result.json", state)
    print(json.dumps({"repair_result_sha256": sha, "summary": summary}, sort_keys=True))


def regression():
    packet, source_sha256 = frozen_source()
    grid = read(OUT / "a01-native-grid.json")
    original = read(OUT / "a01-layout.json")
    source = packet["sources"]["A01"]
    measured_index = next(index for index, row in enumerate(original["rows"]) if row["role"] == "measured")
    changes = {
        "wrong_metric": ("metric", "UNKNOWN"),
        "wrong_unit": ("unit", "MPa"),
        "wrong_performance_role": ("role", "predicted"),
    }
    attempts = []
    for name, (field, value) in changes.items():
        layout = deepcopy(original)
        layout["rows"][measured_index][field] = value
        attempts.append((name, layout))
    shifted = deepcopy(original)
    cells = shifted["rows"][measured_index]["cells"]
    cells[0], cells[1] = cells[1], cells[0]
    attempts.append(("cross_column_value", shifted))
    late_window = deepcopy(original)
    late_window["window"]["end"] = "101"
    attempts.append(("wrong_measured_window", late_window))
    for name, layout in attempts:
        try:
            build_k2(source, grid, layout, source_sha256)
        except ValueError:
            continue
        raise ValueError(f"wrong source projection escaped check: {name}")
    print(json.dumps({"rejected_negative_cases": [name for name, _ in attempts]}))


def k3_dispositions(pilot, extraction, verification):
    candidate_run = pilot.replay("k3", extraction)
    review = pilot.replay("k3", verification)
    if not review["parents"] or review["parents"][0] != candidate_run["revision_sha256"]:
        raise ValueError("K3 review does not bind the evaluated candidate revision")
    candidate_rows = candidate_run["result"]["rows"]
    ledger = review["check"]["claim_evidence"]
    by_row = {item["row"]: item for item in ledger if item["status"] == "covered"}
    decisions = []
    for finding in review["result"]["candidates"]:
        index = finding["row"]
        row = candidate_rows[index]
        target = by_row.get(index)
        record = {"source_revision": pilot.manifest["source_version"], "candidate": row,
                  "evidence": [fact for fact in row["facts"] if fact["quote"] is not None],
                  "source_evidence_id": target["evidence_id"] if target else None}
        matched = target is not None and row["kind"] == "claim"
        source_state = "supported" if matched else "unsupported" if finding["status"] == "incorrect" else "unknown"
        mechanical_run = _sha256(encoded({"policy": "k3-claim-coverage-2", "manifest": pilot.digest,
                                          "record_id": candidate_run["check"]["record_ids"][index],
                                          "target": record["source_evidence_id"], "candidate": revision(record)}))
        disposition = decide(record, (
            check(record, "source_review", source_state, review["revision_sha256"]),
            check(record, "deterministic", "supported" if matched else "unknown", mechanical_run),
        ))
        decisions.append({"row": index, "state": finding["status"], "kind": row["kind"], "record": record,
                          "decision": disposition})
    return {"candidates": candidate_run["revision_sha256"], "review": review["revision_sha256"],
            "ledger": ledger, "decisions": decisions, "unchecked": review["check"]["census_unchecked"],
            "denominators": {"claims": dict(Counter(item["status"] for item in ledger)),
                             "candidates": review["check"]["candidate_status"],
                             "dispositions": dict(Counter(item["decision"]["disposition"] for item in decisions))}}


def replay_k3():
    private = {}
    summary = {}
    for family, target_names in K3_GAPS.items():
        pilot = CodexPilot(ROOT, f"k4-03-{family}", family)
        before = k3_dispositions(pilot, "extract", "verify")
        first = k3_dispositions(pilot, "correct", "reverify")
        after = k3_dispositions(pilot, "correct2", "reverify2") if family == "A03" else first
        private[family] = {"before": before, "after": after}
        summary[family] = {"before": before["denominators"], "after": after["denominators"], "gaps": {}}
        if family == "A03":
            private[family]["first_recheck"] = first
            summary[family]["first_recheck"] = first["denominators"]
        for label, historical in target_names.items():
            prior, = (item for item in before["ledger"] if item.get("label") == label)
            current, = (item for item in after["ledger"] if item["evidence_id"] == prior["evidence_id"])
            summary[family]["gaps"][historical] = {"evidence_id": prior["evidence_id"], "span": prior["span"],
                                                    "before": prior["status"], "after": current["status"],
                                                    "row": current["row"]}
    fingerprint = lock(OUT / "k3-scoped-replay.json", private)
    print(json.dumps({"sha256": fingerprint, "summary": summary}, sort_keys=True))


def replay_a05(phase):
    pilot = CodexPilot(ROOT, "k4-03-A05-holdout", "A05")
    census = pilot.census_lock()
    initial = "align" if pilot.path("k3-align.result.json").is_file() else "extract"
    steps = {"initial": (initial, "verify"), "final": ("correct", "reverify")}
    extraction, verification = steps[phase]
    result = k3_dispositions(pilot, extraction, verification)
    frozen = {item["evidence_id"]: item for item in census["check"]["claim_evidence"]}
    evaluated = {item["evidence_id"]: item for item in result["ledger"]}
    if frozen.keys() != evaluated.keys():
        raise ValueError("A05 review denominator differs from the sealed census")
    for evidence_id, claim in frozen.items():
        if any(evaluated[evidence_id][key] != claim[key] for key in ("span", "quote", "conditions", "origin")):
            raise ValueError("A05 review changed canonical evidence")
    raw = read(pilot.path("k3-census.lock.json"))
    result["census"] = raw["revision_sha256"]
    initial_path = OUT / "a05-initial-replay.json"
    if phase == "final":
        earlier = k3_dispositions(pilot, *steps["initial"]) | {"census": result["census"]}
        if initial_path.read_bytes() != encoded(earlier):
            raise ValueError("A05 initial dispositions do not replay")
    fingerprint = lock(OUT / f"a05-{phase}-replay.json", result)
    print(encoded({"sha256": fingerprint, "summary": result["denominators"]}).decode().strip())


if __name__ == "__main__":
    {"stage": stage, "replay": replay, "regression": regression, "replay-k3": replay_k3,
     "replay-a05-initial": lambda: replay_a05("initial"),
     "replay-a05-final": lambda: replay_a05("final")}[sys.argv[1]]()
