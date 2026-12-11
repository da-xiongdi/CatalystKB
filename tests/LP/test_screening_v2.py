"""Synthetic V2 adjudication checks; fixtures do not assess model recognition."""
import copy
import json

import pytest

from catalystkb import screening
from catalystkb.screening import aggregate, freeze_doi, judge
from catalystkb.screening_run import MockProvider, replay_screening, run_screening
from test_screening import intake, response  # reuse isolated synthetic registry and payload


def snapshots(intake, *, abstract='Synthetic thermal copper methanol study.', doc='Article'):
    pool, add = intake
    add([['10.1234/v2fixture', doc, 'Synthetic', abstract, '2020', 'Fixture']])
    record = pool.doi('10.1234/v2fixture', details=True)
    return (freeze_doi(record, contract_version=screening.CONTRACT_VERSION),
            freeze_doi(record))


def payload(version, **values):
    result = response(version, values=values)
    del result['parts'][0]['route']
    return result


def adjudicate(version, data):
    return judge(version, json.dumps(data, ensure_ascii=False))


@pytest.mark.parametrize('abstract', [
    'Synthetic CO and methanol co-production on thermal Cu catalyst.',
    'Synthetic microscopic CO and formate pathways for methanol on thermal Cu.',
    'Synthetic RWGS competition on the target Cu methanol catalyst under heat.',
    'Synthetic thermal Cu methanol catalyst with zero methanol selectivity.',
    'Synthetic CO2 hydrogenation to methanol on thermal active Cu; route unspecified.',
    'Synthetic DFT and characterization of thermal Cu methanol synthesis.',
])
def test_three_dimensions_include_synthetic_scenarios(intake, abstract):
    _, snap = snapshots(intake, abstract=abstract)
    version = snap.versions[0]
    result = adjudicate(version, payload(version))
    assert result['status'] == 'include'
    assert 'SAME_PART_THREE_DIMENSIONS' in result['reasons']


@pytest.mark.parametrize(('axis', 'value', 'reason'), [
    ('reaction', 'irrelevant', 'NOT_TARGET_REACTION'), # indirect-only process or independent RWGS/CO
    ('mode', 'photo', 'NON_THERMAL'),
    ('copper', 'promoter', 'CU_PROMOTER_ONLY'),
    ('copper', 'absent', 'NON_COPPER'),
])
def test_v2_explicit_negatives(intake, axis, value, reason):
    _, snap = snapshots(intake)
    version = snap.versions[0]
    result = adjudicate(version, payload(version, **{axis: value}))
    assert result['status'] == 'exclude'
    assert reason in result['reasons']


def test_parts_must_not_be_combined_and_qualified_part_survives(intake):
    _, snap = snapshots(intake, abstract='First part. Second part.')
    v = snap.versions[0]
    a = payload(v, reaction='uncertain')['parts'][0]
    b = payload(v, copper='absent')['parts'][0]
    b['part_id'] = 'q'
    for part, start, end in [(a, 0, 11), (b, 12, len(v.fields.abstract))]:
        for evidence in part['scope'] + [e for key in ('reaction', 'mode', 'copper', 'measured_data', 'k2', 'k3') for e in part[key]['evidence']]:
            evidence.update(part_id=part['part_id'], start=start, end=end, quote=v.fields.abstract[start:end])
    data = payload(v)
    data.update(mixed=True, parts=[a, b])
    assert adjudicate(v, data)['status'] == 'uncertain'
    a['reaction']['value'] = 'relevant'
    assert adjudicate(v, data)['status'] == 'include'


def test_contract_hash_and_response_isolation(intake):
    old, new = snapshots(intake)
    v1, v2 = old.versions[0], new.versions[0]
    assert v1.source_sha256 == v2.source_sha256
    assert v1.identity.input_sha256 != v2.identity.input_sha256
    with pytest.raises(ValueError):
        adjudicate(v2, response(v1))
    with pytest.raises(ValueError):
        adjudicate(v1, payload(v2))
    wrong = payload(v2)
    wrong['identity'] = copy.deepcopy(v1.identity.model_dump(mode='json'))
    with pytest.raises(ValueError):
        adjudicate(v2, wrong)


def test_review_k2_and_k3_preserved(intake):
    _, snap = snapshots(intake, doc='Review')
    version = snap.versions[0]
    result = adjudicate(version, payload(version))
    final = aggregate(snap, {version.identity.input_sha256: result})
    assert final['status'] == 'include'
    assert final['k2'] == 'not_allowed'
    assert final['k3'] == 'potential'


def test_versioned_runs_retry_replay_and_independence(intake, tmp_path):
    old, new = snapshots(intake)
    v1, v2 = old.versions[0], new.versions[0]
    provider = MockProvider({v1.identity.input_sha256: [json.dumps(response(v1))],
                             v2.identity.input_sha256: ['{', json.dumps(payload(v2))]})
    path = tmp_path / 'runs.sqlite'
    first = run_screening(path, [old], provider, contract_version=screening.CONTRACT_VERSION)
    second = run_screening(path, [new], provider)
    assert first['run_id'] != second['run_id']
    assert first['results'][0]['status'] == second['results'][0]['status'] == 'include'
    assert len(second['attempts']) == 2
    assert second['snapshot']['prompt'] == screening.PROMPT_V2
    assert second['snapshot']['protocol_sha256'] == screening.PROTOCOL_SHA256_V2
    assert second['snapshot']['input_schema'] == screening.ScreeningInputV2.model_json_schema()
    assert second['snapshot']['schema'] == screening.ScreeningResponseV2.model_json_schema()
    calls = provider.calls
    assert run_screening(path, [new], provider, contract_version=screening.CONTRACT_VERSION_V2) == second
    assert provider.calls == calls
    assert replay_screening(path, first['run_id']) == first
    assert replay_screening(path, second['run_id']) == second



def test_v2_interrupted_run_resumes_without_repeating_completed(intake, tmp_path, monkeypatch):
    pool, add = intake
    add([['10.1234/a', 'Article', 'A', 'First synthetic study.', '2020', 'Fixture'],
         ['10.1234/b', 'Article', 'B', 'Second synthetic study.', '2020', 'Fixture']])
    inputs = [freeze_doi(pool.doi(doi, details=True), contract_version=screening.CONTRACT_VERSION_V2)
              for doi in ('10.1234/a', '10.1234/b')]
    fixtures = {v.identity.input_sha256: [json.dumps(payload(v)), json.dumps(payload(v))]
                for item in inputs for v in item.versions}
    provider = MockProvider(fixtures)
    original = provider.invoke

    def interrupt(version, attempt):
        if version.identity.doi.endswith('/b') and attempt == 1:
            raise KeyboardInterrupt()
        return original(version, attempt)

    monkeypatch.setattr(provider, 'invoke', interrupt)
    path = tmp_path / 'runs.sqlite'
    with pytest.raises(KeyboardInterrupt):
        run_screening(path, inputs, provider, contract_version=screening.CONTRACT_VERSION_V2)
    monkeypatch.setattr(provider, 'invoke', original)
    result = run_screening(path, inputs, provider, contract_version=screening.CONTRACT_VERSION_V2)
    assert [entry['status'] for entry in result['results']] == ['include', 'include']
    assert provider.calls == 2
    assert len(result['attempts']) == 3
    assert replay_screening(path, result['run_id']) == result



def test_v2_frozen_artifacts_and_protocol_digest():
    import hashlib
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    frozen = root / 'artifacts' / 'LP' / 'LP-03-R1'
    assert (frozen / 'screening_prompt.txt').read_text(encoding='utf-8') == screening.PROMPT_V2
    for name, model in [('input', screening.ScreeningInputV2), ('response', screening.ScreeningResponseV2)]:
        assert json.loads((frozen / f'screening_{name}.schema.json').read_bytes()) == model.model_json_schema(by_alias=True)
    assert hashlib.sha256((root / 'docs' / 'literature_screening_protocol_v2.md').read_text(encoding='utf-8').encode('utf-8')).hexdigest() == screening.PROTOCOL_SHA256_V2


@pytest.mark.parametrize('selection', ['wrong_v1', 'wrong_v2', 'mixed', 'forged_nested'])
def test_wrong_contract_is_rejected_before_writes(intake, tmp_path, selection):
    old, new = snapshots(intake)
    if selection == 'wrong_v1':
        inputs, contract = [old], screening.CONTRACT_VERSION_V2
    elif selection == 'wrong_v2':
        inputs, contract = [new], screening.CONTRACT_VERSION
    elif selection == 'mixed':
        inputs, contract = [old, new], screening.CONTRACT_VERSION_V2
    else:
        forged = old.versions[0]
        inputs, contract = [new.model_copy(update={'versions': (forged,)})], screening.CONTRACT_VERSION_V2
    path = tmp_path / 'absent' / 'runs.sqlite'
    provider = MockProvider({})
    with pytest.raises(ValueError):
        run_screening(path, inputs, provider, contract_version=contract)
    assert not path.parent.exists()
    assert provider.calls == 0


@pytest.mark.parametrize(('abstract', 'axis', 'value', 'status'), [
    ('Synthetic staged process produces syngas first and makes methanol in a separate reactor.', 'reaction', 'irrelevant', 'exclude'),
    ('Synthetic standalone CO hydrogenation over copper without target methanol association.', 'reaction', 'irrelevant', 'exclude'),
    ('Synthetic standalone RWGS produces CO over copper without target methanol association.', 'reaction', 'irrelevant', 'exclude'),
    ('Synthetic CO and CO2 mixed feed is studied over the target thermal Cu methanol catalyst.', 'reaction', 'relevant', 'include'),
    ('Synthetic mixed CO and CO2 feed over copper; connection to the target reaction is unspecified.', 'reaction', 'uncertain', 'uncertain'),
    ('Synthetic process-only indirect methanol production optimization without catalyst science.', 'reaction', 'irrelevant', 'exclude'),
    ('Synthetic target thermal Cu catalyst gives low methanol selectivity.', 'reaction', 'relevant', 'include'),
    ('Synthetic thermal methanol synthesis using a copper-containing catalyst, role unspecified.', 'copper', 'uncertain', 'uncertain'),
    ('Synthetic thermal methanol synthesis with 5 percent copper, active role unspecified.', 'copper', 'uncertain', 'uncertain'),
    ('Synthetic thermal methanol synthesis with copper and zinc both identified as primary active components.', 'copper', 'co_primary', 'include'),
])
def test_synthetic_evidence_boundaries(intake, abstract, axis, value, status):
    _, snap = snapshots(intake, abstract=abstract)
    version = snap.versions[0]
    assert adjudicate(version, payload(version, **{axis: value}))['status'] == status


def test_theoretical_work_has_no_apparent_k2(intake):
    _, snap = snapshots(intake, abstract='Synthetic DFT of thermal Cu methanol synthesis; no measurements.')
    version = snap.versions[0]
    result = adjudicate(version, payload(version, measured_data='absent'))
    assert result['status'] == 'include'
    final = aggregate(snap, {version.identity.input_sha256: result})
    assert final['k2'] == 'no_apparent_value'
    assert final['k3'] == 'potential'



def test_v2_metadata_conflict_blocks_local_include(intake):
    pool, add = intake
    add([['10.1234/conflict-v2', 'Article', 'First', 'Synthetic Cu thermal methanol.', '2020', 'Fixture']])
    add([['10.1234/conflict-v2', 'Article', 'Different', 'Synthetic Cu thermal methanol.', '2021', 'Fixture']])
    snap = freeze_doi(pool.doi('10.1234/conflict-v2', details=True), contract_version=screening.CONTRACT_VERSION_V2)
    assert 'METADATA_CONFLICT' in snap.blockers
    results = {v.identity.input_sha256: adjudicate(v, payload(v)) for v in snap.versions}
    assert all(result['status'] == 'include' for result in results.values())
    assert aggregate(snap, results)['status'] == 'uncertain'


def test_v2_missing_abstract_title_evidence(intake):
    _, snap = snapshots(intake, abstract='')
    version = snap.versions[0]
    negative = response(version, field='Title', values={'reaction': 'irrelevant'})
    del negative['parts'][0]['route']
    result = adjudicate(version, negative)
    assert result['status'] == 'uncertain'
    assert 'INSUFFICIENT_ABSTRACT' in result['reasons']
    positive = response(version, field='Title')
    del positive['parts'][0]['route']
    assert adjudicate(version, positive)['status'] == 'include'


@pytest.mark.parametrize('mutation', ['part', 'quote', 'scope'])
def test_v2_rejects_misbound_evidence(intake, mutation):
    _, snap = snapshots(intake)
    version = snap.versions[0]
    data = payload(version)
    item = data['parts'][0]['copper']['evidence'][0]
    if mutation == 'part':
        item['part_id'] = 'another-part'
    elif mutation == 'quote':
        item['quote'] = 'fabricated'
    else:
        data['parts'][0]['scope'][0].update(start=0, end=1, quote=version.fields.abstract[:1])
    with pytest.raises(ValueError):
        adjudicate(version, data)


def test_v2_technical_failure_isolated_from_other_doi(intake, tmp_path):
    pool, add = intake
    add([['10.1234/good', 'Article', 'Good', 'Synthetic good study.', '2020', 'Fixture'],
         ['10.1234/bad', 'Article', 'Bad', 'Synthetic bad study.', '2020', 'Fixture']])
    inputs = [freeze_doi(pool.doi(doi, details=True), contract_version=screening.CONTRACT_VERSION_V2)
              for doi in ('10.1234/good', '10.1234/bad')]
    good, bad = (item.versions[0] for item in inputs)
    provider = MockProvider({good.identity.input_sha256: [json.dumps(payload(good))],
                             bad.identity.input_sha256: [RuntimeError('offline'), '{']})
    result = run_screening(tmp_path / 'runs.sqlite', inputs, provider,
                           contract_version=screening.CONTRACT_VERSION_V2)
    assert {item['doi']: item['status'] for item in result['results']} == {
        '10.1234/good': 'include', '10.1234/bad': 'failed'}
    assert len(result['attempts']) == 3


def test_v2_aggregate_rejects_rekeyed_v1_result_but_accepts_failure(intake):
    old, new = snapshots(intake)
    old_result = adjudicate(old.versions[0], response(old.versions[0]))
    key = new.versions[0].identity.input_sha256
    with pytest.raises(ValueError):
        aggregate(new, {key: old_result})
    failure = {'status': 'failed', 'reasons': ['TECHNICAL_FAILURE']}
    assert aggregate(new, {key: failure})['status'] == 'failed'


@pytest.mark.parametrize('recover', [True, False])
def test_v2_deep_json_is_invalid_response_and_retried(intake, tmp_path, recover):
    _, snap = snapshots(intake)
    version = snap.versions[0]
    deep = '[' * 10000 + '0' + ']' * 10000
    second = json.dumps(payload(version)) if recover else deep
    provider = MockProvider({version.identity.input_sha256: [deep, second]})
    result = run_screening(tmp_path / 'runs.sqlite', [snap], provider,
                           contract_version=screening.CONTRACT_VERSION_V2)
    assert result['results'][0]['status'] == ('include' if recover else 'failed')
    assert len(result['attempts']) == 2
    assert 'invalid response' in result['attempts'][0]['error']


def test_v2_judgement_recursion_error_propagates(intake, tmp_path, monkeypatch):
    _, snap = snapshots(intake)
    version = snap.versions[0]
    provider = MockProvider({version.identity.input_sha256: [json.dumps(payload(version))]})
    def broken(*args, **kwargs):
        raise RecursionError('judgement bug')
    monkeypatch.setattr(screening, '_judge_part', broken)
    with pytest.raises(RecursionError, match='judgement bug'):
        run_screening(tmp_path / 'runs.sqlite', [snap], provider,
                      contract_version=screening.CONTRACT_VERSION_V2)


def test_git_baseline_v1_synthetic_replay_and_resume(tmp_path):
    """Generate history with the actual frozen implementation, never current V1 code."""
    import io
    import hashlib
    import os
    import shutil
    import subprocess
    import sys
    import tarfile
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    commit = '01e888c978e5d106008aca1069556bc001aea5f3'
    if not shutil.which('git') or subprocess.run(['git', 'cat-file', '-e', commit + '^{commit}'],
                                                cwd=root, capture_output=True).returncode:
        pytest.skip('Historical V1 replay requires the local Git baseline commit')
    archive = subprocess.run(['git', 'archive', commit, 'src/catalystkb', 'tests/LP/test_screening.py'],
                             cwd=root, check=True, capture_output=True).stdout
    baseline = tmp_path / 'baseline'
    baseline.mkdir()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(baseline, filter='data')
    script = r'''
import json, shutil, sqlite3, sys
from pathlib import Path
import catalystkb.screening as screening
from catalystkb.screening import freeze_doi
from catalystkb.screening_run import MockProvider, run_screening
from test_screening import intake, response
base = Path(sys.argv[1])
assert Path(screening.__file__).resolve().is_relative_to(Path.cwd().resolve())
fixture = base / 'fixture'
fixture.mkdir()
pool, add = intake.__wrapped__(fixture)
add([['10.1234/history', 'Article', 'Synthetic', 'Synthetic thermal Cu methanol.', '2020', 'Fixture']])
snap = freeze_doi(pool.doi('10.1234/history', details=True))
v = snap.versions[0]
provider = MockProvider({v.identity.input_sha256: [json.dumps(response(v, values={'route': 'staged'})), json.dumps(response(v, values={'route': 'staged'}))]})
complete = run_screening(base / 'complete.sqlite', [snap], provider)
original = provider.invoke
def interrupt(version, attempt):
    raise KeyboardInterrupt()
provider.invoke = interrupt
try:
    run_screening(base / 'resume.sqlite', [snap], provider)
except KeyboardInterrupt:
    pass
with sqlite3.connect(base / 'resume.sqlite') as db:
    interrupted_id = db.execute('SELECT run_id FROM runs').fetchone()[0]
shutil.copyfile(base / 'resume.sqlite', base / 'interrupted.sqlite')
provider.invoke = original
resumed = run_screening(base / 'resume.sqlite', [snap], provider)
(base / 'expected.json').write_text(json.dumps({'complete': complete, 'resumed': resumed, 'interrupted_id': interrupted_id}), encoding='utf-8')
'''
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join((str(baseline / 'src'), str(baseline / 'tests' / 'LP')))
    subprocess.run([sys.executable, '-c', script, str(tmp_path)], cwd=baseline, env=env,
                   check=True, capture_output=True, text=True)
    expected = json.loads((tmp_path / 'expected.json').read_text(encoding='utf-8'))
    complete, resumed = expected['complete'], expected['resumed']
    paths = [tmp_path / name for name in ('complete.sqlite', 'interrupted.sqlite', 'resume.sqlite')]
    before = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
    assert replay_screening(tmp_path / 'complete.sqlite', complete['run_id']) == complete
    interrupted = replay_screening(tmp_path / 'interrupted.sqlite', expected['interrupted_id'])
    assert interrupted['status'] == 'running'
    assert len(interrupted['attempts']) == 1
    assert interrupted['attempts'][0]['finished'] is None
    assert replay_screening(tmp_path / 'resume.sqlite', resumed['run_id']) == resumed
    assert complete['run_id'] == resumed['run_id'] == expected['interrupted_id']
    for result in (complete, resumed):
        assert result['results'][0]['status'] == 'exclude'
        assert 'INDIRECT_ROUTE' in result['results'][0]['reasons']
    assert len(resumed['attempts']) == 2
    assert resumed['attempts'][0]['finished'] is not None
    assert resumed['attempts'][0]['error'] == 'Interrupted: outcome unknown'
    assert [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths] == before
    assert resumed['snapshot']['contract_version'] == screening.CONTRACT_VERSION
