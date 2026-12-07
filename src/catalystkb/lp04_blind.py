"""Local-only preparation and custody of the LP-04 reference materials."""
import argparse
import base64
import csv
import html
import io
import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from catalystkb.literature_pool import _rows
from catalystkb.lp04_evaluation import BOUNDARIES, GROUPS, REF, load_json
from catalystkb.lp04_sampling import canonical, digest_bytes
from catalystkb.screening import fingerprint


ROOT = Path('.catalystkb/lp04')
PACKAGE = ROOT / 'blind-v1'
REGISTRY = Path('.catalystkb/literature/registry.sqlite3')
SAMPLE_SHA256 = '3fc25a1833dbecdda57d0f80ca904ae26f643cfd51902c936dd1302a6bba113e'
VERSION = 'lp04-human-reference-1.0'
FIELDS = ('Title', 'Abstract', 'Document Type', 'Source title', 'Year')
COLUMNS = ('blind_id', 'binding', 'reference', 'evidence', 'reason', 'boundaries')
ROLES = ('A', 'B')


def members(manifest):
    selected = {}
    seen = set()
    if set(manifest['sets']) != {*GROUPS, 'development'}:
        raise ValueError('invalid frozen sample groups')
    for group, entries in manifest['sets'].items():
        for entry in entries:
            doi = entry['doi']
            if doi in seen or doi not in manifest['groups']:
                raise ValueError('duplicate, cross-group or unknown DOI')
            seen.add(doi)
            if group in GROUPS:
                row = manifest['groups'][doi]
                selected[doi] = dict(group=group, allocation=entry['allocation'],
                                     cues=row['cues'], sources=row['sources'],
                                     version_digest=digest_bytes(canonical(row['screening_input'])),
                                     screening_versions=row['screening_input']['versions'])
    return selected


def bibliography(registry, selected):
    db = sqlite3.connect(registry.resolve().as_uri() + '?mode=ro', uri=True)
    try:
        db.execute('BEGIN')
        records = {}
        for doi, entry in selected.items():
            rows = _rows(db, 'doi = ?', (doi,))
            origins = [{key: row[key] for key in
                        ('batch_sha256', 'row_number', 'document_type', 'disposition')}
                       | {'row_sha256': fingerprint(row['values'])} for row in rows]
            if origins != entry['sources']:
                raise ValueError('registry source rows or fingerprints diverged')
            records[doi] = [
                {field: row['values'].get(field) for field in FIELDS} for row in rows
            ]
        return records
    finally:
        db.close()


def missing_locations(versions):
    return [
        f'V{number}/{field}'
        for number, fields in enumerate(versions, 1)
        for field, value in fields.items()
        if value is None or not str(value).strip()
        or (field == 'Abstract' and str(value).strip().casefold() == '[no abstract available]')
    ]


def new_round(manifest, sample_hash):
    rows = members(manifest)
    ids = {doi: secrets.token_hex(16) for doi in rows}
    if len(set(ids.values())) != len(ids):
        raise ValueError('blind ID collision')
    return {'version': VERSION, 'sample_version': manifest['version'],
            'sample_digest': sample_hash, 'round': secrets.token_hex(32),
            'rows': {ids[doi]: dict(meta, doi=doi) for doi, meta in rows.items()}}


def text_html(value):
    return html.escape(str(value), quote=True)


def packet_html(custody, records, ids, opinions=None):
    lines = [
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \x27none\x27; style-src \x27unsafe-inline\x27">',
        '<title>LP-04 人工盲评</title>',
        '<style>body{max-width:64rem;margin:2rem auto;padding:0 1rem;font:1rem/1.5 system-ui}'
        'section{border-top:1px solid #888;margin-top:2rem}dd{white-space:pre-wrap;overflow-wrap:anywhere}</style>',
        '<h1>LP-04 人工盲评</h1>',
        '<p>用浏览器查找 blind_id。仅依据本文件的题录，保留同一题录版本内的证据位置。</p>',
    ]
    for ident in sorted(ids):
        lines.append(f'<section><h2>{ident}</h2>')
        for number, fields in enumerate(records[custody['rows'][ident]['doi']], 1):
            lines.append(f'<h3>V{number}</h3><dl>')
            for field, value in fields.items():
                display = '（空白）' if value in (None, '') else text_html(value)
                lines.append(f'<dt>V{number}/{field}</dt><dd>{display}</dd>')
            lines.append('</dl>')
        if opinions is not None:
            for role, vote in zip(ROLES, opinions[ident]):
                lines.append(f'<h3>已封存判断 {role}</h3><dl>')
                for column in COLUMNS[2:]:
                    value = vote[column]
                    display = '|'.join(value) if isinstance(value, list) else value
                    lines.append(f'<dt>{column}</dt><dd>{text_html(display)}</dd>')
                lines.append('</dl>')
        lines.append('</section>')
    return ('\n'.join([*lines, '</html>']) + '\n').encode('utf-8')


def binding(custody, role, ident, inputs=None):
    row = custody['rows'][ident]
    return digest_bytes(canonical([custody['round'], role, ident, row['version_digest'], inputs]))


def template(custody, role, ids, inputs=None):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream)
    writer.writerow(COLUMNS)
    for ident in sorted(ids):
        writer.writerow([ident, binding(custody, role, ident, inputs), '', '', '', ''])
    return stream.getvalue().encode('utf-8-sig')


def parse_return(raw, custody, role, ids, inputs=None):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    if tuple(reader.fieldnames or []) != COLUMNS:
        raise ValueError('invalid return columns')
    saved = {}
    for number, row in enumerate(reader, 2):
        ident = row['blind_id']
        if None in row or None in row.values() or ident not in ids or ident in saved:
            raise ValueError(f'invalid, extra or duplicate return row {number}')
        if row['binding'] != binding(custody, role, ident, inputs):
            raise ValueError(f'role or version mismatch at return row {number}')
        if row['reference'] not in REF or not row['reason'].strip():
            raise ValueError(f'missing or invalid label or reason at return row {number}')
        evidence = [value.strip() for value in row['evidence'].split('|')]
        member = custody['rows'][ident]
        available = len(member['sources'])
        for location in evidence:
            match = re.fullmatch(r'V([1-9][0-9]*)/(.+)', location)
            if not match or match[2] not in FIELDS or int(match[1]) > available:
                raise ValueError(f'invalid evidence location at return row {number}')
        if row['reference'] != 'unjudgeable' and not set(evidence).difference(member['missing_locations']):
            raise ValueError(f'definitive label has only missing evidence at return row {number}')
        boundaries = [value.strip() for value in row['boundaries'].split('|')] if row['boundaries'].strip() else []
        if len(set(boundaries)) != len(boundaries) or set(boundaries).difference(BOUNDARIES):
            raise ValueError(f'invalid boundary at return row {number}')
        saved[ident] = {'reference': row['reference'], 'evidence': evidence,
                        'reason': row['reason'], 'boundaries': sorted(boundaries)}
    if saved.keys() != ids:
        raise ValueError(f'return missing {len(ids - saved.keys())} rows')
    return saved


def dpapi(raw, decrypt=False):
    """Windows current-user DPAPI. Transport uses captured pipes, never arguments."""
    method = 'Unprotect' if decrypt else 'Protect'
    script = (
        "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Security; "
        "$inputBytes=[Convert]::FromBase64String([Console]::In.ReadToEnd()); "
        f"$outputBytes=[Security.Cryptography.ProtectedData]::{method}("
        "$inputBytes,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser); "
        "[Console]::Write([Convert]::ToBase64String($outputBytes))"
    )
    result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                            input=base64.b64encode(raw), capture_output=True, check=False)
    if result.returncode:
        raise ValueError('Windows current-user seal unavailable or invalid')
    return base64.b64decode(result.stdout, validate=True)


def read_sealed(path):
    return json.loads(dpapi(path.read_bytes(), decrypt=True))


def write_once(path, raw):
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.lp04-')
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        os.unlink(temporary)


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def publish_directory(path, populate):
    if path.exists():
        raise ValueError('output directory already exists')
    temporary = Path(tempfile.mkdtemp(dir=path.parent, prefix='.lp04-'))
    try:
        populate(temporary)
        temporary.rename(path)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def write_packet(path, role, custody, records, ids, instructions, opinions=None, inputs=None):
    path.mkdir()
    (path / 'catalogue.html').write_bytes(packet_html(custody, records, ids, opinions))
    (path / 'return.csv').write_bytes(template(custody, role, ids, inputs))
    (path / 'instructions.md').write_bytes(instructions)


def hashes(path):
    return {item.name: digest_bytes(item.read_bytes()) for item in sorted(path.iterdir())}


def prepare(path, manifest, sample_hash, registry, instructions):
    custody = new_round(manifest, sample_hash)
    selected = {meta['doi']: meta for meta in custody['rows'].values()}
    records = bibliography(registry, selected)
    ids = set(custody['rows'])
    for meta in custody['rows'].values():
        meta['missing_locations'] = missing_locations(records[meta['doi']])

    def populate(directory):
        vault = directory / 'custody'
        vault.mkdir()
        for role in ROLES:
            write_packet(directory / f'reviewer-{role}', role, custody, records, ids, instructions)
        custody['packet_sha256'] = {role: hashes(directory / f'reviewer-{role}') for role in ROLES}
        custody['created_at_utc'] = timestamp()
        (vault / 'manifest.dpapi').write_bytes(dpapi(canonical(custody)))

    publish_directory(path, populate)


def verify(path, manifest, sample_hash, registry):
    vault = path / 'custody' / 'manifest.dpapi'
    custody = read_sealed(vault)
    expected = members(manifest)
    records = bibliography(registry, expected)
    for doi, row in expected.items():
        row['missing_locations'] = missing_locations(records[doi])
    mapped = {}
    for ident, row in custody['rows'].items():
        if not re.fullmatch('[0-9a-f]{32}', ident) or row['doi'] in mapped:
            raise ValueError('invalid or duplicate blind mapping')
        mapped[row['doi']] = {key: value for key, value in row.items() if key != 'doi'}
    if (custody['version'] != VERSION or custody['sample_digest'] != sample_hash
            or custody['sample_version'] != manifest['version'] or mapped != expected):
        raise ValueError('custody differs from frozen membership or versions')
    ids = set(custody['rows'])
    expected_catalogue = packet_html(custody, records, ids)
    for role in ROLES:
        packet = path / f'reviewer-{role}'
        if (hashes(packet) != custody['packet_sha256'][role]
                or (packet / 'catalogue.html').read_bytes() != expected_catalogue
                or (packet / 'return.csv').read_bytes() != template(custody, role, ids)):
            raise ValueError('review packet failed integrity check')
    return {'doi_count': len(ids), 'version_count': sum(map(len, records.values())),
            'group_counts': {g: sum(row['group'] == g for row in expected.values()) for g in GROUPS},
            'custody_sha256': digest_bytes(vault.read_bytes()), 'packet_sha256': custody['packet_sha256']}


def receipt(path, custody, role, ids, inputs=None):
    sealed = read_sealed(path / 'custody' / f'return-{role}.dpapi')
    raw = base64.b64decode(sealed['raw'], validate=True)
    if (sealed['role'] != role or sealed['round'] != custody['round'] or sealed['inputs'] != inputs
            or sealed['sha256'] != digest_bytes(raw)):
        raise ValueError('return seal differs from round or role')
    return sealed, parse_return(raw, custody, role, ids, inputs)


def receive(path, custody, role, source, ids, inputs=None):
    raw = source.read_bytes()
    parse_return(raw, custody, role, ids, inputs)
    sha256 = digest_bytes(raw)
    destination = path / 'custody' / f'return-{role}.dpapi'
    if destination.exists():
        sealed, _ = receipt(path, custody, role, ids, inputs)
        if sealed['sha256'] != sha256:
            raise ValueError('role already sealed with a different return')
    else:
        sealed = {'role': role, 'round': custody['round'], 'sha256': sha256, 'inputs': inputs,
                  'sealed_at_utc': timestamp(), 'raw': base64.b64encode(raw).decode('ascii')}
        write_once(destination, dpapi(canonical(sealed)))
    return {'role': role, 'count': len(ids), 'return_sha256': sha256,
            'seal_sha256': digest_bytes(destination.read_bytes())}


def compare(path, custody):
    ids = set(custody['rows'])
    a, first = receipt(path, custody, 'A', ids)
    b, second = receipt(path, custody, 'B', ids)
    disputes = {
        ident: (first[ident], second[ident]) for ident in sorted(ids)
        if any(first[ident][key] != second[ident][key] for key in ('reference', 'boundaries'))
    }
    return {'A': a['sha256'], 'B': b['sha256']}, first, disputes


def adjudicate(path, custody, records, instructions):
    inputs, _, disputes = compare(path, custody)
    if disputes:
        destination = path / 'adjudicator'
        with tempfile.TemporaryDirectory(dir=path, prefix='.lp04-') as temporary:
            packet = Path(temporary) / 'packet'
            write_packet(packet, 'C', custody, records, disputes, instructions, disputes, inputs)
            if destination.exists():
                if hashes(destination) != hashes(packet):
                    raise ValueError('existing adjudication packet differs from sealed returns')
            else:
                packet.rename(destination)
        return {'disputes': len(disputes), 'packet_sha256': hashes(destination)}
    return {'disputes': 0}


def finalize(path, custody):
    input_hashes, agreed, disputes = compare(path, custody)
    decisions = {}
    if disputes:
        if not (path / 'custody' / 'return-C.dpapi').is_file():
            raise ValueError(f'unresolved disputes: {len(disputes)}')
        c, decisions = receipt(path, custody, 'C', set(disputes), input_hashes)
        input_hashes['C'] = c['sha256']
    rows = []
    for ident, member in sorted(custody['rows'].items()):
        vote = decisions.get(ident, agreed[ident])
        rows.append({'id': ident, 'group': member['group'], 'version_digest': member['version_digest'],
                     **vote, 'resolution': 'adjudicated' if ident in disputes else 'agreement'})
    bundle = {'version': VERSION, 'round': custody['round'], 'sample_version': custody['sample_version'],
              'sample_digest': custody['sample_digest'], 'input_sha256': input_hashes, 'rows': rows}
    destination = path / 'custody' / 'reference.dpapi'
    if destination.exists():
        previous = read_sealed(destination)
        previous.pop('sealed_at_utc')
        if previous != bundle:
            raise ValueError('existing reference seal differs from reconciled returns')
    else:
        write_once(destination, dpapi(canonical(dict(bundle, sealed_at_utc=timestamp()))))
    return {'count': len(rows), 'disputes': len(disputes), 'reference_sha256': digest_bytes(destination.read_bytes())}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'verify', 'receive', 'adjudicate', 'finalize', 'finalize-model'))
    parser.add_argument('--role', choices=(*ROLES, 'C'))
    parser.add_argument('--file', type=Path)
    for flag in ('original', 'execution', 'revision', 'review'):
        parser.add_argument(f'--{flag}', type=Path)
    parser.add_argument('--execution-sha256')
    args = parser.parse_args()
    if args.action == 'receive' and (not args.role or not args.file):
        parser.error('receive requires --role and --file')
    if args.action != 'receive' and (args.role or args.file):
        parser.error('--role and --file apply only to receive')
    model_inputs = (args.original, args.execution, args.revision, args.review, args.execution_sha256)
    if args.action == 'finalize-model' and not all(model_inputs):
        parser.error('finalize-model requires --original, --execution, --revision, --review and --execution-sha256')
    if args.action != 'finalize-model' and any(value is not None for value in model_inputs):
        parser.error('model inputs apply only to finalize-model')
    try:
        instructions = Path('artifacts/LP/LP-04/reviewer_instructions.md').read_bytes()
        manifest, sample_hash = load_json(ROOT / 'manifest-v2.json')
        if sample_hash != SAMPLE_SHA256:
            raise ValueError('unexpected frozen sample fingerprint')
        if args.action == 'prepare':
            prepare(PACKAGE, manifest, sample_hash, REGISTRY, instructions)
        result = verify(PACKAGE, manifest, sample_hash, REGISTRY)
        if args.action not in ('prepare', 'verify'):
            custody = read_sealed(PACKAGE / 'custody' / 'manifest.dpapi')
            if args.action == 'receive':
                inputs, ids = None, set(custody['rows'])
                if args.role == 'C':
                    inputs, _, disputes = compare(PACKAGE, custody)
                    ids = set(disputes)
                if not ids:
                    raise ValueError('no disputes to adjudicate')
                result = receive(PACKAGE, custody, args.role, args.file, ids, inputs)
            elif args.action == 'adjudicate':
                records = bibliography(REGISTRY, members(manifest))
                result = adjudicate(PACKAGE, custody, records, instructions)
            elif args.action == 'finalize-model':
                from catalystkb.lp04_model_custody import finalize_model

                records = bibliography(REGISTRY, members(manifest))
                result = finalize_model(PACKAGE, custody, records, *model_inputs)
            else:
                result = finalize(PACKAGE, custody)
        print(json.dumps(result, sort_keys=True))
    except (UnicodeError, json.JSONDecodeError, csv.Error, OSError, sqlite3.Error, KeyError, TypeError):
        parser.exit(1, 'LP-04: missing, unreadable or malformed local artifact\n')
    except ValueError as error:
        parser.exit(1, f'LP-04: {error}\n')


if __name__ == '__main__':
    main()
