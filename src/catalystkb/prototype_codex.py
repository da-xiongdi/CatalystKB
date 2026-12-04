"""Prepare and replay private Codex research tasks against the frozen M2 payload."""
import argparse
from pathlib import Path
import re

from catalystkb.document_ir import DocumentReader, _atomic, _owned, _sha256
from catalystkb.offline import decode, encoded
from catalystkb.prototype_payload import request_fragments
from catalystkb.prototype_responses import (
    K3_COVERAGE, K3_SCOPED, Census, Pilot, build_request, coverage_policy, lock_census, public_check, source_inventory,
    validate_result,
)


VERSION = "0.2-codex-pilot"
COVERAGE_VERSION = "0.3-codex-pilot"
SCOPED_VERSION = "0.4-codex-pilot"
MANIFEST = "1fdeb9caeb3daccad1b688ad800288b31778c98f6c65d6ad4d25f038f8c8692e"
K4_PAYLOAD_SHA256 = "c65df8dbc5fe6cbcea4997e1f9a4bc2234030337228cd6da34daf564b70f86a4"
A05_IR_RUN = "0782f674a8924f9ab965f64e58c5c085"
A05_IR_SHA256 = "0753a2cb05d745eebeab379b3275eff8e9681c1d588abd0ea7a7e7f54fab21ce"
A05_PAYLOAD_SHA256 = "b0503896949835c5b8f870938f46bee7e7653240c1d5d869b7e8922895cb08f2"
POLICIES = {VERSION: None, COVERAGE_VERSION: K3_COVERAGE, SCOPED_VERSION: K3_SCOPED}
STAGES = {"extract": "extract", "align": "extract", "census": "census", "verify": "verify", "correct": "correct", "reverify": "verify",
          "correct2": "correct", "reverify2": "verify"}
REVIEW_GUIDE = (
    " An independent review may find a correctly recorded unknown to be supported. Keep that unknown in the "
    "authoritative candidate revision. Mark unresolved when you cannot adjudicate a substantive assertion. "
    "Evaluate numeric conditions and metric definitions independently from labels, and flag omitted items even "
    "when every existing candidate is supported. Save a brief separate audit for material issues and residual "
    "unknowns using fragment IDs, with no source outside this payload."
)
EXTRACTION_GUIDES = {
    "k2": " Include each experimental stability group with reported metric values, duration and limitations. "
          "Use separate candidates for distinguishable subjects. Mark unknown metric basis, precise sampling "
          "time, identity links and characterization availability. An SI performance row remains performance.",
    "k3": " Include substantive stability, negative, explanatory and scope comparison claims where supported. "
          "A caption may serve as context. Keep proposed interpretations, author comparisons and cited work "
          "distinct. Preserve uncertainty and unusual literal wording in the source.",
}


def a05_projection(root):
    reader = DocumentReader(root, A05_IR_RUN)
    if reader.manifest["assets"]["A05"]["ir_sha256"] != A05_IR_SHA256:
        raise ValueError("A05 holdout IR fingerprint mismatch")
    document = reader.context("A05", page=3)
    native = document["pages"][0]["text"]
    fragments = {}
    for block, start, end, native_start, native_end in (
        ("#/texts/45", 335, 618, 641, 928),
        ("#/texts/49", 0, 141, 1828, 1969),
    ):
        proof = reader.evidence("A05", block)
        if not any(f["physical_page"] == 3 and f["charspan_basis"] == "original_text"
                   and f["charspan"][0] <= start < end <= f["charspan"][1] for f in proof["fragments"]):
            raise ValueError("A05 holdout span is outside the approved physical page")
        quote = proof["evidence"]["original_text"][start:end]
        native_quote = " ".join(native[native_start:native_end].split())
        if native_quote.replace("–", "-") != quote:
            raise ValueError("A05 holdout span differs from the native text layer")
        fragments[block] = {
            "asset": "A05", "page": 3, "block": block, "row": None, "text": quote,
            "record_id": proof["evidence_id"], "original_text_span": [start, end],
            "native_page_text_span": [native_start, native_end],
        }
    return {"source_version": document["source_version_ref"],
            "lineage": {"A05": {"asset_ref": {"revision_id": document["asset_ref"]["revision_id"]}}},
            "fragments": fragments}


def frozen_k4_prose(root, family):
    if family == "A05":
        manifest = a05_projection(root)
        digest = _sha256(encoded(manifest))
        if digest != A05_PAYLOAD_SHA256:
            raise ValueError("A05 holdout payload fingerprint mismatch")
        return manifest, digest
    path = _owned(root / ".catalystkb/k4-02/source/payload.json", root / ".catalystkb")
    raw = path.read_bytes()
    if _sha256(raw) != K4_PAYLOAD_SHA256 or family not in {"A01", "A03"}:
        raise ValueError("K4 task requires the specifically authorized frozen projection")
    source = decode(raw)["sources"][family]
    fragments = {}
    for block in source["blocks"]:
        if "text" not in block:
            continue
        block_id = block["id"]
        pages = sorted({fragment["page"] for fragment in block["fragments"]})
        fragments[block_id] = {"asset": family, "page": pages[0] if len(pages) == 1 else pages,
                               "block": block_id, "row": None, "text": block["text"],
                               "record_id": block["evidence_id"]}
    manifest = {"source_version": source["source_version"],
                "lineage": {family: {"asset_ref": {"revision_id": source["asset_revision"]}}},
                "fragments": fragments}
    return manifest, _sha256(encoded(manifest))


class CodexPilot:
    def __init__(self, root, run=None, k4_source=None):
        self.root = root
        self.folder = root / ".catalystkb/m2-codex"
        if run is not None:
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", run):
                raise ValueError("invalid Codex pilot run label")
            self.folder = self.folder / "runs" / run
        if k4_source and run is None:
            raise ValueError("K4 tasks require an independent run label")
        self.manifest, self.digest = frozen_k4_prose(root, k4_source) if k4_source else Pilot(root).manifest()
        self.family = k4_source or "M2"
        if not k4_source and self.digest != MANIFEST:
            raise ValueError("Codex task requires the specifically authorized frozen manifest")

    def path(self, name):
        return _owned(self.folder / name, self.root / ".catalystkb")

    def census_lock(self, *, seal=False):
        census = self.replay("k3", "census")
        lock = {key: value for key, value in census.items() if key not in {"result", "check"}}
        lock["claims"] = [{key: value for key, value in item.items() if key not in {"quote", "reason"}}
                          for item in census["check"]["claim_evidence"]]
        lock["unchecked"] = len(census["check"]["unchecked"])
        path = self.path("k3-census.lock.json")
        raw = encoded(lock)
        if seal:
            try:
                _atomic(path, raw, exclusive=True)
            except FileExistsError:
                pass
        if path.read_bytes() != raw:
            raise ValueError("original source census differs from its lock")
        return census

    def initial_at_review(self, channel):
        """Resolve the initial candidate that was actually staged for independent review."""
        steps = ("align", "extract") if self.path(f"{channel}-align.result.json").is_file() else ("extract",)
        verify_task = self.path(f"{channel}-verify.task.json")
        if not verify_task.is_file():
            return self.replay(channel, steps[0])
        expected = decode(verify_task.read_bytes())["parents"][0]
        for step in steps:
            try:
                candidate = self.replay(channel, step)
            except (OSError, ValueError, KeyError, TypeError, IndexError):
                continue
            if candidate["revision_sha256"] == expected:
                return candidate
        raise ValueError("initial candidate fingerprint mismatch")

    def prepare(self, channel, step):
        if self.family == "A05" and channel != "k3":
            raise ValueError("A05 holdout tasks are limited to K3")
        stage = STAGES[step]
        task_path = self.path(f"{channel}-{step}.task.json")
        if stage == "census":
            if channel != "k3":
                raise ValueError("original claim census is a K3 task")
            task = {
                "version": SCOPED_VERSION, "manifest_sha256": self.digest, "channel": channel, "step": step,
                "parents": [], "instructions": ("Source-only census. Mark exact unique verbatim claim and condition "
                                                  "quotes, scope, origin, stance and any unchecked areas. Use only source."),
                "payload": {"family": self.family, "source": request_fragments(self.manifest)},
                "schema": Census.model_json_schema(),
            }
            self.add_holdout_locations(task["payload"])
            return task, None
        coverage = coverage_policy(channel, stage)
        if self.family != "A05" and task_path.is_file():
            coverage = POLICIES[decode(task_path.read_bytes())["version"]]
        parents = []
        prior = None
        if step == "align":
            initial_task, _ = self.prepare(channel, "extract")
            raw = self.path(f"{channel}-extract.task.json").read_bytes()
            if raw != encoded(initial_task):
                raise ValueError("original Codex extraction task fingerprint mismatch")
            output = self.path(f"{channel}-extract.result.json").read_bytes()
            parents = [{"revision_sha256": revision(raw, output, [])}]
        elif stage == "verify":
            if step == "verify":
                prior = self.initial_at_review(channel)
            else:
                prior = self.replay(channel, "correct2" if step == "reverify2" else "correct")
            parents = [prior]
            if coverage == K3_SCOPED:
                census = self.census_lock()
                parents.append(census)
                prior = prior | {"census_unchecked": census["check"]["unchecked"]}
                if step == "verify":
                    prior["source_inventory"] = census["check"]["claim_evidence"]
            if coverage and step != "verify":
                baseline = self.replay(channel, "reverify" if step == "reverify2" else "verify")
                prior = prior | {"source_inventory": source_inventory(self.manifest, baseline, coverage)}
        elif stage == "correct":
            if step == "correct2":
                extraction = self.replay(channel, "correct")
                review = self.replay(channel, "reverify")
            else:
                extraction = self.initial_at_review(channel)
                review = self.replay(channel, "verify")
            prior = {"extract": extraction, "verify": review}
            parents = [extraction, review]
        request = decode(build_request(self.manifest, channel, stage, prior, coverage=coverage))
        guidance = REVIEW_GUIDE if stage == "verify" else EXTRACTION_GUIDES[channel]
        task = {
            "version": SCOPED_VERSION if coverage == K3_SCOPED else COVERAGE_VERSION if coverage else VERSION,
            "manifest_sha256": self.digest, "channel": channel, "step": step,
            "parents": [parent["revision_sha256"] for parent in parents],
            "instructions": request["instructions"] + guidance,
            "payload": decode(request["input"]), "schema": request["text"]["format"]["schema"],
        }
        self.add_holdout_locations(task["payload"])
        return task, prior

    def add_holdout_locations(self, payload):
        if self.family == "A05":
            payload["revisions"] = {"A05": self.manifest["lineage"]["A05"]["asset_ref"]["revision_id"]}
            payload["original_text_spans"] = {
                block: item["original_text_span"] for block, item in self.manifest["fragments"].items()
            }

    def stage(self, channel, step):
        task, _ = self.prepare(channel, step)
        raw = encoded(task)
        path = self.path(f"{channel}-{step}.task.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            _atomic(path, raw, exclusive=True)
        except FileExistsError:
            if path.read_bytes() != raw:
                raise ValueError("Codex task differs from frozen task") from None
        return {"task_sha256": _sha256(raw), "bytes": len(raw), "fragments": len(task["payload"]["source"])}

    def replay(self, channel, step):
        task, prior = self.prepare(channel, step)
        raw = self.path(f"{channel}-{step}.task.json").read_bytes()
        if raw != encoded(task):
            raise ValueError("Codex task fingerprint mismatch")
        output = self.path(f"{channel}-{step}.result.json").read_bytes()
        result = decode(output)
        if step == "census":
            if result["family"] != self.family:
                raise ValueError("census family mismatch")
            check = lock_census(self.manifest, result)
        else:
            check = validate_result(self.manifest, channel, STAGES[step], result, prior,
                                    coverage=POLICIES[task["version"]])
        link = {"task_sha256": _sha256(raw), "result_sha256": _sha256(output), "parents": task["parents"]}
        return link | {"revision_sha256": revision(raw, output, task["parents"]), "check": check, "result": result}


def revision(task, output, parents):
    return _sha256(encoded({"task_sha256": _sha256(task), "result_sha256": _sha256(output), "parents": parents}))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage", "seal", "replay"))
    parser.add_argument("channel", choices=("k2", "k3"))
    parser.add_argument("step", choices=STAGES)
    parser.add_argument("--run", help="Separate a new staged run from archived task files")
    parser.add_argument("--k4-source", choices=("A01", "A03", "A05"), help="Use approved frozen prose for a named K3 run")
    args = parser.parse_args(argv)
    try:
        if args.k4_source and args.channel != "k3":
            raise ValueError("K4 prose tasks are limited to K3")
        pilot = CodexPilot(Path.cwd(), args.run, args.k4_source)
        if args.action == "stage":
            report = pilot.stage(args.channel, args.step)
        else:
            if args.action == "seal" and (args.channel, args.step) != ("k3", "census"):
                raise ValueError("only the source-only K3 census can be sealed")
            report = pilot.census_lock(seal=True) if args.action == "seal" else pilot.replay(args.channel, args.step)
            report.pop("result")
            report["check"] = public_check(report["check"])
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        parser.exit(1, "Codex pilot task, revision or evidence validation failed\n")
    print(encoded(report).decode().strip())
    return 2 if report.get("check", {}).get("failed") else 0


if __name__ == "__main__":
    raise SystemExit(main())
