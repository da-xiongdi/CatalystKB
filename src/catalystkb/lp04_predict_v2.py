"""Synthetic-only V2 prediction rehearsal using the existing durable runner.

This module has no Codex transport and must not be used for real screening.
"""
from __future__ import annotations

from catalystkb import lp04_evidence_review, lp04_location_review, screening
from catalystkb.screening_run import MockProvider, run_screening


def sample_fingerprint(inputs):
    checked = [screening.ScreeningInputV2.model_validate(
        item.model_dump(mode='python', by_alias=True)) for item in inputs]
    checked.sort(key=lambda item: item.doi)
    if len({item.doi for item in checked}) != len(checked):
        raise ValueError('duplicate DOI')
    return screening.fingerprint([item.model_dump(mode='json', by_alias=True) for item in checked])


def rehearse(path, inputs, fixtures, *, expected_sample_sha256, max_attempts=2):
    """Run synthetic fixtures only; requested seat is recorded, not executed."""
    inputs = tuple(inputs)
    if sample_fingerprint(inputs) != expected_sample_sha256:
        raise ValueError('sample snapshot fingerprint mismatch')
    provider = MockProvider(fixtures, config={
        'sample_sha256': expected_sample_sha256,
        'requested_seat': 'gpt-6-luna', 'requested_reasoning_effort': 'high',
        'actual_backend': 'synthetic_mock',
    })
    return run_screening(path, inputs, provider, max_attempts=max_attempts,
                         contract_version=screening.CONTRACT_VERSION_V2)

# Real Codex CLI transport. No invocation occurs until run_codex is called.
def _digest_bytes(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


EVIDENCE_CLARIFICATION = """
Evidence requirement for every finding: every value other than uncertain,
not_applicable, or not_allowed requires at least one exact, locatable source quote
within the same study part's scope. This includes measured_data absent. When the
source cannot support a quote, use uncertain with a missing_reason; do not infer
absence or any other unsupported finding.

Before returning the JSON, check each scope anchor and finding citation against
the exact decoded string of its own Title or Abstract field. Count Unicode code
points from the start of that field at zero and set end to start plus the length
of the verbatim quote. The position resets to zero for each field. For example,
in the synthetic field "CO₂ at Cu", "Cu" has start 7 and end 9.
For each cited finding, confirm that one scope anchor of the same part and field
has start <= citation start and end >= citation end. A finding from the Title
needs a Title anchor even when the part also has an Abstract anchor. An anchor
can use exactly the same source slice as a finding. Retain only anchors that
belong to the part, never extend anchors across a different part, and use an
uncertain finding with a missing reason if no suitable evidence can be located.
"""

LOCATION_POLICIES = {
    lp04_location_review.VERSION: lp04_location_review,
    lp04_evidence_review.VERSION: lp04_evidence_review,
}


def policy_source_fingerprints(policy):
    from pathlib import Path

    module = LOCATION_POLICIES[policy]
    fingerprints = {'location_policy_sha256': _digest_bytes(Path(module.__file__).read_bytes())}
    if policy == lp04_evidence_review.VERSION:
        fingerprints['location_helper_sha256'] = _digest_bytes(Path(lp04_location_review.__file__).read_bytes())
    return fingerprints


def _codex_environment():
    """Inherit environment and mirror the Windows user proxy without logging it."""
    import os
    env = dict(os.environ, RUST_LOG='off', OTEL_SDK_DISABLED='true')
    if os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Internet Settings') as key:
                try:
                    enabled = winreg.QueryValueEx(key, 'ProxyEnable')[0]
                except OSError:
                    enabled = 0
                try:
                    raw = winreg.QueryValueEx(key, 'ProxyServer')[0]
                except OSError:
                    raw = ''
        except OSError:
            enabled, raw = 0, ''
        if enabled and isinstance(raw, str) and raw:
            parts = dict(x.split('=', 1) for x in raw.split(';') if '=' in x)
            for scheme in ('http', 'https'):
                proxy = parts.get(scheme) if parts else raw
                if proxy:
                    proxy = proxy if '://' in proxy else 'http://' + proxy
                    env.setdefault(scheme.upper() + '_PROXY', proxy)
    return env


def _codex_attempt(executable, schema_path, version, timeout, invoke, *, prompt, judge):
    import json
    import os
    import subprocess
    command = [str(executable), 'exec', '--ephemeral', '--ignore-user-config',
               '--model', 'gpt-6-luna', '-c', 'model_reasoning_effort=high',
               '-c', 'approval_policy=never', '-c', 'web_search=disabled',
               '-c', 'otel.log_user_prompt=false', '--disable', 'apps', '--disable', 'hooks',
               '--disable', 'shell_tool', '--disable', 'unified_exec', '--disable', 'multi_agent',
               '--disable', 'multi_agent_v2', '--sandbox', 'read-only', '--color', 'never',
               '--json', '--output-schema', str(schema_path), '-']
    payload = (prompt + '\nInput JSON:\n' + json.dumps(
        version.model_dump(mode='json', by_alias=True), ensure_ascii=False)).encode('utf-8')
    env = _codex_environment()
    try:
        proc = invoke(command, input=payload, capture_output=True, env=env, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        return {'error': 'timeout', 'stdout': (exc.stdout or b'').decode('utf-8', 'replace'),
                'stderr': (exc.stderr or b'').decode('utf-8', 'replace'), 'usage': {}}
    except OSError as exc:
        return {'error': type(exc).__name__, 'stdout': '', 'stderr': '', 'usage': {}}
    stdout = proc.stdout.decode('utf-8', 'replace')
    stderr = proc.stderr.decode('utf-8', 'replace')
    outcome = {'stdout': stdout, 'stderr': stderr, 'returncode': proc.returncode, 'usage': {}}
    try:
        events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
        if any(not isinstance(event, dict) for event in events):
            raise ValueError('event_not_object')
        # Only explicit service failure events can stop the batch. Never inspect
        # model messages or source text for quota language.
        failures = [event for event in events if event.get('type') in
                    {'error', 'turn.failed', 'thread.failed'}]
        failure_text = ' '.join(json.dumps(event, ensure_ascii=False).lower() for event in failures)
        if failures and any(marker in failure_text for marker in
                            ('usage limit', 'usage_limit', 'quota exceeded', 'quota_exceeded',
                             'rate limit', 'rate_limit', 'too many requests')):
            outcome['error'] = 'service_limit'
            return outcome
        if any(event.get('type') in {'error', 'turn.failed', 'thread.failed'} for event in events):
            raise ValueError('codex_failure_event')
        item_events = [event for event in events if event.get('type') in
                       {'item.started', 'item.updated', 'item.completed'}]
        if any(not isinstance(event.get('item'), dict) for event in item_events):
            raise ValueError('item_not_object')
        if any(event['item'].get('type') not in {'reasoning', 'agent_message'}
               for event in item_events):
            raise ValueError('unexpected_tool_or_error_activity')
        items = [event['item'] for event in item_events if event.get('type') == 'item.completed']
        usage = next((event.get('usage') for event in reversed(events)
                      if event.get('type') == 'turn.completed'), None)
        if proc.returncode != 0 or not isinstance(usage, dict) or not usage:
            raise ValueError('codex_turn_failed')
        outcome['usage'] = usage
        if any(item.get('type') not in {'reasoning', 'agent_message'} for item in items):
            raise ValueError('unexpected_tool_or_error_activity')
        messages = [item.get('text') for item in items if item.get('type') == 'agent_message']
        if not messages or not isinstance(messages[-1], str):
            raise ValueError('missing_final_message')
        outcome['raw'] = messages[-1]
        outcome['result'] = judge(version, messages[-1])
    except (ValueError, TypeError, KeyError) as exc:
        outcome['error'] = 'invalid_response_or_events:' + type(exc).__name__
        outcome['error_detail'] = str(exc)
    return outcome


def run_codex(path, inputs, *, expected_sample_sha256, manifest_bytes, manifest_sha256,
              executable, max_calls, max_attempts=2, timeout=330, invoke=None,
              location_policy=lp04_evidence_review.VERSION):
    """Execute authorized V2 screenings; store attempts in an append-only event log.

    Caller must pass the frozen sample fingerprint and an explicit Codex executable.
    Injecting invoke is intended solely for synthetic subprocess tests.
    """
    import json
    import sqlite3
    import subprocess
    import tempfile
    import time
    from contextlib import closing
    from pathlib import Path
    from catalystkb.literature import _json
    from catalystkb.screening_run import _writer_lock

    inputs = tuple(inputs)
    if not inputs or sample_fingerprint(inputs) != expected_sample_sha256:
        raise ValueError('sample snapshot fingerprint mismatch or empty sample')
    if type(max_calls) is not int or max_calls < 1:
        raise ValueError('invalid total call budget')
    if type(max_attempts) is not int or max_attempts < 1 or timeout <= 0:
        raise ValueError('invalid attempt policy')
    executable = Path(executable).resolve(strict=True)
    if not executable.is_file():
        raise ValueError('executable must be a file')
    inputs = tuple(sorted((screening.ScreeningInputV2.model_validate(
        i.model_dump(mode='python', by_alias=True)) for i in inputs), key=lambda i: i.doi))
    if not isinstance(manifest_bytes, bytes) or _digest_bytes(manifest_bytes) != manifest_sha256:
        raise ValueError('round manifest fingerprint mismatch')
    from catalystkb.offline import decode
    manifest = decode(manifest_bytes.decode('utf-8'))
    try:
        groups = manifest['groups']
        sets = manifest['allocation']['sets']
        if not isinstance(groups, dict) or set(sets) != {'probability', 'challenge'}:
            raise ValueError('round manifest groups or sets invalid')
        members = [row['doi'] for group in sets.values() for row in group]
        if len(members) != len(set(members)) or set(members) != set(groups):
            raise ValueError('round manifest set membership mismatch')
        if {item.doi for item in inputs} != set(members):
            raise ValueError('round manifest input membership mismatch')
        for item in inputs:
            compact = item.model_dump(mode='json', by_alias=True)
            for version in compact['versions']:
                del version['fields']
            if compact != groups[item.doi]['screening_input']:
                raise ValueError('round manifest input snapshot mismatch')
    except (KeyError, TypeError) as exc:
        raise ValueError('invalid round manifest') from exc
    if location_policy in LOCATION_POLICIES:
        policy = LOCATION_POLICIES[location_policy]
        response_model, prompt, judge = policy.Response, policy.PROMPT, policy.judge
    elif location_policy is None:
        response_model, prompt, judge = screening.ScreeningResponseV2, screening.PROMPT_V2 + EVIDENCE_CLARIFICATION, screening.judge
    else:
        raise ValueError('unknown LP-04 location policy')
    schema = response_model.model_json_schema()
    snapshot = {'sample_sha256': expected_sample_sha256, 'manifest_sha256': manifest_sha256,
                'inputs': [i.model_dump(mode='json', by_alias=True) for i in inputs],
                'contract': screening.CONTRACT_VERSION_V2, 'protocol_sha256': screening.PROTOCOL_SHA256_V2,
                'prompt': prompt, 'schema': schema,
                'runner_sha256': _digest_bytes(Path(__file__).read_bytes()),
                'judge_sha256': _digest_bytes(Path(screening.__file__).read_bytes()),
                'requested_model': 'gpt-6-luna', 'requested_effort': 'high', 'max_attempts': max_attempts, 'max_calls': max_calls,
                'log_sensitivity': 'private: contains source text and model output',
                'timeout': timeout, 'executable': str(executable),
                'executable_sha256': _digest_bytes(executable.read_bytes()),
                'transport': 'codex_cli' if invoke is None else 'injected_synthetic'}
    if location_policy is not None:
        snapshot['location_policy'] = location_policy
        snapshot.update(policy_source_fingerprints(location_policy))
    run_id = _digest_bytes(_json(snapshot).encode('utf-8'))
    path = Path(path).resolve()
    if invoke is None and not path.is_relative_to((Path.cwd() / '.catalystkb').resolve()):
        raise ValueError('real execution requires private .catalystkb output')
    path.parent.mkdir(parents=True, exist_ok=True)
    invoke = subprocess.run if invoke is None else invoke
    with _writer_lock(path), closing(sqlite3.connect(path)) as db:
        db.execute('CREATE TABLE IF NOT EXISTS run (id TEXT PRIMARY KEY, snapshot TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, data TEXT NOT NULL)')
        row = db.execute('SELECT id, snapshot FROM run').fetchone()
        if row and (row[0] != run_id or row[1] != _json(snapshot)):
            raise ValueError('run identity mismatch')
        if not row:
            db.execute('INSERT INTO run VALUES (?, ?)', (run_id, _json(snapshot)))
            db.commit()
        def log(kind, data):
            db.execute('INSERT INTO events(kind,data) VALUES (?,?)', (kind, _json(data)))
            db.commit()
        events = [(kind, json.loads(data)) for kind, data in db.execute('SELECT kind,data FROM events ORDER BY seq')]
        if any(kind == 'complete' for kind, _ in events):
            return {'run_id': run_id, 'events': events}
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            schema_path = Path(tmp) / 'schema.json'
            schema_path.write_text(_json(schema), encoding='utf-8')
            results = []
            for item in inputs:
                mapping = {}
                for version in item.versions:
                    key = version.identity.input_sha256
                    starts = [data for kind, data in events if kind == 'started' and data['input_sha256'] == key]
                    finished = [data for kind, data in events if kind == 'finished' and data['input_sha256'] == key]
                    successes = [data['outcome']['result'] for data in finished if 'result' in data['outcome']]
                    if successes:
                        mapping[key] = successes[-1]
                        continue
                    for number in range(len(starts) + 1, max_attempts + 1):
                        total = db.execute("SELECT COUNT(*) FROM events WHERE kind='started'").fetchone()[0]
                        if total >= max_calls:
                            return {'run_id': run_id, 'status': 'budget_exhausted',
                                    'events': [(k, json.loads(d)) for k, d in db.execute(
                                        'SELECT kind,data FROM events ORDER BY seq')]}
                        start = {'input_sha256': key, 'number': number, 'time': time.time()}
                        log('started', start)
                        outcome = _codex_attempt(executable, schema_path, version, timeout, invoke,
                                                 prompt=prompt, judge=judge)
                        end = {'input_sha256': key, 'number': number, 'time': time.time(), 'outcome': outcome}
                        log('finished', end)
                        if outcome.get('error') == 'service_limit':
                            return {'run_id': run_id, 'status': 'service_limit',
                                    'events': [(k, json.loads(d)) for k, d in db.execute(
                                        'SELECT kind,data FROM events ORDER BY seq')]}
                        if 'result' in outcome:
                            mapping[key] = outcome['result']
                            break
                    if key not in mapping:
                        mapping[key] = {'status': 'failed', 'reasons': ['TECHNICAL_FAILURE']}
                results.append(screening.aggregate(item, mapping))
            log('complete', {'results': results})
        events = [(kind, json.loads(data)) for kind, data in db.execute('SELECT kind,data FROM events ORDER BY seq')]
    return {'run_id': run_id, 'events': events}
