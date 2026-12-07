import csv
import hashlib
import sqlite3

import pytest

from catalystkb.literature import (AttachmentApproval, IntakeApproval, LiteratureRegistry,
                                   SourceAttachment, SourceItem, SourceSnapshot)
from catalystkb.literature_pool import BatchProvenance, ScopusIntake, k1_snapshot


@pytest.fixture
def setup_registry(tmp_path):
    registry = LiteratureRegistry(tmp_path / 'private')
    paper = tmp_path / 'paper.pdf'
    paper.write_bytes(b'synthetic')
    attachment = SourceAttachment('a', paper.name, 'application/pdf', paper)
    source = SourceSnapshot('local', 'fixture', 'scope', (
        SourceItem('item', {'DOI': 'https://doi.org/10.1234/Foo'}, (attachment,)),
    ))
    selected = AttachmentApproval(role='main', license_evidence='fixture', source_edition='v1',
                                  use='fixture', custodian='fixture', reviewer='fixture',
                                  sha256=hashlib.sha256(paper.read_bytes()).hexdigest())
    approval = IntakeApproval(provider='local', library='fixture', scope='scope',
                              decision='synthetic', items={'item': {'a': selected}})
    registry.sync(source, approval)
    with sqlite3.connect(registry.database) as db:
        snapshot = k1_snapshot(db)
    return registry, snapshot


def csv_file(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['DOI', 'Document Type', 'Title', 'Abstract', 'Year'])
        writer.writerows(rows)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def provenance(**kwargs):
    return BatchProvenance(authorization='synthetic', license_basis='synthetic', **kwargs)


def test_preview_migration_rollback_and_snapshot(tmp_path, setup_registry, monkeypatch):
    registry, before = setup_registry
    intake = ScopusIntake(registry)
    path = tmp_path / 'batch.csv'
    digest = csv_file(path, [['10.1234/foo', 'Article', 'A', '', '2020']])
    args = dict(expected_sha256=digest, provenance=provenance(), expected_k1_sha256=before['sha256'])
    preview = intake.register(path, **args)
    assert preview['preview'] and preview['inserted'] and preview['k1_snapshot'] == before
    with sqlite3.connect(registry.database) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0] == 0
        assert not db.execute("SELECT name FROM sqlite_master WHERE name='lp_batches'").fetchone()
    with pytest.raises(ValueError, match='requires the verified K1'):
        intake.register(path, apply=True, expected_sha256=digest, provenance=provenance())
    original = intake._insert

    def fail(db, batch, manifest):
        original(db, batch, manifest)
        raise RuntimeError('injected after inserts')

    monkeypatch.setattr(intake, '_insert', fail)
    with pytest.raises(RuntimeError, match='injected'):
        intake.register(path, apply=True, **args)
    with sqlite3.connect(registry.database) as db:
        assert db.execute('PRAGMA user_version').fetchone()[0] == 0
        assert not db.execute("SELECT name FROM sqlite_master WHERE name='lp_batches'").fetchone()
        assert k1_snapshot(db) == before
    monkeypatch.setattr(intake, '_insert', original)
    with pytest.raises(ValueError, match='baseline'):
        intake.register(path, apply=True, expected_sha256=digest, provenance=provenance(), expected_k1_sha256='0'*64)
    result = intake.register(path, apply=True, **args)
    assert result['k1_snapshot'] == before
    assert len(result['k1_doi_matches']) == 1
    assert result['k1_doi_matches'][0]['revision_id']
    repeated = intake.register(path, apply=True, **args)
    assert not repeated['inserted']
    with pytest.raises(ValueError, match='provenance'):
        intake.register(path, apply=True, **(args | {'provenance': provenance(search_query='changed')}))


def test_incremental_conflicts_and_batch_replay(tmp_path, setup_registry):
    registry, before = setup_registry
    intake = ScopusIntake(registry)
    p1 = tmp_path / 'first.csv'
    d1 = csv_file(p1, [
        ['10.1234/foo', 'Article', 'Same', 'One', '2020'],
        ['10.1234/other', 'Article', 'Same', 'One', '2020'],
        ['10.1234/foo', 'Conference Paper', 'Denied', '', '2020'],
        ['', 'Other', 'No DOI', '', '2020'],
    ])
    first = intake.register(p1, expected_sha256=d1, provenance=provenance(), apply=True,
                            expected_k1_sha256=before['sha256'])
    assert first['unique_dois'] == 2
    assert intake.batch(d1, row_number=3)['disposition'] == 'DOCUMENT_TYPE_OUT_OF_SCOPE'
    assert intake.batch(d1, row_number=4)['disposition'] == 'NO_DOI'
    old = intake.doi('doi:10.1234/FOO', batch=d1, details=True)
    assert old['status'] == 'registered' and len(old['sources']) == 2
    assert len(old['k1_doi_matches']) == 1
    p2 = tmp_path / 'second.csv'
    d2 = csv_file(p2, [['10.1234/foo', 'Review', 'Changed', 'Two', '2021']])
    intake.register(p2, expected_sha256=d2, provenance=provenance(), apply=True,
                    expected_k1_sha256=before['sha256'])
    current = intake.doi('10.1234/foo', details=True)
    assert set(current['reasons']) == {'DOCUMENT_TYPE_CONFLICT', 'METADATA_CONFLICT'}
    assert current['status'] == 'pending_confirmation'
    assert intake.doi('10.1234/foo', batch=d1, details=True) == old
    assert intake.batch(d1) == {k: v for k, v in first.items() if k not in {'preview', 'inserted', 'k1_snapshot'}}
    assert intake.doi('10.1234/other')['status'] == 'registered'
