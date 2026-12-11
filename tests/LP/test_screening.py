"""Offline screening checks using exclusively synthetic bibliographic records."""
import copy
import csv
import hashlib
import json
import sqlite3
from functools import partial
from pathlib import Path

import pytest

from catalystkb.literature import (AttachmentApproval, IntakeApproval, LiteratureRegistry,
                                   SourceAttachment, SourceItem, SourceSnapshot)
from catalystkb.literature_pool import BatchProvenance, ScopusIntake, k1_snapshot
from catalystkb.screening import aggregate, freeze_doi, judge
from catalystkb import screening
from catalystkb.screening_run import MockProvider, replay_screening, run_screening

freeze_doi = partial(freeze_doi, contract_version=screening.CONTRACT_VERSION)
run_screening = partial(run_screening, contract_version=screening.CONTRACT_VERSION)


@pytest.fixture
def intake(tmp_path):
    registry = LiteratureRegistry(tmp_path / 'registry')
    paper = tmp_path / 'synthetic.pdf'
    paper.write_bytes(b'synthetic')
    attachment = SourceAttachment('a', paper.name, 'application/pdf', paper)
    item = SourceItem('item', {'DOI': '10.1234/unrelated'}, (attachment,))
    approval = AttachmentApproval(role='main', license_evidence='fixture', source_edition='v1',
                                  use='fixture', custodian='fixture', reviewer='fixture',
                                  sha256=hashlib.sha256(paper.read_bytes()).hexdigest())
    registry.sync(SourceSnapshot('local', 'fixture', 'scope', (item,)),
                  IntakeApproval(provider='local', library='fixture', scope='scope',
                                 decision='synthetic', items={'item': {'a': approval}}))
    with sqlite3.connect(registry.database) as db:
        baseline = k1_snapshot(db)['sha256']
    pool = ScopusIntake(registry)

    def add(rows):
        path = tmp_path / f'{len(list(tmp_path.glob("*.csv")))}.csv'
        with path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['DOI', 'Document Type', 'Title', 'Abstract', 'Year', 'Source title'])
            writer.writerows(rows)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        pool.register(path, expected_sha256=digest, expected_k1_sha256=baseline,
                      provenance=BatchProvenance(authorization='synthetic', license_basis='synthetic'),
                      apply=True)
        return digest
    return pool, add


def response(version, *, field='Abstract', part_id='p', values=None):
    text = version.fields.abstract if field == 'Abstract' else version.fields.title
    identity = version.identity.model_dump(mode='json')
    evidence = dict(part_id=part_id, identity=identity, field=field,
                    start=0, end=len(text), quote=text)
    defaults = dict(reaction='relevant', route='direct', mode='thermal', copper='primary',
                    measured_data='present', k2='potential', k3='potential')
    defaults.update(values or {})
    part = dict(part_id=part_id, description='synthetic part', scope=[evidence])
    part.update({key: dict(value=value, evidence=[copy.deepcopy(evidence)], missing_reason=None)
                 for key, value in defaults.items()})
    return dict(identity=identity, mixed=False, scope_complete=True, parts=[part],
                suggested_status='include', reasons=['synthetic'], uncertainties=[])


def run(version, payload):
    return judge(version, json.dumps(payload, ensure_ascii=False))


def frozen(intake, *, doc='Article', abstract='铜 CO₂ directly to methanol over active Cu by heat.', title='Fixture'):
    pool, add = intake
    add([['10.1234/synthetic', doc, title, abstract, '2020', 'Fixture']])
    return freeze_doi(pool.doi('10.1234/synthetic', details=True))


def test_same_part_unicode_and_review(intake):
    snap = frozen(intake, doc='Review')
    version = snap.versions[0]
    payload = response(version)
    quote = payload['parts'][0]['reaction']['evidence'][0]
    quote.update(start=0, end=1, quote='铜')
    result = run(version, payload)
    assert result['status'] == 'include'
    final = aggregate(snap, {version.identity.input_sha256: result})
    assert final['k2'] == 'not_allowed'
    assert final['k3'] == 'potential'


@pytest.mark.parametrize('mutation', ['identity', 'part', 'field', 'range', 'quote', 'scope'])
def test_reject_wrong_evidence_binding(intake, mutation):
    version = frozen(intake).versions[0]
    payload = response(version)
    item = payload['parts'][0]['copper']['evidence'][0]
    if mutation == 'identity':
        item['identity']['source']['row_number'] += 1
    elif mutation == 'part':
        item['part_id'] = 'other'
    elif mutation == 'field':
        item['field'] = 'Title'
    elif mutation == 'range':
        item['end'] += 1
    elif mutation == 'quote':
        item['quote'] = 'fabricated'
    else:
        payload['parts'][0]['scope'][0].update(start=0, end=1, quote='铜')
    with pytest.raises(ValueError):
        run(version, payload)


def test_cross_part_dimensions_cannot_combine(intake):
    version = frozen(intake, abstract='铜 thermal target. Non-Cu direct reaction.').versions[0]
    payload = response(version)
    one = response(version, values={'route': 'uncertain'})['parts'][0]
    two = response(version, part_id='q', values={'copper': 'absent'})['parts'][0]
    for part, start, end in [(one, 0, 16), (two, 17, len(version.fields.abstract))]:
        for item in part['scope'] + [e for name in ('reaction', 'route', 'mode', 'copper', 'measured_data', 'k2', 'k3') for e in part[name]['evidence']]:
            item.update(start=start, end=end, quote=version.fields.abstract[start:end])
    payload.update(mixed=True, parts=[one, two])
    assert run(version, payload)['status'] == 'uncertain'


def test_missing_abstract_cannot_exclude(intake):
    version = frozen(intake, abstract='').versions[0]
    result = run(version, response(version, field='Title', values={'reaction': 'irrelevant'}))
    assert result['status'] == 'uncertain'
    assert 'INSUFFICIENT_ABSTRACT' in result['reasons']


def test_conflict_freezes_versions_and_old_snapshot(intake):
    pool, add = intake
    first = add([['10.1234/conflict', 'Article', 'Title', 'First', '2020', 'Fixture']])
    old = freeze_doi(pool.doi('10.1234/conflict', batch=first, details=True))
    add([['10.1234/conflict', 'Review', 'Other', 'Second', '2021', 'Fixture']])
    current = freeze_doi(pool.doi('10.1234/conflict', details=True))
    assert len(current.versions) == 2
    results = {
        v.identity.input_sha256: run(v, response(v, values={'reaction': 'irrelevant'}
                                                 if v.document_type == 'Review' else None))
        for v in current.versions
    }
    outcome = aggregate(current, results)
    assert outcome['status'] == 'uncertain'
    assert outcome['k2'] == 'not_allowed'
    assert {result['status'] for result in outcome['versions'].values()} == {'include', 'exclude'}
    for version in current.versions:
        result = outcome['versions'][version.identity.input_sha256]
        assert result['response']['parts'][0]['reaction']['evidence'][0]['quote'] == version.fields.abstract
    failures = {key: {'status': 'failed', 'reasons': ['TECHNICAL_FAILURE']} for key in results}
    assert aggregate(current, failures)['status'] == 'uncertain'
    assert freeze_doi(pool.doi('10.1234/conflict', batch=first, details=True)) == old


def test_malformed_and_duplicate_json_rejected(intake):
    version = frozen(intake).versions[0]
    for raw in ('{', '{"identity":1,"identity":2}'):
        with pytest.raises(ValueError):
            judge(version, raw)


@pytest.mark.parametrize(('axis', 'value', 'reason'), [
    ('reaction', 'irrelevant', 'NOT_TARGET_REACTION'),
    ('route', 'staged', 'INDIRECT_ROUTE'),
    ('mode', 'photo', 'NON_THERMAL'),
    ('copper', 'promoter', 'CU_PROMOTER_ONLY'),
    ('copper', 'absent', 'NON_COPPER'),
])
def test_explicit_hard_negative(intake, axis, value, reason):
    version = frozen(intake).versions[0]
    result = run(version, response(version, values={axis: value}))
    assert result['status'] == 'exclude'
    assert reason in result['reasons']
    assert result['suggestion_overridden']


def test_overlapping_part_scopes_rejected(intake):
    version = frozen(intake).versions[0]
    payload = response(version)
    payload['parts'].append(response(version, part_id='q')['parts'][0])
    payload['mixed'] = True
    with pytest.raises(ValueError, match='overlap'):
        run(version, payload)


def test_no_measurements_do_not_exclude_relevant_article(intake):
    snap = frozen(intake)
    version = snap.versions[0]
    result = run(version, response(version, values={'measured_data': 'absent'}))
    assert result['status'] == 'include'
    assert aggregate(snap, {version.identity.input_sha256: result})['k2'] == 'no_apparent_value'


def test_title_only_include_and_filtered_source(intake):
    pool, add = intake
    add([['10.1234/title', 'Article', 'Copper active for thermal direct CO₂ methanol', '', '2020', 'Fixture'],
         ['10.1234/title', 'Conference Paper', 'Filtered', 'Other', '2020', 'Fixture']])
    snap = freeze_doi(pool.doi('10.1234/title', details=True))
    assert len(snap.versions) == 1
    assert {s.disposition for s in snap.sources} == {'ELIGIBLE', 'DOCUMENT_TYPE_OUT_OF_SCOPE'}
    assert run(snap.versions[0], response(snap.versions[0], field='Title'))['status'] == 'include'


def test_runner_retry_idempotency_and_old_replay(intake, tmp_path):
    snap = frozen(intake)
    version = snap.versions[0]
    raw = json.dumps(response(version), ensure_ascii=False)
    key = version.identity.input_sha256
    provider = MockProvider({key: ['{', raw]}, config={'name': 'synthetic'})
    path = tmp_path / 'runs.sqlite'
    first = run_screening(path, [snap], provider)
    assert first['results'][0]['status'] == 'include'
    assert len(first['attempts']) == 2 and provider.calls == 2
    assert first['snapshot']['prompt'] == screening.PROMPT
    assert first['snapshot']['schema'] == screening.ScreeningResponse.model_json_schema()
    assert run_screening(path, [snap], provider) == first
    assert provider.calls == 2
    bad = MockProvider({key: [RuntimeError('offline'), '{']}, config={'name': 'new'})
    second = run_screening(path, [snap], bad)
    assert second['results'][0]['status'] == 'failed'
    assert len(second['attempts']) == 2
    assert replay_screening(path, first['run_id']) == first


def test_interruption_resume_skips_completed_versions(intake, tmp_path, monkeypatch):
    pool, add = intake
    add([['10.1234/a', 'Article', 'A', 'First example', '2020', 'Fixture'],
         ['10.1234/b', 'Article', 'B', 'Second example', '2020', 'Fixture']])
    inputs = [freeze_doi(pool.doi(doi, details=True)) for doi in ('10.1234/a', '10.1234/b')]
    fixtures = {v.identity.input_sha256: [json.dumps(response(v)), json.dumps(response(v))]
                for item in inputs for v in item.versions}
    provider = MockProvider(fixtures)
    original = provider.invoke
    def interrupted(version, attempt):
        if version.identity.doi.endswith('/b') and attempt == 1:
            raise KeyboardInterrupt()
        return original(version, attempt)
    monkeypatch.setattr(provider, 'invoke', interrupted)
    path = tmp_path / 'runs.sqlite'
    with pytest.raises(KeyboardInterrupt):
        run_screening(path, inputs, provider)
    monkeypatch.setattr(provider, 'invoke', original)
    result = run_screening(path, inputs, provider)
    assert [item['status'] for item in result['results']] == ['include', 'include']
    assert len(result['attempts']) == 3
    assert provider.calls == 2
    assert any('Interrupted' in (attempt['error'] or '') for attempt in result['attempts'])
    assert replay_screening(path, result['run_id']) == result


def test_frozen_contract_artifacts():
    root = Path(__file__).resolve().parents[2] / 'artifacts' / 'LP' / 'LP-03'
    assert (root / 'screening_prompt.txt').read_text(encoding='utf-8') == screening.PROMPT
    for name, model in [('input', screening.ScreeningInput), ('response', screening.ScreeningResponse)]:
        schema = root / f'screening_{name}.schema.json'
        assert json.loads(schema.read_bytes()) == model.model_json_schema(by_alias=True)
