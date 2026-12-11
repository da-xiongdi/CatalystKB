import copy
import pytest
from catalystkb.lp04_evaluation import score, interval, load_json


def inputs():
    frozen = dict(sample_version='v1', sample_digest='sample', configuration_digest='config')
    meta = dict(frozen, manifest_sha256='digest')
    states = [('relevant', 'include'), ('relevant', 'uncertain'), ('relevant', 'failed'),
              ('irrelevant', 'exclude'), ('irrelevant', 'include'), ('unjudgeable', 'include')]
    common = [dict(id=str(i), group='probability', version_digest='doi-version') for i in range(6)]
    references = [dict(row, reference=state[0], boundaries=['sequential_route'] if i < 3 else [])
                  for i, (row, state) in enumerate(zip(common, states))]
    predictions = [dict(row, prediction=state[1]) for row, state in zip(common, states)]
    return dict(frozen, rows=common), dict(meta, rows=references), dict(meta, rows=predictions)


def test_denominators_and_boundary():
    manifest, a, b = inputs()
    x = score(manifest, 'digest', a, b)['probability']
    assert x['recall']['numerator'] == 1 and x['recall']['denominator'] == 3
    assert x['retention_recall']['numerator'] == 2
    assert x['precision_judged']['denominator'] == 2
    assert x['precision_all_includes_lower_bound']['denominator'] == 3
    assert x['recall']['minimum_denominator_proposed'] == 100
    assert x['precision_judged']['minimum_denominator_proposed'] == 100
    assert not x['boundaries']['sequential_route']['sufficient']
    assert x['unconfirmed_inclusions'] == 1 and x['failure_rate']['denominator'] == 6
    boundary = x['boundaries']['sequential_route']
    assert boundary['matrix']['relevant']['failed'] == 1
    assert boundary['false_exclusion_rate']['denominator'] == 3
    assert boundary['false_inclusion_rate']['denominator'] == 0
    assert x['boundaries']['mixed_feed']['n'] == 0
    assert interval(0, 0) is None and interval(0, 10)[0] == 0
    assert interval(10, 10)[1] == pytest.approx(1)


@pytest.mark.parametrize('mutation', ['missing', 'duplicate', 'intersection', 'version', 'group'])
def test_reject_invalid(mutation):
    manifest, a, b = inputs()
    if mutation == 'missing': b['rows'].pop()
    if mutation == 'duplicate': b['rows'].append(copy.deepcopy(b['rows'][0]))
    if mutation == 'intersection':
        row = copy.deepcopy(b['rows'][0]); row['group'] = 'challenge'; b['rows'].append(row)
    if mutation == 'version': b['sample_digest'] = 'wrong'
    if mutation == 'group': b['rows'][0]['group'] = 'challenge'
    with pytest.raises(ValueError): score(manifest, 'digest', a, b)


def test_all_failed():
    manifest, a, b = inputs()
    for row in b['rows']: row['prediction'] = 'failed'
    x = score(manifest, 'digest', a, b)['probability']
    assert x['all_failed'] and x['recall']['value'] == 0
    assert x['precision_judged']['value'] is None



def test_both_inputs_missing_same_row():
    manifest, a, b = inputs()
    a['rows'].pop(); b['rows'].pop()
    with pytest.raises(ValueError): score(manifest, 'digest', a, b)


def test_manifest_digest_and_version():
    manifest, a, b = inputs()
    with pytest.raises(ValueError): score(manifest, 'wrong', a, b)
    b['rows'][0]['version_digest'] = 'other'
    with pytest.raises(ValueError): score(manifest, 'digest', a, b)


def test_reference_and_prediction_cannot_substitute_a_shared_configuration():
    manifest, reference, prediction = inputs()
    reference['configuration_digest'] = prediction['configuration_digest'] = 'wrong-config'
    with pytest.raises(ValueError, match='configuration_digest'):
        score(manifest, 'digest', reference, prediction)


def test_prediction_does_not_carry_sealed_reference_boundaries():
    manifest, reference, prediction = inputs()
    prediction['rows'][0]['boundaries'] = reference['rows'][0]['boundaries']
    with pytest.raises(ValueError, match='independently'):
        score(manifest, 'digest', reference, prediction)


def test_formal_legacy_score_rejects_model_adjudication():
    manifest, reference, prediction = inputs()
    reference['rows'][0]['source'] = 'model_adjudication'
    with pytest.raises(ValueError, match='human decisions'):
        score(manifest, 'digest', reference, prediction)


def test_duplicate_json_key(tmp_path):
    path = tmp_path / 'duplicate.json'
    path.write_text('{"rows": [], "rows": []}', encoding='utf-8')
    with pytest.raises(ValueError): load_json(path)


def test_challenge_no_interval():
    manifest, a, b = inputs()
    for doc in (manifest, a, b): doc['rows'][0]['group'] = 'challenge'
    result = score(manifest, 'digest', a, b)
    assert result['challenge']['recall']['ci95_wilson'] is None
    assert result['probability']['recall']['ci95_wilson'] is not None
