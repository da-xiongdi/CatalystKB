import json, shutil, subprocess, hashlib, pathlib, sys
base=pathlib.Path('artifacts/K0/integration-independent')
fixture=base/'fixture-mod'; shutil.copytree('tests/offline/fixtures',fixture,dirs_exist_ok=True)
v=fixture/'vocab.json'; obj=json.loads(v.read_text(encoding='utf8')); obj['synthetic_note']='independent revision'; v.write_text(json.dumps(obj),encoding='utf8')
def cmd(*args):
 p=subprocess.run(['uv','run','--offline','--no-sync','catalystkb',*map(str,args)],capture_output=True,text=True); print('CMD',*args,'EXIT',p.returncode,'OUT',p.stdout,'ERR',p.stderr)
cmd('offline-run','--fixture',fixture,'--ir',fixture/'ir.json','--output',base/'run-mod')
for run in ['run','run-mod']:
 p=base/run/'package'/'manifest.json'; data=p.read_bytes(); o=json.loads(data); print(run,'release_id',o['release_id'],'manifest sha256',hashlib.sha256(data).hexdigest())
(base/'run'/'rejected.jsonl').write_text('tampered\n',encoding='utf8')
cmd('validate-preview',base/'run')
p=fixture/'provider.json'; obj=json.loads(p.read_text(encoding='utf8')); obj['experiment'].append(obj['experiment'][0]); p.write_text(json.dumps(obj),encoding='utf8')
cmd('offline-run','--fixture',fixture,'--ir',fixture/'ir.json','--output',base/'duplicate')
print('python',sys.executable,'lock sha256',hashlib.sha256(pathlib.Path('uv.lock').read_bytes()).hexdigest())
