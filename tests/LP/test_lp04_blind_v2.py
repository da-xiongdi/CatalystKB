import copy
import csv
import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from catalystkb import lp04_blind_v2 as subject
from catalystkb.screening import fingerprint


def test_synthetic_prepare_verify_and_source_tamper(tmp_path, monkeypatch):
    source = {'batch_sha256': 'a' * 64, 'row_number': 1, 'disposition': 'ELIGIBLE',
              'document_type': 'Article', 'values': {'Title': 'Synthetic title', 'Abstract': 'Synthetic abstract'}}
    other = {'batch_sha256': 'b' * 64, 'row_number': 2, 'disposition': 'EXCLUDED',
             'document_type': 'Review', 'values': {'Title': 'Another synthetic version'}}
    record = {'doi': '10.1234/synthetic', 'sources': [source, other]}
    snapshot = {'versions': [{'source_sha256': fingerprint(source['values'])}]}
    def origins():
        return [{k: r[k] for k in ('batch_sha256', 'row_number', 'disposition', 'document_type')}
                | {'row_sha256': fingerprint(r['values'])} for r in record['sources']]
    old = {'groups': {record['doi']: {'sources': origins()}}}
    old_raw = json.dumps(old).encode()
    old_path = tmp_path / 'old.json'
    old_path.write_bytes(old_raw)
    manifest = {'version': 'lp04-round-2.0', 'contract_version': subject.CONTRACT_VERSION_V2,
                'inputs': {'old_manifest_sha256': hashlib.sha256(old_raw).hexdigest()},
                'allocation': {'sets': {'probability': [{'doi': record['doi']}]}},
                'groups': {record['doi']: {'screening_input': snapshot}}}
    raw = json.dumps(manifest).encode()
    manifest_path = tmp_path / 'round.json'
    manifest_path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    class Registry:
        def __init__(self, path): pass
        def _connect(self, write=False): return sqlite3.connect(':memory:')
    class Intake:
        def __init__(self, registry): pass
        def doi(self, doi, details): return copy.deepcopy(record)
    class Frozen:
        def model_dump(self, **kwargs):
            return {'versions': [{'source_sha256': fingerprint(record['sources'][0]['values']), 'fields': {}}]}
    monkeypatch.setattr(subject, 'LiteratureRegistry', Registry)
    monkeypatch.setattr(subject, 'ScopusIntake', Intake)
    monkeypatch.setattr(subject, 'freeze_doi', lambda *a, **k: Frozen())
    # Stub cryptography only for this isolated behavioral test.
    monkeypatch.setattr(subject, 'dpapi', lambda raw: raw)
    monkeypatch.setattr(subject, 'read_sealed', lambda path: json.loads(path.read_bytes()))
    output = tmp_path / 'output'
    subject.prepare(output, manifest_path, digest, tmp_path, old_path)
    assert subject.verify(output, manifest_path, digest, tmp_path, old_path)['count'] == 1
    assert record['doi'] not in (output / 'reviewer-A' / 'catalogue.html').read_text(encoding='utf8')
    assert (output / 'reviewer-A' / 'return.csv').read_bytes() != (output / 'reviewer-B' / 'return.csv').read_bytes()
    with pytest.raises(ValueError):
        subject.prepare(output, manifest_path, digest, tmp_path, old_path)
    other['values']['Title'] = 'changed unselected source'
    with pytest.raises(ValueError, match='source identity or content'):
        subject.verify(output, manifest_path, digest, tmp_path, old_path)

@pytest.mark.skipif(__import__('os').name != 'nt', reason='Windows DPAPI')
def test_real_sqlite_dpapi_synthetic_round_trip(tmp_path):
    from catalystkb.literature import LiteratureRegistry, REGISTRY_ID
    from catalystkb.literature_pool import LP_SCHEMA, ScopusIntake
    from catalystkb.lp04_blind import read_sealed
    from catalystkb.screening import freeze_doi

    directory = tmp_path / 'private-registry'
    directory.mkdir()
    db_path = directory / 'registry.sqlite3'
    doi = '10.1234/synthetic-e2e'
    batch = 'a' * 64
    values = {'Title': 'Synthetic study', 'Abstract': 'Synthetic abstract',
              'Document Type': 'Article', 'Source title': 'Example', 'Year': '2026'}
    with sqlite3.connect(db_path) as db:
        db.execute(f'PRAGMA application_id = {REGISTRY_ID}')
        for statement in LP_SCHEMA:
            db.execute(statement)
        provenance = {'provenance': {'equivalent_rows': [{'doi': doi, 'preferred': 1}]}}
        db.execute('INSERT INTO lp_batches VALUES (?, ?, ?)', (batch, json.dumps(provenance), 'synthetic'))
        db.execute('INSERT INTO lp_dois VALUES (?)', (doi,))
        for number in (1, 2):
            db.execute('INSERT INTO lp_rows VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                       (batch, number, json.dumps(values), doi, 'Article', 1, 'ELIGIBLE', doi))
    record = ScopusIntake(LiteratureRegistry(directory)).doi(doi, details=True)
    snapshot = freeze_doi(record).model_dump(mode='json', by_alias=True)
    assert len(snapshot['versions']) == 1
    for version in snapshot['versions']:
        del version['fields']
    sources = [{k: r[k] for k in ('batch_sha256', 'row_number', 'disposition', 'document_type')}
               | {'row_sha256': fingerprint(r['values'])} for r in record['sources']]
    old_raw = json.dumps({'groups': {doi: {'sources': sources}}}).encode()
    old_path = tmp_path / 'old.json'
    old_path.write_bytes(old_raw)
    manifest = {'version': 'lp04-round-2.0', 'contract_version': subject.CONTRACT_VERSION_V2,
                'inputs': {'old_manifest_sha256': hashlib.sha256(old_raw).hexdigest()},
                'allocation': {'sets': {'probability': [{'doi': doi}]}},
                'groups': {doi: {'screening_input': snapshot}}}
    raw = json.dumps(manifest).encode()
    manifest_path = tmp_path / 'round.json'
    manifest_path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    output = tmp_path / 'output'
    before = db_path.read_bytes()
    subject.prepare(output, manifest_path, digest, directory, old_path)
    assert subject.verify(output, manifest_path, digest, directory, old_path)['count'] == 1
    assert db_path.read_bytes() == before
    assert not list(directory.glob('lp04-v2-read-*'))
    encrypted = (output / 'custody' / 'manifest.dpapi').read_bytes()
    assert doi.encode() not in encrypted
    assert len(read_sealed(output / 'custody' / 'manifest.dpapi')['rows']) == 1
    assert doi not in (output / 'reviewer-A' / 'catalogue.html').read_text(encoding='utf8')
    def fill(template_path, output_path, reference='relevant'):
        with template_path.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.reader(stream))
        for row in rows[1:]:
            row[2:] = ['part 1', 'yes', 'support', 'support', 'support', 'V1/Title:Synthetic', 'V1/Title:study', 'V1/Abstract:Synthetic',
                       'no', 'no', 'not_judged', reference, 'none', 'synthetic reason']
        with output_path.open('w', encoding='utf-8-sig', newline='') as stream:
            csv.writer(stream).writerows(rows)
        return rows
    args = (output, manifest_path, digest, directory, old_path)
    a = tmp_path / 'a.csv'
    b = tmp_path / 'b.csv'
    a_rows = fill(output / 'reviewer-A' / 'return.csv', a)
    fill(output / 'reviewer-B' / 'return.csv', b, 'unjudgeable')
    att = {'source': 'human', 'reviewer': 'synthetic reviewer', 'declaration': subject.ATTESTATION}
    a_original = a.read_bytes()
    missing = tmp_path / 'missing.csv'
    with missing.open('w', encoding='utf-8-sig', newline='') as stream:
        csv.writer(stream).writerows(a_rows[:1])
    with pytest.raises(ValueError, match='missing return'):
        subject.receive(*args, 'A', missing, att)
    duplicate = tmp_path / 'duplicate.csv'
    with duplicate.open('w', encoding='utf-8-sig', newline='') as stream:
        csv.writer(stream).writerows([*a_rows, a_rows[1]])
    with pytest.raises(ValueError, match='duplicate'):
        subject.receive(*args, 'A', duplicate, att)
    wrong_quote = tmp_path / 'wrong-quote.csv'
    bad_rows = copy.deepcopy(a_rows)
    bad_rows[1][7] = 'V1/Title:not in source'
    with wrong_quote.open('w', encoding='utf-8-sig', newline='') as stream:
        csv.writer(stream).writerows(bad_rows)
    with pytest.raises(ValueError, match='evidence quote'):
        subject.receive(*args, 'A', wrong_quote, att)
    with pytest.raises(ValueError, match='binding'):
        subject.receive(*args, 'B', a, att)
    with pytest.raises(ValueError, match='attestation'):
        subject.receive(*args, 'A', a, dict(att, source='model'))
    with pytest.raises(ValueError, match='attestation'):
        subject.receive(*args, 'A', a, dict(att, source='unknown'))
    wrong_dimension = tmp_path / 'wrong-dimension.csv'
    bad = copy.deepcopy(a_rows)
    bad[1][5] = 'oppose'
    with wrong_dimension.open('w', encoding='utf-8-sig', newline='') as stream:
        csv.writer(stream).writerows(bad)
    with pytest.raises(ValueError, match='three supported'):
        subject.receive(*args, 'A', wrong_dimension, att)
    missing_abstract = tmp_path / 'missing-abstract.csv'
    bad = copy.deepcopy(a_rows)
    bad[1][11] = 'yes'
    bad[1][13] = 'irrelevant'
    with missing_abstract.open('w', encoding='utf-8-sig', newline='') as stream:
        csv.writer(stream).writerows(bad)
    with pytest.raises(ValueError, match='missing abstract judgment differs'):
        subject.receive(*args, 'A', missing_abstract, att)
    invalid_boundary = tmp_path / 'invalid-boundary.csv'
    bad = copy.deepcopy(a_rows)
    bad[1][14] = 'invalid'
    with invalid_boundary.open('w', encoding='utf-8-sig', newline='') as stream:
        csv.writer(stream).writerows(bad)
    with pytest.raises(ValueError):
        subject.receive(*args, 'A', invalid_boundary, att)
    assert subject.receive(*args, 'A', a, att)['count'] == 1
    assert subject.receive(*args, 'B', b, dict(att, reviewer='synthetic B'))['count'] == 1
    assert a.read_bytes() == a_original
    assert subject.adjudicate(*args)['disputes'] == 1
    with pytest.raises(ValueError, match='already exists'):
        subject.adjudicate(*args)
    instructions = (output / 'adjudicator' / 'instructions.md').read_text(encoding='utf8')
    assert 'C adjudicator:' in instructions and '????' not in instructions
    c = tmp_path / 'c.csv'
    fill(output / 'adjudicator' / 'return.csv', c, 'unjudgeable')
    assert subject.receive(*args, 'C', c, dict(att, reviewer='synthetic C'))['count'] == 1
    with pytest.raises(ValueError, match='reviewer identity repeated'):
        subject.receive(*args, 'C', c, att)
    assert subject.finalize(*args)['source'] == 'human'
    replayed, mapped = subject.replay_reference(*args)
    assert replayed['source'] == 'human' and next(iter(mapped['rows'].values()))['doi'] == doi
    assert subject.finalize(*args)['source'] == 'human'
    sealed = read_sealed(output / 'custody' / 'reference.dpapi')
    vote = next(iter(sealed['rows'].values()))
    assert vote['A'][0]['reference'] == 'relevant' and vote['decision_source'] == 'human_C'
    assert vote['decision'][0]['reference'] == 'unjudgeable'
    altered = tmp_path / 'altered.csv'
    fill(output / 'reviewer-A' / 'return.csv', altered, 'unjudgeable')
    with pytest.raises(ValueError, match='already sealed'):
        subject.receive(*args, 'A', altered, att)
    (output / 'adjudicator' / 'instructions.md').write_text('tampered')
    with pytest.raises(ValueError, match='integrity'):
        subject.finalize(*args)
    with pytest.raises(ValueError, match='integrity'):
        subject.replay_reference(*args)
    with sqlite3.connect(db_path) as db:
        changed = dict(values, Title='Changed unselected source')
        db.execute('UPDATE lp_rows SET raw = ? WHERE row_number = 2', (json.dumps(changed),))
    with pytest.raises(ValueError, match='source identity or content'):
        subject.verify(output, manifest_path, digest, directory, old_path)
    assert not list(directory.glob('lp04-v2-read-*'))


def test_missing_abstract_title_relevant_and_insufficient_evidence():
    import io
    custody = {'rows': {'id': {'doi': '10.1234/synthetic', 'snapshot': {'blockers': []}}}}
    records = {'10.1234/synthetic': [{'Title': 'CO2 hydrogenation thermal copper catalyst', 'Abstract': None}]}
    def make(evidence, reference='relevant'):
        stream = io.StringIO(newline='')
        writer = csv.writer(stream)
        writer.writerow(subject.COLUMNS)
        writer.writerow(['id', 'binding', 'same study', 'yes', 'support', 'support', 'support',
                         *evidence, 'no', 'yes', 'not_judged', reference, 'none', 'human assessment'])
        return stream.getvalue().encode('utf8')
    args = (custody, 'A', records, {'id'}, {'id': 'binding'})
    title = ['V1/Title:CO2 hydrogenation', 'V1/Title:thermal', 'V1/Title:copper catalyst']
    assert subject._parse_return(make(title), *args)['id'][0]['reference'] == 'relevant'
    with pytest.raises(ValueError, match='evidence location'):
        subject._parse_return(make([title[0], title[1], 'none']), *args)
    with pytest.raises(ValueError, match='cannot support irrelevant'):
        subject._parse_return(make(title, 'irrelevant'), *args)


def test_receive_checks_evidence_fields_and_cited_version(tmp_path, monkeypatch):
    custody = {'round': 'round', 'manifest_sha256': 'digest', 'rows': {
        'id': {'doi': '10.1234/synthetic', 'snapshot': {'blockers': []}}}}
    records = {'10.1234/synthetic': [
        {'Title': 'Synthetic title', 'Abstract': 'Actual abstract', 'Year': '2026'},
        {'Title': 'Other title', 'Abstract': '[No abstract available]'}]}
    monkeypatch.setattr(subject, '_context', lambda *args: (custody, records))
    monkeypatch.setattr(subject, 'dpapi', lambda raw: raw)
    (tmp_path / 'custody').mkdir()
    binding = subject._bindings(custody, 'A', {'id'})['id']
    att = {'source': 'human', 'reviewer': 'synthetic', 'declaration': subject.ATTESTATION}
    def receive(evidence, missing, dimensions=('support', 'support', 'support')):
        source = tmp_path / 'return.csv'
        with source.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(subject.COLUMNS)
            writer.writerow(['id', binding, 'part', 'yes', *dimensions, *evidence,
                             'no', missing, 'not_judged', 'unjudgeable', 'none', 'reason'])
        return subject.receive(tmp_path, None, 'digest', None, None, 'A', source, att)
    with pytest.raises(ValueError, match='evidence location'):
        receive(['V1/Year:2026', 'V1/Title:Synthetic', 'V1/Title:title'], 'no')
    for missing in ('yes', 'unjudgeable'):
        with pytest.raises(ValueError, match='differs from cited version'):
            receive(['V1/Title:Synthetic'] * 3, missing)
    with pytest.raises(ValueError, match='evidence quote'):
        receive(['V2/Abstract:No abstract available'] * 3, 'yes')
    assert receive(['none'] * 3, 'unjudgeable', ('unjudgeable',) * 3)['count'] == 1
