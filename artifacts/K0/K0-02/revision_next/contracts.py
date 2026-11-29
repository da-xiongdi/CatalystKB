"""K0 synthetic subset, version 0.1-draft; not a production release validator."""
from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator

class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

class Ref(Model):
    record_type: str
    id: UUID
    revision_id: UUID

def typed(ref, kind):
    if ref.record_type != kind:
        raise ValueError(f'expected {kind} reference')
    return ref

class Quantity(Model):
    raw_literal: str = Field(min_length=1)
    raw_unit: str | None = None
    value_kind: Literal['exact', 'approx', 'range', 'lt', 'le', 'gt', 'ge', 'below_detection', 'missing']
    normalization_status: Literal['normalized', 'as_reported', 'incompatible_basis', 'insufficient_context', 'unknown_unit']
    value: Decimal | None = None
    lower: Decimal | None = None
    upper: Decimal | None = None
    missing_reason: Literal['not_reported', 'unparseable', 'identity_unresolved', 'not_applicable', 'not_measured', 'withheld', 'unknown'] | None = None
    basis: str | None = None

    @model_validator(mode='after')
    def check(self):
        if self.value_kind == 'missing':
            if self.missing_reason is None or any((v is not None for v in (self.value, self.lower, self.upper))):
                raise ValueError('missing reason and no numeric values required')
        elif self.value_kind == 'range':
            if self.lower is None or self.upper is None or self.lower > self.upper or (self.value is not None):
                raise ValueError('ordered range required')
        elif self.value_kind == 'below_detection':
            if self.value is None and self.missing_reason is None:
                raise ValueError('limit or reason required')
        elif self.value is None:
            raise ValueError('numeric value required')
        return self

class Fragment(Model):
    physical_page: int = Field(ge=1)
    anchor_type: Literal['text', 'table', 'figure', 'non_pdf']
    locator: str = Field(min_length=1)

class IREvidence(Model):
    evidence_id: UUID
    asset_ref: Ref
    asset_sha256: str = Field(pattern='^[0-9a-f]{64}$')
    locator_version: str
    fragments: tuple[Fragment, ...] = Field(min_length=1)

    @model_validator(mode='after')
    def check(self):
        typed(self.asset_ref, 'Asset')
        return self

class IR(Model):
    ir_version: Literal['0.1'] = '0.1'
    source_version_ref: Ref
    evidence: tuple[IREvidence, ...] = Field(min_length=1)

    @model_validator(mode='after')
    def check(self):
        typed(self.source_version_ref, 'SourceVersion')
        if len({e.evidence_id for e in self.evidence}) != len(self.evidence):
            raise ValueError('duplicate evidence')
        return self

class ExperimentCandidate(Model):
    point_ref: Ref
    metric: str
    quantity: Quantity

    @model_validator(mode='after')
    def check(self):
        typed(self.point_ref, 'ConditionPoint')
        return self

class KnowledgeCandidate(Model):
    predicate: str = Field(min_length=1)
    condition_status: Literal['explicit', 'descriptive', 'unknown', 'not_applicable']
    condition_context: str | None
    stance: Literal['support', 'oppose', 'qualify', 'uncertain']

    @model_validator(mode='after')
    def check(self):
        if self.condition_status == 'explicit' and (not self.condition_context):
            raise ValueError('explicit condition needs context')
        return self

def condition_matches(status: str, context: str | None, requested: str) -> bool:
    return status == 'explicit' and bool(context) and (context == requested)

class Candidate(Model):
    channel: Literal['experiment', 'knowledge']
    source_version_ref: Ref
    evidence_ids: tuple[UUID, ...] = Field(min_length=1)
    payload: ExperimentCandidate | KnowledgeCandidate
    status: Literal['candidate'] = 'candidate'

    @model_validator(mode='after')
    def check(self):
        typed(self.source_version_ref, 'SourceVersion')
        if (self.channel == 'experiment') != isinstance(self.payload, ExperimentCandidate):
            raise ValueError('channel mismatch')
        return self

def validate_candidate(ir: IR, candidate: Candidate):
    if candidate.source_version_ref != ir.source_version_ref or not set(candidate.evidence_ids) <= {e.evidence_id for e in ir.evidence}:
        raise ValueError('candidate evidence absent from IR')

class SourceVersion(Model):
    source_ref: Ref
    available_date: str | None

    @model_validator(mode='after')
    def check(self):
        typed(self.source_ref, 'Source')
        return self

class Source(Model):
    family: str

class Asset(Model):
    source_version_ref: Ref
    sha256: str = Field(pattern='^[0-9a-f]{64}$')
    page_count: int = Field(ge=1)
    provenance: Literal['synthetic_fixture']
    access_mode: Literal['authorized_resolver']
    metadata_authorized: bool
    reachable: bool

    @model_validator(mode='after')
    def check(self):
        typed(self.source_version_ref, 'SourceVersion')
        return self

class Evidence(Model):
    locator_version: str
    asset_ref: Ref
    asset_sha256: str = Field(pattern='^[0-9a-f]{64}$')
    fragments: tuple[Fragment, ...] = Field(min_length=1)

    @model_validator(mode='after')
    def check(self):
        typed(self.asset_ref, 'Asset')
        return self

class Sample(Model):
    source_version_ref: Ref
    evidence_ref: Ref
    source_name: str = Field(min_length=1)
    source_anchor: str = Field(min_length=1)
    formulation: str
    batch: str | None
    batch_missing_reason: str | None = None

    @model_validator(mode='after')
    def check(self):
        typed(self.source_version_ref, 'SourceVersion')
        typed(self.evidence_ref, 'Evidence')
        if self.batch is None and (not self.batch_missing_reason):
            raise ValueError('unknown batch needs reason')
        return self

class SampleState(Model):
    sample_ref: Ref
    state: str

    @model_validator(mode='after')
    def check(self):
        typed(self.sample_ref, 'Sample')
        return self

class ReactionTest(Model):
    sample_state_ref: Ref

    @model_validator(mode='after')
    def check(self):
        typed(self.sample_state_ref, 'SampleState')
        return self

class Availability(Model):
    stage: Literal['design_time', 'post_synthesis', 'in_reaction', 'post_reaction', 'unknown']
    value_origin: Literal['planned', 'reported', 'measured', 'derived']
    evidence_ref: Ref

    @model_validator(mode='after')
    def check(self):
        typed(self.evidence_ref, 'Evidence')
        return self

class ConditionPoint(Model):
    reaction_test_ref: Ref
    planned_temperature: Quantity
    temperature: Quantity
    field_availability: dict[Literal['/planned_temperature', '/temperature'], Availability]

    @model_validator(mode='after')
    def check(self):
        typed(self.reaction_test_ref, 'ReactionTest')
        return self

class MetricDefinition(Model):
    name: str
    denominator: str | None
    definition: str

class Observation(Model):
    point_ref: Ref
    metric_ref: Ref
    quantity: Quantity
    window: str
    denominator: str | None
    acquisition: Literal['reported', 'derived']
    stage: Literal['design_time', 'post_synthesis', 'in_reaction', 'post_reaction', 'unknown']
    evidence_ref: Ref

    @model_validator(mode='after')
    def check(self):
        typed(self.point_ref, 'ConditionPoint')
        typed(self.metric_ref, 'MetricDefinition')
        typed(self.evidence_ref, 'Evidence')
        return self

class Claim(Model):
    source_version_ref: Ref
    condition_status: Literal['explicit', 'descriptive', 'unknown', 'not_applicable']
    condition_context: str | None
    assertion_type: Literal['observation', 'interpretation', 'hypothesis', 'reported_by_others']
    evidence_ref: Ref

    @model_validator(mode='after')
    def check(self):
        typed(self.source_version_ref, 'SourceVersion')
        typed(self.evidence_ref, 'Evidence')
        if self.condition_status == 'explicit' and (not self.condition_context):
            raise ValueError('explicit condition needs context')
        return self

class ClaimEvidence(Model):
    claim_ref: Ref
    evidence_ref: Ref
    stance: Literal['support', 'oppose', 'qualify', 'uncertain']

    @model_validator(mode='after')
    def check(self):
        typed(self.claim_ref, 'Claim')
        typed(self.evidence_ref, 'Evidence')
        return self

class FieldEvidence(Model):
    target_ref: Ref
    field_path: str
    evidence_ref: Ref

    @model_validator(mode='after')
    def check(self):
        typed(self.evidence_ref, 'Evidence')
        return self

class DerivationInput(Model):
    input_ref: Ref
    field_path: Literal['/quantity/value', '/planned_temperature', '/temperature']
    role: str = Field(min_length=1)

    @model_validator(mode='after')
    def check(self):
        if self.input_ref.record_type not in ('Observation', 'ConditionPoint'):
            raise ValueError('unsupported input')
        if (self.input_ref.record_type == 'Observation') != (self.field_path == '/quantity/value'):
            raise ValueError('input path mismatch')
        return self

class Derivation(Model):
    output_ref: Ref
    inputs: tuple[DerivationInput, ...] = Field(min_length=1)
    formula_id: str

    @model_validator(mode='after')
    def check(self):
        typed(self.output_ref, 'Observation')
        return self

class SourceDependency(Model):
    target_ref: Ref
    source_version_ref: Ref

    @model_validator(mode='after')
    def check(self):
        typed(self.source_version_ref, 'SourceVersion')
        return self
PAYLOADS = {c.__name__: c for c in (Source, SourceVersion, Asset, Evidence, Sample, SampleState, ReactionTest, ConditionPoint, MetricDefinition, Observation, Claim, ClaimEvidence, FieldEvidence, Derivation, SourceDependency)}

class Member(Model):
    record_type: str
    id: UUID
    revision_id: UUID
    member_role: Literal['current', 'dependency_only']
    payload: dict

    @model_validator(mode='after')
    def check(self):
        if self.record_type not in PAYLOADS:
            raise ValueError('unsupported record type')
        PAYLOADS[self.record_type].model_validate(self.payload)
        return self

    def ref(self):
        return (self.record_type, self.id, self.revision_id)

    def parsed(self):
        return PAYLOADS[self.record_type].model_validate(self.payload)

class FileEntry(Model):
    path: str
    sha256: str = Field(pattern='^[0-9a-f]{64}$')
    bytes: int = Field(ge=0)
    lines: int = Field(ge=0)

class Manifest(Model):
    release_id: UUID
    purpose: Literal['synthetic_only']
    scope: Literal['synthetic_only']
    generated_at: Literal['2026-11-29']
    contract_version: Literal['0.1']
    vocabulary_version: str
    files: tuple[FileEntry, ...]

def refs(value):
    if isinstance(value, Ref):
        yield value
    elif isinstance(value, BaseModel):
        for name in type(value).model_fields:
            yield from refs(getattr(value, name))
    elif isinstance(value, dict):
        for item in value.values():
            yield from refs(item)
    elif isinstance(value, (list, tuple)):
        for x in value:
            yield from refs(x)

def validate_closure(members: list[Member]):
    index = {m.ref(): m for m in members}
    if len(index) != len(members):
        raise ValueError('duplicate revision')
    current = [(m.record_type, m.id) for m in members if m.member_role == 'current']
    if len(current) != len(set(current)):
        raise ValueError('multiple current revisions')
    for m in members:
        for ref in refs(m.parsed()):
            if (ref.record_type, ref.id, ref.revision_id) not in index:
                raise ValueError('missing dependency revision')
        if m.record_type == 'Evidence':
            e = m.parsed()
            a = index[e.asset_ref.record_type, e.asset_ref.id, e.asset_ref.revision_id].parsed()
            if a.sha256 != e.asset_sha256:
                raise ValueError('asset hash mismatch')
            if any((fragment.physical_page > a.page_count for fragment in e.fragments)):
                raise ValueError('page out of bounds')
            if not a.metadata_authorized or not a.reachable:
                raise ValueError('evidence inaccessible')
    for m in members:
        p = m.parsed()
        if m.record_type == 'Observation':
            metric = index[key(p.metric_ref)].parsed()
            if metric.denominator != p.denominator:
                raise ValueError('metric denominator mismatch')
        if m.record_type == 'FieldEvidence':
            target = index[key(p.target_ref)].parsed().model_dump(mode='json')
            if not p.field_path.startswith('/') or p.field_path[1:] not in target:
                raise ValueError('unsupported field pointer')
        if m.record_type == 'Sample':
            ev = index[key(p.evidence_ref)].parsed()
            asset = index[key(ev.asset_ref)].parsed()
            if asset.source_version_ref != p.source_version_ref:
                raise ValueError('sample evidence owner mismatch')
        if m.record_type == 'Claim':
            ev = index[key(p.evidence_ref)].parsed()
            asset = index[key(ev.asset_ref)].parsed()
            if asset.source_version_ref != p.source_version_ref:
                raise ValueError('claim evidence owner mismatch')
    derivations = {}
    for member in members:
        if member.record_type == 'Derivation':
            derivation = member.parsed()
            output_key = key(derivation.output_ref)
            if output_key in derivations:
                raise ValueError('multiple derivations for output')
            derivations[output_key] = derivation
    for member in members:
        if member.record_type == 'Observation':
            observation = member.parsed()
            edges = [x.parsed() for x in members if x.record_type == 'FieldEvidence']
            if not any((key(edge.target_ref) == member.ref() and edge.field_path == '/quantity' for edge in edges)):
                raise ValueError('observation lacks quantity evidence')
            if observation.acquisition == 'derived':
                if member.ref() not in derivations:
                    raise ValueError('missing derivation')
                validate_derivation(index, observation, derivations[member.ref()])
            elif member.ref() in derivations:
                raise ValueError('reported observation has derivation')
        if member.record_type == 'ConditionPoint':
            edges = [x.parsed() for x in members if x.record_type == 'FieldEvidence']
            for path in member.parsed().field_availability:
                if not any((key(edge.target_ref) == member.ref() and edge.field_path == path for edge in edges)):
                    raise ValueError('condition field lacks evidence')
        if member.record_type == 'Claim':
            if member.parsed().assertion_type == 'reported_by_others':
                dependencies = [x.parsed() for x in members if x.record_type == 'SourceDependency']
                if not any(key(dep.target_ref) == member.ref() and dep.source_version_ref != member.parsed().source_version_ref for dep in dependencies):
                    raise ValueError('reported claim lacks original source')
            edges = [x.parsed() for x in members if x.record_type == 'ClaimEvidence']
            if not any((key(edge.claim_ref) == member.ref() for edge in edges)):
                raise ValueError('claim lacks evidence edge')
    return index

def validate_derivation(index, output, derivation):
    if derivation.formula_id == 'carbon_yield_percent_v1':
        if len(derivation.inputs) != 2:
            raise ValueError('yield needs two inputs')
        if any((entry.input_ref.record_type != 'Observation' or entry.field_path != '/quantity/value' for entry in derivation.inputs)):
            raise ValueError('yield requires observation quantities')
        inputs = {entry.role: index[key(entry.input_ref)].parsed() for entry in derivation.inputs}
        if set(inputs) != {'conversion', 'selectivity'}:
            raise ValueError('yield input roles')
        if len({key(entry.input_ref) for entry in derivation.inputs}) != 2:
            raise ValueError('yield inputs must be distinct')
        a, b = (inputs['conversion'], inputs['selectivity'])
        if (index[key(a.metric_ref)].parsed().name != 'conversion'
                or index[key(b.metric_ref)].parsed().name != 'selectivity'
                or index[key(output.metric_ref)].parsed().name != 'yield'):
            raise ValueError('metric does not match formula role')
        if any((x.point_ref != output.point_ref or x.window != output.window or x.denominator != 'carbon' for x in (a, b))) or output.denominator != 'carbon':
            raise ValueError('incompatible point, window or denominator')
        if any((x.quantity.value is None or x.quantity.raw_unit != '%' for x in (a, b, output))):
            raise ValueError('yield requires percent values')
        if any(x.quantity.value_kind != 'exact' or x.quantity.normalization_status != 'as_reported'
               or not Decimal(0) <= x.quantity.value <= Decimal(100) for x in (a, b, output)):
            raise ValueError('yield requires exact as-reported percentages from 0 to 100')
        if output.quantity.value != a.quantity.value * b.quantity.value / Decimal(100):
            raise ValueError('yield value mismatch')
    elif derivation.formula_id == 'synthetic_identity_v1':
        if len(derivation.inputs) != 1:
            raise ValueError('identity needs one input')
        entry = derivation.inputs[0]
        if entry.input_ref.record_type != 'ConditionPoint' or entry.field_path != '/planned_temperature':
            raise ValueError('identity requires planned temperature')
        point = index[key(entry.input_ref)].parsed()
        if entry.role != 'input' or any(q.raw_unit != 'K' or q.value_kind != 'exact' or q.normalization_status != 'as_reported' for q in (point.planned_temperature, output.quantity)):
            raise ValueError('identity requires exact as-reported Kelvin and input role')
        if output.point_ref != entry.input_ref or output.quantity.value != point.planned_temperature.value:
            raise ValueError('identity value mismatch')
    else:
        raise ValueError('unsupported formula')

def key(ref):
    return (ref.record_type, ref.id, ref.revision_id)

def design_eligible(members: list[Member], observation: Ref, allowed_sources: set[UUID], cutoff: str):
    """Conservative synthetic gate; dates are ISO calendar dates, not partial dates."""
    from datetime import date
    deadline = date.fromisoformat(cutoff)
    index = validate_closure(members)
    derivations = {}
    for m in members:
        if m.record_type == 'Derivation':
            d = m.parsed()
            k = key(d.output_ref)
            if k in derivations:
                raise ValueError('ambiguous derivation')
            derivations[k] = d
    dependencies = {}
    for m in members:
        if m.record_type == 'SourceDependency':
            d = m.parsed()
            dependencies.setdefault(key(d.target_ref), []).append(d.source_version_ref)
    visiting = set()
    source_visiting = set()

    def source(ref):
        k = key(ref)
        if k in source_visiting:
            raise ValueError('source cycle')
        source_visiting.add(k)
        s = index[k].parsed()
        try:
            available = date.fromisoformat(s.available_date)
        except (ValueError, TypeError):
            raise ValueError('unknown source date')
        if ref.id not in allowed_sources or available > deadline:
            raise ValueError('source outside scope or cutoff')
        for dep in dependencies.get(k, []):
            source(dep)
        source_visiting.remove(k)

    def visit(k):
        if k in visiting:
            raise ValueError('derivation cycle')
        visiting.add(k)
        o = index[k].parsed()
        if o.stage != 'design_time':
            raise ValueError('late or unknown availability')
        if o.metric_ref and index[key(o.metric_ref)].parsed().name == 'sty' and (not o.denominator):
            raise ValueError('STY denominator unknown')
        evidence = index[key(o.evidence_ref)].parsed()
        asset = index[key(evidence.asset_ref)].parsed()
        source(asset.source_version_ref)
        for dep in dependencies.get(key(o.evidence_ref), []):
            source(dep)
        for dep in dependencies.get(k, []):
            source(dep)
        if o.acquisition == 'derived':
            if k not in derivations:
                raise ValueError('missing derivation')
            for entry in derivations[k].inputs:
                child = index[key(entry.input_ref)].parsed()
                if entry.input_ref.record_type == 'Observation':
                    if child.quantity.value is None or child.window != o.window:
                        raise ValueError('invalid input quantity or window')
                    visit(key(entry.input_ref))
                else:
                    availability = child.field_availability.get(entry.field_path)
                    if availability is None or availability.stage != 'design_time':
                        raise ValueError('unknown or late field')
                    evidence = index[key(availability.evidence_ref)].parsed()
                    source(index[key(evidence.asset_ref)].parsed().source_version_ref)
                    for dep in dependencies.get(key(entry.input_ref), []):
                        source(dep)
        visiting.remove(k)
    typed(observation, 'Observation')
    visit(key(observation))
    return True

def claim_sources_allowed(members: list[Member], claim_ref: Ref, allowed_sources: set[UUID], cutoff: str):
    """Check claim, direct and edge evidence, assets and recursive dependencies."""
    from datetime import date
    index = validate_closure(members)
    typed(claim_ref, 'Claim')
    deadline = date.fromisoformat(cutoff)
    dependencies = {}
    for member in members:
        if member.record_type == 'SourceDependency':
            dependency = member.parsed()
            dependencies.setdefault(key(dependency.target_ref), []).append((member.ref(), dependency.source_version_ref))
    active = set()
    def check_target(target):
        if target in active:
            raise ValueError('source dependency cycle')
        active.add(target)
        for dependency_key, upstream in dependencies.get(target, []):
            check_target(dependency_key)
            check_source(upstream)
        active.remove(target)
    def check_source(reference):
        k = key(reference)
        version = index[k].parsed()
        try:
            published = date.fromisoformat(version.available_date)
        except (ValueError, TypeError):
            raise ValueError('unknown source date')
        if reference.id not in allowed_sources or published > deadline:
            raise ValueError('source outside scope or cutoff')
        check_target(k)
    def check_evidence(reference):
        check_target(key(reference))
        evidence = index[key(reference)].parsed()
        check_target(key(evidence.asset_ref))
        asset = index[key(evidence.asset_ref)].parsed()
        check_source(asset.source_version_ref)
    claim = index[key(claim_ref)].parsed()
    check_target(key(claim_ref))
    check_source(claim.source_version_ref)
    check_evidence(claim.evidence_ref)
    for member in members:
        if member.record_type == 'ClaimEvidence':
            edge = member.parsed()
            if edge.claim_ref == claim_ref:
                check_target(member.ref())
                check_evidence(edge.evidence_ref)
    return True
MEMBER_FILES = {'Source': 'sources.jsonl', 'SourceVersion': 'sources.jsonl', 'Asset': 'assets.jsonl', 'Sample': 'materials.jsonl', 'SampleState': 'materials.jsonl', 'ReactionTest': 'experiments.jsonl', 'ConditionPoint': 'experiments.jsonl', 'MetricDefinition': 'metrics.jsonl', 'Observation': 'observations.jsonl', 'Derivation': 'observations.jsonl', 'Claim': 'claims.jsonl', 'ClaimEvidence': 'claims.jsonl', 'Evidence': 'evidence.jsonl', 'FieldEvidence': 'evidence.jsonl', 'SourceDependency': 'provenance.jsonl'}
