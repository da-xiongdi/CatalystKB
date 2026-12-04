"""Freeze K4-02's bounded Codex input and private audit material."""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from uuid import UUID, uuid5


TASK = Path(__file__).resolve().parent
ROOT = TASK.parents[2]
PRIVATE = ROOT / ".catalystkb"
OUT = PRIVATE / "k4-02"
VERSION = "k4-quality-0.1"
SPECS = {
    "A01": {
        "caption": "#/texts/127", "notes": ["#/texts/128", "#/texts/129", "#/texts/130", "#/texts/131"],
        "context": "#/texts/116", "figure_caption": "#/texts/123",
        "reference": "a01-table1-high-ymeoh-user-01",
    },
    "A03": {
        "caption": "#/texts/54", "notes": [], "context": "#/texts/53", "figure_caption": "#/texts/79",
        "reference": "a03-table1-high-user-01",
    },
}
TABLE = "#/tables/0"
REUSE = re.compile(r"\b(?:reproduced|reprinted|adapted|with permission|previously reported|reported by)\b", re.I)
FIGURE = re.compile(r"\b(?:fig(?:ure)?\.?)\s*S?\d+\b", re.I)


def digest(data):
    return sha256(data).hexdigest()


def save(path, data):
    raw = (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    if path.exists() and path.read_bytes() != raw:
        raise ValueError(f"frozen file differs: {path.name}")
    path.write_bytes(raw)
    return digest(raw)


def fragments(block):
    return [{"page": f["page"], "bbox": f["bbox"]} for f in block["fragments"]]


def evidence_id(doc, block, cell=None):
    from catalystkb.document_ir import encoded

    key = [doc["locator_version"], block, cell]
    return str(uuid5(UUID(doc["asset_ref"]["revision_id"]), encoded(key).decode()))


def citation_credit(match):
    return bool(re.search(r"reproduced|reprinted|adapted|permission", match.group(), re.I))


def native():
    import pymupdf

    request = json.loads(sys.stdin.buffer.read())
    answer = {}
    for alias, spec in request.items():
        with pymupdf.open(spec["path"]) as doc:
            xmp = doc.get_xml_metadata() or ""
            doi = spec["doi"].casefold()
            page = doc[spec["page"] - 1]
            bbox = pymupdf.Rect(*spec["bbox"])
            content = page.get_pixmap(clip=bbox, matrix=pymupdf.Matrix(3, 3), alpha=False).tobytes("png")
            png = OUT / "source" / f"{alias}-table1.png"
            if png.exists() and png.read_bytes() != content:
                raise ValueError("table crop fingerprint changed")
            png.write_bytes(content)
            images = {}
            attribution = {}
            for physical in range(spec["first"], spec["last"] + 1):
                selected = doc[physical - 1]
                attribution[physical] = [m.group().lower() for m in REUSE.finditer(selected.get_text())]
                for image in selected.get_image_info(hashes=True):
                    if image["width"] >= 100 and image["height"] >= 100:
                        images.setdefault(physical, []).append(image["digest"].hex())
            answer[alias] = {
                "xmp_cc_by_4": bool(re.search(r"creativecommons\.org/licenses/by/4\.0", xmp, re.I)),
                "xmp_contains_doi": doi in (xmp + str(doc.metadata)).casefold(),
                "image_hashes": images, "native_page_reuse_markers": attribution,
                "crop": {"file": png.name, "sha256": digest(content), "page": spec["page"], "bbox": spec["bbox"]},
                "pymupdf_version": pymupdf.__version__,
            }
    print(json.dumps(answer))


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def short_rows(table):
    signatures = {}
    for row in range(1, table["row_count"]):
        cells = sorted((cell["column"], normalize(cell["text"])) for cell in table["cells"] if cell["row"] == row)
        tokens = [re.findall(r"[+−-]?\d+(?:\.\d+)?", text) for _, text in cells[1:]]
        signatures[row] = (tuple(text for _, text in cells), tuple(tuple(numbers) for numbers in tokens if numbers))
    return signatures


def frame(alias, document, first, last, doi):
    rows = []
    reserved = set(SPECS[alias]["notes"])
    for block in document["blocks"]:
        key = block["id"]
        if key.startswith("native:"):
            continue
        pages = sorted({f["page"] for f in block["fragments"]})
        if not set(pages) & set(range(first, last + 1)):
            continue
        evidence = evidence_id(document, key)
        sample = digest(f"{VERSION}|{doi}|source|{evidence}".encode())
        if min(pages) < first or max(pages) > last:
            reason = "crosses_preregistered_pages"
        elif key in reserved:
            reason = "table_note_only"
        elif block["kind"] not in {"table", "text", "paragraph"}:
            reason = "outside_frozen_source_frame_kind"
        else:
            reason = None
        rows.append(dict(block=key, evidence=evidence, pages=pages, kind=block["kind"],
                         sample=sample, excluded=reason))
    return sorted(rows, key=lambda row: (row["sample"], row["evidence"]))


def projection(document, block, role):
    key = block["id"]
    node = {"id": key, "evidence_id": evidence_id(document, key), "fragments": fragments(block),
            "role": role}
    if block["kind"] == "table":
        node.update(rows=block["row_count"], columns=block["column_count"], parser_headers=block["header_rows"],
                    cells=[dict(row=c["row"], col=c["column"], row_span=c["row_span"], col_span=c["column_span"],
                                text=c["text"], evidence_id=evidence_id(document, key, [c["row"], c["column"]]))
                           for c in block["cells"]])
    else:
        node["text"] = block.get("original_text") or block["text"]
    return node


def prepare():
    from catalystkb.document_ir import DocumentReader
    from catalystkb.literature import LiteratureRegistry

    cohort_path = TASK.parent / "K4-01" / "cohort.json"
    freeze = json.loads(cohort_path.with_name("freeze_record.json").read_bytes())
    for filename in ("cohort.json", "frozen_quality_protocol.md"):
        if digest(cohort_path.with_name(filename).read_bytes()) != freeze["files_sha256"][filename]:
            raise ValueError("accepted K4-01 input fingerprint changed")
    cohort = json.loads(cohort_path.read_bytes())
    reader = DocumentReader(ROOT, cohort["document_ir_run"])
    if digest((reader.folder / "batch.json").read_bytes()) != cohort["ir_batch_sha256"]:
        raise ValueError("frozen IR fingerprint changed")
    registry = LiteratureRegistry(PRIVATE / "literature")
    zotero = json.loads((PRIVATE / "zotero.json").read_bytes())
    approval = json.loads((PRIVATE / "k1-approval.json").read_bytes())
    scope = zotero["collection"] + ("/recursive" if zotero["recursive"] else "")
    library = zotero["server_id"] + "/users/0"
    originals, payload, audit, tables, references = {}, {}, {}, {}, []
    for doi, family in cohort["families"].items():
        if family["role"] != "blind_candidate":
            continue
        asset, = family["assets"]
        alias = asset["alias"]
        spec = SPECS[alias]
        revision = asset["asset_ref"]["revision_id"]
        current, = registry.parser_inputs("zotero", library, scope, revision)
        license_record = approval["items"][current["item_key"]][current["attachment_key"]]
        if ("CC BY 4.0" not in license_record["license_evidence"]
                or current["sha256"] != asset["asset_sha256"] or license_record["sha256"] != current["sha256"]):
            raise ValueError("source rights or hash changed")
        doc = reader.document(alias)
        if (doc["source_version_ref"] != family["source_version_ref"] or doc["asset_ref"] != asset["asset_ref"]
                or reader.manifest["assets"][alias]["ir_sha256"] != asset["ir_sha256"]):
            raise ValueError("source revision mismatch")
        first, last = family["physical_pages"]
        source_frame = frame(alias, doc, first, last, doi)
        chosen = next(item for item in source_frame if item["excluded"] is None)
        blocks = {b["id"]: b for b in doc["blocks"]}
        tables[alias] = blocks[TABLE]
        table_keys = [spec["caption"], TABLE, *spec["notes"]]
        positions = [f for key in table_keys for f in fragments(blocks[key])]
        pages = {position["page"] for position in positions}
        page, = pages
        a = [p["bbox"] for p in positions]
        originals[alias] = {
            "path": current["path"], "first": first, "last": last, "page": page, "doi": doi,
            "bbox": [min(b[0] for b in a)-3, min(b[1] for b in a)-3,
                     max(b[2] for b in a)+3, max(b[3] for b in a)+3],
        }
        roles = {spec["context"]: "table_context_and_attribution",
                 spec["figure_caption"]: "linked_figure_caption",
                 spec["caption"]: "table_title", TABLE: "table",
                 **{key: "table_footnote" for key in spec["notes"]}}
        roles.setdefault(chosen["block"], "research_paragraph")
        projected = [projection(doc, block, roles[block["id"]]) for block in doc["blocks"] if block["id"] in roles]
        if any(not first <= f["page"] <= last for b in projected for f in b["fragments"]):
            raise ValueError("Codex input spans outside the fixed pages")
        # The extraction and verification payload does not identify the sampled source anchor.
        payload[alias] = dict(doi=doi, asset_revision=revision, source_version=doc["source_version_ref"]["revision_id"],
                              credit={"source": doi, "license": "CC BY 4.0",
                                      "processing": "local excerpt, IR transcription and cropped table"},
                              blocks=projected)
        contained = [b for b in doc["blocks"] if b["fragments"]
                     and all(first <= f["page"] <= last for f in b["fragments"])]
        audit[alias] = {
            "source_pages": [first, last], "sha256": current["sha256"], "ir_sha256": asset["ir_sha256"],
            "source_frame": source_frame, "selected_anchor": chosen,
            "sent_blocks": [b["id"] for b in projected],
            "reuse_markers": [{"block": b["id"], "pages": sorted({f["page"] for f in b["fragments"]}),
                               "hits": [m.group().lower() for m in REUSE.finditer(b.get("text", ""))],
                               "figure_or_table_credit": any(citation_credit(m) for m in REUSE.finditer(b.get("text", "")))}
                              for b in contained if REUSE.search(b.get("text", ""))],
            "figures": [{"block": b["id"], "caption_ids": b["caption_ids"], "fragments": fragments(b)}
                        for b in contained if b["kind"] == "figure"],
            "row_count": tables[alias]["row_count"] - 1,
            "linked_outside": "A01 related data and external citation closure" if alias == "A01" else "A03 SI",
        }
        raw = (PRIVATE / "k4-reference" / f"{spec['reference']}.json").read_bytes()
        record = json.loads(raw)
        if record["asset"]["asset_ref"] != asset["asset_ref"] or record["source_version_ref"] != doc["source_version_ref"]:
            raise ValueError("directed human source reference revision changed")
        references.append(dict(original_sha256=digest(raw), original=record, layer="directed",
                               primary_eligible=False, reason="suggested values shown before manual comparison"))
    (OUT / "source").mkdir(parents=True, exist_ok=True)
    parser = PRIVATE / "k1-02/native/Scripts/python.exe"
    result = subprocess.run([str(parser), str(Path(__file__).resolve()), "--native"],
                            input=json.dumps(originals).encode(), stdout=subprocess.PIPE, check=True)
    geometry = json.loads(result.stdout)
    for alias, metadata in geometry.items():
        payload[alias]["table_image"] = metadata["crop"]
        audit[alias]["native"] = metadata
    left, right = (short_rows(tables[a]) for a in ("A01", "A03"))
    exact_rows = [[i, j] for i, j in product(left, right) if left[i][0] == right[j][0]]
    numeric_rows = [[i, j] for i, j in product(left, right)
                    if len(left[i][1]) >= 2 and left[i][1] == right[j][1]]
    images = [set(sum(list(geometry[a]["image_hashes"].values()), [])) for a in ("A01", "A03")]
    preflight = {
        "assets": audit, "short_table_pair_count": len(left) * len(right),
        "exact_short_row_collisions": exact_rows, "multi_cell_numeric_collisions": numeric_rows,
        "exact_raster_image_cross_asset_matches": sorted(images[0] & images[1]),
        "reference": {"human_blind_complete_anchors": 0, "prior_directed_fields": sum(
            len(row["original"]["confirmed"]) for row in references)},
    }
    if exact_rows or numeric_rows or images[0] & images[1]:
        raise ValueError("cross-asset reuse candidate requires adjudication before freezing")
    result = {
        "preflight_sha256": save(OUT / "preflight.json", preflight),
        "payload_sha256": save(OUT / "source" / "payload.json",
                              {"protocol": VERSION, "locator_version": reader.manifest["locator_version"],
                               "sources": payload}),
        "reference_sha256": save(OUT / "reference.json", {"primary_human_references": [], "directed": references}),
        "python": sys.executable,
    }
    print(json.dumps(result))


if __name__ == "__main__":
    if sys.argv[1:] == ["--native"]:
        native()
    else:
        prepare()
