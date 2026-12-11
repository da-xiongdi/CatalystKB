"""Prepare an isolated LP-04 V3.1 round from the frozen V3.0 r2 selection."""

import argparse
import json
import shutil
import sqlite3
from collections import Counter
from contextlib import closing, contextmanager
from pathlib import Path

from catalystkb import lp04_predict_v2 as transport, lp04_predict_v3 as original
from catalystkb import lp04_screening_v3_1 as policy
from catalystkb.literature import _json
from catalystkb.lp04_evaluation import _prediction_run
from catalystkb.lp04_round_v2 import _load, _sha


DESTINATION = original.PRIVATE / 'round-3d-supplemental-v3-1'
PARENT_PLAN_SHA = '85f8f79ee29b8f0f901a4df857bf2c31913c7180e108163c1127266a674c5d8c'


def _encode(value):
    return _json(value).encode('utf-8')


def prepare(executable, *, write):
    parent_plan = _load(original.DESTINATION / 'execution-plan.json', PARENT_PLAN_SHA)
    _, by_doi = original.load_frozen_inputs()
    config = original.configuration(executable)
    new_files = (Path(__file__), Path(policy.__file__), policy.PROTOCOL, policy.PROMPT_PATH)
    config['source_sha256'].update({path.resolve().relative_to(Path.cwd()).as_posix(): _sha(path.read_bytes())
                                    for path in new_files})
    config.update(screening_protocol=policy.VERSION, screening_protocol_sha256=_sha(policy.PROTOCOL.read_bytes()),
                  prompt_sha256=_sha(policy.PROMPT.encode('utf-8')), parent_plan_sha256=PARENT_PLAN_SHA)
    config_sha = _sha(_encode(config))
    seen, selected, index = set(), {}, []
    for row in parent_plan['batches']:
        name, group = row['batch'], row['group']
        frame = _load(original.DESTINATION / name / 'manifest.json', row['manifest_sha256'])
        dois = [member['doi'] for member in frame['allocation']['sets'][group]]
        inputs = [by_doi[doi] for doi in dois]
        if (name != frame['batch'] or name in selected or len(dois) != row['count']
                or len(set(dois)) != len(dois) or seen.intersection(dois)
                or transport.sample_fingerprint(inputs) != row['sample_sha256']):
            raise ValueError('V3.1 batch differs from the frozen selection')
        seen.update(dois)
        frame.update(screening_protocol=policy.VERSION, screening_protocol_sha256=config['screening_protocol_sha256'],
                     configuration_sha256=config_sha, parent_batch_sha256=row['manifest_sha256'])
        raw = _encode(frame)
        selected[name] = (inputs, raw)
        index.append(row | {'manifest_sha256': _sha(raw)})
    if len(selected) != 45 or seen != set(by_doi):
        raise ValueError('V3.1 preparation requires every original frozen version')
    for name, (_, raw) in selected.items():
        folder = DESTINATION / name
        if write:
            folder.mkdir(parents=True, exist_ok=True)
        original._freeze(folder / 'manifest.json', raw, write)
    plan = _encode({'configuration': config, 'configuration_sha256': config_sha, 'batches': index})
    original._freeze(DESTINATION / 'execution-plan.json', plan, write)
    return selected, _sha(plan)


def _frame(raw):
    frame = json.loads(raw)
    if (frame.get('screening_protocol') != policy.VERSION or 'version' in frame
            or frame.get('screening_protocol_sha256') != _sha(policy.PROTOCOL.read_bytes())):
        raise ValueError('V3.1 requires its own scientifically bound batch manifest')
    return frame


@contextmanager
def _registered():
    registry = transport.LOCATION_POLICIES
    if policy.VERSION in registry:
        raise ValueError('V3.1 is already registered in this process')
    registry[policy.VERSION] = policy
    try:
        yield
    finally:
        del registry[policy.VERSION]


def run_batch(path, executable, inputs, manifest, *, invoke=None):
    _frame(manifest)
    with _registered():
        return transport.run_codex(
            path, inputs, executable=executable, expected_sample_sha256=transport.sample_fingerprint(inputs),
            manifest_bytes=manifest, manifest_sha256=_sha(manifest),
            max_calls=original.ATTEMPTS * len(inputs), max_attempts=original.ATTEMPTS,
            location_policy=policy.VERSION, invoke=invoke,
        )


def replay_batch(path, manifest):
    frame = _frame(manifest)
    path = path.resolve(strict=True)
    if any(Path(str(path) + suffix).exists() for suffix in ('-wal', '-journal')):
        raise ValueError('V3.1 prediction database has an active journal')
    digest = _sha(path.read_bytes())
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)) as database:
        rows = database.execute('SELECT id, snapshot FROM run').fetchall()
    if len(rows) != 1 or json.loads(rows[0][1]).get('location_policy') != policy.VERSION:
        raise ValueError('expected one V3.1 prediction run')
    selected = {row['doi']: {'group': group, 'snapshot': frame['groups'][row['doi']]['screening_input']}
                for group, members in frame['allocation']['sets'].items() for row in members}
    with _registered():
        _, outcomes, usage = _prediction_run(path, digest, rows[0][0], _sha(manifest), selected)
    return {'run_id': rows[0][0], 'database_sha256': digest,
            'counts': dict(Counter(outcome['status'] for outcome in outcomes.values())), 'usage': usage}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'verify', 'run', 'replay'))
    parser.add_argument('--batch', help='prepared batch name, or all')
    args = parser.parse_args()
    executable = shutil.which('codex.exe') or shutil.which('codex')
    if executable is None:
        raise ValueError('Codex CLI executable cannot be located')
    executable = Path(executable).resolve(strict=True)
    batches, digest = prepare(executable, write=args.action == 'prepare')
    print(_json({'action': args.action, 'screening_protocol': policy.VERSION, 'plan_sha256': digest,
                 'batches': len(batches), 'records': sum(len(batch[0]) for batch in batches.values())}), flush=True)
    if args.action in ('prepare', 'verify'):
        return
    if args.batch != 'all' and args.batch not in batches:
        parser.error('run and replay require --batch <name> or --batch all')
    for name in batches if args.batch == 'all' else (args.batch,):
        inputs, manifest = batches[name]
        path = DESTINATION / name / 'predictions.sqlite3'
        if args.action == 'replay':
            print(_json({'batch': name, **replay_batch(path, manifest)}), flush=True)
        else:
            run = run_batch(path, executable, inputs, manifest)
            status = run.get('status', 'complete')
            print(_json({'batch': name, 'run_id': run['run_id'], 'status': status}), flush=True)
            if status != 'complete':
                break


if __name__ == '__main__':
    main()
