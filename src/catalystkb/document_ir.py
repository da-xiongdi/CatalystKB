"""Build and read the private, versioned K1 Document IR."""
from datetime import datetime, UTC
from hashlib import sha256
from math import isfinite
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from uuid import UUID, uuid4, uuid5
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile

from catalystkb.contracts import Ref, typed
from catalystkb.offline import decode, encoded, is_link

IR_VERSION = "0.2"
LOCATOR_VERSION = "k1-source-1"
ENGINES = {
    "native": ("PyMuPDF 2.2; python-docx 1.2.0", "PDF page text and links; DOCX body blocks"),
    "docling": ("Docling 2.154.0", "PDF CPU/4 threads, table structure, OCR off; DOCX local defaults"),
}
DEFAULT_RUNS = {"native": "20261130T110901-30436", "docling": "20261130T110903-31512"}
BBOX_TOLERANCE_PT = 0.01


def _owned(path, base):
    """Refuse a path outside the project's local state or through a link."""
    if not path.is_relative_to(base) or ".." in path.parts:
        raise ValueError("path outside its recorded directory")
    for parent in (path, *path.parents):
        if is_link(parent):
            raise ValueError("linked state path")
        if parent == base:
            break
    return path


def _atomic(path, data, *, exclusive=False):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(data)
    try:
        if exclusive:
            os.link(temp, path)
        else:
            temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def _sha256(data):
    return sha256(data).hexdigest()


def _digest(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("invalid SHA-256")
    return value


def _parser_output(root, engine, run, alias, expected_hash):
    if not re.fullmatch(r"\d{8}T\d{6}-\d+", run):
        raise ValueError("invalid K1-02 run ID")
    base = root / ".catalystkb"
    folder = base / "k1-02" / "runs" / run / engine
    record = decode(_owned(folder / f"{engine}-{alias}.json", base).read_bytes())
    if (record["engine"], record["run_id"], record["asset"], record["sha256"]) != (
        engine, run, alias, expected_hash
    ) or type(record["exit_code"]) is not int or record["exit_code"] or record["timeout"] is not False:
        raise ValueError("parser run failed or differs from the approved input")
    [output] = record["outputs"]
    path = _owned(folder / alias / "output.json", base)
    if Path(output["path"]) != path.relative_to(root):
        raise ValueError("unexpected parser output path")
    raw = path.read_bytes()
    if (_sha256(raw), len(raw)) != (_digest(output["sha256"]), output["bytes"]):
        raise ValueError("parser output bytes failed fingerprint validation")
    version, config = ENGINES[engine]
    artifacts = root / "artifacts/K1/K1-02"
    provenance = {
        "run_id": run,
        "raw_sha256": output["sha256"],
        "recorded_k1_02_version": version,
        "recorded_k1_02_configuration": config,
        "interpreter": record["interpreter"],
        "reference_lock_sha256": _sha256((artifacts / f"envs/{engine}/uv.lock").read_bytes()),
        "reference_entry_point_sha256": _sha256((artifacts / f"{engine}_extract.py").read_bytes()),
    }
    if engine == "docling":
        provenance["reference_model_manifest_sha256"] = _sha256((artifacts / "model_hashes.json").read_bytes())
    return decode(raw), provenance


def _cohort(root):
    baseline = root / ".catalystkb/k1-02-inputs.json"
    inputs = decode(_owned(baseline, root / ".catalystkb").read_bytes())
    anchors = decode((root / "artifacts/K1/K1-02/anchors.json").read_bytes())["assets"]
    aliases = sorted(anchors)
    if len(inputs) != len(aliases):
        raise ValueError("K1-02 cohort size changed")
    result = {}
    identities = set()
    for alias, item in zip(aliases, inputs, strict=True):
        anchor = anchors[alias]
        asset = typed(Ref.model_validate(item["ref"]), "Asset")
        typed(Ref.model_validate(item["source_version_ref"]), "SourceVersion")
        if asset.id in identities or anchor["sha256"] != item["sha256"] or item["state"] != "available":
            raise ValueError("invalid K1-02 cohort binding")
        identities.add(asset.id)
        result[alias] = (item, anchor)
    return result


def _resolve_input(expected, current):
    if current is None:
        raise ValueError("not selected or absent from the current registry")
    if current["state"] != "available":
        raise ValueError("registered input is unavailable or has changed")
    keys = ("ref", "source_version_ref", "sha256", "size", "content_type")
    if any(expected[key] != current[key] for key in keys) or (
        current["sha256"] != current["approval"]["sha256"]
        or expected["approval"]["role"] != current["approval"]["role"]
    ):
        raise ValueError("current revision differs from the approved K1-02 cohort")


def _reference(item):
    return {
        "asset_ref": item["ref"],
        "source_version_ref": item["source_version_ref"],
        "asset_sha256": _digest(item["sha256"]),
        "role": item["approval"]["role"],
    }


def _convert(current, anchor, parsed):
    from catalystkb.document_docx import convert_docx
    from catalystkb.document_pdf import convert_pdf

    native, docling = parsed["native"], parsed["docling"]
    if native["format"] == "pdf" and current["content_type"] == "application/pdf":
        if docling["origin"]["binary_hash"] != int(current["sha256"][-16:], 16):
            raise ValueError("Docling origin differs from the approved PDF")
        body = convert_pdf(docling, native)
        if len(body["pages"]) != anchor["pages"]:
            raise ValueError("physical PDF page count differs from the cohort baseline")
        return body, "pdf"
    if native["format"] == "docx" and current["content_type"] == (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ):
        source = Path(current["path"])
        body = convert_docx(source)
        if _sha256(source.read_bytes()) != current["sha256"]:
            raise ValueError("OOXML source changed during conversion")
        return body, "docx"
    raise ValueError("unsupported registered format")


def _index_document(document):
    typed(Ref.model_validate(document["source_version_ref"]), "SourceVersion")
    typed(Ref.model_validate(document["asset_ref"]), "Asset")
    _digest(document["asset_sha256"])
    if (document["ir_version"], document["locator_version"]) != (IR_VERSION, LOCATOR_VERSION):
        raise ValueError("unsupported Document IR or locator version")

    pages = {p["page"]: p for p in document["pages"]}
    is_pdf = document["format"] == "pdf"
    if (document["format"] not in {"pdf", "docx"} or is_pdf != bool(pages)
            or list(pages) != list(range(1, len(document["pages"]) + 1))):
        raise ValueError("invalid physical page inventory")

    def check_fragments(fragments):
        for fragment in fragments:
            if not is_pdf:
                if not fragment["part"].startswith("word/") or not fragment["path"]:
                    raise ValueError("invalid OOXML source node locator")
                continue
            page = pages[fragment["page"]]
            if fragment.get("text_basis") == "native_page_text":
                start, end = fragment["charspan"]
                if not 0 <= start < end <= len(page["text"]):
                    raise ValueError("native PDF text locator outside its physical page")
                continue
            x0, y0, x1, y1 = fragment["bbox"]
            if not all(isfinite(v) for v in (x0, y0, x1, y1)) or x0 > x1 or y0 > y1:
                raise ValueError("invalid PDF source box")
            if (x0 < -BBOX_TOLERANCE_PT or y0 < -BBOX_TOLERANCE_PT
                    or x1 > page["width"] + BBOX_TOLERANCE_PT or y1 > page["height"] + BBOX_TOLERANCE_PT):
                raise ValueError("source box outside its physical page")

    blocks = {}
    for block in document["blocks"]:
        block_id = block["id"]
        if not isinstance(block_id, str) or not block_id or block_id in blocks:
            raise ValueError("duplicate or invalid stable block ID")
        check_fragments(block["fragments"])
        for cell in block.get("cells", []):
            check_fragments(cell.get("fragments", []))
        blocks[block_id] = block
    for page in pages.values():
        for block in page.get("text_anchors", []):
            if block["id"] in blocks:
                raise ValueError("duplicate native text anchor")
            check_fragments(block["fragments"])
            blocks[block["id"]] = block
    return pages, blocks


def _native_probes(body, anchor):
    """Retain fixed SI link and footnote text probes at exact native locations."""
    for probe in anchor["anchors"]:
        if "page" not in probe or probe["kind"] not in {"si", "si-link", "footnote"}:
            continue
        page = body["pages"][probe["page"] - 1]
        if probe["kind"] == "si-link":
            for link in page["links"]:
                if re.search(probe["pattern"], link.get("uri") or "", re.IGNORECASE):
                    link["si_probe"] = probe["id"]
                    link["target_status"] = "link_only"
            continue
        lines = list(re.finditer(r"[^\r\n]+", page["text"]))
        for index, line in enumerate(lines):
            if not re.search(probe["pattern"], line[0], re.IGNORECASE):
                continue
            start = line.start()
            end = line.end()
            if probe.get("next") and index + 1 < len(lines):
                end = lines[index + 1].end()
            page.setdefault("text_anchors", []).append({
                "id": f"native:{probe['id']}:{index + 1}",
                "kind": "footnote_probe" if probe["kind"] == "footnote" else "si_mention",
                "association_status": "unresolved",
                "text": page["text"][start:end],
                "fragments": [{"page": page["page"], "charspan": [start, end], "text_basis": "native_page_text"}],
            })


def _table_probe_limits(body, anchor):
    for probe in anchor["anchors"]:
        if probe["kind"] != "table" or "page" not in probe or "rows" not in probe:
            continue
        tables = [
            block for block in body["blocks"] if block["kind"] == "table"
            and any(fragment["page"] == probe["page"] for fragment in block["fragments"])
        ]
        if len(tables) != 1:
            continue
        table = tables[0]
        if (table["row_count"], table["column_count"]) != (probe["rows"], probe["cols"]):
            limit = {"code": "table_shape_differs_from_probe", "probe": probe["id"],
                     "expected_shape": [probe["rows"], probe["cols"]]}
            table["review_limit"] = limit
            body["diagnostics"]["issues"].append(limit | {"block_id": table["id"]})


def build_batch(root, registry, scope, runs):
    """Convert every pinned asset, keeping per-asset failures and successful siblings."""
    cohort = _cohort(root)
    selection = {(item["item_key"], item["attachment_key"]) for item, _ in cohort.values()}
    current = {
        (item["item_key"], item["attachment_key"]): item
        for item in registry.parser_inputs(*scope, isolate=True, selection=selection)
    }
    base = _owned(root / ".catalystkb/k1-03", root / ".catalystkb")
    run = uuid4().hex
    folder = base / run
    folder.mkdir(parents=True)
    entries = {
        alias: _reference(expected) | {"state": "pending"} | (
            {"main_asset": anchor["parent_asset"]} if "parent_asset" in anchor else {}
        )
        for alias, (expected, anchor) in cohort.items()
    }
    manifest = {
        "run_id": run,
        "built_at": datetime.now(UTC).isoformat(),
        "ir_version": IR_VERSION,
        "locator_version": LOCATOR_VERSION,
        "project_interpreter": sys.executable,
        "project_lock_sha256": _sha256((root / "uv.lock").read_bytes()),
        "registry_cohort_sha256": _sha256((root / ".catalystkb/k1-02-inputs.json").read_bytes()),
        "baseline_anchors_sha256": _sha256((root / "artifacts/K1/K1-02/anchors.json").read_bytes()),
        "implementation_sha256": {
            name: _sha256((root / f"src/catalystkb/{name}.py").read_bytes())
            for name in ("document_ir", "document_pdf", "document_docx", "literature")
        },
        "asset_count": len(entries),
        "ready": 0,
        "state": "in_progress",
        "assets": entries,
    }
    batch_file = folder / "batch.json"
    _atomic(batch_file, encoded(manifest))
    failures = (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError,
                ParseError, BadZipFile, RuntimeError)
    for alias, (expected, anchor) in cohort.items():
        parent = anchor.get("parent_asset")
        entry = entries[alias]
        phase = "registry"
        try:
            item = current.get((expected["item_key"], expected["attachment_key"]))
            _resolve_input(expected, item)
            if parent:
                parent_item, _ = cohort[parent]
                if (parent_item["source_version_ref"] != item["source_version_ref"]
                        or parent_item["approval"]["role"] != "main" or entry["role"] != "si"):
                    raise ValueError("registered main/SI relation does not close")
            elif entry["role"] == "si":
                raise ValueError("approved SI has no configured main asset")

            parsed = {}
            provenance = {}
            for engine in ENGINES:
                phase = engine
                parsed[engine], provenance[engine] = _parser_output(root, engine, runs[engine], alias, item["sha256"])
            phase = "conversion"
            body, kind = _convert(item, anchor, parsed)
            _native_probes(body, anchor)
            _table_probe_limits(body, anchor)
            phase = "IR validation"
            document = body | _reference(item) | {
                "ir_version": IR_VERSION,
                "locator_version": LOCATOR_VERSION,
                "asset": alias,
                "format": kind,
            }
            if parent:
                document["main_asset"] = parent
            _index_document(document)
            data = encoded(document)
            phase = "IR write"
            _atomic(folder / f"{alias}.json", data)
            entry.update(state="ready", ir_sha256=_sha256(data), parsers=provenance,
                         physical_pages=len(body["pages"]), blocks=len(body["blocks"]),
                         diagnostics=body["diagnostics"])
            manifest["ready"] += 1
        except failures as exc:
            entry.update(state="isolated", failed_at=phase, failure=type(exc).__name__)
            # Details are private parser/validation diagnostics. No document text goes to stdout.
            _atomic(folder / f"{alias}.error.json", encoded({"stage": phase, "error": str(exc)}))
        except KeyboardInterrupt:
            entry.update(state="interrupted", failed_at=phase)
            manifest["state"] = "interrupted"
            manifest["ready"] = sum(asset["state"] == "ready" for asset in entries.values())
            _atomic(batch_file, encoded(manifest))
            raise
        _atomic(batch_file, encoded(manifest))
    manifest["state"] = "finished"
    _atomic(batch_file, encoded(manifest))
    return manifest


class DocumentReader:
    """Inspect an immutable private run and address evidence by stable locator."""

    def __init__(self, root, run):
        if not re.fullmatch(r"[0-9a-f]{32}", run):
            raise ValueError("invalid Document IR run ID")
        self.root = root
        self.folder = root / ".catalystkb/k1-03" / run
        self.manifest = decode(self._file("batch.json").read_bytes())
        if (self.manifest["run_id"], self.manifest["ir_version"], self.manifest["locator_version"]) != (
            run, IR_VERSION, LOCATOR_VERSION
        ):
            raise ValueError("invalid IR manifest")
        assets = self.manifest["assets"]
        if (self.manifest["asset_count"] != len(assets)
                or self.manifest["ready"] != sum(e["state"] == "ready" for e in assets.values())):
            raise ValueError("inconsistent IR manifest asset counts")

    @property
    def complete(self):
        return self.manifest["state"] == "finished" and self.manifest["ready"] == self.manifest["asset_count"]

    def _file(self, name):
        return _owned(self.folder / name, self.root / ".catalystkb")

    def document(self, asset):
        if not re.fullmatch(r"A\d{2}", asset) or asset not in self.manifest["assets"]:
            raise ValueError("unknown K1 asset alias")
        entry = self.manifest["assets"][asset]
        if entry["state"] != "ready":
            raise ValueError("asset was isolated in this run")
        raw = self._file(f"{asset}.json").read_bytes()
        if _sha256(raw) != _digest(entry["ir_sha256"]):
            raise ValueError("Document IR fingerprint mismatch")
        document = decode(raw)
        if document["asset"] != asset or any(document[k] != entry[k] for k in (
            "asset_ref", "source_version_ref", "asset_sha256", "role"
        )) or document.get("main_asset") != entry.get("main_asset"):
            raise ValueError("Document IR source binding mismatch")
        _index_document(document)
        return document

    def context(self, asset, *, page=None, kind=None):
        document = self.document(asset)
        pages, blocks = _index_document(document)
        if page is not None:
            if page not in pages:
                raise ValueError("unknown physical PDF page")
            document["pages"] = [pages[page]]
            blocks = {key: b for key, b in blocks.items() if any(
                f.get("page") == page for f in b["fragments"]
            )}
        if kind is not None:
            blocks = {key: block for key, block in blocks.items() if block["kind"] == kind}
        document["blocks"] = [block for block in blocks.values() if not block["id"].startswith("native:")]
        document["registered_si"] = [
            {"asset": alias, "state": entry["state"], "asset_ref": entry["asset_ref"]}
            for alias, entry in self.manifest["assets"].items()
            if entry.get("main_asset") == asset
        ]
        return document

    def evidence(self, asset, block, *, cell=None):
        document = self.document(asset)
        pages, blocks = _index_document(document)
        for page in pages.values():
            for link in page["links"]:
                if link["link_id"] != block:
                    continue
                blocks[block] = link | {
                    "id": block,
                    "kind": "link",
                    "fragments": [{"page": page["page"], "bbox": link["bbox"]}] if "bbox" in link else [],
                }
        if block not in blocks:
            raise ValueError("unknown block ID")
        owner = blocks[block]
        selected = owner
        if cell is not None:
            row, column = cell
            matches = [c for c in selected.get("cells", []) if (
                c["row"] <= row < c["row"] + c["row_span"]
                and c["column"] <= column < c["column"] + c["column_span"]
            )]
            if len(matches) != 1:
                raise ValueError("unknown or ambiguous table cell")
            selected = matches[0]
        fragments = selected.get("fragments") or blocks[block]["fragments"]
        if not fragments:
            raise ValueError("no source locator for this evidence")
        cell_origin = [selected["row"], selected["column"]] if cell is not None else None
        identity = [document["locator_version"], block, cell_origin]
        anchor_type = ("table" if cell is not None or selected.get("kind") == "table" else
                       "figure" if selected.get("kind") == "figure" else "text")
        response = {
            "evidence_id": str(uuid5(UUID(document["asset_ref"]["revision_id"]), encoded(identity).decode())),
            "asset": asset,
            "asset_ref": document["asset_ref"],
            "source_version_ref": document["source_version_ref"],
            "asset_sha256": document["asset_sha256"],
            "locator_version": document["locator_version"],
            "block_id": block,
            "cell": cell,
            "fragments": [
                f | ({"physical_page": f["page"], "anchor_type": anchor_type} if "page" in f
                     else {"anchor_type": "non_pdf"})
                for f in fragments
            ],
            "locator_grain": "cell" if cell is not None and selected.get("fragments") else "block",
            "evidence": selected,
        }
        if "review_limit" in owner:
            response["review_limit"] = owner["review_limit"]
        return response


def compare_replay(first, second):
    """Compare exact structure/content and original PDF geometry at declared tolerance."""
    def equal(left, right, coordinate=False):
        if type(left) is not type(right):
            return coordinate and type(left) in (int, float) and type(right) in (int, float) and (
                abs(left - right) <= BBOX_TOLERANCE_PT
            )
        if isinstance(left, dict):
            return left.keys() == right.keys() and all(
                equal(left[key], right[key], coordinate or key in {"bbox", "original_bbox"})
                for key in left
            )
        if isinstance(left, list):
            return len(left) == len(right) and all(equal(a, b, coordinate) for a, b in zip(left, right))
        if coordinate and type(left) in (int, float):
            return abs(left - right) <= BBOX_TOLERANCE_PT
        return left == right

    assets = first.manifest["assets"]
    if assets.keys() != second.manifest["assets"].keys():
        raise ValueError("IR replay asset inventory differs")
    result = {}
    for asset, entry in assets.items():
        other = second.manifest["assets"][asset]
        ready = entry["state"] == other["state"] == "ready"
        result[asset] = {
            "states": [entry["state"], other["state"]],
            "byte_identical": ready and entry["ir_sha256"] == other["ir_sha256"],
            "within_tolerance": ready and equal(first.document(asset), second.document(asset)),
        }
    return result


def materialize_image(reader, registry, scope, asset, block, fragment_index, output):
    """Write a local PDF figure crop or original embedded OOXML image."""
    evidence = reader.evidence(asset, block)
    figure = evidence["evidence"]
    if figure["kind"] != "figure" or not 0 <= fragment_index < len(evidence["fragments"]):
        raise ValueError("figure locator or fragment index is unavailable")
    revision = evidence["asset_ref"]["revision_id"]
    [item] = registry.parser_inputs(*scope, revision)
    if any(evidence[key] != value for key, value in _reference(item).items() if key != "role"):
        raise ValueError("figure source revision no longer matches")
    raw = Path(item["path"]).read_bytes()
    if _sha256(raw) != evidence["asset_sha256"]:
        raise ValueError("figure source bytes changed while being read")
    source = evidence["fragments"][fragment_index]
    private = reader.root / ".catalystkb"
    output = _owned(output.absolute(), private)
    if output.exists() or output.is_relative_to(private / "literature") or output.is_relative_to(
        private / "k1-02"
    ) or output.is_relative_to(private / "k1-03"):
        raise ValueError("choose a fresh local figure output path outside the evidence stores")
    if "page" in source:
        python = _owned(private / "k1-02/native/Scripts/python.exe", private)
        script = reader.root / "artifacts/K1/K1-03/render_pdf_evidence.py"
        page = reader.document(asset)["pages"][source["page"] - 1]
        arguments = [source["page"], page["width"], page["height"], *source["bbox"]]
        try:
            result = subprocess.run([str(python), "-I", str(script), *map(str, arguments)],
                                    input=raw, capture_output=True, timeout=60)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("local PDF figure rendering timed out") from exc
        if result.returncode or not result.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("PDF figure cannot be rendered at its physical locator")
        data = result.stdout
        suffix = ".png"
    else:
        part = figure.get("image_part")
        if not part or not _media_part(part):
            raise ValueError("OOXML figure has no supported internal image")
        from io import BytesIO
        with ZipFile(BytesIO(raw)) as package:
            data = package.read(part)
        suffix = Path(part).suffix.lower()
    if output.suffix.lower() != suffix:
        raise ValueError(f"image output must have the {suffix} extension")
    _atomic(output, data, exclusive=True)
    return {key: evidence[key] for key in ("asset", "asset_ref", "asset_sha256", "block_id")} | {
        "source_fragment": source, "image_sha256": _sha256(data), "bytes": len(data),
    }


def _media_part(part):
    return bool(re.fullmatch(r"word/media/[^/\\]+\.(?:png|jpe?g|gif|bmp|tiff?|webp|svg|emf|wmf)",
                             part, flags=re.IGNORECASE))
