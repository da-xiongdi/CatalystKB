import hashlib
import json
import pytest
from catalystkb import lp04_round_v2 as mod


def write_json(path, obj):
    raw = json.dumps(obj).encode()
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def test_round_freeze_replay_and_tamper(tmp_path, monkeypatch):
    records = {}
    groups = {}
    for i in range(5):
        doi = f'10.1234/{i}'
        row = {'batch_sha256': 'b', 'row_number': i, 'disposition': 'ELIGIBLE', 'document_type': 'Article', 'values': {'Title': 'Methanol DFT', 'Abstract': None}}
        records[doi] = {'doi': doi, 'sources': [row], 'k1_doi_matches': []}
        groups[doi] = {'sources': [{k: row[k] for k in ('batch_sha256', 'row_number', 'disposition', 'document_type')} | {'row_sha256': mod.fingerprint(row['values'])}], 'screening_input': {'k1_doi_matches': []}}
    old = {'groups': groups, 'sets': {'development': [{'doi': '10.1234/0', 'allocation': 'x'}], 'probability': [], 'challenge': []}}
    old_path = tmp_path / 'old.json'
    old_sha = write_json(old_path, old)
    ledger = {'source_manifest_sha256': old_sha, 'prior_sets': {'development': ['10.1234/0'], 'probability': [], 'challenge': []}, 'additional_k1_conservative': [], 'counts': {'population': 5, 'prior_sets_union': 1, 'additional_k1': 0, 'candidate_upper_bound': 4}}
    ledger_path = tmp_path / 'ledger.json'
    ledger_sha = write_json(ledger_path, ledger)
    class Intake:
        def __init__(self, registry): pass
        def doi(self, doi, details): return records[doi]
    class Frozen:
        def model_dump(self, **kwargs):
            return {'versions': [{'fields': {'Title': 'Methanol DFT', 'Abstract': None}, 'identity': {'input_sha256': 'hash'}}]}
    monkeypatch.setattr(mod, 'ScopusIntake', Intake)
    monkeypatch.setattr(mod, 'freeze_doi', lambda record, contract_version: Frozen())
    kwargs = dict(registry_dir=tmp_path, old_manifest_path=old_path, old_sha256=old_sha, exclusions_path=ledger_path, exclusions_sha256=ledger_sha, seed='s', quotas=[('theory', 1)], probability_size=2)
    monkeypatch.setattr(mod, 'build', mod._build_snapshot)
    freeze_stub = mod.freeze
    destination = tmp_path / 'round'
    digest = freeze_stub(destination, **kwargs)
    assert mod.verify(destination, **kwargs) == digest
    data = json.loads((destination / 'manifest.json').read_text(encoding='utf-8'))
    assert len(data['groups']) == 3 and '10.1234/0' not in data['groups']
    assert 'Methanol' not in json.dumps(data)
    with pytest.raises(FileExistsError): mod.freeze(destination, **kwargs)
    (destination / 'manifest.json').write_text('{}')
    with pytest.raises(ValueError, match='replay'): mod.verify(destination, **kwargs)
    records['10.1234/1']['sources'][0]['values']['Title'] = 'changed'
    with pytest.raises(ValueError, match='source or K1'): mod.build(**kwargs)


def test_real_sqlite_snapshot_and_all_eligible_cues(tmp_path):
    import importlib.util
    from pathlib import Path
    from catalystkb.screening import freeze_doi, CONTRACT_VERSION
    spec = importlib.util.spec_from_file_location('synthetic_screening_tests', Path(__file__).with_name('test_screening.py'))
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    pool, add = fixture.intake.__wrapped__(tmp_path)
    add([['10.1234/a', 'Article', 'Methanol DFT', '', '2020', 'Fixture']])
    add([['10.1234/a', 'Article', 'Photocatalytic methanol', '', '2021', 'Fixture']])
    record = pool.doi('10.1234/a', details=True)
    sources = [{k: row[k] for k in ('batch_sha256', 'row_number', 'disposition', 'document_type')} | {'row_sha256': mod.fingerprint(row['values'])} for row in record['sources']]
    previous = freeze_doi(record, contract_version=CONTRACT_VERSION).model_dump(mode='json', by_alias=True)
    for version in previous['versions']:
        del version['fields']
    old = {'groups': {'10.1234/a': {'sources': sources, 'screening_input': previous}}, 'sets': {'development': [], 'probability': [], 'challenge': []}}
    old_path = tmp_path / 'old.json'; old_sha = write_json(old_path, old)
    ledger = {'source_manifest_sha256': old_sha, 'prior_sets': {'development': [], 'probability': [], 'challenge': []}, 'additional_k1_conservative': [], 'counts': {'population': 1, 'prior_sets_union': 0, 'additional_k1': 0, 'candidate_upper_bound': 1}}
    ledger_path = tmp_path / 'ledger.json'; ledger_sha = write_json(ledger_path, ledger)
    kwargs = dict(registry_dir=pool.registry.directory, old_manifest_path=old_path, old_sha256=old_sha, exclusions_path=ledger_path, exclusions_sha256=ledger_sha, seed='s', quotas=[], probability_size=1)
    result = mod.build(**kwargs)
    assert result['groups']['10.1234/a']['cues'] == ['nonthermal', 'theory']
    assert 'Photocatalytic' not in json.dumps(result)
    assert mod.freeze(tmp_path / 'output', **kwargs) == mod.verify(tmp_path / 'output', **kwargs)


def test_registered_builder_compatibility_is_narrow(tmp_path, monkeypatch):
    old_hash = mod._REGISTERED_BUILDER_SHA256
    rebuilt = {'code_sha256': {'lp04_round_v2.py': 'new', 'screening.py': 'same'}, 'rows': [1]}
    monkeypatch.setattr(mod, 'build', lambda **kwargs: json.loads(json.dumps(rebuilt)))
    old = {'code_sha256': {'lp04_round_v2.py': old_hash, 'screening.py': 'same'}, 'rows': [1]}
    (tmp_path / 'manifest.json').write_bytes(mod._bytes(old))
    with pytest.raises(ValueError, match='replay'):
        mod.verify(tmp_path)
    assert mod.verify(tmp_path, registered_builder_sha256=old_hash) == mod._sha(mod._bytes(old))
    with pytest.raises(ValueError, match='unregistered'):
        mod.verify(tmp_path, registered_builder_sha256='wrong')
    old['rows'] = [2]
    (tmp_path / 'manifest.json').write_bytes(mod._bytes(old))
    with pytest.raises(ValueError, match='replay'):
        mod.verify(tmp_path, registered_builder_sha256=old_hash)


def test_snapshot_stays_in_registry_and_cleans_up(tmp_path, monkeypatch):
    import sqlite3
    from catalystkb.literature import LiteratureRegistry, REGISTRY_ID
    registry = tmp_path / 'private'; registry.mkdir()
    with sqlite3.connect(registry / 'registry.sqlite3') as db:
        db.execute(f'PRAGMA application_id={REGISTRY_ID}')
    def check(directory, *args):
        assert directory.parent == registry
        assert (directory / 'registry.sqlite3').exists()
        raise ValueError('synthetic failure')
    monkeypatch.setattr(mod, '_build_snapshot', check)
    with pytest.raises(ValueError, match='synthetic failure'):
        mod.build(registry, None, None, None, None, 's', [], 0)
    assert list(registry.iterdir()) == [registry / 'registry.sqlite3']
