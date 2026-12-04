"""Assemble private, scheme-masked K4 scoring inputs without exposing source text."""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata
from uuid import UUID, uuid5


TASK = Path(__file__).resolve().parent
PRIVATE = TASK.parents[2] / ".catalystkb/k4-02"
RUN = PRIVATE / "runs"
FAMILIES = ["A01", "A03"]
CHANNELS = ["K2", "K3"]
VERSION = "k4-quality-0.1"
NAMESPACE = UUID("557555e9-d161-4b7a-b239-3667b043ac77")


def read(path):
    return json.loads(path.read_bytes())


def freeze(path, value):
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    if path.exists() and path.read_bytes() != raw:
        raise ValueError(f"existing locked result differs: {path.name}")
    path.write_bytes(raw)


def code(key):
    return str(uuid5(NAMESPACE, key))


def normal(value):
    return "".join(unicodedata.normalize("NFKC", str(value)).casefold().replace("−", "-").split())


def flatten(value):
    if isinstance(value, dict):
        return " ".join(flatten(v) for v in value.values())
    if isinstance(value, list):
        return " ".join(flatten(v) for v in value)
    return str(value or "")


def indexed(rows, field):
    index = {row[field]: row for row in rows}
    if len(rows) != len(index):
        raise ValueError(f"duplicate {field}")
    return index


def matches_cell(candidate, position, block):
    return any(e.get("block") == block and e.get("row") == position["row"]
               and e.get("col") == position["column"] for e in candidate["evidence"])


def directed_checks(ref, candidates, *, match_ratio_roles):
    results = []
    block = ref["table_block"]
    for index, item in enumerate(ref["confirmed"]):
        field = item.get("field", "confirmed_ratio_column")
        label = None
        if "value_evidence" in item:
            evidence = item["value_evidence"]
            label = "measured" if field.startswith("measured") else "predict"
        elif "value" in item:
            evidence = item["value"]
            label = item["column_label"]["literal"]
        else:
            evidence = next(c["value_evidence"] for c in ref["confirmed"]
                            if c.get("field") == "measured_co2_conversion")
        selected = [row for row in candidates if matches_cell(row, evidence, block)]
        row = selected[0] if len(selected) == 1 else None
        if row is None:
            state = "missing" if not selected else "ambiguous"
        elif label is None:
            context = flatten([row.get("conditions"), row.get("claim"), row.get("value")])
            low, high = (re.escape(item[f"{edge}_literal"]) for edge in ("start", "end"))
            window = re.search(rf"(?<![\d.]){low}(?![\d.]).{{0,35}}(?<![\d.]){high}(?![\d.])",
                               unicodedata.normalize("NFKC", context))
            note = any(e.get("block") == item["footnote_evidence"]["block"] for e in row["evidence"])
            if window and note and re.search(r"averag|mean|平均", context, flags=re.I):
                state = "verified"
            else:
                state = "unresolved_binding"
        else:
            equals = normal(row.get("value")) == normal(evidence["literal"])
            qualifier = normal(flatten([row.get("claim"), row.get("attribution"), row.get("conditions")]))
            if "column_label" in item:
                header_link = matches_cell(row, item["column_label"], block)
                label_match = normal(label) in qualifier or header_link
                if match_ratio_roles:
                    expected = normal(label).replace("cu:zn", "cu/zn")
                    described = qualifier.replace("cu:zn", "cu/zn")
                    for role in (("cu/zn", "bulk", "icp-ms"), ("cu/zn", "surface", "xps")):
                        if all(term in expected for term in role):
                            label_match = label_match or all(term in described for term in role)
            else:
                label_match = label in qualifier or (
                    label == "measured" and any(term in qualifier for term in ("experiment", "observed", "实测")))
                equals = equals and normal(row.get("unit")) == normal(item["unit"])
            state = ("verified" if equals and label_match else
                     "literal_or_unit_mismatch" if not equals else "unresolved_binding")
        results.append({"index": index, "field": field, "state": state, "record": row["id"] if row else None})
    return results


def evidence_issues(record, source):
    blocks = {node["id"]: node for node in source["blocks"]}
    issues = []
    if not record.get("evidence"):
        return ["no_evidence"]
    for pointer in record["evidence"]:
        node = blocks.get(pointer.get("block"))
        if node is None:
            issues.append("evidence_outside_payload")
        elif pointer.get("row") is not None or pointer.get("col") is not None:
            row, col = pointer.get("row"), pointer.get("col")
            if not isinstance(row, int) or not isinstance(col, int) or not any(
                       c["row"] <= row < c["row"] + c["row_span"]
                       and c["col"] <= col < c["col"] + c["col_span"]
                       for c in node.get("cells", [])):
                issues.append("missing_table_address")
    return issues


def table_position(record):
    for pointer in record["evidence"]:
        if pointer.get("row") is not None and pointer.get("col") is not None:
            return (record["family"], record["channel"], pointer["block"], pointer["row"], pointer["col"])
    return None


def risk_class(candidate, review):
    text = flatten(candidate.get("risk", [])).casefold()
    if review["support"] not in {"correct", "unchecked"} or review["disposition"] == "isolate":
        text = f"{text} {flatten(review.get('reason')).casefold()}"
    for index, pattern in enumerate((
        r"identity|attribut|shared|prior|reus|cit|归属|转引|身份",
        r"unknown|missing|unit|basis|report|窗|单位|缺失",
        r"condition|conflict|stance|causal|条件|立场|冲突",
    )):
        if re.search(pattern, text):
            return index
    if text.strip() or review["support"] not in {"correct", "unchecked"} or review["disposition"] == "isolate":
        return 3
    return None


def build():
    round_name = sys.argv[1] if len(sys.argv) == 2 else "initial"
    if round_name not in {"initial", "r2", "r2-final"}:
        raise ValueError("unknown correction round")
    suffix = "" if round_name == "initial" else "-r2"
    output = PRIVATE / f"score-{round_name}"
    output.mkdir(exist_ok=True)
    source = read(PRIVATE / "source/payload.json")["sources"]
    references = read(PRIVATE / "reference.json")
    preflight = read(PRIVATE / "preflight.json")
    a = indexed(read(RUN / "a-full.json")["records"], "id")
    b1 = indexed(read(RUN / "b1-full.json")["records"], "id")
    b2 = indexed(read(RUN / "b2.json")["reviews"], "candidate")
    initial_c = indexed(read(RUN / "c1.json")["records"], "id")
    initial_review = indexed(read(RUN / "c2.json")["reviews"], "candidate")
    c = indexed(read(RUN / f"c1{suffix}.json")["records"], "id")
    c2 = indexed(read(RUN / f"c2{suffix}.json")["reviews"], "candidate")
    if a.keys() != b2.keys() or c.keys() != c2.keys():
        raise ValueError("the independent reviewer did not account for every candidate")
    assessed_a = {}
    for ident, record in initial_c.items():
        parent = record["parent"]
        if parent in a and all(record.get(key) == value for key, value in a[parent].items()
                               if key not in {"id", "risk"}):
            assessed_a[parent] = initial_review[ident]
    if assessed_a.keys() != a.keys():
        raise ValueError("original visual assessment does not cover exactly the A scientific content")
    for filename in ("b2.json", "c2.json", f"c2{suffix}.json"):
        checks = indexed(read(RUN / filename)["source_checks"], "target")
        if checks.keys() != b1.keys():
            raise ValueError(f"{filename} did not account for every census record")
    identity = {scheme: code("scheme/" + scheme) for scheme in "ABC"}
    freeze(output / "scheme_map.json", identity)
    plans = sorted(identity.values())
    base = dict(plans=plans, families=FAMILIES, channels=CHANNELS, targets=[], candidates=[])
    diag = dict(base, targets=[], candidates=[])
    pair_orders = [[plans[0], plans[1]], [plans[0], plans[2]], [plans[1], plans[2]]]
    diag["pair_order"] = base["pair_order"] = pair_orders
    census = {}
    positions = {}
    source_aliases = {}
    lineage = read(RUN / "b1-full.json").get("source_lineage", {})
    revision_disagreements = [family for family, entries in lineage.items()
                              if entries.get("source_version") != source[family]["source_version"]]
    audit = {"rule_overlays": [], "directed": {}, "sample_frames": {}, "census_aliases": source_aliases,
             "census_summary_revision_disagreements": revision_disagreements}
    for ident, target in b1.items():
        family, channel = target["family"], target["channel"]
        issue = evidence_issues(target, source[family])
        position = table_position(target)
        if position in positions:
            earlier = positions[position]
            source_aliases[ident] = earlier
            census[ident] = census[earlier]
            continue
        if position is not None:
            positions[position] = ident
        indexed_literal_only = ident.startswith(f"{family}-cell-")
        # The A03 table has two ratio columns for each of the four reported samples.
        a03_ratio = position is not None and family == "A03" and channel == "K2" and (
            1 <= position[3] <= 4 and 1 <= position[4] <= 2)
        unqualified = indexed_literal_only and not a03_ratio
        status = "unknown" if issue or target.get("source_status") == "unknown" or unqualified else "known"
        row = {"id": code("target/" + ident), "family": family, "channel": channel, "layer": "source",
               "status": status, "group": code(f"group/{family}/{target['group']}")}
        diag["targets"].append(row)
        census[ident] = row
    entries = {}
    for scheme, candidates, reviews in (("A", a, assessed_a), ("B", a, assessed_a), ("C", c, c2)):
        entries[scheme] = {}
        for ident, record in candidates.items():
            family, channel = record["family"], record["channel"]
            review = reviews[ident]
            lineage_id = record.get("parent") if scheme == "C" else ident
            if lineage_id is not None and (lineage_id not in a or a[lineage_id]["family"] != family
                                           or a[lineage_id]["channel"] != channel):
                raise ValueError("parent lineage points outside the record's scope")
            lineage_seed = f"existing/{lineage_id}" if lineage_id else f"added/{ident}"
            lineage = code(lineage_seed)
            target = census.get(review.get("target"))
            support = review["support"]
            eligible = review["eligible"]
            disposition = ("release" if scheme == "A" else b2[ident]["disposition"]
                           if scheme == "B" else review["disposition"])
            issue = evidence_issues(record, source[family])
            if target and (target["family"], target["channel"]) != (family, channel):
                issue.append("mismatched_target_channel_or_family")
                target = None
            if issue:
                support, eligible = "wrong", "no"
                if scheme != "A":
                    disposition = "isolate"
                audit["rule_overlays"].append({"plan": scheme, "record": ident, "issues": issue})
            elif support == "correct" and (not target or target["status"] != "known"):
                support, eligible = "unknown", "unknown"
                if scheme != "A":
                    disposition = "isolate"
                audit["rule_overlays"].append({"plan": scheme, "record": ident,
                                               "issues": ["positive_without_adjudicable_source_target"]})
            row = {"id": code(f"candidate/{scheme}/{ident}"), "plan": identity[scheme], "family": family,
                   "channel": channel, "layer": "source", "support": support,
                   "disposition": disposition, "eligible": eligible, "critical": bool(issue or review["critical"]),
                   "lineage": lineage, "target": target["id"] if target else None}
            diag["candidates"].append(row)
            entries[scheme][ident] = (row, record, review, lineage_seed)

    for family in FAMILIES:
        anchor = preflight["assets"][family]["selected_anchor"]["block"]
        targets = {census[i]["id"] for i, target in b1.items() if target["family"] == family
                   and any(e.get("block") == anchor for e in target["evidence"])}
        for item in diag["targets"]:
            if item["id"] in targets:
                base["targets"].append(item | {"status": "unchecked"})
        for scheme in "ABC":
            for item, record, _, _ in entries[scheme].values():
                if item["family"] != family:
                    continue
                if item["target"] in targets or any(e.get("block") == anchor for e in record["evidence"]):
                    target = item["target"] if item["target"] in targets else None
                    base["candidates"].append(item | {"support": "unchecked", "eligible": "unknown",
                                                       "target": target})

        by_lineage = defaultdict(list)
        for scheme in "ABC":
            for item, record, review, lineage_seed in entries[scheme].values():
                if item["family"] == family:
                    by_lineage[lineage_seed].append((item, record, review))
        for layer in ("release", "complex"):
            frame = []
            for seed, bundle in by_lineage.items():
                risk = [r for _, record, review in bundle if (r := risk_class(record, review)) is not None]
                if layer == "release" and not any(item["disposition"] == "release" for item, _, _ in bundle):
                    continue
                if layer == "complex" and not risk:
                    continue
                type_name = "ExperimentalObservation" if bundle[0][0]["channel"] == "K2" else "KnowledgeClaim"
                key = f"{type_name}/{code(seed)}/{code('root_revision/' + seed)}"
                hashed = sha256(f"{VERSION}|{source[family]['doi']}|{layer}|{key}".encode()).hexdigest()
                frame.append((min(risk) if risk and layer == "complex" else 0, hashed, key, seed))
            frame.sort()
            selected = frame[0][3] if frame else None
            audit["sample_frames"][f"{family}/{layer}"] = {
                "frame": frame, "selected": selected,
                "review_status": "unchecked_by_human" if selected else "empty",
                "scheme_dispositions": {scheme: [item["disposition"] for item, _, _, seed in entries[scheme].values()
                                                  if seed == selected] for scheme in "ABC"},
            }
            if selected is None:
                continue
            for item, _, _ in by_lineage[selected]:
                base["candidates"].append(item | {"id": code(layer + item["id"]), "layer": layer,
                                                   "support": "unchecked", "eligible": "unknown", "target": None})

    for directed in references["directed"]:
        ref = directed["original"]
        family = ref["asset"]["alias"]
        audit["directed"][family] = checks = {}
        for scheme in "ABC":
            candidates = [record for item, record, _, _ in entries[scheme].values()
                          if item["family"] == family and item["channel"] == "K2"]
            checks[scheme] = directed_checks(ref, candidates, match_ratio_roles=round_name == "r2-final")
        for index, field in enumerate(ref["confirmed"]):
            target = code(f"directed/{family}/{index}")
            base["targets"].append({"id": target, "family": family, "channel": "K2", "layer": "directed",
                                    "status": "known", "group": code(f"directed/{family}")})
            for scheme in "ABC":
                check = checks[scheme][index]
                if check["record"] is None:
                    continue
                item, _, _, _ = entries[scheme][check["record"]]
                state = check["state"]
                support = ("correct" if state == "verified" else
                           "wrong" if state == "literal_or_unit_mismatch" else "unknown")
                base["candidates"].append(
                    item | {"id": code(f"{scheme}/{target}"), "layer": "directed", "support": support,
                            "eligible": "unknown", "critical": False, "target": target, "lineage": target})

    freeze(output / "integration_private.json", audit)
    freeze(output / "score_primary_opaque.json", base)
    freeze(output / "score_model_opaque.json", diag)


if __name__ == "__main__":
    build()
