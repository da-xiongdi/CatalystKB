"""Local literature sources and a private K1 intake registry."""

from contextlib import closing
from dataclasses import dataclass, field
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile
from typing import Literal, Protocol
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator


@dataclass(frozen=True)
class SourceAttachment:
    key: str
    filename: str
    content_type: str | None
    path: Path | None
    unavailable_reason: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SourceItem:
    key: str
    metadata: dict
    attachments: tuple[SourceAttachment, ...]


@dataclass(frozen=True)
class SourceSnapshot:
    provider: str
    library: str
    scope: str
    items: tuple[SourceItem, ...]
    library_version: int | None = None


class LiteratureSource(Protocol):
    def scan(self, collection: str) -> SourceSnapshot: ...


def _json(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False)


def _id(*parts: str) -> str:
    return str(uuid5(NAMESPACE_URL, _json(('catalystkb-literature-v1', *parts))))


class IntakeModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, str_strip_whitespace=True)


class LocalAttachment(IntakeModel):
    path: str = Field(min_length=1)
    content_type: str | None = None


class LocalItem(IntakeModel):
    metadata: dict
    attachments: dict[str, LocalAttachment]


class LocalManifest(IntakeModel):
    library: str = Field(min_length=1)
    scope: str = Field(min_length=1)
    items: dict[str, LocalItem]


class LocalFileSource:
    """Read a manifest of explicit files. Paths may be relative to the manifest."""

    def __init__(self, manifest: Path):
        self.manifest = manifest

    def scan(self, collection: str) -> SourceSnapshot:
        manifest = LocalManifest.model_validate_json(self.manifest.read_bytes())
        if manifest.scope != collection:
            raise ValueError('local manifest does not describe the requested scope')
        items = []
        for key, entry in manifest.items.items():
            attachments = []
            for attachment_key, attachment in entry.attachments.items():
                path = Path(attachment.path)
                if not path.is_absolute():
                    path = self.manifest.absolute().parent / path
                attachments.append(SourceAttachment(attachment_key, path.name, attachment.content_type, path))
            items.append(SourceItem(key, entry.metadata, tuple(attachments)))
        return SourceSnapshot('local', manifest.library, collection, tuple(items))


class AttachmentApproval(IntakeModel):
    role: Literal['main', 'si', 'correction', 'other']
    license_evidence: str = Field(min_length=1)
    source_edition: str = Field(min_length=1)
    use: str = Field(min_length=1)
    custodian: str = Field(min_length=1)
    reviewer: str = Field(min_length=1)
    # Approvals are a local record of a human decision for one specific file.
    sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    freeze: bool = False


class IntakeApproval(IntakeModel):
    provider: str = Field(min_length=1)
    library: str = Field(min_length=1)
    scope: str = Field(min_length=1)
    decision: str = Field(min_length=1)
    items: dict[str, dict[str, AttachmentApproval]] = Field(min_length=1)

    @model_validator(mode='after')
    def check_selection(self):
        if any(not item or not attachments or '' in attachments for item, attachments in self.items.items()):
            raise ValueError('each approval requires an item key and attachment selections')
        return self


def _scope(snapshot):
    return _id(snapshot.provider, snapshot.library, 'scope', snapshot.scope)


def _index(snapshot):
    items = {}
    attachment_keys = set()
    for item in snapshot.items:
        if not item.key or item.key in items:
            raise ValueError('empty or duplicate source item identity')
        items[item.key] = item
        for attachment in item.attachments:
            if not attachment.key or attachment.key in attachment_keys:
                raise ValueError('empty or duplicate source attachment identity')
            attachment_keys.add(attachment.key)
    return items


def _local_file(path: Path) -> Path:
    if not path.is_absolute() or str(path).startswith(('\\\\', '//')):
        raise ValueError('attachment path must reference a local absolute file')
    resolved = path.resolve(strict=True)
    if str(resolved).startswith(('\\\\', '//')) or not stat.S_ISREG(resolved.stat().st_mode):
        raise ValueError('attachment path must reference a local regular file')
    return resolved


def _stat_signature(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _read_file(path, destination=None):
    digest = sha256()
    with path.open('rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError('attachment path must reference a local regular file')
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
            if destination is not None:
                destination.write(block)
        if _stat_signature(before) != _stat_signature(os.fstat(stream.fileno())):
            raise OSError('attachment changed while reading')
    with path.open('rb') as reopened:
        if _stat_signature(before) != _stat_signature(os.fstat(reopened.fileno())):
            raise OSError('attachment changed while reading')
    return digest.hexdigest(), before.st_size


def _file_observation(attachment, *, hash_file):
    if attachment.path is None:
        return {'state': attachment.unavailable_reason or 'unresolved_path'}
    try:
        path = _local_file(attachment.path)
        if hash_file:
            digest, size = _read_file(path)
            return {'state': 'available', 'path': str(path), 'sha256': digest, 'size': size}
        return {'state': 'available', 'path': str(path)}
    except FileNotFoundError:
        return {'state': 'file_missing'}
    except PermissionError:
        return {'state': 'file_inaccessible'}
    except ValueError:
        return {'state': 'unsupported_path'}
    except (OSError, RuntimeError):
        return {'state': 'file_unstable_or_unreadable'}


def preview_snapshot(snapshot: SourceSnapshot, *, hash_attachments: frozenset[str] = frozenset()) -> dict:
    """Inspect one scope without writing state. Hash only on explicit request."""
    items = []
    seen = set()
    for item in _index(snapshot).values():
        attachments = []
        for attachment in item.attachments:
            seen.add(attachment.key)
            attachments.append({
                'key': attachment.key,
                'filename': attachment.filename,
                'content_type': attachment.content_type,
                **_file_observation(attachment, hash_file=attachment.key in hash_attachments),
            })
        items.append({'key': item.key, 'metadata': item.metadata, 'attachments': attachments})
    if hash_attachments - seen:
        raise ValueError('requested hash attachment is absent from this scope')
    return {'provider': snapshot.provider, 'library': snapshot.library, 'scope': snapshot.scope, 'items': items}


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS revisions (
           entity_id TEXT, revision_id TEXT, kind TEXT, digest TEXT, payload TEXT,
           PRIMARY KEY (entity_id, revision_id))""",
    """CREATE INDEX IF NOT EXISTS revisions_digest ON revisions (digest)""",
    """CREATE TABLE IF NOT EXISTS observations (
           sequence INTEGER PRIMARY KEY, scope TEXT, entity_id TEXT,
           observed_at TEXT, payload TEXT)""",
    """CREATE TABLE IF NOT EXISTS latest (
           scope TEXT, entity_id TEXT, observation INTEGER NOT NULL REFERENCES observations(sequence),
           PRIMARY KEY (scope, entity_id))""",
    """CREATE TABLE IF NOT EXISTS scope_versions (
           scope TEXT PRIMARY KEY, library_version INTEGER NOT NULL)""",
)
REGISTRY_ID = 0x434B4231


def _revision(entity_id, kind, payload):
    revision_id = _id(entity_id, _json(payload))
    return {'record_type': kind, 'id': entity_id, 'revision_id': revision_id}


def _doi(metadata):
    doi = metadata.get('DOI') or metadata.get('doi')
    if isinstance(doi, str):
        return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', doi.strip(), flags=re.I).lower() or None
    return None


class LiteratureRegistry:
    """A local intake index. Research records and K0 exchange validation remain separate."""

    def __init__(self, directory: Path):
        self.directory = directory
        self.database = directory / 'registry.sqlite3'

    def _connect(self, *, write, existing=False):
        for directory in (self.directory.parent, self.directory):
            if directory.is_symlink() or directory.is_junction():
                raise ValueError('registry directory must be project-owned')
        if write and not existing:
            self.directory.mkdir(parents=True, exist_ok=True)
        if self.database.is_symlink():
            raise ValueError('registry must be a project-owned file')
        mode = ('rw' if existing else 'rwc') if write else 'ro'
        db = sqlite3.connect(f'{self.database.absolute().as_uri()}?mode={mode}', uri=True)
        if (existing or not write) and db.execute('PRAGMA application_id').fetchone()[0] != REGISTRY_ID:
            db.close()
            raise ValueError('file is not a CatalystKB literature registry')
        return db

    def _current(self, db, scope):
        rows = db.execute(
            """SELECT latest.entity_id, observations.payload FROM latest
               JOIN observations ON latest.observation = observations.sequence
               WHERE latest.scope = ?""", (scope,))
        return {entity: json.loads(payload) for entity, payload in rows}

    def sync(self, snapshot: SourceSnapshot, approval: IntakeApproval, *, preview: bool = False) -> dict:
        if (snapshot.provider, snapshot.library, snapshot.scope) != (approval.provider, approval.library, approval.scope):
            raise ValueError('approval does not match the scanned source instance and scope')
        items = _index(snapshot)
        scope = _scope(snapshot)
        if preview and not self.database.exists():
            return self._sync(None, scope, snapshot, items, approval, {}, preview=True)
        with closing(self._connect(write=not preview)) as db:
            db.execute('BEGIN' if preview else 'BEGIN IMMEDIATE')
            application_id = db.execute('PRAGMA application_id').fetchone()[0]
            if application_id != REGISTRY_ID:
                tables_exist = db.execute('SELECT 1 FROM sqlite_master LIMIT 1').fetchone()
                if preview or application_id or tables_exist:
                    raise ValueError('file is not a CatalystKB literature registry')
                db.execute(f'PRAGMA application_id = {REGISTRY_ID}')
            if not preview:
                for statement in SCHEMA:
                    db.execute(statement)
            previous = self._current(db, scope)
            if snapshot.library_version is not None:
                recorded = db.execute('SELECT library_version FROM scope_versions WHERE scope = ?', (scope,)).fetchone()
                if recorded is not None and snapshot.library_version < recorded[0]:
                    raise ValueError('scanned library version precedes the last recorded scope version')
                if not preview:
                    db.execute('INSERT OR REPLACE INTO scope_versions VALUES (?, ?)', (scope, snapshot.library_version))
            created = []
            try:
                result = self._sync(db, scope, snapshot, items, approval, previous, preview=preview, created=created)
                db.commit()
                return result
            except BaseException:
                if db.in_transaction:
                    for blob in created:
                        blob.unlink(missing_ok=True)
                    db.rollback()
                raise

    def _sync(self, db, scope, snapshot, items, approval, previous, *, preview, created=None):
        result = {'preview': preview, 'changed': 0, 'unchanged': 0, 'states': {}, 'duplicates': [], 'entries': []}
        pending = {}
        revisions = []
        hashes = {}
        dois = {}
        now = datetime.now(UTC).isoformat()
        for item_key, selections in approval.items.items():
            source_id = _id(snapshot.provider, snapshot.library, 'item', item_key)
            item = items.get(item_key)
            source = {'kind': 'source', 'item_key': item_key, 'state': 'not_in_scope', 'ref': None}
            attachments = {}
            if item is not None:
                payload = {'item_key': item_key, 'metadata': item.metadata, 'doi': _doi(item.metadata),
                           'source_id': source_id}
                source.update(state='available', ref=_revision(_id(source_id, 'version'), 'SourceVersion', payload),
                              metadata=payload['metadata'], doi=payload['doi'])
                revisions.append((source['ref'], None, payload))
                if payload['doi']:
                    dois.setdefault(payload['doi'], set()).add(source_id)
                attachments = {a.key: a for a in item.attachments}
            pending[source_id] = source
            for attachment_key, permission in selections.items():
                asset_id = _id(snapshot.provider, snapshot.library, 'attachment', attachment_key)
                if asset_id in pending:
                    raise ValueError('approval assigns one attachment to multiple sources')
                asset = {'kind': 'asset', 'item_key': item_key, 'attachment_key': attachment_key,
                         'source_version_ref': source['ref'], 'state': 'not_in_scope',
                         'approval': permission.model_dump(), 'decision': approval.decision, 'ref': None}
                attachment = attachments.get(attachment_key)
                if attachment is None:
                    pending[asset_id] = asset
                    continue
                observation = _file_observation(attachment, hash_file=True)
                asset.update(observation)
                if asset['state'] == 'available':
                    digest = observation['sha256']
                    hashes.setdefault(digest, set()).add(asset_id)
                    if digest == permission.sha256:
                        payload = {
                            'attachment_key': attachment_key, 'filename': attachment.filename,
                            'content_type': attachment.content_type, 'metadata': attachment.metadata,
                            'sha256': digest, 'size': observation['size'], 'role': permission.role,
                            'source_edition': permission.source_edition,
                            'source_version_ref': source['ref'],
                        }
                        asset.update(ref=_revision(asset_id, 'Asset', payload),
                                     filename=attachment.filename, content_type=attachment.content_type)
                        revisions.append((asset['ref'], digest, payload))
                    else:
                        asset['state'] = 'hash_needs_approval'
                pending[asset_id] = asset
        for entity, last in previous.items():
            if entity not in pending:
                pending[entity] = {
                    key: last[key] for key in ('kind', 'item_key', 'attachment_key') if key in last
                } | {'state': 'not_selected', 'ref': None}
        self._commit_observations(db, scope, previous, pending, revisions, result, now, preview=preview, created=created)
        for digest, ids in hashes.items():
            if db is not None:
                ids.update(row[0] for row in db.execute(
                    'SELECT DISTINCT entity_id FROM revisions WHERE digest = ?', (digest,)))
            if len(ids) > 1:
                result['duplicates'].append({'kind': 'sha256', 'value': digest, 'ids': sorted(ids)})
        for doi, ids in dois.items():
            if db is not None:
                ids.update(row[0] for row in db.execute(
                    """SELECT DISTINCT json_extract(payload, '$.source_id') FROM revisions
                       WHERE kind = 'SourceVersion' AND json_extract(payload, '$.doi') = ?""", (doi,)))
            if len(ids) > 1:
                result['duplicates'].append({'kind': 'doi', 'value': doi, 'ids': sorted(ids)})
        return result

    def _commit_observations(self, db, scope, previous, pending, revisions, result, now, *, preview, created):
        for entity, entry in pending.items():
            if entry['kind'] == 'asset' and entry['state'] == 'available' and entry['approval']['freeze']:
                digest = entry['sha256']
                if not preview:
                    target = self._freeze(Path(entry['path']), digest)
                    if target is not None:
                        created.append(target)
                entry['frozen'] = not preview
                if preview:
                    entry['freeze_requested'] = True
            state = entry['state']
            result['states'][state] = result['states'].get(state, 0) + 1
            result['entries'].append(entry)
            comparable = entry | {'frozen': True} if entry.get('freeze_requested') else entry
            comparable = {key: value for key, value in comparable.items() if key != 'freeze_requested'}
            if comparable == previous.get(entity):
                result['unchanged'] += 1
                continue
            result['changed'] += 1
            if not preview:
                cursor = db.execute(
                    'INSERT INTO observations (scope, entity_id, observed_at, payload) VALUES (?, ?, ?, ?)',
                    (scope, entity, now, _json(entry)))
                db.execute('INSERT OR REPLACE INTO latest VALUES (?, ?, ?)', (scope, entity, cursor.lastrowid))
        if not preview:
            db.executemany('INSERT OR IGNORE INTO revisions VALUES (?, ?, ?, ?, ?)', [
                (ref['id'], ref['revision_id'], ref['record_type'], digest, _json(payload))
                for ref, digest, payload in revisions
            ])

    def _freeze(self, path, digest):
        blobs = self.directory / 'frozen'
        blobs.mkdir(exist_ok=True)
        if blobs.is_symlink() or blobs.is_junction():
            raise ValueError('freeze directory must be project-owned')
        target = blobs / digest
        if target.exists() or target.is_symlink():
            if target.is_symlink() or _read_file(_local_file(target.absolute()))[0] != digest:
                raise ValueError('frozen file does not match its recorded digest')
            return
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=blobs, delete=False) as output:
                temporary = Path(output.name)
                if _read_file(path, output)[0] != digest:
                    raise ValueError('attachment changed before freezing')
            temporary.replace(target)
            return target
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def history(self, provider: str, library: str, scope: str) -> list[dict]:
        with closing(self._connect(write=False)) as db:
            rows = db.execute(
                'SELECT observed_at, payload FROM observations WHERE scope = ? ORDER BY sequence',
                (_id(provider, library, 'scope', scope),))
            return [json.loads(payload) | {'observed_at': date} for date, payload in rows]

    def parser_inputs(self, provider: str, library: str, scope: str, revision: str | None = None,
                      *, isolate: bool = False,
                      selection: set[tuple[str, str]] | None = None) -> list[dict]:
        """Resolve current approved assets, verifying bytes before parser handoff."""
        with closing(self._connect(write=False)) as db:
            latest = self._current(db, _id(provider, library, 'scope', scope))
        entries = list(latest.values())
        if revision is not None:
            entries = [
                entry for entry in reversed(self.history(provider, library, scope))
                if (entry.get('ref') or {}).get('revision_id') == revision and entry['kind'] == 'asset'
            ][:1]
            if not entries:
                raise ValueError('asset revision is unknown in the requested scope')
            current = latest.get(entries[0]['ref']['id'], {})
            if current.get('state') == 'not_selected':
                raise ValueError('asset is no longer selected in the requested scope')
        inputs = []
        for entry in entries:
            if entry['kind'] != 'asset':
                continue
            if selection is not None and (entry['item_key'], entry['attachment_key']) not in selection:
                continue
            if entry['state'] != 'available':
                if isolate:
                    inputs.append(entry)
                continue
            path = self.directory / 'frozen' / entry['sha256'] if entry.get('frozen') else Path(entry['path'])
            observation = _file_observation(SourceAttachment('', '', None, path.absolute()), hash_file=True)
            if observation['state'] != 'available' or observation['sha256'] != entry['sha256']:
                if isolate:
                    inputs.append(entry | {'state': 'input_unavailable_or_changed'})
                    continue
                raise ValueError('parser input is unavailable or differs from its recorded digest')
            inputs.append(entry | {'path': observation['path']})
        return inputs
