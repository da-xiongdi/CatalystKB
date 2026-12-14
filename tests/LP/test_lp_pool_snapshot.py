import hashlib
import json
import sqlite3
from types import SimpleNamespace

import pytest

from catalystkb.literature import LiteratureRegistry
from catalystkb.literature import REGISTRY_ID
from catalystkb import lp_pool_snapshot
from catalystkb.lp_pool_snapshot import freeze, members


def _registry(path):
    path.mkdir()
    db = sqlite3.connect(path / "registry.sqlite3")
    db.execute(f"PRAGMA application_id={REGISTRY_ID}")
    db.execute("CREATE TABLE lp_batches(sha256 TEXT PRIMARY KEY, manifest TEXT, imported_at TEXT)")
    db.execute("CREATE TABLE lp_dois(doi TEXT PRIMARY KEY)")
    db.execute("""CREATE TABLE lp_rows(batch_sha256 TEXT,row_number INTEGER,raw TEXT,doi TEXT,document_type TEXT,
               standard_doi INTEGER,disposition TEXT,candidate_doi TEXT)""")
    db.execute("CREATE TABLE lp_k1_matches(batch_sha256 TEXT,doi TEXT,source_version_id TEXT,revision_id TEXT)")
    db.execute("INSERT INTO lp_batches VALUES (?,?,?)", ("b" * 64, json.dumps({"provenance": {"equivalent_rows": []}}), "fixture"))
    db.commit()
    db.close()
    return LiteratureRegistry(path)


def test_snapshot_freezes_all_dispositions_and_replays_immutably(tmp_path, monkeypatch):
    registry = _registry(tmp_path / "literature")
    receipt = {
        "protocol": "lp-screening-3.1", "batch_sha256": "b" * 64,
        "records": [
            {"doi": "10.1/a", "fingerprint": None, "title": "Included", "year": 2020,
                 "document_type": "Article", "original_status": "include", "effective_status": "include",
             "k2": "potential", "k3": "no_apparent_value", "sources": [{"source": "fixture"}], "evidence": []},
            {"doi": "10.1/b", "fingerprint": None, "title": "Review", "year": 2021,
                 "document_type": "Review", "original_status": "include", "effective_status": "include",
             "k2": "potential", "k3": "potential", "review": {"status": "linked"}},
            {"doi": "10.1/c", "fingerprint": None, "title": "Unresolved", "year": None,
             "document_type": None, "original_status": "registry_pending", "effective_status": "registry_pending",
             "k2": "missing", "k3": "missing"},
        ],
    }
    path = tmp_path / "receipt.json"
    db = sqlite3.connect(registry.database)
    for number, item in enumerate(receipt["records"], 1):
        db.execute("INSERT INTO lp_dois VALUES (?)", (item["doi"],))
        metadata = {"Title": item.get("title"), "Year": str(item.get("year") or ""),
                    "Document Type": item.get("document_type") or "", "Abstract": "fixture abstract"}
        db.execute("INSERT INTO lp_rows VALUES (?,?,?,?,?,?,?,?)",
                   ("b" * 64, number, json.dumps(metadata), item["doi"], item.get("document_type") or "Article", 1,
                    "ELIGIBLE", item["doi"]))
    db.commit()
    db.close()
    monkeypatch.setattr(lp_pool_snapshot, "_verified_source", lambda registry, batch, doi, item: (
        {"Title": item.get("title"), "Year": item.get("year"), "Document Type": item.get("document_type")},
        {"batch_sha256": batch, "row_number": next(i for i, row in enumerate(receipt["records"], 1) if row["doi"] == doi)}
    ))
    path.write_text(json.dumps(receipt), encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    preview = freeze(registry, path, expected_sha256=digest)
    assert preview["preview"] and preview["manifest"]["member_count"] == 3
    applied = freeze(registry, path, expected_sha256=digest, apply=True)
    assert not applied["preview"]
    assert len(members(registry, "1.0")) == 3
    assert [r["doi"] for r in members(registry, "1.0", view="unresolved")] == ["10.1/c"]
    assert [r["doi"] for r in members(registry, "1.0", k2_only=True)] == ["10.1/a"]
    assert members(registry, "1.0", doi="10.1/b")[0]["reviewed"]
    db = sqlite3.connect(registry.database)
    before_audit = db.execute("SELECT COUNT(*) FROM lp_snapshot_audit").fetchone()[0]
    db.close()
    assert freeze(registry, path, expected_sha256=digest, apply=True)["manifest"] == applied["manifest"]
    db = sqlite3.connect(registry.database)
    assert db.execute("SELECT COUNT(*) FROM lp_snapshot_audit").fetchone()[0] == before_audit
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        db.execute("UPDATE lp_snapshot_members SET title='tampered' WHERE version='1.0'")
    db.rollback()
    db.close()
    assert len(freeze(registry, path, version="1.1", expected_sha256=digest, apply=True)["manifest"]) > 0
    changed = dict(receipt)
    changed["records"] = receipt["records"][:1]
    path.write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        freeze(registry, path, expected_sha256=digest, apply=True)


def test_snapshot_rejects_duplicate_doi_and_version_mutation(tmp_path):
    registry = _registry(tmp_path / "literature")
    receipt = {"protocol": "lp-screening-3.1", "batch_sha256": "b" * 64, "records": [
        {"doi": "10.1/a", "original_status": "include", "effective_status": "include"},
        {"doi": "10.1/a", "original_status": "include", "effective_status": "include"},
    ]}
    path = tmp_path / "receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="duplicate DOI"):
        freeze(registry, path, expected_sha256=digest, apply=True)
    assert lp_pool_snapshot.versions(registry) == []
    with pytest.raises(ValueError, match="unknown LP snapshot version"):
        members(registry, "unknown")
    path.write_text(json.dumps({"protocol": "lp-screening-3.1", "batch_sha256": "b" * 64, "records": []}), encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="empty DOI set"):
        freeze(registry, path, expected_sha256=digest, apply=True)


def test_source_identity_verification_pins_fingerprint_and_preferred_ref(monkeypatch, tmp_path):
    registry = _registry(tmp_path / "literature")
    preferred = {"batch_sha256": "b" * 64, "row_number": 7}
    detail = {"preferred_source": preferred}
    monkeypatch.setattr(lp_pool_snapshot.ScopusIntake, "doi", lambda self, doi, batch, details: detail)
    version = SimpleNamespace(identity=SimpleNamespace(input_sha256="f" * 64),
                              fields=SimpleNamespace(title="Exact", year=2024), document_type="Article")
    frozen = SimpleNamespace(versions=[version], blockers=[])
    monkeypatch.setattr(lp_pool_snapshot, "freeze_doi", lambda value: frozen)
    metadata, source_ref = lp_pool_snapshot._verified_source(
        registry, "b" * 64, "10.1/a", {"fingerprint": "f" * 64})
    assert metadata == {"Title": "Exact", "Year": 2024, "Document Type": "Article"}
    assert source_ref == preferred
    with pytest.raises(ValueError, match="fingerprint differs"):
        lp_pool_snapshot._verified_source(registry, "b" * 64, "10.1/a", {"fingerprint": "0" * 64})
