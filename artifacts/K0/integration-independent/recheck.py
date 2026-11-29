import pathlib, subprocess, shutil, json, hashlib, sys
B=pathlib.Path('artifacts/K0/integration-independent/recheck'); B.mkdir(exist_ok=True)
F=pathlib.Path('tests/offline/fixtures'); U=['uv','run','--offline','--no-sync']; C=U+['catalystkb']
def call(args, expect):
 p=subprocess.run(args,capture_output=True,text=True); print('COMMAND:',subprocess.list2cmdline(args),'EXIT:',p.returncode,'STDOUT:',p.stdout,'STDERR:',p.stderr); assert p.returncode==expect; return p
def files(p): return {str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() for x in p.rglob('*') if x.is_file()}
def run(f,o,ir=None): return call(C+['offline-run','--fixture',str(f),'--ir',str(ir or f/'ir.json'),'--output',str(o)],0)
print('PYTHON',sys.executable,'LOCK',hashlib.sha256(pathlib.Path('uv.lock').read_bytes()).hexdigest())
call(U+['python','-m','pytest','-q'],0)
a=B/'a'; b=B/'b'; run(F,a); run(F,b); before=files(a); run(F,a); assert before==files(a)==files(b); print('REPLAY IDENTICAL',len(before),'files',json.dumps(before,sort_keys=True))
call(C+['validate-preview',str(a)],0); call(C+['validate',str(a/'package')],0)
f=B/'fixture'; shutil.copytree(F,f); v=f/'vocab.json'; o=json.loads(v.read_text()); o['synthetic_note']='independent revision'; v.write_text(json.dumps(o)); run(f,B/'modified')
m1=json.loads((a/'package/manifest.json').read_text()); m2=json.loads((B/'modified/package/manifest.json').read_text()); print('RELEASE IDS',m1['release_id'],m2['release_id']); assert m1['release_id']!=m2['release_id']
p=f/'provider.json'; o=json.loads(p.read_text()); o['experiment'].append(o['experiment'][0]); p.write_text(json.dumps(o)); d=B/'duplicate'; run(f,d); rejected=(d/'rejected.jsonl').read_bytes(); rows=[json.loads(x) for x in rejected.splitlines()]; print('REJECTED',rows); assert len(rows)==1 and rows[0]['ordinal']==1 and 'duplicate' in rows[0]['error']; assert len((d/'candidates.jsonl').read_bytes().splitlines())==2; call(C+['validate-preview',str(d)],0)
(d/'rejected.jsonl').write_bytes(rejected+b'corrupt\n'); call(C+['validate-preview',str(d)],1); (d/'rejected.jsonl').unlink(); call(C+['validate-preview',str(d)],1); (d/'rejected.jsonl').write_bytes(rejected)
j=B/'junction'; shutil.copytree(a,j); target=(B/'junction-vocab').resolve(); shutil.move(j/'package/vocab',target); link=(j/'package/vocab').resolve(); call(['cmd','/c','mklink','/J',str(link),str(target)],0); print('JUNCTION',link.is_junction(),link.is_symlink()); assert link.is_junction(); call(C+['validate-preview',str(j)],1)
ir=json.loads((F/'ir.json').read_text()); ir['evidence'][0]['fragments'][0]['physical_page']=999; bad=B/'bad-ir.json'; bad.write_text(json.dumps(ir)); p=call(C+['offline-run','--fixture',str(F),'--ir',str(bad),'--output',str(B/'bad')],1); e=json.loads(p.stderr); print('ERROR JSON',e); assert e['command']=='offline-run' and e['code'] and e['detail']; assert not (B/'bad').exists()
print('ALL ASSERTIONS PASSED')
