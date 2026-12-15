"""Inventory the frozen LP2 priority pool against a local Zotero database."""

import argparse
import csv
import io
import json
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from pathlib import Path

from catalystkb.scopus_csv import normalize_doi
from lp_stage2_prescreen import sha256, write_json
from lp_stage2_priority_pool import OUT

SUPPLEMENT = re.compile(r"\b(?:supporting[-_ ]information|supplement(?:ary|al|s)?|suppl|esm|si)\b", re.I)
MAIN_PDF = re.compile(r"\b(?:full[-_ ]text|main[-_ ](?:article|text)|manuscript|accepted[-_ ]version)\b", re.I)
DOI_RESOLVER = re.compile(r"^https?://(?:dx\.)?doi\.org/", re.I)


def title_key(title):
    return "".join(char for char in unicodedata.normalize("NFKC", title).casefold() if char.isalnum())


def field_dois(fields):
    values = [fields.get("DOI", "")]
    if DOI_RESOLVER.match(fields.get("url", "")):
        values.append(fields["url"])
    values.extend(match.group(1) for match in re.finditer(r"^doi:\s*(\S+)\s*$", fields.get("extra", ""), re.I | re.M))
    return {doi for value in values if (doi := normalize_doi(value))}


def zotero_metadata(db):
    items = defaultdict(dict)
    for item_id, key, parent_id, field, value in db.execute("""
        SELECT i.itemID, i.key, a.parentItemID, f.fieldName, v.value
        FROM items i JOIN itemData d ON d.itemID = i.itemID
        JOIN fields f ON f.fieldID = d.fieldID
        JOIN itemDataValues v ON v.valueID = d.valueID
        LEFT JOIN itemAttachments a ON a.itemID = i.itemID
        WHERE f.fieldName IN ('DOI','title','url','extra')
          AND i.itemID NOT IN (SELECT itemID FROM deletedItems)
        ORDER BY i.itemID
    """):
        metadata = items[item_id]
        metadata["key"] = key
        metadata["parent_id"] = parent_id
        metadata[field] = str(value)
    return items


def attachment_path(database, linked_base, key, link_mode, raw_path):
    if link_mode in (0, 1) and raw_path.startswith("storage:"):
        filename = raw_path.removeprefix("storage:")
        if filename and filename == Path(filename).name and filename not in (".", ".."):
            return database.parent / "storage" / key / filename
    if link_mode == 2:
        if linked_base is not None and raw_path.startswith("attachments:"):
            relative = Path(raw_path.removeprefix("attachments:"))
            if not relative.anchor and ".." not in relative.parts:
                return linked_base / relative
        path = Path(raw_path)
        if path.is_absolute() and not path.drive.startswith("\\\\"):
            return path
    return None


def inspect_attachments(db, database, linked_base, parent_id, parent, metadata):
    attachments = []
    for item_id, key, link_mode, content_type, raw_path in db.execute("""
        SELECT i.itemID, i.key, a.linkMode, a.contentType, a.path
        FROM itemAttachments a JOIN items i ON i.itemID = a.itemID
        WHERE (a.parentItemID = ? OR a.itemID = ?)
          AND i.itemID NOT IN (SELECT itemID FROM deletedItems)
        ORDER BY i.key
    """, (parent_id, parent_id)):
        if link_mode == 4:
            continue
        raw_path = raw_path or ""
        title = metadata.get(item_id, {}).get("title", "")
        pdf = content_type == "application/pdf" or raw_path.casefold().endswith(".pdf")
        role = "unconfirmed"
        if SUPPLEMENT.search(f"{title} {raw_path.replace('_', ' ')}"):
            role = "supplement"
        elif pdf and (MAIN_PDF.search(title) or (title and title_key(title) == title_key(parent.get("title", "")))):
            role = "main"
        path = attachment_path(database, linked_base, key, link_mode, raw_path)
        status = "linked_url" if link_mode == 3 else "unresolved_path"
        size = None
        if path is not None:
            try:
                size = path.stat().st_size
                if not path.is_file() or size == 0:
                    status = "not_regular_or_empty"
                else:
                    with path.open("rb"):
                        status = "local_available"
            except FileNotFoundError:
                status = "file_missing"
            except OSError:
                status = "file_unreadable"
        attachments.append({"key": key, "title": title, "link_mode": link_mode,
                            "content_type": content_type, "role": role, "status": status,
                            "path": str(path) if path is not None else None, "size_bytes": size})
    return attachments


def audit(db, database, linked_base, candidates):
    metadata = zotero_metadata(db)
    by_doi = defaultdict(list)
    by_title = defaultdict(list)
    for item_id, item in metadata.items():
        if item["parent_id"] is not None:
            continue
        dois = field_dois(item)
        for doi in dois:
            by_doi[doi].append(item_id)
        if item.get("title"):
            by_title[title_key(item["title"])].append((item_id, dois))

    result = []
    for row in candidates:
        doi = row["doi"]
        matching = {item_id: "doi" for item_id in by_doi[doi]}
        conflicting_keys = []
        for item_id, dois in by_title[title_key(row["title"])]:
            if not dois:
                matching[item_id] = "exact_normalized_title"
            elif doi not in dois:
                conflicting_keys.append(metadata[item_id]["key"])
        records = []
        for item_id, match in sorted(matching.items()):
            parent = metadata[item_id]
            records.append({"key": parent["key"], "title": parent.get("title"), "match": match,
                            "attachments": inspect_attachments(db, database, linked_base, item_id, parent, metadata)})
        attachments = [attachment for item in records for attachment in item["attachments"]]
        available = {item["role"] for item in attachments if item["status"] == "local_available"}
        result.append({"doi": doi, "title": row["title"], "priority": row["priority"],
                       "main_available": "main" in available, "supplement_available": "supplement" in available,
                       "zotero_items": records, "title_match_conflicting_doi_keys": conflicting_keys})
    return result


def write_results(out, rows, source):
    out.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    missing = []
    for row in rows:
        attachments = [attachment for item in row["zotero_items"] for attachment in item["attachments"]]
        missing_main = not row["main_available"]
        missing_si = not row["supplement_available"]
        reason = ""
        if not row["zotero_items"]:
            reason = "unresolved_title_conflict" if row["title_match_conflicting_doi_keys"] else "no_matching_zotero_item"
        elif not attachments:
            reason = "no_attachment_record"
        elif missing_main or missing_si:
            reason = "no_confirmed_local_file_for_missing_role"
        counts["with_zotero_item"] += bool(row["zotero_items"])
        counts["missing_main"] += missing_main
        counts["missing_supplement"] += missing_si
        counts["missing_both"] += missing_main and missing_si
        counts["with_main"] += row["main_available"]
        counts["with_supplement"] += row["supplement_available"]
        counts["with_both"] += row["main_available"] and row["supplement_available"]
        counts.update(f"attachment_{item['status']}" for item in attachments)
        if missing_main or missing_si:
            missing.append({key: row[key] for key in ("priority", "doi", "title")} | {
                "missing_main": missing_main, "missing_supplement": missing_si, "reason": reason,
            })
    fields = ["priority", "doi", "title", "missing_main", "missing_supplement", "reason"]
    with (out / "missing_assets.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(missing)
    write_json(out / "doi_assets_private.json", rows)
    summary = {"checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
               "source": source, "paper_count": len(rows), "counts": dict(counts),
               "missing_reasons": dict(Counter(row["reason"] for row in missing)),
               "files_sha256": {name: sha256((out / name).read_bytes())
                                for name in ("doi_assets_private.json", "missing_assets.csv")}}
    write_json(out / "summary_private.json", summary)
    print(json.dumps(summary["counts"], sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, default=OUT)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--linked-base", type=Path)
    parser.add_argument("--out", type=Path, default=OUT.with_name("priority-assets-20261215"))
    args = parser.parse_args()
    raw = (args.pool / "members.csv").read_bytes()
    digest = sha256(raw)
    manifest = json.loads((args.pool / "manifest.json").read_bytes())
    candidates = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    if (digest != manifest["files_sha256"]["members.csv"]
            or not len({row["doi"] for row in candidates}) == len(candidates) == manifest["member_count"] == 79):
        raise ValueError("Zotero audit input differs from the frozen candidate list")
    database = args.db.resolve(strict=True)
    with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        rows = audit(db, database, args.linked_base, candidates)
    write_results(args.out, rows, {"database": str(database), "mode": "ro", "members_sha256": digest})


if __name__ == "__main__":
    main()
