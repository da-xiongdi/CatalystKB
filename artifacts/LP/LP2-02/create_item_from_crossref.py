#!/usr/bin/env python
"""Create a Zotero journalArticle item from Crossref metadata for a frozen row.

Fallback for the case where the Zotero Connector repeatedly returns a save error
for an article PDF that has already been downloaded and validated locally.
Fail-closed: refuses to create an item when the DOI already exists in the
configured collection.

Usage (from the project root):
  uv run --offline --locked --no-sync python artifacts/LP/LP2-02/create_item_from_crossref.py 55
"""
from __future__ import annotations

import argparse
import csv
import datetime
import http.client
import json
import urllib.request
from pathlib import Path

from catalystkb.zotero import ZoteroClient

PROJECT = Path.cwd()


def request(method, path, server_id, api_key, body=None, content_type=None):
    conn = http.client.HTTPConnection("127.0.0.1", 23119, timeout=60)
    headers = {
        "Zotero-API-Version": "3",
        "Zotero-Server-ID": server_id,
        "Zotero-API-Key": api_key,
    }
    if content_type:
        headers["Content-Type"] = content_type
    try:
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


def format_date(part):
    if not part:
        return None
    date_parts = part.get("date-parts") or []
    if not date_parts or not date_parts[0]:
        return None
    parts = list(date_parts[0]) + [None, None]
    year, month, day = parts[0], parts[1], parts[2]
    if year is None:
        return None
    result = f"{int(year):04d}"
    if month:
        result += f"-{int(month):02d}"
    if day:
        result += f"-{int(day):02d}"
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("row", type=int, help="1-based CSV data row (1-79)")
    parser.add_argument(
        "--title-from",
        choices=["csv", "crossref"],
        default="csv",
        help="use the frozen CSV title (default) or the Crossref title",
    )
    args = parser.parse_args()
    if not 1 <= args.row <= 79:
        raise SystemExit("outside the approved sample")

    source = PROJECT / ".catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv"
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    doi = rows[args.row - 1]["doi"]
    csv_title = rows[args.row - 1]["title"]

    config = json.loads((PROJECT / ".catalystkb/zotero.json").read_bytes())
    collection = config["collection"]
    server_id = config.get("server_id")
    api_key = config.get("api_key")
    if not server_id:
        raise SystemExit("Zotero server_id not configured")
    if not api_key:
        raise SystemExit("Zotero api_key not configured")

    # fail-closed: the DOI must not already exist in the configured collection
    client = ZoteroClient(
        recursive=bool(config.get("recursive")),
        expected_server=server_id,
    )
    snapshot = client.scan(collection)
    existing = [
        item.key
        for item in snapshot.items
        if str(item.metadata.get("DOI") or "").strip().lower() == doi.strip().lower()
    ]
    if existing:
        raise SystemExit(f"item already exists for DOI: {', '.join(existing)}")

    crossref_url = f"https://api.crossref.org/works/{doi}"
    req = urllib.request.Request(
        crossref_url,
        headers={"User-Agent": "CatalystKB-LP2-02/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        message = json.load(response)["message"]
    if str(message.get("DOI") or "").strip().lower() != doi.strip().lower():
        raise SystemExit("Crossref DOI mismatch")

    title = csv_title if args.title_from == "csv" else (message.get("title") or [""])[0]
    creators = []
    for author in message.get("author") or []:
        if author.get("family"):
            creators.append(
                {
                    "creatorType": "author",
                    "firstName": author.get("given", ""),
                    "lastName": author["family"],
                }
            )
        elif author.get("name"):
            creators.append({"creatorType": "author", "name": author["name"]})

    date = format_date(message.get("published-print")) or format_date(message.get("issued"))
    container = (message.get("container-title") or [""])[0]
    short_titles = message.get("short-container-title") or []
    journal_abbreviation = (
        short_titles[0]
        if short_titles and short_titles[0]
        else ("ACS Catal." if container == "ACS Catalysis" else "")
    )
    licenses = message.get("license") or []
    rights = licenses[0].get("URL") if licenses else ""

    item = {
        "itemType": "journalArticle",
        "title": title,
        "creators": creators,
        "date": date or "",
        "language": message.get("language") or "en",
        "libraryCatalog": "DOI.org (Crossref)",
        "url": "https://pubs.acs.org/doi/" + doi,
        "accessDate": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rights": rights or "",
        "volume": message.get("volume") or "",
        "pages": message.get("page") or "",
        "publicationTitle": container,
        "DOI": doi,
        "issue": message.get("issue") or "",
        "journalAbbreviation": journal_abbreviation or "",
        "ISSN": ", ".join(message.get("ISSN") or []),
        "tags": [{"tag": "/unread", "type": 1}],
        "collections": [collection],
    }
    item = {key: value for key, value in item.items() if value not in (None, "")}

    payload = json.dumps([item]).encode("utf-8")
    status, body = request(
        "POST",
        "/api/users/0/items",
        server_id,
        api_key,
        payload,
        "application/json",
    )
    if status != 200:
        raise SystemExit(f"create item returned {status}: {body.decode('utf-8', 'replace')[:300]}")
    created = json.loads(body)
    item_key = (created.get("success") or {}).get("0")
    if not item_key:
        raise SystemExit(
            f"no item key in create response: {body.decode('utf-8', 'replace')[:300]}"
        )

    status, body = request("GET", f"/api/users/0/items/{item_key}", server_id, api_key)
    if status != 200:
        raise SystemExit(f"verify GET returned {status}")
    data = json.loads(body).get("data", {})
    if str(data.get("DOI") or "").strip().lower() != doi.strip().lower():
        raise SystemExit("created item DOI mismatch")

    print(
        json.dumps(
            {
                "state": "created",
                "row": args.row,
                "item_key": item_key,
                "DOI": data.get("DOI"),
                "title": data.get("title"),
                "date": data.get("date"),
                "creators": len(data.get("creators") or []),
                "collections": data.get("collections"),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
