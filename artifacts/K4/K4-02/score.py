"""Deterministic scoring of an already adjudicated, opaque K4 ledger."""
import json
import sys
from collections import Counter


def ratio(n, d):
    return {"numerator": n, "denominator": d, "value": n / d if d else None}


def score(book):
    plans, families, channels = (book[k] for k in ("plans", "families", "channels"))
    targets, candidates = book["targets"], book["candidates"]
    for name, values in (("plans", plans), ("families", families), ("channels", channels)):
        if len(values) != len(set(values)):
            raise ValueError(f"duplicate {name}")
    for rows, name in ((targets, "target"), (candidates, "candidate")):
        if len({r['id'] for r in rows}) != len(rows):
            raise ValueError(f"duplicate {name} id")
        for r in rows:
            if r['family'] not in families or r['channel'] not in channels or r['layer'] not in ('source', 'release', 'complex', 'directed'):
                raise ValueError(f"invalid {name} scope")
    by_id = {t['id']: t for t in targets}
    for t in targets:
        if t['status'] not in ('known', 'unknown', 'unchecked', 'failure'):
            raise ValueError('invalid target status')
    for c in candidates:
        if c['plan'] not in plans or c['support'] not in ('correct', 'wrong', 'unknown', 'unchecked', 'failure') or c['disposition'] not in ('release', 'reject', 'isolate', 'none') or c['eligible'] not in ('yes', 'no', 'unknown'):
            raise ValueError('invalid candidate')
        if c.get('target') is not None:
            t = by_id.get(c['target'])
            if not t or any(c[k] != t[k] for k in ('family', 'channel', 'layer')):
                raise ValueError('invalid target link')
        if c['support'] == 'correct' and (not c.get('target') or by_id[c['target']]['status'] != 'known'):
            raise ValueError('correct candidate requires known target')

    def aggregate(plan, fam, chan, layer):
        ts = [t for t in targets if t['layer'] == layer and (fam is None or t['family'] == fam) and (chan is None or t['channel'] == chan)]
        cs = sorted((c for c in candidates if c['plan'] == plan and c['layer'] == layer and (fam is None or c['family'] == fam) and (chan is None or c['channel'] == chan)), key=lambda c: c['id'])
        known = [t for t in ts if t['status'] == 'known']
        matched = set()
        tp = fp = 0
        for c in cs:
            if c['support'] == 'wrong':
                fp += 1
            elif c['support'] == 'correct':
                if c['target'] in matched:
                    fp += 1
                else:
                    tp += 1
                    matched.add(c['target'])
        output = {c['target'] for c in cs if c['support'] == 'correct' and c['disposition'] == 'release'}
        recalled = {t['id'] for t in known} & output
        reviewed_release = [c for c in cs if c['disposition'] == 'release' and c['eligible'] != 'unknown']
        adjudicated_release = [c for c in cs if c['disposition'] == 'release' and c['support'] in ('correct', 'wrong')]
        released_correct = {c['target'] for c in adjudicated_release if c['support'] == 'correct'}
        eligible = [c for c in cs if c['eligible'] == 'yes']
        false_release = [c for c in reviewed_release if c['eligible'] == 'no']
        groups = {(t['family'], t['group']) for t in known if t['channel'] == 'K2' and t.get('group') is not None}
        found_groups = {(t['family'], t['group']) for t in known if t['id'] in recalled and t['channel'] == 'K2' and t.get('group') is not None}
        adj = sum(c['support'] in ('correct', 'wrong') for c in cs)
        target_cov = ratio(len(known), len(ts))
        candidate_cov = ratio(adj, len(cs))
        contributing = len({t['family'] for t in known})
        critical = sum(bool(c.get('critical')) for c in false_release)
        ready = contributing >= 2 and len(known) >= 10 and adj >= 10 and target_cov['value'] is not None and target_cov['value'] >= .8 and candidate_cov['value'] is not None and candidate_cov['value'] >= .8 and bool(reviewed_release)
        return {
            "targets": len(ts), "target_status": dict(Counter(t['status'] for t in ts)),
            "candidates": len(cs), "candidate_support": dict(Counter(c['support'] for c in cs)),
            "dispositions": dict(Counter(c['disposition'] for c in cs)),
            "candidate_accuracy": ratio(tp, tp + fp),
            "released_candidate_accuracy": ratio(len(released_correct), len(adjudicated_release)),
            "source_recall": ratio(len(recalled), len(known)),
            "source_omission": ratio(len(known) - len(recalled), len(known)),
            "k2_group_omission": ratio(len(groups - found_groups), len(groups)),
            "false_release": ratio(len(false_release), len(reviewed_release)),
            "false_reject": ratio(sum(c['disposition'] == 'reject' for c in eligible), len(eligible)),
            "eligible_isolated": sum(c['disposition'] == 'isolate' for c in eligible),
            "critical_false_release": critical,
            "target_coverage": target_cov, "candidate_coverage": candidate_cov,
            "known_contributing_families": contributing, "gate_sufficient": ready,
            "threshold_pass": (tp / (tp + fp) >= .95 and len(recalled) / len(known) >= .90 and critical == 0)
            if ready and tp + fp and known else None,
        }

    results = []
    for p in plans:
        for layer in ('source', 'release', 'complex', 'directed'):
            for f in [None] + families:
                for ch in [None] + channels:
                    results.append({"plan": p, "family": f, "channel": ch, "layer": layer, **aggregate(p, f, ch, layer)})
    paired = []
    for left, right in book.get('pair_order', []):
        if left not in plans or right not in plans:
            raise ValueError('invalid pair')
        for ch in channels:
            known = [t for t in targets if t['layer'] == 'source' and t['channel'] == ch and t['status'] == 'known']
            def state(p, t):
                return any(c['plan'] == p and c.get('target') == t['id'] and c['support'] == 'correct'
                           and c['disposition'] == 'release' for c in candidates)
            transitions = Counter(f"{int(state(left,t))}->{int(state(right,t))}" for t in known)
            # Only explicitly linked lineages are comparable; absent outputs remain absent.
            lineage_rows = {}
            for c in candidates:
                if c['plan'] in (left, right) and c['channel'] == ch and c['layer'] == 'source' and c.get('lineage'):
                    key = (c['family'], c['lineage'])
                    per_plan = lineage_rows.setdefault(key, {})
                    if c['plan'] in per_plan:
                        raise ValueError('ambiguous lineage within plan')
                    per_plan[c['plan']] = c
            candidate_transitions = {}
            for field in ('support', 'disposition', 'eligible'):
                counts = Counter()
                for row in lineage_rows.values():
                    if left in row and right in row:
                        counts[f"{row[left][field]}->{row[right][field]}"] += 1
                candidate_transitions[field] = dict(sorted(counts.items()))
            paired.append({"from": left, "to": right, "channel": ch, "target_recall_transitions": dict(sorted(transitions.items())), "target_count": len(known), "candidate_transitions": candidate_transitions, "aligned_lineages": sum(left in row and right in row for row in lineage_rows.values()), "unpaired_lineages": sum(not (left in row and right in row) for row in lineage_rows.values())})
    return {"protocol": "k4-quality-0.1", "results": results, "paired": paired}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python score.py <opaque_book.json>')
    with open(sys.argv[1], encoding='utf-8') as handle:
        print(json.dumps(score(json.load(handle)), ensure_ascii=False, sort_keys=True, indent=2))
