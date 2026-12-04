"""Replay the A01 native PDF geometry inside the authorized table and note."""

import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / ".catalystkb"
OUT = PROJECT / "k4-03"


def native():
    import pymupdf

    request = json.loads(sys.stdin.buffer.read())
    response = {}
    with pymupdf.open(request["path"]) as doc:
        page = doc[request["page"] - 1]
        for role, region in request["regions"].items():
            word_boxes = []
            # The original crop is fixed. A small pad avoids clipping a boundary glyph.
            clip = pymupdf.Rect(region) + (-1, -1, 1, 1)
            for x0, y0, x1, y1, text, *_ in page.get_text("words", clip=clip):
                word_boxes.append({"text": text, "bbox": [x0, y0, x1, y1]})
            response[role] = sorted(word_boxes, key=lambda word: (word["bbox"][1], word["bbox"][0]))
    print(json.dumps(response, ensure_ascii=True))


def prepare():
    from catalystkb.document_ir import _atomic, _sha256
    from catalystkb.literature import LiteratureRegistry
    from catalystkb.offline import decode, encoded

    folder = Path(__file__).resolve().parent
    config = decode((folder.parent / "K4-02/evaluation_config.json").read_bytes())
    source = PROJECT / "k4-02/source/payload.json"
    raw = source.read_bytes()
    if _sha256(raw) != config["payload_sha256"]:
        raise ValueError("frozen K4 payload changed")
    asset = decode(raw)["sources"]["A01"]
    cohort = decode((folder.parent / "K4-01/cohort.json").read_bytes())
    entry, = cohort["families"][asset["doi"]]["assets"]
    if entry["asset_ref"]["revision_id"] != asset["asset_revision"]:
        raise ValueError("A01 asset revision changed")
    zotero = decode((PROJECT / "zotero.json").read_bytes())
    registry = LiteratureRegistry(PROJECT / "literature")
    files = registry.parser_inputs("zotero", zotero["server_id"] + "/users/0",
                                   zotero["collection"] + ("/recursive" if zotero["recursive"] else ""),
                                   asset["asset_revision"])
    file, = files
    if file["sha256"] != entry["asset_sha256"]:
        raise ValueError("A01 original fingerprint changed")
    blocks = {block["id"]: block for block in asset["blocks"]}
    table = blocks["#/tables/0"]
    table_fragment, = table["fragments"]
    image = asset["table_image"]
    crop = PROJECT / "k4-02/source" / image["file"]
    if _sha256(crop.read_bytes()) != image["sha256"]:
        raise ValueError("A01 frozen crop changed")
    request = {"path": file["path"], "page": table_fragment["page"], "regions": {
        "table": table_fragment["bbox"], "crop": image["bbox"],
    }}
    python = PROJECT / "k1-02/native/Scripts/python.exe"
    proc = subprocess.run([python, Path(__file__).resolve(), "--native"], input=encoded(request),
                          stdout=subprocess.PIPE, check=True)
    payload = encoded({
        "asset_revision": asset["asset_revision"], "source_revision": asset["source_version"],
        "source_payload_sha256": _sha256(raw), "page": table_fragment["page"],
        "table_block": table["id"], "table_evidence_id": table["evidence_id"],
        "table_bbox": table_fragment["bbox"], "crop_sha256": image["sha256"],
        "words": decode(proc.stdout),
    })
    file = OUT / "a01-native-grid.json"
    if file.exists() and file.read_bytes() != payload:
        raise ValueError("native geometry replay differs from previous run")
    if not file.exists():
        _atomic(file, payload, exclusive=True)
    print(_sha256(payload))


if __name__ == "__main__":
    if sys.argv[1:] == ["--native"]:
        native()
    else:
        prepare()
