"""Prepare, run, and replay the isolated LP-04 V3 paired prediction round."""

import argparse
import json
import shutil
import sqlite3
from collections import Counter
from contextlib import closing, contextmanager
from pathlib import Path

from catalystkb import lp04_evidence_review, lp04_location_review, lp04_predict_v2, lp04_screening_v3, screening
from catalystkb.literature import _json
from catalystkb.lp04_blind import write_once
from catalystkb.lp04_evaluation import _prediction_run
from catalystkb.lp04_round_v2 import _load, _sha


PRIVATE = Path('.catalystkb/lp04')
PARENT = PRIVATE / 'round-3d-v1'
DESTINATION = PRIVATE / 'round-3d-supplemental-v3-r2'
MANIFEST_SHA = '66c987867f2b5f00a588d8bdbd477b98ead423bd279394a024b9e3649837b897'
SOURCE_DB_SHA = 'cae24bb6aaadea72cc32701694090eae4f8f590766f9d7c6e5174c8d3e720cd0'
BATCH_SIZE = 10
ATTEMPTS = 2


def load_frozen_inputs():
    manifest = _load(PARENT / 'manifest.json', MANIFEST_SHA)
    source = (PARENT / 'predictions.sqlite3').resolve(strict=True)
    if (_sha(source.read_bytes()) != SOURCE_DB_SHA or any(
        Path(str(source) + suffix).exists() for suffix in ('-wal', '-journal')
    )):
        raise ValueError('frozen input snapshot store differs or has an active journal')
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro&immutable=1', uri=True)) as database:
        runs = database.execute('SELECT id, snapshot FROM run').fetchall()
    if len(runs) != 1 or _sha(runs[0][1].encode('utf-8')) != runs[0][0]:
        raise ValueError('frozen input snapshot is invalid')
    snapshot = json.loads(runs[0][1])
    if snapshot['manifest_sha256'] != MANIFEST_SHA:
        raise ValueError('frozen input snapshot belongs to a different manifest')
    inputs = [screening.ScreeningInputV2.model_validate_json(_json(row)) for row in snapshot['inputs']]
    groups = manifest['allocation']['sets']
    selected = [row['doi'] for rows in groups.values() for row in rows]
    by_doi = {item.doi: item for item in inputs}
    if ({name: len(rows) for name, rows in groups.items()} != {'probability': 400, 'challenge': 50}
            or len(inputs) != 450 or len(set(selected)) != 450
            or set(selected) != set(by_doi) or set(selected) != set(manifest['groups'])):
        raise ValueError('original prediction pool or allocation differs')
    for doi, item in by_doi.items():
        compact = item.model_dump(mode='json', by_alias=True)
        if len(compact['versions']) != 1:
            raise ValueError('expected one frozen version per original DOI')
        for version in compact['versions']:
            del version['fields']
        if compact != manifest['groups'][doi]['screening_input']:
            raise ValueError('frozen version differs from original manifest')
    return manifest, by_doi


def configuration(executable):
    modules = (screening, lp04_evidence_review, lp04_location_review, lp04_predict_v2, lp04_screening_v3)
    files = [Path(module.__file__).resolve().relative_to(Path.cwd()) for module in modules]
    files.extend((Path(__file__).resolve().relative_to(Path.cwd()), Path('src/catalystkb/lp04_evaluation.py'),
                  lp04_screening_v3.PROTOCOL, lp04_screening_v3.PROMPT_PATH, Path('uv.lock')))
    fingerprints = {path.as_posix(): _sha(path.read_bytes()) for path in files}
    return {'screening_protocol': lp04_screening_v3.VERSION,
            'screening_protocol_sha256': fingerprints[lp04_screening_v3.PROTOCOL.as_posix()],
            'input_contract': screening.CONTRACT_VERSION_V2, 'input_manifest_sha256': MANIFEST_SHA,
            'source_sha256': fingerprints,
            'prompt_sha256': _sha(lp04_screening_v3.PROMPT.encode('utf-8')),
            'response_schema_sha256': _sha(_json(lp04_screening_v3.Response.model_json_schema()).encode('utf-8')),
            'requested_model': 'gpt-6-luna', 'requested_effort': 'high',
            'executable': str(executable), 'executable_sha256': _sha(executable.read_bytes()),
            'max_attempts_per_version': ATTEMPTS, 'max_starts': 450 * ATTEMPTS,
            'purpose': 'paired_development_diagnostic'}


def _freeze(path, raw, write):
    if path.exists() or not write:
        if not path.is_file() or path.read_bytes() != raw:
            raise ValueError(f'prepared file differs or is absent: {path.name}')
    else:
        write_once(path, raw)


def prepare(executable, *, write):
    parent, inputs = load_frozen_inputs()
    config = configuration(executable)
    config_sha = _sha(_json(config).encode('utf-8'))
    if write:
        DESTINATION.mkdir(exist_ok=True)
    batches, index = {}, []
    for group, rows in parent['allocation']['sets'].items():
        for offset in range(0, len(rows), BATCH_SIZE):
            selected = rows[offset:offset + BATCH_SIZE]
            name = f'{group}-{offset + 1:03d}'
            folder = DESTINATION / name
            if write:
                folder.mkdir(exist_ok=True)
            items = [inputs[row['doi']] for row in selected]
            manifest = {'screening_protocol': lp04_screening_v3.VERSION, 'configuration_sha256': config_sha,
                        'screening_protocol_sha256': config['screening_protocol_sha256'],
                        'parent_manifest_sha256': MANIFEST_SHA, 'batch': name,
                        'allocation': {'sets': {key: selected if key == group else []
                                                for key in parent['allocation']['sets']}},
                        'groups': {row['doi']: parent['groups'][row['doi']] for row in selected}}
            raw = _json(manifest).encode('utf-8')
            _freeze(folder / 'manifest.json', raw, write)
            batches[name] = (items, raw)
            index.append({'batch': name, 'group': group, 'count': len(items), 'manifest_sha256': _sha(raw),
                          'sample_sha256': lp04_predict_v2.sample_fingerprint(items)})
    plan = _json({'configuration': config, 'configuration_sha256': config_sha, 'batches': index}).encode('utf-8')
    _freeze(DESTINATION / 'execution-plan.json', plan, write)
    return batches, _sha(plan)


@contextmanager
def _policy():
    registered = lp04_predict_v2.LOCATION_POLICIES
    name = lp04_screening_v3.VERSION
    if name in registered:
        raise ValueError('V3 policy already registered in this process')
    registered[name] = lp04_screening_v3
    try:
        yield
    finally:
        del registered[name]


def _v3_manifest(manifest):
    frame = json.loads(manifest)
    if (frame.get('screening_protocol') != lp04_screening_v3.VERSION
            or frame.get('screening_protocol_sha256') != _sha(lp04_screening_v3.PROTOCOL.read_bytes())
            or 'version' in frame):
        raise ValueError('V3 prediction requires a separate manifest bound to the V3 scientific protocol')
    return frame


def run_batch(path, executable, items, manifest, *, invoke=None):
    _v3_manifest(manifest)
    with _policy():
        return lp04_predict_v2.run_codex(
            path, items, executable=executable, expected_sample_sha256=lp04_predict_v2.sample_fingerprint(items),
            manifest_bytes=manifest, manifest_sha256=_sha(manifest), max_calls=ATTEMPTS * len(items),
            max_attempts=ATTEMPTS, location_policy=lp04_screening_v3.VERSION, invoke=invoke,
        )


def replay_batch(path, manifest):
    frame = _v3_manifest(manifest)
    path = path.resolve(strict=True)
    if any(Path(str(path) + suffix).exists() for suffix in ('-wal', '-journal')):
        raise ValueError('V3 prediction database has an active journal')
    digest = _sha(path.read_bytes())
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)) as database:
        rows = database.execute('SELECT id, snapshot FROM run').fetchall()
    if len(rows) != 1 or json.loads(rows[0][1]).get('location_policy') != lp04_screening_v3.VERSION:
        raise ValueError('expected exactly one V3 run')
    selected = {row['doi']: {'group': group, 'snapshot': frame['groups'][row['doi']]['screening_input']}
                for group, rows in frame['allocation']['sets'].items() for row in rows}
    with _policy():
        _, outcomes, usage = _prediction_run(path, digest, rows[0][0], _sha(manifest), selected)
    return {'run_id': rows[0][0], 'database_sha256': digest,
            'counts': dict(Counter(row['status'] for row in outcomes.values())), 'usage': usage}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'verify', 'run', 'replay'))
    parser.add_argument('--batch', help='prepared batch name, or all')
    args = parser.parse_args()
    executable = shutil.which('codex.exe') or shutil.which('codex')
    if executable is None:
        raise ValueError('Codex CLI executable cannot be located')
    executable = Path(executable).resolve(strict=True)
    batches, plan_sha = prepare(executable, write=args.action == 'prepare')
    print(_json({'action': args.action, 'screening_protocol': lp04_screening_v3.VERSION,
                 'plan_sha256': plan_sha, 'batches': len(batches), 'records': sum(len(v[0]) for v in batches.values())}), flush=True)
    if args.action in ('prepare', 'verify'):
        return
    if args.batch != 'all' and args.batch not in batches:
        parser.error('run and replay require --batch <name> or --batch all')
    for name in batches if args.batch == 'all' else (args.batch,):
        items, manifest = batches[name]
        database = DESTINATION / name / 'predictions.sqlite3'
        if args.action == 'replay':
            print(_json({'batch': name, **replay_batch(database, manifest)}), flush=True)
        else:
            run = run_batch(database, executable, items, manifest)
            status = run.get('status', 'complete')
            print(_json({'batch': name, 'run_id': run['run_id'], 'status': status}), flush=True)
            if status != 'complete':
                break


if __name__ == '__main__':
    main()
