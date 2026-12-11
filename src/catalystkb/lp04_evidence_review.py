"""LP-04 evidence matching with review flags for unresolved support."""

import re

from catalystkb import lp04_location_review as location, screening
from catalystkb.offline import decode

VERSION = 'lp04-evidence-review-1.0'
Response = location.Response

_START = location.PROMPT.index('For each citation,')
_END = location.PROMPT.index('Set mixed for multiple parts.')
PROMPT = location.PROMPT[:_START] + """Use the evidence field to point to the relevant Title or Abstract text. A
short excerpt is enough. For separate source phrases, use separate evidence
items or use an ellipsis between phrases within the same field, in source order.
If a brief paraphrase is clearer, prefix it with 'Paraphrase:' so that it is
reviewed as an interpretation. Read the context to judge whether the evidence
applies to the same study part and supports the finding. Mark a finding
uncertain with a missing reason when the source does not support a conclusion.
Location and scope anchors are optional aids. Use a line or sentence range or
null for the location. Missing or placeholder abstracts are unavailable.

""" + location.PROMPT[_END:]


def _space_pattern(text):
    return re.compile(r'\s+'.join(re.escape(word) for word in text.split()))


def _matches(pattern, source, end=None):
    end = len(source) if end is None else end
    match = pattern.search(source, 0, end)
    while match is not None:
        yield match
        match = pattern.search(source, match.start() + 1, end)


def _latest_fragments(source, patterns):
    spans = []
    end = len(source)
    for pattern in reversed(patterns):
        candidates = list(_matches(pattern, source, end))
        if not candidates:
            return []
        spans.append(candidates[-1].span())
        end = spans[-1][0]
    return spans[::-1]


def _find_support(source, quote):
    exact = [(start, end) for _, start, end in location._matches({None: source}, quote)]
    if exact:
        return 'exact', exact
    normalized = [match.span() for match in _matches(_space_pattern(quote), source)]
    if normalized:
        return 'whitespace', normalized
    fragments = [piece.strip() for piece in re.split(r'\.{3,}|…+', quote) if piece.strip()]
    if len(fragments) < 2:
        return None, []
    first, *rest = [_space_pattern(piece) for piece in fragments]
    latest = _latest_fragments(source, rest)
    spans = []
    for opening in _matches(first, source):
        if not latest or opening.end() > latest[0][0]:
            continue
        end = opening.end()
        earliest = []
        for pattern in rest:
            following = pattern.search(source, end)
            earliest.append(following.span())
            end = following.end()
        spans.append((opening.start(), end))
        if earliest != latest:
            # Two valid fragment sequences can have the same outer endpoints.
            spans.append((opening.start(), latest[-1][1]))
    return 'segments', spans


def _review(version, response):
    fields = {'Title': version.fields.title}
    if version.abstract_state == 'present':
        fields['Abstract'] = version.fields.abstract
    evidence_review, location_review, citation_matches = [], [], []
    for part in response.parts:
        anchors = []
        citations = {'scope': part.scope}
        for name in location.FINDINGS:
            finding = getattr(part, name)
            citations[name] = finding.evidence
            if not finding.evidence and finding.value not in ('uncertain', 'not_applicable', 'not_allowed'):
                evidence_review.append({'part_id': part.part_id, 'finding': name, 'code': 'missing_support'})
        for name, items in citations.items():
            for index, citation in enumerate(items, 1):
                item = {'part_id': part.part_id, 'finding': name, 'citation': index}
                if citation.quote.lstrip().casefold().startswith('paraphrase:'):
                    evidence_review.append(dict(item, code='paraphrase'))
                    continue
                matches = {}
                for field, source in fields.items():
                    method, spans = _find_support(source, citation.quote)
                    if spans:
                        matches[field] = (method, spans)
                if not matches:
                    target = location_review if name == 'scope' else evidence_review
                    entry = dict(item, codes=['scope_quote_not_found']) if name == 'scope' else dict(item, code='source_text_unmatched')
                    target.append(entry)
                    continue
                terms = {citation.field: matches[citation.field]} if citation.field in matches else matches
                positions = [(field, start, end) for field, (_, spans) in terms.items() for start, end in spans]
                codes = [] if citation.field in matches else ['source_field_mismatch']
                warning = location._location_warning(citation.location, fields, positions)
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
                    location_review.append(dict(item, codes=codes))
                for field, (method, _) in terms.items():
                    if method != 'exact':
                        citation_matches.append(dict(item, field=field, method=method))
    return evidence_review, location_review, citation_matches


def judge(version, raw):
    """Apply the V2 disposition rules and keep evidence issues for review."""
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
    evidence_review, location_review, citation_matches = _review(version, response)
    parts = [screening._judge_part(part, version.document_type, location.AXES, location.INCLUDE_REASON)
             for part in response.parts]
    if any(part['status'] == 'include' for part in parts):
        status, reasons = 'include', [location.INCLUDE_REASON]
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
            'suggestion_overridden': status != response.suggested_status, 'evidence_review': evidence_review,
            'location_review': location_review, 'citation_matches': citation_matches}
