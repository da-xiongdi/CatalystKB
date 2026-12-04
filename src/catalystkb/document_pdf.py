"""Adapt verified K1-02 Docling and native outputs without reopening a PDF."""

import re
from collections import Counter, defaultdict
from math import isfinite


_NODE_COLLECTIONS = (
    "groups", "texts", "tables", "pictures", "key_value_items", "form_items", "tracks",
)
_NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
_NATIVE_RECT = re.compile(r"Rect\(\s*" + r"\s*,\s*".join([f"({_NUMBER})"] * 4) + r"\s*\)")
# Keep unrounded parser coordinates. Allow only minor floating point drift at page edges.
_PAGE_EDGE_TOLERANCE = 0.0001


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError("expected finite PDF coordinate")
    return float(value)


def _integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("invalid PDF page or table coordinate")
    return value


def _ref(value):
    if not isinstance(value, dict) or not isinstance(value.get("$ref"), str):
        raise ValueError("invalid Docling structural reference")
    return value["$ref"]


def _check_bbox(box, page):
    left, top, right, bottom = box
    tolerance = _PAGE_EDGE_TOLERANCE
    if not (
        -tolerance <= left < right <= page["width"] + tolerance
        and -tolerance <= top < bottom <= page["height"] + tolerance
    ):
        raise ValueError("PDF box is degenerate or outside its physical page")
    return box


def _fragment(original_box, page):
    left, top, right, bottom = [_number(original_box[key]) for key in ("l", "t", "r", "b")]
    origin = original_box["coord_origin"]
    if origin == "BOTTOMLEFT":
        top, bottom = page["height"] - top, page["height"] - bottom
    elif origin != "TOPLEFT":
        raise ValueError("unknown Docling coordinate origin")
    return {
        "page": page["page"],
        "bbox": _check_bbox([left, top, right, bottom], page),
        "bbox_origin": "top_left",
        "bbox_unit": "pt",
        "original_bbox": dict(original_box),
    }


def _native_link(original, page, index, issues):
    link = dict(original)
    link["link_id"] = f"page:{page['page']}:link:{index}"
    rectangle = original.get("from")
    match = _NATIVE_RECT.fullmatch(rectangle) if isinstance(rectangle, str) else None
    try:
        if match is None:
            raise ValueError("invalid PyMuPDF Rect")
        link["bbox"] = _check_bbox([_number(float(value)) for value in match.groups()], page)
    except ValueError:
        issues.append({"code": "link_bbox_invalid", "page": page["page"], "link_id": link["link_id"]})
    else:
        link["bbox_origin"] = "top_left"
        link["bbox_unit"] = "pt"
    return link


def _pages(docling, native, issues):
    if native.get("format") != "pdf" or docling.get("schema_name") != "DoclingDocument":
        raise ValueError("expected DoclingDocument and native PDF outputs")

    pages = {}
    for page in native["pages"]:
        page_no = _integer(page["page_no"], minimum=1)
        if page_no in pages or not isinstance(page["text"], str):
            raise ValueError("invalid native PDF physical page")
        layout = docling["pages"].get(str(page_no))
        if layout is None or _integer(layout["page_no"], minimum=1) != page_no:
            raise ValueError("native and Docling physical pages disagree")
        size = layout["size"]
        width, height = _number(size["width"]), _number(size["height"])
        if width <= 0 or height <= 0:
            raise ValueError("invalid PDF page size")
        entry = {"page": page_no, "width": width, "height": height, "text": page["text"]}
        entry["links"] = [_native_link(link, entry, index, issues) for index, link in enumerate(page["links"])]
        if not entry["text"].strip():
            issues.append({"code": "native_page_text_empty", "page": page_no})
        pages[page_no] = entry
    if not pages or sorted(pages) != list(range(1, len(pages) + 1)):
        raise ValueError("native PDF physical pages must be complete and contiguous")
    if set(docling["pages"]) != {str(page_no) for page_no in pages}:
        raise ValueError("native and Docling physical pages disagree")
    return dict(sorted(pages.items()))


def _ordered_nodes(docling):
    nodes = {}
    for collection in _NODE_COLLECTIONS:
        for index, node in enumerate(docling.get(collection, [])):
            expected = f"#/{collection}/{index}"
            if node.get("self_ref") != expected:
                raise ValueError("Docling self_ref does not match structural position")
            nodes[expected] = (collection, node)

    visited = set()
    ordered = []
    for root_name in ("body", "furniture"):
        root = docling[root_name]
        root_ref = f"#/{root_name}"
        if root.get("self_ref") != root_ref:
            raise ValueError("invalid Docling tree root")
        pending = [(root_ref, _ref(child), ()) for child in reversed(root["children"])]
        while pending:
            parent, ref, ancestors = pending.pop()
            if ref in visited or ref not in nodes:
                raise ValueError("Docling tree contains repeated or unresolvable child")
            visited.add(ref)
            collection, node = nodes[ref]
            if _ref(node.get("parent")) != parent:
                raise ValueError("Docling child and parent references disagree")
            if collection != "groups":
                ordered.append((collection, node, root_name, ancestors))
            pending.extend((ref, _ref(child), (*ancestors, ref)) for child in reversed(node["children"]))
    if visited != set(nodes):
        raise ValueError("Docling tree contains unreachable nodes")
    return ordered, nodes


def _fragments(provenance, pages, location, issues, original_text=None):
    fragments = []
    for index, entry in enumerate(provenance):
        page_no = _integer(entry["page_no"], minimum=1)
        if page_no not in pages:
            raise ValueError("Docling provenance points outside the physical document")
        try:
            fragment = _fragment(entry["bbox"], pages[page_no])
        except (KeyError, TypeError, ValueError):
            issues.append({"code": "docling_bbox_invalid", "page": page_no, "fragment_index": index, **location})
            continue
        span = entry.get("charspan")
        if original_text is not None and span is not None:
            if (
                not isinstance(span, list) or len(span) != 2
                or any(type(value) is not int for value in span)
                or not 0 <= span[0] <= span[1] <= len(original_text)
            ):
                issues.append({"code": "docling_charspan_invalid", "fragment_index": index, **location})
            else:
                fragment["charspan"] = span
                fragment["charspan_basis"] = "original_text"
        elif span is not None:
            fragment["source_charspan"] = span
        fragments.append(fragment)
    return fragments


def _association_ids(node, field, records):
    refs = [_ref(ref) for ref in node.get(field, [])]
    if len(set(refs)) != len(refs) or any(ref not in records for ref in refs):
        raise ValueError("Docling association contains repeated or unresolvable target")
    return refs


def _cell_fragments(cell, table_pages, pages, location, issues):
    # Docling TableCell.bbox has no page number. Docling itself only ties it to
    # a physical page when all table provenance belongs to that one page.
    if "prov" in cell:
        fragments = _fragments(cell["prov"], pages, location, issues)
        if any(fragment["page"] not in table_pages for fragment in fragments):
            raise ValueError("Docling cell provenance does not belong to the table pages")
        return fragments
    original_box = cell.get("bbox")
    if original_box is not None and len(table_pages) == 1:
        try:
            return [_fragment(original_box, pages[table_pages[0]])]
        except (KeyError, TypeError, ValueError):
            issues.append({"code": "cell_bbox_invalid", **location})
            return []
    issues.append({"code": "cell_page_unresolved" if original_box is not None else "cell_bbox_missing", **location})
    return []


def _table(node, block, pages, records, issues):
    data = node["data"]
    row_count, column_count = _integer(data["num_rows"]), _integer(data["num_cols"])
    table_pages = sorted({entry["page_no"] for entry in node["prov"]})
    cells = []
    occupied = Counter()
    header_rows = set()
    for cell in data["table_cells"]:
        row, column = _integer(cell["start_row_offset_idx"]), _integer(cell["start_col_offset_idx"])
        row_end, column_end = _integer(cell["end_row_offset_idx"]), _integer(cell["end_col_offset_idx"])
        row_span, column_span = _integer(cell["row_span"], minimum=1), _integer(cell["col_span"], minimum=1)
        if not (
            row_end == row + row_span <= row_count and column_end == column + column_span <= column_count
        ):
            raise ValueError("Docling cell span and table bounds disagree")
        location = {"block_id": block["id"], "row": row, "column": column}
        converted = {
            "row": row, "column": column, "row_span": row_span, "column_span": column_span,
            "text": cell["text"], "fragments": _cell_fragments(cell, table_pages, pages, location, issues),
        }
        for flag in ("column_header", "row_header", "row_section", "fillable"):
            if flag in cell:
                if type(cell[flag]) is not bool:
                    raise ValueError("invalid Docling cell flag")
                converted[flag] = cell[flag]
        if cell.get("column_header"):
            header_rows.update(range(row, row_end))
        if cell.get("bbox") is not None:
            converted["original_bbox"] = cell["bbox"]
        if "ref" in cell:
            converted["content_ref"] = _ref(cell["ref"])
            if converted["content_ref"] not in records:
                raise ValueError("invalid Docling cell content reference")
        cells.append(converted)
        occupied.update((r, c) for r in range(row, row_end) for c in range(column, column_end))

    ambiguous = sorted([row, column] for (row, column), count in occupied.items() if count > 1)
    missing = row_count * column_count - len(occupied)
    if missing or ambiguous:
        issues.append({
            "code": "table_grid_incomplete_or_ambiguous", "block_id": block["id"],
            "addresses_missing": missing, "addresses_ambiguous": len(ambiguous),
        })
    block.update({
        "row_count": row_count, "column_count": column_count, "cells": cells,
        "header_rows": sorted(header_rows), "orientation": data.get("orientation"),
        "addresses_covered": len(occupied), "addresses_missing": missing, "ambiguous_addresses": ambiguous,
        "continuation": {"status": "same_parser_table" if len(table_pages) > 1 else "unresolved", "pages": table_pages},
    })


def _blocks(docling, pages, issues):
    ordered, records = _ordered_nodes(docling)
    blocks = []
    caption_owners, footnote_owners, subfigures = defaultdict(list), defaultdict(list), defaultdict(list)
    for collection, node, root, ancestors in ordered:
        block_id = node["self_ref"]
        label = node["label"]
        kind = "figure" if collection == "pictures" else label
        original_text = node.get("orig")
        fragments = _fragments(node.get("prov", []), pages, {"block_id": block_id}, issues, original_text)
        if not fragments:
            issues.append({"code": "block_locator_unresolved", "block_id": block_id})
        block = {
            "id": block_id, "kind": kind, "text": node.get("text", ""), "fragments": fragments,
            "source_label": label, "content_layer": node["content_layer"], "reading_root": root,
            "parent_ref": _ref(node["parent"]),
        }
        if original_text is not None:
            block["original_text"] = original_text
        for key in ("hyperlink", "level", "enumerated", "marker", "formatting"):
            if key in node:
                block[key] = node[key]
        if collection in {"tables", "pictures"}:
            for field, owners in (("captions", caption_owners), ("footnotes", footnote_owners)):
                linked = _association_ids(node, field, records)
                block[f"{field[:-1]}_ids"] = linked
                for target in linked:
                    owners[target].append(block_id)
            block["reference_ids"] = _association_ids(node, "references", records)
        if collection == "tables":
            _table(node, block, pages, records, issues)
        if collection == "pictures":
            parent_figure = next((ref for ref in reversed(ancestors) if records[ref][0] == "pictures"), None)
            if parent_figure is not None:
                subfigures[parent_figure].append(block_id)
                block["parent_figure_id"] = parent_figure
        blocks.append(block)

    for block in blocks:
        block_id, kind = block["id"], block["kind"]
        if kind == "figure":
            children = subfigures.get(block_id, [])
            block["subfigures"] = {"status": "parser_linked" if children else "unresolved", "block_ids": children}
        if kind in {"figure", "table"}:
            block["caption_status"] = "parser_linked" if block["caption_ids"] else "unresolved"
            block["footnote_status"] = "parser_linked" if block["footnote_ids"] else "unresolved"
        for label, owners in (("caption", caption_owners), ("footnote", footnote_owners)):
            targets = owners.get(block_id, [])
            if kind == label or targets:
                block["associated_block_ids"] = targets
                block["association_status"] = "parser_linked" if targets else "unresolved"
                if not targets:
                    issues.append({"code": f"{label}_association_unresolved", "block_id": block_id})
    return blocks


def convert_pdf(docling: dict, native: dict) -> dict:
    """Preserve Docling tree order and pair it with native physical-page evidence."""
    issues = []
    by_page = _pages(docling, native, issues)
    pages = list(by_page.values())
    blocks = _blocks(docling, by_page, issues)
    links = [link for page in pages for link in page["links"]]
    tables = [block for block in blocks if block["kind"] == "table"]
    cells = [cell for table in tables for cell in table["cells"]]
    figures = [block for block in blocks if block["kind"] == "figure"]
    captions = [block for block in blocks if block["kind"] == "caption"]
    footnotes = [block for block in blocks if block["kind"] == "footnote"]
    diagnostics = {
        "page_count": len(pages),
        "pages_with_native_text": sum(bool(page["text"].strip()) for page in pages),
        "links_total": len(links),
        "links_locatable": sum("bbox" in link for link in links),
        "blocks_total": len(blocks),
        "blocks_locatable": sum(bool(block["fragments"]) for block in blocks),
        "blocks_by_kind": dict(Counter(block["kind"] for block in blocks)),
        "tables_total": len(tables),
        "tables_locatable": sum(bool(table["fragments"]) for table in tables),
        "tables_with_multi_page_provenance": sum(len(table["continuation"]["pages"]) > 1 for table in tables),
        "cells_total": len(cells),
        "cells_locatable": sum(bool(cell["fragments"]) for cell in cells),
        "cell_addresses_expected": sum(table["row_count"] * table["column_count"] for table in tables),
        "cell_addresses_unambiguous": sum(table["addresses_covered"] - len(table["ambiguous_addresses"]) for table in tables),
        "figures_total": len(figures),
        "figures_locatable": sum(bool(figure["fragments"]) for figure in figures),
        "figures_with_subfigure_structure": sum(bool(figure["subfigures"]["block_ids"]) for figure in figures),
        "captions_total": len(captions),
        "captions_linked": sum(bool(block["associated_block_ids"]) for block in captions),
        "footnotes_total": len(footnotes),
        "footnotes_linked": sum(bool(block["associated_block_ids"]) for block in footnotes),
        "bbox_edge_tolerance_pt": _PAGE_EDGE_TOLERANCE,
        "issues": issues,
    }
    return {"pages": pages, "blocks": blocks, "diagnostics": diagnostics}
