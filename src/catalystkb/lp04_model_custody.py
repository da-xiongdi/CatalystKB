"""Validation and local custody for the LP-04 model adjudication revision."""
import base64
import csv
import io
import json
import re
from collections import Counter

from catalystkb import lp04_blind as blind


VERSION = 'lp04-model-reference-1.0'
REVIEW_VERSION = 'lp04-boundary-review-1.0'
MODEL = 'gpt-6-luna'
EFFORT = 'high'
LOCATION = re.compile(r'V[1-9][0-9]*/(?:Title|Abstract|Document Type|Source title|Year)')


def csv_rows(raw):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    if tuple(reader.fieldnames or ()) != blind.COLUMNS:
        raise ValueError('invalid model return columns')
    return list(reader)


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=blind.COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


def checked_return(raw, custody, disputes, inputs):
    parsed = blind.parse_return(raw, custody, 'C', set(disputes), inputs)
    if list(parsed) != sorted(disputes):
        raise ValueError('model return order differs from dispute template')
    return parsed


def gap_rows(rows):
    """Recompute the recorded format gaps in the original, frozen return."""
    return {number: row for number, row in enumerate(rows, 1)
            if row['boundaries'].strip() and not LOCATION.search(row['reason'])}


def original_run(path, custody, records, original_file, execution_file, expected_execution_sha256):
    inputs, agreed, disputes = blind.compare(path, custody)
    packet = path / 'adjudicator'
    materials = blind.hashes(packet)
    if (set(materials) != {'catalogue.html', 'instructions.md', 'return.csv'}
            or (packet / 'catalogue.html').read_bytes() != blind.packet_html(custody, records, disputes, disputes)
            or (packet / 'return.csv').read_bytes() != blind.template(custody, 'C', disputes, inputs)):
        raise ValueError('blind adjudication packet differs from sealed A/B inputs')
    if any(materials['instructions.md'] != custody['packet_sha256'][role]['instructions.md'] for role in blind.ROLES):
        raise ValueError('blind adjudication instructions differ from frozen reviewer instructions')
    original = original_file.read_bytes()
    execution = execution_file.read_bytes()
    execution_sha256 = blind.digest_bytes(execution)
    if execution_sha256 != expected_execution_sha256:
        raise ValueError('original execution receipt differs from recorded fingerprint')
    run = json.loads(execution)
    parsed = checked_return(original, custody, disputes, inputs)
    if (run['adjudicator_source'] != 'model' or run['model'] != MODEL or run['reasoning_effort'] != EFFORT
            or run['human_returns_sha256'] != inputs or run['materials_sha256'] != materials
            or run['sha256'] != blind.digest_bytes(original) or run['rows'] != len(parsed)
            or run['counts'] != dict(Counter(vote['reference'] for vote in parsed.values()))):
        raise ValueError('original execution receipt binding differs')

    batch_hashes, votes = {}, {}
    for file in sorted(execution_file.parent.glob('batch-*.json')):
        raw = file.read_bytes()
        batch = json.loads(raw)
        if (batch['model'] != MODEL or batch['effort'] != EFFORT or batch['materials'] != materials
                or not batch['rows']):
            raise ValueError('original saved batch source differs')
        batch_hashes[file.name] = blind.digest_bytes(raw)
        for vote in batch['rows']:
            number = vote['row']
            if type(number) is not int or number in votes:
                raise ValueError('invalid or duplicate original saved batch row')
            votes[number] = vote
    rows = csv_rows(original)
    if len(batch_hashes) != run['batch_count'] or set(votes) != set(range(1, len(rows) + 1)):
        raise ValueError('original saved batch count or membership differs')
    rebuilt, before = [], []
    for number, row in enumerate(rows, 1):
        vote = votes[number]
        raw_row = dict(row, reference=vote['reference'], reason=vote['reason'],
                       boundaries='|'.join(vote['boundaries']), evidence='|'.join(vote['evidence']))
        evidence = dict.fromkeys([*vote['evidence'], *LOCATION.findall(vote['reason'])])
        before.append(raw_row)
        rebuilt.append(dict(raw_row, evidence='|'.join(evidence)))
    if (csv_bytes(rebuilt) != original
            or sum(a != b for a, b in zip(rebuilt, before, strict=True)) != run['evidence_columns_reconciled']):
        raise ValueError('original model return fails saved batch replay')

    vault = path / 'custody'
    return {
        'original': original, 'execution': execution, 'rows': rows, 'agreed': agreed,
        'disputes': disputes, 'inputs': inputs,
        'binding': {
            'custody_sha256': blind.digest_bytes((vault / 'manifest.dpapi').read_bytes()),
            'human_returns_sha256': inputs,
            'human_seals_sha256': {role: blind.digest_bytes((vault / f'return-{role}.dpapi').read_bytes())
                                   for role in blind.ROLES},
            'materials_sha256': materials,
            'original_return_sha256': run['sha256'],
            'original_batch_csv_sha256': blind.digest_bytes(csv_bytes(before)),
            'execution_sha256': execution_sha256,
            'saved_batches_sha256': batch_hashes,
        },
    }


def revise(rows, reviews, custody, *, partial=False):
    gaps = gap_rows(rows)
    revised = [dict(row) for row in rows]
    seen = set()
    for review in reviews:
        number = review['row']
        if type(number) is not int or number in seen or number not in gaps:
            raise ValueError('unexpected or duplicate reviewed row')
        seen.add(number)
        row = gaps[number]
        tags = row['boundaries'].split('|')
        assessments = review['boundaries']
        if Counter(item['code'] for item in assessments) != Counter(tags):
            raise ValueError('review must account for every original boundary')
        member = custody['rows'][row['blind_id']]
        missing = set(member['missing_locations'])
        available = {f'V{n}/{field}' for n in range(1, len(member['sources']) + 1) for field in blind.FIELDS}
        reason = [row['reason'], '边界复核（采用下列结果）']
        evidence = list(map(str.strip, row['evidence'].split('|')))
        retained = []
        for item in sorted(assessments, key=lambda item: tags.index(item['code'])):
            code, locations, detail = item['code'], item['locations'], item['reason'].strip()
            cited = LOCATION.findall(detail)
            if (not detail or len(set(locations)) != len(locations) or not set(locations) <= available
                    or not set(cited) <= available):
                raise ValueError('invalid reviewed boundary reason or locator')
            if locations:
                if code == 'abstract_missing':
                    if any(not loc.endswith('/Abstract') or loc not in missing for loc in locations):
                        raise ValueError('abstract-missing boundary requires missing abstract')
                elif set(locations) & missing:
                    raise ValueError('supported boundary cites a missing field')
                retained.append(code)
                evidence.extend(locations)
                reason.append(f'{code}（{"、".join(locations)}）：{detail}')
            else:
                reason.append(f'{code}（证据不足，移除）：{detail}')
            evidence.extend(cited)
        if not isinstance(review['relevance_issue'], str):
            raise ValueError('invalid relevance issue diagnostic')
        revised[number - 1].update(reason='\n'.join(reason), evidence='|'.join(dict.fromkeys(evidence)),
                                   boundaries='|'.join(retained))
    if not partial and seen != gaps.keys():
        raise ValueError('review coverage differs from boundary locator gaps')
    return csv_bytes(revised)


def checked_review(raw, file, run):
    audit = json.loads(raw)
    if (audit['version'] != REVIEW_VERSION or audit['source'] != 'codex_model'
            or audit['model'] != MODEL or audit['reasoning_effort'] != EFFORT
            or not audit['codex_cli'] or audit['binding'] != run['binding']):
        raise ValueError('boundary review receipt source or binding differs')
    hashes, rows = {}, []
    source_hash = blind.digest_bytes(blind.canonical(run['binding']))
    for batch_file in sorted(file.parent.glob('review-*.json')):
        batch_raw = batch_file.read_bytes()
        batch = json.loads(batch_raw)
        if (batch['source_sha256'] != source_hash or batch['model'] != MODEL
                or batch['reasoning_effort'] != EFFORT or not batch['rows']):
            raise ValueError('saved review batch source or binding differs')
        hashes[batch_file.name] = blind.digest_bytes(batch_raw)
        rows.extend(batch['rows'])
    if hashes != audit['review_batches_sha256'] or rows != audit['rows']:
        raise ValueError('boundary review receipt fails saved batch replay')
    return audit


def finalize_model(path, custody, records, original, execution, revision, review, expected_execution_sha256):
    run = original_run(path, custody, records, original, execution, expected_execution_sha256)
    review_raw = review.read_bytes()
    audit = checked_review(review_raw, review, run)
    revised = revision.read_bytes()
    if (blind.digest_bytes(revised) != audit['revised_sha256']
            or revised != revise(run['rows'], audit['rows'], custody)):
        raise ValueError('model revision differs from verified boundary review')
    decisions = checked_return(revised, custody, run['disputes'], run['inputs'])
    reviewed_ids = {row['blind_id'] for row in gap_rows(run['rows']).values()}
    rows = []
    for ident, member in sorted(custody['rows'].items()):
        model_decision = ident in decisions
        vote = decisions[ident] if model_decision else run['agreed'][ident]
        rows.append({'id': ident, 'group': member['group'], 'version_digest': member['version_digest'],
                     **vote, 'resolution': 'adjudicated' if model_decision else 'agreement',
                     'source': 'model_adjudication' if model_decision else 'human_agreement'})
        if model_decision:
            rows[-1]['boundary_reviewed_this_round'] = ident in reviewed_ids
    inputs = dict(run['binding'], revised_sha256=audit['revised_sha256'],
                  review_sha256=blind.digest_bytes(review_raw), review_batches_sha256=audit['review_batches_sha256'])
    source = dict(model=MODEL, reasoning_effort=EFFORT, adjudication_artifact='original_return_sha256',
                  review_artifact='review_sha256')
    issues = [dict(id=run['rows'][item['row'] - 1]['blind_id'], issue=item['relevance_issue'])
              for item in audit['rows'] if item['relevance_issue'].strip()]
    bundle = {'version': VERSION, 'round': custody['round'], 'sample_version': custody['sample_version'],
              'sample_digest': custody['sample_digest'], 'evaluation_use': 'pending', 'input_sha256': inputs,
              'model_source': source, 'rows': rows, 'pending_readjudication': issues, 'model_artifacts': {
                  name: base64.b64encode(raw).decode('ascii') for name, raw in
                  (('original', run['original']), ('execution', run['execution']), ('revision', revised),
                   ('review', review_raw))}}
    destination = path / 'custody' / 'model-reference.dpapi'
    if not destination.exists():
        try:
            blind.write_once(destination, blind.dpapi(blind.canonical(dict(bundle, sealed_at_utc=blind.timestamp()))))
        except FileExistsError:
            # Another writer published while this process was preparing the same seal.
            pass
    sealed_raw = destination.read_bytes()
    previous = json.loads(blind.dpapi(sealed_raw, decrypt=True))
    previous.pop('sealed_at_utc')
    if previous != bundle:
        raise ValueError('existing model reference seal differs from bound artifacts')
    return {'count': len(rows), 'human_agreement': len(rows) - len(decisions), 'model_adjudication': len(decisions),
            'relevance_issues': len(issues),
            'reviewed_rows': len(audit['rows']), 'reference_sha256': blind.digest_bytes(sealed_raw),
            'revised_sha256': inputs['revised_sha256'], 'review_sha256': inputs['review_sha256']}
