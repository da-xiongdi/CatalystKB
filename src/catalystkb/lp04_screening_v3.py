"""Versioned LP-04 screening policy for the supplemental scientific criteria."""

from pathlib import Path
from typing import Literal

from catalystkb import lp04_evidence_review as evidence, lp04_location_review as location, screening
from catalystkb.offline import decode


VERSION = 'lp-screening-3.0'
PROTOCOL = Path('docs/literature_screening_protocol_v3.md')
PROMPT_PATH = Path('artifacts/LP/LP-04/protocol/screening_v3_prompt.txt')
PROMPT = PROMPT_PATH.read_bytes().decode('utf-8')
INCLUDE = 'SAME_PART_SUPPLEMENTAL_DIMENSIONS'
NEGATIVES = {
    'irrelevant': 'NOT_TARGET_REACTION',
    'methanol_not_reported': 'METHANOL_GENERATION_NOT_REPORTED',
    'co2_test_unlinked': 'CO2_METHANOL_TEST_NOT_LINKED',
    'homogeneous': 'HOMOGENEOUS_CATALYSIS',
    'liquid_phase': 'LIQUID_PHASE_REACTION',
    'photo': 'NON_THERMAL', 'electro': 'NON_THERMAL', 'hybrid': 'NON_THERMAL',
    'biological': 'NON_THERMAL', 'other': 'NON_THERMAL',
    'absent': 'NON_COPPER',
    'control_only': 'CU_CONTROL_ONLY',
    'not_reported': 'CU_COMPOSITION_NOT_REPORTED',
}


class StudyPart(location.StudyPart):
    reaction: location.Finding[Literal[
        'relevant', 'irrelevant', 'methanol_not_reported', 'co2_test_unlinked', 'uncertain'
    ]]
    mode: location.Finding[Literal[
        'thermal', 'thermal_with_light', 'assumed_thermal', 'homogeneous', 'liquid_phase', 'photo', 'electro',
        'hybrid', 'biological', 'other', 'uncertain', 'not_applicable'
    ]]
    copper: location.Finding[Literal['present', 'control_only', 'absent', 'not_reported', 'uncertain', 'not_applicable']]


class Response(location.Response):
    parts: tuple[StudyPart, ...]


def _judge_part(version, part):
    values = {axis: getattr(part, axis).value for axis in location.AXES}
    reasons = sorted({NEGATIVES[value] for value in values.values() if value in NEGATIVES})
    if reasons:
        status = 'exclude'
    elif values['reaction'] == 'relevant' and values['copper'] == 'present' and values['mode'] in {
        'thermal', 'thermal_with_light', 'assumed_thermal'
    }:
        if version.abstract_state != 'present' and not all(any(
            quote.field == 'Title' and evidence._find_support(version.fields.title, quote.quote)[1]
            for quote in getattr(part, axis).evidence
        ) for axis in location.AXES):
            status, reasons = 'uncertain', ['INSUFFICIENT_TITLE_EVIDENCE']
        else:
            status, reasons = 'include', [INCLUDE]
            if values['mode'] == 'assumed_thermal':
                reasons.append('THERMAL_MODE_DEFAULT')
    else:
        status = 'uncertain'
        reasons = [screening._UNCERTAINTY[axis] for axis, value in values.items()
                   if value in {'uncertain', 'not_applicable'}]

    k2 = part.k2.value
    if version.document_type == 'Review' or status != 'include':
        k2 = 'not_allowed'
    elif k2 == 'potential' and part.measured_data.value != 'present':
        k2 = 'no_apparent_value' if part.measured_data.value == 'absent' else 'uncertain'
        reasons.append('K2_MEASURED_DATA_REQUIRED')
    return {'part_id': part.part_id, 'status': status, 'reasons': reasons, 'k2': k2,
            'k3': part.k3.value if status == 'include' else 'not_allowed'}


def judge(version, raw):
    try:
        decode(raw)
    except RecursionError as exc:
        raise ValueError('screening response JSON is too deeply nested') from exc
    response = Response.model_validate_json(raw)
    if response.identity != version.identity:
        raise ValueError('response identity does not match the frozen version')
    if len({part.part_id for part in response.parts}) != len(response.parts):
        raise ValueError('study part IDs must be unique')
    if len(response.parts) > 1 and not response.mixed:
        raise ValueError('multiple study parts require the mixed flag')
    if response.mixed and response.scope_complete and len(response.parts) < 2:
        raise ValueError('a complete mixed scope requires multiple study parts')
    warnings, locations, matches = evidence._review(version, response)
    parts = [_judge_part(version, part) for part in response.parts]
    if any(part['status'] == 'include' for part in parts):
        status, reasons = 'include', [INCLUDE]
    elif (version.abstract_state == 'present' and response.scope_complete and parts
          and all(part['status'] == 'exclude' for part in parts)):
        status = 'exclude'
        reasons = sorted({reason for part in parts for reason in part['reasons']})
    else:
        status = 'uncertain'
        reasons = sorted({reason for part in parts if part['status'] == 'uncertain' for reason in part['reasons']})
        if version.abstract_state != 'present':
            reasons.append('INSUFFICIENT_ABSTRACT')
        if not parts or not response.scope_complete:
            reasons.append('SCOPE_UNCONFIRMED')
    return {'status': status, 'reasons': reasons, 'parts': parts, 'response': response.model_dump(mode='json'),
            'suggestion_overridden': status != response.suggested_status, 'evidence_review': warnings,
            'location_review': locations, 'citation_matches': matches}
