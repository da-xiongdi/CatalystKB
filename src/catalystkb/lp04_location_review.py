"""LP-04 response contract with advisory evidence locations."""

import re
from typing import Literal

from pydantic import model_validator

from catalystkb import screening
from catalystkb.offline import decode

VERSION = 'lp04-location-review-1.0'
AXES = ('reaction', 'mode', 'copper')
FINDINGS = (*AXES, 'measured_data', 'k2', 'k3')
INCLUDE_REASON = 'SAME_PART_THREE_DIMENSIONS'

_START = screening.PROMPT_V2.index('Each evidence item repeats')
_END = screening.PROMPT_V2.index('Set mixed for multiple parts.')
PROMPT = screening.PROMPT_V2[:_START] + """For each citation, give an exact quote from Title or Abstract and name the field.
Add a short location hint, such as 'sentence 2', 'sentences 2–3' or 'line 4'.
Use null when a location hint is unavailable. Do not count characters. Scope
quotes can help locate a study part. They need not enclose every finding quote.
Read the context to ensure that the quote supports the finding for the same
study part. Mark unsupported findings uncertain with a missing_reason. Explicit
findings, including measured_data absent, need evidence. Missing or placeholder
abstracts are unavailable as evidence.

""" + screening.PROMPT_V2[_END:]


class Citation(screening.ScreeningModel):
    field: screening.CiteField
    quote: screening.Label
    location: str | None

    @model_validator(mode='before')
    @classmethod
    def allow_missing_location(cls, value):
        # Keep a nullable key in the strict CLI schema and accept omission on replay.
        if isinstance(value, dict) and 'location' not in value:
            return dict(value, location=None)
        return value


class Finding[T](screening.ScreeningModel):
    value: T
    evidence: tuple[Citation, ...]
    missing_reason: screening.Label | None


class StudyPart(screening.StudyPartV2):
    scope: tuple[Citation, ...]
    reaction: Finding[Literal['relevant', 'irrelevant', 'uncertain']]
    mode: Finding[Literal['thermal', 'electro', 'photo', 'hybrid', 'biological', 'other', 'uncertain', 'not_applicable']]
    copper: Finding[Literal['primary', 'co_primary', 'promoter', 'absent', 'uncertain', 'not_applicable']]
    measured_data: Finding[Literal['present', 'absent', 'uncertain']]
    k2: Finding[screening.Value]
    k3: Finding[screening.Value]


class Response(screening.ScreeningResponseV2):
    parts: tuple[StudyPart, ...]


def _matches(fields, quote):
    for field, source in fields.items():
        start = source.find(quote)
        while start >= 0:
            yield field, start, start + len(quote)
            start = source.find(quote, start + 1)


def _location_warning(location, fields, positions):
    if not location or not location.strip():
        return None
    hint = re.fullmatch(r'(lines?|sentences?)\s+(\d{1,6})(?:\s*[-–—]\s*(\d{1,6}))?', location.strip(), re.I)
    if not hint:
        return 'location_hint_unchecked'
    unit, first, last = hint.groups()
    first, last = int(first), int(last or first)
    separator = r'\r\n|[\r\n]' if unit.lower().startswith('line') else r'(?<=[.!?。！？])\s+|(?<=[。！？])(?=\S)'
    for field, start, end in positions:
        breaks = [match.end() for match in re.finditer(separator, fields[field])]
        quote_first = 1 + sum(boundary <= start for boundary in breaks)
        quote_last = 1 + sum(boundary < end for boundary in breaks)
        if 1 <= first <= quote_first <= quote_last <= last <= len(breaks) + 1:
            return None
    return 'location_hint_mismatch'


def _evidence_review(version, response):
    fields = {'Title': version.fields.title}
    if version.abstract_state == 'present':
        fields['Abstract'] = version.fields.abstract
    review = []
    for part in response.parts:
        anchors = []
        citations = {'scope': part.scope}
        for name in FINDINGS:
            finding = getattr(part, name)
            if not finding.evidence:
                if finding.value not in ('uncertain', 'not_applicable', 'not_allowed'):
                    raise ValueError(f'{name} has an unsupported strong finding')
                if finding.missing_reason is None:
                    raise ValueError(f'{name} requires evidence or a missing reason')
            citations[name] = finding.evidence
        for name, items in citations.items():
            for index, citation in enumerate(items, 1):
                matches = list(_matches(fields, citation.quote))
                declared = [match for match in matches if match[0] == citation.field]
                codes = []
                if not matches:
                    if name != 'scope':
                        raise ValueError(f'{name} quote not found in the frozen title or abstract')
                    codes.append('scope_quote_not_found')
                else:
                    if not declared:
                        codes.append('source_field_mismatch')
                    positions = declared or matches
                    warning = _location_warning(citation.location, fields, positions)
                    if warning:
                        codes.append(warning)
                    if len(positions) > 1:
                        codes.append('quote_location_ambiguous')
                    elif name == 'scope':
                        anchors.extend(positions)
                    elif anchors and not any(
                        field == a_field and a_start <= start and end <= a_end
                        for field, start, end in positions for a_field, a_start, a_end in anchors
                    ):
                        codes.append('outside_scope_hint')
                if codes:
                    review.append({'part_id': part.part_id, 'finding': name, 'citation': index, 'codes': codes})
    return review


def judge(version, raw):
    """Keep location concerns alongside the disposition and exact source quotes."""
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
    review = _evidence_review(version, response)
    parts = [screening._judge_part(part, version.document_type, AXES, INCLUDE_REASON) for part in response.parts]
    if any(part['status'] == 'include' for part in parts):
        status, reasons = 'include', [INCLUDE_REASON]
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
            'suggestion_overridden': status != response.suggested_status, 'location_review': review}
