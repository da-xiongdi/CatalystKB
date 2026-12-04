"""Mask existing K4 candidates and replay independent model-audit scoring."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from score import score


TASK = Path(__file__).resolve().parent
ROOT = TASK.parents[2]
K4 = ROOT / ".catalystkb/k4-02"
AUDIT = K4 / "model-audit"
RUN = K4 / "runs"
FAMILIES = ("A01", "A03")
CHANNELS = ("K2", "K3")
VERSION = "k4-model-audit-0.1"
SUPPORT = {"correct", "wrong", "unknown", "unchecked", "failure"}


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


def fingerprint(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    raw = encode(data)
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"locked file differs: {path.name}")
    else:
        path.write_bytes(raw)
    return fingerprint(raw)


def unique(rows, field, label):
    by_id = {row[field]: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError(f"duplicate {label}")
    return by_id


def opaque(label):
    return fingerprint(f"{VERSION}|{label}".encode())[:20]


def freeze_candidates():
    manifest = read(TASK / "run_record.json")
    expected = {row["name"]: row["sha256"] for row in manifest["run_artifacts"]}
    names = ("a-full.json", "b2.json", "c1-r2.json", "c2-r2.json")
    if any(fingerprint((RUN / name).read_bytes()) != expected[name] for name in names):
        raise ValueError("candidate or disposition fingerprint differs from K4-02")
    draft, b_reviewed, revised, c_reviewed = (read(RUN / name) for name in names)
    b, c = (unique(d["reviews"], "candidate", "historical disposition") for d in (b_reviewed, c_reviewed))
    source = read(K4 / "source/payload.json")["sources"]
    prior = read(K4 / "score-r2-final/score_model_opaque.json")
    prior_plans = read(K4 / "score-r2-final/scheme_map.json")
    # The prior integrated ledger includes deterministic evidence overlays,
    # which were part of the actual simulated A/B/C disposition.
    dispositions = {row["id"]: row["disposition"] for row in prior["candidates"]}
    from book import code
    plans = {name: opaque(f"plan/{name}") for name in "ABC"}
    frames = {family: {} for family in FAMILIES}
    exposures = []
    public_fields = ("family", "channel", "group", "claim", "value", "unit",
                     "conditions", "attribution", "stage", "evidence")
    for plan, candidates, historical in (("A", draft, None), ("B", draft, b), ("C", revised, c)):
        for original in candidates["records"]:
            projection = {key: original[key] for key in public_fields}
            anchor = projection["family"]
            evidences = {block["id"]: block for block in source[anchor]["blocks"]}
            requires_valid_addresses = True
            for pointer in projection["evidence"]:
                block = evidences.get(pointer.get("block"))
                if block is None:
                    requires_valid_addresses = False
                elif pointer.get("row") is not None or pointer.get("col") is not None:
                    row, col = pointer.get("row"), pointer.get("col")
                    requires_valid_addresses &= isinstance(row, int) and isinstance(col, int) and any(
                        cell["row"] <= row < cell["row"] + cell["row_span"]
                        and cell["col"] <= col < cell["col"] + cell["col_span"]
                        for cell in block.get("cells", [])
                    )
            # Group is scientific context in the study; no run ID or disposition is included.
            mask = opaque("proposal/" + fingerprint(encode(projection)))
            frames[anchor][mask] = {"id": mask} | projection
            ident = original["id"]
            historic_id = code(f"candidate/{plan}/{ident}")
            if not any(row["id"] == historic_id and row["plan"] == prior_plans[plan]
                       for row in prior["candidates"]):
                raise ValueError("candidate missing from historical disposition frame")
            if historical is not None and ident not in historical:
                raise ValueError("candidate was absent from historical verifier")
            parent = original.get("parent") if plan == "C" else ident
            lineage = opaque("existing/" + parent) if parent else opaque("new/" + ident)
            exposures.append({"id": historic_id, "plan": plans[plan], "masked_id": mask,
                              "lineage": lineage, "family": anchor, "channel": projection["channel"],
                              "disposition": dispositions[historic_id],
                              "address_valid_in_frozen_ir": bool(requires_valid_addresses and projection["evidence"])})
    frame_hashes = {}
    for family, by_id in frames.items():
        frame = {"family": family, "candidates": [row for _, row in sorted(by_id.items())]}
        frame_hashes[family] = write(AUDIT / f"{family}-candidates.json", frame)
    write(AUDIT / "mapping.json", {"plans": plans, "exposures": exposures, "frames_sha256": frame_hashes})
    print(json.dumps({a: {"count": len(f), "sha256": frame_hashes[a]} for a, f in frames.items()}))


def masked_book(final=False):
    mapping = read(AUDIT / "mapping.json")
    plans = sorted(mapping["plans"].values())
    pairs = [[a, b] for index, a in enumerate(plans) for b in plans[index + 1:]]
    book = {"plans": plans, "families": list(FAMILIES), "channels": list(CHANNELS),
            "targets": [], "candidates": [], "pair_order": pairs}
    exposure_log = {}
    selected_targets = read(AUDIT / "selected_targets.json")
    for family in FAMILIES:
        candidates_path = AUDIT / f"{family}-candidates.json"
        if fingerprint(candidates_path.read_bytes()) != mapping["frames_sha256"][family]:
            raise ValueError("blinded candidate frame fingerprint changed")
        candidates = read(candidates_path)
        locked = selected_targets[family]
        targets_path = AUDIT / locked["file"]
        if locked["sha256"] != fingerprint(targets_path.read_bytes()):
            raise ValueError("source-first reference fingerprint changed")
        targets = read(targets_path)
        reference = unique(targets["targets"], "id", "source target")
        if targets["family"] != family or not targets.get("visual_checked"):
            raise ValueError("independent table inspection is missing")
        for key, row in reference.items():
            group = row["group"]
            if family == "A03" and row["channel"] == "K2":
                position = re.search(r"Table 1 row (\d+)", row["location"], re.I)
                if position:
                    group = f"Table 1 sample row {position[1]}"
            book["targets"].append({
                "id": opaque(f"target/{family}/{key}"), "family": family, "channel": row["channel"],
                "group": opaque(f"group/{family}/{group}"), "status": row["status"], "layer": "source"})
        frame = unique(candidates["candidates"], "id", "masked candidate")
        names = ([f"A01-{channel}-decisions-v2.json" for channel in CHANNELS]
                 if family == "A01" else [f"{family}-decisions-v2.json"])
        if final and family == "A01":
            names[1] = "A01-K3-decisions-v3.json"
        opinion_rows = []
        unchecked_notes = 0
        decision_hashes = {}
        for name in names:
            decision_path = AUDIT / name
            audited = read(decision_path)
            if audited["family"] != family:
                raise ValueError("decision family mismatch")
            assigned = next((channel for channel in CHANNELS if channel in name), None)
            if assigned and any(frame.get(row["id"], {}).get("channel") != assigned for row in audited["decisions"]):
                raise ValueError("decision outside its assigned channel")
            opinion_rows.extend(audited["decisions"])
            unchecked_notes += len(audited["unchecked"])
            decision_hashes[name] = fingerprint(decision_path.read_bytes())
        decisions = unique(opinion_rows, "id", "blinded decision")
        if not decisions.keys() <= frame.keys():
            raise ValueError("decision refers to out-of-frame candidate")
        issues = Counter()
        for occurrence in mapping["exposures"]:
            if occurrence["family"] != family:
                continue
            decision = decisions.get(occurrence["masked_id"])
            support, eligible, critical, target = "unchecked", "unknown", False, None
            if decision:
                support, eligible, critical = (decision[key] for key in ("support", "eligible", "critical"))
                target = decision.get("target")
                if support not in SUPPORT or eligible not in {"yes", "no", "unknown"} or not isinstance(critical, bool):
                    raise ValueError("invalid review disposition")
                if target is not None:
                    bound = reference.get(target)
                    if bound is None or bound["channel"] != occurrence["channel"]:
                        issues["unbound_or_cross_channel_target"] += 1
                        target = None
                        if not final or support == "correct":
                            support, eligible = "unknown", "unknown"
                        bound = None
                else:
                    bound = None
                if support == "correct" and (not bound or bound["status"] != "known"):
                    issues["positive_without_known_reference"] += 1
                    support, eligible = "unknown", "unknown"
                if eligible == "yes" and support != "correct":
                    issues["eligible_without_support"] += 1
                    eligible = "unknown"
                if not occurrence["address_valid_in_frozen_ir"]:
                    issues["unreplayable_evidence_locator"] += 1
                    support, eligible, critical = "wrong", "no", True
            occurrence = {k: occurrence[k] for k in ("id", "plan", "family", "channel", "lineage", "disposition")}
            book["candidates"].append(occurrence | {
                "layer": "source", "support": support, "eligible": eligible, "critical": critical,
                "target": opaque(f"target/{family}/{target}") if target is not None else None,
            })
        exposure_log[family] = {
            "targets_sha256": fingerprint(targets_path.read_bytes()),
            "decisions_sha256": decision_hashes,
            "candidates_sha256": mapping["frames_sha256"][family],
            "source_targets": dict(Counter(f"{x['channel']}/{x['status']}" for x in reference.values())),
            "source_unchecked_note_count": len(targets["unchecked"]),
            "decision_unchecked_note_count": unchecked_notes,
            "audited_unique": len(decisions), "unchecked_unique": len(frame) - len(decisions),
            "include_issues": dict(issues),
        }
    suffix = "-final" if final else ""
    write(AUDIT / f"private_manifest{suffix}.json", exposure_log)
    print(write(AUDIT / f"book{suffix}.json", book))


def flip(counter):
    return {"->".join(key.split("->")[::-1]): value for key, value in counter.items()}


def summarize(final=False):
    suffix = "-final" if final else ""
    scores_path = AUDIT / f"scored{suffix}.json"
    raw = read(scores_path)
    book = read(AUDIT / f"book{suffix}.json")
    if raw != score(book):
        raise ValueError("independent and custodian scoring outcomes differ")
    ids = {value: key for key, value in read(AUDIT / "mapping.json")["plans"].items()}
    rows = []
    for item in raw["results"]:
        if item["layer"] != "source" or item["channel"] is None:
            continue
        row = dict(item, plan=ids[item["plan"]])
        row["model_sample_minima_met"] = row.pop("gate_sufficient")
        row["model_numerical_thresholds_met"] = row.pop("threshold_pass")
        rows.append(row)
    pairs = []
    for item in raw["paired"]:
        a, b = (ids[item[key]] for key in ("from", "to"))
        if {a, b} == {"A", "C"}:
            continue
        row = dict(item)
        row["from"], row["to"] = sorted((a, b))
        if a > b:
            row["target_recall_transitions"] = flip(row["target_recall_transitions"])
            row["candidate_transitions"] = {key: flip(value) for key, value in row["candidate_transitions"].items()}
        pairs.append(row)
    output = {
        "version": VERSION, "reference_type": "independent_model_audit", "results": rows, "paired": pairs,
        "masked_scoring_sha256": fingerprint(scores_path.read_bytes()),
        "frame": read(AUDIT / f"private_manifest{suffix}.json"),
    }
    write((TASK if final else AUDIT) / "model_audit_scores.json", output)


if __name__ == "__main__":
    {"mask": freeze_candidates, "book": masked_book, "summarize": summarize,
     "book-final": lambda: masked_book(final=True),
     "summarize-final": lambda: summarize(final=True)}[sys.argv[1]]()
