"""Replay and advance a local release journal rooted in the frozen synthetic K0 package."""

from contextlib import closing
from dataclasses import dataclass
import re
import sqlite3
from typing import Annotated, Literal
from uuid import UUID, NAMESPACE_URL, uuid5

from pydantic import Field

from catalystkb.contracts import Member, Model, Ref, key, validate_closure
from catalystkb.document_ir import _owned
from catalystkb.offline import decode, encoded, fingerprint, validate_package

BASE_ID = UUID("528f80c4-a645-52c3-a44e-33f80b5e2c19")
BASE_SHA256 = "e5b5283bf63d93cce9ed253ec915b7846f77ed291b594da4f08e00600e357322"
VERSION = "k5-03-synthetic-1"
CREATE_JOURNAL = """CREATE TABLE IF NOT EXISTS release_journal (
    sequence INTEGER PRIMARY KEY, manifest BLOB NOT NULL
)"""


class Withdrawal(Model):
    action: Literal["withdraw"]
    target_ref: Ref
    reason: str = Field(min_length=1)


class Correction(Model):
    action: Literal["replace"]
    target_ref: Ref
    reason: str = Field(min_length=1)
    replacement: Member


class Delta(Model):
    contract_version: Literal["k5-03-synthetic-1"]
    purpose: Literal["synthetic_only"]
    parent_release_id: UUID
    parent_manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    changes: tuple[Annotated[Correction | Withdrawal, Field(discriminator="action")], ...] = Field(
        min_length=1
    )


@dataclass
class Replay:
    release_id: UUID
    manifest_sha256: str
    members: list[Member]
    seen: set
    manifest: dict | None = None


def _base(root):
    package = root / "artifacts/K0/K0-03/preview-final/package"
    members = validate_package(package, expected_manifest_sha256=BASE_SHA256)
    return Replay(BASE_ID, BASE_SHA256, members, {member.ref() for member in members})


def _manifest(delta):
    descriptor = delta.model_dump(mode="json")
    checksum = fingerprint(encoded(descriptor))["sha256"]
    return descriptor | {"release_id": str(uuid5(NAMESPACE_URL, f"catalystkb:{VERSION}:{checksum}"))}


def _advance(previous, delta, manifest):
    if (delta.parent_release_id, delta.parent_manifest_sha256) != (
        previous.release_id, previous.manifest_sha256
    ):
        raise ValueError("delta parent release or manifest hash differs from current history")
    members = {member.ref(): member for member in previous.members}
    targets = set()
    new = {}
    for change in delta.changes:
        target = key(change.target_ref)
        old = members.get(target)
        if target in targets or old is None or old.member_role != "current":
            raise ValueError("delta target must resolve to a distinct current revision")
        targets.add(target)
        if isinstance(change, Correction):
            revised = change.replacement
            revised_ref = revised.ref()
            if revised_ref[:2] != target[:2] or revised.member_role != "current":
                raise ValueError("correction must retain the record identity and current role")
            if revised_ref in previous.seen or revised_ref in new or old.payload == revised.payload:
                raise ValueError("correction must have new content and an unused revision")
            new[revised_ref] = revised
    current = [member for ref, member in members.items() if ref not in targets] + list(new.values())
    validate_closure(current)
    checksum = fingerprint(encoded(manifest))["sha256"]
    return Replay(UUID(manifest["release_id"]), checksum, current, previous.seen | new.keys(), manifest)


def _replay(base, entries, release_id=None):
    current = base
    if release_id == current.release_id:
        return current
    for (raw,) in entries:
        stored = decode(raw)
        claimed_id = stored.pop("release_id")
        delta = Delta.model_validate(stored)
        manifest = _manifest(delta)
        if manifest["release_id"] != claimed_id or encoded(manifest) != raw:
            raise ValueError("stored lifecycle manifest differs from its content identity")
        current = _advance(current, delta, manifest)
        if release_id == current.release_id:
            return current
    if release_id is not None:
        raise ValueError("release ID is absent from the local lifecycle journal")
    return current


def _database(root, catalog):
    if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", catalog) is None:
        raise ValueError("catalog name must use lowercase ASCII letters, digits and hyphens")
    base = root / ".catalystkb"
    return _owned(base / "k5-03" / f"{catalog}.sqlite", base)


def _summary(view):
    return {"release_id": str(view.release_id), "manifest_sha256": view.manifest_sha256,
            "purpose": "synthetic_only", "members": len(view.members), "delta_manifest": view.manifest}


def apply(root, catalog, delta_path):
    delta = Delta.model_validate(decode(delta_path.read_bytes()))
    manifest = _manifest(delta)
    base = _base(root)
    database = _database(root, catalog)
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(CREATE_JOURNAL)
        head = _replay(base, db.execute("SELECT manifest FROM release_journal ORDER BY sequence"))
        if head.release_id == UUID(manifest["release_id"]) and head.manifest == manifest:
            return _summary(head) | {"status": "reused"}
        view = _advance(head, delta, manifest)
        db.execute("INSERT INTO release_journal(manifest) VALUES (?)", (encoded(manifest),))
        return _summary(view) | {"status": "applied"}


def replay(root, catalog, release_id=None, *, expected_manifest_sha256=None):
    base = _base(root)
    database = _database(root, catalog)
    if database.exists():
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            exists = db.execute("SELECT 1 FROM sqlite_schema WHERE name='release_journal'").fetchone()
            entries = db.execute("SELECT manifest FROM release_journal ORDER BY sequence") if exists else ()
            view = _replay(base, entries, release_id)
    else:
        view = _replay(base, (), release_id)
    if expected_manifest_sha256 is not None and view.manifest_sha256 != expected_manifest_sha256:
        raise ValueError("lifecycle replay manifest SHA-256 differs from expected checkpoint")
    return _summary(view) | {"rows": [member.model_dump(mode="json") for member in view.members]}
