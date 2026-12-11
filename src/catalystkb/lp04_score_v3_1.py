"""LP-04 V3.1 offline sealed scoring adapter, version 1.0."""
import hashlib,json,sys
from collections import Counter
from pathlib import Path
from catalystkb.lp04_evaluation import _score,BOUNDARIES_V2

def digest(raw): return hashlib.sha256(raw).hexdigest()
def run(folder, seal_hash):
 folder=Path(folder); raw=(folder/'v3_1_scoring_seal.json').read_bytes()
 if digest(raw)!=seal_hash: raise ValueError('seal digest mismatch')
 seal=json.loads(raw); docs={}
 for key in ('members','reference','prediction'):
  raw=(folder/f'v3_1_{key}.json').read_bytes()
  if digest(raw)!=seal['files'][key]: raise ValueError('file digest mismatch')
  docs[key]=json.loads(raw)
 members=docs['members']
 if len(members)!=450 or Counter(r['group'] for r in members)!={'probability':400,'challenge':50}: raise ValueError('membership quota')
 if len({r['id'] for r in members})!=450 or len({r['version_digest'] for r in members})!=450: raise ValueError('duplicate membership')
 binding={'manifest_sha256':seal['files']['members'],'sample_version':'v3.1','sample_digest':seal['sample_sha256'],'configuration_digest':seal['config_sha256']}
 groups=_score(dict(binding,rows=members),binding['manifest_sha256'],dict(binding,rows=docs['reference']),dict(binding,rows=docs['prediction']),BOUNDARIES_V2,v2=True)
 gate={k: {'threshold':t,'meets':groups['probability'][k]['sufficient'] and groups['probability'][k]['ci95_wilson'][0]>=t} for k,t in [('recall',.95),('precision_judged',.90)]}
 return {'version':'lp04-v3.1-local-adapter-1.0','seal_sha256':seal_hash,'groups':groups,'gate':gate}
if __name__=='__main__': print(json.dumps(run(sys.argv[1],sys.argv[2]),indent=2,ensure_ascii=False))
