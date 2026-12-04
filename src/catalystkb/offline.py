"""Run and validate the fixed, synthetic K0 preview."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5

from catalystkb.contracts import (
    MEMBER_FILES, Candidate, FileEntry, IR, Manifest, Member, Ref, key,
    validate_candidate, validate_closure,
)

FIXTURES = Path('tests/offline/fixtures')
CHANNELS = ('experiment', 'knowledge')
VOCABULARY = 'vocab/vocab.json'
VOCABULARY_VERSION = '0.1-synthetic'
AUDIT_OUTPUTS = (
    'candidates.jsonl', 'ir.json', 'mapping.json', 'package/manifest.json', 'rejected.jsonl',
)
PREVIEW_ENTRIES = {'candidates.jsonl', 'ir.json', 'mapping.json', 'rejected.jsonl', 'package', 'audit.json'}


def decode(data):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError('duplicate JSON key: ' + key)
            out[key] = value
        return out
    return json.loads(data, object_pairs_hook=unique)


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def encoded_records(records):
    return b''.join(encoded(record.model_dump(mode='json')) for record in records)


def fingerprint(data):
    return dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), lines=len(data.splitlines()))


def ref(member):
    return Ref(record_type=member.record_type, id=member.id, revision_id=member.revision_id)


def package_id(files, vocabulary_version):
    descriptor = {
        'contract_version': '0.1',
        'scope': 'synthetic_only',
        'vocabulary_version': vocabulary_version,
        'files': [entry.model_dump() for entry in sorted(files, key=lambda entry: entry.path)],
    }
    return uuid5(NAMESPACE_URL, 'catalystkb:k0:' + fingerprint(encoded(descriptor))['sha256'])


def is_link(path):
    return path.is_symlink() or path.is_junction()


def package_files(root):
    if is_link(root) or not root.is_dir():
        raise ValueError('invalid or linked package directory')
    paths = set()
    for directory, dirs, files in root.walk(follow_symlinks=False):
        if any(is_link(directory / name) for name in (*dirs, *files)):
            raise ValueError('linked member')
        paths.update((directory / name).relative_to(root).as_posix() for name in files)
    return paths


def validate_package(root, *, expected_manifest_sha256=None):
    root = Path(root)
    required = set(MEMBER_FILES.values()) | {VOCABULARY}
    if package_files(root) != required | {'manifest.json'}:
        raise ValueError('unexpected or missing member')
    raw_manifest = (root / 'manifest.json').read_bytes()
    if expected_manifest_sha256 is not None and fingerprint(raw_manifest)['sha256'] != expected_manifest_sha256:
        raise ValueError('historical manifest SHA-256 mismatch')
    manifest = Manifest.model_validate(decode(raw_manifest))
    paths = [entry.path for entry in manifest.files]
    if len(paths) != len(set(paths)) or set(paths) != required:
        raise ValueError('invalid manifest members')

    members = []
    for entry in manifest.files:
        data = (root / entry.path).read_bytes()
        if fingerprint(data) != entry.model_dump(exclude={'path'}):
            raise ValueError('member fingerprint mismatch')
        if entry.path == VOCABULARY:
            vocab = decode(data)
            if not isinstance(vocab, dict) or vocab.get('version') != manifest.vocabulary_version:
                raise ValueError('vocabulary version mismatch')
            continue
        for line in data.splitlines():
            member = Member.model_validate(decode(line))
            if MEMBER_FILES[member.record_type] != entry.path:
                raise ValueError('wrong member file')
            members.append(member)
    if not {'Observation', 'Claim', 'ClaimEvidence', 'Evidence', 'Asset'} <= {m.record_type for m in members}:
        raise ValueError('missing dual-channel members')
    validate_closure(members)
    if manifest.release_id != package_id(manifest.files, manifest.vocabulary_version):
        raise ValueError('package identity does not match manifest content')
    return members


@contextmanager
def offline_network():
    """Block Python socket connection attempts during the single-process CLI run."""
    old_connect = socket.socket.connect
    old_connect_ex = socket.socket.connect_ex
    old_create = socket.create_connection

    def blocked(*args, **kwargs):
        raise RuntimeError('offline network access blocked')

    socket.socket.connect = socket.socket.connect_ex = socket.create_connection = blocked
    try:
        yield
    finally:
        socket.socket.connect = old_connect
        socket.socket.connect_ex = old_connect_ex
        socket.create_connection = old_create


class MockProvider:
    capabilities = frozenset(CHANNELS)

    def __init__(self, path):
        self._load(Path(path).read_bytes())

    @classmethod
    def from_bytes(cls, data):
        provider = cls.__new__(cls)
        provider._load(data)
        return provider

    def _load(self, data):
        self.source_bytes = data
        self.responses = decode(self.source_bytes)
        if not isinstance(self.responses, dict):
            raise ValueError('invalid mock response file')

    def extract(self, channel, ir):
        if channel not in self.capabilities or channel not in self.responses:
            raise ValueError('provider lacks channel capability: ' + channel)
        rows = self.responses[channel]
        if not isinstance(rows, list):
            raise ValueError('mock channel response must be an array')
        return [encoded(row) for row in rows]


def verify_ir(ir, members):
    index = validate_closure(members)
    evidence = {}
    for item in ir.evidence:
        payload = item.model_dump(exclude={'evidence_id'})
        matches = [
            member for member in members
            if member.record_type == 'Evidence' and member.id == item.evidence_id
            and member.parsed().model_dump() == payload
        ]
        if len(matches) != 1:
            raise ValueError('IR evidence differs from registration or has ambiguous revision')
        evidence[item.evidence_id] = ref(matches[0])
        asset = index[key(item.asset_ref)].parsed()
        if (asset.source_version_ref != ir.source_version_ref
                or asset.sha256 != item.asset_sha256
                or not asset.metadata_authorized or not asset.reachable):
            raise ValueError('IR asset owner or authorization mismatch')
        if any(fragment.physical_page > asset.page_count for fragment in item.fragments):
            raise ValueError('IR page exceeds asset')
    return index, evidence


def check_mapping(ir, candidates, members, complete=True):
    """Check the declared fixture associations while preserving candidate status."""
    index, evidence = verify_ir(ir, members)
    if complete and (len(candidates) != len(CHANNELS) or {item.channel for item in candidates} != set(CHANNELS)):
        raise ValueError('exactly one candidate per channel required')
    observation = next(
        (m for m in members if m.record_type == 'Observation' and m.member_role == 'current'), None,
    )
    claim = next((m for m in members if m.record_type == 'Claim' and m.member_role == 'current'), None)
    if observation is None or claim is None:
        raise ValueError('missing current dual-channel records')
    experiment = observation.parsed()
    knowledge = claim.parsed()
    edges = [
        m.parsed() for m in members
        if m.record_type == 'ClaimEvidence' and m.member_role == 'current'
        and key(m.parsed().claim_ref) == claim.ref()
    ]
    for candidate in candidates:
        validate_candidate(ir, candidate)
        payload = candidate.payload
        linked = tuple(evidence[identifier] for identifier in candidate.evidence_ids)
        if candidate.channel == 'experiment':
            metric = index[key(experiment.metric_ref)].parsed()
            if (payload.point_ref != experiment.point_ref or payload.metric != metric.name
                    or payload.quantity != experiment.quantity or linked != (experiment.evidence_ref,)):
                raise ValueError('experiment mapping mismatch')
        else:
            if (payload.predicate != 'synthetic interpretation'
                    or payload.condition_status != knowledge.condition_status
                    or payload.condition_context != knowledge.condition_context
                    or candidate.source_version_ref != knowledge.source_version_ref
                    or linked != (knowledge.evidence_ref,)
                    or not any(edge.stance == payload.stance and edge.evidence_ref == knowledge.evidence_ref for edge in edges)):
                raise ValueError('knowledge mapping mismatch')
    return {
        'status': 'synthetic_preview_only',
        'experiment_member': ref(observation).model_dump(mode='json'),
        'knowledge_member': ref(claim).model_dump(mode='json'),
    }


def audit_fingerprints(root):
    return {name: fingerprint((root / name).read_bytes()) for name in AUDIT_OUTPUTS}


def validate_preview(root):
    root = Path(root)
    if is_link(root) or not root.is_dir():
        raise ValueError('invalid or linked preview directory')
    entries = list(root.iterdir())
    if {entry.name for entry in entries} != PREVIEW_ENTRIES or any(is_link(entry) for entry in entries):
        raise ValueError('unexpected, missing or linked preview entry')
    members = validate_package(root / 'package')
    ir = IR.model_validate(decode((root / 'ir.json').read_bytes()))
    candidates = [
        Candidate.model_validate(decode(line))
        for line in (root / 'candidates.jsonl').read_bytes().splitlines()
    ]
    mapping = check_mapping(ir, candidates, members)
    if mapping != decode((root / 'mapping.json').read_bytes()):
        raise ValueError('preview mapping mismatch')
    audit = decode((root / 'audit.json').read_bytes())
    if (not isinstance(audit, dict) or audit.get('scope') != 'synthetic_only'
            or audit.get('outputs') != audit_fingerprints(root)):
        raise ValueError('preview audit fingerprint mismatch')
    return members


def run(output, fixture=FIXTURES, ir_path=None, provider=None):
    with offline_network():
        return _run(Path(output), Path(fixture), ir_path, provider)


def _run(output, fixture, ir_path, provider):
    source = (fixture / 'members.jsonl').read_bytes()
    members = [Member.model_validate(decode(line)) for line in source.splitlines()]
    ir_input = Path(ir_path or fixture / 'ir.json').read_bytes()
    ir = IR.model_validate(decode(ir_input))
    verify_ir(ir, members)
    vocab = (fixture / 'vocab.json').read_bytes()
    inputs = {'members': fingerprint(source), 'ir': fingerprint(ir_input), 'vocab': fingerprint(vocab)}
    if provider is None:
        provider = MockProvider(fixture / 'provider.json')
        inputs['mock_responses'] = fingerprint(provider.source_bytes)

    candidates, rejected = [], []
    seen = set()
    for channel in CHANNELS:
        if channel not in provider.capabilities:
            raise ValueError('provider lacks channel capability: ' + channel)
        for ordinal, raw in enumerate(provider.extract(channel, ir)):
            try:
                candidate = Candidate.model_validate(decode(raw))
                if candidate.channel != channel:
                    raise ValueError('provider channel mismatch')
                check_mapping(ir, [candidate], members, complete=False)
                if channel in seen:
                    raise ValueError('duplicate candidate for fixture channel')
                seen.add(channel)
                candidates.append(candidate)
            except (ValueError, TypeError) as exc:
                rejected.append({
                    'channel': channel,
                    'ordinal': ordinal,
                    'raw_utf8': raw.decode('utf-8', errors='replace') if isinstance(raw, bytes) else str(raw),
                    'error': str(exc),
                })
    mapping = check_mapping(ir, candidates, members)
    _stage_preview(output, ir, candidates, rejected, mapping, inputs, members, vocab)


def _stage_preview(output, ir, candidates, rejected, mapping, inputs, members, vocab):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.k0-', dir=output.parent.resolve()) as work:
        staging = Path(work) / 'preview'
        package = staging / 'package'
        package.mkdir(parents=True)
        for name in sorted(set(MEMBER_FILES.values())):
            (package / name).write_bytes(encoded_records(m for m in members if MEMBER_FILES[m.record_type] == name))
        (package / 'vocab').mkdir()
        (package / VOCABULARY).write_bytes(vocab)
        entries = [
            FileEntry(path=name, **fingerprint((package / name).read_bytes()))
            for name in sorted(package_files(package))
        ]
        manifest = Manifest(
            release_id=package_id(entries, VOCABULARY_VERSION),
            purpose='synthetic_only', scope='synthetic_only', generated_at='2026-11-29',
            contract_version='0.1', vocabulary_version=VOCABULARY_VERSION, files=entries,
        )
        (package / 'manifest.json').write_bytes(encoded(manifest.model_dump(mode='json')))
        (staging / 'ir.json').write_bytes(encoded(ir.model_dump(mode='json')))
        (staging / 'candidates.jsonl').write_bytes(encoded_records(candidates))
        (staging / 'rejected.jsonl').write_bytes(b''.join(encoded(item) for item in rejected))
        (staging / 'mapping.json').write_bytes(encoded(mapping))
        audit = {'scope': 'synthetic_only', 'inputs': inputs, 'outputs': audit_fingerprints(staging)}
        (staging / 'audit.json').write_bytes(encoded(audit))
        validate_preview(staging)
        try:
            staging.rename(output)
        except FileExistsError:
            previous = {name: (output / name).read_bytes() for name in package_files(output)}
            fresh = {name: (staging / name).read_bytes() for name in package_files(staging)}
            if previous != fresh:
                raise FileExistsError('existing output differs') from None
