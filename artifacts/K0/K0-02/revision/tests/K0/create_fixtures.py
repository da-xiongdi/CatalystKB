import json, uuid, hashlib
from pathlib import Path
p = Path(__file__).parent / 'fixtures'

def uid(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'synthetic:' + s))

def ref(t, s):
    return {'record_type': t, 'id': uid(t + s), 'revision_id': uid(t + s + 'r1')}

def member(t, s, payload):
    return dict(**ref(t, s), member_role='current', payload=payload)
r = ref
q = lambda n: dict(raw_literal=str(n), raw_unit='%', value_kind='exact', normalization_status='as_reported', value=str(n))
rows = [member('Source', 's', {'family': 'synthetic'}), member('SourceVersion', 'v', {'source_ref': r('Source', 's'), 'available_date': '2020-01-01'}), member('SourceVersion', 'other', {'source_ref': r('Source', 's'), 'available_date': '2021-01-01'}), member('Asset', 'si', {'source_version_ref': r('SourceVersion', 'v'), 'sha256': 'a' * 64, 'page_count': 3, 'provenance': 'synthetic_fixture', 'access_mode': 'authorized_resolver', 'metadata_authorized': True, 'reachable': True}), member('Evidence', 'e', {'locator_version': '1', 'asset_ref': r('Asset', 'si'), 'asset_sha256': 'a' * 64, 'fragments': [{'physical_page': 2, 'anchor_type': 'table', 'locator': 'T1 row 2'}, {'physical_page': 3, 'anchor_type': 'table', 'locator': 'T1 continued'}]})]
for i, b in enumerate(('b1', 'b2', None)):
    rows.append(member('Sample', str(i), {'source_version_ref': r('SourceVersion', 'v'), 'evidence_ref': r('Evidence', 'e'), 'source_name': 'synthetic sample', 'source_anchor': f'table row {i}', 'formulation': 'f', 'batch': b, 'batch_missing_reason': 'not_reported' if b is None else None}))
rows += [member('SampleState', 'state', {'sample_ref': r('Sample', '0'), 'state': 'fresh'}), member('ReactionTest', 'test', {'sample_state_ref': r('SampleState', 'state')}), member('ConditionPoint', 'p', {'reaction_test_ref': r('ReactionTest', 'test'), 'planned_temperature': dict(q(500), raw_unit='K'), 'temperature': dict(q(510), raw_unit='K'), 'field_availability': {'/planned_temperature': {'stage': 'design_time', 'value_origin': 'planned', 'evidence_ref': r('Evidence', 'e')}, '/temperature': {'stage': 'in_reaction', 'value_origin': 'measured', 'evidence_ref': r('Evidence', 'e')}}})]
for name, metric, den, stage, acq in [('a', 'conversion', 'carbon', 'in_reaction', 'reported'), ('b', 'selectivity', 'carbon', 'in_reaction', 'reported'), ('c', 'sty', None, 'in_reaction', 'reported'), ('d', 'yield', 'carbon', 'in_reaction', 'derived'), ('plan', 'planned_proxy', 'synthetic', 'design_time', 'derived')]:
    rows.append(member('MetricDefinition', name, {'name': metric, 'denominator': den, 'definition': 'synthetic example'}))
    rows.append(member('Observation', name, {'point_ref': r('ConditionPoint', 'p'), 'metric_ref': r('MetricDefinition', name), 'quantity': dict(q({'a': 20, 'b': 50, 'c': 2, 'd': 10, 'plan': 500}[name]), raw_unit='K' if name == 'plan' else '%'), 'window': 'w1', 'denominator': den, 'acquisition': acq, 'stage': stage, 'evidence_ref': r('Evidence', 'e')}))
rows += [member('Derivation', 'd', {'output_ref': r('Observation', 'd'), 'inputs': [{'input_ref': r('Observation', 'a'), 'field_path': '/quantity/value', 'role': 'conversion'}, {'input_ref': r('Observation', 'b'), 'field_path': '/quantity/value', 'role': 'selectivity'}], 'formula_id': 'carbon_yield_percent_v1'}), member('SourceDependency', 'x', {'target_ref': r('Observation', 'a'), 'source_version_ref': r('SourceVersion', 'other')}), member('Claim', 'support', {'source_version_ref': r('SourceVersion', 'v'), 'condition_status': 'unknown', 'condition_context': None, 'assertion_type': 'interpretation', 'evidence_ref': r('Evidence', 'e')}), member('Claim', 'oppose', {'source_version_ref': r('SourceVersion', 'v'), 'condition_status': 'unknown', 'condition_context': None, 'assertion_type': 'interpretation', 'evidence_ref': r('Evidence', 'e')}), member('ClaimEvidence', 'support', {'claim_ref': r('Claim', 'support'), 'evidence_ref': r('Evidence', 'e'), 'stance': 'support'}), member('ClaimEvidence', 'oppose', {'claim_ref': r('Claim', 'oppose'), 'evidence_ref': r('Evidence', 'e'), 'stance': 'oppose'}), member('Derivation', 'plan', {'output_ref': r('Observation', 'plan'), 'inputs': [{'input_ref': r('ConditionPoint', 'p'), 'field_path': '/planned_temperature', 'role': 'input'}], 'formula_id': 'synthetic_identity_v1'})] + [member('FieldEvidence', n, {'target_ref': r('Observation', n), 'field_path': '/quantity', 'evidence_ref': r('Evidence', 'e')}) for n in ('a', 'b', 'c', 'd', 'plan')] + [member('FieldEvidence', path, {'target_ref': r('ConditionPoint', 'p'), 'field_path': path, 'evidence_ref': r('Evidence', 'e')}) for path in ('/planned_temperature', '/temperature')]
data = ''.join((json.dumps(x, sort_keys=True) + '\n' for x in rows)).encode()
(p / 'members.jsonl').write_bytes(data)
vocab = {'version': '0.1-synthetic', 'stance': ['support', 'oppose', 'qualify', 'uncertain'], 'condition_status': ['explicit', 'descriptive', 'unknown', 'not_applicable']}
(p / 'vocab.json').write_text(json.dumps(vocab, sort_keys=True) + '\n', encoding='utf8')
files = []
for n in ('members.jsonl', 'vocab.json'):
    b = (p / n).read_bytes()
    files.append({'path': n, 'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b), 'lines': len(b.splitlines())})
(p / 'manifest.json').write_text(json.dumps({'release_id': uid('release'), 'purpose': 'synthetic_only', 'scope': 'synthetic_only', 'generated_at': '2026-11-29', 'contract_version': '0.1', 'vocabulary_version': '0.1-synthetic', 'files': files}, sort_keys=True) + '\n', encoding='utf8')
