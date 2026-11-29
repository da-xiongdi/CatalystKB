import json, uuid
from pathlib import Path
from catalystkb.contracts import *
p=Path('artifacts/K0/K0-02/proposal/tests/K0/fixtures/members.jsonl')
ms=[Member.model_validate_json(s) for s in p.read_text(encoding='utf8').splitlines()]
def get(t): return next(m for m in ms if m.record_type==t)
def ref(m): return Ref(record_type=m.record_type,id=m.id,revision_id=m.revision_id)
def change(m, **kw):
 d=m.model_dump(mode='json'); d['payload'].update(kw); return Member.model_validate(d)
def replace(rows,old,new): return [new if x==old else x for x in rows]
def probe(name, fn):
 try: print(name, 'ACCEPTED', fn())
 except Exception as e: print(name, 'REJECTED',type(e).__name__,str(e))
probe('no FieldEvidence',lambda: bool(validate_closure([m for m in ms if m.record_type!='FieldEvidence'])))
probe('no ClaimEvidence',lambda: bool(validate_closure([m for m in ms if m.record_type!='ClaimEvidence'])))
pnt=get('ConditionPoint'); d=pnt.model_dump(mode='json'); d['id']=str(uuid.uuid4()); other=Member.model_validate(d)
inp=get('Observation'); moved=change(inp,point_ref=ref(other).model_dump(mode='json'))
rows=replace(ms,inp,moved)+[other]; out=[m for m in ms if m.record_type=='Observation'][3]; sources={m.id for m in ms if m.record_type=='SourceVersion'}
probe('cross-point derived design',lambda: design_eligible(rows,ref(out),sources,'2022-01-01'))
claim=get('Claim'); probe('reported_by_others no original source',lambda: bool(validate_closure(replace(ms,claim,change(claim,assertion_type='reported_by_others')))))
a=get('Asset'); probe('redistributable no payload',lambda: bool(validate_closure(replace(ms,a,change(a,access_mode='redistributable_payload')))))
print('fixture planned_temperature unit',pnt.parsed().planned_temperature.raw_unit)
print('fixture observations',[(m.parsed().stage,m.parsed().acquisition) for m in ms if m.record_type=='Observation'])
print('fixture derivation',get('Derivation').parsed().model_dump(mode='json'))
