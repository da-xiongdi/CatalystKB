"""Build, replay and query the authorized K5-01 local research snapshot."""

from collections import defaultdict
from decimal import Decimal
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Literal
from uuid import UUID, NAMESPACE_URL, uuid5

from pydantic import Field, JsonValue

from catalystkb.contracts import FieldEvidence, FileEntry, Model, Ref, refs
from catalystkb.document_ir import DocumentReader, _owned
from catalystkb.literature import LiteratureRegistry
from catalystkb.offline import decode, encoded, fingerprint, is_link, package_files, validate_package
from catalystkb.quality_review import PURPOSE


VERSION = "0.2-local"
SCOPE = "m3-a01-a03-local"
APPROVAL = "docs/decision_log.md#k5-01-本地执行授权"
POLICY = "m3-model-crosscheck-0.1"
APPROVED_PROJECTION = "53ab152819cb72cf731b6439b6cc6596d8546ff67397e38194a478d7947317c0"
SCHEMA = "schemas/local-package.json"
VOCAB = "vocab/vocab.json"
FILES = {
    "Source": "sources.jsonl", "SourceVersion": "sources.jsonl", "Asset": "assets.jsonl",
    "ReportedMeasure": "observations.jsonl", "ScopedClaim": "claims.jsonl",
    "Evidence": "evidence.jsonl", "FieldEvidence": "evidence.jsonl",
    "Run": "provenance.jsonl", "ReviewDecision": "provenance.jsonl",
}
DIGEST = r"^[0-9a-f]{64}$"


class Source(Model):
    family: Literal["A01", "A03"]
    doi: str
    license: Literal["CC BY 4.0"]


class SourceVersion(Model):
    source_ref: Ref


class Asset(Model):
    source_version_ref: Ref
    sha256: str = Field(pattern=DIGEST)
    ir_run: str = Field(pattern=r"^[0-9a-f]{32}$")
    access_mode: Literal["authorized_resolver"] = "authorized_resolver"


class Locator(Model):
    page: int = Field(ge=1, strict=True)
    block: str = Field(pattern=r"^#/(texts|tables)/[0-9]+$")
    cell: tuple[int | None, int | None] | None = None
    span: tuple[int, int] | None = None
    bbox: tuple[float, float, float, float] | None = None
    cell_basis: Literal["native_geometry", "document_ir"] | None = None


class Evidence(Model):
    asset_ref: Ref
    locator_version: Literal["k5-local-ir-anchor-0.1"] = "k5-local-ir-anchor-0.1"
    locator: Locator


class ResearchRecord(Model):
    source_version_ref: Ref
    source_key: str = Field(min_length=1)
    evidence_refs: tuple[Ref, ...] = Field(min_length=1)
    fields: dict[str, JsonValue]


class Run(Model):
    kind: Literal["source_review", "deterministic"]
    fingerprint: str = Field(pattern=DIGEST)


class ReviewDecision(Model):
    target_ref: Ref
    evidence_refs: tuple[Ref, ...] = Field(min_length=1)
    runs: tuple[Ref, Ref]
    upstream_revision: str = Field(pattern=DIGEST)
    authority_kind: Literal["historical_gate", "matched_inventory", "reverified_revision", "aligned_unit"]
    upstream_lineage: dict[str, str]
    projection_sha256: str = Field(pattern=DIGEST)
    policy: Literal["m3-model-crosscheck-0.1"] = POLICY
    purpose: Literal["local_exploration"] = PURPOSE
    disposition: Literal["release"] = "release"


PAYLOADS = {
    "Source": Source, "SourceVersion": SourceVersion, "Asset": Asset, "Evidence": Evidence,
    "ReportedMeasure": ResearchRecord, "ScopedClaim": ResearchRecord,
    "FieldEvidence": FieldEvidence, "Run": Run, "ReviewDecision": ReviewDecision,
}


class Member(Ref):
    member_role: Literal["current", "dependency_only"]
    payload: dict[str, JsonValue]


class Manifest(Model):
    release_id: UUID
    contract_version: Literal["0.2-local"] = VERSION
    scope: Literal["m3-a01-a03-local"] = SCOPE
    purpose: Literal["local_exploration"] = PURPOSE
    approval: str = APPROVAL
    snapshot_date: Literal["2026-12-03"] = "2026-12-03"
    inputs: dict[str, str]
    projection_sha256: str = Field(pattern=DIGEST)
    files: tuple[FileEntry, ...]


def identity(group, key):
    return uuid5(NAMESPACE_URL, f"catalystkb:{group}:{key}")


def digest(value):
    return fingerprint(encoded(value))["sha256"]


def reference(member):
    return Ref(record_type=member.record_type, id=member.id, revision_id=member.revision_id)


def research_kind(channel):
    return {"K2": "ReportedMeasure", "K3": "ScopedClaim"}[channel]


class Assembly:
    def __init__(self, root):
        self.root = root
        self.members = {}
        self.readers = {}
        self.verified_locators = set()
        private = root / ".catalystkb"
        self.registry = LiteratureRegistry(_owned(private / "literature", private))
        config = decode(_owned(private / "zotero.json", private).read_bytes())
        self.registry_scope = ("zotero", config["server_id"] + "/users/0",
                               config["collection"] + ("/recursive" if config["recursive"] else ""))

    def add(self, kind, key, payload, *, fixed=None, primary=False):
        payload = PAYLOADS[kind].model_validate(payload).model_dump(mode="json", exclude_none=True)
        if fixed is None:
            stable_id = identity(kind, key)
            fixed = Ref(record_type=kind, id=stable_id, revision_id=uuid5(stable_id, digest(payload)))
        if fixed.record_type != kind:
            raise ValueError("fixed reference has the wrong type")
        item = Member(**fixed.model_dump(), member_role="current" if primary else "dependency_only", payload=payload)
        if self.members.setdefault(fixed, item) != item:
            raise ValueError("different payloads use the same immutable reference")
        return fixed

    def add_source(self, family, source):
        ir = self.reader(source["ir_run"]).manifest["assets"][family]
        asset_ref = Ref.model_validate(source["asset_ref"])
        version_ref = Ref.model_validate(source["source_version_ref"])
        if (Ref.model_validate(ir["asset_ref"]), Ref.model_validate(ir["source_version_ref"]), ir["asset_sha256"]) != (
                asset_ref, version_ref, source["asset_sha256"]):
            raise ValueError("asset and source do not match the registered IR")
        originals = self.registry.parser_inputs(*self.registry_scope, revision=str(asset_ref.revision_id))
        if len(originals) != 1:
            raise ValueError("registered original cannot be resolved")
        original, = originals
        if (original["sha256"] != source["asset_sha256"]
                or Ref.model_validate(original["source_version_ref"]) != version_ref
                or source["license"] not in original["approval"]["license_evidence"]):
            raise ValueError("registered source rights or fingerprint differ")
        origin = self.add("Source", source["doi"], dict(family=family, doi=source["doi"], license=source["license"]))
        self.add("SourceVersion", "", {"source_ref": origin}, fixed=version_ref)
        self.add("Asset", "", dict(source_version_ref=version_ref, sha256=source["asset_sha256"],
                                  ir_run=source["ir_run"]), fixed=asset_ref)
        return version_ref, asset_ref

    def reader(self, run):
        if run not in self.readers:
            self.readers[run] = DocumentReader(self.root, run)
        return self.readers[run]

    def add_record(self, row, references, sources):
        family = row["family"]
        kind = research_kind(row["channel"])
        source, asset = references[family]
        key = f"{family}:{row['source_key']}"
        validate_fields(row["channel"], family, row["fields"])
        locations = []
        field_edges = []
        for raw in row["locators"]:
            fields = dict(raw)
            field_path = fields.pop("field_path", "/fields/claim" if kind == "ScopedClaim" else None)
            if fields.get("cell") is not None:
                fields["cell_basis"] = "native_geometry" if fields.get("bbox") is not None else "document_ir"
            locator = Locator.model_validate(fields)
            physical_key = family, locator
            if physical_key not in self.verified_locators:
                verify_locator(self.reader(sources[family]["ir_run"]), family, locator)
                self.verified_locators.add(physical_key)
            evidence = self.add("Evidence", f"{asset.id}:{digest(locator.model_dump(mode='json'))}",
                                dict(asset_ref=asset, locator=locator))
            if evidence not in locations:
                locations.append(evidence)
            if field_path is not None:
                field_edges.append((field_path, evidence))
        payload = dict(source_version_ref=source, source_key=row["source_key"], evidence_refs=locations,
                       fields=row["fields"])
        target = self.add(kind, key, payload, primary=True)
        for field_path, evidence in field_edges:
            self.add("FieldEvidence", f"{key}:{field_path}:{evidence.id}",
                     dict(target_ref=target, field_path=field_path, evidence_ref=evidence))
        # Record the previously reviewed lineage and this projection, without synthesizing a new source check.
        checks = {"source_review": row["review_sha256"], "deterministic": row["deterministic_sha256"]}
        if len(set(checks.values())) != 2:
            raise ValueError("projected record needs distinct source and deterministic evidence")
        runs = [self.add("Run", f"{kind}:{proof}", dict(kind=kind, fingerprint=proof))
                for kind, proof in checks.items()]
        self.add("ReviewDecision", key, dict(target_ref=target, evidence_refs=locations, runs=runs,
                                             upstream_revision=row["upstream_revision"],
                                             authority_kind=row["authority_kind"],
                                             upstream_lineage=row["upstream_lineage"],
                                             projection_sha256=digest(self.members[target].payload)))


def decimal_text(value):
    if not isinstance(value, str) or not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", value):
        raise ValueError("observed quantities must use finite decimal text")
    return Decimal(value)


def validate_fields(channel, family, fields):
    if channel == "K3":
        if not all(isinstance(fields.get(name), str) and fields[name] for name in ("subject", "claim", "attribution")):
            raise ValueError("incomplete scoped claim")
        return
    role, quantity = fields["role"], fields["quantity"]
    if family == "A03":
        if role != "characterization" or quantity["raw_unit"] is not None:
            raise ValueError("A03 characterization ratio must preserve the unitless report")
        parts = quantity["raw_literal"].split("/")
        if len(parts) != 2 or any(decimal_text(part) < 0 for part in parts):
            raise ValueError("invalid reported ratio pair")
        return
    if role not in {"measured", "predicted"} or (role == "measured") != bool(fields.get("window")):
        raise ValueError("source measurement role and window disagree")
    decimal_text(quantity["value"])
    condition = fields["conditions"]
    units = {"T": "K", "P": "MPa", "H₂/CO₂": "-", "GHSV": "cm³ h⁻¹ gcat⁻¹"}
    if set(condition) != set(units):
        raise ValueError("complete source-specific conditions required")
    for name, unit in units.items():
        value, reported_unit = condition[name]
        decimal_text(value)
        if reported_unit != unit:
            raise ValueError("condition unit differs from the source")
    if quantity["raw_unit"] not in {"%", "gMeOH h⁻¹ gcat⁻¹"}:
        raise ValueError("unrecognized A01 reported unit")


def verify_locator(reader, family, locator):
    proof = reader.evidence(family, locator.block)
    fragments = [part for part in proof["fragments"] if part.get("physical_page") == locator.page]
    if not fragments:
        raise ValueError("evidence is not on the specified physical page")
    if locator.span is not None:
        start, end = locator.span
        text = proof["evidence"].get("original_text", proof["evidence"].get("text", ""))
        if (not 0 <= start < end <= len(text) or not any(
            part.get("charspan_basis") == "original_text" and part["charspan"][0] <= start < end <= part["charspan"][1]
            for part in fragments
        )):
            raise ValueError("evidence text span is outside the frozen page fragment")
    if locator.cell is not None and locator.bbox is None:
        if None in locator.cell or min(locator.cell) < 0:
            raise ValueError("table cell locator is incomplete")
        cell = reader.evidence(family, locator.block, cell=locator.cell)
        if locator.page not in {f.get("physical_page") for f in cell["fragments"]}:
            raise ValueError("evidence cell is not on the specified physical page")
    if locator.bbox is not None:
        x0, y0, x1, y1 = locator.bbox
        page = reader.context(family, page=locator.page)["pages"][0]
        if not 0 <= x0 < x1 <= page["width"] or not 0 <= y0 < y1 <= page["height"]:
            raise ValueError("evidence bounding box is outside the physical page")
        if not any(a - 0.01 <= x0 < x1 <= c + 0.01 and b - 0.01 <= y0 < y1 <= d + 0.01
                   for a, b, c, d in (part["bbox"] for part in fragments)):
            raise ValueError("native evidence box is outside the registered block")


def validate_closure(members):
    parsed = {ref: PAYLOADS[m.record_type].model_validate(m.payload) for ref, m in members.items()}
    for item in parsed.values():
        if any(ref not in parsed for ref in refs(item)):
            raise ValueError("dangling release reference")
    decisions = {}
    fields = defaultdict(set)
    for item in parsed.values():
        if isinstance(item, ReviewDecision):
            if item.target_ref in decisions or item.runs[0] == item.runs[1]:
                raise ValueError("ambiguous or non-independent quality decision")
            if {parsed[ref].kind for ref in item.runs} != {"source_review", "deterministic"}:
                raise ValueError("quality checks have incompatible roles")
            decisions[item.target_ref] = item
        elif isinstance(item, FieldEvidence):
            target = parsed[item.target_ref]
            if not isinstance(target, ResearchRecord) or item.evidence_ref not in target.evidence_refs:
                raise ValueError("field link uses unrelated evidence")
            value = target.model_dump(mode="json")
            for entry in item.field_path.split("/")[1:]:
                value = value[entry.replace("~1", "/").replace("~0", "~")]
            fields[item.target_ref].add(item.field_path)
    records = {ref for ref, item in parsed.items() if isinstance(item, ResearchRecord)}
    if decisions.keys() != records:
        raise ValueError("every current research record needs an exact reviewed revision")
    for ref in records:
        item = parsed[ref]
        if ref.record_type == "ReportedMeasure" and not {
            "/fields/quantity/raw_literal", "/fields/metric"
        } <= fields[ref]:
            raise ValueError("key reported fields lack evidence")
        if ref.record_type == "ScopedClaim" and "/fields/claim" not in fields[ref]:
            raise ValueError("scoped claim lacks a replayable evidence edge")
        if (item.evidence_refs != decisions[ref].evidence_refs
                or digest(members[ref].payload) != decisions[ref].projection_sha256):
            raise ValueError("quality decision uses different evidence")
        for evidence in item.evidence_refs:
            asset = parsed[parsed[evidence].asset_ref]
            if asset.source_version_ref != item.source_version_ref:
                raise ValueError("research record and evidence belong to different sources")


def assemble(root):
    from catalystkb.release_inputs import collect

    data = collect(root)
    projection = digest(data)
    if projection != APPROVED_PROJECTION:
        raise ValueError("research fields or upstream lineage differ from the approved local projection")
    state = Assembly(root)
    references = {f: state.add_source(f, source) for f, source in sorted(data["sources"].items())}
    for row in data["records"]:
        state.add_record(row, references, data["sources"])
    validate_closure(state.members)
    indexed = defaultdict(list)
    for member in state.members.values():
        indexed[FILES[member.record_type]].append(member)
    files = {path: b"".join(encoded(m.model_dump(mode="json")) for m in sorted(indexed[path], key=lambda m: (
        m.record_type, m.id, m.revision_id))) for path in set(FILES.values())}
    files[SCHEMA] = encoded({"manifest": Manifest.model_json_schema(), "member": Member.model_json_schema(),
                             "payloads": {k: m.model_json_schema() for k, m in PAYLOADS.items()}})
    files[VOCAB] = encoded({"version": "0.2-local", "units": "as_reported",
                            "quantity_matching": "exact identity, no conversion",
                            "purposes": [PURPOSE]})
    entries = [dict(path=path, **fingerprint(content)) for path, content in sorted(files.items())]
    public_inputs = {Path(name).name: value for name, value in data["inputs"].items()}
    if len(public_inputs) != len(data["inputs"]):
        raise ValueError("ambiguous release input labels")
    attributes = {"contract_version": VERSION, "scope": SCOPE, "purpose": PURPOSE, "approval": APPROVAL,
                  "snapshot_date": "2026-12-03", "inputs": public_inputs, "projection_sha256": projection,
                  "files": entries}
    manifest = Manifest.model_validate(attributes | {"release_id": identity("release", digest(attributes))})
    files["manifest.json"] = encoded(manifest.model_dump(mode="json"))
    return manifest, files, state.members


def compare_package(package, files):
    if package_files(package) != set(files):
        raise ValueError("unexpected or missing release members")
    for name, expected in files.items():
        if (package / name).read_bytes() != expected:
            raise ValueError(f"release member differs from trusted replay: {name}")


def build(root):
    manifest, files, _ = assemble(root)
    base = _owned(root / ".catalystkb/k5-01/releases", root / ".catalystkb")
    base.mkdir(parents=True, exist_ok=True)
    target = base / str(manifest.release_id)
    if target.exists() or is_link(target):
        compare_package(target, files)
        return {"release_id": str(manifest.release_id), "reused": True}
    with TemporaryDirectory(dir=base, prefix=".staging-") as tmp:
        stage = Path(tmp) / "package"
        for name, content in files.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as sink:
                sink.write(content)
        compare_package(stage, files)
        try:
            stage.rename(target)
        except OSError:
            if not target.exists():
                raise
            compare_package(target, files)
            return {"release_id": str(manifest.release_id), "reused": True}
    return {"release_id": str(manifest.release_id), "reused": False}


def replay(root, package):
    package = Path(package)
    package_files(package)
    stored = decode((package / "manifest.json").read_bytes())
    if stored.get("contract_version") == "0.1":
        members = validate_package(package)
        return {"release_id": stored["release_id"], "contract_version": "0.1", "members": len(members)}, None
    Manifest.model_validate(stored)
    manifest, expected, members = assemble(root)
    compare_package(package, expected)
    return {"release_id": str(manifest.release_id), "contract_version": VERSION, "members": len(members),
            "records": {kind: sum(ref.record_type == kind for ref in members)
                        for kind in ("ReportedMeasure", "ScopedClaim")}}, members


def query(root, package, channel, *, family=None, source_key=None, metric=None, role=None, subject=None,
          conditions=None):
    summary, members = replay(root, package)
    if members is None:
        raise ValueError("historical K0 packages are supported by the validation entry")
    kind = research_kind(channel)
    found = []
    for ref, member in members.items():
        if ref.record_type != kind:
            continue
        item = ResearchRecord.model_validate(member.payload)
        version = SourceVersion.model_validate(members[item.source_version_ref].payload)
        source = Source.model_validate(members[version.source_ref].payload)
        filter_values = ((family, source.family), (source_key, item.source_key),
                         (metric, item.fields.get("metric")), (role, item.fields.get("role")),
                         (subject, item.fields.get("subject")), (conditions, item.fields.get("conditions")))
        if all(wanted is None or wanted == value for wanted, value in filter_values):
            found.append(member.model_dump(mode="json"))
    found.sort(key=lambda record: record["payload"]["source_key"])
    return {"release_id": summary["release_id"], "count": len(found), "rows": found}


def resolve(root, package, evidence_id):
    summary, members = replay(root, package)
    if members is None:
        raise ValueError("historical K0 packages are supported by the validation entry")
    matches = [m for ref, m in members.items() if ref.record_type == "Evidence" and ref.id == evidence_id]
    if len(matches) != 1:
        raise ValueError("evidence is not in the scoped package")
    evidence = Evidence.model_validate(matches[0].payload)
    asset = Asset.model_validate(members[evidence.asset_ref].payload)
    source_version = SourceVersion.model_validate(members[asset.source_version_ref].payload)
    source = Source.model_validate(members[source_version.source_ref].payload)
    verify_locator(DocumentReader(root, asset.ir_run), source.family, evidence.locator)
    return {"release_id": summary["release_id"], "doi": source.doi, "asset_sha256": asset.sha256,
            "locator": evidence.locator.model_dump(mode="json", exclude_none=True)}
