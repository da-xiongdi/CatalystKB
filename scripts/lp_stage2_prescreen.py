"""Run the local CatalystKB V1.0 catalytic-performance literature prescreen."""

import argparse
import csv
import hashlib
import itertools
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from catalystkb import lp_pool_snapshot
from catalystkb.literature import LiteratureRegistry
from catalystkb.literature_pool import ScopusIntake
from catalystkb.screening import freeze_doi

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.0"
MANIFEST_SHA256 = "22ba62015d0d016522df695b1c8350eacaef3573f948f1d6f1252148a6e29023"
GROUPS = ("theory", "experimental", "performance")
STATUSES = ("preliminary_exclude", "priority_candidate", "retain_clear", "retain_temporary")
DASHES = str.maketrans(dict.fromkeys("‐‑‒–—−", "-"))


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256(value):
    return hashlib.sha256(value).hexdigest()


def normalize(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text).translate(DASHES)).casefold()


def find_hits(patterns, fields):
    return {
        field: sorted({match.group() for match in patterns.finditer(text)})
        for field, text in fields.items() if patterns.search(text)
    }


def compile_rules(rules):
    return {
        group: {
            name: re.compile("|".join(f"(?:{pattern})" for pattern in patterns))
            for name, patterns in entries.items()
        }
        for group, entries in rules.items() if group in {"theory", "keywords", "evidence"}
    }


def read_inputs():
    registry = LiteratureRegistry(ROOT / ".catalystkb" / "literature")
    manifest = lp_pool_snapshot.manifest(registry, VERSION)
    digest = sha256(canonical(manifest).encode())
    if digest != MANIFEST_SHA256:
        raise ValueError("V1.0 snapshot manifest differs from the accepted fingerprint")
    members = [
        row for row in lp_pool_snapshot.members(registry, VERSION, view="included")
        if row["document_type"] == "Article"
    ]
    if len(members) != 1556 or len({row["doi"] for row in members}) != len(members):
        raise ValueError("V1.0 research scope differs from the accepted denominator")

    intake = ScopusIntake(registry)
    inputs = []
    for member in members:
        detail = intake.doi(member["doi"], batch=manifest["lp05_batch_sha256"], details=True)
        source = freeze_doi(detail)
        if len(source.versions) != 1 or source.blockers or source.preferred_source is None:
            raise ValueError("V1.0 research member does not have a unique source")
        version = source.versions[0]
        if version.identity.input_sha256 != member["fingerprint"] or version.fields.title != member["title"]:
            raise ValueError("V1.0 research member differs from its registered source")
        values = next(row["values"] for row in detail["sources"] if all(
            row[key] == value for key, value in detail["preferred_source"].items()
        ))
        keywords = {
            field: value for field, value in values.items()
            if "keyword" in field.casefold() and value.strip()
        }
        inputs.append({
            "member": member, "abstract_state": version.abstract_state,
            "abstract": version.fields.abstract or "", "keywords": keywords,
        })
    return manifest, inputs


def screen(item, rules):
    member = item["member"]
    fields = {"title": normalize(member["title"])}
    if item["abstract_state"] == "present":
        fields["abstract"] = normalize(item["abstract"])
    fields.update({field: normalize(value) for field, value in item["keywords"].items()})
    methods = {key: find_hits(pattern, fields) for key, pattern in rules["theory"].items()}
    methods = {key: matches for key, matches in methods.items() if matches}
    keyword_hits = {
        key: find_hits(pattern, fields) for key, pattern in rules["keywords"].items()
    }
    evidence = {
        key: find_hits(pattern, fields) for key, pattern in rules["evidence"].items()
    }
    reason_fields = {f"v1_reason_{index}": normalize(reason)
                     for index, reason in enumerate(member["reasons"], start=1)}
    prior_original = find_hits(rules["evidence"]["historical_original"], reason_fields)
    experimental = bool(keyword_hits["experimental"])
    performance = bool(keyword_hits["performance"])
    direct_experiment = bool(evidence["original_experiment"])

    if item["abstract_state"] != "present":
        status, reason = "retain_temporary", "abstract_unavailable"
    elif member["blockers"]:
        status, reason = "retain_temporary", "existing_conflicting_evidence"
    elif direct_experiment and performance and not evidence["secondary_attribution"]:
        status, reason = "retain_clear", "original_experiment_wording_and_performance_signal"
    elif methods and (experimental or performance or direct_experiment or prior_original):
        status, reason = "retain_temporary", "theory_with_experiment_or_performance_signal"
    elif evidence["secondary_attribution"] and not (
        experimental or performance or direct_experiment or prior_original
    ):
        status, reason = "preliminary_exclude", "explicit_secondary_data_attribution"
    elif methods and not (experimental or performance):
        if "title" in evidence["computation_scope"] and "abstract" in evidence["computational_action"]:
            status, reason = "preliminary_exclude", "computational_title_and_abstract_study_attribution"
        else:
            status, reason = "priority_candidate", "theory_without_experiment_or_performance_keyword"
    else:
        status, reason = "retain_temporary", "insufficient_original_performance_evidence"

    review = member["review"] or {}
    decision = member["production_decision"] or {}
    blocked = review.get("reviewed_label") == "irrelevant" or (
        decision.get("kind") == "user_confirmed_disposition" and decision.get("status") == "exclude"
    )
    return {
        "doi": member["doi"],
        "title": member["title"],
        "version": VERSION,
        "input_fingerprint": member["fingerprint"],
        "original_disposition": member["original_status"],
        "effective_disposition": member["effective_status"],
        "original_k2": member["k2"],
        "original_k3": member["k3"],
        "k2_candidate": member["k2"] == "potential",
        "k3_candidate": member["k3"] == "potential",
        "abstract_state": item["abstract_state"],
        "keyword_fields": sorted(item["keywords"]),
        "theory_hit": bool(methods),
        "experimental_hit": experimental,
        "performance_hit": performance,
        "theory_methods": methods,
        "experimental_hits": keyword_hits["experimental"],
        "performance_hits": keyword_hits["performance"],
        "original_experiment_hits": evidence["original_experiment"],
        "computation_scope_hits": evidence["computation_scope"],
        "computational_action_hits": evidence["computational_action"],
        "secondary_attribution_hits": evidence["secondary_attribution"],
        "historical_original_hits": prior_original,
        "screening_status": status,
        "reason": reason,
        "production_block": blocked,
        "existing_review": review,
        "existing_production_decision": decision,
        "existing_reasons": member["reasons"],
        "existing_evidence_locations": member["evidence"],
        "existing_blockers": member["blockers"],
    }


def summarize(rows, rules):
    status_counts = Counter(row["screening_status"] for row in rows)
    combinations = ["".join(flags) for flags in itertools.product("01", repeat=3)]
    k2_labels = sorted({row["original_k2"] for row in rows})
    by_combination = {key: dict.fromkeys(k2_labels, 0) for key in combinations}
    method_counts = Counter()
    for row in rows:
        combination = "".join(str(int(row[f"{group}_hit"])) for group in GROUPS)
        by_combination[combination][row["original_k2"]] += 1
        method_counts.update(row["theory_methods"].keys())

    blocks = sum(row["production_block"] for row in rows)
    exclusions = status_counts["preliminary_exclude"]
    overlap = sum(row["production_block"] and row["screening_status"] == "preliminary_exclude" for row in rows)
    mixed = [row for row in rows if row["theory_hit"] and row["experimental_hit"]]
    mixed_original = [row for row in rows if row["theory_hit"] and row["original_experiment_hits"]]
    return {
        "input_count": len(rows),
        "abstract_state": dict(Counter(row["abstract_state"] for row in rows)),
        "available_keyword_count": sum(bool(row["keyword_fields"]) for row in rows),
        "category_hits": {group: sum(row[f"{group}_hit"] for row in rows) for group in GROUPS},
        "combination_order": GROUPS,
        "eight_combinations": {key: sum(values.values()) for key, values in by_combination.items()},
        "combination_by_original_k2": by_combination,
        "theory_method_hits": {key: method_counts[key] for key in rules["theory"]},
        "status_counts": {key: status_counts[key] for key in STATUSES},
        "reason_counts": dict(Counter(row["reason"] for row in rows)),
        "exclusions_by_original_k2": dict(Counter(
            row["original_k2"] for row in rows if row["screening_status"] == "preliminary_exclude"
        )),
        "candidates_by_original_k2": dict(Counter(
            row["original_k2"] for row in rows if row["screening_status"] == "priority_candidate"
        )),
        "blocked_by_status": dict(Counter(row["screening_status"] for row in rows if row["production_block"])),
        "before_after": {
            "before": len(rows),
            "after_preliminary_exclude": len(rows) - exclusions,
            "production_block": blocks,
            "exclude_block_overlap": overlap,
            "after_both": len(rows) - exclusions - blocks + overlap,
            "preliminary_reduction_pct": 100 * exclusions / len(rows),
            "reduction_using_both_pct": 100 * (exclusions + blocks - overlap) / len(rows),
        },
        "mixed_protection": {
            "theory_and_experimental": len(mixed),
            "theory_and_experimental_excluded": sum(row["screening_status"] == "preliminary_exclude" for row in mixed),
            "theory_and_original_experiment": len(mixed_original),
            "theory_and_original_experiment_excluded": sum(row["screening_status"] == "preliminary_exclude" for row in mixed_original),
        },
    }


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / ".catalystkb" / "lp-stage2")
    args = parser.parse_args()
    rules_path = Path(__file__).with_name("lp_stage2_prescreen_rules.json")
    raw_rules = rules_path.read_bytes()
    rules_doc = json.loads(raw_rules)
    rules = compile_rules(rules_doc)
    manifest, inputs = read_inputs()
    rows = [screen(item, rules) for item in inputs]
    summary = summarize(rows, rules)
    summary.update({
        "version": VERSION, "rules_version": rules_doc["version"], "rules_sha256": sha256(raw_rules),
        "script_sha256": sha256(Path(__file__).read_bytes()),
        "snapshot_manifest_sha256": MANIFEST_SHA256, "snapshot_members_sha256": manifest["member_sha256"],
        "input_sha256": sha256(canonical(inputs).encode()),
    })

    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "lp_stage2_prescreen_rows.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({key: value if isinstance(value, str) else canonical(value)
                          for key, value in row.items()} for row in rows)
    examples = {status: [row for row in rows if row["screening_status"] == status][:2] for status in STATUSES}
    examples["manual_production_block"] = [row for row in rows if row["production_block"]][:2]
    examples["theory_with_original_experiment"] = [
        row for row in rows if row["theory_hit"] and row["original_experiment_hits"]
    ][:2]
    examples["missing_abstract"] = [row for row in rows if row["abstract_state"] != "present"][:2]
    write_json(args.out / "typical_examples.json", examples)
    write_json(args.out / "lp_stage2_prescreen_summary.json", summary)
    print(canonical({"input_count": len(rows), "status_counts": summary["status_counts"],
                     "production_block": summary["before_after"]["production_block"]}))


if __name__ == "__main__":
    main()
