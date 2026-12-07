import copy
import csv
import io
import json
import os
import sqlite3

import pytest

from catalystkb import lp04_blind as blind
from catalystkb import lp04_model_custody as model
from catalystkb.lp04_sampling import canonical, digest_bytes
from catalystkb.screening import fingerprint


@pytest.fixture
def frozen(tmp_path):
    registry = tmp_path / 'registry.sqlite3'
    groups = {}
    sets = {'development': [], 'probability': [], 'challenge': []}
    with sqlite3.connect(registry) as db:
        db.execute('CREATE TABLE lp_rows(batch_sha256, row_number, raw, doi, document_type, '
                   'standard_doi, disposition, candidate_doi)')
        for index, group in enumerate(sets, 1):
            doi = f'10.1234/synthetic-{index}'
            sets[group].append({'doi': doi, 'allocation': 'PRIVATE_ALLOCATION'})
            sources = []
            for version in range(1, 3 if group == 'probability' else 2):
                values = {'Title': f'Fixture {index}, {version}', 'Abstract': '<script>fixture</script>',
                          'Document Type': 'Article', 'Source title': 'Fixture', 'Year': '2026',
                          'DOI': doi, 'Authors': 'PRIVATE_AUTHOR'}
                if group == 'challenge':
                    values['Abstract'] = '[No abstract available]'
                row = dict(batch_sha256='batch', row_number=index * 10 + version,
                           disposition='ELIGIBLE', document_type='Article')
                db.execute('INSERT INTO lp_rows VALUES (?,?,?,?,?,?,?,?)',
                           ('batch', row['row_number'], json.dumps(values), doi, 'Article',
                            1, 'ELIGIBLE', doi))
                sources.append(dict(row, row_sha256=fingerprint(values)))
            groups[doi] = {'sources': sources, 'cues': ['PRIVATE_CUE'],
                           'screening_input': {'versions': [dict(row) for row in sources]}}
    manifest = {'version': 'synthetic-sample', 'groups': groups, 'sets': sets}
    return registry, manifest, digest_bytes(canonical(manifest))


def test_cross_group_doi_rejected(frozen):
    _, manifest, digest = frozen
    manifest['sets']['challenge'].append(manifest['sets']['probability'][0])
    with pytest.raises(ValueError, match='cross-group'):
        blind.new_round(manifest, digest)


def filled(path, role, index=0):
    folder = 'adjudicator' if role == 'C' else f'reviewer-{role}'
    with (path / folder / 'return.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.reader(stream))
    for offset, row in enumerate(rows[1:]):
        row[2:] = ['relevant', 'V1/Title', 'Local synthetic evidence', 'theory']
        if index and not offset:
            row[2] = 'unjudgeable'
    return rows


def encode(rows):
    stream = io.StringIO(newline='')
    csv.writer(stream).writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


@pytest.mark.skipif(os.name != 'nt', reason='Windows DPAPI')
def test_local_packet_and_reference_round_trip(tmp_path, frozen):
    registry, manifest, digest = frozen
    root = tmp_path / 'package'
    baseline = registry.read_bytes()
    blind.prepare(root, manifest, digest, registry, b'fixture rules')
    result = blind.verify(root, manifest, digest, registry)
    assert result['doi_count'] == 2 and result['version_count'] == 3
    assert result['group_counts'] == {'probability': 1, 'challenge': 1}
    assert registry.read_bytes() == baseline
    encrypted = root / 'custody' / 'manifest.dpapi'
    custody = blind.read_sealed(encrypted)
    assert set(custody['rows']).isdisjoint(blind.new_round(manifest, digest)['rows'])
    assert b'10.1234/' not in encrypted.read_bytes()
    catalogue = (root / 'reviewer-A' / 'catalogue.html').read_bytes()
    assert catalogue == (root / 'reviewer-B' / 'catalogue.html').read_bytes()
    assert b'V2/Abstract' in catalogue and b'&lt;script&gt;' in catalogue
    for private in (b'10.1234/', b'PRIVATE_', b'probability', b'challenge', b'batch', b'<script>'):
        assert private not in catalogue
    host = tmp_path / 'return.csv'
    ids = set(custody['rows'])
    a = filled(root, 'A')
    b = filled(root, 'B', index=1)
    with pytest.raises(ValueError, match='role or version'):
        blind.parse_return(encode(a), custody, 'B', ids)
    wrong = copy.deepcopy(a)
    wrong[1][1], wrong[2][1] = wrong[2][1], wrong[1][1]
    with pytest.raises(ValueError, match='role or version'):
        blind.parse_return(encode(wrong), custody, 'A', ids)
    with pytest.raises(ValueError, match='duplicate'):
        blind.parse_return(encode([*a, a[1]]), custody, 'A', ids)
    with pytest.raises(ValueError, match='missing 1'):
        blind.parse_return(encode(a[:-1]), custody, 'A', ids)
    multi = next(ident for ident, row in custody['rows'].items() if len(row['sources']) == 2)
    for row in a[1:]:
        if row[0] == multi:
            row[3] = 'V1/Title|V2/Abstract'
    wrong = copy.deepcopy(a)
    wrong[1][3] = 'V3/Abstract'
    with pytest.raises(ValueError, match='evidence location'):
        blind.parse_return(encode(wrong), custody, 'A', ids)
    wrong = copy.deepcopy(a)
    for row in wrong[1:]:
        if row[0] != multi:
            row[3] = 'V1/Abstract'
    with pytest.raises(ValueError, match='only missing evidence'):
        blind.parse_return(encode(wrong), custody, 'A', ids)
    for role, rows in [('A', a), ('B', b)]:
        host.write_bytes(encode(rows))
        one = blind.receive(root, custody, role, host, ids)
        assert one == blind.receive(root, custody, role, host, ids)
    with pytest.raises(ValueError, match='unresolved disputes: 1'):
        blind.finalize(root, custody)
    assert not (root / 'custody' / 'reference.dpapi').exists()
    records = blind.bibliography(registry, blind.members(manifest))
    first = blind.adjudicate(root, custody, records, b'rules')
    assert first['disputes'] == 1
    assert first == blind.adjudicate(root, custody, records, b'rules')
    host.write_bytes(encode(filled(root, 'C', index=1)))
    inputs, _, disputes = blind.compare(root, custody)
    with pytest.raises(ValueError, match='role or version'):
        blind.receive(root, custody, 'C', host, set(disputes), dict(inputs, A='wrong'))
    blind.receive(root, custody, 'C', host, set(disputes), inputs)
    final = blind.finalize(root, custody)
    assert final == blind.finalize(root, custody)
    sealed = blind.read_sealed(root / 'custody' / 'reference.dpapi')
    assert {row['resolution'] for row in sealed['rows']} == {'agreement', 'adjudicated'}
    assert set(sealed['input_sha256']) == {'A', 'B', 'C'}
    assert b'10.1234/' not in canonical(sealed)
    with pytest.raises(ValueError, match='already exists'):
        blind.prepare(root, manifest, digest, registry, b'fixture rules')
    (root / 'reviewer-A' / 'return.csv').write_bytes(encode(a))
    with pytest.raises(ValueError, match='integrity check'):
        blind.verify(root, manifest, digest, registry)


@pytest.mark.skipif(os.name != 'nt', reason='Windows DPAPI')
def test_seal_model_revision_and_preserve_human_path(tmp_path, frozen, monkeypatch, capsys):
    registry, manifest, digest = frozen
    root = tmp_path / 'package'
    blind.prepare(root, manifest, digest, registry, b'fixture rules')
    vault = root / 'custody'
    custody = blind.read_sealed(vault / 'manifest.dpapi')
    host = tmp_path / 'human.csv'
    for role, index in [('A', 0), ('B', 1)]:
        host.write_bytes(encode(filled(root, role, index)))
        blind.receive(root, custody, role, host, set(custody['rows']))
    records = blind.bibliography(registry, blind.members(manifest))
    materials = blind.adjudicate(root, custody, records, b'fixture rules')['packet_sha256']
    inputs, _, disputes = blind.compare(root, custody)
    rows = model.csv_rows(blind.template(custody, 'C', disputes, inputs))
    rows[0].update(reference='relevant', reason='Synthetic original', evidence='V1/Title',
                   boundaries='theory|non_copper')
    original = tmp_path / 'model.csv'
    original.write_bytes(model.csv_bytes(rows))
    execution = tmp_path / 'execution.json'
    execution.write_bytes(canonical(dict(adjudicator_source='model', model=model.MODEL, reasoning_effort=model.EFFORT,
                                         human_returns_sha256=inputs, materials_sha256=materials, rows=1,
                                         counts={'relevant': 1}, batch_count=1, evidence_columns_reconciled=0,
                                         sha256=digest_bytes(original.read_bytes()))))
    batch = tmp_path / 'batch-001-001.json'
    batch.write_bytes(canonical(dict(model=model.MODEL, effort=model.EFFORT, materials=materials, rows=[
        dict(row=1, reference='relevant', evidence=['V1/Title'], reason='Synthetic original',
             boundaries=['theory', 'non_copper'])])))
    execution_sha256 = digest_bytes(execution.read_bytes())
    instructions = root / 'adjudicator/instructions.md'
    instructions.write_bytes(b'changed fixture rules')
    with pytest.raises(ValueError, match='instructions differ'):
        model.original_run(root, custody, records, original, execution, execution_sha256)
    instructions.write_bytes(b'fixture rules')
    saved_execution = execution.read_bytes()
    changed = copy.deepcopy(rows)
    changed[0]['reason'] += ' V1/Title'
    assert not model.gap_rows(changed)
    changed_receipt = json.loads(saved_execution)
    changed_receipt['sha256'] = digest_bytes(model.csv_bytes(changed))
    execution.write_bytes(canonical(changed_receipt))
    with pytest.raises(ValueError, match='recorded fingerprint'):
        model.original_run(root, custody, records, original, execution, execution_sha256)
    execution.write_bytes(saved_execution)
    run = model.original_run(root, custody, records, original, execution, execution_sha256)
    reviews = [dict(row=1, boundaries=[dict(code='theory', locations=['V1/Title'], reason='Fixture supports tag'),
                                      dict(code='non_copper', locations=[], reason='Fixture lacks composition')],
                    relevance_issue='Fixture unresolved V1/Title')]
    incorrect = copy.deepcopy(reviews)
    incorrect[0]['boundaries'][0]['locations'] = ['V3/Abstract']
    with pytest.raises(ValueError, match='locator'):
        model.revise(rows, incorrect, custody)
    with pytest.raises(ValueError, match='coverage'):
        model.revise(rows, [], custody)
    revision = tmp_path / 'model-v2.csv'
    revision.write_bytes(model.revise(rows, reviews, custody))
    assert model.csv_rows(revision.read_bytes())[0]['boundaries'] == 'theory'
    review_batch = tmp_path / 'review-001.json'
    review_batch.write_bytes(canonical(dict(model=model.MODEL, reasoning_effort=model.EFFORT, rows=reviews,
                                           source_sha256=digest_bytes(canonical(run['binding'])))))
    review = tmp_path / 'review.json'
    review.write_bytes(canonical(dict(version=model.REVIEW_VERSION, source='codex_model', model=model.MODEL,
                                      reasoning_effort=model.EFFORT, codex_cli='synthetic', binding=run['binding'],
                                      revised_sha256=digest_bytes(revision.read_bytes()), rows=reviews,
                                      review_batches_sha256={review_batch.name: digest_bytes(review_batch.read_bytes())})))
    args = root, custody, records, original, execution, revision, review, execution_sha256
    kept = {file: file.read_bytes() for file in (original, execution, batch, vault / 'return-A.dpapi', vault / 'return-B.dpapi')}
    valid = revision.read_bytes()
    mismatch = model.csv_rows(valid)
    mismatch[0]['reference'] = 'irrelevant'
    revision.write_bytes(model.csv_bytes(mismatch))
    with pytest.raises(ValueError, match='revision differs'):
        model.finalize_model(*args)
    assert not (vault / 'model-reference.dpapi').exists()
    revision.write_bytes(valid)
    monkeypatch.setattr(blind, 'ROOT', tmp_path)
    monkeypatch.setattr(blind, 'PACKAGE', root)
    monkeypatch.setattr(blind, 'REGISTRY', registry)
    monkeypatch.setattr(blind, 'SAMPLE_SHA256', digest)
    monkeypatch.setattr(blind, 'load_json', lambda _: (manifest, digest))
    monkeypatch.setattr('sys.argv', ['lp04_blind', 'finalize-model', '--original', str(original),
                                    '--execution', str(execution), '--revision', str(revision), '--review', str(review),
                                    '--execution-sha256', execution_sha256])
    blind.main()
    result = json.loads(capsys.readouterr().out)
    assert result == model.finalize_model(*args)
    assert (result['count'], result['human_agreement'], result['model_adjudication'], result['relevance_issues']) == (2, 1, 1, 1)
    assert all(file.read_bytes() == raw for file, raw in kept.items())
    assert not (vault / 'return-C.dpapi').exists()
    assert not (vault / 'reference.dpapi').exists()
    seal = blind.read_sealed(vault / 'model-reference.dpapi')
    assert seal['evaluation_use'] == 'pending'
    assert {row['source'] for row in seal['rows']} == {'human_agreement', 'model_adjudication'}
    assert [row['boundary_reviewed_this_round'] for row in seal['rows'] if row['source'] == 'model_adjudication'] == [True]
    review_batch.write_bytes(review_batch.read_bytes() + b'\n')
    with pytest.raises(ValueError, match='saved batch replay'):
        model.finalize_model(*args)
