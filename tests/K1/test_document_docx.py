from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest

from catalystkb.document_docx import convert_docx, resolve_docx_fragment, resolve_docx_fragments


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
NAMESPACES = f'xmlns:w="{W}" xmlns:r="{R}" xmlns:a="{A}" xmlns:wp="{WP}"'


def relationships(*records):
    return f'<Relationships xmlns="{PKG}">{"".join(records)}</Relationships>'


def relation(rid, kind, target, mode="Internal"):
    return f'<Relationship Id="{rid}" Type="{R}/{kind}" Target="{target}" TargetMode="{mode}"/>'


def write_package(tmp_path, body, *rels, **members):
    source = tmp_path / "synthetic.docx"
    with ZipFile(source, "w") as archive:
        archive.writestr("_rels/.rels", relationships(relation("main", "officeDocument", "word/document.xml")))
        archive.writestr("word/document.xml", f'<w:document {NAMESPACES}><w:body>{body}</w:body></w:document>')
        archive.writestr("word/_rels/document.xml.rels", relationships(*rels))
        for member, payload in members.items():
            archive.writestr(member, payload)
    return source


def by_kind(result, kind):
    return [block for block in result["blocks"] if block["kind"] == kind]


def test_source_text_images_and_notes_round_trip(tmp_path):
    source = write_package(
        tmp_path,
        """
        <w:p>
          <w:r><w:t xml:space="preserve"> Test </w:t><w:tab/></w:r>
          <w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>2</w:t></w:r>
          <w:r><w:footnoteReference w:id="7"/><w:endnoteReference w:id="4"/></w:r>
          <w:r><w:drawing><wp:inline><wp:docPr descr="An illustration" title="Diagram"/>
            <a:graphic><a:blip r:embed="image"/></a:graphic>
          </wp:inline></w:drawing></w:r>
        </w:p>
        <w:sectPr/>
        """,
        relation("f", "footnotes", "notes/footnotes.xml"),
        relation("e", "endnotes", "/word/endnotes.xml"),
        relation("image", "image", "media/image.png"),
        **{
            "word/notes/footnotes.xml": f"""
            <w:footnotes {NAMESPACES}>
              <w:footnote w:id="0" w:type="continuationSeparator"><w:p/></w:footnote>
              <w:footnote w:id="7"><w:p><w:r><w:footnoteRef/><w:t>Note</w:t></w:r></w:p></w:footnote>
            </w:footnotes>""",
            "word/endnotes.xml": f"""
            <w:endnotes {NAMESPACES}>
              <w:endnote w:id="4"><w:p><w:r><w:endnoteRef/><w:t>End</w:t></w:r></w:p></w:endnote>
            </w:endnotes>""",
            "word/media/image.png": b"synthetic image relationship target",
        },
    )

    result = convert_docx(source)
    assert result == convert_docx(source)
    assert result["pages"] == []
    assert result["diagnostics"]["unresolved"] == []
    paragraph, = by_kind(result, "paragraph")
    assert paragraph["text"] == " Test \t2"
    assert paragraph["fragments"] == [{
        "part": "word/document.xml", "path": "/w:document[1]/w:body[1]/w:p[1]",
    }]
    last_segment = paragraph["text_segments"][-1]
    assert last_segment["vertical_alignment"] == "superscript"
    assert resolve_docx_fragment(source, **last_segment["fragments"][0]).text == "2"
    note, = by_kind(result, "footnote")
    endnote, = by_kind(result, "endnote")
    for target, reference, expected_text in zip(
        (note, endnote), by_kind(result, "note_reference"), ("Note", "End"), strict=True
    ):
        assert reference["status"] == "resolved"
        assert reference["target_fragment"] == target["fragments"][0]
        assert target["text"] == expected_text
        assert target["note_id"] == reference["note_id"]
    figure, = by_kind(result, "figure")
    assert figure["image_part"] == "word/media/image.png"
    assert figure["description"] == "An illustration"
    assert figure["title"] == "Diagram"
    assert figure["panel_status"] == "unresolved"
    assert len({block["id"] for block in result["blocks"]}) == len(result["blocks"])
    primary_fragments = [block["fragments"][0] for block in result["blocks"]]
    located = resolve_docx_fragments(source, ((f["part"], f["path"]) for f in primary_fragments))
    assert [node.tag for node in located] == [
        f"{{{W}}}p", f"{{{W}}}footnoteReference", f"{{{W}}}endnoteReference", f"{{{A}}}blip",
        f"{{{W}}}footnote", f"{{{W}}}endnote",
    ]


def test_table_grid_represents_explicit_omission_header_and_merges(tmp_path):
    source = write_package(
        tmp_path,
        """
        <w:tbl>
          <w:tblGrid><w:gridCol/><w:gridCol/><w:gridCol/><w:gridCol/></w:tblGrid>
          <w:tr>
            <w:trPr><w:gridBefore w:val="1"/><w:tblHeader/></w:trPr>
            <w:tc><w:tcPr><w:gridSpan w:val="2"/><w:vMerge w:val="restart"/></w:tcPr>
              <w:p><w:r><w:t>Merged</w:t></w:r></w:p></w:tc>
            <w:tc><w:p><w:r><w:t>Label</w:t></w:r></w:p></w:tc>
          </w:tr>
          <w:tr>
            <w:trPr><w:gridAfter w:val="1"/><w:tblHeader w:val="0"/></w:trPr>
            <w:tc><w:p><w:r><w:t>Cell</w:t></w:r></w:p></w:tc>
            <w:tc><w:tcPr><w:gridSpan w:val="2"/><w:vMerge/></w:tcPr><w:p/></w:tc>
          </w:tr>
        </w:tbl>
        """,
    )
    result = convert_docx(source)
    table, = by_kind(result, "table")
    assert table["geometry_status"] == "source_positioned"
    assert (table["row_count"], table["column_count"], table["header_rows"]) == (2, 4, [0])
    merged, first_row_label, second_row_cell = table["cells"]
    assert (merged["row"], merged["column"], merged["row_span"], merged["column_span"]) == (0, 1, 2, 2)
    assert (first_row_label["row"], first_row_label["column"]) == (0, 3)
    assert (second_row_cell["row"], second_row_cell["column"]) == (1, 0)
    assert merged["text"] == "Merged"
    assert len(merged["fragments"]) == 2
    assert merged["fragments"][1] == table["rows"][1]["cells"][1]["fragments"][0]
    for fragment in merged["fragments"]:
        assert resolve_docx_fragment(source, **fragment).tag == f"{{{W}}}tc"
    assert result["diagnostics"]["unresolved"] == []


def test_unresolved_geometry_notes_and_images_keep_source_nodes(tmp_path):
    source = write_package(
        tmp_path,
        """
        <w:tbl>
          <w:tblGrid><w:gridCol/></w:tblGrid>
          <w:tr><w:tc><w:tcPr><w:vMerge/></w:tcPr><w:p><w:r><w:t>Orphan</w:t></w:r></w:p></w:tc></w:tr>
        </w:tbl>
        <w:p><w:r>
          <w:footnoteReference w:id="98"/>
          <w:sym w:font="Synthetic" w:char="F001"/>
          <w:drawing><a:blip r:link="remote"/></w:drawing>
          <w:drawing><a:blip r:embed="unsafe"/></w:drawing>
        </w:r><custom xmlns="urn:test"/></w:p>
        """,
        relation("remote", "image", "https://example.invalid/remote.png", "External"),
        relation("unsafe", "image", "../../payload.png"),
        **{"../payload.png": b"not a package part"},
    )
    result = convert_docx(source)
    table, = by_kind(result, "table")
    assert table["geometry_status"] == "unresolved"
    assert table["cells"] == []
    assert table["text"] == "Orphan"
    reference, = by_kind(result, "note_reference")
    assert reference["status"] == "unresolved"
    assert "target_fragment" not in reference
    assert all("image_part" not in figure for figure in by_kind(result, "figure"))
    problems = result["diagnostics"]["unresolved"]
    assert {problem["code"] for problem in problems} == {
        "unresolved_vertical_merge_continuation", "unresolved_note_reference",
        "unresolved_font_symbol", "image_link_unresolved", "image_part_unresolved",
        "unsupported_paragraph_node",
    }
    for problem in problems:
        resolve_docx_fragment(source, **problem["fragments"][0])
    with pytest.raises(ValueError, match="source node"):
        resolve_docx_fragment(source, "word/document.xml", "/w:document[0]")
    with pytest.raises(ValueError, match="source node"):
        resolve_docx_fragment(source, "../payload.png", "/w:document[1]")


def test_malformed_document_part_cannot_produce_evidence(tmp_path):
    source = tmp_path / "broken.docx"
    with ZipFile(source, "w") as archive:
        archive.writestr("_rels/.rels", relationships(relation("main", "officeDocument", "word/document.xml")))
        archive.writestr("word/document.xml", "<broken>")
    with pytest.raises(ET.ParseError):
        convert_docx(source)
