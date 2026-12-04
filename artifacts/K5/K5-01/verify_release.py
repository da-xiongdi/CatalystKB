"""Replay the approved package through the CLI and exercise isolated failures."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid5

from catalystkb import release_inputs, release_local
from catalystkb.cli import main
from catalystkb.document_ir import _atomic, _owned
from catalystkb.offline import decode, encoded, fingerprint
from catalystkb.quality_review import decide


ROOT = Path.cwd()
PRIVATE = ROOT / ".catalystkb/k5-01"
OLD = ROOT / "artifacts/K0/K0-03/preview-final/package"


def invoke(*args, succeeds=True):
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
        status = main(["release", *map(str, args)])
    if status != (0 if succeeds else 1):
        raise ValueError(f"Unexpected release CLI status for {args[0]}: {err.getvalue()}")
    return json.loads(out.getvalue() if succeeds else err.getvalue())


def revise_manifest(package):
    path = package / "manifest.json"
    value = decode(path.read_bytes())
    value.pop("release_id")
    for entry in value["files"]:
        if (package / entry["path"]).exists():
            entry.update(fingerprint((package / entry["path"]).read_bytes()))
    # Change the identity as well as hashes; an unauthorized projection must still be refused.
    value["release_id"] = str(release_local.identity("release", release_local.digest(value)))
    path.write_bytes(encoded(value))


def replace_line(file, match, transform):
    rows = [decode(line) for line in file.read_bytes().splitlines()]
    selected = next(row for row in rows if match(row))
    transform(selected)
    file.write_bytes(b"".join(encoded(row) for row in rows))


def run_failures(package, tmp):
    bad = {}

    def measure(row):
        row["payload"]["fields"]["quantity"]["raw_literal"] = "0"

    def stale(row):
        row["payload"]["target_ref"]["revision_id"] = str(uuid5(NAMESPACE_URL, "obsolete-reviewed-revision"))

    mutations = {
        "changed_value_with_rehashed_manifest":
            lambda p: replace_line(p / "observations.jsonl", lambda _: True, measure),
        "wrong_review_revision_with_rehashed_manifest":
            lambda p: replace_line(p / "provenance.jsonl", lambda row: row["record_type"] == "ReviewDecision", stale),
        "missing_evidence": lambda p: (p / "evidence.jsonl").unlink(),
        "extra_unlisted_member": lambda p: (p / "stray.txt").write_text("unexpected", encoding="utf-8"),
    }
    for label, mutate in mutations.items():
        clone = Path(tmp) / label
        shutil.copytree(package, clone)
        mutate(clone)
        if "rehashed_manifest" in label:
            revise_manifest(clone)
        bad[label] = invoke("validate", clone, succeeds=False)["code"]

    with patch.object(release_local.LiteratureRegistry, "parser_inputs", return_value=[]):
        bad["original_unavailable"] = invoke("validate", package, succeeds=False)["code"]

    projection = release_inputs.collect(ROOT)
    projection["records"][0]["fields"]["quantity"]["raw_literal"] = "0"
    with patch.object(release_inputs, "collect", return_value=projection):
        changed = invoke("build", succeeds=False)
    if "approved local projection" not in changed["detail"]:
        raise ValueError("changed projected fields were not rejected during assembly")
    bad["changed_projection_before_build"] = changed["code"]

    # Inject a pre-publication failure under a verified temporary project root.
    temporary_root = Path(tmp) / "interrupted"
    (temporary_root / ".catalystkb").mkdir(parents=True)
    approved = release_local.assemble(ROOT)
    with patch.object(release_local, "assemble", return_value=approved), patch.object(
            release_local, "compare_package", side_effect=ValueError("injected pre-publication failure")):
        try:
            release_local.build(temporary_root)
        except ValueError as exc:
            if str(exc) != "injected pre-publication failure":
                raise
        else:
            raise ValueError("injected build failure was ignored")
    if any((temporary_root / ".catalystkb/k5-01/releases").iterdir()):
        raise ValueError("partial package or staging directory escaped failed build")
    bad["interrupted_build_staged_nothing"] = "passed"
    return bad


def main_run():
    result = invoke("build")
    release = result["release_id"]
    package = PRIVATE / "releases" / release
    initial = fingerprint((package / "manifest.json").read_bytes())
    if invoke("build") != {"release_id": release, "reused": True}:
        raise ValueError("repeat build neither reused nor preserved the package")
    summary = invoke("validate", package)
    if summary["records"] != {"ReportedMeasure": 32, "ScopedClaim": 19}:
        raise ValueError("unexpected scoped record counts")
    history = invoke("validate", OLD)
    if history["contract_version"] != "0.1" or history["members"] != 37:
        raise ValueError("historical K0 package replay changed")

    conditions = {"T": ["593", "K"], "P": ["5", "MPa"], "H₂/CO₂": ["4", "-"],
                  "GHSV": ["24000", "cm³ h⁻¹ gcat⁻¹"]}
    filters = ("query", package, "--channel", "K2", "--family", "A01",
               "--role", "measured", "--metric", "XCO₂", "--conditions-json")
    measure, = invoke(*filters, encoded(conditions).decode())["rows"]
    if measure["payload"]["source_key"] != "A01-r6-c1" or measure["payload"]["fields"]["quantity"]["raw_literal"] != "6.4":
        raise ValueError("incorrect K2 condition hit")
    miss = invoke(*filters, encoded(conditions | {"T": ["594", "K"]}).decode())["count"]
    claims = invoke("query", package, "--channel", "K3", "--family", "A03")
    item = next(row for row in claims["rows"] if row["payload"]["source_key"] == "EXT-A03-04")
    fields = item["payload"]["fields"]
    found = invoke("query", package, "--channel", "K3", "--family", "A03", "--subject", fields["subject"],
                   "--conditions-json", encoded(fields["conditions"]).decode())
    if miss or item["id"] not in {row["id"] for row in found["rows"]}:
        raise ValueError("exact K2/K3 query evidence differs from the source")
    legacy = (ROOT / ".catalystkb/k4-03/k3-scoped-replay.json").read_bytes()
    if fingerprint(legacy)["sha256"] != "2275a3299d3d123eab0c755a2786990c9435f73184c35b06f7a84248b9eb8840":
        raise ValueError("isolated K3 regression input changed")
    held, = (entry for entry in decode(legacy)["A01"]["after"]["decisions"] if entry["row"] == 0)
    record = held["record"]
    gate = decide(record, held["decision"]["checks"])
    if held["state"] != "unresolved" or gate != held["decision"] or gate["disposition"] != "isolate":
        raise ValueError("actual unresolved control was not isolated")
    # The earlier unresolved record has a stable position outside the four admitted K3 blocks.
    held_anchor = record["candidate"]["anchor"]
    _, members = release_local.replay(ROOT, package)
    evidence_refs = [ref for ref, member in members.items() if ref.record_type == "ScopedClaim"
                     for ref in release_local.ResearchRecord.model_validate(member.payload).evidence_refs]
    excluded = sum(members[ref].payload["locator"]["block"] == held_anchor for ref in evidence_refs)
    locator = invoke("resolve", package, measure["payload"]["evidence_refs"][0]["id"])
    if excluded or locator["locator"]["page"] != 11 or "path" in locator:
        raise ValueError("unresolved item or unscoped evidence was exposed")

    base = _owned(PRIVATE, ROOT / ".catalystkb")
    with TemporaryDirectory(dir=base, prefix=".validation-") as tmp:
        failures = run_failures(package, tmp)
    if fingerprint((package / "manifest.json").read_bytes()) != initial:
        raise ValueError("validation modified the immutable package")
    checks = {"k2_condition_hit": 1, "k2_condition_miss": miss, "k3_query_hit_count": found["count"],
              "k3_unresolved_excluded": excluded, "k3_unresolved_upstream_revision": gate["target_revision"],
              "resolver": locator,
              "immutable_reuse": True, "negative_cases": failures}
    verification = summary | {"manifest_sha256": initial["sha256"], "historical": history,
                                "checks": checks, "project_api_calls": 0}
    records = base / "verifications"
    records.mkdir(exist_ok=True)
    report = records / f"{release}.json"
    raw = encoded(verification)
    try:
        _atomic(report, raw, exclusive=True)
    except FileExistsError:
        if report.read_bytes() != raw:
            raise ValueError("verification differs from the saved per-release result") from None
    print(json.dumps(verification, ensure_ascii=True))


if __name__ == "__main__":
    main_run()
