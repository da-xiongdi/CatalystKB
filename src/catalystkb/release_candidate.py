"""Build and replay the first M4 local admission candidate."""

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal
from uuid import UUID

from pydantic import Field

from catalystkb import release_local
from catalystkb.contracts import FileEntry, Model, Ref
from catalystkb.offline import decode, encoded, fingerprint, is_link

VERSION = "0.3-m4-local"
REAL_SCOPE = "m4-a01-a03-local"
FIXTURE_SCOPE = "m4-synthetic"
APPROVAL = "docs/decision_log.md#2026-12-04-k5-02-复验验收与-m4-首候选本地验证授权"
BASE_ID = "0ecb6788-7850-5caa-9c21-354415ea4f80"
BASE_HASH = "2bd0745a103e54bb28fd186ac57a7a65bfcc8df0d30f7f687757d5df95370f4c"
REAL_SOURCES = {"A01": "10.1016/j.jcat.2024.115344", "A03": "10.1021/jacs.4c01077"}
FIXTURE_SOURCES = {"S01": "urn:catalystkb:m4:fixture:s01"}


class Parent(Model):
    release_id: UUID
    manifest_sha256: str = Field(pattern=release_local.DIGEST)


class Manifest(Model):
    release_id: UUID
    contract_version: Literal["0.3-m4-local"]
    scope: Literal["m4-a01-a03-local", "m4-synthetic"]
    purpose: Literal["local_exploration", "synthetic_only"]
    profile: dict
    previous: Parent | None
    approval: str
    versions: dict[str, str]
    files: tuple[FileEntry, ...]


def descriptor(release_id, manifest_sha256):
    return {"release_id": release_id, "manifest_sha256": manifest_sha256}


def evidence_checks(members):
    return [
        {"evidence_ref": ref.model_dump(mode="json"),
         "asset_sha256": members[Ref.model_validate(member.payload["asset_ref"])].payload["sha256"],
         "status": "resolved"}
        for ref, member in sorted(members.items(), key=lambda pair: pair[0].id)
        if ref.record_type == "Evidence"
    ]


def package_files(files, *, parent, changes, checks, synthetic=False):
    purpose = "synthetic_only" if synthetic else release_local.PURPOSE
    profile = {
        "audience": "local_fixture_operators" if synthetic else "local_catalystkb_cat_ai_reviewers",
        "purpose": purpose,
        "policy": "m4-synthetic-check-1" if synthetic else release_local.POLICY,
        "sources": FIXTURE_SOURCES if synthetic else REAL_SOURCES,
        "source_rule": "allowlist_only",
        "asset_access": "fixture_resolver" if synthetic else "catalystkb_authorized_local_resolver",
        "research_eligible": False,
    }
    vocabulary = decode(files[release_local.VOCAB]) | {"purposes": [purpose]}
    schema = decode(files[release_local.SCHEMA]) | {"manifest": Manifest.model_json_schema()}
    if synthetic:
        schema["payloads"]["Source"]["properties"]["family"] = {"const": "S01", "type": "string"}
        schema["payloads"]["Source"]["properties"]["license"] = {"const": "synthetic_fixture", "type": "string"}
        properties = schema["payloads"]["ReviewDecision"]["properties"]
        properties["purpose"] = {"const": purpose, "type": "string"}
        properties["policy"] = {"const": profile["policy"], "type": "string"}
    files = files | {
        release_local.SCHEMA: encoded(schema),
        release_local.VOCAB: encoded(vocabulary),
        "access.json": encoded(checks),
        "changes.json": encoded(changes),
    }
    attributes = {
        "contract_version": VERSION,
        "scope": FIXTURE_SCOPE if synthetic else REAL_SCOPE,
        "purpose": purpose,
        "profile": profile,
        "previous": parent,
        "approval": APPROVAL,
        "versions": {"data": "0.2-local", "knowledge": "0.2-local",
                     "member_schema": "0.2-local", "evidence_locator": "k5-local-ir-anchor-0.1",
                     "vocabulary": vocabulary["version"]},
        "files": [dict(path=name, **fingerprint(content)) for name, content in sorted(files.items())],
    }
    manifest = attributes | {"release_id": str(release_local.identity("m4-release", release_local.digest(attributes)))}
    Manifest.model_validate(manifest)
    return manifest, files | {"manifest.json": encoded(manifest)}


def trusted_candidate(root):
    base = root / ".catalystkb/k5-01/releases" / BASE_ID
    # Reassembly verifies registered original fingerprints, local license and all evidence anchors.
    manifest, files, members = release_local.assemble(root)
    release_local.compare_package(base, files)
    if (str(manifest.release_id), fingerprint(files.pop("manifest.json"))["sha256"]) != (BASE_ID, BASE_HASH):
        raise ValueError("candidate predecessor differs from the authorized release")
    candidate, output = package_files(
        files, parent=descriptor(BASE_ID, BASE_HASH),
        changes=[{"action": "repackage", "reason": "Freeze local admission profile with unchanged research revisions"}],
        checks=evidence_checks(members),
    )
    return candidate, output, members


def build(root, output: Path):
    if output.exists() or is_link(output):
        raise ValueError("candidate output must be a new directory")
    manifest, files, _ = trusted_candidate(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".m4-candidate-") as tmp:
        stage = Path(tmp) / "package"
        for name, content in files.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        release_local.compare_package(stage, files)
        stage.rename(output)
    return descriptor(manifest["release_id"], fingerprint(files["manifest.json"])["sha256"])


def validate(root, package):
    manifest, files, members = trusted_candidate(root)
    release_local.compare_package(package, files)
    return descriptor(manifest["release_id"], fingerprint(files["manifest.json"])["sha256"]) | {
        "contract_version": VERSION, "members": len(members),
        "resolved_evidence": len(decode(files["access.json"])),
    }
