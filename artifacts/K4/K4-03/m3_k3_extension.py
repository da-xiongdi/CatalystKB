"""Freeze an independent K3 census before opening the submitted comparison."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from catalystkb.document_ir import _atomic
from catalystkb.offline import encoded


ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / ".catalystkb/m3-structured-query/source-first-20261202/deepseek-comparison"
SOURCE = "592bc6ac5c09cd5584ff73ced7cfc3c81c5f5205e7c64927f3b08c076f56000a"
BASELINE = "cd2aadd3bc0e0ba7593f29dfc755e4f72c0d709743322fb605d5e1bb4e60ff1a"
BASELINE_INVENTORY = "0762245e08c9b422ae3c348eee6fd1a0c523b13f38ceebb237d099929f1e53c8"
SUBMISSION = "outputs/m3-model-comparison/M3_K3_\u8865\u6837\u539f\u6587_\u8bba\u65ad\u6e05\u70b9.md"
SUBMISSION_SHA256 = "4597a30f6b08777389b4bf4032340312c84896bbfddd4d37fdbb86de7d48960d"
MATCH_TASK = "734ba5a78a8db58cfaebc9df80464bc3733151ac4903c788be8e38d8e22efe24"
FAMILY_TASKS = {
    "A01": "d0610135262db348ef3c0a9c10cc31826c475f32ca93487bb0ad0eed4654b29b",
    "A03": "ed85479915fd1047a05233595a7add3cce9b3f0dbf5020a9a91f9a935d384d29",
}
SUBMISSION_COUNTS = {"A01": 9, "A03": 5}


def read(name, expected=None):
    raw = (RUN / name).read_bytes()
    digest = sha256(raw).hexdigest()
    if expected is not None and expected != digest:
        raise ValueError(f"Frozen K3 input differs: {name}")
    return json.loads(raw), digest


def lock_raw(name, raw):
    path = RUN / name
    try:
        _atomic(path, raw, exclusive=True)
    except FileExistsError:
        if path.read_bytes() != raw:
            raise ValueError(f"Frozen K3 output differs: {name}") from None
    return sha256(raw).hexdigest()


def lock(name, value):
    return lock_raw(name, encoded(value))


def check_census(source, census):
    rows = census["claims"]
    if not rows or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Expected a non-empty census with unique IDs")
    counts = Counter()
    for row in rows:
        anchor = source[row["family"]]
        start, stop = row["char_span"]
        if not 0 <= start < stop <= len(anchor["text"]) or anchor["text"][start:stop] != row["quote"]:
            raise ValueError(f"Source evidence span does not replay: {row['id']}")
        if row["status"] not in {"context_only", "substantive", "unresolved"}:
            raise ValueError(f"Unknown source classification: {row['id']}")
        if not row["subject"] or not row["claim_zh"] or not row["attribution"] or not row["stance"]:
            raise ValueError(f"Incomplete source classification: {row['id']}")
        counts[f"{row['family']}:{row['status']}"] += 1
    return dict(counts)


def census_manifest():
    source, source_digest = read("k3-extension-source-only.json", SOURCE)
    if {(k, v["page"], v["block"]) for k, v in source["anchors"].items()} != {
        ("A01", 11, "#/texts/132"), ("A03", 3, "#/texts/49")
    }:
        raise ValueError("K3 extension source exceeds the approved blocks")
    census, census_digest = read("k3-extension-luna-census.json")
    counts = check_census(source["anchors"], census)
    manifest = {"version": "m3-model-crosscheck-0.1", "source_sha256": source_digest,
                "census_sha256": census_digest, "counts": counts,
                "ids": [row["id"] for row in census["claims"]]}
    return source, census, manifest


def seal():
    _, _, manifest = census_manifest()
    digest = lock("k3-extension-luna-census.lock.json", manifest)
    print(json.dumps(manifest | {"seal_sha256": digest}))


def stage():
    source, census, manifest = census_manifest()
    seal_raw = (RUN / "k3-extension-luna-census.lock.json").read_bytes()
    if seal_raw != encoded(manifest):
        raise ValueError("Source-only census is not sealed")
    old, _ = read("m3-crosscheck-verification.json", BASELINE)
    old_source, _ = read("luna-k3-census-verified.json", BASELINE_INVENTORY)
    if old["summary"]["k3_final"] != {"supported": 8}:
        raise ValueError("Existing scoped K3 baseline must contain eight supported rows")
    context_ids = {r["id"] for r in old["k3_context"]}
    dedup = [{key: item[key] for key in ("id", "family", "subject", "claim_zh", "conditions", "attribution", "limitations")}
             for item in old_source if item["id"] not in context_ids]
    if len(dedup) != 8:
        raise ValueError("Cross-window deduplication frame must contain eight existing claims")
    # This is the first read of the supplied comparison, after seal validation.
    raw_submission = (RUN / SUBMISSION).read_bytes()
    if sha256(raw_submission).hexdigest() != SUBMISSION_SHA256:
        raise ValueError("DeepSeek submission differs from the staged artifact")
    submission_digest = lock_raw("k3-extension-deepseek-raw.md", raw_submission)
    task = {"version": "m3-model-crosscheck-0.1", "seal_sha256": sha256(seal_raw).hexdigest(),
            "deepseek_sha256": submission_digest, "source": source["anchors"],
            "independent_inventory": census["claims"], "previous_eight_claims": dedup,
            "submitted_document": raw_submission.decode("utf-8-sig")}
    print(json.dumps({"match_task_sha256": lock("k3-extension-match-task.json", task),
                      "deepseek_sha256": submission_digest}))


def split():
    task, _ = read("k3-extension-match-task.json", MATCH_TASK)
    submitted = task["submitted_document"]
    headings = list(re.finditer(r"^## (A0[13])\s", submitted, re.M))
    if [heading[1] for heading in headings] != ["A01", "A03"]:
        raise ValueError("Expected exactly two submitted family sections")
    for index, heading in enumerate(headings):
        family = heading[1]
        end = headings[index + 1].start() if index == 0 else len(submitted)
        value = {"family": family, "source": task["source"][family],
                 "independent_inventory": [r for r in task["independent_inventory"] if r["family"] == family],
                 "previous_claims": [r for r in task["previous_eight_claims"] if r["family"] == family],
                 "submitted_document": submitted[heading.start():end]}
        print(family, lock(f"k3-extension-{family}-match-task.json", value))


def check_quote(source, record, label):
    start, end = record["char_span"]
    text = source["text"]
    quote = record["quote"]
    if 0 <= start < end <= len(text) and text[start:end] == quote:
        return record
    if not quote or text.count(quote) != 1:
        raise ValueError(f"Model quote has no matching source span: {label}")
    actual = text.index(quote)
    return record | {"reported_char_span": record["char_span"], "char_span": [actual, actual + len(quote)]}


def checked_comparisons(families=("A01", "A03")):
    units = []
    candidates = []
    bindings = {}
    revisions = []
    for family in families:
        task, task_digest = read(f"k3-extension-{family}-match-task.json", FAMILY_TASKS[family])
        result, result_digest = read(f"k3-extension-{family}-match-result.json")
        bindings[family] = {"task_sha256": task_digest, "result_sha256": result_digest}
        expected = [f"{family}-{i}" for i in range(1, SUBMISSION_COUNTS[family] + 1)]
        headings = re.findall(r"^#### (A0[13]-\d+)", task["submitted_document"], re.M)
        if headings != expected:
            raise ValueError(f"Submitted headings differ from the frozen candidate frame: {family}")
        by_unit = {item["id"]: item for item in result["units"]}
        by_candidate = {item["id"]: item for item in result["candidates"]}
        sealed = {item["id"] for item in task["independent_inventory"]}
        substantive = {item["id"] for item in task["independent_inventory"]
                       if item["status"] == "substantive"}
        previous = {item["id"] for item in task["previous_claims"]}
        if len(by_unit) != len(result["units"]) or Counter(expected) != Counter(x["id"] for x in result["candidates"]):
            raise ValueError(f"Comparison does not cover all submitted candidates: {family}")
        accounted = Counter()
        for item in by_unit.values():
            if item["family"] != family or item["status"] not in {"new", "prior_duplicate", "context_only", "unresolved"}:
                raise ValueError(f"Unexpected unit disposition: {item['id']}")
            if not set(item["luna_ids"]) <= sealed or not set(item["prior_ids"]) <= previous:
                raise ValueError(f"Unit points outside the approved inventory: {item['id']}")
            if item["status"] == "new" and not set(item["luna_ids"]) & substantive:
                raise ValueError(f"New unit needs a sealed substantive source item: {item['id']}")
            if (item["status"] == "prior_duplicate") != bool(item["prior_ids"]):
                raise ValueError(f"Prior deduplication is not traceable: {item['id']}")
            if not set(item["deepseek_ids"]) <= by_candidate.keys():
                raise ValueError(f"Unit points outside the submitted candidates: {item['id']}")
            by_unit[item["id"]] = check_quote(task["source"], item, item["id"])
            accounted.update(item["luna_ids"])
        if accounted != Counter(sealed):
            raise ValueError(f"Every sealed source item must be counted exactly once: {family}")
        for item in by_candidate.values():
            ident = item["id"]
            if item["family"] != family or item["status"] not in {
                "supported", "partial", "unresolved", "incorrect", "duplicate", "context_only"
            }:
                raise ValueError(f"Unexpected candidate disposition: {ident}")
            linked = {u["id"] for u in by_unit.values() if ident in u["deepseek_ids"]}
            if set(item["unit_ids"]) != linked:
                raise ValueError(f"Candidate links differ from the source-side comparison: {ident}")
            if item["status"] == "partial" and item["corrected"] is None:
                raise ValueError(f"Narrowing did not supply a revision: {ident}")
            if item["corrected"] is not None:
                fields = check_quote(task["source"], item["corrected"], ident)
                revision = {"id": ident, "unit_ids": item["unit_ids"],
                            "submission_sha256": task_digest,
                            "review_sha256": result_digest, "fields": fields,
                            "asset_revision": task["source"]["asset_revision"],
                            "source_revision": task["source"]["source_revision"]}
                revisions.append(revision | {"revision_sha256": sha256(encoded(revision)).hexdigest()})
        units.extend(by_unit.values())
        candidates.extend(result["candidates"])
    return units, candidates, bindings, revisions


def prepare_reverification(family):
    _, _, bindings, revisions = checked_comparisons((family,))
    task, _ = read(f"k3-extension-{family}-match-task.json", FAMILY_TASKS[family])
    value = {"version": "m3-model-crosscheck-0.1", "inputs": bindings,
             "anchor": task["source"], "corrected": revisions}
    print(json.dumps({"task_sha256": lock(f"k3-extension-{family}-reverify-task.json", value),
                      "family": family, "correction_ids": [r["id"] for r in revisions]}))


def review_revisions(revisions):
    statuses = {}
    fingerprints = {}
    for family in ("A01", "A03"):
        expected = {r["id"]: r for r in revisions if r["id"].startswith(family + "-")}
        if not expected:
            continue
        reverify, digest = read(f"k3-extension-{family}-reverify-result.json")
        task, task_digest = read(f"k3-extension-{family}-reverify-task.json")
        if task["corrected"] != list(expected.values()) or reverify["task_sha256"] != task_digest:
            raise ValueError(f"K3 reverification does not bind its frozen task: {family}")
        if Counter(x["id"] for x in reverify["checks"]) != Counter(expected.keys()):
            raise ValueError(f"K3 reverification has incomplete revision coverage: {family}")
        for check in reverify["checks"]:
            if check["revision_sha256"] != expected[check["id"]]["revision_sha256"]:
                raise ValueError("K3 reverification reviewed a different revision")
            if check["status"] not in {"supported", "unresolved", "incorrect"}:
                raise ValueError("K3 reverification used an unknown status")
            statuses[check["id"]] = check["status"]
        fingerprints[family] = digest
    return statuses, fingerprints


def one_to_one(accepted, units):
    """Return unique cross-model pairs even if a source claim was split or merged."""
    approved = {row["id"] for row in accepted}
    # A bundled source target needs every mapped part, not merely one of the split candidates.
    frame = {unit["id"] for unit in units if unit["status"] == "new" and unit["deepseek_ids"]
             and set(unit["deepseek_ids"]) <= approved}
    by_id = {row["id"]: sorted(set(row["unit_ids"]) & frame) for row in accepted}
    matched = {}

    def connect(ident, visited):
        for unit in by_id[ident]:
            if unit in visited:
                continue
            visited.add(unit)
            if unit not in matched or connect(matched[unit], visited):
                matched[unit] = ident
                return True
        return False

    for ident in sorted(by_id):
        connect(ident, set())
    return matched


def score():
    units, candidates, bindings, revisions = checked_comparisons()
    statuses, reverify_digests = review_revisions(revisions)
    new_units = [unit for unit in units if unit["status"] == "new"]
    if len({unit["id"] for unit in units}) != len(units):
        raise ValueError("Source-side comparison IDs are not globally unique")
    accepted_before = [r for r in candidates if r["status"] == "supported"]
    accepted_after = [r for r in candidates if statuses.get(r["id"], r["status"]) == "supported"]
    before = one_to_one(accepted_before, units)
    after = one_to_one(accepted_after, units)
    summary = {
        "existing_supported": 8, "new_determinable_source_targets": len(new_units),
        "new_matched_candidates_before": len(before), "new_matched_candidates_after": len(after),
        "source_target_total": 8 + len(new_units), "verified_candidate_total": 8 + len(after),
        "submitted_candidates": len(candidates), "supported_submitted_before": len(accepted_before),
        "supported_submitted_after": len(accepted_after),
        "source_threshold_met": 8 + len(new_units) >= 10,
        "candidate_threshold_met": 8 + len(after) >= 10,
        "unit_status": dict(Counter(r["status"] for r in units)),
        "initial_candidate_status": dict(Counter(r["status"] for r in candidates)),
        "corrected_status": dict(Counter(statuses.values())),
    }
    payload = {"version": "m3-model-crosscheck-0.1", "summary": summary, "inputs": bindings,
               "reverify_sha256": reverify_digests, "pairs_before": before, "pairs_after": after,
               "units": units, "candidates": candidates, "revisions": revisions, "project_api_calls": 0}
    print(json.dumps(summary | {"result_sha256": lock("m3-k3-extension-verification.json", payload)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = {"seal": seal, "stage": stage, "split": split, "score": score}
    parser.add_argument("step", choices=(*commands, "prepare-reverification"))
    parser.add_argument("--family", choices=("A01", "A03"))
    args = parser.parse_args()
    if args.step == "prepare-reverification":
        for selected in (args.family,) if args.family else ("A01", "A03"):
            prepare_reverification(selected)
    else:
        commands[args.step]()
