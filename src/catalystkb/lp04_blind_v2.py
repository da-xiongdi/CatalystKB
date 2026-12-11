"""Prepare locally sealed LP-04 V2 independent human review packets."""
import base64
import csv
import html
import re
import hashlib
import io
import json
import secrets
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from catalystkb.literature import LiteratureRegistry
from catalystkb.literature_pool import ScopusIntake
from catalystkb.lp04_blind import (dpapi, read_sealed, publish_directory, packet_html,
                                   hashes, FIELDS, write_once)
from catalystkb.lp04_round_v2 import _load, _bytes
from catalystkb.screening import CONTRACT_VERSION_V2, freeze_doi, fingerprint

VERSION = 'lp04-human-reference-2.4'
INSTRUCTIONS = '''# 独立人工参考：三维判读
仅根据提供的题录，先识别研究部分，分别记录同一部分的 D1、D2、D3 支持、反证或不可判及证据位置；禁止拼接不同研究部分的证据。
D1：与 CO₂ 加氢制甲醇目标催化研究的关联；目标催化剂 CO 共生成、微观 CO 路径、RWGS、低或零甲醇选择性以及目标关联理论研究可相关。纯间接法工艺和无目标关联的独立反应可构成反证。
D2：热催化；D3：Cu 为主或共主活性角色。常见体系名称或 Cu 含量不足以单独确认 D3。
记录版本身份或内容冲突，不得擅自合并；摘要缺失应保留缺失，不得猜测。综述的 K2 非判断不得视为否定或肯定。证据不足时标不可判。记录研究部分、证据位置、边界及理由；独立完成，不参考另一评阅者或模型意见。
题录原文可能包含可识别信息；请勿主动检索身份。仅按获准范围保存和传递材料。
'''.encode('utf-8')
COLUMNS = ('blind_id', 'binding', 'study_part', 'scope_complete', 'd1', 'd2', 'd3', 'd1_evidence', 'd2_evidence', 'd3_evidence',
           'identity_conflict', 'missing_abstract', 'k2', 'reference', 'boundaries', 'reason')

# 2.4 requires a new packet; previously prepared packets are immutable.
ATTESTATION = 'I personally made these judgments as the named human reviewer.'
INSTRUCTIONS += ("\nUse one row for each uniquely named study part with the same blind_id and binding. Repeat DOI-level reference and scope_complete on every row. scope_complete is yes only when all relevant parts were assessed. "
                 "For each D1/D2/D3 provide separate evidence as V1/Title:verbatim quote or V1/Abstract:verbatim quote, or none for unjudgeable. [No abstract available] indicates missing text and is not evidence. "
                 "Use support, oppose, or unjudgeable for each dimension; reference is relevant, irrelevant, or unjudgeable. "
                 "Conflict and missing abstract are yes/no/unjudgeable; K2 is yes/no/not_judged/unjudgeable; boundaries must be none or | separated labels from co_coproduction, co_pathway, target_rwgs, low_selectivity, theory, staged, mixed_feed, multi_system, copper_role, nonthermal, cu_promoter, non_copper, other_reaction, abstract_missing, registry_pending, review. "
                 "An absent abstract prevents irrelevant; relevant requires sufficient title evidence for all three dimensions of the same part. Unresolved identity conflicts require unjudgeable; incomplete scope prevents irrelevant. "
                 "These structural checks cannot establish scientific meaning; reviewers must independently judge each quote.\n").encode('utf-8')


def members(manifest):
    if manifest['version'] != 'lp04-round-2.0' or manifest['contract_version'] != CONTRACT_VERSION_V2:
        raise ValueError('unexpected round or contract')
    selected = {}
    for group, entries in manifest['allocation']['sets'].items():
        for entry in entries:
            doi = entry['doi']
            if doi in selected or doi not in manifest['groups']:
                raise ValueError('duplicate or unknown member')
            selected[doi] = {'group': group, 'snapshot': manifest['groups'][doi]['screening_input']}
    if set(selected) != set(manifest['groups']):
        raise ValueError('membership differs from frozen groups')
    return selected


def records_from_snapshot(registry_dir, selected, old_groups):
    # The snapshot contains sensitive registry data. Normal exit cleans it; a process
    # crash can leave the lp04-v2-read-* directory for local cleanup in registry_dir.
    # Keep it beside the private registry rather than in the system temp directory.
    with tempfile.TemporaryDirectory(prefix='lp04-v2-read-', dir=Path(registry_dir)) as temporary:
        source = LiteratureRegistry(Path(registry_dir))
        with closing(source._connect(write=False)) as db, closing(sqlite3.connect(Path(temporary) / 'registry.sqlite3')) as copy:
            db.backup(copy)
        intake = ScopusIntake(LiteratureRegistry(Path(temporary)))
        records = {}
        for doi, member in selected.items():
            record = intake.doi(doi, details=True)
            origins = [{key: row[key] for key in ('batch_sha256', 'row_number', 'disposition', 'document_type')}
                       | {'row_sha256': fingerprint(row['values'])} for row in record['sources']]
            if origins != old_groups[doi]['sources']:
                raise ValueError('source identity or content differs from frozen frame')
            frozen = freeze_doi(record, contract_version=CONTRACT_VERSION_V2).model_dump(mode='json', by_alias=True)
            for version in frozen['versions']:
                del version['fields']
            if frozen != member['snapshot']:
                raise ValueError('frozen source identity or selected content differs')
            records[doi] = [{field: row['values'].get(field) for field in FIELDS}
                            for row in record['sources']]
        return records


def template(custody, role):
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    for ident in sorted(custody['rows']):
        binding = hashlib.sha256(_bytes([custody['round'], custody['manifest_sha256'], role, ident])).hexdigest()
        writer.writerow([ident, binding] + [''] * (len(COLUMNS) - 2))
    return out.getvalue().encode('utf-8-sig')


def prepare(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path):
    manifest = _load(manifest_path, manifest_sha256)
    selected = members(manifest)
    old = _load(old_manifest_path, manifest['inputs']['old_manifest_sha256'])
    records = records_from_snapshot(registry_dir, selected, old['groups'])
    identifiers = {doi: secrets.token_hex(16) for doi in selected}
    if len(set(identifiers.values())) != len(identifiers):
        raise ValueError('blind ID collision')
    custody = {'version': VERSION, 'manifest_sha256': manifest_sha256, 'round': secrets.token_hex(32),
               'rows': {identifiers[doi]: {'doi': doi, **member} for doi, member in selected.items()}}
    def populate(directory):
        (directory / 'custody').mkdir()
        for role in ('A', 'B'):
            packet = directory / ('reviewer-' + role)
            packet.mkdir()
            (packet / 'catalogue.html').write_bytes(packet_html(custody, records, set(custody['rows'])))
            (packet / 'return.csv').write_bytes(template(custody, role))
            (packet / 'instructions.md').write_bytes(INSTRUCTIONS)
        custody['packet_sha256'] = {role: hashes(directory / ('reviewer-' + role)) for role in ('A', 'B')}
        (directory / 'custody' / 'manifest.dpapi').write_bytes(dpapi(_bytes(custody)))
    publish_directory(Path(destination), populate)


def verify(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path):
    destination = Path(destination)
    manifest = _load(manifest_path, manifest_sha256)
    selected = members(manifest)
    old = _load(old_manifest_path, manifest['inputs']['old_manifest_sha256'])
    records = records_from_snapshot(registry_dir, selected, old['groups'])
    custody = read_sealed(destination / 'custody' / 'manifest.dpapi')
    mapped = {row['doi']: {k: v for k, v in row.items() if k != 'doi'} for row in custody['rows'].values()}
    if (custody['version'] != VERSION or custody['manifest_sha256'] != manifest_sha256
            or mapped != selected or len(mapped) != len(custody['rows'])
            or any(len(i) != 32 or any(c not in '0123456789abcdef' for c in i) for i in custody['rows'])):
        raise ValueError('custody mismatch')
    for role in ('A', 'B'):
        packet = destination / ('reviewer-' + role)
        if (hashes(packet) != custody['packet_sha256'][role]
                or (packet / 'catalogue.html').read_bytes() != packet_html(custody, records, set(custody['rows']))
                or (packet / 'return.csv').read_bytes() != template(custody, role)
                or (packet / 'instructions.md').read_bytes() != INSTRUCTIONS):
            raise ValueError('packet integrity mismatch')
    return {'count': len(mapped), 'packet_sha256': custody['packet_sha256']}


def _parse_return(raw, custody, role, records, ids, bindings):
    try:
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError('invalid return columns')
        rows = {}
        for row in reader:
            ident = row.get('blind_id')
            if None in row or None in row.values() or ident not in ids:
                raise ValueError('extra or malformed return row')
            if row['binding'] != bindings[ident]:
                raise ValueError('return role or binding mismatch')
            if any(not row[k].strip() for k in COLUMNS[2:]):
                raise ValueError('missing judgment fields')
            parts = rows.setdefault(ident, [])
            if any(p['study_part'].strip().casefold() == row['study_part'].strip().casefold() for p in parts):
                raise ValueError('duplicate study part')
            if any(row[k] not in ('support', 'oppose', 'unjudgeable') for k in ('d1', 'd2', 'd3')):
                raise ValueError('invalid dimension judgment')
            if row['reference'] not in ('relevant', 'irrelevant', 'unjudgeable'):
                raise ValueError('invalid relevance')
            if row['identity_conflict'] not in ('yes', 'no', 'unjudgeable') or row['missing_abstract'] not in ('yes', 'no', 'unjudgeable'):
                raise ValueError('invalid conflict or missingness judgment')
            if row['k2'] not in ('yes', 'no', 'not_judged', 'unjudgeable') or row['scope_complete'] not in ('yes', 'no'):
                raise ValueError('invalid K2 or scope judgment')
            from catalystkb.lp04_evaluation import parse_boundaries_v2
            parse_boundaries_v2(row['boundaries'])
            blockers = custody['rows'][ident]['snapshot'].get('blockers', [])
            if blockers and row['identity_conflict'] == 'no':
                raise ValueError('frozen blockers cannot be denied')
            if (blockers or row['identity_conflict'] != 'no') and row['reference'] != 'unjudgeable':
                raise ValueError('identity conflict requires unjudgeable')
            versions = records[custody['rows'][ident]['doi']]
            cited = set()
            for dimension in ('d1', 'd2', 'd3'):
                evidence = row[dimension + '_evidence']
                if evidence == 'none' and row[dimension] == 'unjudgeable':
                    continue
                for citation in evidence.splitlines():
                    match = re.fullmatch(r'V([1-9][0-9]*)/([^:]+):(.+)', citation)
                    if not match or match[2] not in ('Title', 'Abstract') or int(match[1]) > len(versions):
                        raise ValueError('invalid dimension evidence location')
                    cited.add(int(match[1]))
                    value = versions[int(match[1]) - 1].get(match[2])
                    if (value is None or (match[2] == 'Abstract' and str(value).strip().casefold() == '[no abstract available]')
                            or match[3] not in str(value)):
                        raise ValueError('dimension evidence quote differs from source')
            if len(cited) > 1:
                raise ValueError('study part evidence combines versions')
            if cited:
                version = versions[next(iter(cited)) - 1]
                abstract = str(version.get('Abstract') or '').strip()
                missing = not abstract or abstract.casefold() == '[no abstract available]'
                if row['missing_abstract'] != ('yes' if missing else 'no'):
                    raise ValueError('missing abstract judgment differs from cited version')
            elif row['missing_abstract'] == 'no':
                raise ValueError('abstract state cannot be confirmed without a source')
            if row['missing_abstract'] != 'no' and row['reference'] == 'irrelevant':
                raise ValueError('missing abstract cannot support irrelevant')
            parts.append({k: row[k] for k in COLUMNS[2:]})
        if set(rows) != set(ids):
            raise ValueError('missing return rows')
        for parts in rows.values():
            if any(len({p[k] for p in parts}) != 1 for k in ('reference', 'scope_complete', 'identity_conflict')):
                raise ValueError('inconsistent DOI-level judgment')
            reference = parts[0]['reference']
            if reference == 'relevant':
                support = [p for p in parts if all(p[d] == 'support' for d in ('d1', 'd2', 'd3'))]
                if not support:
                    raise ValueError('relevant requires three supported dimensions in one part')
                if not any(p['missing_abstract'] == 'no' or all(
                        all(re.match(r'V[1-9][0-9]*/Title:', line) for line in p[d + '_evidence'].splitlines())
                        for d in ('d1', 'd2', 'd3')) for p in support):
                    raise ValueError('missing abstract relevant requires title evidence for each dimension')
            if reference == 'irrelevant':
                if parts[0]['scope_complete'] != 'yes' or any(not any(p[d] == 'oppose' for d in ('d1', 'd2', 'd3')) for p in parts):
                    raise ValueError('irrelevant requires complete scope and opposed dimension for each part')
            parts.sort(key=lambda p: p['study_part'].strip().casefold())
        return rows
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('invalid CSV') from exc


def _bindings(custody, role, ids, inputs=None):
    if inputs is None:
        return {ident: hashlib.sha256(_bytes([custody['round'], custody['manifest_sha256'], role, ident])).hexdigest() for ident in ids}
    return {ident: hashlib.sha256(_bytes([custody['round'], custody['manifest_sha256'], role, ident, inputs])).hexdigest() for ident in ids}


def _receipt(path, custody, role, records, ids, inputs=None):
    saved = read_sealed(path / 'custody' / ('return-' + role + '.dpapi'))
    raw = base64.b64decode(saved['raw'], validate=True)
    if (saved['role'] != role or saved['round'] != custody['round'] or saved['inputs'] != inputs
            or saved['sha256'] != hashlib.sha256(raw).hexdigest()):
        raise ValueError('sealed return mismatch')
    a = saved.get('attestation', {})
    if (a.get('source') != 'human' or not isinstance(a.get('reviewer'), str) or not a['reviewer'].strip()
            or a.get('declaration') != ATTESTATION):
        raise ValueError('invalid human attestation')
    return saved, _parse_return(raw, custody, role, records, ids, _bindings(custody, role, ids, inputs))


def _context(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path):
    verify(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path)
    manifest = _load(manifest_path, manifest_sha256)
    selected = members(manifest)
    old = _load(old_manifest_path, manifest['inputs']['old_manifest_sha256'])
    records = records_from_snapshot(registry_dir, selected, old['groups'])
    return read_sealed(Path(destination) / 'custody' / 'manifest.dpapi'), records


def _votes(path, custody, records):
    ids = set(custody['rows'])
    a, av = _receipt(path, custody, 'A', records, ids)
    b, bv = _receipt(path, custody, 'B', records, ids)
    # All recorded judgments are preserved and any difference goes to C.
    disputes = {i for i in ids if av[i] != bv[i]}
    return {'A': a['sha256'], 'B': b['sha256']}, av, bv, disputes


def receive(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path, role, source, attestation):
    if (not isinstance(attestation, dict) or set(attestation) != {'source', 'reviewer', 'declaration'}
            or attestation['source'] != 'human' or not isinstance(attestation['reviewer'], str)
            or not attestation['reviewer'].strip() or attestation['declaration'] != ATTESTATION):
        raise ValueError('explicit named human attestation required; identity is not verified')
    if role not in ('A', 'B', 'C'):
        raise ValueError('invalid human role')
    path = Path(destination)
    custody, records = _context(path, manifest_path, manifest_sha256, registry_dir, old_manifest_path)
    inputs, ids = None, set(custody['rows'])
    if role == 'C':
        inputs, _, _, ids = _votes(path, custody, records)
        if not ids:
            raise ValueError('no disputes')
        _verify_c(path, custody, records, inputs, ids)
    for other in ('A', 'B', 'C'):
        other_path = path / 'custody' / ('return-' + other + '.dpapi')
        if other != role and other_path.exists():
            other_attestation = read_sealed(other_path)['attestation']
            if other_attestation['reviewer'].strip().casefold() == attestation['reviewer'].strip().casefold():
                raise ValueError('reviewer identity repeated across roles')
    raw = Path(source).read_bytes()
    _parse_return(raw, custody, role, records, ids, _bindings(custody, role, ids, inputs))
    saved = {'role': role, 'round': custody['round'], 'inputs': inputs,
             'sha256': hashlib.sha256(raw).hexdigest(), 'raw': base64.b64encode(raw).decode('ascii'),
             'attestation': attestation}
    target = path / 'custody' / ('return-' + role + '.dpapi')
    if target.exists():
        previous, _ = _receipt(path, custody, role, records, ids, inputs)
        if previous != saved:
            raise ValueError('human return already sealed')
    else:
        write_once(target, dpapi(_bytes(saved)))
    return {'role': role, 'count': len(ids), 'sha256': saved['sha256']}


def _c_files(custody, records, inputs, av, bv, ids):
    catalogue = packet_html(custody, records, ids).decode('utf-8')
    opinions = ''.join('<section><h2>' + html.escape(i) + '</h2><pre>' +
                       html.escape(json.dumps({'A': av[i], 'B': bv[i]}, ensure_ascii=False, indent=2)) +
                       '</pre></section>' for i in sorted(ids))
    catalogue = catalogue.replace('</html>', opinions + '</html>').encode('utf-8')
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    bindings = _bindings(custody, 'C', ids, inputs)
    for ident in sorted(ids):
        writer.writerow([ident, bindings[ident]] + [''] * (len(COLUMNS) - 2))
    return {'catalogue.html': catalogue, 'return.csv': out.getvalue().encode('utf-8-sig'),
            'instructions.md': ('C adjudicator: examine the blinded catalogue and the A/B opinions below independently; resolve each dispute using the same three-dimensional rules. Do not consult model outputs. The attached A/B opinions are provided solely to identify the disagreement.\n').encode('utf-8') + INSTRUCTIONS.replace('\u4e0d\u53c2\u8003\u53e6\u4e00\u8bc4\u9605\u8005\u6216\u6a21\u578b\u610f\u89c1'.encode('utf-8'), '\u4e0d\u53c2\u8003\u6a21\u578b\u610f\u89c1'.encode('utf-8'))}


def _verify_c(path, custody, records, inputs, ids):
    _, av, bv, actual = _votes(path, custody, records)
    if ids != actual:
        raise ValueError('dispute mismatch')
    files = _c_files(custody, records, inputs, av, bv, ids)
    directory = path / 'adjudicator'
    if set(p.name for p in directory.iterdir()) != set(files) or any((directory / name).read_bytes() != raw for name, raw in files.items()):
        raise ValueError('adjudication packet integrity mismatch')


def adjudicate(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path):
    path = Path(destination)
    custody, records = _context(path, manifest_path, manifest_sha256, registry_dir, old_manifest_path)
    inputs, av, bv, ids = _votes(path, custody, records)
    if not ids:
        return {'disputes': 0}
    files = _c_files(custody, records, inputs, av, bv, ids)
    def populate(directory):
        for name, raw in files.items():
            (directory / name).write_bytes(raw)
    publish_directory(path / 'adjudicator', populate)
    return {'disputes': len(ids)}


def _reference(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path):
    path = Path(destination)
    custody, records = _context(path, manifest_path, manifest_sha256, registry_dir, old_manifest_path)
    inputs, av, bv, ids = _votes(path, custody, records)
    cv = {}
    if ids:
        _verify_c(path, custody, records, inputs, ids)
        c, cv = _receipt(path, custody, 'C', records, ids, inputs)
        inputs['C'] = c['sha256']
    bundle = {'version': VERSION, 'source': 'human', 'manifest_sha256': manifest_sha256,
              'round': custody['round'], 'input_sha256': inputs,
              'attestations': {role: read_sealed(path / 'custody' / ('return-' + role + '.dpapi'))['attestation'] for role in inputs},
              'identity_verification': 'self-declared, not verified',
              'rows': {i: {'A': av[i], 'B': bv[i], 'C': cv.get(i),
                           'decision': cv[i] if i in ids else av[i],
                           'decision_source': 'human_C' if i in ids else 'human_A_B_agreement'} for i in sorted(av)}}
    reviewers = [a['reviewer'].strip().casefold() for a in bundle['attestations'].values()]
    if len(set(reviewers)) != len(reviewers):
        raise ValueError('reviewer identity repeated across roles')
    return custody, bundle


def replay_reference(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path):
    custody, bundle = _reference(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path)
    if read_sealed(Path(destination) / 'custody' / 'reference.dpapi') != bundle:
        raise ValueError('sealed human reference mismatch')
    return bundle, custody


def finalize(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path):
    custody, bundle = _reference(destination, manifest_path, manifest_sha256, registry_dir, old_manifest_path)
    target = Path(destination) / 'custody' / 'reference.dpapi'
    if target.exists():
        if read_sealed(target) != bundle:
            raise ValueError('human reference already sealed')
    else:
        write_once(target, dpapi(_bytes(bundle)))
    return {'count': len(bundle['rows']), 'disputes': sum(row['C'] is not None for row in bundle['rows'].values()), 'source': 'human'}
