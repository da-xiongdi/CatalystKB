"""Deterministic Scopus intake in the existing private literature registry."""

from collections import Counter, defaultdict
from contextlib import closing
from datetime import UTC, datetime
from hashlib import sha256
import json
import sqlite3

from pydantic import Field

from catalystkb.literature import IntakeModel, _json
from catalystkb.scopus_csv import PROTOCOL, normalize_doi, read_scopus


SCHEMA_VERSION = 1
LP_SCHEMA = (
    """CREATE TABLE lp_batches (
           sha256 TEXT PRIMARY KEY NOT NULL, manifest TEXT NOT NULL, imported_at TEXT NOT NULL)""",
    """CREATE TABLE lp_dois (doi TEXT PRIMARY KEY NOT NULL CHECK (doi <> ''))""",
    """CREATE TABLE lp_rows (
           batch_sha256 TEXT NOT NULL REFERENCES lp_batches(sha256),
           row_number INTEGER NOT NULL CHECK (row_number > 0),
           raw TEXT NOT NULL,
           doi TEXT, document_type TEXT NOT NULL, standard_doi INTEGER,
           disposition TEXT NOT NULL, candidate_doi TEXT REFERENCES lp_dois(doi),
           PRIMARY KEY (batch_sha256, row_number),
           CHECK ((doi IS NULL AND standard_doi IS NULL)
                  OR (doi IS NOT NULL AND standard_doi IS NOT NULL AND standard_doi IN (0, 1))),
           CHECK (
               (disposition = 'NO_DOI' AND doi IS NULL AND candidate_doi IS NULL)
               OR (disposition = 'DOCUMENT_TYPE_OUT_OF_SCOPE' AND doi IS NOT NULL
                   AND document_type NOT IN ('Article', 'Review') AND candidate_doi IS NULL)
               OR (disposition = 'ELIGIBLE' AND doi IS NOT NULL AND candidate_doi IS NOT NULL
                   AND candidate_doi = doi AND document_type IN ('Article', 'Review'))
           ))""",
    "CREATE INDEX lp_rows_doi ON lp_rows (doi, batch_sha256, row_number)",
    """CREATE TABLE lp_k1_matches (
           batch_sha256 TEXT NOT NULL REFERENCES lp_batches(sha256),
           doi TEXT NOT NULL REFERENCES lp_dois(doi), source_version_id TEXT NOT NULL,
           revision_id TEXT NOT NULL,
           PRIMARY KEY (batch_sha256, doi, source_version_id, revision_id),
           FOREIGN KEY (source_version_id, revision_id) REFERENCES revisions(entity_id, revision_id))""",
)


class EquivalentRows(IntakeModel):
    doi: str = Field(min_length=1)
    rows: list[int] = Field(min_length=2)
    preferred: int
    evidence: str = Field(min_length=1)


class BatchProvenance(IntakeModel):
    authorization: str = Field(min_length=1)
    license_basis: str = Field(min_length=1)
    search_query: str | None = None
    search_date: str | None = None
    additional_filters: list[str] | None = None
    export_timestamp: str | None = None
    equivalence_batch_sha256: str | None = None
    equivalent_rows: list[EquivalentRows] = Field(default_factory=list)


def k1_snapshot(db):
    """Fingerprint the legacy records and schema within the caller's transaction."""
    tables = {
        'revisions': 'entity_id, revision_id',
        'observations': 'sequence',
        'latest': 'scope, entity_id',
        'scope_versions': 'scope',
    }
    schema = list(db.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_master "
        "WHERE tbl_name IN ('revisions','observations','latest','scope_versions') ORDER BY name"
    ))
    contents = {
        table: list(db.execute(f'SELECT * FROM {table} ORDER BY {key}'))
        for table, key in tables.items()
    }
    return {
        'sha256': sha256(_json([schema, contents]).encode()).hexdigest(),
        'counts': {table: len(rows) for table, rows in contents.items()},
    }


def _migrate(db):
    version = db.execute('PRAGMA user_version').fetchone()[0]
    if version == SCHEMA_VERSION:
        return
    if version != 0:
        raise ValueError(f'unsupported literature registry schema version {version}')
    for statement in LP_SCHEMA:
        db.execute(statement)
    db.execute(f'PRAGMA user_version = {SCHEMA_VERSION}')


def _manifest(path, batch, provenance):
    if provenance.equivalent_rows and provenance.equivalence_batch_sha256 != batch.sha256:
        raise ValueError('equivalent rows must be pinned to this batch SHA-256')
    groups = defaultdict(list)
    for row in batch.rows:
        if row.disposition == 'ELIGIBLE':
            groups[row.doi].append(row)
    seen = set()
    for decision in provenance.equivalent_rows:
        group = groups.get(decision.doi, [])
        if (
            decision.doi in seen
            or decision.preferred not in decision.rows
            or sorted(decision.rows) != [row.number for row in group]
            or len({row.document_type for row in group}) != 1
        ):
            raise ValueError('equivalent rows must identify one complete same-type source group')
        seen.add(decision.doi)
    return {
        'source': 'Scopus',
        'filename': path.name,
        'protocol': PROTOCOL,
        'schema_version': SCHEMA_VERSION,
        'byte_count': batch.byte_count,
        'encoding': 'UTF-8',
        'utf8_bom': batch.utf8_bom,
        'columns': batch.columns,
        'provenance': provenance.model_dump(),
    }


def _rows(db, clause, args):
    return [
        {
            'batch_sha256': batch, 'row_number': number, 'values': json.loads(raw),
            'doi': doi, 'document_type': kind, 'standard_doi': None if flag is None else bool(flag),
            'disposition': disposition, 'candidate_doi': candidate,
        }
        for batch, number, raw, doi, kind, flag, disposition, candidate in db.execute(
            'SELECT batch_sha256, row_number, raw, doi, document_type, standard_doi, disposition, '
            f'candidate_doi FROM lp_rows WHERE {clause} ORDER BY batch_sha256, row_number', args
        )
    ]


def _ref(row):
    return {key: row[key] for key in ('batch_sha256', 'row_number')}


def _decision(rows, equivalents):
    eligible = [row for row in rows if row['candidate_doi'] is not None]
    preferred = [
        row for row in eligible
        if equivalents.get(row['batch_sha256'], row['row_number']) == row['row_number']
    ]
    types = sorted({row['document_type'] for row in eligible})
    signatures = {
        tuple(row['values'].get(field, '').strip() for field in (
            'Title', 'Abstract', 'Authors', 'Year', 'Source title',
        ))
        for row in preferred
    }
    reasons = []
    if any(not row['standard_doi'] for row in eligible):
        reasons.append('DOI_UNVERIFIED_FORMAT')
    if len(types) > 1:
        reasons.append('DOCUMENT_TYPE_CONFLICT')
    if len(signatures) > 1:
        reasons.append('METADATA_CONFLICT')
    return {
        'document_types': types,
        'status': 'pending_confirmation' if reasons else 'registered',
        'reasons': reasons,
        'preferred_source': None if reasons else _ref(preferred[0]),
        'selection_basis': None if reasons else (
            'documented_equivalence' if equivalents else 'first_source_in_fingerprint_row_order'
        ),
    }


def _k1_matches(db, *, batch=None, doi=None):
    return [
        {'batch_sha256': b, 'doi': d, 'source_version_id': version, 'revision_id': revision,
         'basis': 'same_normalized_doi'}
        for b, d, version, revision in db.execute(
            'SELECT batch_sha256, doi, source_version_id, revision_id FROM lp_k1_matches '
            'WHERE (? IS NULL OR batch_sha256 = ?) AND (? IS NULL OR doi = ?) ORDER BY 1, 2, 3, 4',
            (batch, batch, doi, doi),
        )
    ]


def _receipt(db, digest):
    entry = db.execute('SELECT manifest, imported_at FROM lp_batches WHERE sha256 = ?', (digest,)).fetchone()
    if entry is None:
        raise ValueError('unknown Scopus batch SHA-256')
    manifest = json.loads(entry[0])
    raw = _rows(db, 'batch_sha256 = ?', (digest,))
    counts = dict(Counter(row['disposition'] for row in raw))
    groups = defaultdict(list)
    for row in raw:
        if row['candidate_doi'] is not None:
            groups[row['candidate_doi']].append(row)
    equivalents = {group['doi']: group['preferred'] for group in manifest['provenance']['equivalent_rows']}
    decisions = {
        doi: _decision(rows, {digest: equivalents[doi]} if doi in equivalents else {})
        for doi, rows in groups.items()
    }
    return {
        'batch_sha256': digest, 'manifest': manifest, 'imported_at': entry[1],
        'raw_records': len(raw), 'dispositions': counts,
        'unique_dois': len(groups),
        'unique_dois_by_type': dict(Counter('/'.join(d['document_types']) for d in decisions.values())),
        'duplicate_groups': {
            doi: {'source_rows': [row['row_number'] for row in rows], **decisions[doi]}
            for doi, rows in sorted(groups.items()) if len(rows) > 1
        },
        'pending_confirmation': {doi: d['reasons'] for doi, d in decisions.items() if d['reasons']},
        'k1_doi_matches': _k1_matches(db, batch=digest),
    }


class ScopusIntake:
    def __init__(self, registry):
        self.registry = registry

    def register(self, path, *, expected_sha256, provenance, apply=False, expected_k1_sha256=None):
        if apply and expected_k1_sha256 is None:
            raise ValueError('applying Scopus intake requires the verified K1 registry SHA-256')
        batch = read_scopus(path, expected_sha256=expected_sha256)
        manifest = _json(_manifest(path, batch, provenance))
        if apply:
            with closing(self.registry._connect(write=True, existing=True)) as db:
                return self._register(db, batch, manifest, True, expected_k1_sha256)
        with closing(sqlite3.connect(':memory:')) as staging:
            with closing(self.registry._connect(write=False)) as source:
                source.backup(staging)
            return self._register(staging, batch, manifest, False, expected_k1_sha256)

    def _register(self, db, batch, manifest, apply, expected_k1_sha256):
        db.execute('PRAGMA foreign_keys = ON')
        db.execute('BEGIN IMMEDIATE')
        with db:
            before = k1_snapshot(db)
            if expected_k1_sha256 is not None and before['sha256'] != expected_k1_sha256:
                raise ValueError('K1 registry does not match the verified migration baseline')
            _migrate(db)
            existing = db.execute('SELECT manifest FROM lp_batches WHERE sha256 = ?', (batch.sha256,)).fetchone()
            if existing is None:
                self._insert(db, batch, manifest)
            else:
                previous = json.loads(existing[0])
                supplied = json.loads(manifest)
                # The byte fingerprint is the batch identity, including when a local copy is renamed.
                supplied['filename'] = previous['filename']
                if previous != supplied:
                    raise ValueError('existing batch metadata differs from supplied provenance')
            result = _receipt(db, batch.sha256)
            after = k1_snapshot(db)
            if before != after or db.execute('PRAGMA foreign_key_check').fetchone():
                raise ValueError('registry verification failed during Scopus intake')
            return result | {'preview': not apply, 'inserted': existing is None, 'k1_snapshot': after}

    def _insert(self, db, batch, manifest):
        eligible = {row.doi for row in batch.rows if row.disposition == 'ELIGIBLE'}
        db.execute('INSERT INTO lp_batches VALUES (?, ?, ?)',
                   (batch.sha256, manifest, datetime.now(UTC).isoformat()))
        db.executemany('INSERT INTO lp_dois VALUES (?) ON CONFLICT (doi) DO NOTHING',
                       ((doi,) for doi in sorted(eligible)))
        db.executemany(
            'INSERT INTO lp_rows VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            ((batch.sha256, row.number, _json(row.values), row.doi, row.document_type,
              row.standard_doi, row.disposition, row.doi if row.disposition == 'ELIGIBLE' else None)
             for row in batch.rows),
        )
        matches = []
        for entity, revision, payload in db.execute(
            "SELECT entity_id, revision_id, payload FROM revisions WHERE kind = 'SourceVersion'"
        ):
            metadata = json.loads(payload).get('metadata', {})
            raw = metadata.get('DOI') or metadata.get('doi')
            if isinstance(raw, str) and (doi := normalize_doi(raw)) in eligible:
                matches.append((batch.sha256, doi, entity, revision))
        db.executemany('INSERT INTO lp_k1_matches VALUES (?, ?, ?, ?)', matches)

    def batch(self, digest, *, row_number=None):
        with closing(self.registry._connect(write=False)) as db:
            db.execute('BEGIN')
            if row_number is None:
                return _receipt(db, digest)
            rows = _rows(db, 'batch_sha256 = ? AND row_number = ?', (digest, row_number))
            if not rows:
                raise ValueError('unknown Scopus batch row')
            return rows[0]

    def doi(self, value, *, batch=None, details=False):
        normalized = normalize_doi(value)
        with closing(self.registry._connect(write=False)) as db:
            db.execute('BEGIN')
            rows = _rows(db, 'doi = ? AND (? IS NULL OR batch_sha256 = ?)', (normalized, batch, batch))
            if not any(row['candidate_doi'] is not None for row in rows):
                raise ValueError('unknown candidate Scopus DOI in the requested scope')
            equivalents = {}
            for digest in {row['batch_sha256'] for row in rows if row['candidate_doi'] is not None}:
                manifest = db.execute('SELECT manifest FROM lp_batches WHERE sha256 = ?', (digest,)).fetchone()[0]
                for decision in json.loads(manifest)['provenance']['equivalent_rows']:
                    if decision['doi'] == normalized:
                        equivalents[digest] = decision['preferred']
            sources = rows if details else [
                _ref(row) | {'disposition': row['disposition'], 'document_type': row['document_type']}
                for row in rows
            ]
            return {'doi': normalized, **_decision(rows, equivalents), 'sources': sources,
                    'k1_doi_matches': _k1_matches(db, doi=normalized, batch=batch)}
