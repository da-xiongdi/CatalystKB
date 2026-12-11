import json
from types import SimpleNamespace

import pytest

from catalystkb import lp04_evidence_review, lp04_predict_v2, lp04_predict_v3, lp04_screening_v3, screening
from catalystkb.lp04_round_v2 import _sha
from test_lp04_predict_v2 import manifest_args
from test_screening import intake, response


def frozen(pool, add, rows=None):
    add(rows or [['10.1234/supplement', 'Article', 'Fixture',
                  'First studied system. Second studied system.', '2020', 'Synthetic']])
    return screening.freeze_doi(pool.doi('10.1234/supplement', details=True))


def judgment(version, values, *, mixed=False, field='Abstract'):
    raw = response(version)
    raw['mixed'] = mixed
    quote = version.fields.abstract if field == 'Abstract' else version.fields.title
    fixture = raw['parts'][0]
    fixture.pop('route')
    fixture['scope'] = [{'field': field, 'quote': quote, 'location': None}]
    for axis in ('reaction', 'mode', 'copper', 'measured_data', 'k2', 'k3'):
        fixture[axis]['evidence'] = fixture['scope']
    raw['parts'] = []
    for index, axes in enumerate(values, 1):
        part = fixture | {'part_id': f'p{index}'}
        for axis, value in zip(('reaction', 'mode', 'copper'), axes, strict=True):
            part[axis] = fixture[axis] | {'value': value}
        raw['parts'].append(part)
    return raw


@pytest.mark.parametrize(('axes', 'status', 'reason'), [
    (('methanol_not_reported', 'thermal', 'present'), 'exclude', 'METHANOL_GENERATION_NOT_REPORTED'),
    (('co2_test_unlinked', 'thermal', 'present'), 'exclude', 'CO2_METHANOL_TEST_NOT_LINKED'),
    (('relevant', 'thermal', 'control_only'), 'exclude', 'CU_CONTROL_ONLY'),
    (('relevant', 'thermal', 'not_reported'), 'exclude', 'CU_COMPOSITION_NOT_REPORTED'),
    (('relevant', 'homogeneous', 'present'), 'exclude', 'HOMOGENEOUS_CATALYSIS'),
    (('relevant', 'assumed_thermal', 'present'), 'include', 'THERMAL_MODE_DEFAULT'),
    (('relevant', 'thermal_with_light', 'present'), 'include', 'SAME_PART_SUPPLEMENTAL_DIMENSIONS'),
    (('relevant', 'uncertain', 'present'), 'uncertain', 'CATALYSIS_MODE_UNCLEAR'),
])
def test_supplemental_disposition(intake, axes, status, reason):
    version = frozen(*intake).versions[0]
    result = lp04_screening_v3.judge(version, json.dumps(judgment(version, [axes])))
    assert result['status'] == status
    assert reason in result['parts'][0]['reasons']


def test_other_part_can_qualify_but_axes_cannot_be_combined(intake):
    version = frozen(*intake).versions[0]
    control = ('relevant', 'thermal', 'control_only')
    different_part = ('methanol_not_reported', 'thermal', 'present')
    raw = judgment(version, [control, different_part], mixed=True)
    result = lp04_screening_v3.judge(version, json.dumps(raw))
    assert result['status'] == 'exclude'
    raw['parts'][1]['reaction']['value'] = 'relevant'
    result = lp04_screening_v3.judge(version, json.dumps(raw))
    assert result['status'] == 'include'
    assert [part['status'] for part in result['parts']] == ['exclude', 'include']


@pytest.mark.parametrize('preparation', ['', 'The Cu catalyst was prepared in water and characterized in a liquid cell. '])
def test_explicit_co2_feed_qualifies_without_composition_ratios(intake, preparation):
    reaction = 'The solid Cu catalyst produced methanol from a CO2-containing feed in a gas-phase thermal reactor.'
    rows = [['10.1234/supplement', 'Article', 'Fixture', preparation + reaction, '2020', 'Synthetic']]
    version = frozen(*intake, rows).versions[0]
    raw = judgment(version, [('relevant', 'thermal', 'present')])
    raw['parts'][0]['mode']['evidence'] = [{'field': 'Abstract', 'quote': reaction, 'location': None}]
    assert lp04_screening_v3.judge(version, json.dumps(raw))['status'] == 'include'


def test_solid_catalyst_in_liquid_phase_is_excluded(intake):
    abstract = 'Solid Cu particles converted CO2 feed to methanol in a heated liquid-phase slurry.'
    rows = [['10.1234/supplement', 'Article', 'Fixture', abstract, '2020', 'Synthetic']]
    version = frozen(*intake, rows).versions[0]
    raw = judgment(version, [('relevant', 'liquid_phase', 'present')])
    result = lp04_screening_v3.judge(version, json.dumps(raw))
    assert result['status'] == 'exclude'
    assert result['reasons'] == ['LIQUID_PHASE_REACTION']


def test_review_may_cover_cu_and_non_cu_catalysts(intake):
    copper = 'Review of Cu-based catalysts for thermal CO2 hydrogenation to methanol.'
    other = 'The review also covers Cu-free indium catalysts for that reaction.'
    rows = [['10.1234/supplement', 'Review', 'Fixture', f'{copper} {other}', '2020', 'Synthetic']]
    version = frozen(*intake, rows).versions[0]
    raw = judgment(version, [('relevant', 'thermal', 'present'), ('relevant', 'thermal', 'absent')], mixed=True)
    for part, quote in zip(raw['parts'], (copper, other), strict=True):
        citation = {'field': 'Abstract', 'quote': quote, 'location': None}
        part['scope'] = [citation]
        for axis in ('reaction', 'mode', 'copper', 'measured_data', 'k2', 'k3'):
            part[axis] = part[axis] | {'evidence': [citation]}
    result = lp04_screening_v3.judge(version, json.dumps(raw))
    assert result['status'] == 'include'
    assert [part['status'] for part in result['parts']] == ['include', 'exclude']
    assert all(part['k2'] == 'not_allowed' for part in result['parts'])


def test_missing_abstract_keeps_scope_protections(intake):
    rows = [['10.1234/supplement', 'Review', 'Fixture Cu CO2 to methanol', '[No abstract available]', '2020', 'Synthetic']]
    version = frozen(*intake, rows).versions[0]
    raw = judgment(version, [('relevant', 'thermal', 'present')], field='Title')
    result = lp04_screening_v3.judge(version, json.dumps(raw))
    assert result['status'] == 'include' and result['parts'][0]['k2'] == 'not_allowed'
    raw['parts'][0]['mode']['evidence'][0] = {'field': 'Abstract', 'quote': 'Unverified quote', 'location': None}
    assert lp04_screening_v3.judge(version, json.dumps(raw))['status'] == 'uncertain'
    raw['parts'][0]['reaction']['value'] = 'methanol_not_reported'
    assert lp04_screening_v3.judge(version, json.dumps(raw))['status'] == 'uncertain'


def test_v3_normal_entry_resumes_and_replays_without_changing_v2(intake, tmp_path):
    sample = [frozen(*intake)]
    version = sample[0].versions[0]
    body = judgment(version, [('relevant', 'thermal', 'present')])
    executable = tmp_path / 'synthetic-codex.exe'
    executable.write_bytes(b'synthetic')
    db = tmp_path / 'prediction.sqlite3'
    v2_manifest = manifest_args(sample)['manifest_bytes']
    frame = json.loads(v2_manifest)
    frame['screening_protocol'] = lp04_screening_v3.VERSION
    frame['screening_protocol_sha256'] = _sha(lp04_screening_v3.PROTOCOL.read_bytes())
    manifest = json.dumps(frame).encode('utf-8')
    calls = []

    def invoke(command, **options):
        calls.append(command)
        assert b'lp-screening-3.0' in options['input']
        assert command[command.index('--model') + 1] == 'gpt-6-luna'
        message = json.dumps(body)
        events = [{'type': 'item.completed', 'item': {'type': 'agent_message', 'text': message}},
                  {'type': 'turn.completed', 'usage': {'input_tokens': 12}}]
        return SimpleNamespace(returncode=0, stdout=('\n'.join(map(json.dumps, events))).encode(), stderr=b'')

    with pytest.raises(ValueError, match='separate manifest'):
        lp04_predict_v3.run_batch(db, executable, sample, v2_manifest, invoke=invoke)
    result = lp04_predict_v3.run_batch(db, executable, sample, manifest, invoke=invoke)
    assert result['events'][-1][0] == 'complete'
    assert lp04_predict_v3.run_batch(db, executable, sample, manifest, invoke=invoke) == result
    assert len(calls) == 1
    assert lp04_predict_v3.replay_batch(db, manifest)['counts'] == {'include': 1}
    assert lp04_screening_v3.VERSION not in lp04_predict_v2.LOCATION_POLICIES
    with pytest.raises(ValueError):
        lp04_evidence_review.judge(version, json.dumps(body))
