"""Deterministic sampling from an explicitly supplied, pre-registered frame."""
import hashlib
import json
import re
from catalystkb.scopus_csv import normalize_doi as normalize_registered_doi


def normalize_doi(value):
    if not isinstance(value, str):
        raise ValueError('DOI must be text')
    value = normalize_registered_doi(value)
    if not value:
        raise ValueError('empty DOI')
    return value


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def sample(groups, excluded_dois, seed, cue_quotas, probability_size=400):
    """Return replayable allocation; quotas are ordered (cue, count) pairs.

    Each group value contains a 'cues' iterable. Caller freezes all parameters
    and confirms the frame and exclusions before invoking this function.
    """
    if not isinstance(seed, str) or not seed:
        raise ValueError('seed required')
    if type(probability_size) is not int or probability_size < 0:
        raise ValueError('invalid probability size')
    quotas = list(cue_quotas)
    if any(not isinstance(q, (tuple, list)) or len(q) != 2 or not isinstance(q[0], str) or not q[0] or type(q[1]) is not int or q[1] < 0 for q in quotas):
        raise ValueError('invalid cue quota')
    if len({q[0] for q in quotas}) != len(quotas):
        raise ValueError('duplicate cue quota')
    frame = {}
    for doi, entry in groups.items():
        key = normalize_doi(doi)
        if key in frame:
            raise ValueError('duplicate normalized DOI')
        cues = entry['cues']
        if isinstance(cues, (str, bytes)):
            raise ValueError('invalid cues')
        cues = tuple(cues)
        if any(not isinstance(c, str) or not c for c in cues):
            raise ValueError('invalid cues')
        frame[key] = sorted(set(cues))
    exclusions = sorted({normalize_doi(d) for d in excluded_dois})
    remaining = set(frame).difference(exclusions)
    def order(items, stream):
        return sorted(items, key=lambda d: (_digest([seed, stream, d]), d))
    if len(remaining) < probability_size:
        raise ValueError('insufficient eligible frame for probability sample')
    probability = order(remaining, 'probability')[:probability_size]
    remaining.difference_update(probability)
    challenge, shortfalls = [], {}
    for cue, quota in quotas:
        selected = order((d for d in remaining if cue in frame[d]), 'challenge/' + cue)[:quota]
        challenge.extend({'doi': d, 'allocation': cue} for d in selected)
        remaining.difference_update(selected)
        shortfalls[cue] = quota - len(selected)
    challenge_dois = [row['doi'] for row in challenge]
    if len(set(probability)) != probability_size or len(set(challenge_dois)) != len(challenge_dois) or set(probability) & set(challenge_dois) or (set(probability) | set(challenge_dois)) & set(exclusions):
        raise ValueError('sampling invariant failed')
    return {'version': 'lp04-sampling-2.0', 'seed': seed, 'probability_size': probability_size,
            'cue_quotas': [list(q) for q in quotas], 'frame_sha256': _digest(frame),
            'exclusions_sha256': _digest(exclusions), 'eligible_count': len(frame.keys() - set(exclusions)),
            'sets': {'probability': [{'doi': d, 'allocation': 'probability'} for d in probability], 'challenge': challenge},
            'shortfalls': shortfalls}


def cues_for_text(title, abstract):
    """Return deterministic bibliographic cues, never scientific judgments."""
    if any(v is not None and not isinstance(v, str) for v in (title, abstract)):
        raise ValueError('title and abstract must be text or None')
    text = ' '.join(v or '' for v in (title, abstract)).casefold()
    # Whitespace normalization makes punctuation variants explicit and reproducible.
    words = re.sub(r'[^a-z0-9]+', ' ', text).strip()
    has = lambda pattern: bool(re.search(pattern, words))
    methanol = has(r'\bmethanol\b')
    co = bool(re.search(r'\bco\b|\bcarbon monoxide\b', re.sub(r'\bco produc\w*\b', '', words)))
    copper = has(r'\bcu\b|\bcopper\b')
    cues = set()
    if methanol and co and has(r'\bco produc\w*\b|\bcoproduc\w*\b'):
        cues.add('co_coproduction')
    if methanol and (has(r'\bco intermediate\w*\b|\bcarbon monoxide intermediate\w*\b') or has(r'\bformate\w*\b')):
        cues.add('co_pathway')
    if methanol and has(r'\brwgs\b|\breverse water gas shift\b'):
        cues.add('target_rwgs')
    if methanol and has(r'\b(?:low|zero|poor|negligible)\b(?:\s+\w+){0,3}\s+selectivit\w*\b|\bselectivit\w*\b(?:\s+\w+){0,3}\s+(?:low|zero|poor|negligible)\b'):
        cues.add('low_selectivity')
    if methanol and has(r'\bdft\b|\bdensity functional theory\b|\bmicrokinetic\w*\b'):
        cues.add('theory')
    if has(r'\btwo\s+(?:step|stage)\w*\b|\b(?:tandem|cascade|sequential)\b'):
        cues.add('staged')
    if has(r'\bsyngas\b|\bsynthesis gas\b|\bmixed feed\b|\bco\s+co2\b|\bco2\s+co\b'):
        cues.add('mixed_feed')
    if copper and has(r'\bcomparison\w*\b|\bcompared\b|\bseries\b'):
        cues.add('multi_system')
    if copper and has(r'\bpromot\w*\b|\bactive sites?\b'):
        cues.add('copper_role')
    if has(r'\b(?:photo|electro|biocatal)\w*\b'):
        cues.add('nonthermal')
    return sorted(cues)


