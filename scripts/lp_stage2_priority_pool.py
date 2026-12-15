"""Freeze the 79-paper V1.0 priority pool from accepted LP2-01 prescreen evidence."""

import argparse
import csv
import io
import json
import re
from collections import Counter
from pathlib import Path

from lp_stage2_prescreen import MANIFEST_SHA256, ROOT, VERSION, canonical, sha256

BASE = ROOT / ".catalystkb" / "lp-stage2"
OUT = BASE / "priority-pool-v1.0"
SOURCE_HASHES = {
    "lp_stage2_prescreen_rows.csv": "7c8b7ba3fe75086beb8b7ed491847dbeadea80993ac8bb838eb3e6ad8987495b",
    "lp_stage2_prescreen_summary.json": "4eafdc713a8100a403beb2d895e5dfe57ea4eef6f000d02f778d325c704bca11",
}
PARENT_MEMBERS_SHA256 = "7dbe41a7afd46f1586b65d309e5fcb0eb927a9b2e7045567774bf45b04cb0609"


def abstract_hits(row, name):
    return json.loads(row[f"{name}_hits"]).get("abstract", [])


def collect(rows, rules):
    patterns = {key: re.compile(value) for key, value in rules["performance_hit_patterns"].items()}
    chosen = []
    blocked = 0
    for row in rows:
        performance = abstract_hits(row, "performance")
        hits = {
            key: [term for term in performance if pattern.search(term)]
            for key, pattern in patterns.items()
        }
        hits["experimental"] = abstract_hits(row, "experimental")
        hits["original_experiment"] = abstract_hits(row, "original_experiment")
        if row["abstract_state"] != "present" or not all(hits[key] for key in rules["required_hits"]):
            continue
        if not any(hits[key] for key in rules["any_required_hit"]):
            continue
        if rules["exclude_if_production_blocked"] and json.loads(row["production_block"]):
            blocked += 1
            continue
        priority = "P3"
        if hits["original_experiment"]:
            priority = "P1"
        elif hits["sty"]:
            priority = "P2"
        chosen.append({
            "doi": row["doi"], "title": row["title"], "priority": priority,
            "parent_pool_version": row["version"], "parent_input_sha256": row["input_fingerprint"],
            "original_k2": row["original_k2"], "original_k3": row["original_k3"],
            "production_block": row["production_block"],
            **{f"{key}_abstract_hits": canonical(value) for key, value in hits.items()},
        })
    return sorted(chosen, key=lambda row: (row["priority"], row["doi"])), blocked


def freeze_files():
    sources = {name: (BASE / name).read_bytes() for name in SOURCE_HASHES}
    if {name: sha256(raw) for name, raw in sources.items()} != SOURCE_HASHES:
        raise ValueError("LP2-01 evidence differs from the recorded fingerprints")
    summary = json.loads(sources["lp_stage2_prescreen_summary.json"])
    if (summary["snapshot_manifest_sha256"], summary["snapshot_members_sha256"]) != (
        MANIFEST_SHA256, PARENT_MEMBERS_SHA256,
    ):
        raise ValueError("LP2-01 parent pool fingerprints differ from the accepted baseline")
    rows = list(csv.DictReader(io.StringIO(sources["lp_stage2_prescreen_rows.csv"].decode("utf-8-sig"), newline="")))
    if len(rows) != 1556 or len({row["doi"] for row in rows}) != 1556 or {row["version"] for row in rows} != {VERSION}:
        raise ValueError("Unexpected LP2-01 DOI ledger or parent version")

    rules_path = Path(__file__).with_name("lp_stage2_priority_pool_rules.json")
    raw_rules = rules_path.read_text(encoding="utf-8").encode("utf-8")
    rules = json.loads(raw_rules)
    chosen, blocked = collect(rows, rules)
    counts = Counter(row["priority"] for row in chosen)
    k2 = Counter(row["original_k2"] for row in chosen)
    if counts != rules["expected_counts"] or k2 != {"potential": len(chosen)}:
        raise ValueError(f"Unexpected priority/K2 totals: {dict(counts)} / {dict(k2)}")

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(chosen[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(chosen)
    files = {"members.csv": output.getvalue().encode("utf-8-sig"), "rules.json": raw_rules}
    manifest = {
        "pool": "CatalystKB stage 2 first priority research production candidates",
        "version": "1.0", "frozen_on": "2026-12-15", "member_count": len(chosen),
        "priority_counts": dict(counts), "original_k2_counts": dict(k2),
        "source_rows": len(rows), "keyword_eligible_count": len(chosen) + blocked,
        "excluded_by_existing_production_block": blocked,
        "parent_pool": {"version": VERSION, "manifest_sha256": MANIFEST_SHA256,
                        "member_ledger_sha256": PARENT_MEMBERS_SHA256},
        "prescreen": {"task": "LP2-01", "rules_version": summary["rules_version"],
                      "rules_sha256": summary["rules_sha256"], "files_sha256": SOURCE_HASHES},
        "rules_version": rules["version"],
        "files_sha256": {name: sha256(data) for name, data in files.items()},
    }
    files["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    files = freeze_files()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        path = args.out / name
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f"Refusing to overwrite different frozen evidence: {name}")
    for name, data in files.items():
        path = args.out / name
        if not path.exists():
            path.write_bytes(data)
    print(canonical({name: sha256(data) for name, data in files.items()}))


if __name__ == "__main__":
    main()
