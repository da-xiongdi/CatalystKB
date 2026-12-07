"""Recompute LP-01 baseline from the Scopus export without importing any rows."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "docs/export_f52d56c2-4e16-4a0e-a2a1-c518359e4d70_2026-12-04T063342.968351975.csv"
DOI_WRAPPER = re.compile(r"^(?:doi:|https?://(?:dx\.)?doi\.org/)", re.IGNORECASE)
DOI_SHAPE = re.compile(r"10\.\d{4,9}/\S+")
TYPES = {"Article", "Review"}


def normalize_doi(value):
    normalized = value.strip()
    while match := DOI_WRAPPER.match(normalized):
        normalized = normalized[match.end():].strip()
    return normalized.lower()


def missing_abstract(record):
    return record["Abstract"].strip().lower() in {"", "[no abstract available]"}


def compute(source):
    raw = source.read_bytes()
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader)
    required = {"DOI", "Document Type", "Title", "Abstract", "Year"}
    if not required <= set(header) or len(set(header)) != len(header):
        raise ValueError("missing required or duplicate CSV headers")

    records = []
    for number, fields in enumerate(reader, 1):
        if len(fields) != len(header):
            raise ValueError(f"wrong column count at logical data row {number}")
        records.append(dict(zip(header, fields), data_row=number))

    normalized_records = [(normalize_doi(record["DOI"]), record) for record in records]
    groups = defaultdict(list)
    doi_counts = Counter(doi for doi, _ in normalized_records if doi)
    doi_types = Counter(record["Document Type"].strip() for doi, record in normalized_records if doi)
    no_doi_types = Counter(record["Document Type"].strip() for doi, record in normalized_records if not doi)
    for doi, record in normalized_records:
        if doi and record["Document Type"].strip() in TYPES:
            groups[doi].append(record)
    eligible = [record for group in groups.values() for record in group]

    return {
        "protocol": "lp-intake-1.0",
        "input_path": source.resolve().relative_to(ROOT).as_posix(),
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "byte_count": len(raw),
        "utf8_bom": raw.startswith(b"\xef\xbb\xbf"),
        "columns": header,
        "last_physical_line": reader.line_num,
        "raw_records": len(records),
        "records_without_doi": sum(no_doi_types.values()),
        "records_with_doi": sum(doi_types.values()),
        "unique_nonempty_dois_before_type_filter": len(doi_counts),
        "duplicate_dois_before_type_filter": {
            doi: count for doi, count in sorted(doi_counts.items()) if count > 1
        },
        "types_without_doi": no_doi_types,
        "types_with_doi": doi_types,
        "excluded_by_type_after_doi": sum(doi_types.values()) - len(eligible),
        "eligible_records_before_deduplication": len(eligible),
        "eligible_nonstandard_doi_records": sum(
            len(group) for doi, group in groups.items() if not DOI_SHAPE.fullmatch(doi)
        ),
        "eligible_records_changed_by_doi_normalization": sum(
            record["DOI"] != doi for doi, group in groups.items() for record in group
        ),
        "unique_eligible_dois": len(groups),
        "unique_eligible_dois_by_type": Counter(
            "/".join(sorted({record["Document Type"].strip() for record in group}))
            for group in groups.values()
        ),
        "duplicate_surplus_records": len(eligible) - len(groups),
        "duplicate_groups": {
            doi: {
                "data_rows_1_based": [record["data_row"] for record in group],
                "differing_columns": [
                    field for field in header if len({record[field] for record in group}) > 1
                ],
            }
            for doi, group in sorted(groups.items()) if len(group) > 1
        },
        "missing_abstract_raw_records": sum(map(missing_abstract, records)),
        "missing_abstract_eligible_records": sum(map(missing_abstract, eligible)),
        "eligible_dois_all_abstracts_missing": sum(
            all(map(missing_abstract, group)) for group in groups.values()
        ),
        "year_2027_raw_records": sum(record["Year"].strip() == "2027" for record in records),
        "year_2027_eligible_records": sum(record["Year"].strip() == "2027" for record in eligible),
        "year_2027_eligible_dois": sum(
            any(record["Year"].strip() == "2027" for record in group)
            for group in groups.values()
        ),
        "runtime": {
            "python": sys.executable,
            "python_version": sys.version.split()[0],
            "uv_lock_sha256": hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest(),
            "dependencies": "Python standard library",
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write the aggregate evidence JSON to this path")
    args = parser.parse_args()
    result = json.dumps(compute(SOURCE), indent=2, ensure_ascii=False) + "\n"
    if args.output:
        with args.output.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(result)
    else:
        print(result, end="")
