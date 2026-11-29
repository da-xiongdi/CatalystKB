import hashlib, json, sqlite3, uuid
from pathlib import Path
import pytest
from pydantic import ValidationError
from catalystkb.contracts import *
P = Path(__file__).parent / 'fixtures'

def load():
    return [Member.model_validate_json(s) for s in (P / 'members.jsonl').read_text(encoding='utf8').splitlines()]

def ref(m):
    return Ref(record_type=m.record_type, id=m.id, revision_id=m.revision_id)

def get(ms, t, i=0):
    return [m for m in ms if m.record_type == t][i]

def change(m, **kw):
    d = m.model_dump(mode='json')
    d['payload'].update(kw)
    return Member.model_validate(d)

def replace(ms, old, new):
    return [new if m == old else m for m in ms]

def test_package_and_revision_closure():
    manifest = Manifest.model_validate_json((P / 'manifest.json').read_text())
    for f in manifest.files:
        data = (P / f.path).read_bytes()
        assert (len(data), len(data.splitlines()), hashlib.sha256(data).hexdigest()) == (f.bytes, f.lines, f.sha256)
    ms = load()
    validate_closure(ms)
    old = get(ms, 'Sample')
    d = old.model_dump(mode='json')
    d['revision_id'] = str(uuid.uuid4())
    d['member_role'] = 'dependency_only'
    historical = Member.model_validate(d)
    validate_closure(ms + [historical])
    with pytest.raises(ValueError):
        validate_closure([m for m in ms if m != old])
    with pytest.raises(ValidationError):
        Ref(record_type='Sample', id='bad', revision_id='bad')
    with pytest.raises(ValidationError):
        change(get(ms, 'Claim'), arbitrary=3)

def test_quantity_and_candidates():
    for kind, values in [('exact', {'value': '0'}), ('missing', {'missing_reason': 'not_reported'}), ('range', {'lower': '1', 'upper': '2'}), ('lt', {'value': '0.1'}), ('below_detection', {'missing_reason': 'unknown'})]:
        Quantity(raw_literal=kind, raw_unit='%', value_kind=kind, normalization_status='as_reported', **values)
    with pytest.raises(ValidationError):
        Quantity(raw_literal='?', value_kind='missing', normalization_status='as_reported', value=0)
    ms = load()
    ev = get(ms, 'Evidence')
    asset = get(ms, 'Asset')
    sv = get(ms, 'SourceVersion')
    ire = IREvidence(evidence_id=ev.id, asset_ref=ref(asset), asset_sha256='a' * 64, locator_version='1', fragments=ev.parsed().fragments)
    ir = IR(source_version_ref=ref(sv), evidence=(ire,))
    for channel, payload in [('knowledge', {'predicate': 'effect', 'condition_status': 'unknown', 'condition_context': None, 'stance': 'oppose'}), ('experiment', {'point_ref': ref(get(ms, 'ConditionPoint')).model_dump(), 'metric': 'conversion', 'quantity': {'raw_literal': '0', 'value_kind': 'exact', 'normalization_status': 'as_reported', 'value': 0}})]:
        c = Candidate(channel=channel, source_version_ref=ref(sv), evidence_ids=(ev.id,), payload=payload)
        validate_candidate(ir, c)
        with pytest.raises(ValueError):
            validate_candidate(ir, c.model_copy(update={'evidence_ids': (uuid.uuid4(),)}))
    with pytest.raises(ValidationError):
        IR(source_version_ref=ref(asset), evidence=(ire,))

def test_yield_and_evidence_gates():
    ms = load()
    validate_closure(ms)
    a = get(ms, 'Observation', 0)
    d = get(ms, 'Observation', 3)
    assert a.parsed().quantity.value == 20 and d.parsed().quantity.value == 10
    for replacement in (change(a, window='other'), change(a, quantity=dict(a.parsed().quantity.model_dump(mode='json'), value='21'))):
        with pytest.raises(ValueError):
            validate_closure(replace(ms, a, replacement))
    metric = get(ms, 'MetricDefinition', 0)
    with pytest.raises(ValueError):
        validate_closure(replace(ms, metric, change(metric, denominator='other')))
    for typ in ('FieldEvidence', 'ClaimEvidence', 'Derivation'):
        item = get(ms, typ)
        with pytest.raises(ValueError):
            validate_closure([m for m in ms if m != item])
    asset = get(ms, 'Asset')
    with pytest.raises(ValueError):
        validate_closure(replace(ms, asset, change(asset, reachable=False)))

def test_planned_field_and_source_gates():
    ms = load()
    out = ref(get(ms, 'Observation', 4))
    sources = {m.id for m in ms if m.record_type == 'SourceVersion'}
    assert design_eligible(ms, out, sources, '2022-01-01')
    point = get(ms, 'ConditionPoint')
    data = point.model_dump(mode='json')
    data['payload']['field_availability']['/planned_temperature']['stage'] = 'unknown'
    with pytest.raises(ValueError):
        design_eligible(replace(ms, point, Member.model_validate(data)), out, sources, '2022-01-01')
    data['payload']['field_availability']['/planned_temperature']['stage'] = 'post_reaction'
    with pytest.raises(ValueError):
        design_eligible(replace(ms, point, Member.model_validate(data)), out, sources, '2022-01-01')
    with pytest.raises(ValueError):
        design_eligible(ms, ref(get(ms, 'Observation', 3)), sources, '2022-01-01')
    dep = get(ms, 'SourceDependency')
    claim = get(ms, 'Claim')
    indirect = change(dep, target_ref=ref(get(ms, 'SourceVersion')).model_dump(mode='json'))
    amended = replace(ms, dep, indirect)
    assert claim_sources_allowed(amended, ref(claim), sources, '2022-01-01')
    with pytest.raises(ValueError):
        claim_sources_allowed(amended, ref(claim), {get(ms, 'SourceVersion').id}, '2022-01-01')

def test_sqlite_from_contract_fixture():
    ms = load()
    validate_closure(ms)
    db = sqlite3.connect(':memory:')
    db.executescript('create table sample(id text, formulation text, batch text); create table obs(point text, metric text, denominator text, window text, value text); create table claim(condition_status text, stance text);')
    for m in ms:
        p = m.parsed()
        if m.record_type == 'Sample':
            db.execute('insert into sample values (?,?,?)', (str(m.id), p.formulation, p.batch))
        if m.record_type == 'Observation':
            metric = next((x.parsed() for x in ms if x.ref() == (p.metric_ref.record_type, p.metric_ref.id, p.metric_ref.revision_id)))
            db.execute('insert into obs values (?,?,?,?,?)', (str(p.point_ref.id), metric.name, p.denominator, p.window, str(p.quantity.value)))
        if m.record_type == 'ClaimEvidence':
            claim = next((x.parsed() for x in ms if x.ref() == (p.claim_ref.record_type, p.claim_ref.id, p.claim_ref.revision_id)))
            db.execute('insert into claim values (?,?)', (claim.condition_status, p.stance))
    assert db.execute("select count(*),count(distinct batch) from sample where formulation='f'").fetchone() == (3, 2)
    assert db.execute("select count(distinct metric) from obs where window='w1'").fetchone()[0] == 5
    assert db.execute("select count(*) from obs where metric='sty' and denominator is not null").fetchone()[0] == 0
    assert db.execute("select count(distinct stance) from claim where condition_status='unknown'").fetchone()[0] == 2
    from decimal import Decimal
    rows = db.execute("select metric,value from obs where metric in ('conversion','selectivity','yield') and denominator='carbon' and window='w1'").fetchall()
    values = {name: Decimal(value) for name, value in rows}
    assert values['conversion'] * values['selectivity'] / Decimal(100) == values['yield'] == Decimal(10)

def test_referenced_history_and_condition_evidence():
    ms = load()
    sample = get(ms, 'Sample')
    state = get(ms, 'SampleState')
    prior = sample.model_dump(mode='json')
    prior['revision_id'] = str(uuid.uuid4())
    prior['member_role'] = 'dependency_only'
    prior = Member.model_validate(prior)
    changed = change(state, sample_ref=ref(prior).model_dump(mode='json'))
    replay = replace(ms, state, changed) + [prior]
    validate_closure(replay)
    with pytest.raises(ValueError):
        validate_closure([m for m in replay if m != prior])
    point = get(ms, 'ConditionPoint')
    edge = next((m for m in ms if m.record_type == 'FieldEvidence' and m.parsed().target_ref == ref(point)))
    with pytest.raises(ValueError):
        validate_closure([m for m in ms if m != edge])

def test_different_point_rejected():
    ms = load()
    point = get(ms, 'ConditionPoint')
    a = get(ms, 'Observation')
    data = point.model_dump(mode='json')
    data['id'] = str(uuid.uuid4())
    data['revision_id'] = str(uuid.uuid4())
    other = Member.model_validate(data)
    extra = []
    for edge in [m for m in ms if m.record_type == 'FieldEvidence' and m.parsed().target_ref == ref(point)]:
        d = edge.model_dump(mode='json')
        d['id'] = str(uuid.uuid4())
        d['revision_id'] = str(uuid.uuid4())
        d['payload']['target_ref'] = ref(other).model_dump(mode='json')
        extra.append(Member.model_validate(d))
    with pytest.raises(ValueError):
        validate_closure(replace(ms, a, change(a, point_ref=ref(other).model_dump(mode='json'))) + [other] + extra)

def test_challenge_reported_claim_and_payload():
    ms = load()
    claim = get(ms, 'Claim')
    asset = get(ms, 'Asset')
    quoted = change(claim, assertion_type='reported_by_others')
    with pytest.raises(ValueError):
        validate_closure(replace(ms, claim, quoted))
    with pytest.raises(ValidationError):
        change(asset, access_mode='redistributable_payload')
    dep = get(ms, 'SourceDependency')
    sourced = change(dep, target_ref=ref(claim).model_dump(mode='json'))
    amended = replace(replace(ms, claim, quoted), dep, sourced)
    sources = {m.id for m in ms if m.record_type == 'SourceVersion'}
    assert claim_sources_allowed(amended, ref(claim), sources, '2022-01-01')
    with pytest.raises(ValueError):
        claim_sources_allowed(amended, ref(claim), {get(ms, 'SourceVersion').id}, '2022-01-01')

def test_conditions_and_sample_identity():
    ms = load()
    samples = [m.parsed() for m in ms if m.record_type == 'Sample']
    assert len({x.source_anchor for x in samples}) == 3 and len({x.source_name for x in samples}) == 1
    assert condition_matches('explicit', '500 K', '500 K')
    assert not condition_matches('explicit', '500 K', '510 K')
    assert not condition_matches('unknown', None, '500 K')
    assert not condition_matches('not_applicable', None, '500 K')
    bad = change(get(ms, 'Sample'), source_version_ref=ref(get(ms, 'SourceVersion', 1)).model_dump(mode='json'))
    with pytest.raises(ValueError):
        validate_closure(replace(ms, get(ms, 'Sample'), bad))
    with pytest.raises(ValidationError):
        KnowledgeCandidate(predicate='x', condition_status='explicit', condition_context=None, stance='support')


def test_yield_rejects_role_alias_and_invalid_percentage():
    ms=load()
    derivation=get(ms,'Derivation')
    data=derivation.model_dump(mode='json')
    data['payload']['inputs'][1]['input_ref']=data['payload']['inputs'][0]['input_ref']
    with pytest.raises(ValueError):
        validate_closure(replace(ms,derivation,Member.model_validate(data)))
    a=get(ms,'Observation',0)
    for value,kind,status in [('101','exact','as_reported'),('20','approx','as_reported'),('20','exact','normalized')]:
        quantity=a.parsed().quantity.model_dump(mode='json')
        quantity.update(value=value,value_kind=kind,normalization_status=status)
        with pytest.raises(ValueError):
            validate_closure(replace(ms,a,change(a,quantity=quantity)))
    metric=get(ms,'MetricDefinition',0)
    with pytest.raises(ValueError):
        validate_closure(replace(ms,metric,change(metric,name='selectivity')))


def test_availability_refs_identity_and_evidence_dependencies():
    ms=load(); point=get(ms,'ConditionPoint'); data=point.model_dump(mode='json')
    data['payload']['field_availability']['/planned_temperature']['evidence_ref']['revision_id']=str(uuid.uuid4())
    with pytest.raises(ValueError): validate_closure(replace(ms,point,Member.model_validate(data)))
    data=point.model_dump(mode='json'); data['payload']['planned_temperature']['raw_unit']='%'
    with pytest.raises(ValueError): validate_closure(replace(ms,point,Member.model_validate(data)))
    claim=get(ms,'Claim'); asset=get(ms,'Asset'); dep=get(ms,'SourceDependency'); sources={m.id for m in ms if m.record_type=='SourceVersion'}
    indirect=change(dep,target_ref=ref(asset).model_dump(mode='json'))
    amended=replace(ms,dep,indirect)
    assert claim_sources_allowed(amended,ref(claim),sources,'2022-01-01')
    with pytest.raises(ValueError): claim_sources_allowed(amended,ref(claim),{get(ms,'SourceVersion').id},'2022-01-01')


def test_reported_claim_cannot_cite_itself_as_original():
    ms=load(); claim=get(ms,'Claim'); dep=get(ms,'SourceDependency')
    quoted=change(claim,assertion_type='reported_by_others')
    same=change(dep,target_ref=ref(claim).model_dump(mode='json'),source_version_ref=ref(get(ms,'SourceVersion')).model_dump(mode='json'))
    with pytest.raises(ValueError): validate_closure(replace(replace(ms,claim,quoted),dep,same))
