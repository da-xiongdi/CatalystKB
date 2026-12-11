import json
from types import SimpleNamespace

import pytest

from catalystkb import lp04_predict_v2, lp04_predict_v3_1, lp04_screening_v3, lp04_screening_v3_1 as policy
from catalystkb.lp04_round_v2 import _sha
from test_lp04_predict_v2 import manifest_args
from test_lp04_screening_v3 import frozen, judgment
from test_screening import intake


@pytest.mark.parametrize(('abstract', 'axes', 'measured', 'status', 'k2'), [
    ('Gas-phase surface spectroscopy on Cu traced intermediates in the pathway from CO2 to methanol.',
     ('relevant', 'thermal', 'present'), 'present', 'include', 'potential'),
    ('DFT investigated the CO2-to-methanol reaction pathway on a Cu catalyst under thermal conditions.',
     ('relevant', 'thermal', 'present'), 'absent', 'include', 'no_apparent_value'),
    ('Cu oxide was synthesized for potential methanol production. The work measured particle size only.',
     ('methanol_not_reported', 'thermal', 'present'), 'absent', 'exclude', 'not_allowed'),
    ('Thermal CO2 adsorption on Cu produced adsorbed formate. Only adsorption was studied.',
     ('methanol_not_reported', 'thermal', 'present'), 'absent', 'exclude', 'not_allowed'),
    ('DFT of electrochemical CO2 reduction on Au listed methanol as one among several possible products.',
     ('methanol_not_reported', 'electro', 'absent'), 'absent', 'exclude', 'not_allowed'),
])
def test_d1_target_and_measured_data_are_separate(intake, abstract, axes, measured, status, k2):
    sample = frozen(*intake, [['10.1234/supplement', 'Article', 'Fixture', abstract, '2020', 'Synthetic']])
    version = sample.versions[0]
    raw = judgment(version, [axes])
    raw['parts'][0]['measured_data']['value'] = measured
    raw['parts'][0]['k2']['value'] = 'potential'
    actual = policy.judge(version, json.dumps(raw))
    assert actual['status'] == status
    assert actual['parts'][0]['k2'] == k2


def test_v3_1_wire_semantics_change_only_d1_prompt():
    marker = 'D2 mode.'
    assert policy.PROMPT.split(marker, 1)[1] == lp04_screening_v3.PROMPT.split(marker, 1)[1]
    assert 'an explicitly studied mechanism or pathway' in policy.PROMPT
    assert 'optional\nfor relevance' in policy.PROMPT
    assert 'one candidate product in generic CO2 reduction' in policy.PROMPT
    assert policy.Response is lp04_screening_v3.Response


def test_v3_1_transport_and_replay_bind_revision(intake, tmp_path):
    inputs = [frozen(*intake)]
    version = inputs[0].versions[0]
    legacy = manifest_args(inputs)['manifest_bytes']
    frame = json.loads(legacy)
    frame.update(screening_protocol=policy.VERSION, screening_protocol_sha256=_sha(policy.PROTOCOL.read_bytes()))
    manifest = json.dumps(frame).encode('utf-8')
    executable = tmp_path / 'synthetic-codex.exe'
    executable.write_bytes(b'synthetic')
    path = tmp_path / 'prediction.sqlite3'
    body = judgment(version, [('relevant', 'thermal', 'present')])
    calls = []

    def invoke(command, **options):
        assert policy.PROMPT.encode() in options['input']
        assert command[command.index('--model') + 1] == 'gpt-6-luna'
        assert 'model_reasoning_effort=high' in command
        calls.append(command)
        events = [{'type': 'item.completed', 'item': {'type': 'agent_message', 'text': json.dumps(body)}},
                  {'type': 'turn.completed', 'usage': {'input_tokens': 12, 'output_tokens': 5}}]
        return SimpleNamespace(returncode=0, stdout=('\n'.join(map(json.dumps, events))).encode(), stderr=b'')

    with pytest.raises(ValueError, match='own scientifically bound'):
        lp04_predict_v3_1.run_batch(path, executable, inputs, legacy, invoke=invoke)
    result = lp04_predict_v3_1.run_batch(path, executable, inputs, manifest, invoke=invoke)
    assert result['events'][-1][0] == 'complete'
    assert lp04_predict_v3_1.run_batch(path, executable, inputs, manifest, invoke=invoke) == result
    assert len(calls) == 1
    assert lp04_predict_v3_1.replay_batch(path, manifest)['counts'] == {'include': 1}
    assert policy.VERSION not in lp04_predict_v2.LOCATION_POLICIES
