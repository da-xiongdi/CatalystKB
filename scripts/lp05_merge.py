"""Build a local LP-05 review index from frozen, replayed screening evidence."""
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path('.catalystkb/lp05').resolve()))
from catalystkb.lp04_round_v2 import _load, _sha
from catalystkb.lp04_sampling import canonical
from prepare_scope import ROUND, PREDICTIONS_SHA
from run_first_500 import DESTINATION as FIRST, SCOPE_PATH, SCOPE_SHA, prepare, replay
from run_remaining import DESTINATION as REST, freeze


def main():
    scope = _load(SCOPE_PATH, SCOPE_SHA)
    prior = _load(ROUND / 'full-pool-evidence-20261210.json', PREDICTIONS_SHA)
    prior_by_doi = {r['doi']: r for r in prior['versions']}
    rows = []
    for row in scope['reused']:
        p = prior_by_doi[row['doi']]
        assert (p['fingerprint'], p['status']) == (row['fingerprint'], row['original_status'])
        rows.append(dict(doi=row['doi'], fingerprint=row['fingerprint'], status=p['status'],
                         source='LP-04', batch=p['batch'], reasons=p['reasons'],
                         review={k: row[k] for k in ('review_workbook_row', 'reviewed_relevance') if k in row},
                         evidence_path=str(ROUND / 'full-pool-evidence-20261210.json')))
    summaries = {}
    for name, root, prepared, expected in (
        ('first_500', FIRST, prepare(write=False), 500),
        ('remaining_1224', REST, freeze(write=False), 1224),
    ):
        _, batches, plan_sha = prepared
        summary = replay(batches, root=root)
        assert summary['completed_batches'] == len(batches) and summary['complete_dois'] == expected
        summaries[name] = dict(plan_sha256=plan_sha, **summary)
        for batch, (items, manifest) in batches.items():
            path = root / batch / 'predictions.sqlite3'
            digest = _sha(path.read_bytes())
            with sqlite3.connect(path.resolve().as_uri() + '?mode=ro&immutable=1', uri=True) as db:
                events = db.execute("SELECT kind,data FROM events ORDER BY seq").fetchall()
            assert events[-1][0] == 'complete'
            results = json.loads(events[-1][1])['results']
            inputs = {item.doi: item.versions[0].identity.input_sha256 for item in items}
            assert len(results) == len(inputs) and {r['doi'] for r in results} == inputs.keys()
            for result in results:
                doi = result['doi']
                rows.append(dict(doi=doi, fingerprint=inputs[doi], status=result['status'],
                                 source='LP-05', batch=batch, reasons=result['reasons'],
                                 k2=result.get('k2'), k3=result.get('k3'),
                                 evidence_path=str(path), evidence_sha256=digest))
            assert _sha(path.read_bytes()) == digest
    for row in scope['registry_pending']:
        rows.append(dict(doi=row['doi'], fingerprints=row['fingerprints'], status='registry_pending',
                         source='LP-02', blockers=row['blockers'], evidence_path=str(SCOPE_PATH)))
    frame = {r['doi']: r['fingerprint'] for r in scope['reused'] + scope['new_candidates']}
    assert len(rows) == len({r['doi'] for r in rows}) == 2175
    assert {r['doi']: r['fingerprint'] for r in rows if r['status'] != 'registry_pending'} == frame
    counts = dict(sorted(Counter(r['status'] for r in rows).items()))
    output = dict(version='lp05-merged-review-index-1.0', scope_sha256=SCOPE_SHA,
                  lp04_predictions_sha256=PREDICTIONS_SHA, summaries=summaries, counts=counts,
                  note='Original dispositions preserved; review labels are separate. Not a release or LP-06 snapshot.',
                  records=sorted(rows, key=lambda r: r['doi']))
    raw = canonical(output)
    target = Path('.catalystkb/lp05/merged-review-index-20261214.json')
    if target.exists():
        assert target.read_bytes() == raw, 'Existing index differs; preserve it and investigate.'
    else:
        target.write_bytes(raw)
    print(json.dumps(dict(path=str(target), sha256=_sha(raw), counts=counts, summaries=summaries), ensure_ascii=False))


if __name__ == '__main__':
    main()
