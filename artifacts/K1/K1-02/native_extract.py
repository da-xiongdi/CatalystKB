import json
import sys
from pathlib import Path

source, out = Path(sys.argv[1]), Path(sys.argv[2])
if source.suffix.lower() == ".pdf":
    import pymupdf

    with pymupdf.open(source) as doc:
        pages = [
            {"page_no": index, "text": page.get_text(), "links": page.get_links()}
            for index, page in enumerate(doc, 1)
        ]
        result = {"format": "pdf", "pages": pages}
else:
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(source)
    blocks = []
    for child in doc.element.body.iterchildren():
        if child.tag.endswith("}p"):
            blocks.append({"type": "paragraph", "text": Paragraph(child, doc).text})
        elif child.tag.endswith("}tbl"):
            table = Table(child, doc)
            rows = [[cell.text for cell in row.cells] for row in table.rows]
            blocks.append({"type": "table", "rows": rows})
    result = {"format": "docx", "blocks": blocks}
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding="utf-8")
