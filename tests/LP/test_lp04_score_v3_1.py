import copy,hashlib,json
import pytest
from catalystkb.lp04_score_v3_1 import run

def digest(b): return hashlib.sha256(b).hexdigest()
@pytest.fixture
def files(tmp_path):
 m=[{'id':str(i),'group':'probability' if i<400 else 'challenge','version_digest':str(i)} for i in range(450)]
 docs={'members':m,'reference':[r|{'reference':'relevant','boundaries':[]} for r in m],'prediction':[r|{'prediction':'include'} for r in m]}
 return tmp_path,docs

def write(p,docs):
 hashes={}
 for k,v in docs.items():
  b=json.dumps(v).encode(); (p/f'v3_1_{k}.json').write_bytes(b); hashes[k]=digest(b)
 b=json.dumps({'files':hashes,'sample_sha256':'sample','config_sha256':'config'}).encode(); (p/'v3_1_scoring_seal.json').write_bytes(b); return digest(b)

def test_good(files):
 p,d=files; assert run(p,write(p,d))['groups']['probability']['recall']['numerator']==400

def test_bytes_and_seal(files):
 p,d=files; h=write(p,d); (p/'v3_1_reference.json').write_text('[]');
 with pytest.raises(ValueError): run(p,h)
 with pytest.raises(ValueError): run(p,'bad')

@pytest.mark.parametrize('case',['version','group','duplicate','missing'])
def test_bad_membership(files,case):
 p,d=files
 if case=='version': d['reference'][0]['version_digest']='wrong'
 if case=='group': d['prediction'][0]['group']='challenge'
 if case=='duplicate': d['members'][1]=copy.deepcopy(d['members'][0])
 if case=='missing': d['reference'].pop(); d['prediction'].pop()
 with pytest.raises(ValueError): run(p,write(p,d))
