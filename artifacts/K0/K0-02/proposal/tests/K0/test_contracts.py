import hashlib, json, sqlite3, uuid
from pathlib import Path
import pytest
from pydantic import ValidationError
from catalystkb.contracts import *
P=Path(__file__).parent/'fixtures'
def load(): return [Member.model_validate_json(s) for s in (P/'members.jsonl').read_text(encoding='utf8').splitlines()]
def ref(m): return Ref(record_type=m.record_type,id=m.id,revision_id=m.revision_id)
def get(ms,t,i=0): return [m for m in ms if m.record_type==t][i]
def change(m, **kw):
 d=m.model_dump(mode='json'); d['payload'].update(kw); return Member.model_validate(d)
def replace(ms,old,new): return [new if m==old else m for m in ms]

def test_package_and_revision_closure():
 manifest=Manifest.model_validate_json((P/'manifest.json').read_text())
 for f in manifest.files:
  data=(P/f.path).read_bytes(); assert (len(data),len(data.splitlines()),hashlib.sha256(data).hexdigest())==(f.bytes,f.lines,f.sha256)
 ms=load(); validate_closure(ms)
 old=get(ms,'Sample'); d=old.model_dump(mode='json'); d['revision_id']=str(uuid.uuid4()); d['member_role']='dependency_only'; historical=Member.model_validate(d)
 validate_closure(ms+[historical])
 with pytest.raises(ValueError): validate_closure([m for m in ms if m!=old])
 with pytest.raises(ValidationError): Ref(record_type='Sample',id='bad',revision_id='bad')
 with pytest.raises(ValidationError): change(get(ms,'Claim'), arbitrary=3)

def test_quantity_and_candidates():
 for kind,values in [('exact',{'value':'0'}),('missing',{'missing_reason':'not_reported'}),('range',{'lower':'1','upper':'2'}),('lt',{'value':'0.1'}),('below_detection',{'missing_reason':'unknown'})]:
  Quantity(raw_literal=kind,raw_unit='%',value_kind=kind,normalization_status='as_reported',**values)
 with pytest.raises(ValidationError): Quantity(raw_literal='?',value_kind='missing',normalization_status='as_reported',value=0)
 ms=load(); ev=get(ms,'Evidence'); asset=get(ms,'Asset'); sv=get(ms,'SourceVersion')
 ire=IREvidence(evidence_id=ev.id,asset_ref=ref(asset),asset_sha256='a'*64,locator_version='1',fragments=ev.parsed().fragments)
 ir=IR(source_version_ref=ref(sv),evidence=(ire,))
 for channel,payload in [('knowledge',{'predicate':'effect','condition_status':'unknown','stance':'oppose'}),('experiment',{'point_ref':ref(get(ms,'ConditionPoint')).model_dump(),'metric':'conversion','quantity':{'raw_literal':'0','value_kind':'exact','normalization_status':'as_reported','value':0}})]:
  c=Candidate(channel=channel,source_version_ref=ref(sv),evidence_ids=(ev.id,),payload=payload); validate_candidate(ir,c)
  with pytest.raises(ValueError): validate_candidate(ir,c.model_copy(update={'evidence_ids':(uuid.uuid4(),)}))
 with pytest.raises(ValidationError): IR(source_version_ref=ref(asset),evidence=(ire,))

def test_si_and_indirect_and_derived():
 ms=load(); a=get(ms,'Asset');
 with pytest.raises(ValueError): validate_closure(replace(ms,a,change(a,reachable=False)))
 out=ref(get(ms,'Observation',3)); sources={m.id for m in ms if m.record_type=='SourceVersion'}
 assert design_eligible(ms,out,sources,"2022-01-01")
 with pytest.raises(ValueError): design_eligible(ms,out,set(),"2022-01-01")
 inp=get(ms,'Observation'); late=change(inp,stage='post_reaction')
 with pytest.raises(ValueError): design_eligible(replace(ms,inp,late),out,sources,"2022-01-01")
 der=get(ms,'Derivation'); cycle=change(der,inputs=[{'input_ref':out.model_dump(mode='json'),'field_path':'/quantity/value','role':'input'}])
 with pytest.raises(ValueError): design_eligible(replace(ms,der,cycle),out,sources,"2022-01-01")

def test_sqlite_from_contract_fixture():
 ms=load(); validate_closure(ms); db=sqlite3.connect(':memory:')
 db.executescript('create table sample(id text, formulation text, batch text); create table obs(point text, metric text, denominator text, window text, stage text); create table claim(condition_status text, stance text);')
 for m in ms:
  p=m.parsed()
  if m.record_type=='Sample': db.execute('insert into sample values (?,?,?)',(str(m.id),p.formulation,p.batch))
  if m.record_type=='Observation': db.execute('insert into obs values (?,?,?,?,?)',(str(p.point_ref.id),next(x.parsed().name for x in ms if x.ref()==(p.metric_ref.record_type,p.metric_ref.id,p.metric_ref.revision_id)),p.denominator,p.window,p.stage))
  if m.record_type=='ClaimEvidence':
   claim=next(x.parsed() for x in ms if x.ref()==(p.claim_ref.record_type,p.claim_ref.id,p.claim_ref.revision_id)); db.execute('insert into claim values (?,?)',(claim.condition_status,p.stance))
 assert db.execute("select count(*),count(distinct batch) from sample where formulation='f'").fetchone()==(3,2)
 assert db.execute("select count(distinct metric) from obs where window='w1'").fetchone()[0]==4
 assert db.execute("select count(*) from obs where metric='sty' and denominator is not null").fetchone()[0]==0
 assert db.execute("select count(distinct stance) from claim where condition_status='unknown'").fetchone()[0]==2
 assert db.execute("select count(*) from obs where stage='post_reaction'").fetchone()[0]==1


def test_field_availability_and_revision_failure():
 ms=load(); out=ref(get(ms,'Observation',3)); der=get(ms,'Derivation'); point=get(ms,'ConditionPoint'); sources={m.id for m in ms if m.record_type=='SourceVersion'}
 def variant(path):
  return change(der,inputs=[{'input_ref':ref(point).model_dump(mode='json'),'field_path':path,'role':'input'}])
 assert design_eligible(replace(ms,der,variant('/planned_temperature')),out,sources,'2022-01-01')
 with pytest.raises(ValueError): design_eligible(replace(ms,der,variant('/temperature')),out,sources,'2022-01-01')
 changed=point.model_dump(mode='json'); del changed['payload']['field_availability']['/planned_temperature']; point_missing=Member.model_validate(changed)
 with pytest.raises(ValueError): design_eligible(replace(replace(ms,point,point_missing),der,variant('/planned_temperature')),out,sources,'2022-01-01')
 d=der.model_dump(mode='json'); d['payload']['inputs'][0]['input_ref']['revision_id']=str(uuid.uuid4())
 with pytest.raises(ValueError): validate_closure(replace(ms,der,Member.model_validate(d)))
 with pytest.raises(ValueError): design_eligible(ms,out,sources,'2020-12-31')

def test_indirect_source_and_closed_inputs():
 ms=load(); out=ref(get(ms,'Observation',3)); sources={m.id for m in ms if m.record_type=='SourceVersion'}
 dep=get(ms,'SourceDependency'); indirect=change(dep,target_ref=ref(get(ms,'SourceVersion')).model_dump(mode='json'))
 amended=replace(ms,dep,indirect)
 assert design_eligible(amended,out,sources,'2022-01-01')
 with pytest.raises(ValueError): design_eligible(amended,out,{get(ms,'SourceVersion').id},'2022-01-01')
 der=get(ms,'Derivation'); obs=get(ms,'Observation')
 other_window=change(obs,window='w2')
 with pytest.raises(ValueError): design_eligible(replace(ms,obs,other_window),out,sources,'2022-01-01')
 with pytest.raises(ValueError): design_eligible([m for m in ms if m!=der],out,sources,'2022-01-01')
