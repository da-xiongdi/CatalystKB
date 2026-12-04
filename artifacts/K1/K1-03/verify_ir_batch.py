"""Recheck K1-03 against registered originals and the K1-02 fixed probes."""
import argparse
from collections import Counter
from pathlib import Path
import re
import unicodedata

from catalystkb.cli import _configured_source
from catalystkb.document_docx import resolve_docx_fragments
from catalystkb.document_ir import DocumentReader, _cohort, _parser_output, materialize_image
from catalystkb.literature import LiteratureRegistry


def _matches(pattern, text):
    return any(re.search(pattern, unicodedata.normalize("NFKC", line).strip(), flags=re.IGNORECASE)
               for line in (text or "").splitlines())


def _docx_locations(value):
    if isinstance(value, dict):
        if set(value) == {"part", "path"}:
            yield value["part"], value["path"]
        else:
            for child in value.values():
                yield from _docx_locations(child)
    elif isinstance(value, list):
        for child in value:
            yield from _docx_locations(child)


def _probes(document, anchor):
    if document["format"] == "docx":
        blocks = document["blocks"]
        for probe in anchor["anchors"]:
            if probe["kind"] == "footnote":
                notes = [b["fragments"][0] for b in blocks if b["kind"] == "footnote"]
                hit = any(block["kind"] == "note_reference" and block.get("target_fragment") in notes
                          for block in blocks)
            else:
                hit = any(_matches(probe["pattern"], block["text"]) for block in blocks)
                if probe["kind"] == "table":
                    hit &= any(
                        (block["row_count"], block["column_count"]) == (probe["rows"], probe["cols"])
                        for block in blocks if block["kind"] == "table"
                    )
            yield probe["id"], {"located": bool(hit), "basis": "OOXML"}
        return
    pages = {page["page"]: page for page in document["pages"]}
    for probe in anchor["anchors"]:
        page = pages[probe["page"]]
        blocks = [block for block in document["blocks"] if any(
            fragment.get("page") == probe["page"] for fragment in block["fragments"]
        )]
        pattern = probe["pattern"]
        if probe["kind"] == "si-link":
            hit = any(
                link.get("si_probe") == probe["id"] and link.get("bbox")
                for link in page["links"]
            )
            yield probe["id"], {"located": bool(hit), "basis": "physical hyperlink"}
            continue
        normalized = any(_matches(pattern, block["text"]) for block in blocks)
        raw = _matches(pattern, page["text"])
        if not normalized and probe["kind"] == "footnote" and probe.get("next") and pattern == r"^a\s*$":
            # The fixed PDFium probe sees a standalone marker. Docling puts it on the same line.
            normalized = any(block["kind"] == "footnote" and _matches(r"^a\b", block["text"])
                             for block in blocks)
        basis = "structured block" if normalized else "native page"
        evidence = {"located": normalized or raw, "basis": basis}
        if "rows" in probe and "cols" in probe:
            evidence["shapes_on_page"] = [
                [b["row_count"], b["column_count"]] for b in blocks if b["kind"] == "table"
            ]
            evidence["expected_shape_present"] = [probe["rows"], probe["cols"]] in evidence["shapes_on_page"]
        yield probe["id"], evidence


def verify(root, run, images=None):
    private = root / ".catalystkb"
    reader = DocumentReader(root, run)
    cohort = _cohort(root)
    config = _configured_source(private / "zotero.json")
    scope = ("zotero", config["server_id"] + "/users/0",
             config["collection"] + ("/recursive" if config["recursive"] else ""))
    registry = LiteratureRegistry(private / "literature")
    report = {}
    for asset, entry in reader.manifest["assets"].items():
        if entry["state"] != "ready":
            report[asset] = {"state": "isolated"}
            continue
        [source] = registry.parser_inputs(*scope, entry["asset_ref"]["revision_id"])
        if source["ref"] != entry["asset_ref"] or source["sha256"] != entry["asset_sha256"]:
            raise ValueError("original revision does not match the IR")
        document = reader.document(asset)
        native, _ = _parser_output(root, "native", entry["parsers"]["native"]["run_id"], asset, source["sha256"])
        blocks = Counter(block["kind"] for block in document["blocks"])
        details = {
            "state": "ready", "pages": len(document["pages"]), "kinds": dict(blocks),
            "blocks_with_locator": sum(bool(b["fragments"]) for b in document["blocks"]),
            "shapes": [
                [b["row_count"], b["column_count"]] for b in document["blocks"] if b["kind"] == "table"
            ],
            "probes": dict(_probes(document, cohort[asset][1])),
        }
        if document["format"] == "pdf":
            if [(p["page"], p["text"]) for p in document["pages"]] != [
                (p["page_no"], p["text"]) for p in native["pages"]
            ] or [len(p["links"]) for p in document["pages"]] != [len(p["links"]) for p in native["pages"]]:
                raise ValueError("native page text or link inventory changed in conversion")
            details["native_text_pages"] = sum(bool(p["text"].strip()) for p in document["pages"])
            details["links"] = sum(len(p["links"]) for p in document["pages"])
            details["links_with_box"] = sum(bool(l.get("bbox")) for p in document["pages"] for l in p["links"])
        else:
            locations = set(_docx_locations(document))
            resolve_docx_fragments(Path(source["path"]), locations)
            details["source_nodes_resolved"] = len(locations)
            details["native_body_blocks"] = len(native["blocks"])
        if images is not None:
            rendered = []
            figures = [b for b in document["blocks"] if b["kind"] == "figure"]
            for index, block in enumerate(figures, 1):
                suffix = ".png" if document["format"] == "pdf" else Path(block["image_part"]).suffix
                for fragment in range(len(block["fragments"])):
                    target = images / f"{asset}-{index:03}-{fragment}{suffix}"
                    evidence = materialize_image(reader, registry, scope, asset, block["id"], fragment, target)
                    rendered.append({"file": target.name, "block": block["id"], "fragment": fragment,
                                     "sha256": evidence["image_sha256"], "bytes": evidence["bytes"]})
            details["rendered"] = rendered
        report[asset] = details
    return report


if __name__ == "__main__":
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run")
    parser.add_argument("--images", type=Path, help="Existing private directory for fresh evidence images")
    args = parser.parse_args()
    report = verify(Path.cwd(), args.run, args.images)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    raise SystemExit(any(
        item["state"] != "ready" or not all(p["located"] for p in item["probes"].values())
        for item in report.values()
    ))
