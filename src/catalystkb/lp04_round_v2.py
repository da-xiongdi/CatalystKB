"""Read-only LP-02 frame verification and deterministic LP-04 V2 construction."""
import hashlib
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from catalystkb.literature import LiteratureRegistry
from catalystkb.literature_pool import ScopusIntake
from catalystkb.lp04_sampling_v2 import cues_for_text, normalize_doi, sample
from catalystkb.screening import CONTRACT_VERSION_V2, fingerprint, freeze_doi


def _bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _load(path, expected):
    raw = Path(path).read_bytes()
    if _sha(raw) != expected:
        raise ValueError('input fingerprint mismatch')
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError('duplicate JSON key')
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=unique)


def build(registry_dir, old_manifest_path, old_sha256, exclusions_path, exclusions_sha256,
          seed, quotas, probability_size=400):
    with tempfile.TemporaryDirectory(prefix="catalystkb-lp04-", dir=Path(registry_dir)) as temporary:
        source_registry = LiteratureRegistry(Path(registry_dir))
        snapshot = Path(temporary) / "registry.sqlite3"
        with closing(source_registry._connect(write=False)) as source, closing(sqlite3.connect(snapshot)) as target:
            source.backup(target)
        return _build_snapshot(Path(temporary), old_manifest_path, old_sha256, exclusions_path, exclusions_sha256, seed, quotas, probability_size)


def _build_snapshot(registry_dir, old_manifest_path, old_sha256, exclusions_path, exclusions_sha256, seed, quotas, probability_size):
    old = _load(old_manifest_path, old_sha256)
    ledger = _load(exclusions_path, exclusions_sha256)
    if ledger['source_manifest_sha256'] != old_sha256:
        raise ValueError('ledger source fingerprint mismatch')
    frame = old['groups']
    prior = set()
    for group in ('development', 'probability', 'challenge'):
        ids = [normalize_doi(row['doi']) for row in old['sets'][group]]
        listed = [normalize_doi(d) for d in ledger['prior_sets'][group]]
        if len(set(ids)) != len(ids) or set(ids) != set(listed) or len(set(listed)) != len(listed) or prior.intersection(ids):
            raise ValueError('prior set mismatch')
        prior.update(ids)
    additional_list = [normalize_doi(d) for d in ledger['additional_k1_conservative']]
    additional = set(additional_list)
    if len(additional) != len(additional_list) or additional & prior:
        raise ValueError('invalid additional exclusions')
    excluded = prior | additional
    counts = ledger['counts']
    if (counts['population'] != len(frame) or counts['prior_sets_union'] != len(prior)
        or counts['additional_k1'] != len(additional) or counts['candidate_upper_bound'] != len(frame) - len(excluded)
        or not excluded <= set(frame)):
        raise ValueError('ledger counts mismatch')
    intake = ScopusIntake(LiteratureRegistry(Path(registry_dir)))
    candidates, snapshots, k1 = {}, {}, set()
    for doi, previous in sorted(frame.items()):
        if normalize_doi(doi) != doi:
            raise ValueError('noncanonical frame DOI')
        record = intake.doi(doi, details=True)
        sources = [{key: row[key] for key in ('batch_sha256', 'row_number', 'disposition', 'document_type')} | {'row_sha256': fingerprint(row['values'])} for row in record['sources']]
        if sources != previous['sources'] or record['k1_doi_matches'] != previous['screening_input']['k1_doi_matches']:
            raise ValueError('source or K1 mismatch')
        if record['k1_doi_matches']:
            k1.add(doi)
        frozen = freeze_doi(record, contract_version=CONTRACT_VERSION_V2).model_dump(mode='json', by_alias=True)
        cues = set()
        for row in record['sources']:
            if row['disposition'] == 'ELIGIBLE':
                cues.update(cues_for_text(row['values'].get('Title'), row['values'].get('Abstract')))
        for version in frozen['versions']:
            del version['fields']
        if frozen['versions']:
            candidates[doi] = {'cues': sorted(cues)}
            snapshots[doi] = frozen
    if not k1 <= excluded:
        raise ValueError('K1 exposure missing from exclusions')
    allocation = sample(candidates, excluded, seed, quotas, probability_size)
    selected = {row['doi'] for rows in allocation['sets'].values() for row in rows}
    code = {p.name: _sha(p.read_bytes()) for p in (Path(__file__), Path(__file__).with_name('lp04_sampling_v2.py'), Path(__file__).with_name('screening.py'))}
    return {'version': 'lp04-round-2.0', 'contract_version': CONTRACT_VERSION_V2,
            'inputs': {'old_manifest_sha256': old_sha256, 'exclusions_sha256': exclusions_sha256},
            'code_sha256': code, 'allocation': allocation,
            'groups': {doi: {'cues': candidates[doi]['cues'], 'screening_input': snapshots[doi]} for doi in sorted(selected)}}


def freeze(destination, **kwargs):
    result = build(**kwargs)
    path = Path(destination)
    path.mkdir(parents=False, exist_ok=False)
    try:
        with (path / 'manifest.json').open('xb') as stream:
            stream.write(_bytes(result))
    except BaseException:
        # Preserve partial output as evidence; never overwrite it.
        raise
    return _sha(_bytes(result))


# Preregistered builder used for the already-frozen first 3D round.
_REGISTERED_BUILDER_SHA256 = '92137175299cef3fb9dad2c883addef8cee331999b52a14b0ca78ae18b9a0b08'


def verify(destination, *, registered_builder_sha256=None, **kwargs):
    saved = (Path(destination) / 'manifest.json').read_bytes()
    rebuilt = build(**kwargs)
    if registered_builder_sha256 is not None:
        if registered_builder_sha256 != _REGISTERED_BUILDER_SHA256:
            raise ValueError('unregistered historical builder')
        stored = json.loads(saved)
        if stored.get('code_sha256', {}).get('lp04_round_v2.py') != registered_builder_sha256:
            raise ValueError('historical builder mismatch')
        rebuilt['code_sha256']['lp04_round_v2.py'] = registered_builder_sha256
    expected = _bytes(rebuilt)
    if saved != expected:
        raise ValueError('round replay mismatch')
    return _sha(expected)
