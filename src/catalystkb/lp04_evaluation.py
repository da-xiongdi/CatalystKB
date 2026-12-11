"""LP-04 frozen-input scoring. No source records or providers are accessed."""
import argparse
import hashlib
import json
import math
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

REF = ('relevant', 'irrelevant', 'unjudgeable')
PRED = ('include', 'exclude', 'uncertain', 'failed')
GROUPS = ('probability', 'challenge')
BOUNDARIES = (
    'sequential_route', 'co_intermediate', 'mixed_feed', 'multi_system',
    'cu_promoter', 'non_copper', 'nonthermal', 'theory', 'other_reaction',
    'abstract_missing', 'registry_pending', 'review',
)
BOUNDARIES_V2 = (
    'co_coproduction', 'co_pathway', 'target_rwgs', 'low_selectivity', 'theory',
    'staged', 'mixed_feed', 'multi_system', 'copper_role', 'nonthermal',
    'cu_promoter', 'non_copper', 'other_reaction', 'abstract_missing', 'registry_pending', 'review',
)
SCORING_V2 = 'lp04-three-dimension-score-1.0'


def parse_boundaries_v2(value):
    if value == 'none':
        return []
    labels = [label.strip() for label in value.split('|')]
    if set(labels) - set(BOUNDARIES_V2) or len(labels) != len(set(labels)):
        raise ValueError('invalid or duplicate V2 reference boundary')
    return sorted(labels)


def interval(k, n):
    if not n:
        return None
    z = 1.959963984540054
    p = k / n
    d = 1 + z*z/n
    center = (p + z*z/(2*n))/d
    half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [max(0, center-half), min(1, center+half)]


def load_json(path):
    raw = path.read_bytes()
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique), hashlib.sha256(raw).hexdigest()


def score(manifest, manifest_digest, reference, prediction):
    if ('model_source' in reference
            or reference.get('source', 'human') != 'human'
            or any(row.get('source') == 'model_adjudication' for row in reference['rows'])):
        raise ValueError('formal reference requires human decisions')
    return _score(manifest, manifest_digest, reference, prediction, BOUNDARIES)


def _score(manifest, manifest_digest, reference, prediction, boundary_labels, *, v2=False):
    if not manifest_digest or any(doc.get('manifest_sha256') != manifest_digest for doc in (reference, prediction)):
        raise ValueError('manifest digest mismatch')
    expected = {}
    for row in manifest['rows']:
        ident = row.get('id')
        if not isinstance(ident, str) or not ident or ident in expected:
            raise ValueError('duplicate or empty manifest ID')
        if row.get('group') not in (*GROUPS, 'development'):
            raise ValueError('invalid manifest group')
        if not isinstance(row.get('version_digest'), str) or not row['version_digest']:
            raise ValueError('missing DOI version digest')
        expected[ident] = row
    expected = {k: v for k, v in expected.items() if v['group'] != 'development'}
    for key in ('sample_version', 'sample_digest', 'configuration_digest'):
        value = manifest.get(key)
        if not isinstance(value, str) or not value or any(
            doc.get(key) != value for doc in (reference, prediction)
        ):
            raise ValueError(f'missing or mismatched {key}')
    def index(doc, field, choices):
        out = {}
        for row in doc['rows']:
            ident = row.get('id')
            if not isinstance(ident, str) or not ident or ident in out:
                raise ValueError('empty or duplicate ID, including cross-group overlap')
            if row.get('group') not in GROUPS or row.get(field) not in choices:
                raise ValueError('invalid group or state')
            if field == 'reference':
                labels = row.get('boundaries')
                if not isinstance(labels, list) or any(label not in boundary_labels for label in labels):
                    raise ValueError('invalid reference boundaries')
                if len(set(labels)) != len(labels):
                    raise ValueError('duplicate reference boundary')
            elif 'boundaries' in row:
                raise ValueError('prediction must be sealed independently of reference boundaries')
            out[ident] = row
        return out
    a, b = index(reference, 'reference', REF), index(prediction, 'prediction', PRED)
    if not a or a.keys() != b.keys() or a.keys() != expected.keys():
        raise ValueError('empty or missing/extra rows')
    for ident in a:
        if (a[ident]['group'] != b[ident]['group'] or a[ident]['group'] != expected[ident]['group']
                or a[ident].get('version_digest') != expected[ident]['version_digest']
                or b[ident].get('version_digest') != expected[ident]['version_digest']):
            raise ValueError('sample membership or version mismatch')
    result = {}
    for group in GROUPS:
        ids = [i for i in a if a[i]['group'] == group]
        matrix = {r: {p: 0 for p in PRED} for r in REF}
        boundaries = {label: {r: dict.fromkeys(PRED, 0) for r in REF} for label in boundary_labels}
        for i in ids:
            r, p = a[i]['reference'], b[i]['prediction']
            matrix[r][p] += 1
            for label in a[i]['boundaries']:
                boundaries[label][r][p] += 1
        n = len(ids)
        relevant = sum(matrix['relevant'].values())
        tp = matrix['relevant']['include']
        inc = sum(matrix[r]['include'] for r in REF)
        judged_inc = inc - matrix['unjudgeable']['include']
        def metric(k, d, minimum):
            ci = interval(k, d) if group == 'probability' else None
            return {'numerator': k, 'denominator': d, 'value': k/d if d else None,
                    'ci95_wilson': ci, 'minimum_denominator_proposed': minimum,
                    'sufficient': d >= minimum}
        boundary_reports = {}
        for label, counts in boundaries.items():
            count = sum(sum(row.values()) for row in counts.values())
            positives = sum(counts['relevant'].values())
            negatives = sum(counts['irrelevant'].values())
            boundary_reports[label] = {
                'matrix': counts,
                'n': count,
                'minimum_denominator_proposed': 10,
                'sufficient': count >= 10,
                'false_exclusion_rate': metric(counts['relevant']['exclude'], positives, 10),
                'false_inclusion_rate': metric(counts['irrelevant']['include'], negatives, 10),
            }
            if v2:
                boundary_reports[label]['coverage'] = metric(count, n, 10)
        result[group] = {'n': n, 'matrix': matrix, 'boundaries': boundary_reports,
            'recall': metric(tp, relevant, 100),
            'precision_judged': metric(tp, judged_inc, 100),
            'precision_all_includes_lower_bound': metric(tp, inc, 100),
            'retention_recall': metric(tp + matrix['relevant']['uncertain'], relevant, 100),
            'reference_unjudgeable_rate': metric(sum(matrix['unjudgeable'].values()), n, 100),
            'uncertain_rate': metric(sum(matrix[r]['uncertain'] for r in REF), n, 100),
            'failure_rate': metric(sum(matrix[r]['failed'] for r in REF), n, 100),
            'false_exclusions': matrix['relevant']['exclude'],
            'false_inclusions': matrix['irrelevant']['include'],
            'unconfirmed_inclusions': matrix['unjudgeable']['include'],
            'all_failed': bool(n and all(b[i]['prediction'] == 'failed' for i in ids))}
        if v2:
            result[group]['false_exclusion_rate'] = metric(matrix['relevant']['exclude'], relevant, 100)
            result[group]['false_inclusion_rate'] = metric(
                matrix['irrelevant']['include'], sum(matrix['irrelevant'].values()), 100)
    return result


def _prediction_run(path, digest, run_id, manifest_digest, selected):
    from catalystkb import screening
    from catalystkb.literature import _json
    from catalystkb.lp04_predict_v2 import LOCATION_POLICIES, policy_source_fingerprints, sample_fingerprint
    from catalystkb.offline import decode

    path = Path(path).resolve(strict=True)

    def check_seal():
        if (any(Path(str(path) + suffix).exists() for suffix in ('-wal', '-journal'))
                or hashlib.sha256(path.read_bytes()).hexdigest() != digest):
            raise ValueError('prediction database seal mismatch or active journal')

    check_seal()
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
        runs = db.execute('SELECT id, snapshot FROM run').fetchall()
        events = [(kind, decode(data)) for kind, data in db.execute('SELECT kind, data FROM events ORDER BY seq')]
    check_seal()
    if len(runs) != 1 or runs[0][0] != run_id or hashlib.sha256(runs[0][1].encode()).hexdigest() != run_id:
        raise ValueError('prediction run identity mismatch')
    snapshot = decode(runs[0][1])
    policy = snapshot.get('location_policy')
    if policy is None:
        response_model, judge = screening.ScreeningResponseV2, screening.judge
    elif policy in LOCATION_POLICIES:
        module = LOCATION_POLICIES[policy]
        if (snapshot.get('prompt') != module.PROMPT or any(
            snapshot.get(key) != digest for key, digest in policy_source_fingerprints(policy).items()
        )):
            raise ValueError('prediction location policy mismatch')
        response_model, judge = module.Response, module.judge
    else:
        raise ValueError('prediction location policy mismatch')
    if (snapshot['manifest_sha256'] != manifest_digest or snapshot['contract'] != screening.CONTRACT_VERSION_V2
            or snapshot['protocol_sha256'] != screening.PROTOCOL_SHA256_V2
            or snapshot['judge_sha256'] != hashlib.sha256(Path(screening.__file__).read_bytes()).hexdigest()
            or snapshot['schema'] != response_model.model_json_schema()
            or snapshot['requested_model'] != 'gpt-6-luna' or snapshot['requested_effort'] != 'high'
            or snapshot['transport'] not in ('codex_cli', 'injected_synthetic')):
        raise ValueError('prediction configuration mismatch')
    inputs = [screening.ScreeningInputV2.model_validate_json(_json(item)) for item in snapshot['inputs']]
    if sample_fingerprint(inputs) != snapshot['sample_sha256'] or {item.doi for item in inputs} != set(selected):
        raise ValueError('prediction sample mismatch')
    for item in inputs:
        compact = item.model_dump(mode='json', by_alias=True)
        for version in compact['versions']:
            del version['fields']
        if compact != selected[item.doi]['snapshot']:
            raise ValueError('prediction version mismatch')
    results, attempts = _replay_predictions(events, snapshot, inputs, judge)
    return snapshot, results, attempts


def _replay_predictions(events, snapshot, inputs, judge):
    from catalystkb import screening

    if not events or events[-1][0] != 'complete':
        raise ValueError('prediction run is incomplete')
    versions = {version.identity.input_sha256: version for item in inputs for version in item.versions}
    starts, finishes, accepted, usage = Counter(), set(), {}, Counter()
    limits = snapshot['max_attempts'], snapshot['max_calls']
    if any(type(limit) is not int or limit < 1 for limit in limits):
        raise ValueError('invalid prediction attempt policy')
    for kind, data in events[:-1]:
        if kind not in ('started', 'finished'):
            raise ValueError('unexpected prediction event')
        key, number = data['input_sha256'], data['number']
        if key not in versions or type(number) is not int or not 1 <= number <= limits[0] or key in accepted:
            raise ValueError('invalid prediction attempt identity')
        if kind == 'started':
            if number != starts[key] + 1:
                raise ValueError('invalid prediction start sequence')
            starts[key] += 1
            continue
        if starts[key] != number or (key, number) in finishes:
            raise ValueError('prediction finish does not match a start')
        finishes.add((key, number))
        outcome = data['outcome']
        if 'result' in outcome:
            if ('error' in outcome or outcome.get('returncode') != 0 or not outcome.get('usage')
                    or judge(versions[key], outcome['raw']) != outcome['result']):
                raise ValueError('prediction result differs from raw response')
            accepted[key] = outcome['result']
        elif not outcome.get('error'):
            raise ValueError('prediction failure lacks a reason')
        usage.update({key: value for key, value in outcome['usage'].items() if type(value) is int and value >= 0})
    total = sum(starts.values())
    if total > limits[1] or any(starts[key] != limits[0] for key in versions.keys() - accepted.keys()):
        raise ValueError('completed prediction conflicts with attempt limits')
    failed = {'status': 'failed', 'reasons': ['TECHNICAL_FAILURE']}
    results = [screening.aggregate(item, {
        version.identity.input_sha256: accepted.get(version.identity.input_sha256, failed)
        for version in item.versions
    }) for item in inputs]
    if events[-1][1]['results'] != results:
        raise ValueError('prediction completion differs from attempt replay')
    return {row['doi']: row for row in results}, {
        'started': total, 'finished': len(finishes), 'validated': len(accepted),
        'unfinished': total - len(finishes), 'failed_validation_or_execution': len(finishes) - len(accepted),
        'reported_usage': dict(usage),
    }


def score_v2(manifest_path, manifest_sha256, custody_path, registry_dir, old_manifest_path,
             prediction_path, prediction_sha256, run_id):
    from catalystkb import lp04_blind_v2 as blind, screening

    manifest, digest = load_json(Path(manifest_path))
    if digest != manifest_sha256:
        raise ValueError('round manifest fingerprint mismatch')
    selected = blind.members(manifest)
    snapshot, predictions, attempts = _prediction_run(
        prediction_path, prediction_sha256, run_id, digest, selected)
    reference, custody = blind.replay_reference(custody_path, manifest_path, digest, registry_dir, old_manifest_path)
    if reference['source'] != 'human' or set(reference['rows']) != set(custody['rows']):
        raise ValueError('formal reference requires sealed independent human decisions')
    common, ref_rows, pred_rows = [], [], []
    for ident, member in sorted(custody['rows'].items()):
        vote = reference['rows'][ident]
        if vote['decision_source'] not in ('human_A_B_agreement', 'human_C'):
            raise ValueError('formal reference requires human decision source')
        base = {'id': ident, 'group': member['group'], 'version_digest': screening.fingerprint(member['snapshot'])}
        parts = vote['decision']
        labels = sorted({label for part in parts for label in parse_boundaries_v2(part['boundaries'])})
        common.append(base)
        ref_rows.append(dict(base, reference=parts[0]['reference'], boundaries=labels))
        pred_rows.append(dict(base, prediction=predictions[member['doi']]['status']))
    binding = {'sample_version': manifest['version'], 'sample_digest': snapshot['sample_sha256'],
               'configuration_digest': run_id, 'manifest_sha256': digest}
    groups = _score(dict(binding, rows=common), digest, dict(binding, rows=ref_rows),
                    dict(binding, rows=pred_rows), BOUNDARIES_V2, v2=True)
    probability = groups['probability']
    for group in GROUPS:
        versions = [version for doi, prediction in predictions.items() if selected[doi]['group'] == group
                    for version in prediction['versions'].values()]
        groups[group]['location_review_versions'] = sum(bool(version.get('location_review')) for version in versions)
        groups[group]['evidence_review_versions'] = sum(bool(version.get('evidence_review')) for version in versions)
    gate = {}
    for metric, lower in (('recall', .95), ('precision_judged', .90)):
        result = probability[metric]
        gate[metric] = {'threshold': lower, 'meets': result['sufficient'] and result['ci95_wilson'][0] >= lower}
    return {'scoring_version': SCORING_V2, 'binding': binding, 'prediction_sha256': prediction_sha256,
            'reference_input_sha256': reference['input_sha256'], 'transport': snapshot['transport'],
            'location_policy': snapshot.get('location_policy'),
            'groups': groups, 'attempts': attempts,
            'probability_gate': {'metrics': gate, 'meets': all(row['meets'] for row in gate.values())}}


def main():
    parser = argparse.ArgumentParser()
    if sys.argv[1:2] == ['v2']:
        parser.add_argument('manifest_path', type=Path)
        parser.add_argument('manifest_sha256')
        parser.add_argument('custody_path', type=Path)
        parser.add_argument('registry_dir', type=Path)
        parser.add_argument('old_manifest_path', type=Path)
        parser.add_argument('prediction_path', type=Path)
        parser.add_argument('prediction_sha256')
        parser.add_argument('run_id')
        print(json.dumps(score_v2(**vars(parser.parse_args(sys.argv[2:]))), indent=2))
        return
    parser.add_argument('manifest', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('prediction', type=Path)
    args = parser.parse_args()
    manifest, digest = load_json(args.manifest)
    reference, _ = load_json(args.reference)
    prediction, _ = load_json(args.prediction)
    print(json.dumps(score(manifest, digest, reference, prediction), indent=2))


if __name__ == '__main__':
    main()
