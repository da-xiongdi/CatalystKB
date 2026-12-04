from pathlib import Path

import pytest

from catalystkb import document_ir as ir
from catalystkb.offline import decode, encoded


@pytest.fixture
def cohort(tmp_path, monkeypatch):
    inputs = []
    for alias, asset, role in (("A01", "1", "main"), ("A02", "2", "si")):
        inputs.append({
            "item_key": "paper", "attachment_key": alias, "state": "available",
            "ref": {"id": asset, "revision_id": asset}, "sha256": "a" * 64,
            "size": 1, "content_type": "fixture", "source_version_ref": {"id": "paper"},
            "approval": {"role": role, "sha256": "a" * 64},
        })
    anchors = {"A01": {}, "A02": {"parent_asset": "A01"}}
    monkeypatch.setattr(ir, "_cohort", lambda root: {
        item["attachment_key"]: (item, anchors[item["attachment_key"]]) for item in inputs
    })
    monkeypatch.setattr(ir, "_parser_output", lambda *args: ({}, {}))
    monkeypatch.setattr(ir, "_convert", lambda *args: ({"pages": [], "blocks": [], "diagnostics": {}}, "docx"))
    monkeypatch.setattr(ir, "_native_probes", lambda *args: None)
    monkeypatch.setattr(ir, "_table_probe_limits", lambda *args: None)
    monkeypatch.setattr(ir, "_index_document", lambda document: ({}, {}))
    hashed = (
        ".catalystkb/k1-02-inputs.json", "artifacts/K1/K1-02/anchors.json", "uv.lock",
        *(f"src/catalystkb/{name}.py" for name in ("document_ir", "document_pdf", "document_docx", "literature")),
    )
    for name in hashed:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")

    class Registry:
        def parser_inputs(self, *scope, isolate, selection):
            assert isolate and selection == {("paper", "A01"), ("paper", "A02")}
            return inputs

    return tmp_path, Registry(), inputs


def test_batch_failure_keeps_sibling_and_si_relation_then_new_run_recovers(cohort, monkeypatch):
    root, registry, inputs = cohort
    inputs[1]["state"] = "input_unavailable_or_changed"
    first = ir.build_batch(root, registry, (), ir.DEFAULT_RUNS)
    reader = ir.DocumentReader(root, first["run_id"])
    assert first["ready"] == 1 and first["asset_count"] == 2
    assert reader.context("A01")["registered_si"][0]["state"] == "isolated"
    with pytest.raises(ValueError, match="isolated"):
        reader.document("A02")

    inputs[1]["state"] = "available"
    second = ir.build_batch(root, registry, (), ir.DEFAULT_RUNS)
    replay = ir.compare_replay(reader, ir.DocumentReader(root, second["run_id"]))
    assert replay["A01"]["byte_identical"]
    assert replay["A02"]["states"] == ["isolated", "ready"]
    assert not replay["A02"]["within_tolerance"]
    reader._file("A01.json").write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="fingerprint"):
        reader.document("A01")


def test_interruption_retains_checkpoint(cohort, monkeypatch):
    root, registry, _ = cohort
    original = ir._convert

    def interrupt(item, *args):
        if item["attachment_key"] == "A02":
            raise KeyboardInterrupt
        return original(item, *args)

    monkeypatch.setattr(ir, "_convert", interrupt)
    with pytest.raises(KeyboardInterrupt):
        ir.build_batch(root, registry, (), ir.DEFAULT_RUNS)
    [batch] = (root / ".catalystkb/k1-03").glob("*/batch.json")
    checkpoint = ir.DocumentReader(root, batch.parent.name)
    assert checkpoint.manifest["state"] == "interrupted"
    assert checkpoint.context("A01")["registered_si"][0]["state"] == "interrupted"
    assert checkpoint.manifest["ready"] == 1


def test_parser_output_binds_run_and_refuses_modified_bytes(tmp_path):
    run = ir.DEFAULT_RUNS["native"]
    folder = tmp_path / ".catalystkb/k1-02" / "runs" / run / "native"
    output = folder / "A01/output.json"
    output.parent.mkdir(parents=True)
    recorded = encoded({"format": "pdf"})
    output.write_bytes(recorded)
    record = {
        "engine": "native", "run_id": run, "asset": "A01", "sha256": "f" * 64,
        "interpreter": "fixture", "timeout": False, "exit_code": 0,
        "outputs": [{
            "path": str(output.relative_to(tmp_path)), "sha256": ir._sha256(recorded), "bytes": len(recorded),
        }],
    }
    record_path = folder / "native-A01.json"
    record_path.write_bytes(encoded(record))
    artifacts = tmp_path / "artifacts/K1/K1-02"
    (artifacts / "envs/native").mkdir(parents=True)
    (artifacts / "envs/native/uv.lock").write_text("fixture")
    (artifacts / "native_extract.py").write_text("fixture")

    assert ir._parser_output(tmp_path, "native", run, "A01", "f" * 64)[0] == decode(recorded)
    output.write_bytes(encoded({"format": "docx"}))
    with pytest.raises(ValueError, match="fingerprint"):
        ir._parser_output(tmp_path, "native", run, "A01", "f" * 64)
    record_path.write_bytes(encoded(record | {"timeout": True}))
    with pytest.raises(ValueError, match="failed"):
        ir._parser_output(tmp_path, "native", run, "A01", "f" * 64)
