import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description="Write or verify the local parser model inventory.")
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
base = Path(".catalystkb/k1-02")
dirs = {"docling": "docling-models", "mineru": "mineru-home/models/MinerU-4_models_onnx"}
result = {}
for engine, folder in dirs.items():
    path = base / folder
    rows = []
    for file in sorted(path.rglob("*")):
        if file.is_file() and ".cache" not in file.relative_to(path).parts:
            with file.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            rows.append({"file": file.relative_to(path).as_posix(), "bytes": file.stat().st_size, "sha256": digest})
    if not rows:
        raise ValueError(f"No local model files found for {engine}")
    result[engine] = rows
target = Path(__file__).resolve().with_name("model_hashes.json")
if args.check:
    expected = json.loads(target.read_text(encoding="utf-8"))
    if result != expected:
        raise SystemExit("Local model files differ from the frozen inventory")
    print(f"Verified {sum(map(len, result.values()))} local model files")
else:
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
