import json

import pytest

from catalystkb.lp04_predict_v2 import rehearse, sample_fingerprint
from catalystkb.screening import freeze_doi
from test_screening import intake, response


def manifest_args(sample, max_calls=2):
    import hashlib
    groups = {}
    for item in sample:
        compact = item.model_dump(mode='json', by_alias=True)
        for version in compact['versions']:
            del version['fields']
        groups[item.doi] = {'screening_input': compact, 'cues': []}
    obj = {'groups': groups, 'allocation': {'sets': {
        'probability': [{'doi': item.doi, 'allocation': 'probability'} for item in sample],
        'challenge': []}}}
    data = json.dumps(obj).encode()
    return {'manifest_bytes': data, 'manifest_sha256': hashlib.sha256(data).hexdigest(),
            'max_calls': max_calls, 'location_policy': None}

def test_synthetic_rehearsal_and_resume(tmp_path):
    pool, add = intake.__wrapped__(tmp_path)
    add([['10.1234/synthetic', 'Article', 'Synthetic', 'Synthetic thermal Cu methanol.', '2020', 'Fixture']])
    sample = [freeze_doi(pool.doi('10.1234/synthetic', details=True))]
    version = sample[0].versions[0]
    raw = response(version)
    raw['parts'][0].pop('route')
    fixtures = {version.identity.input_sha256: ['invalid', json.dumps(raw)]}
    digest = sample_fingerprint(sample)
    result = rehearse(tmp_path / 'run.sqlite', sample, fixtures, expected_sample_sha256=digest)
    assert len(result['attempts']) == 2
    assert result['attempts'][0]['error']
    assert result['attempts'][1]['raw'] == json.dumps(raw)
    assert result['snapshot']['provider']['config']['actual_backend'] == 'synthetic_mock'
    assert rehearse(tmp_path / 'run.sqlite', sample, fixtures, expected_sample_sha256=digest) == result
    with pytest.raises(ValueError, match='fingerprint'):
        rehearse(tmp_path / 'other.sqlite', sample, fixtures, expected_sample_sha256='0' * 64)
    assert not (tmp_path / 'other.sqlite').exists()


@pytest.mark.parametrize('use_location_hints', [False, True])
def test_codex_subprocess_stub_and_identity(tmp_path, use_location_hints):
    from types import SimpleNamespace
    from catalystkb import lp04_location_review
    from catalystkb.lp04_predict_v2 import run_codex, EVIDENCE_CLARIFICATION
    pool, add = intake.__wrapped__(tmp_path)
    add([['10.1234/synthetic', 'Article', 'Synthetic', 'Synthetic thermal Cu methanol.', '2020', 'Fixture']])
    sample = [freeze_doi(pool.doi('10.1234/synthetic', details=True))]
    version = sample[0].versions[0]
    raw = response(version)
    raw['parts'][0].pop('route')
    options = manifest_args(sample)
    prompt_check = EVIDENCE_CLARIFICATION
    if use_location_hints:
        part = raw['parts'][0]
        citation = {'field': 'Abstract', 'quote': 'Synthetic thermal Cu methanol.', 'location': 'sentence 1'}
        part['scope'] = [citation]
        for name in lp04_location_review.FINDINGS:
            part[name]['evidence'] = [citation]
        options['location_policy'] = lp04_location_review.VERSION
        prompt_check = lp04_location_review.PROMPT
    binary = tmp_path / 'codex-stub.exe'
    binary.write_bytes(b'synthetic executable')
    calls = []
    def invoke(command, **kwargs):
        calls.append(command)
        assert 'Synthetic thermal Cu methanol.' not in str(command)
        assert b'Synthetic thermal Cu methanol.' in kwargs['input']
        assert prompt_check.encode() in kwargs['input']
        assert command[command.index('--model') + 1] == 'gpt-6-luna'
        assert 'model_reasoning_effort=high' in command
        message = json.dumps(raw)
        events = [{'type': 'item.completed', 'item': {'type': 'agent_message', 'text': message}},
                  {'type': 'turn.completed', 'usage': {'input_tokens': 12}}]
        return SimpleNamespace(returncode=0, stdout=('\n'.join(map(json.dumps, events))).encode(), stderr=b'')
    digest = sample_fingerprint(sample)
    result = run_codex(tmp_path / 'codex.sqlite', sample, expected_sample_sha256=digest,
                       executable=binary, invoke=invoke, **options)
    assert len(calls) == 1
    import sqlite3
    with sqlite3.connect(tmp_path / 'codex.sqlite') as db:
        snapshot = json.loads(db.execute('SELECT snapshot FROM run').fetchone()[0])
    assert prompt_check in snapshot['prompt']
    assert result['events'][1][1]['outcome']['usage'] == {'input_tokens': 12}
    assert result['events'][-1][0] == 'complete'
    from catalystkb.lp04_evaluation import _prediction_run
    import hashlib

    manifest = json.loads(options['manifest_bytes'])
    selected = {doi: {'group': 'probability', 'snapshot': group['screening_input']}
                for doi, group in manifest['groups'].items()}
    path = tmp_path / 'codex.sqlite'
    _, replayed, _ = _prediction_run(path, hashlib.sha256(path.read_bytes()).hexdigest(), result['run_id'],
                                     options['manifest_sha256'], selected)
    assert replayed[sample[0].doi]['status'] == 'include'
    assert run_codex(tmp_path / 'codex.sqlite', sample, expected_sample_sha256=digest,
                     executable=binary, invoke=invoke, **options) == result
    assert len(calls) == 1
    with pytest.raises(ValueError, match='identity mismatch'):
        run_codex(tmp_path / 'codex.sqlite', sample, expected_sample_sha256=digest,
                  executable=binary, invoke=invoke, max_attempts=3, **options)


def test_interrupted_attempt_is_counted_and_resume_validates_identity(tmp_path):
    from types import SimpleNamespace
    from catalystkb.lp04_predict_v2 import run_codex
    pool, add = intake.__wrapped__(tmp_path)
    add([['10.1234/resume', 'Article', 'Synthetic', 'Synthetic thermal Cu methanol.', '2020', 'Fixture']])
    sample = [freeze_doi(pool.doi('10.1234/resume', details=True))]
    version = sample[0].versions[0]
    binary = tmp_path / 'stub.exe'
    binary.write_bytes(b'stub')
    digest = sample_fingerprint(sample)
    kwargs = dict(expected_sample_sha256=digest, executable=binary, **manifest_args(sample))
    def interrupted(*args, **kw):
        raise KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        run_codex(tmp_path / 'run.sqlite', sample, invoke=interrupted, **kwargs)
    bad = response(version)
    bad['parts'][0].pop('route')
    bad['identity']['doi'] = '10.1234/wrong'
    def bad_response(*args, **kw):
        events = [{'type': 'item.completed', 'item': {'type': 'agent_message', 'text': json.dumps(bad)}},
                  {'type': 'turn.completed', 'usage': {'input_tokens': 5}}]
        return SimpleNamespace(returncode=0, stdout=('\n'.join(map(json.dumps, events))).encode(), stderr=b'')
    result = run_codex(tmp_path / 'run.sqlite', sample, invoke=bad_response, **kwargs)
    assert [kind for kind, _ in result['events']] == ['started', 'started', 'finished', 'complete']
    assert result['events'][2][1]['outcome']['error'].startswith('invalid_response')
    assert result['events'][-1][1]['results'][0]['status'] == 'failed'


def test_manifest_binding_and_global_budget_across_resume(tmp_path):
    import hashlib
    from types import SimpleNamespace
    from catalystkb.lp04_predict_v2 import run_codex
    pool, add = intake.__wrapped__(tmp_path)
    add([['10.1234/one', 'Article', 'Synthetic', 'Synthetic abstract one.', '2020', 'Fixture'],
         ['10.1234/two', 'Article', 'Synthetic', 'Synthetic abstract two.', '2020', 'Fixture']])
    sample = [freeze_doi(pool.doi(f'10.1234/{key}', details=True)) for key in ('one', 'two')]
    binary = tmp_path / 'stub.exe'
    binary.write_bytes(b'stub')
    digest = sample_fingerprint(sample)
    options = manifest_args(sample, max_calls=1)
    calls = []
    def invoke(command, **kw):
        calls.append(command)
        schema = json.loads(__import__('pathlib').Path(command[command.index('--output-schema') + 1]).read_text(encoding='utf-8'))
        assert schema['title'] == 'ScreeningResponseV2'
        raise KeyboardInterrupt()
    path = tmp_path / 'budget.sqlite'
    with pytest.raises(KeyboardInterrupt):
        run_codex(path, sample, expected_sample_sha256=digest, executable=binary, invoke=invoke, **options)
    resumed = run_codex(path, sample, expected_sample_sha256=digest, executable=binary, invoke=invoke, **options)
    assert resumed['status'] == 'budget_exhausted'
    assert len(calls) == 1
    assert [event[0] for event in resumed['events']] == ['started']
    with pytest.raises(ValueError, match='identity mismatch'):
        run_codex(path, sample, expected_sample_sha256=digest, executable=binary, invoke=invoke,
                  **manifest_args(sample, max_calls=2))
    manifest = json.loads(options['manifest_bytes'])
    del manifest['groups'][sample[0].doi]['screening_input']['versions'][0]['source_sha256']
    altered = json.dumps(manifest).encode()
    with pytest.raises(ValueError, match='snapshot mismatch'):
        run_codex(tmp_path / 'bad.sqlite', sample, expected_sample_sha256=digest, executable=binary,
                  invoke=invoke, manifest_bytes=altered, manifest_sha256=hashlib.sha256(altered).hexdigest(), max_calls=1)
    assert not (tmp_path / 'bad.sqlite').exists()


def test_service_limit_stops_batch_and_preserves_started_budget(tmp_path):
    from types import SimpleNamespace
    from catalystkb.lp04_predict_v2 import run_codex
    pool, add = intake.__wrapped__(tmp_path)
    add([['10.1234/one', 'Article', 'Synthetic', 'Synthetic one.', '2020', 'Fixture'],
         ['10.1234/two', 'Article', 'Synthetic', 'Synthetic two.', '2020', 'Fixture']])
    sample = [freeze_doi(pool.doi(f'10.1234/{key}', details=True)) for key in ('one', 'two')]
    binary = tmp_path / 'stub.exe'
    binary.write_bytes(b'stub')
    calls = []
    def limited(*args, **kwargs):
        calls.append(1)
        events = [{'type': 'error', 'message': 'usage limit reached'},
                  {'type': 'turn.failed', 'error': {'message': 'usage limit reached'}}]
        return SimpleNamespace(returncode=1, stdout=('\n'.join(map(json.dumps, events))).encode(), stderr=b'')
    path = tmp_path / 'run.sqlite'
    kwargs = dict(expected_sample_sha256=sample_fingerprint(sample), executable=binary,
                  invoke=limited, **manifest_args(sample, max_calls=1))
    result = run_codex(path, sample, **kwargs)
    assert result['status'] == 'service_limit'
    assert [kind for kind, _ in result['events']] == ['started', 'finished']
    assert result['events'][1][1]['outcome']['error'] == 'service_limit'
    assert run_codex(path, sample, **kwargs)['status'] == 'budget_exhausted'
    assert len(calls) == 1


@pytest.mark.parametrize('event', [
    3,
    {'type': 'item.started', 'item': 'not-an-object'},
    {'type': 'item.completed', 'item': None},
    {'type': 'item.started', 'item': {'type': 'command_execution'}},
    {'type': 'item.updated', 'item': {'type': 'mcp_tool_call'}},
    {'type': 'turn.failed', 'error': {'message': 'failed'}},
    {'type': 'error', 'message': 'failed'},
])
def test_invalid_events_are_recorded_and_retried(tmp_path, event, capsys):
    from types import SimpleNamespace
    from catalystkb.lp04_predict_v2 import run_codex
    pool, add = intake.__wrapped__(tmp_path)
    add([['10.1234/events', 'Article', 'Synthetic', 'Synthetic abstract.', '2020', 'Fixture']])
    sample = [freeze_doi(pool.doi('10.1234/events', details=True))]
    binary = tmp_path / 'stub.exe'
    binary.write_bytes(b'stub')
    calls = []
    def invoke(*args, **kw):
        calls.append(1)
        records = [event, {'type': 'turn.completed', 'usage': {'input_tokens': 3}}]
        return SimpleNamespace(returncode=0, stdout=('\n'.join(map(json.dumps, records))).encode(), stderr=b'')
    result = run_codex(tmp_path / 'events.sqlite', sample, expected_sample_sha256=sample_fingerprint(sample),
                       executable=binary, invoke=invoke, **manifest_args(sample))
    assert len(calls) == 2
    outcomes = [data['outcome'] for kind, data in result['events'] if kind == 'finished']
    assert len(outcomes) == 2 and all('error' in outcome and outcome['error_detail'] for outcome in outcomes)
    assert capsys.readouterr().out == ''
    assert result['events'][-1][1]['results'][0]['status'] == 'failed'


def test_windows_user_proxy_config_is_forwarded(monkeypatch):
    import os
    import sys
    from types import SimpleNamespace
    from catalystkb.lp04_predict_v2 import _codex_environment
    class Key:
        def __enter__(self): return self
        def __exit__(self, *args): return False
    values = {'ProxyServer': 'http=private-proxy:8080;https=secure-proxy:8443', 'ProxyEnable': 1}
    fake = SimpleNamespace(HKEY_CURRENT_USER=object(), OpenKey=lambda *args: Key(),
                           QueryValueEx=lambda key, name: (values[name], None))
    monkeypatch.setitem(sys.modules, 'winreg', fake)
    monkeypatch.setattr(os, 'name', 'nt')
    monkeypatch.delenv('HTTP_PROXY', raising=False)
    monkeypatch.delenv('HTTPS_PROXY', raising=False)
    result = _codex_environment()
    assert result['HTTPS_PROXY'] == 'http://secure-proxy:8443'
    assert result['HTTP_PROXY'] == 'http://private-proxy:8080'
    assert result['OTEL_SDK_DISABLED'] == 'true'


@pytest.mark.parametrize('failure', ['open', 'enable', 'server'])
def test_proxy_registry_failure_preserves_environment(monkeypatch, failure):
    import os
    import sys
    from types import SimpleNamespace
    from catalystkb.lp04_predict_v2 import _codex_environment
    class Key:
        def __enter__(self): return self
        def __exit__(self, *args): return False
    def open_key(*args):
        if failure == 'open': raise FileNotFoundError()
        return Key()
    def query(key, name):
        if (failure, name) in {('enable', 'ProxyEnable'), ('server', 'ProxyServer')}:
            raise FileNotFoundError()
        return ({'ProxyEnable': 1, 'ProxyServer': 'http=fixture:123'}[name], None)
    monkeypatch.setitem(sys.modules, 'winreg', SimpleNamespace(HKEY_CURRENT_USER=object(), OpenKey=open_key, QueryValueEx=query))
    monkeypatch.setattr(os, 'name', 'nt')
    monkeypatch.setenv('HTTP_PROXY', 'inherited-http')
    monkeypatch.setenv('HTTPS_PROXY', 'inherited-https')
    env = _codex_environment()
    assert env['HTTP_PROXY'] == 'inherited-http'
    assert env['HTTPS_PROXY'] == 'inherited-https'


def test_proxy_environment_overrides_registry(monkeypatch):
    import os
    import sys
    from types import SimpleNamespace
    from catalystkb.lp04_predict_v2 import _codex_environment
    class Key:
        def __enter__(self): return self
        def __exit__(self, *args): return False
    fake = SimpleNamespace(HKEY_CURRENT_USER=object(), OpenKey=lambda *args: Key(),
        QueryValueEx=lambda key, name: ({'ProxyEnable': 1, 'ProxyServer': 'fixture:123'}[name], None))
    monkeypatch.setitem(sys.modules, 'winreg', fake)
    monkeypatch.setattr(os, 'name', 'nt')
    monkeypatch.setenv('HTTP_PROXY', 'inherited-http')
    monkeypatch.delenv('HTTPS_PROXY', raising=False)
    env = _codex_environment()
    assert env['HTTP_PROXY'] == 'inherited-http'
    assert env['HTTPS_PROXY'] == 'http://fixture:123'
