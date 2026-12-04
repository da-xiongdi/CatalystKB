"""Resolve source evidence in the WordprocessingML parts used by K1 SI."""

import posixpath
from collections import Counter, defaultdict
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile


_TRANSITIONAL = "http://schemas.openxmlformats.org/"
_STRICT = "http://purl.oclc.org/ooxml/"
_NAMESPACES = {
    "w": "wordprocessingml/main",
    "r": "officeDocument/relationships",
    "wp": "drawingml/wordprocessingDrawing",
    "a": "drawingml/main",
    "pic": "drawingml/picture",
    "m": "officeDocument/math",
}
_PREFIXES = {
    f"{base}{suffix}": prefix
    for prefix, suffix in _NAMESPACES.items()
    for base in (_TRANSITIONAL, _STRICT)
}
_PREFIXES.update({
    "urn:schemas-microsoft-com:vml": "v",
    "http://schemas.openxmlformats.org/markup-compatibility/2006": "mc",
})
_PREFIXES.update({
    f"{_TRANSITIONAL}{suffix.replace('/', '/2006/', 1)}": prefix
    for prefix, suffix in _NAMESPACES.items()
})
_REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"
_REL_TYPES = (
    f"{_TRANSITIONAL}officeDocument/2006/relationships/",
    f"{_STRICT}officeDocument/relationships/",
)


def _name(tag: str) -> str:
    namespace, _, local = tag.rpartition("}")
    prefix = _PREFIXES.get(namespace.removeprefix("{"))
    return f"{prefix}:{local}" if prefix else f"?:{local}"


def _attribute(node: ET.Element, name: str) -> str | None:
    return next((value for key, value in node.attrib.items() if _name(key) == name), None)


def _children(node: ET.Element, name: str) -> list[ET.Element]:
    return [child for child in node if _name(child.tag) == name]


def _child(node: ET.Element, name: str) -> ET.Element | None:
    return next((child for child in node if _name(child.tag) == name), None)


def _source_paths(root: ET.Element) -> dict[ET.Element, str]:
    subpaths = {root: f"/{_name(root.tag)}[1]"}
    pending = [root]
    while pending:
        parent = pending.pop()
        counts = Counter()
        for position, child in enumerate(parent, 1):
            name = _name(child.tag)
            counts[name] += 1
            step = f"*[{position}]" if name.startswith("?:") else f"{name}[{counts[name]}]"
            subpaths[child] = f"{subpaths[parent]}/{step}"
        pending.extend(reversed(parent))
    return subpaths


def _internal_target(part: str, target: str) -> str | None:
    # Keep the OPC URI spelling used for ZIP members, including percent escapes.
    if not target or any(ord(char) <= 32 or char in "?#" for char in target):
        return None
    try:
        uri = urlsplit(target)
    except ValueError:
        return None
    if (uri.scheme or uri.netloc or target.startswith("//") or "\\" in target
            or ":" in uri.path or uri.path.endswith("/")):
        return None
    if "%2f" in target.lower() or "%5c" in target.lower():
        return None
    path = uri.path[1:] if uri.path.startswith("/") else posixpath.join(posixpath.dirname(part), uri.path)
    member = posixpath.normpath(path)
    if member in (".", "..") or member.startswith("../"):
        return None
    return member


class _Part:
    def __init__(self, name: str, root: ET.Element):
        self.name = name
        self.root = root
        self.paths = _source_paths(root)

    def fragment(self, node: ET.Element) -> dict:
        return {"part": self.name, "path": self.paths[node]}

    def block(self, node: ET.Element, kind: str, text: str = "", **fields) -> dict:
        return {
            "id": f"{self.name}#{self.paths[node]}",
            "kind": kind,
            "text": text,
            "fragments": [self.fragment(node)],
            **fields,
        }


class _Package:
    def __init__(self, archive: ZipFile):
        self.archive = archive
        self.members = Counter(archive.namelist())
        self.relationships = {}
        roots = self.related_members("", "officeDocument")
        if len(roots) != 1 or roots[0] is None:
            raise ValueError("DOCX requires one unambiguous internal main document relationship")
        self.document = self.part(roots[0], "w:document")
        bodies = _children(self.document.root, "w:body")
        if len(bodies) != 1:
            raise ValueError("DOCX requires exactly one document body")
        self.body = bodies[0]

    def xml(self, member: str) -> ET.Element:
        if self.members[member] != 1:
            raise ValueError("DOCX XML member is absent or duplicated")
        return ET.fromstring(self.archive.read(member))

    def part(self, member: str, expected_root: str) -> _Part:
        root = self.xml(member)
        if _name(root.tag) != expected_root:
            raise ValueError(f"DOCX member has unexpected root for {expected_root}")
        return _Part(member, root)

    def relations(self, part: str) -> dict:
        if part not in self.relationships:
            parent, filename = posixpath.split(part)
            member = posixpath.join(parent, "_rels", f"{filename}.rels")
            relations = {}
            if self.members[member]:
                root = self.xml(member)
                if root.tag != f"{_REL_NS}Relationships":
                    raise ValueError("DOCX relationship part has unexpected root")
                for item in root.findall(f"{_REL_NS}Relationship"):
                    rid = item.get("Id")
                    if not rid or rid in relations:
                        raise ValueError("DOCX relationship ID is absent or duplicated")
                    relations[rid] = item
            self.relationships[part] = relations
        return self.relationships[part]

    def target(self, part: str, relationship: ET.Element) -> str | None:
        if relationship.get("TargetMode", "Internal") != "Internal":
            return None
        target = _internal_target(part, relationship.get("Target", ""))
        return target if target and self.members[target] == 1 else None

    def related_members(self, part: str, relation: str) -> list[str | None]:
        types = {f"{base}{relation}" for base in _REL_TYPES}
        return [
            self.target(part, item)
            for item in self.relations(part).values()
            if item.get("Type") in types
        ]

    def note_part(self, kind: str) -> _Part | None:
        members = self.related_members(self.document.name, f"{kind}s")
        if len(members) == 1 and members[0] is not None:
            return self.part(members[0], f"w:{kind}s")
        return None


def resolve_docx_fragment(source: Path, part: str, path: str) -> ET.Element:
    """Return the exact node at a 1-based, namespace-prefixed source path.

    Each qualified-name index counts siblings of that name. An unknown
    namespace uses a wildcard indexed among all sibling elements.
    """
    return resolve_docx_fragments(source, [(part, path)])[0]


def resolve_docx_fragments(source: Path, locations: Iterable[tuple[str, str]]) -> list[ET.Element]:
    """Resolve each (part, path) source location without reopening the package."""
    requested = list(locations)
    with ZipFile(source) as archive:
        package = _Package(archive)
        evidence_parts = [package.document]
        if any(part != package.document.name for part, _ in requested):
            evidence_parts.extend(package.note_part(kind) for kind in ("footnote", "endnote"))
        index = {
            (part.name, path): node
            for part in evidence_parts if part is not None
            for node, path in part.paths.items()
        }
        try:
            return [index[location] for location in requested]
        except KeyError:
            raise ValueError("DOCX evidence path does not identify a source node") from None


def _integer(value: str | None, minimum: int) -> int:
    if value is None:
        raise ValueError("missing OOXML integer")
    digits = value.lstrip("+-")
    if not digits or not digits.isascii() or not digits.isdecimal():
        raise ValueError("invalid OOXML integer")
    number = int(value)
    if number < minimum:
        raise ValueError("OOXML integer below minimum")
    return number


def _property_number(properties: ET.Element | None, name: str, default: int) -> int:
    field = None if properties is None else _child(properties, name)
    return default if field is None else _integer(_attribute(field, "w:val"), default)


_TEXT_LEAVES = {"w:tab": "\t", "w:br": "\n", "w:cr": "\n", "w:noBreakHyphen": "\u2011",
                "w:softHyphen": "\u00ad"}
_PARAGRAPH_WRAPPERS = {"w:p", "w:r", "w:hyperlink", "w:fldSimple"}
_INERT = {"w:pPr", "w:rPr", "w:tblPr", "w:tblGrid", "w:trPr", "w:tcPr", "w:sectPr",
          "w:bookmarkStart", "w:bookmarkEnd", "w:proofErr", "w:footnoteRef", "w:endnoteRef"}
_NOTE_REFERENCES = {"w:footnoteReference": "footnote", "w:endnoteReference": "endnote"}
_NOTE_NONCONTENT = {"separator", "continuationSeparator", "continuationNotice"}


class _Evidence:
    def __init__(self, package: _Package):
        self.package = package
        self.blocks = []
        self.unresolved = []
        self.notes = {}
        for kind in ("footnote", "endnote"):
            note_part = package.note_part(kind)
            if note_part is None:
                if package.related_members(package.document.name, f"{kind}s"):
                    self.problem(package.document, package.body, f"unresolved_{kind}_part")
                continue
            candidates = defaultdict(list)
            for node in _children(note_part.root, f"w:{kind}"):
                note_type = _attribute(node, "w:type")
                if note_type in _NOTE_NONCONTENT:
                    continue
                raw_id = _attribute(node, "w:id")
                try:
                    number = _integer(raw_id, 0)
                except ValueError:
                    self.problem(note_part, node, "invalid_note_id")
                    continue
                if note_type not in (None, "normal"):
                    self.problem(note_part, node, "unresolved_note_type")
                    continue
                candidates[number].append(node)
            for number, nodes in candidates.items():
                if len(nodes) != 1:
                    for node in nodes:
                        self.problem(note_part, node, "duplicate_note_id")
                    continue
                self.notes[kind, number] = (note_part, nodes[0])

    def problem(self, part: _Part, node: ET.Element, code: str, **fields):
        self.unresolved.append({"code": code, "fragments": [part.fragment(node)], **fields})

    def convert(self) -> dict:
        self.container(self.package.document, self.package.body, self.blocks)
        for (kind, _), (part, node) in self.notes.items():
            nested = []
            paragraphs = self.container(part, node, nested, standalone_paragraphs=False)
            self.blocks.append(part.block(
                node, kind, "\n".join(p["text"] for p in paragraphs),
                note_id=_attribute(node, "w:id"), paragraphs=paragraphs,
            ))
            self.blocks.extend(nested)
        return {
            "pages": [],
            "blocks": self.blocks,
            "diagnostics": {"physical_pages": "unresolved", "unresolved": self.unresolved},
        }

    def container(self, part: _Part, node: ET.Element, output: list, standalone_paragraphs=True):
        paragraphs = []
        for child in node:
            name = _name(child.tag)
            if name == "w:p":
                auxiliary = []
                paragraph = self.paragraph(part, child, auxiliary)
                paragraphs.append(paragraph)
                if standalone_paragraphs:
                    output.append(paragraph)
                output.extend(auxiliary)
            elif name == "w:tbl":
                table, auxiliary = self.table(part, child)
                output.append(table)
                output.extend(auxiliary)
            elif name not in _INERT:
                self.problem(part, child, "unsupported_container_node", node_name=name)
        return paragraphs

    def paragraph(self, part: _Part, node: ET.Element, auxiliary: list) -> dict:
        segments = []
        pending = [(node, None)]
        while pending:
            current, alignment = pending.pop()
            name = _name(current.tag)
            if name == "w:t" or name in _TEXT_LEAVES:
                value = (current.text or "") if name == "w:t" else _TEXT_LEAVES[name]
                segment = {"text": value, "fragments": [part.fragment(current)]}
                if alignment is not None:
                    segment["vertical_alignment"] = alignment
                if name == "w:br" and _attribute(current, "w:type") is not None:
                    segment["break_type"] = _attribute(current, "w:type")
                segments.append(segment)
            elif name in _PARAGRAPH_WRAPPERS:
                if name == "w:r":
                    properties = _child(current, "w:rPr")
                    vertical = None if properties is None else _child(properties, "w:vertAlign")
                    alignment = None if vertical is None else _attribute(vertical, "w:val")
                if name == "w:fldSimple":
                    self.problem(part, current, "unresolved_word_field")
                pending.extend((child, alignment) for child in reversed(current))
            elif name in _NOTE_REFERENCES:
                auxiliary.append(self.note_reference(part, current, _NOTE_REFERENCES[name]))
            elif name in ("w:drawing", "w:pict"):
                auxiliary.extend(self.figures(part, current))
            elif name in ("w:fldChar", "w:instrText"):
                self.problem(part, current, "unresolved_word_field")
            elif name == "w:sym":
                self.problem(part, current, "unresolved_font_symbol",
                             font=_attribute(current, "w:font"), character=_attribute(current, "w:char"))
            elif name not in _INERT:
                self.problem(part, current, "unsupported_paragraph_node", node_name=name)
        return part.block(node, "paragraph", "".join(segment["text"] for segment in segments),
                          text_segments=segments)

    def note_reference(self, part: _Part, node: ET.Element, kind: str) -> dict:
        raw_id = _attribute(node, "w:id")
        result = part.block(node, "note_reference", note_kind=kind, note_id=raw_id)
        try:
            target = self.notes.get((kind, _integer(raw_id, 0)))
        except ValueError:
            target = None
        if target is None:
            self.problem(part, node, "unresolved_note_reference", note_kind=kind, note_id=raw_id)
            result["status"] = "unresolved"
        else:
            target_part, target_node = target
            result.update(status="resolved", target_fragment=target_part.fragment(target_node))
        return result

    def figures(self, part: _Part, node: ET.Element) -> list[dict]:
        placements = [item for item in node.iter() if _name(item.tag) in ("a:blip", "v:imagedata")]
        if not placements:
            self.problem(part, node, "drawing_without_image_relationship")
            return []
        properties = [item for item in node.iter() if _name(item.tag) == "wp:docPr"]
        properties = properties[0] if len(properties) == 1 else None
        if len(placements) > 1:
            self.problem(part, node, "drawing_with_multiple_image_placements")
        if len(placements) == 1 and properties is not None:
            description = properties.get("descr")
            title = properties.get("title")
        else:
            description = title = None
        figures = []
        image_types = {f"{base}image" for base in _REL_TYPES}
        for placement in placements:
            relation_id = _attribute(placement, "r:embed") or _attribute(placement, "r:id")
            link_id = _attribute(placement, "r:link")
            relation = self.package.relations(part.name).get(relation_id)
            image_part = None
            if relation is not None and relation.get("Type") in image_types:
                image_part = self.package.target(part.name, relation)
            if link_id is not None:
                self.problem(part, placement, "image_link_unresolved", relationship_id=link_id)
            if image_part is None:
                self.problem(part, placement, "image_part_unresolved", relationship_id=relation_id)
            figure = part.block(
                placement, "figure", description or "", drawing_fragment=part.fragment(node),
                relationship_id=relation_id, panel_status="unresolved",
            )
            if description is not None:
                figure["description"] = description
            if title is not None:
                figure["title"] = title
            if image_part is not None:
                figure["image_part"] = image_part
            figures.append(figure)
        return figures

    def table(self, part: _Part, node: ET.Element) -> tuple[dict, list]:
        auxiliary = []
        rows = []
        headers = []
        unresolved = False
        for child in node:
            if _name(child.tag) not in ("w:tr", "w:tblPr", "w:tblGrid"):
                self.problem(part, child, "unsupported_table_node", node_name=_name(child.tag))
                unresolved = True
        cells = []
        active_merges = {}
        column_counts = []
        for row_index, row in enumerate(_children(node, "w:tr")):
            properties = _child(row, "w:trPr")
            header = None if properties is None else _child(properties, "w:tblHeader")
            if header is not None:
                header_value = _attribute(header, "w:val")
                if header_value in (None, "1", "true", "on"):
                    headers.append(row_index)
                elif header_value not in ("0", "false", "off"):
                    self.problem(part, header, "invalid_table_header_value")
            try:
                column = _property_number(properties, "w:gridBefore", 0)
                trailing = _property_number(properties, "w:gridAfter", 0)
            except ValueError:
                self.problem(part, row, "invalid_table_row_grid")
                unresolved = True
                column = trailing = 0
            row_cells = []
            continued_merges = {}
            for child in row:
                if _name(child.tag) not in ("w:tc", "w:trPr", "w:tblPrEx"):
                    self.problem(part, child, "unsupported_table_row_node", node_name=_name(child.tag))
                    unresolved = True
            for cell in _children(row, "w:tc"):
                paragraphs = self.container(part, cell, auxiliary, standalone_paragraphs=False)
                text = "\n".join(p["text"] for p in paragraphs)
                raw_cell = {"text": text, "fragments": [part.fragment(cell)], "paragraphs": paragraphs}
                row_cells.append(raw_cell)
                cell_properties = _child(cell, "w:tcPr")
                try:
                    span = _property_number(cell_properties, "w:gridSpan", 1)
                except ValueError:
                    self.problem(part, cell, "invalid_table_column_span")
                    unresolved = True
                    span = 1
                if cell_properties is not None and _child(cell_properties, "w:hMerge") is not None:
                    self.problem(part, cell, "unresolved_legacy_horizontal_merge")
                    unresolved = True
                vertical = None if cell_properties is None else _child(cell_properties, "w:vMerge")
                merge = None
                if vertical is not None:
                    value = _attribute(vertical, "w:val")
                    merge = "continue" if value is None else value
                if merge not in (None, "restart", "continue"):
                    self.problem(part, cell, "invalid_vertical_merge_value")
                    unresolved = True
                position = (column, span)
                if merge == "continue":
                    anchor = active_merges.get(position)
                    if anchor is None or text:
                        self.problem(part, cell, "unresolved_vertical_merge_continuation")
                        unresolved = True
                    else:
                        anchor["row_span"] += 1
                        anchor["fragments"].append(part.fragment(cell))
                        continued_merges[position] = anchor
                else:
                    anchor = {
                        "row": row_index, "column": column, "row_span": 1, "column_span": span,
                        "text": text, "fragments": [part.fragment(cell)],
                    }
                    cells.append(anchor)
                    if merge == "restart":
                        continued_merges[position] = anchor
                column += span
            active_merges = continued_merges
            column_counts.append(column + trailing)
            rows.append({"row": row_index, "fragments": [part.fragment(row)], "cells": row_cells})
        grid = _child(node, "w:tblGrid")
        declared_columns = None if grid is None else len(_children(grid, "w:gridCol"))
        column_count = max([declared_columns or 0, *column_counts])
        if declared_columns is None:
            self.problem(part, node, "table_grid_not_declared")
        if declared_columns and max(column_counts, default=0) > declared_columns:
            self.problem(part, node, "table_extends_declared_grid")
        text = "\n".join("\t".join(cell["text"] for cell in row["cells"]) for row in rows)
        return part.block(
            node, "table", text, cells=[] if unresolved else cells, rows=rows,
            row_count=len(rows), column_count=None if unresolved else column_count,
            header_rows=headers, geometry_status="unresolved" if unresolved else "source_positioned",
        ), auxiliary


def convert_docx(source: Path) -> dict:
    """Extract OOXML-positioned evidence from a local SI without rendering it."""
    with ZipFile(source) as archive:
        return _Evidence(_Package(archive)).convert()
