"""Run one locked parser on the authorized K1-02 assets."""

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

import psutil

SAMPLE_INTERVAL = 0.02
TIMEOUT = 1800
ASSETS = tuple(f"A{i:02}" for i in range(1, 6))
ARTIFACT = Path(__file__).resolve().parent


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def run_process(command, log, env):
    start = time.monotonic()
    peak = 0
    timed_out = False
    with log.open("wb") as file:
        proc = subprocess.Popen(command, stdout=file, stderr=subprocess.STDOUT, env=env)
        while proc.poll() is None:
            tree = []
            try:
                process = psutil.Process(proc.pid)
                tree = [process, *process.children(recursive=True)]
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            rss = 0
            for member in tree:
                try:
                    rss += member.memory_info().rss
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            peak = max(peak, rss)
            if time.monotonic() - start > TIMEOUT:
                timed_out = True
                for member in reversed(tree):
                    try:
                        member.kill()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                proc.kill()
                break
            time.sleep(SAMPLE_INTERVAL)
        code = proc.wait()
    return code, timed_out, round(time.monotonic() - start, 3), peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=("native", "docling", "mineru"))
    parser.add_argument("assets", nargs="*")
    args = parser.parse_args()
    engine = args.engine
    chosen = args.assets or ASSETS
    if any(asset not in ASSETS for asset in chosen) or len(set(chosen)) != len(chosen):
        parser.error("Pass distinct asset IDs from A01 to A05")

    root = Path.cwd()
    base = root / ".catalystkb/k1-02"
    manifest = json.loads((base.parent / "k1-02-inputs.json").read_text(encoding="utf-8"))
    anchors = json.loads((ARTIFACT / "anchors.json").read_text(encoding="utf-8"))["assets"]
    if len(manifest) != len(ASSETS) or set(anchors) != set(ASSETS):
        raise ValueError("Manifest and anchor inventory must contain the five authorized assets")
    audit_dir = base / "audit"
    if (audit_dir / "sitecustomize.py").read_bytes() != (ARTIFACT / "offline_sitecustomize.py").read_bytes():
        raise ValueError("Installed Python audit hook does not match the benchmark copy")

    env = os.environ.copy()
    env.update({
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "DO_NOT_TRACK": "1",
        "HF_HOME": str(base / "hf"),
        "TEMP": str(base / "tmp"),
        "TMP": str(base / "tmp"),
        "PYTHONPATH": str(audit_dir),
        "MINERU_MODEL_SOURCE": "local",
        "MINERU_HOME": str(base / "mineru-home"),
        "MINERU_MODEL_SMALL_BACKEND": "onnx",
        "MINERU_MODEL_ONNX_DEVICE": "cpu",
        "CUDA_VISIBLE_DEVICES": "",
        "OMP_NUM_THREADS": "4",
    })
    scripts = base / engine / "Scripts"
    python = scripts / "python.exe"
    run_id = f"{time.strftime('%Y%m%dT%H%M%S')}-{os.getpid()}"
    records = base / "runs" / run_id / engine
    records.mkdir(parents=True)
    failed = False

    for asset in chosen:
        item = manifest[ASSETS.index(asset)]
        source = Path(item["path"])
        digest = sha256(source)
        if (
            not digest == anchors[asset]["sha256"] == item["sha256"] == item["approval"]["sha256"]
            or source.stat().st_size != item["size"]
        ):
            raise ValueError(f"{asset}: hash or size mismatch")
        out = records / asset / "output"
        out.parent.mkdir()
        if engine == "mineru":
            is_docx = asset == "A02"
            command = [scripts / "mineru-kit.exe", "parse", source, "-o", out,
                       "--tier", "flash" if is_docx else "basic", "--format", "zip"]
            if not is_docx:
                command.extend(["--pages", "all"])
        else:
            command = [python, ARTIFACT / f"{engine}_extract.py", source, out.with_suffix(".json")]

        log = records / f"{engine}-{asset}.log"
        code, timed_out, seconds, peak = run_process(command, log, env)
        outputs = [
            {"path": str(path.relative_to(root)), "sha256": sha256(path), "bytes": path.stat().st_size}
            for path in sorted(out.parent.rglob("*")) if path.is_file()
        ]
        record = {
            "run_id": run_id,
            "asset": asset,
            "engine": engine,
            "sha256": digest,
            "exit_code": code,
            "timeout": timed_out,
            "wall_seconds": seconds,
            "peak_process_tree_rss_bytes_sampled": peak,
            "sample_interval_seconds": SAMPLE_INTERVAL,
            "interpreter": str(python.relative_to(root)),
            "log": str(log.relative_to(root)),
            "outputs": outputs,
        }
        (records / f"{engine}-{asset}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        print(f"{run_id} {engine} {asset} exit={code} seconds={seconds}", flush=True)
        failed |= timed_out or code != 0
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
