import csv
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from types import SimpleNamespace

import pytest

from catalystkb import lp04_blind_v2 as blind, lp04_evaluation as evaluation, lp04_evidence_review, lp04_location_review, screening
from catalystkb.lp04_blind import dpapi, read_sealed
from catalystkb.lp04_predict_v2 import run_codex, sample_fingerprint
from test_screening import intake, response


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_json(path, doc):
    raw = json.dumps(doc).encode()
    path.write_bytes(raw)
    return sha(raw)


@pytest.mark.skipif(os.name != 'nt', reason='Windows DPAPI')
def test_v2_scoring_entrypoint_replays_independent_seals(tmp_path, intake):
    pool, add = intake
    expected = [
        ('a', 'probability', 'relevant', 'include'),
        ('b', 'probability', 'relevant', 'uncertain'),
        ('c', 'probability', 'relevant', 'failed'),
        ('d', 'probability', 'irrelevant', 'include'),
        ('e', 'probability', 'relevant', 'exclude'),
        ('f', 'probability', 'unjudgeable', 'include'),
        ('g', 'challenge', 'irrelevant', 'exclude'),
    ]
    add([[f'10.1234/{name}', 'Article', f'Synthetic {name}', 'Synthetic thermal Cu evidence. More context.', '2026', 'Fixture']
         for name, _, _, _ in expected])
    by_doi = {f'10.1234/{name}': (group, ref, pred) for name, group, ref, pred in expected}
    inputs, groups, old_groups = [], {}, {}
    sets = {'probability': [], 'challenge': []}
    for doi, (group, _, _) in by_doi.items():
        record = pool.doi(doi, details=True)
        item = screening.freeze_doi(record, contract_version=screening.CONTRACT_VERSION_V2)
        inputs.append(item)
        compact = item.model_dump(mode='json', by_alias=True)
        for version in compact['versions']:
            del version['fields']
        groups[doi] = {'screening_input': compact}
        old_groups[doi] = {'sources': [{
            **{key: row[key] for key in ('batch_sha256', 'row_number', 'disposition', 'document_type')},
            'row_sha256': screening.fingerprint(row['values']),
        } for row in record['sources']]}
        sets[group].append({'doi': doi})
    old = tmp_path / 'old.json'
    old_sha = write_json(old, {'groups': old_groups})
    manifest = tmp_path / 'round.json'
    manifest_sha = write_json(manifest, {
        'version': 'lp04-round-2.0', 'contract_version': screening.CONTRACT_VERSION_V2,
        'inputs': {'old_manifest_sha256': old_sha}, 'groups': groups, 'allocation': {'sets': sets},
    })
    package = tmp_path / 'blind'
    custody_args = (package, manifest, manifest_sha, tmp_path / 'registry', old)
    blind.prepare(*custody_args)
    custody = read_sealed(package / 'custody' / 'manifest.dpapi')

    def send(role, packet):
        with (package / packet / 'return.csv').open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            member = custody['rows'][row['blind_id']]
            _, ref, _ = by_doi[member['doi']]
            if role == 'B' and member['doi'].endswith('/f'):
                ref = 'relevant'
            row.update(study_part='part 1', scope_complete='yes',
                       d1='oppose' if ref == 'irrelevant' else 'support', d2='support',
                       d3='unjudgeable' if ref == 'unjudgeable' else 'support',
                       d1_evidence='V1/Abstract:Synthetic', d2_evidence='V1/Abstract:thermal',
                       d3_evidence='none' if ref == 'unjudgeable' else 'V1/Abstract:Cu',
                       identity_conflict='no', missing_abstract='no', k2='not_judged',
                       reference=ref, boundaries='copper_role|mixed_feed', reason='synthetic assessment')
        returned = tmp_path / f'{role}.csv'
        with returned.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=blind.COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        blind.receive(*custody_args, role, returned, {
            'source': 'human', 'reviewer': f'Synthetic {role}', 'declaration': blind.ATTESTATION,
        })

    send('A', 'reviewer-A')
    send('B', 'reviewer-B')
    assert blind.adjudicate(*custody_args)['disputes'] == 1
    send('C', 'adjudicator')
    blind.finalize(*custody_args)
    stub = tmp_path / 'synthetic.exe'
    stub.write_bytes(b'synthetic fixture')
    version_by_doi = {item.doi: item.versions[0] for item in inputs}

    def invoke(command, *, input, **kwargs):
        from pathlib import Path

        schema_path = Path(command[command.index('--output-schema') + 1])
        assert json.loads(schema_path.read_bytes()) == lp04_evidence_review.Response.model_json_schema()
        assert lp04_evidence_review.PROMPT.encode() in input
        doi = json.loads(input.decode().split('\nInput JSON:\n')[-1])['identity']['doi']
        status = by_doi[doi][2]
        values = {'exclude': {'reaction': 'irrelevant'}, 'uncertain': {'copper': 'uncertain'}}
        value = response(version_by_doi[doi], values=values.get(status))
        part = value['parts'][0]
        del part['route']
        part['scope'] = [{'field': 'Abstract', 'quote': 'Synthetic thermal Cu evidence.', 'location': 'sentence 1'}]
        for name in lp04_location_review.FINDINGS:
            part[name]['evidence'] = [dict(part['scope'][0], location='sentences 1–2')]
        part['mode']['evidence'][0]['location'] = 'line 1'
        if doi.endswith('/a'):
            part['copper']['evidence'] = [{'field': 'Title', 'quote': 'More context.', 'location': 'line 12'}]
            part['k2']['evidence'] = [{'field': 'Abstract', 'quote': 'Paraphrase: simulated finding', 'location': None}]
        raw = 'invalid fixture' if status == 'failed' else json.dumps(value)
        events = [{'type': 'item.completed', 'item': {'type': 'agent_message', 'text': 'Synthetic preamble'}},
                  {'type': 'item.completed', 'item': {'type': 'agent_message', 'text': raw}},
                  {'type': 'turn.completed', 'usage': {'input_tokens': 10}}]
        return SimpleNamespace(returncode=0, stdout='\n'.join(map(json.dumps, events)).encode(), stderr=b'')

    predictions = tmp_path / 'predictions.sqlite3'
    result = run_codex(predictions, inputs, manifest_bytes=manifest.read_bytes(), manifest_sha256=manifest_sha,
                       expected_sample_sha256=sample_fingerprint(inputs), executable=stub, invoke=invoke, max_calls=14)
    prediction_sha = sha(predictions.read_bytes())
    args = [manifest, manifest_sha, package, tmp_path / 'registry', old, predictions, prediction_sha, result['run_id']]
    cli = subprocess.run([sys.executable, '-m', 'catalystkb.lp04_evaluation', 'v2', *map(str, args)],
                         capture_output=True, text=True, check=True)
    report = json.loads(cli.stdout)
    probability = report['groups']['probability']
    assert report['transport'] == 'injected_synthetic'
    assert report['location_policy'] == lp04_evidence_review.VERSION
    assert report['attempts']['started'] == 8
    assert report['attempts']['failed_validation_or_execution'] == 2
    assert probability['location_review_versions'] == 1
    assert probability['evidence_review_versions'] == 1
    first = result['events'][-1][1]['results'][0]
    flagged = next(iter(first['versions'].values()))
    assert flagged['location_review'][0]['codes'] == [
        'source_field_mismatch', 'location_hint_mismatch', 'outside_scope_hint',
    ]
    assert flagged['evidence_review'] == [{'part_id': 'p', 'finding': 'k2', 'citation': 1, 'code': 'paraphrase'}]
    assert probability['recall']['denominator'] == 4
    assert probability['recall']['numerator'] == 1
    assert probability['recall']['ci95_wilson'] == pytest.approx([0.045587, 0.699358], abs=1e-6)
    assert probability['retention_recall']['numerator'] == 2
    assert probability['precision_judged']['denominator'] == 2
    assert probability['precision_all_includes_lower_bound']['denominator'] == 3
    assert probability['false_exclusion_rate']['value'] == .25
    assert probability['false_inclusion_rate']['value'] == 1
    assert probability['boundaries']['mixed_feed']['n'] == 6
    assert probability['boundaries']['mixed_feed']['false_exclusion_rate']['denominator'] == 4
    assert probability['boundaries']['mixed_feed']['false_inclusion_rate']['denominator'] == 1
    assert not probability['boundaries']['mixed_feed']['sufficient']
    challenge = report['groups']['challenge']
    assert challenge['false_exclusion_rate']['ci95_wilson'] is None
    assert not report['probability_gate']['meets']
    assert sha(predictions.read_bytes()) == prediction_sha

    with pytest.raises(ValueError, match='run identity'):
        evaluation.score_v2(*args[:-1], '0' * 64)
    with pytest.raises(ValueError, match='database seal'):
        evaluation.score_v2(*args[:-2], '0' * 64, args[-1])
    sealed = package / 'custody' / 'reference.dpapi'
    original = sealed.read_bytes()
    bundle = read_sealed(sealed)
    next(iter(bundle['rows'].values()))['decision_source'] = 'model_C'
    sealed.write_bytes(dpapi(json.dumps(bundle).encode()))
    with pytest.raises(ValueError, match='seal'):
        evaluation.score_v2(*args)
    sealed.write_bytes(original)

    with sqlite3.connect(predictions) as db:
        db.execute("DELETE FROM events WHERE kind='complete'")
    with pytest.raises(ValueError, match='incomplete'):
        evaluation.score_v2(*args[:-2], sha(predictions.read_bytes()), args[-1])


def test_missing_quote_remains_distinct_from_an_advisory_location(intake):
    pool, add = intake
    add([['10.1234/fixture', 'Article', 'Synthetic', 'Quote here. Quote again.', '2026', 'Fixture']])
    version = screening.freeze_doi(pool.doi('10.1234/fixture', details=True)).versions[0]
    payload = response(version)
    part = payload['parts'][0]
    del part['route']
    part['scope'] = [{'field': 'Title', 'quote': 'nonexistent scope', 'location': 'line 9'}]
    for name in lp04_location_review.FINDINGS:
        part[name]['evidence'] = [{'field': 'Abstract', 'quote': 'Quote'}]
    judged = lp04_location_review.judge(version, json.dumps(payload))
    assert judged['status'] == 'include'
    assert judged['location_review'][0]['codes'] == ['scope_quote_not_found']
    assert judged['location_review'][1]['codes'] == ['quote_location_ambiguous']
    part['reaction']['evidence'] = [{'field': 'Abstract', 'quote': 'Quote again.', 'location': 'sentence 99'}]
    judged = lp04_location_review.judge(version, json.dumps(payload))
    assert judged['status'] == 'include'
    assert judged['location_review'][1]['codes'] == ['location_hint_mismatch']
    part['reaction']['evidence'][0]['quote'] = 'not in source'
    with pytest.raises(ValueError, match='quote not found'):
        lp04_location_review.judge(version, json.dumps(payload))
    part['reaction']['evidence'] = []
    with pytest.raises(ValueError, match='unsupported strong finding'):
        lp04_location_review.judge(version, json.dumps(payload))
    payload['identity']['doi'] = '10.1234/wrong-version'
    with pytest.raises(ValueError, match='frozen version'):
        lp04_location_review.judge(version, json.dumps(payload))


def test_advisory_evidence_preserves_verbatim_source_and_disposition(intake):
    pool, add = intake
    add([['10.1234/fixture', 'Article', 'Synthetic title',
          'Cu\u00a0active. Thermal study. Methanol found. Methanol found.', '2026', 'Fixture']])
    version = screening.freeze_doi(pool.doi('10.1234/fixture', details=True)).versions[0]
    payload = response(version)
    part = payload['parts'][0]
    del part['route']
    part['scope'] = []
    quotes = {'reaction': 'Cu active...Methanol found.', 'mode': 'Cu active.',
              'copper': 'Cu is the active species', 'measured_data': 'Paraphrase: Methanol was detected.',
              'k2': 'Methanol found...Cu active.', 'k3': None}
    for finding, quote in quotes.items():
        part[finding]['evidence'] = [{'field': 'Abstract', 'quote': quote}] if quote else []
    outcome = lp04_evidence_review.judge(version, json.dumps(payload))
    assert outcome['status'] == 'include'
    assert [(item['finding'], item['method']) for item in outcome['citation_matches']] == [
        ('reaction', 'segments'), ('mode', 'whitespace'),
    ]
    assert outcome['location_review'] == [
        {'part_id': 'p', 'finding': 'reaction', 'citation': 1, 'codes': ['quote_location_ambiguous']},
    ]
    assert {item['finding']: item['code'] for item in outcome['evidence_review']} == {
        'copper': 'source_text_unmatched', 'measured_data': 'paraphrase',
        'k2': 'source_text_unmatched', 'k3': 'missing_support',
    }
    assert outcome['response']['parts'][0]['reaction']['evidence'][0]['quote'] == quotes['reaction']
    payload['identity']['doi'] = '10.1234/wrong-version'
    with pytest.raises(ValueError, match='frozen version'):
        lp04_evidence_review.judge(version, json.dumps(payload))


@pytest.mark.parametrize('numerator,threshold,expected', [
    (99, .95, False), (100, .95, True), (95, .90, False), (96, .90, True),
])
def test_wilson_at_minimum_denominator(numerator, threshold, expected):
    assert (evaluation.interval(numerator, 100)[0] >= threshold) == expected
