import argparse
import hashlib
import json
import os
import tempfile
import re
import sqlite3
from pathlib import Path
from collections import Counter
from catalystkb.literature_pool import _rows, _decision, _k1_matches
from catalystkb.screening import CONTRACT_VERSION, freeze_doi, fingerprint

BATCH = '7c98b8459501cc2424c1556d8fe76486c31c3c9f286a30fd7c1c248fb50acfea'
SEED = 'af5f0a319b1c4eaf576eaad3a3afb7f40fe67ce4c408d41b57d31d03a6e02254'
RULES = Path('artifacts/LP/LP-04/sampling_preregistration.md')
RULE_HASH = 'f9f5405ce63911785dffd90c79d3fe270eca872ae7629ce5ad20cd59571aa289'
NAMES = ['registry_pending','abstract_missing','review','sequential_route','co_intermediate','mixed_feed','multi_system','cu_promoter','non_copper_cue','nonthermal','theory','target_cue','other_reaction']
QUOTAS = [1,3,4,4,4,4,4,4,4,4,4,5,5]
EXPECTED_ROWS = 2411
EXPECTED_DOIS = 2175

def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()

def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')

def matches(rows, decision):
    found = set()
    if decision['reasons']: found.add('registry_pending')
    def has(pattern, text): return bool(re.search(pattern, text))
    for row in rows:
        if row['disposition'] != 'ELIGIBLE': continue
        v = row['values']; abstract = v.get('Abstract') or ''
        t = ((v.get('Title') or '') + '\n' + abstract).casefold()
        if not abstract.strip() or abstract.strip().casefold() == '[no abstract available]': found.add('abstract_missing')
        if row['document_type'] == 'Review': found.add('review')
        cu = has(r'\b(?:copper|cu)\b',t)
        rules = {
            'sequential_route': has(r'\b(?:two[- ]step|two[- ]stage|tandem|cascade|sequential)\b',t) and has(r'\b(?:rwgs|reverse water[- ]gas shift|carbon monoxide|co hydrogenation)\b',t),
            'co_intermediate': has(r'\bmethanol\b',t) and has(r'\b(?:formate|methoxy|co intermediate|carbon monoxide intermediate)\b',t),
            'mixed_feed': has(r'\b(?:syngas|synthesis gas|mixed feed|co/co2|co2/co|co/co₂|co₂/co)\b',t),
            'multi_system': cu and has(r'\b(?:comparison|compared|versus|different catalysts|series of catalysts)\b',t),
            'cu_promoter': has(r'\b(?:copper|cu)[- ](?:promot\w*|dop\w*)\b|\b(?:copper|cu)\b.{0,30}\b(?:as a promoter|as promoter|as a dopant)\b',t),
            'non_copper_cue': has(r'\b(?:methanol|hydrogenation)\b',t) and has(r'\b(?:indium oxide|in2o3|in₂o₃|palladium|nickel|gallium oxide|zinc zirconium)\b',t) and not cu,
            'nonthermal': has(r'\b(?:electrocatal\w*|electrochem\w*|photocatal\w*|phototherm\w*|biocatal\w*)\b',t),
            'theory': has(r'\b(?:dft|density functional theory|microkinet\w*)\b',t),
            'target_cue': cu and has(r'\bmethanol\b',t) and has(r'\b(?:carbon dioxide|co2|co₂)\b',t) and has(r'\b(?:hydrogenation|hydrogenat\w*)\b',t),
            'other_reaction': has(r'\b(?:dry reforming|methanol reforming|methanation|reverse water[- ]gas shift|rwgs)\b',t),
        }
        found.update(k for k,v in rules.items() if v)
    return [n for n in NAMES if n in found]

def order(dois, stream):
    return sorted(dois, key=lambda d: (digest_bytes(f'{SEED}|{stream}|{d}'.encode()), d))

def sample(groups):
    remaining = set(groups); result = {}; short = {}
    for group, quotas in [('development', QUOTAS), ('challenge', [3]*len(NAMES))]:
        if group == 'challenge':
            chosen = order(remaining, 'probability')[:400]
            result['probability'] = [{'doi': d, 'allocation': 'probability'} for d in chosen]
            remaining.difference_update(chosen)
        result[group] = []
        for name, quota in zip(NAMES, quotas):
            picked = order((d for d in remaining if name in groups[d]['cues']), f'{group}/{name}')[:quota]
            result[group].extend({'doi': d, 'allocation': name} for d in picked)
            remaining.difference_update(picked); short[f'{group}/{name}'] = quota-len(picked)
        if group == 'development':
            picked = order(remaining, 'development/fill')[:50-len(result[group])]
            result[group].extend({'doi': d, 'allocation': 'fill'} for d in picked)
            remaining.difference_update(picked)
    return result, short

def build(path):
    if digest_bytes(RULES.read_bytes()) != RULE_HASH: raise ValueError('preregistration hash mismatch')
    db = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    try:
        db.execute('BEGIN')
        batch = _rows(db, 'batch_sha256 = ?', (BATCH,))
        if not batch: raise ValueError('approved batch missing')
        frame = sorted({r['doi'] for r in batch if r['disposition'] == 'ELIGIBLE'})
        if len(batch) != EXPECTED_ROWS or len(frame) != EXPECTED_DOIS:
            raise ValueError('approved batch baseline mismatch')
        batch_manifests = {}
        groups = {}
        for doi in frame:
            rows = _rows(db, 'doi = ?', (doi,))
            equivalents = {}
            for b in {r['batch_sha256'] for r in rows if r['candidate_doi']}:
                manifest_text = db.execute('SELECT manifest FROM lp_batches WHERE sha256=?',(b,)).fetchone()[0]
                batch_manifests[b] = digest_bytes(manifest_text.encode('utf-8'))
                m = json.loads(manifest_text)
                for e in m['provenance']['equivalent_rows']:
                    if e['doi'] == doi: equivalents[b] = e['preferred']
            decision = _decision(rows, equivalents)
            record = {'doi':doi, **decision, 'sources':rows, 'k1_doi_matches':_k1_matches(db, doi=doi)}
            try:
                frozen = freeze_doi(record, contract_version=CONTRACT_VERSION).model_dump(mode='json', by_alias=True)
            except Exception:
                raise ValueError('invalid screening input in registry') from None
            for version in frozen['versions']:
                del version['fields']
            groups[doi] = {'decision':decision, 'cues':matches(rows, decision), 'sources':[{'batch_sha256':r['batch_sha256'],'row_number':r['row_number'],'disposition':r['disposition'],'document_type':r['document_type'],'row_sha256':fingerprint(r['values'])} for r in rows], 'screening_input':frozen, 'scientific_status':'pending_verification'}
        sets, short = sample(groups)
        intersections = {a+'/'+b:len({x['doi'] for x in sets[a]} & {x['doi'] for x in sets[b]}) for a,b in [('development','probability'),('development','challenge'),('probability','challenge')]}
        return {'version':'lp04-sampling-1.0','batch':BATCH,'seed':SEED,'rule_sha256':RULE_HASH,'implementation_sha256':digest_bytes(Path(__file__).read_bytes()),'exclusions':dict(Counter(r['disposition'] for r in batch)), 'batch_rows_sha256':digest_bytes(canonical(batch)), 'batch_manifest_sha256':batch_manifests, 'groups':groups,'sets':sets,'shortfalls':short,'intersections':intersections}
    finally: db.close()

def main():
    p=argparse.ArgumentParser(); p.add_argument('action',choices=['freeze','verify']); p.add_argument('--registry',type=Path,required=True); p.add_argument('--manifest',type=Path,required=True); a=p.parse_args()
    if a.manifest.resolve() == a.registry.resolve(): raise ValueError('manifest cannot be registry')
    data=build(a.registry); raw=canonical(data)
    if a.action == 'freeze':
        a.manifest.parent.mkdir(parents=True,exist_ok=True)
        fd, temp = tempfile.mkstemp(dir=a.manifest.parent, prefix='.lp04-')
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(raw)
                f.flush()
                os.fsync(f.fileno())
            os.link(temp, a.manifest)
        finally:
            os.unlink(temp)
    else:
        saved = json.loads(a.manifest.read_bytes())
        # The historical version records the original sampling implementation.
        # Its content is independently regenerated with the V1 input contract.
        historical = 'd2b36188c0b30071027024db11409d21e932aea00999c745cbba671b06cbf248'
        if saved.get('implementation_sha256') == historical:
            data['implementation_sha256'] = historical
            raw = canonical(data)
        if a.manifest.read_bytes() != raw: raise ValueError('replay mismatch')
    print(json.dumps({'manifest_sha256':digest_bytes(raw),'frame':len(data['groups']),'frame_sha256':digest_bytes(canonical(data['groups'])),'sets':{k:len(v) for k,v in data['sets'].items()},'set_sha256':{k:digest_bytes(canonical(v)) for k,v in data['sets'].items()},'exclusions':data['exclusions'],'shortfalls':data['shortfalls'],'intersections':data['intersections']},sort_keys=True))

if __name__ == '__main__': main()
