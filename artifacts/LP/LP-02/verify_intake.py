"""Verify LP-02 receipt and readback on a legacy copy or the applied registry."""

import argparse
from collections import Counter
from contextlib import closing
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

from catalystkb.literature import LiteratureRegistry
from catalystkb.literature_pool import BatchProvenance, ScopusIntake, k1_snapshot


ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = Path(__file__).resolve().parent
BASELINE = json.loads((EVIDENCE / 'preflight_baseline.json').read_bytes())
INPUT = BASELINE['csv_recomputed']
DIGEST = INPUT['input_sha256']
CSV = ROOT / INPUT['input_path']
REGISTRY_DIR = ROOT / '.catalystkb' / 'literature'
PROVENANCE = EVIDENCE / 'scopus_provenance.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cli(cwd, *args):
    result = subprocess.run(
        [sys.executable, '-m', 'catalystkb.cli', 'literature', *args],
        cwd=cwd, capture_output=True, check=True,
    )
    return json.loads(result.stdout)


def old_entries(cwd):
    history = cli(cwd, 'history')
    inputs = cli(cwd, 'inputs')
    revisions = sorted(e['ref']['revision_id'] for e in history if e['kind'] == 'asset' and e.get('ref'))
    replay = [cli(cwd, 'inputs', '--revision', revision) for revision in revisions]
    assert all(len(entries) == 1 and entries[0]['ref']['revision_id'] == revision
               for revision, entries in zip(revisions, replay))
    return {'history': history, 'inputs': inputs, 'replay': replay}


def legacy_db(registry):
    with closing(registry._connect(write=False)) as db:
        db.execute('BEGIN')
        return k1_snapshot(db), db.execute('PRAGMA user_version').fetchone()[0]


def assessment(cwd):
    registry = LiteratureRegistry(cwd / '.catalystkb' / 'literature')
    receipt = cli(cwd, 'scopus-batch', DIGEST)
    assert (receipt['raw_records'], receipt['unique_dois']) == (
        INPUT['raw_records'], INPUT['unique_eligible_dois'],
    )
    assert receipt['dispositions'] == {
        'NO_DOI': INPUT['records_without_doi'],
        'DOCUMENT_TYPE_OUT_OF_SCOPE': INPUT['excluded_by_type_after_doi'],
        'ELIGIBLE': INPUT['eligible_records_before_deduplication'],
    }
    assert receipt['unique_dois_by_type'] == INPUT['unique_eligible_dois_by_type']
    assert {doi: g['source_rows'] for doi, g in receipt['duplicate_groups'].items()} == {
        doi: g['data_rows_1_based'] for doi, g in INPUT['duplicate_groups'].items()
    }
    assert receipt['pending_confirmation'] == {'10.1039/b105235g': ['METADATA_CONFLICT']}
    duplicate_sources = {}
    for doi, group in receipt['duplicate_groups'].items():
        lookup = cli(cwd, 'scopus-doi', doi, '--batch', DIGEST)
        numbers = [row['row_number'] for row in lookup['sources']]
        assert numbers == group['source_rows']
        assert lookup['status'] == group['status']
        assert lookup['preferred_source'] == group['preferred_source']
        duplicate_sources[doi] = numbers

    with CSV.open(encoding='utf-8-sig', newline='') as stream:
        expected = list(csv.DictReader(stream))
    with closing(registry._connect(write=False)) as db:
        db.execute('BEGIN')
        rows = list(db.execute(
            'SELECT row_number, raw, doi, document_type, standard_doi, disposition, candidate_doi '
            'FROM lp_rows WHERE batch_sha256 = ? ORDER BY row_number', (DIGEST,),
        ))
        assert len(rows) == len(expected)
        assert all(i == number and json.loads(raw) == source
                   for i, ((number, raw, *_), source) in enumerate(zip(rows, expected), 1))
        registered = Counter(row[6] for row in rows if row[6] is not None)
        assert len(registered) == INPUT['unique_eligible_dois']
        assert all((status == 'ELIGIBLE' and candidate == doi) or
                   (status != 'ELIGIBLE' and candidate is None)
                   for _, _, doi, _, _, status, candidate in rows)
        assert sum(candidate is not None and not standard for _, _, _, _, standard, _, candidate in rows) == (
            INPUT['eligible_nonstandard_doi_records']
        )
        assert db.execute('SELECT COUNT(*) FROM lp_dois').fetchone()[0] == len(registered)
        assert db.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
        refs = [
            dict(zip(('entity_id', 'revision_id', 'kind', 'digest'), row))
            for row in db.execute('SELECT entity_id, revision_id, kind, digest FROM revisions ORDER BY 1, 2')
        ]
        assert refs == BASELINE['registry']['revision_identifiers']
        by_reference = {(row['entity_id'], row['revision_id']) for row in refs if row['kind'] == 'SourceVersion'}
        assert len(receipt['k1_doi_matches']) == 3
        assert all((m['source_version_id'], m['revision_id']) in by_reference
                   for m in receipt['k1_doi_matches'])
    row = cli(cwd, 'scopus-batch', DIGEST, '--row', '2144')
    assert row['values'] == expected[2143]
    return {'raw_rows_read_back': len(rows), 'duplicate_source_rows': duplicate_sources,
            'k1_revisions_found': len(refs), 'integrity_check': 'ok', 'foreign_key_violations': 0}


def receipt_args(snapshot):
    return (
        'scopus-intake', str(CSV), '--sha256', DIGEST, '--provenance', str(PROVENANCE),
        '--expect-k1-sha256', snapshot['sha256'],
    )


def isolated():
    live = LiteratureRegistry(REGISTRY_DIR)
    original_hash = BASELINE['registry']['sha256_before']
    assert digest(live.database) == original_hash and digest(CSV) == DIGEST
    with tempfile.TemporaryDirectory(prefix='lp02-', dir=ROOT / '.catalystkb') as folder:
        cwd = Path(folder)
        copy = LiteratureRegistry(cwd / '.catalystkb' / 'literature')
        copy.directory.mkdir(parents=True)
        shutil.copy2(REGISTRY_DIR.parent / 'zotero.json', copy.directory.parent)
        with closing(live._connect(write=False)) as src, closing(sqlite3.connect(copy.database)) as dst:
            src.backup(dst)
        snapshot, version = legacy_db(copy)
        assert version == 0
        old = old_entries(cwd)
        original_copy_hash = digest(copy.database)

        args = receipt_args(snapshot)
        preview = cli(cwd, *args)
        assert preview['preview'] and preview['inserted']
        assert legacy_db(copy) == (snapshot, 0) and digest(copy.database) == original_copy_hash

        class FailingWrite(ScopusIntake):
            def _insert(self, db, batch, manifest):
                super()._insert(db, batch, manifest)
                assert db.execute('SELECT COUNT(*) FROM lp_rows').fetchone()[0] == 2411
                raise RuntimeError('injected after batch, identities, rows and revision matches')

        try:
            FailingWrite(copy).register(
                CSV, expected_sha256=DIGEST, provenance=BatchProvenance.model_validate_json(PROVENANCE.read_bytes()),
                expected_k1_sha256=snapshot['sha256'], apply=True,
            )
        except RuntimeError as error:
            assert str(error).startswith('injected after')
        else:
            raise AssertionError('injected failure did not abort the transaction')
        assert legacy_db(copy) == (snapshot, 0) and digest(copy.database) == original_copy_hash
        assert old_entries(cwd) == old

        applied = cli(cwd, *args, '--apply')
        assert not applied['preview'] and applied['inserted']
        applied_hash = digest(copy.database)
        repeated = cli(cwd, *args, '--apply')
        assert repeated == applied | {'inserted': False} and digest(copy.database) == applied_hash
        assert old_entries(cwd) == old
        assert digest(live.database) == original_hash
        return {
            'registry_legacy_snapshot': snapshot, 'preview_and_failed_write_preserved_copy_bytes': True,
            'schema_version_before_after': [0, legacy_db(copy)[1]],
            'idempotent_repeat_preserved_copy_bytes_and_receipt': True,
            'k1_history_entries': len(old['history']), 'k1_approved_assets': len(old['inputs']),
            'k1_asset_revision_replays': len(old['replay']), **assessment(cwd),
        }


def applied():
    expected = json.loads((EVIDENCE / 'isolated_verification.json').read_bytes())
    before = digest(REGISTRY_DIR / 'registry.sqlite3')
    snapshot, version = legacy_db(LiteratureRegistry(REGISTRY_DIR))
    assert snapshot == expected['registry_legacy_snapshot'] and version == 1
    old = old_entries(ROOT)
    assert [len(old[key]) for key in ('history', 'inputs', 'replay')] == [
        expected['k1_history_entries'], expected['k1_approved_assets'], expected['k1_asset_revision_replays'],
    ]
    checks = assessment(ROOT)
    assert digest(REGISTRY_DIR / 'registry.sqlite3') == before
    return {
        'registry_sha256': before, 'registry_legacy_snapshot': snapshot, 'schema_version': version,
        'k1_history_entries': len(old['history']), 'k1_approved_assets': len(old['inputs']),
        'k1_asset_revision_replays': len(old['replay']), **checks,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('isolated', 'applied'))
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = isolated() if args.mode == 'isolated' else applied()
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))
