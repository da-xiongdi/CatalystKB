#!/usr/bin/env python
"""Poll Zotero for a Connector-saved PDF and validate it against a frozen row.

The Zotero Connector saves the parent item first and downloads the PDF
attachment asynchronously, so a single scan right after the click can miss the
PDF. This script polls until the PDF appears or the timeout elapses, copies it
to the private validation directory, and delegates page-level validation to the
native PDF environment's lp2-validate-pdf.py (the project .venv has no pymupdf).

Usage (from the project root):
  uv run --offline --locked --no-sync python artifacts/LP/LP2-02/verify_connector_pdf.py 33
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from catalystkb.zotero import ZoteroClient

PROJECT = Path.cwd()
NATIVE_PYTHON = PROJECT / ".catalystkb/k1-02/native/Scripts/python.exe"
VALIDATOR = PROJECT / ".catalystkb/lp2-02-validation/handoff-20261215/lp2-validate-pdf.py"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("row", type=int, help="1-based CSV data row (31-40)")
    parser.add_argument("--timeout", type=float, default=300.0, help="max seconds to wait for the PDF")
    parser.add_argument("--interval", type=float, default=5.0, help="seconds between polls")
    args = parser.parse_args()

    if not 31 <= args.row <= 40:
        raise SystemExit("outside the approved sample")

    source = PROJECT / ".catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv"
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    doi = rows[args.row - 1]["doi"]

    config = json.loads((PROJECT / ".catalystkb/zotero.json").read_bytes())
    client = ZoteroClient(recursive=bool(config.get("recursive")), expected_server=config.get("server_id"))

    deadline = time.time() + args.timeout
    match = None
    pdf = None
    while time.time() < deadline:
        snapshot = client.scan(config["collection"])
        for item in snapshot.items:
            if str(item.metadata.get("DOI") or "").strip().lower() == doi.strip().lower():
                match = item
                break
        if match is not None:
            for attachment in match.attachments:
                if attachment.content_type == "application/pdf" and attachment.path:
                    pdf = attachment
                    break
        if pdf is not None:
            break
        time.sleep(args.interval)

    if pdf is None:
        phase = "no_item" if match is None else "no_pdf_attachment"
        print(json.dumps({"state": "timeout", "row": args.row, "phase": phase, "doi_match": match is not None}))
        return 2

    dst_dir = PROJECT / ".catalystkb/lp2-02-validation" / f"row{args.row}-connector"
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / f"row{args.row}.pdf"
    raw = Path(pdf.path).read_bytes()
    dst.write_bytes(raw)

    base = {
        "state": "found",
        "row": args.row,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "header_pdf": raw.startswith(b"%PDF-"),
        "zotero_item_key": match.key,
        "zotero_attachment_key": pdf.key,
        "copied_to": str(dst),
    }

    proc = subprocess.run(
        [str(NATIVE_PYTHON), str(VALIDATOR), str(dst), str(args.row)],
        capture_output=True, text=True,
    )
    validation = None
    try:
        validation = json.loads(proc.stdout.strip())
    except Exception:
        validation = {"validator_error": proc.stderr.strip()[:200], "validator_exit": proc.returncode}

    result = dict(base)
    result["validation"] = validation
    result["validated"] = bool(
        validation
        and validation.get("header_pdf")
        and validation.get("pages", 0) > 1
        and validation.get("title_in_first_page")
        and validation.get("doi_in_first_page")
        and validation.get("references_in_final_pages")
        and not validation.get("preview_marker_near_first_page_header")
    )
    result["state"] = "verified" if result["validated"] else "unverified"
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["validated"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
