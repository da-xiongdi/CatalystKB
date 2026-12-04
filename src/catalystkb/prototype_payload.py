"""Freeze the approved pilot slice without copying paths or full source blocks into requests."""
from catalystkb.document_ir import DocumentReader, _sha256
from catalystkb.offline import encoded
from catalystkb.prototype import SI_BODY, TABLE_3, TABLE_3_CAPTION, SourceSlice, probe_rows


VERSION = "0.2-responses-pilot"
LICENSES = {
    "A04": ("be41e17868ddae3f7b3af8bbb74be8da2bd970a084261375346fc6a2ac61d396",
            "10.1098/rsos.221213"),
    "A02": ("8cb2d93282eea9a847d67f445e638a199b540dabc12c264e783f535f089dbb2b",
            "10.6084/m9.figshare.23504911.v1"),
}


def freeze_payload(root, ir_run):
    source = SourceSlice(DocumentReader(root, ir_run))
    # Retain the already reviewed table shape, same-label rows and footnote association probes.
    probe_rows(source)
    lineage = source.lineage()
    for asset, (digest, _) in LICENSES.items():
        if lineage[asset]["asset_sha256"] != digest:
            raise ValueError("unlicensed source revision for pilot")

    fragments = {}

    def add(alias, asset, block, page=None, *, row=None, columns=0):
        cells = (None,) if row is None else tuple((row, col) for col in range(columns))
        keys = [source.locate(asset, block, cell) for cell in cells]
        for key in keys:
            pages = {f.get("physical_page") for f in source.evidence[key]["fragments"]}
            if pages != (set(page) if isinstance(page, tuple) else {page}):
                raise ValueError("pilot evidence moved outside the selected pages")
        values = [source.text(key) for key in keys]
        payload = values[0] if row is None else values
        fragments[alias] = {
            "asset": asset, "page": list(page) if isinstance(page, tuple) else page,
            "block": block, "row": row, "text": payload,
            "sha256": _sha256(encoded(payload)), "bytes": len(encoded(payload)),
            "evidence_ids": keys, "record_id": source.record_id(keys[0]),
        }

    add("tc", "A04", TABLE_3_CAPTION, 11)
    for row in (0, 1, 2, 17):
        add(f"t{row}", "A04", TABLE_3, 11, row=row, columns=9)
    for row in (0, 1):
        add(f"c{row}", "A04", "#/tables/0", 4, row=row, columns=5)
    add("ca", "A04", "#/texts/91", 4)
    add("st", "A04", "#/texts/554", (11, 12))
    add("sc", "A02", f"{SI_BODY}/w:p[8]")
    for row in (0, 1):
        add(f"s{row}", "A02", f"{SI_BODY}/w:tbl[1]", row=row, columns=5)
    add("sp", "A02", f"{SI_BODY}/w:p[6]")

    return {
        "version": VERSION, "ir_run": ir_run, "source": source.source, "lineage": lineage,
        "licenses": {alias: {"license": "CC BY 4.0", "doi": doi}
                     for alias, (_, doi) in LICENSES.items()},
        "fragments": fragments,
    }


def request_fragments(manifest):
    """Export only the approved text and path-free source locator projection."""
    return {
        alias: [item["asset"], item["page"], item["block"].removeprefix(SI_BODY + "/"), item["row"], item["text"]]
        for alias, item in manifest["fragments"].items()
    }
