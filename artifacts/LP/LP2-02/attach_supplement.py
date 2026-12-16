#!/usr/bin/env python
"""Attach a downloaded supplementary-material file to its Zotero parent item.

Idempotent: reuses an existing child attachment with the same filename, then
registers and uploads the file bytes. Mirrors dragging the file into the item.

Usage (from the project root):
  uv run --offline --locked --no-sync python artifacts/LP/LP2-02/attach_supplement.py 34
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import http.client
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote

PROJECT = Path.cwd()

CONTENT_TYPES = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc": "application/msword",
    ".pdf": "application/pdf",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".zip": "application/zip",
    ".csv": "text/csv",
    ".txt": "text/plain",
}


def request(method, path, server_id, api_key, body=None, content_type=None, extra_headers=None):
    conn = http.client.HTTPConnection('127.0.0.1', 23119, timeout=60)
    headers = {'Zotero-API-Version': '3', 'Zotero-Server-ID': server_id, 'Zotero-API-Key': api_key}
    if content_type:
        headers['Content-Type'] = content_type
    if extra_headers:
        headers.update(extra_headers)
    try:
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("row", type=int, help="1-based CSV data row (31-40)")
    parser.add_argument("--file", help="explicit local file to attach instead of rowN-supplement/*")
    args = parser.parse_args()
    if not 1 <= args.row <= 79:
        raise SystemExit("outside the approved sample")

    source = PROJECT / '.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv'
    with source.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    doi = rows[args.row - 1]['doi']

    if args.file:
        file_path = Path(args.file).resolve()
        if not file_path.is_file():
            raise SystemExit(f'file not found: {file_path}')
    else:
        supp_dir = PROJECT / '.catalystkb/lp2-02-validation' / f'row{args.row}-supplement'
        files = [p for p in supp_dir.glob('*') if p.is_file()] if supp_dir.exists() else []
        if len(files) != 1:
            raise SystemExit(f'supplement files found: {len(files)}')
        file_path = files[0]

    config = json.loads((PROJECT / '.catalystkb/zotero.json').read_bytes())
    collection = config['collection']
    server_id = config.get('server_id')
    api_key = config.get('api_key')
    if not server_id:
        raise SystemExit('Zotero server_id not configured')
    if not api_key:
        raise SystemExit('Zotero api_key not configured')

    # find parent item by DOI
    status, body = request('GET', f'/api/users/0/collections/{collection}/items/top?limit=100&itemType=-attachment', server_id, api_key)
    if status != 200:
        raise SystemExit(f'GET items returned {status}')
    parent_key = None
    for obj in json.loads(body):
        if str(obj.get('data', {}).get('DOI') or '').strip().lower() == doi.strip().lower():
            parent_key = obj['key']
            break
    if not parent_key:
        raise SystemExit('parent item not found by DOI')

    raw = file_path.read_bytes()
    filename = file_path.name
    ext = file_path.suffix.lower()
    content_type = CONTENT_TYPES.get(ext)
    if not content_type:
        raise SystemExit(f'unsupported SI extension {ext}')
    md5 = hashlib.md5(raw).hexdigest()
    mtime = int(file_path.stat().st_mtime * 1000)
    title = file_path.stem

    # idempotent: reuse an existing attachment with the same filename, else create
    status, body = request('GET', f'/api/users/0/items/{parent_key}/children?itemType=attachment', server_id, api_key)
    attachment_key = None
    existing_md5 = None
    if status == 200:
        for obj in json.loads(body):
            d = obj.get('data', {})
            if d.get('filename') == filename and d.get('contentType') == content_type:
                attachment_key = obj['key']
                existing_md5 = d.get('md5')
                break
    if attachment_key is None:
        create_body = json.dumps([{
            'itemType': 'attachment',
            'parentItem': parent_key,
            'linkMode': 'imported_file',
            'contentType': content_type,
            'filename': filename,
            'title': title,
        }]).encode('utf-8')
        status, body = request('POST', '/api/users/0/items', server_id, api_key, create_body, 'application/json')
        if status != 200:
            raise SystemExit(f'create attachment returned {status}: {body.decode("utf-8", "replace")[:200]}')
        created = json.loads(body)
        attachment_key = created.get('success', {}).get('0')
        if not attachment_key:
            raise SystemExit(f'no attachment key in create response: {body.decode("utf-8", "replace")[:200]}')

    # idempotent: if the reused attachment already holds these exact bytes, skip upload
    if attachment_key and existing_md5 == md5:
        exists = 1
    else:
        precondition = {'If-Match': existing_md5} if existing_md5 else {'If-None-Match': '*'}
        # get upload authorization (If-None-Match: * = no file yet; If-Match = replacing)
        register_body = f'md5={md5}&filename={quote(filename)}&filesize={len(raw)}&mtime={mtime}'.encode('utf-8')
        status, body = request('POST', f'/api/users/0/items/{attachment_key}/file', server_id, api_key, register_body, 'application/x-www-form-urlencoded', precondition)
        if status not in (200, 201):
            raise SystemExit(f'register upload returned {status}: {body.decode("utf-8", "replace")[:200]}')
        reg = json.loads(body)
        exists = reg.get('exists')
        upload_url = reg.get('url')

        # if the file already exists in Zotero storage (by md5), nothing more to upload
        if not exists:
            upload_key = reg.get('uploadKey')
            if not upload_url or not upload_key:
                raise SystemExit(f'upload authorization incomplete: {body.decode("utf-8", "replace")[:200]}')
            from urllib.parse import urlsplit
            parts = urlsplit(upload_url)
            upload_path = parts.path + (('?' + parts.query) if parts.query else '')
            payload = (reg.get('prefix') or '').encode('utf-8') + raw + (reg.get('suffix') or '').encode('utf-8')
            upload_content_type = reg.get('contentType') or content_type
            status, body = request('POST', upload_path, server_id, api_key, payload, upload_content_type)
            if status not in (200, 201, 204):
                raise SystemExit(f'upload returned {status}: {body.decode("utf-8", "replace")[:200]}')
            # register the completed upload so Zotero associates the bytes and md5
            finalize_body = f'upload={quote(upload_key)}'.encode('utf-8')
            status, body = request('POST', f'/api/users/0/items/{attachment_key}/file', server_id, api_key, finalize_body, 'application/x-www-form-urlencoded', precondition)
            if status not in (200, 204):
                raise SystemExit(f'finalize upload returned {status}: {body.decode("utf-8", "replace")[:200]}')

    # verify the file landed (Zotero finalizes the upload asynchronously)
    verified = False
    deadline = time.time() + 30.0
    while time.time() < deadline:
        status, body = request('GET', f'/api/users/0/items/{attachment_key}', server_id, api_key)
        if status == 200:
            if json.loads(body).get('data', {}).get('md5') == md5:
                verified = True
                break
        time.sleep(2.0)

    print(json.dumps({
        'state': 'attached',
        'row': args.row,
        'parent_item': parent_key,
        'attachment_item': attachment_key,
        'filename': filename,
        'content_type': content_type,
        'bytes': len(raw),
        'sha256': hashlib.sha256(raw).hexdigest(),
        'already_in_storage': bool(exists),
        'verified': verified,
    }, ensure_ascii=False))
    return 0 if verified else 1


if __name__ == '__main__':
    raise SystemExit(main())
