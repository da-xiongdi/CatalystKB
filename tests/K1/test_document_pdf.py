import copy

import pytest

from catalystkb.document_pdf import convert_pdf


def ref(pointer):
    return {"$ref": pointer}


def provenance(page, *, bottom_left=False, charspan=None):
    box = {"l": 8, "t": 14, "r": 30, "b": 25, "coord_origin": "TOPLEFT"}
    if bottom_left:
        box.update({"t": 186, "b": 175, "coord_origin": "BOTTOMLEFT"})
    entry = {"page_no": page, "bbox": box}
    if charspan is not None:
        entry["charspan"] = charspan
    return entry


def node(pointer, parent, label, children=(), **fields):
    return {
        "self_ref": pointer, "parent": ref(parent), "label": label, "content_layer": "body",
        "children": [ref(child) for child in children], **fields,
    }


def parser_inputs(count=1):
    docling = {
        "schema_name": "DoclingDocument",
        "body": {"self_ref": "#/body", "children": []},
        "furniture": {"self_ref": "#/furniture", "children": []},
        "pages": {str(n): {"page_no": n, "size": {"width": 100, "height": 200}} for n in range(1, count + 1)},
    }
    native = {"format": "pdf", "pages": [{"page_no": n, "text": " α\n\nβ \n", "links": []} for n in range(1, count + 1)]}
    return docling, native


def test_pdf_preserves_tree_order_original_charspan_and_native_links():
    docling, native = parser_inputs()
    docling["body"]["children"] = [ref("#/texts/1"), ref("#/groups/0")]
    docling["groups"] = [node("#/groups/0", "#/body", "list", ["#/texts/0"])]
    docling["furniture"]["children"] = [ref("#/texts/2")]
    original = "  α\nβ  "
    docling["texts"] = [
        node("#/texts/0", "#/groups/0", "text", orig=original, text="α β", prov=[provenance(
            1, bottom_left=True, charspan=[2, 5],
        )]),
        node("#/texts/1", "#/body", "text", text="first in tree", prov=[provenance(1)]),
        node("#/texts/2", "#/furniture", "page_header", content_layer="furniture", prov=[provenance(1)]),
    ]
    native["pages"][0]["links"] = [
        {"from": "Rect(8, 1.4e1, +30.0, 25)", "uri": "https://example.test/supplement"},
        {"from": "Rect(8, 14, 8, 25)", "uri": "https://example.test/no-area"},
    ]
    original_input = copy.deepcopy((docling, native))

    result = convert_pdf(docling, native)

    assert (docling, native) == original_input
    assert [block["id"] for block in result["blocks"]] == ["#/texts/1", "#/texts/0", "#/texts/2"]
    _, block, header = result["blocks"]
    fragment, = block["fragments"]
    assert fragment["bbox"] == [8.0, 14.0, 30.0, 25.0]
    assert fragment["original_bbox"]["coord_origin"] == "BOTTOMLEFT"
    assert fragment["charspan"] == [2, 5]
    assert block[fragment["charspan_basis"]][2:5] == "α\nβ"
    assert block["text"] == "α β"
    assert header["reading_root"] == "furniture"
    page, = result["pages"]
    assert page["text"] == native["pages"][0]["text"]
    linked, unresolved = page["links"]
    assert linked["uri"] == native["pages"][0]["links"][0]["uri"]
    assert linked["bbox"] == fragment["bbox"]
    assert "bbox" not in unresolved
    assert result["diagnostics"]["links_locatable"] == 1
    assert result["diagnostics"]["links_total"] == 2


def table_cell(row, column, *, row_span=1, column_span=1, **fields):
    return {
        "start_row_offset_idx": row, "end_row_offset_idx": row + row_span,
        "start_col_offset_idx": column, "end_col_offset_idx": column + column_span,
        "row_span": row_span, "col_span": column_span, "text": " original cell ", **fields,
    }


def test_pdf_keeps_spans_missing_addresses_and_unassigned_multipage_cell():
    docling, native = parser_inputs(2)
    docling["body"]["children"] = [ref("#/tables/0")]
    docling["texts"] = [
        node("#/texts/0", "#/tables/0", "caption", orig="Table 1", text="Table 1", prov=[provenance(1)]),
        node("#/texts/1", "#/tables/0", "footnote", text="a observation", prov=[provenance(2)]),
    ]
    data = {"num_rows": 3, "num_cols": 2, "table_cells": [
        table_cell(0, 0, column_span=2, column_header=True, prov=[provenance(1)]),
        table_cell(1, 0, row_span=2, row_header=True, bbox=provenance(2)["bbox"]),
        table_cell(2, 0, prov=[provenance(2)]),
    ]}
    docling["tables"] = [node(
        "#/tables/0", "#/body", "table", ["#/texts/0", "#/texts/1"],
        prov=[provenance(1), provenance(2)], data=data, captions=[ref("#/texts/0")], footnotes=[],
    )]

    result = convert_pdf(docling, native)

    table, caption, footnote = result["blocks"]
    assert table["continuation"] == {"status": "same_parser_table", "pages": [1, 2]}
    assert table["header_rows"] == [0]
    assert table["caption_ids"] == [caption["id"]]
    assert caption["associated_block_ids"] == [table["id"]]
    assert footnote["association_status"] == "unresolved"
    assert table["ambiguous_addresses"] == [[2, 0]]
    assert table["addresses_missing"] == 2
    header, bare_box, _ = table["cells"]
    assert header["column_span"] == 2
    assert header["text"] == " original cell "
    assert header["fragments"][0]["page"] == 1
    assert bare_box["fragments"] == []
    assert bare_box["original_bbox"] == provenance(2)["bbox"]
    assert result["diagnostics"]["cell_addresses_unambiguous"] == 3
    assert result["diagnostics"]["cell_addresses_expected"] == 6


def test_pdf_preserves_parser_subfigure_hierarchy_on_coordinate_replay():
    docling, native = parser_inputs()
    docling["body"]["children"] = [ref("#/pictures/0"), ref("#/pictures/2")]
    docling["pictures"] = [
        node("#/pictures/0", "#/body", "picture", ["#/pictures/1"], prov=[provenance(1)]),
        node("#/pictures/1", "#/pictures/0", "picture", prov=[provenance(1)]),
        node("#/pictures/2", "#/body", "picture", prov=[provenance(1)]),
    ]
    result = convert_pdf(docling, native)
    docling["pictures"][0]["prov"][0]["bbox"]["l"] += 0.00002
    replay = convert_pdf(docling, native)

    assert [block["id"] for block in result["blocks"]] == [block["id"] for block in replay["blocks"]]
    parent, child, separate = result["blocks"]
    assert parent["subfigures"] == {"status": "parser_linked", "block_ids": [child["id"]]}
    assert child["parent_figure_id"] == parent["id"]
    assert separate["subfigures"] == {"status": "unresolved", "block_ids": []}
    assert parent["fragments"][0]["bbox"] != replay["blocks"][0]["fragments"][0]["bbox"]


def test_pdf_rejects_inconsistent_physical_pages_and_dangling_tree_ref():
    docling, native = parser_inputs()
    docling["pages"]["1"]["page_no"] = 2
    with pytest.raises(ValueError, match="physical pages disagree"):
        convert_pdf(docling, native)
    docling["pages"]["1"]["page_no"] = 1
    docling["body"]["children"] = [ref("#/texts/0")]
    with pytest.raises(ValueError, match="unresolvable child"):
        convert_pdf(docling, native)
