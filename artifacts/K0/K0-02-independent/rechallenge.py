import uuid
from pathlib import Path
from catalystkb.contracts import *
p=Path('artifacts/K0/K0-02/revision/tests/K0/fixtures/members.jsonl')
ms=[Member.model_validate_json(s) for s in p.read_text(encoding='utf8').splitlines()]
def get(t,i=0): return [m for m in ms if m.record_type==t][i]
def ref(m): return Ref(record_type=m.record_type,id=m.id,revision_id=m.revision_id)
def change(m,**kw):
 d=m.model_dump(mode='json');d['payload'].update(kw);return Member.model_validate(d)
def replace(rows,old,new): return [new if x==old else x for x in rows]
def probe(name,fn):
 try: print(name,'ACCEPTED',bool(fn()))
 except Exception as e: print(name,'REJECTED',type(e).__name__,str(e).splitlines()[0])
probe('baseline',lambda: validate_closure(ms))
probe('no FieldEvidence',lambda: validate_closure([m for m in ms if m.record_type!='FieldEvidence']))
probe('no ClaimEvidence',lambda: validate_closure([m for m in ms if m.record_type!='ClaimEvidence']))
pnt=get('ConditionPoint');d=pnt.model_dump(mode='json');d['id']=str(uuid.uuid4()); other=Member.model_validate(d);edges=[]
for edge in [m for m in ms if m.record_type=='FieldEvidence' and m.parsed().target_ref==ref(pnt)]:
 d=edge.model_dump(mode='json');d['id']=str(uuid.uuid4());d['payload']['target_ref']=ref(other).model_dump(mode='json');edges.append(Member.model_validate(d))
inp=get('Observation');probe('cross-point',lambda:validate_closure(replace(ms,inp,change(inp,point_ref=ref(other).model_dump(mode='json')))+[other]+edges))
claim=get('Claim');probe('reported_by_others missing original',lambda: validate_closure(replace(ms,claim,change(claim,assertion_type='reported_by_others'))))
a=get('Asset');probe('redistributable no payload',lambda: validate_closure(replace(ms,a,change(a,access_mode='redistributable_payload'))))
metric=get('MetricDefinition');probe('fake conversion metric',lambda:validate_closure(replace(ms,metric,change(metric,name='methane_selectivity'))))
der=get('Derivation'); entries=der.parsed().model_dump(mode='json')['inputs'];entries[1]['input_ref']=entries[0]['input_ref'];out=get('Observation',3);q=out.parsed().quantity.model_dump(mode='json');q['value']='4';q['raw_literal']='4';probe('same observation twice as two roles',lambda:validate_closure(replace(replace(ms,der,change(der,inputs=entries)),out,change(out,quantity=q))))
q=inp.parsed().quantity.model_dump(mode='json');q['value_kind']='lt';q['raw_literal']='<20';probe('bounded input treated as exact',lambda:validate_closure(replace(ms,inp,change(inp,quantity=q))))
dep=get('SourceDependency'); quoted=change(claim,assertion_type='reported_by_others'); same=change(dep,target_ref=ref(claim).model_dump(mode='json'),source_version_ref=claim.parsed().source_version_ref.model_dump(mode='json')); rows=replace(replace(ms,claim,quoted),dep,same);probe('reported claim owner as original',lambda:claim_sources_allowed(rows,ref(claim),{m.id for m in ms if m.record_type=='SourceVersion'},'2022-01-01'))
d=pnt.model_dump(mode='json');d['payload']['field_availability']['/planned_temperature']['evidence_ref']['id']=str(uuid.uuid4());probe('availability dangling evidence',lambda:validate_closure(replace(ms,pnt,Member.model_validate(d))))
for label,updates in [('planned unit percent',{'raw_unit':'%'}),('planned upper bound',{'value_kind':'lt'})]:
 data=pnt.model_dump(mode='json');data['payload']['planned_temperature'].update(updates);probe(label,lambda:validate_closure(replace(ms,pnt,Member.model_validate(data))))
