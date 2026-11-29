import json
from pathlib import Path
import shutil
import subprocess
import sys
import pytest
from catalystkb.offline import decode, validate_package


def test_cli_build_and_replay(tmp_path):
    outputs = [tmp_path / 'one', tmp_path / 'two']
    for out in outputs:
        subprocess.run([sys.executable, '-m', 'catalystkb.cli', 'offline-run', '--output', str(out)], check=True)
        validate_package(out / 'package')
    for file in outputs[0].rglob('*'):
        if file.is_file():
            assert file.read_bytes() == (outputs[1] / file.relative_to(outputs[0])).read_bytes()
    from catalystkb.offline import run
    run(outputs[0])
    (outputs[0] / 'mapping.json').write_text('changed')
    with pytest.raises(FileExistsError):
        run(outputs[0])


def test_corrupt_missing_and_extra_rejected(tmp_path):
    from catalystkb.offline import run
    out = tmp_path / 'out'
    run(out)
    p = out / 'package' / 'assets.jsonl'
    original = p.read_bytes()
    p.write_bytes(original + b' ')
    with pytest.raises(ValueError): validate_package(out / 'package')
    p.unlink()
    with pytest.raises(ValueError): validate_package(out / 'package')
    p.write_bytes(original)
    (out / 'package' / 'extra').touch()
    with pytest.raises(ValueError): validate_package(out / 'package')


def test_duplicate_key_rejected():
    with pytest.raises(ValueError): decode('{"a":1,"a":2}')


def test_interruption_removes_staging(tmp_path, monkeypatch):
    import catalystkb.offline as offline
    def fail(_):
        raise RuntimeError('simulated interruption')
    monkeypatch.setattr(offline, 'validate_package', fail)
    with pytest.raises(RuntimeError, match='simulated interruption'):
        offline.run(tmp_path / 'out')
    assert list(tmp_path.iterdir()) == []

@pytest.mark.parametrize('channel', ['experiment', 'knowledge'])
def test_provider_capability_and_error(tmp_path, channel):
    from catalystkb.offline import run, MockProvider, FIXTURES
    class Provider(MockProvider):
        def extract(self, requested, ir):
            if requested == channel:
                raise RuntimeError('provider failed')
            return super().extract(requested, ir)
    provider = Provider(FIXTURES / 'provider.json')
    with pytest.raises(RuntimeError, match='provider failed'):
        run(tmp_path / 'error', provider=provider)
    provider.capabilities = {x for x in ('experiment', 'knowledge') if x != channel}
    with pytest.raises(ValueError, match='capability'):
        run(tmp_path / 'capability', provider=provider)
    assert list(tmp_path.iterdir()) == []

@pytest.mark.parametrize('channel', ['experiment', 'knowledge'])
def test_bad_candidates_are_isolated(tmp_path, channel):
    from catalystkb.offline import run, MockProvider, FIXTURES, validate_preview, encoded
    import copy
    class Provider(MockProvider):
        def extract(self, requested, ir):
            result = super().extract(requested, ir)
            if requested == channel:
                valid = json.loads(result[0]); missing = copy.deepcopy(valid); missing['evidence_ids'] = []
                wrong = copy.deepcopy(valid); wrong['evidence_ids'] = [str(ir.evidence[1 if channel == 'experiment' else 0].evidence_id)]
                malformed = copy.deepcopy(valid); malformed['payload'] = {'bad': True}
                result += [encoded(missing), encoded(wrong), encoded(malformed), b'{"channel":"experiment","channel":"knowledge"}']
            return result
    out = tmp_path / 'output'
    run(out, provider=Provider(FIXTURES / 'provider.json'))
    validate_preview(out)
    rejected = [json.loads(x) for x in (out / 'rejected.jsonl').read_text().splitlines()]
    assert len(rejected) == 4 and all(x['channel'] == channel for x in rejected)
    assert len((out / 'candidates.jsonl').read_text().splitlines()) == 2

@pytest.mark.parametrize('channel', ['experiment', 'knowledge'])
def test_network_attempt_blocked(tmp_path, channel):
    import socket
    from catalystkb.offline import run, MockProvider, FIXTURES
    before = socket.socket.connect
    class Provider(MockProvider):
        def extract(self, requested, ir):
            if requested == channel:
                socket.create_connection(('127.0.0.1', 9), timeout=0.1)
            return super().extract(requested, ir)
    with pytest.raises(RuntimeError, match='network access blocked'):
        run(tmp_path / 'out', provider=Provider(FIXTURES / 'provider.json'))
    assert socket.socket.connect is before
    assert not (tmp_path / 'out').exists()

@pytest.mark.parametrize('mutation', ['hash', 'page', 'wrong_asset'])
def test_ir_must_match_registered_assets(tmp_path, mutation):
    from catalystkb.offline import run, FIXTURES
    ir = json.loads((FIXTURES / 'ir.json').read_text())
    if mutation == 'hash': ir['evidence'][0]['asset_sha256'] = '0' * 64
    if mutation == 'page': ir['evidence'][0]['fragments'][0]['physical_page'] = 99
    if mutation == 'wrong_asset': ir['evidence'][0]['asset_ref'] = ir['evidence'][1]['asset_ref']
    path = tmp_path / 'ir.json'; path.write_text(json.dumps(ir))
    with pytest.raises(ValueError): run(tmp_path / 'out', ir_path=path)
    assert not (tmp_path / 'out').exists()

def test_preview_rejects_candidate_tampering(tmp_path):
    from catalystkb.offline import run, validate_preview
    out = tmp_path / 'out'; run(out)
    path = out / 'candidates.jsonl'
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    rows[0]['payload']['metric'] = 'wrong'
    path.write_text(''.join(json.dumps(x) + '\n' for x in rows))
    with pytest.raises(ValueError, match='mapping mismatch'): validate_preview(out)

def update_member_file(package, name, transform):
    import hashlib
    path = package / name
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    transform(rows)
    data = ''.join(json.dumps(x, sort_keys=True) + '\n' for x in rows).encode()
    path.write_bytes(data)
    manifest_path = package / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    entry = next(e for e in manifest['files'] if e['path'] == name)
    entry.update(bytes=len(data), lines=len(data.splitlines()), sha256=hashlib.sha256(data).hexdigest())
    manifest_path.write_text(json.dumps(manifest))

@pytest.mark.parametrize('field', ['metadata_authorized', 'reachable'])
def test_asset_rejected_even_with_rehashed_manifest(tmp_path, field):
    from catalystkb.offline import run, validate_package
    out = tmp_path / 'out'; run(out)
    def mutate(rows): rows[0]['payload'][field] = False
    update_member_file(out / 'package', 'assets.jsonl', mutate)
    with pytest.raises(ValueError): validate_package(out / 'package')

def test_historical_missing_reference_rejected_after_rehash(tmp_path):
    from catalystkb.offline import run, validate_package
    out = tmp_path / 'out'; run(out)
    def mutate(rows): rows[0]['revision_id'] = '00000000-0000-0000-0000-000000000001'
    update_member_file(out / 'package', 'materials.jsonl', mutate)
    with pytest.raises(ValueError): validate_package(out / 'package')

def test_manifest_path_and_vocabulary_version_rejected(tmp_path):
    from catalystkb.offline import run, validate_package
    out = tmp_path / 'out'; run(out)
    path = out / 'package/manifest.json'; manifest = json.loads(path.read_text())
    manifest['files'][0]['path'] = '../escape'
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError): validate_package(out / 'package')
    manifest['files'][0]['path'] = 'assets.jsonl'
    manifest['vocabulary_version'] = 'wrong'
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError): validate_package(out / 'package')


def test_duplicate_candidate_is_isolated_via_cli(tmp_path):
    from catalystkb.offline import FIXTURES, validate_preview

    fixture = tmp_path / 'fixture'
    shutil.copytree(FIXTURES, fixture)
    provider_path = fixture / 'provider.json'
    responses = json.loads(provider_path.read_bytes())
    valid = responses['experiment'][0]
    responses['experiment'] = [{'invalid': True}, valid, valid]
    provider_path.write_text(json.dumps(responses), encoding='utf-8')
    out = tmp_path / 'out'
    subprocess.run(
        [sys.executable, '-m', 'catalystkb.cli', 'offline-run', '--fixture', str(fixture),
         '--ir', str(fixture / 'ir.json'), '--output', str(out)],
        check=True,
    )
    validate_preview(out)
    assert len((out / 'candidates.jsonl').read_bytes().splitlines()) == 2
    rejected = [json.loads(line) for line in (out / 'rejected.jsonl').read_bytes().splitlines()]
    assert [row['ordinal'] for row in rejected] == [0, 2]
    assert 'duplicate candidate' in rejected[1]['error']


def test_preview_audits_rejections_and_inventory(tmp_path):
    from catalystkb.offline import run, validate_preview

    out = tmp_path / 'out'
    run(out)
    rejected = out / 'rejected.jsonl'
    rejected.write_text('{}\n', encoding='utf-8')
    with pytest.raises(ValueError, match='audit fingerprint'):
        validate_preview(out)
    rejected.unlink()
    with pytest.raises(ValueError, match='missing'):
        validate_preview(out)


def test_revisions_and_packages_can_be_replayed(tmp_path):
    from catalystkb.offline import FIXTURES, run, validate_preview

    older = tmp_path / 'older'
    run(older)
    previous_manifest = (older / 'package/manifest.json').read_bytes()
    fixture = tmp_path / 'fixture'
    shutil.copytree(FIXTURES, fixture)
    records_path = fixture / 'members.jsonl'
    records = [json.loads(line) for line in records_path.read_bytes().splitlines()]
    older_sample = next(row for row in records if row['record_type'] == 'Sample')
    older_sample['member_role'] = 'dependency_only'
    correction = {
        **older_sample,
        'revision_id': '00000000-0000-0000-0000-000000000041',
        'member_role': 'current',
        'payload': {**older_sample['payload'], 'batch': 'corrected-fixture-batch'},
    }
    records.append(correction)
    records_path.write_text(''.join(json.dumps(row) + '\n' for row in records), encoding='utf-8')
    newer = tmp_path / 'newer'
    run(newer, fixture)
    assert json.loads(previous_manifest)['release_id'] != json.loads(
        (newer / 'package/manifest.json').read_bytes()
    )['release_id']
    assert (older / 'package/manifest.json').read_bytes() == previous_manifest
    validate_preview(older)
    validate_preview(newer)
    current = [m for m in validate_package(newer / 'package') if str(m.revision_id) == correction['revision_id']]
    assert len(current) == 1
    assert current[0].parsed().batch == 'corrected-fixture-batch'


def test_invalid_ir_cli_error_is_structured(tmp_path):
    from catalystkb.offline import FIXTURES

    ir = json.loads((FIXTURES / 'ir.json').read_bytes())
    ir['evidence'][0]['fragments'][0]['physical_page'] = 0
    ir_path = tmp_path / 'invalid.json'
    ir_path.write_text(json.dumps(ir), encoding='utf-8')
    output = tmp_path / 'out'
    result = subprocess.run(
        [sys.executable, '-m', 'catalystkb.cli', 'offline-run', '--ir', str(ir_path),
         '--output', str(output)], capture_output=True, text=True,
    )
    assert result.returncode == 1
    error = json.loads(result.stderr)
    assert error['code'] == 'schema_validation'
    assert error['detail'][0]['loc'][-1] == 'physical_page'
    assert not output.exists()
