"""Immutable, versioned LP pool snapshots stored additively in the literature registry."""

from __future__ import annotations

from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from catalystkb.literature import LiteratureRegistry
from catalystkb.literature_pool import ScopusIntake
from catalystkb.screening import freeze_doi

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS lp_snapshot_versions (
       version TEXT PRIMARY KEY, manifest TEXT NOT NULL, sealed INTEGER NOT NULL DEFAULT 0 CHECK(sealed IN (0,1)),
       created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""",
    """CREATE TABLE IF NOT EXISTS lp_snapshot_members (
       version TEXT NOT NULL REFERENCES lp_snapshot_versions(version), doi TEXT NOT NULL,
       fingerprint TEXT, title TEXT, year INTEGER, document_type TEXT, original_status TEXT NOT NULL,
       effective_status TEXT NOT NULL, k2 TEXT NOT NULL, k3 TEXT NOT NULL, payload TEXT NOT NULL,
       PRIMARY KEY(version, doi))""",
    """CREATE TABLE IF NOT EXISTS lp_snapshot_audit (
       seq INTEGER PRIMARY KEY AUTOINCREMENT, version TEXT NOT NULL, action TEXT NOT NULL,
       manifest_sha256 TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""",
    "CREATE INDEX IF NOT EXISTS lp_snapshot_doi ON lp_snapshot_members(doi, version)",
    """CREATE TRIGGER IF NOT EXISTS lp_snapshot_versions_no_update BEFORE UPDATE ON lp_snapshot_versions
       WHEN NOT (OLD.sealed=0 AND NEW.sealed=1 AND NEW.version=OLD.version AND NEW.manifest=OLD.manifest AND NEW.created_at=OLD.created_at)
       BEGIN SELECT RAISE(ABORT, 'LP snapshots are immutable'); END""",
    """CREATE TRIGGER IF NOT EXISTS lp_snapshot_versions_no_delete BEFORE DELETE ON lp_snapshot_versions
       BEGIN SELECT RAISE(ABORT, 'LP snapshots are immutable'); END""",
    """CREATE TRIGGER IF NOT EXISTS lp_snapshot_members_no_update BEFORE UPDATE ON lp_snapshot_members
       BEGIN SELECT RAISE(ABORT, 'LP snapshot members are immutable'); END""",
    """CREATE TRIGGER IF NOT EXISTS lp_snapshot_members_no_delete BEFORE DELETE ON lp_snapshot_members
       BEGIN SELECT RAISE(ABORT, 'LP snapshot members are immutable'); END""",
    """CREATE TRIGGER IF NOT EXISTS lp_snapshot_audit_no_update BEFORE UPDATE ON lp_snapshot_audit
       BEGIN SELECT RAISE(ABORT, 'LP snapshot audit is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS lp_snapshot_audit_no_delete BEFORE DELETE ON lp_snapshot_audit
       BEGIN SELECT RAISE(ABORT, 'LP snapshot audit is append-only'); END""",
    """CREATE TRIGGER IF NOT EXISTS lp_snapshot_members_no_insert_sealed BEFORE INSERT ON lp_snapshot_members
       WHEN EXISTS (SELECT 1 FROM lp_snapshot_versions WHERE version=NEW.version AND sealed=1)
       BEGIN SELECT RAISE(ABORT, 'LP snapshot members are sealed'); END""",
)


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _rows(receipt):
    records = receipt.get("records")
    if not isinstance(records, list):
        raise ValueError("LP-05 receipt records must be a list")
    if not records:
        raise ValueError("LP-05 receipt cannot freeze an empty DOI set")
    rows, seen = [], set()
    for item in records:
        if not isinstance(item, dict) or not isinstance(item.get("doi"), str) or not item["doi"].strip():
            raise ValueError("each LP-05 record requires a DOI")
        doi = item["doi"].strip().lower()
        if doi in seen:
            raise ValueError("duplicate DOI in LP-05 receipt")
        seen.add(doi)
        if not isinstance(item.get("effective_status"), str) or not isinstance(item.get("original_status"), str):
            raise ValueError("LP-05 record must retain original and effective status")
        if item["original_status"] not in {"include", "exclude", "uncertain", "failed", "registry_pending"}:
            raise ValueError("unsupported original LP-05 status")
        if item["effective_status"] not in {"include", "exclude", "uncertain", "failed", "registry_pending"}:
            raise ValueError("unsupported effective LP-05 status")
        if item["effective_status"] == "include" and item["original_status"] in {"uncertain", "failed", "registry_pending"}:
            raise ValueError("unresolved LP-05 records cannot become included")
        if item.get("document_type") not in (None, "Article", "Review"):
            raise ValueError("unsupported document type")
        if item.get("k2") not in (None, "potential", "no_apparent_value", "uncertain", "not_allowed", "missing"):
            raise ValueError("unsupported K2 value")
        if item.get("k3") not in (None, "potential", "no_apparent_value", "uncertain", "not_allowed", "missing"):
            raise ValueError("unsupported K3 value")
        rows.append((doi, item))
    return sorted(rows)


def _build_manifest(receipt, receipt_sha, members, implementation_sha):
    by_type, by_year, by_potential, cross, by_status, by_original = (Counter() for _ in range(6))
    for row in members:
        by_status[row["effective_status"]] += 1
        by_original[row["original_status"]] += 1
        if not row["included"]:
            continue
        by_type[row["document_type"] or "missing"] += 1
        by_year[str(row["year"] if row["year"] is not None else "missing")] += 1
        by_potential[f"K2={row['k2']}|K3={row['k3']}"] += 1
        cross[f"{row['document_type'] or 'missing'}|K2={row['k2']}|K3={row['k3']}"] += 1
    return {
        "schema": "lp-pool-snapshot-1", "version": "1.0",
        "protocol": receipt.get("protocol"), "lp05_batch_sha256": receipt.get("batch_sha256"),
        "receipt_sha256": receipt_sha, "implementation_sha256": implementation_sha,
        "member_count": len(members), "member_sha256": sha256(_canonical(members).encode()).hexdigest(),
        "statistics": {"original_disposition": dict(sorted(by_original.items())),
                       "effective_disposition": dict(sorted(by_status.items())), "included": sum(r["included"] for r in members),
                       "unresolved": sum(r["unresolved"] for r in members),
                       "included_document_type": dict(sorted(by_type.items())),
                       "included_year": dict(sorted(by_year.items())),
                       "included_k2_k3": dict(sorted(by_potential.items())),
                       "included_k2": dict(sorted(Counter(r["k2"] for r in members if r["included"]).items())),
                       "included_k3": dict(sorted(Counter(r["k3"] for r in members if r["included"]).items())),
                       "included_cross": dict(sorted(cross.items()))},
    }


def _verified_source(registry, batch_sha, doi, item):
    """Rebuild the LP-02 preferred DOI identity from its exact source rows."""
    detail = ScopusIntake(registry).doi(doi, batch=batch_sha, details=True)
    frozen = freeze_doi(detail)
    fingerprints = sorted(version.identity.input_sha256 for version in frozen.versions)
    expected = item.get("fingerprint")
    if expected is None:
        supplied = sorted(item.get("candidate_fingerprints") or [])
        if supplied != fingerprints:
            raise ValueError(f"LP-05 candidate fingerprints differ from LP-02 source rows for {doi}")
    elif fingerprints != [expected] or frozen.blockers:
        raise ValueError(f"LP-05 fingerprint differs from LP-02 source rows for {doi}")
    preferred = detail.get("preferred_source")
    if len(frozen.versions) == 1:
        version = frozen.versions[0]
        metadata = {"Title": version.fields.title, "Year": version.fields.year,
                    "Document Type": version.document_type}
    else:
        metadata = {}
    return metadata, preferred


def freeze(registry: LiteratureRegistry, receipt_path, *, version="1.0", expected_sha256, apply=False):
    """Validate and preview a snapshot; set apply=True only for the authorized registry migration."""
    raw = Path(receipt_path).read_bytes()
    actual_sha = sha256(raw).hexdigest()
    if actual_sha != expected_sha256:
        raise ValueError("LP-05 receipt SHA-256 mismatch")
    receipt = json.loads(raw)
    if receipt.get("protocol") != "lp-screening-3.1":
        raise ValueError("unsupported LP-05 screening protocol")
    if not receipt.get("batch_sha256"):
        raise ValueError("LP-05 receipt missing frozen batch fingerprint")
    source_rows = _rows(receipt)
    with closing(registry._connect(write=False)) as source_db:
        try:
            intake_batches = {row[0] for row in source_db.execute("SELECT sha256 FROM lp_batches")}
        except sqlite3.Error as exc:
            raise ValueError("LP-02 DOI registry is unavailable; snapshot completeness cannot be verified") from exc
    if receipt.get("batch_sha256") not in intake_batches:
        raise ValueError("LP-05 receipt must pin the actual LP-02 intake batch SHA-256")
    with closing(registry._connect(write=False)) as source_db:
        registered_dois = {row[0] for row in source_db.execute(
            "SELECT DISTINCT candidate_doi FROM lp_rows WHERE batch_sha256=? AND candidate_doi IS NOT NULL",
            (receipt["batch_sha256"],))}
    receipt_dois = {doi for doi, _ in source_rows}
    if receipt_dois != registered_dois:
        raise ValueError("LP-05 snapshot DOI set does not exactly match the LP-02 registry")
    members = []
    for doi, item in source_rows:
        metadata, source_ref = _verified_source(registry, receipt["batch_sha256"], doi, item)
        if item["effective_status"] == "include" and source_ref is None:
            raise ValueError(f"included DOI has no unambiguous preferred LP-02 source: {doi}")
        for field, source_key in (("title", "Title"), ("year", "Year"), ("document_type", "Document Type")):
            supplied = item.get(field)
            registered = metadata.get(source_key)
            if supplied is not None and registered is not None and str(supplied) != str(registered):
                raise ValueError(f"LP-05 {field} differs from the unambiguous LP-02 source for {doi}")
        row = {"doi": doi, "fingerprint": item.get("fingerprint"), "title": item.get("title"),
               "year": item.get("year") if item.get("year") is not None else metadata.get("Year"),
               "document_type": item.get("document_type") if item.get("document_type") is not None else metadata.get("Document Type"),
               "original_status": item["original_status"], "effective_status": item["effective_status"],
               "k2": item.get("k2") or "missing", "k3": item.get("k3") or "missing",
               "included": item["effective_status"] == "include"}
        row["unresolved"] = item["effective_status"] in {"uncertain", "failed", "registry_pending"}
        row["reviewed"] = bool(item.get("review"))
        row["review"] = item.get("review")
        row["sources"] = item.get("sources", [])
        row["evidence"] = item.get("evidence", [])
        row["production_decision"] = item.get("production_decision")
        row["reasons"] = item.get("reasons", [])
        row["blockers"] = item.get("blockers", [])
        row["candidate_fingerprints"] = item.get("candidate_fingerprints", [])
        row["deferral"] = item.get("deferral")
        row["evidence_hashes"] = item.get("evidence_hashes", [])
        row["source_record"] = item
        if row["title"] is None:
            row["title"] = metadata.get("Title")
        if row["year"] is not None:
            try:
                row["year"] = int(row["year"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid source year for {doi}") from exc
        if item["effective_status"] != "registry_pending" and (row["year"] is None or row["document_type"] not in {"Article", "Review"}):
            raise ValueError(f"LP-02 preferred source year/type is incomplete for {doi}")
        row["lp02_source"] = source_ref
        members.append(row)
    implementation_sha = _digest(Path(__file__))
    manifest = _build_manifest(receipt, actual_sha, members, implementation_sha) | {"version": version}
    manifest_text = _canonical(manifest)
    manifest_sha = sha256(manifest_text.encode()).hexdigest()
    with closing(registry._connect(write=apply, existing=apply)) as db:
        if not apply:
            memory = sqlite3.connect(":memory:")
            try:
                db.backup(memory)
            finally:
                db.close()
            db = memory
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        try:
            for stmt in SCHEMA:
                db.execute(stmt)
            existing = db.execute("SELECT manifest FROM lp_snapshot_versions WHERE version=?", (version,)).fetchone()
            if existing:
                if existing[0] != manifest_text:
                    raise ValueError("snapshot version already exists with different frozen content")
                stored = _verify_version_db(db, version)
                if stored != members:
                    raise ValueError("snapshot member rows differ from supplied frozen content")
                action = None
            else:
                db.execute("INSERT INTO lp_snapshot_versions(version,manifest,sealed) VALUES (?,?,0)", (version, manifest_text))
                db.executemany("INSERT INTO lp_snapshot_members VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                               ((version, r["doi"], r["fingerprint"], r["title"], r["year"], r["document_type"],
                                 r["original_status"], r["effective_status"], r["k2"], r["k3"], _canonical(r)) for r in members))
                db.execute("UPDATE lp_snapshot_versions SET sealed=1 WHERE version=?", (version,))
                action = "freeze"
                db.execute("INSERT INTO lp_snapshot_audit(version,action,manifest_sha256,detail) VALUES (?,?,?,?)",
                           (version, "freeze", manifest_sha, _canonical({"member_count": len(members), "apply": apply})))
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            if not apply:
                db.close()
    return {"preview": not apply, "version": version, "manifest": manifest, "manifest_sha256": manifest_sha}


def versions(registry):
    with closing(registry._connect(write=False)) as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lp_snapshot_versions'").fetchone() is None:
            return []
        names = [row[0] for row in db.execute("SELECT version FROM lp_snapshot_versions ORDER BY version")]
        return [_verified_manifest_db(db, name) for name in names]


def _verify_version_db(db, version):
    meta = db.execute("SELECT manifest,sealed FROM lp_snapshot_versions WHERE version=?", (version,)).fetchone()
    if meta is None:
        raise ValueError("unknown LP snapshot version")
    if meta[1] != 1:
        raise ValueError("LP snapshot version is not sealed")
    frozen = json.loads(meta[0])
    payloads = [json.loads(row[0]) for row in db.execute(
        "SELECT payload FROM lp_snapshot_members WHERE version=? ORDER BY doi", (version,))]
    if len(payloads) != frozen.get("member_count"):
        raise ValueError("LP snapshot member count differs from manifest")
    if sha256(_canonical(payloads).encode()).hexdigest() != frozen.get("member_sha256"):
        raise ValueError("LP snapshot member content differs from manifest")
    for row in db.execute("SELECT doi,fingerprint,title,year,document_type,original_status,effective_status,k2,k3,payload FROM lp_snapshot_members WHERE version=?", (version,)):
        payload = json.loads(row[9])
        expected = (payload["doi"], payload["fingerprint"], payload["title"], payload["year"], payload["document_type"], payload["original_status"], payload["effective_status"], payload["k2"], payload["k3"])
        if row[:9] != expected:
            raise ValueError("LP snapshot member columns differ from frozen payload")
    return payloads


def _verified_manifest_db(db, version):
    _verify_version_db(db, version)
    raw = db.execute("SELECT manifest FROM lp_snapshot_versions WHERE version=?", (version,)).fetchone()[0]
    return json.loads(raw)


def manifest(registry, version):
    with closing(registry._connect(write=False)) as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lp_snapshot_versions'").fetchone() is None:
            raise ValueError("unknown LP snapshot version")
        return _verified_manifest_db(db, version)


def members(registry, version, *, view="all", k2_only=False, k3_only=False, doi=None):
    if view not in {"all", "included", "unresolved"}:
        raise ValueError("view must be all, included, or unresolved")
    where, args = ["version=?"], [version]
    if view == "included": where.append("effective_status='include'")
    if view == "unresolved": where.append("effective_status IN ('uncertain','failed','registry_pending')")
    if k2_only: where.extend(["effective_status='include'", "k2='potential'", "document_type='Article'"])
    if k3_only: where.extend(["effective_status='include'", "k3='potential'"])
    if doi is not None: where.append("doi=?"); args.append(doi.lower())
    with closing(registry._connect(write=False)) as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lp_snapshot_versions'").fetchone() is None:
            raise ValueError("unknown LP snapshot version")
        _verify_version_db(db, version)
        return [json.loads(row[0]) for row in db.execute("SELECT payload FROM lp_snapshot_members WHERE " + " AND ".join(where) + " ORDER BY doi", args)]


def statistics(registry, version):
    return manifest(registry, version)["statistics"]
