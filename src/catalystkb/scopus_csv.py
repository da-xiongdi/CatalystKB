"""Parse and classify a fingerprinted Scopus export under lp-intake-1.0."""

from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

PROTOCOL = "lp-intake-1.0"
_WRAPPER = re.compile(r"^(?:doi:|https?://(?:dx\.)?doi\.org/)", re.IGNORECASE)
_DOI_SHAPE = re.compile(r"10\.\d{4,9}/\S+")
_REQUIRED = {"DOI", "Document Type", "Title", "Abstract", "Year"}


@dataclass(frozen=True)
class ScopusRow:
    number: int
    values: dict[str, str]
    doi: str | None
    document_type: str
    disposition: Literal["NO_DOI", "DOCUMENT_TYPE_OUT_OF_SCOPE", "ELIGIBLE"]
    standard_doi: bool | None


@dataclass(frozen=True)
class ScopusBatch:
    sha256: str
    byte_count: int
    utf8_bom: bool
    columns: tuple[str, ...]
    rows: tuple[ScopusRow, ...]


def normalize_doi(value: str) -> str | None:
    """Remove recognized wrappers only; retain all suffix punctuation."""
    normalized = value.strip()
    while match := _WRAPPER.match(normalized):
        normalized = normalized[match.end():].strip()
    return normalized.lower() or None


def read_scopus(path: Path, *, expected_sha256: str) -> ScopusBatch:
    """Verify the raw bytes before decoding and parsing logical CSV rows."""
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256) or digest != expected_sha256.lower():
        raise ValueError("Scopus input SHA-256 mismatch or invalid expected SHA-256")

    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    try:
        header = next(reader)
    except StopIteration as exc:
        raise ValueError("missing CSV header") from exc
    if not _REQUIRED <= set(header) or len(set(header)) != len(header):
        raise ValueError("missing required or duplicate CSV headers")

    rows = []
    for number, fields in enumerate(reader, 1):
        if len(fields) != len(header):
            raise ValueError(f"wrong column count at logical data row {number}")
        values = dict(zip(header, fields))
        doi = normalize_doi(values["DOI"])
        document_type = values["Document Type"].strip()
        disposition = ("NO_DOI" if doi is None else
                       "DOCUMENT_TYPE_OUT_OF_SCOPE" if document_type not in {"Article", "Review"} else
                       "ELIGIBLE")
        rows.append(ScopusRow(number, values, doi, document_type, disposition,
                              None if doi is None else bool(_DOI_SHAPE.fullmatch(doi))))
    return ScopusBatch(digest, len(raw), raw.startswith(b"\xef\xbb\xbf"), tuple(header), tuple(rows))
