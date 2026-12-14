"""Build the versioned, evidence-linked LP-05 handoff from sealed local inputs."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import argparse
from contextlib import closing
from pathlib import Path
from typing import Any

from catalystkb.literature import LiteratureRegistry
from catalystkb.lp04_blind import write_once
from catalystkb.literature_pool import ScopusIntake
from catalystkb.lp04_sampling import BATCH
from catalystkb.screening import freeze_doi


ROOT = Path.cwd()
INDEX = Path('.catalystkb/lp05/merged-review-index-20261214.json')
SCOPE = Path('.catalystkb/lp05/v3_1_screening_scope.json')
LP04 = Path('.catalystkb/lp04/round-3d-supplemental-v3-1/full-pool-evidence-20261210.json')
REVIEWS = Path('.catalystkb/lp04/v3_1_user_review_scoring.json')
DISPOSITIONS = Path('.catalystkb/lp05/explicit-dispositions-v1.json')
PROTOCOL = 'lp-screening-3.1'
PINNED = {
    '.catalystkb/lp05/merged-review-index-20261214.json': '82d9525860fe64f0487131c8566e4931a3d5c44f56a9be17bf584875a561ae24',
    '.catalystkb/lp04/round-3d-supplemental-v3-1/full-pool-evidence-20261210.json': '0f63a82e0c91d07c314b27f5c33063925fa11f7d3a732429cea3b4d72b34efaf',
    '.catalystkb/lp04/v3_1_user_review_scoring.json': 'b49a5b33bbc6bc50270cebad837747287c8a2f5390b0e9eb8df36e386d3935b6',
    '.catalystkb/lp05/v3_1_screening_scope.json': 'ec3e79025857668b61d2398b21198f6f2d2bf15cb5a88270405fe9793aebd124',
    '.catalystkb/lp05/explicit-dispositions-v1.json': '0a47f77875c0a5f22fe18793319b28cf4d52135148764a49b91e4e35c950b5ee',
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding='utf-8'))


def verify_pinned_input(relative_path: str, path: Path) -> None:
    key = Path(relative_path).as_posix()
    expected = PINNED.get(key)
    if expected is None:
        raise ValueError(f'missing pinned hash: {key}')
    if sha(path) != expected:
        raise ValueError(f'pinned input hash mismatch: {key}')


def canonical(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def build(index: dict, scope: dict, lp04: dict, review_doc: dict,
          lp04_replies: dict | None = None, registry_rows: dict | None = None,
          explicit_dispositions: dict | None = None) -> dict:
    """Create one row per DOI while preserving source and decision semantics."""
    reviews = review_doc['reviews']
    review_by_doi = {r['doi']: r for r in reviews.values()}
    lp04_by_doi = {r['doi']: r for r in lp04['versions']}
    scope_by_doi = {r['doi']: r for r in scope['reused']}
    rows = []
    for src in index['records']:
        status = src['status']
        fingerprint = src.get('fingerprint')
        if status == 'registry_pending':
            fingerprint = None
        k2, k3 = src.get('k2'), src.get('k3')
        # Only valid completed screening responses carry candidate labels.
        # For LP-04, recover these fields from sealed run events when available.
        if src['source'] == 'LP-04' and fingerprint:
            reply = (lp04_replies or {}).get(src['doi'])
            if reply and reply['fingerprint'] == fingerprint and reply['status'] == status:
                k2, k3 = reply['k2'], reply['k3']
                evidence_path = reply['evidence_path']
            else:
                k2 = k3 = 'missing'
                evidence_path = None
        else:
            evidence_path = None
        if status == 'failed':
            k2 = k3 = 'missing'
        review = review_by_doi.get(src['doi'])
        decision = None
        if src['doi'] in (explicit_dispositions or {}):
            item = explicit_dispositions[src['doi']]
            decided_status, kind, citation = item['status'], item['kind'], item['evidence']
            if decided_status != status or not fingerprint:
                raise ValueError(f'explicit decision does not match frozen row: {src["doi"]}')
            decision = {'status': decided_status, 'kind': kind, 'evidence': citation,
                        'fingerprint': fingerprint, 'original_status': status}
        elif status in {'failed', 'uncertain', 'registry_pending'}:
            decision = {'status': 'deferred', 'kind': 'stage_closeout_deferral',
                        'evidence': 'docs/plans/LP_stage1_closeout.md',
                        'fingerprint': fingerprint, 'original_status': status}
        # A reference confirmation is not a production disposition. Only retain
        # a distinct, explicitly recorded decision when a source exists.
        evidence = {'path': src['evidence_path']}
        if src.get('evidence_sha256'):
            evidence['sha256'] = src['evidence_sha256']
        if evidence_path:
            evidence['reply_path'] = evidence_path
        if src['source'] == 'LP-04' and src['doi'] in lp04_by_doi:
            evidence['lp04_fingerprint'] = lp04_by_doi[src['doi']]['fingerprint']
        if src['source'] == 'LP-04' and src['doi'] in scope_by_doi:
            evidence['review_reference'] = scope_by_doi[src['doi']].get('review_workbook_row')
        reg = (registry_rows or {}).get(src['doi'], {})
        rows.append({
            'doi': src['doi'], 'fingerprint': fingerprint, 'title': reg.get('title'),
            'year': int(reg['year']) if reg.get('year') is not None else None,
            'document_type': reg.get('document_type'),
            'original_status': status, 'effective_status': status,
            'k2': k2 if k2 is not None else 'missing',
            'k3': k3 if k3 is not None else 'missing',
            'review': review, 'production_decision': decision,
            'sources': reg.get('sources', [{'source': src['source'], 'batch': src.get('batch'),
                         'batch_sha256': src.get('evidence_sha256')}]),
            'evidence': evidence,
            'reasons': src.get('reasons', src.get('blockers', [])),
            'candidate_fingerprints': src.get('fingerprints', []),
            'blockers': src.get('blockers', []),
        })
    if len(rows) != 2175 or len({r['doi'] for r in rows}) != 2175:
        raise ValueError('closeout must contain 2,175 unique DOI rows')
    if sum(r['effective_status'] == 'failed' for r in rows) != 8:
        raise ValueError('failed count differs from approved deferred scope')
    if sum(r['effective_status'] == 'uncertain' for r in rows) != 29:
        raise ValueError('uncertain count differs from approved deferred scope')
    if sum(r['fingerprint'] is None for r in rows) != 1:
        raise ValueError('registry conflict count differs from approved deferred scope')
    return {
        'protocol': PROTOCOL,
        'batch_sha256': scope['batch_sha256'],
        'inputs': {},
        'counts': index['counts'],
        'records': rows,
        'deferred': {'failed': 8, 'uncertain': 29, 'registry_conflict': 1},
    }


def build_from_files(root: Path = ROOT) -> dict:
    paths = [root / p for p in (INDEX, SCOPE, LP04, REVIEWS, DISPOSITIONS)]
    relpaths = [str(p) for p in (INDEX, SCOPE, LP04, REVIEWS, DISPOSITIONS)]
    for rel, path in zip(relpaths, paths):
        verify_pinned_input(rel, path)
    index, scope, lp04, reviews, disposition_doc = (load(p) for p in paths)
    archive = root / '.catalystkb/lp05/frozen-registry'
    registry_dir = archive if (archive / 'registry.sqlite3').exists() else root / '.catalystkb/literature'
    registry = LiteratureRegistry(registry_dir)
    registry_sha = hashlib.sha256(registry.database.read_bytes()).hexdigest()
    if scope.get('registry_sha256') and registry_sha != scope['registry_sha256']:
        raise ValueError('registry does not match frozen LP-05 source digest')
    intake = ScopusIntake(registry)
    registry_rows = {}
    for item in index['records']:
        detailed = intake.doi(item['doi'], batch=BATCH, details=True)
        frozen = freeze_doi(detailed)
        fingerprints = [v.identity.input_sha256 for v in frozen.versions]
        expected = item.get('fingerprint')
        if item['status'] == 'registry_pending':
            if not item.get('fingerprints') or sorted(fingerprints) != sorted(item['fingerprints']):
                raise ValueError(f'registry conflict fingerprint mismatch: {item["doi"]}')
        elif fingerprints != [expected] or frozen.blockers:
            raise ValueError(f'registry source fingerprint mismatch: {item["doi"]}')
        preferred = detailed.get('preferred_source')
        version = frozen.versions[0] if len(frozen.versions) == 1 else None
        registry_rows[item['doi']] = {
            'title': version.fields.title if version else None,
            'year': version.fields.year if version else None,
            'document_type': version.document_type if version else None,
            'sources': [dict(batch_sha256=s['batch_sha256'], row_number=s['row_number'],
                             disposition=s['disposition'], document_type=s['document_type'],
                             preferred=(preferred == {'batch_sha256': s['batch_sha256'], 'row_number': s['row_number']}))
                        for s in detailed['sources']],
        }
    expected_batches = {b['batch']: b['database_sha256'] for b in lp04['batches']}
    lp04_by_doi = {r['doi']: r for r in lp04['versions']}
    replies = {}
    for db_path in sorted((root / '.catalystkb/lp04/round-3d-supplemental-v3-1').glob('*/predictions.sqlite3')):
        batch_name = db_path.parent.name
        expected_db_sha = expected_batches.get(batch_name)
        actual_db_sha = sha(db_path)
        if expected_db_sha is None or actual_db_sha != expected_db_sha:
            raise ValueError(f'LP-04 reply database hash mismatch: {batch_name}')
        uri = db_path.resolve().as_uri() + '?mode=ro&immutable=1'
        with sqlite3.connect(uri, uri=True) as db:
            events = db.execute("SELECT kind,data FROM events ORDER BY seq").fetchall()
        if not events or events[-1][0] != 'complete':
            raise ValueError(f'LP-04 batch lacks complete event: {db_path}')
        result_rows = json.loads(events[-1][1])['results']
        for result in result_rows:
            identity = next(iter(result.get('versions', {})), None)
            if not identity or not result.get('k2') or not result.get('k3'):
                raise ValueError(f'LP-04 result missing identity or K2/K3: {db_path}')
            if result['doi'] in replies:
                raise ValueError(f'duplicate LP-04 reply DOI: {result["doi"]}')
            sealed = lp04_by_doi.get(result['doi'])
            if not sealed or sealed['fingerprint'] != identity or sealed['status'] != result['status'] or sealed['reasons'] != result.get('reasons', []):
                raise ValueError(f'LP-04 reply differs from sealed disposition ledger: {result["doi"]}')
            replies[result['doi']] = {'fingerprint': identity, 'status': result['status'],
                                      'k2': result['k2'], 'k3': result['k3'],
                                          'evidence_path': str(db_path.relative_to(root)),
                                          'database_sha256': actual_db_sha}
    if len(replies) != 450:
        raise ValueError(f'expected 450 LP-04 replies, found {len(replies)}')
    if hashlib.sha256(registry.database.read_bytes()).hexdigest() != registry_sha:
        raise ValueError('literature registry changed during read-only closeout')
    result = build(index, scope, lp04, reviews, replies, registry_rows, disposition_doc['records'])
    result['inputs'] = {rel: sha(path) for rel, path in zip(relpaths, paths)}
    result['inputs'][str(registry.database.relative_to(root))] = registry_sha
    return result

def write_output(output: Path, root: Path = ROOT) -> str:
    payload = build_from_files(root)
    raw = canonical(payload)
    target = root / output
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        write_once(target, raw)
    except FileExistsError:
        if target.read_bytes() != raw:
            raise ValueError(f'existing closeout differs; preserve and investigate: {output}')
    return hashlib.sha256(raw).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output:
        digest = write_output(args.output)
        doc = load(args.output)
        print(json.dumps({'path': str(args.output), 'sha256': digest, 'counts': doc['counts']}, ensure_ascii=False))
    else:
        print(json.dumps(build_from_files(), ensure_ascii=False, separators=(',', ':')))
