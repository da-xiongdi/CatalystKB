"""LP-04 frozen-input scoring. No source records or providers are accessed."""
import argparse
import hashlib
import json
import math
from pathlib import Path

REF = ('relevant', 'irrelevant', 'unjudgeable')
PRED = ('include', 'exclude', 'uncertain', 'failed')
GROUPS = ('probability', 'challenge')
BOUNDARIES = (
    'sequential_route', 'co_intermediate', 'mixed_feed', 'multi_system',
    'cu_promoter', 'non_copper', 'nonthermal', 'theory', 'other_reaction',
    'abstract_missing', 'registry_pending', 'review',
)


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
                if not isinstance(labels, list) or any(label not in BOUNDARIES for label in labels):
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
        boundaries = {label: {r: dict.fromkeys(PRED, 0) for r in REF} for label in BOUNDARIES}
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
    return result


def main():
    parser = argparse.ArgumentParser()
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
