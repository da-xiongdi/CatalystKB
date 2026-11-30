# /// script
# requires-python = "==3.12.*"
# dependencies = ["pypdfium2==4.30.0", "pypdf==6.10.2"]
# ///
"""Check the frozen source locators against local parser exports, without printing text."""

import argparse
import hashlib
import html
import json
import re
import unicodedata
import zipfile
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

import pypdfium2 as pdfium
from pypdf import PdfReader

ARTIFACT = Path(__file__).resolve().parent
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
ENGINES = ("native", "docling", "mineru")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def compact(value):
    plain = re.sub(r"<[^>]+>", "", value)
    return "".join(c for c in unicodedata.normalize("NFKC", html.unescape(plain)).casefold() if c.isalnum())


def docx_text(element):
    return "".join(node.text or "" for node in element.iter(WORD + "t"))


def snippets(lines, anchor):
    for i, line in enumerate(lines):
        line = unicodedata.normalize("NFKC", line).strip()
        match = re.search(anchor["pattern"], line, flags=re.I)
        if match:
            tail = lines[i + 1] if anchor.get("next") and i + 1 < len(lines) else line[match.end():]
            words = re.findall(r"[^\W_]+", tail)
            yield compact(match.group() + " " + " ".join(words[:anchor.get("words", 4)]))


def source_probes(path, spec):
    if path.suffix.lower() == ".pdf":
        with closing(pdfium.PdfDocument(path)) as pdf:
            if len(pdf) != spec["pages"]:
                raise ValueError("Source page count differs from anchor inventory")
            reader = PdfReader(path)
            for anchor in spec["anchors"]:
                n = anchor["page"] - 1
                if anchor["kind"] == "si-link":
                    links = []
                    for ref in reader.pages[n].get("/Annots", []):
                        action = ref.get_object().get("/A", {})
                        url = str(action.get("/URI", ""))
                        if re.search(anchor["pattern"], url, re.I):
                            links.append(url)
                    yield anchor, links
                else:
                    with closing(pdf[n]) as page, closing(page.get_textpage()) as text:
                        yield anchor, list(snippets(text.get_text_bounded().splitlines(), anchor))
    else:
        with zipfile.ZipFile(path) as doc:
            body = ET.fromstring(doc.read("word/document.xml")).find(WORD + "body")
            notes = ET.fromstring(doc.read("word/footnotes.xml"))
            for anchor in spec["anchors"]:
                element = body[anchor["body"] - 1]
                if anchor["kind"] == "footnote":
                    note_id = anchor["footnote_id"]
                    refs = {node.get(WORD + "id") for node in element.iter(WORD + "footnoteReference")}
                    matched = [docx_text(note) for note in notes if note.get(WORD + "id") == note_id]
                    yield anchor, [compact(text) for text in matched if note_id in refs and text]
                else:
                    if anchor["kind"] == "table":
                        rows = body[anchor["table_body"] - 1].findall(WORD + "tr")
                        if len(rows) != anchor["rows"] or any(
                            len(row.findall(WORD + "tc")) != anchor["cols"] for row in rows
                        ):
                            raise ValueError("OOXML table differs from anchor inventory")
                    yield anchor, list(snippets([docx_text(element)], anchor))


@dataclass
class Export:
    pages: set = field(default_factory=set)
    text: dict = field(default_factory=dict)
    captions: dict = field(default_factory=dict)
    tables: dict = field(default_factory=dict)
    links: dict = field(default_factory=dict)
    footnotes: dict = field(default_factory=dict)
    multi_page_tables: list = field(default_factory=list)
    continuation_flags: list = field(default_factory=list)

    def add(self, target, page, value):
        getattr(self, target).setdefault(page, []).append(value)


def native(data):
    export = Export()
    for page in data.get("pages", []):
        n = page["page_no"]
        export.pages.add(n)
        export.add("text", n, page["text"])
        for link in page["links"]:
            if link.get("uri"):
                export.add("links", n, link["uri"])
    for block in data.get("blocks", []):
        if block["type"] == "table":
            rows = block["rows"]
            export.add("tables", None, ("", len(rows), max(map(len, rows), default=0)))
        elif "text" in block:
            export.add("text", None, block["text"])
    return export


def docling(data):
    export = Export(pages={int(n) for n in data.get("pages", {})})

    def resolve(ref):
        name, index = ref["$ref"][2:].split("/")
        return data[name][int(index)]

    def pages(node):
        return {prov["page_no"] for prov in node.get("prov", [])} or {None}

    for block in data.get("texts", []):
        for n in pages(block):
            text = block.get("text", "")
            export.add("text", n, text)
            if block.get("label") == "footnote":
                export.add("footnotes", n, text)
            if block.get("hyperlink"):
                export.add("links", n, str(block["hyperlink"]))
    for group in ("pictures", "tables"):
        for block in data.get(group, []):
            title = " ".join(resolve(ref).get("text", "") for ref in block.get("captions", []))
            locations = pages(block)
            if group == "tables" and len(locations) > 1:
                export.multi_page_tables.append(sorted(locations))
            for n in locations:
                if group == "pictures":
                    export.add("captions", n, title)
                else:
                    table = block.get("data", {})
                    export.add("tables", n, (title, table.get("num_rows"), table.get("num_cols")))
    return export


def table_size(html):
    rows = re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.I | re.S)
    cols = [
        sum(int(re.search(r"colspan=[\"']?(\d+)", cell, re.I).group(1))
            if re.search(r"colspan=[\"']?(\d+)", cell, re.I) else 1
            for cell in re.findall(r"<(?:td|th)\b[^>]*>", row, re.I))
        for row in rows
    ]
    return len(rows), max(cols, default=0)


def objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from objects(child)


def inline_text(value):
    if isinstance(value, str):
        return value
    return "".join(inline_text(item["content"]) for item in value)


def mineru(path, is_pdf):
    with zipfile.ZipFile(path) as bundle:
        rendered = json.loads(bundle.read("structured_content.json"))
        middle = json.loads(bundle.read("middle_json.json"))
    export = Export()
    for page in middle["pages"]:
        n = page["page_idx"] + 1 if is_pdf else None
        if is_pdf:
            export.pages.add(n)
        for block in objects(page["blocks"]):
            if block.get("type") == "hyperlink" and block.get("url"):
                export.add("links", n, block["url"])
            if is_pdf and block.get("type") == "table" and block.get("continues_prev") is True:
                export.continuation_flags.append(n)
        for block in page["blocks"]:
            if block["type"] == "table":
                children = block["content"]
                title = " ".join(inline_text(c["content"]) for c in children if c["type"] == "table_caption")
                for child in children:
                    if child["type"] == "table_body":
                        export.add("tables", n, (title, *table_size(child["content"])))
    for page in rendered["pages"]:
        n = page["page_idx"] + 1 if is_pdf else None
        for block in page["blocks"]:
            kind = block["type"]
            content = block.get("content", "")
            title = " ".join(c["content"] for c in block.get("captions", []))
            if isinstance(content, str) and kind not in ("image", "table"):
                export.add("text", n, content)
                if kind == "page_footnote":
                    export.add("footnotes", n, content)
            if title:
                export.add("text", n, title)
                if kind in ("image", "chart"):
                    export.add("captions", n, title)
            for note in block.get("footnotes", []):
                export.add("text", n, note["content"])
                export.add("footnotes", n, note["content"])
    return export


def compare(export, anchor, needles):
    kind = anchor["kind"]
    page = anchor.get("page")

    def contains(records):
        return any(needle in compact(record) for needle in needles for record in records)

    if kind == "si-link":
        return "link" if any(url in export.links.get(page, []) for url in needles) else "missing-link"
    text = export.text.get(page, [])
    visible = contains(text) or contains([" ".join(text)])
    if kind == "caption" and contains(export.captions.get(page, [])):
        return "linked-caption"
    if kind == "table":
        tables = export.tables.get(page, [])
        for title, rows, cols in tables:
            shape = (rows, cols)
            expected = (anchor.get("rows"), anchor.get("cols"))
            if contains([title]):
                return f"linked-table:{rows}x{cols}" + (":shape-differs" if expected[0] and shape != expected else "")
            if page is None and visible and len(tables) == 1 and shape == expected:
                return f"unlinked-table:{rows}x{cols}"
        if tables:
            shown = ",".join(f"{r}x{c}" for _, r, c in tables)
            return ("text-and-unlinked-table:" if visible else "unlinked-table:") + shown
    if kind == "footnote" and contains(export.footnotes.get(page, [])):
        return "typed-note"
    return "text" if visible else "missing"


def find_output(runs, run_id, engine, asset, input_hash):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}-[0-9]+", run_id):
        raise ValueError("Invalid run ID")
    folder = runs / run_id / engine
    record = load(folder / f"{engine}-{asset}.json")
    if (record["run_id"], record["engine"], record["asset"], record["sha256"]) != (
        run_id, engine, asset, input_hash
    ):
        raise ValueError("Run record does not match the source")
    if record["timeout"] or record["exit_code"] != 0:
        return record, None
    asset_folder = (folder / asset).resolve(strict=True)
    entries = record["outputs"]
    if len(entries) != 1:
        raise ValueError("One output file is required")
    entry = entries[0]
    path = Path(entry["path"]).resolve(strict=True)
    suffix = ".zip" if engine == "mineru" else ".json"
    if not path.is_relative_to(asset_folder) or path.suffix != suffix:
        raise ValueError("Output is outside its run folder or has the wrong format")
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    if digest != entry["sha256"] or path.stat().st_size != entry["bytes"]:
        raise ValueError("Output differs from the run record")
    return record, path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path(".catalystkb/k1-02-inputs.json"))
    parser.add_argument("--runs", type=Path, default=Path(".catalystkb/k1-02/runs"))
    parser.add_argument("--run", action="append", default=[], metavar="ENGINE=RUN_ID")
    args = parser.parse_args()
    run_ids = {}
    for value in args.run:
        engine, separator, run_id = value.partition("=")
        if not separator or engine not in ENGINES or engine in run_ids:
            parser.error("Pass each engine once with --run ENGINE=RUN_ID")
        run_ids[engine] = run_id
    if not run_ids:
        parser.error("Pass at least one --run ENGINE=RUN_ID")
    assets = load(ARTIFACT / "anchors.json")["assets"]
    manifest = load(args.manifest)
    if len(assets) != len(manifest):
        raise ValueError("Input count differs from anchor inventory")
    results = {}
    for (key, spec), item in zip(assets.items(), manifest, strict=True):
        path = Path(item["path"])
        with path.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()
        if digest != spec["sha256"] or digest != item["sha256"] or digest != item["approval"]["sha256"]:
            raise ValueError(f"{key}: changed or unauthorized source")
        if path.stat().st_size != item["size"]:
            raise ValueError(f"{key}: source size differs from the manifest")
        probes = list(source_probes(path, spec))
        empty = [anchor["id"] for anchor, values in probes if not values]
        if empty:
            raise ValueError(f"Source locator unresolved: {', '.join(empty)}")
        results[key] = {}
        is_pdf = "pages" in spec
        for engine, run_id in run_ids.items():
            try:
                record, target = find_output(args.runs, run_id, engine, key, digest)
                if target is None:
                    results[key][engine] = {"exit_code": record["exit_code"], "timeout": record["timeout"]}
                    continue
                if engine == "mineru":
                    export = mineru(target, is_pdf)
                else:
                    loader = native if engine == "native" else docling
                    export = loader(load(target))
                results[key][engine] = {
                    "pages_found": sorted(export.pages),
                    "pages_without_text": [n for n in sorted(export.pages) if not export.text.get(n)],
                    "multi_page_tables": export.multi_page_tables,
                    "table_continuation_flag_pages": export.continuation_flags,
                    "anchors": {anchor["id"]: compare(export, anchor, values) for anchor, values in probes},
                }
            except (FileNotFoundError, ValueError, KeyError, TypeError, AttributeError, IndexError, zipfile.BadZipFile) as failure:
                results[key][engine] = {"evidence_error": type(failure).__name__}
    print(json.dumps(results, indent=2))
    return int(any("anchors" not in result for asset in results.values() for result in asset.values()))


if __name__ == "__main__":
    raise SystemExit(main())
