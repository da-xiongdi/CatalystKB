"""Recheck registered K4 assets and screen cross-family text reuse without showing content."""

from collections import Counter
from contextlib import closing
from itertools import combinations, product
import json
from pathlib import Path
import re
import unicodedata

from catalystkb.document_ir import DocumentReader, _sha256
from catalystkb.literature import LiteratureRegistry


TEXT_KINDS = {"text", "paragraph", "caption", "footnote", "section_header"}


def shingles(document):
    output = {}
    for block in document["blocks"]:
        if block["kind"] not in TEXT_KINDS:
            continue
        text = unicodedata.normalize("NFKC", block.get("text", "")).casefold()
        words = re.findall(r"\w+", text)
        if len(words) >= 40:
            output[block["id"]] = set(zip(words, words[1:], words[2:], words[3:], words[4:]))
    return output


def scan(families):
    counts = Counter()
    matches = []
    for first, second in combinations(families.values(), 2):
        if not (first["blind"] or second["blind"]):
            continue
        for (left, a), (right, b) in product(first["blocks"].items(), second["blocks"].items()):
            common = len(a & b)
            counts["cross_family_block_pairs"] += 1
            if (common * 100 >= 80 * (len(a) + len(b) - common)
                    or common * 100 >= 90 * min(len(a), len(b))):
                matches.append([left, right])
    return counts["cross_family_block_pairs"], matches


def main():
    cohort_path = Path(__file__).with_name("cohort.json")
    raw = cohort_path.read_bytes()
    cohort = json.loads(raw)
    root = Path.cwd()
    reader = DocumentReader(root, cohort["document_ir_run"])
    if _sha256((reader.folder / "batch.json").read_bytes()) != cohort["ir_batch_sha256"]:
        raise ValueError("frozen IR batch fingerprint changed")
    registry = LiteratureRegistry(root / ".catalystkb/literature")
    config = json.loads((root / ".catalystkb/zotero.json").read_bytes())
    scope = config["collection"] + ("/recursive" if config["recursive"] else "")
    library = config["server_id"] + "/users/0"
    families = {}
    digests = set()
    with closing(registry._connect(write=False)) as db:
        for doi, family in cohort["families"].items():
            family_ref = family["source_version_ref"]
            row = db.execute("""SELECT json_extract(payload, '$.doi') FROM revisions WHERE
                kind='SourceVersion' AND entity_id=? AND revision_id=?""",
                (family_ref["id"], family_ref["revision_id"])).fetchone()
            if row != (doi,):
                raise ValueError("registered DOI changed")
            cohort_family = {"blind": family["role"] == "blind_candidate", "blocks": {}}
            for asset in family["assets"]:
                alias = asset["alias"]
                expected = reader.manifest["assets"][alias]
                if (expected["source_version_ref"] != family_ref
                        or any(expected[k] != asset[k] for k in ("asset_ref", "asset_sha256", "ir_sha256", "role"))
                        or expected.get("main_asset") != asset.get("main_asset")):
                    raise ValueError("cohort lineage differs from registered IR")
                current, = registry.parser_inputs("zotero", library, scope, asset["asset_ref"]["revision_id"])
                if current["sha256"] != asset["asset_sha256"] or current["sha256"] in digests:
                    raise ValueError("original asset fingerprint changed or repeated")
                digests.add(current["sha256"])
                document = reader.document(alias)
                if cohort_family["blind"]:
                    first, last = family["physical_pages"]
                    selected = set(range(first, last + 1))
                    if not selected <= {page["page"] for page in document["pages"]}:
                        raise ValueError("frozen physical page boundary is invalid")
                    tables = [{"block": block["id"], "detected_rows_including_header": block["row_count"],
                               "caption_ids": block["caption_ids"]} for block in document["blocks"]
                              if block["kind"] == "table" and {f["page"] for f in block["fragments"]} <= selected]
                    if tables != family["table_locators"]:
                        raise ValueError("frozen table structure changed")
                cohort_family["blocks"].update(((alias, block), words) for block, words in shingles(document).items())
            families[doi] = cohort_family
    pair_count, matches = scan(families)
    print(json.dumps({"cohort_sha256": _sha256(raw), "assets": len(digests), "initial_families": len(families),
                      "blind_text_screen_block_counts": {doi: len(family["blocks"]) for doi, family in families.items()},
                      "cross_family_block_pairs": pair_count, "suspect_text_reuse": matches}, sort_keys=True))


if __name__ == "__main__":
    main()
