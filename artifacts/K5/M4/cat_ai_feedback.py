"""Exercise feedback handoff against the Cat_AI synthetic catalog in read-only mode."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5


def read_release(catalog, identity):
    with closing(sqlite3.connect(catalog.as_uri() + "?mode=ro", uri=True)) as db:
        stored = db.execute("SELECT receipt FROM release WHERE id = ?", (identity["release_id"],)).fetchone()
        receipt = json.loads(stored[0])
        assert receipt["manifest_sha256"] == identity["manifest_sha256"]
        assert receipt["purpose"] == "synthetic_only"
        rows = db.execute("SELECT envelope FROM member WHERE release_id = ?", (identity["release_id"],))
        members = [json.loads(raw) for (raw,) in rows]
    return receipt, members


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("catalog", type=Path)
    parser.add_argument("request", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--response", type=Path)
    parser.add_argument("--ack", type=Path)
    opts = parser.parse_args()
    baseline = json.loads(opts.baseline.read_bytes())
    stored, members = read_release(opts.catalog, baseline)
    row, = (row for row in stored["rows"] if row["channel"] == "K2")
    ref = row["member_ref"]
    item, = (member for member in members if all(member[field] == value for field, value in ref.items()))
    feedback = {
        "feedback_id": str(uuid5(NAMESPACE_URL, "m4-feedback:" + ref["revision_id"])),
        "release": baseline,
        "target_ref": ref,
        "field_path": "/fields/quantity/raw_literal",
        "type": "reported_value_discrepancy",
        "evidence_ref": item["payload"]["evidence_refs"][0],
        "source_key": row["source_key"],
        "suggested_literal": "22",
        "priority": "normal",
        "purpose": "synthetic_only",
    }
    if opts.response is None:
        output, result = opts.request, feedback
    else:
        assert json.loads(opts.request.read_bytes()) == feedback
        response = json.loads(opts.response.read_bytes())
        assert response["feedback_id"] == feedback["feedback_id"]
        assert response["status"] == "corrected" and response["target_ref"] == ref
        corrected, content = read_release(opts.catalog, response["release"])
        chosen, = (row for row in corrected["rows"] if row["channel"] == "K2")
        assert chosen["member_ref"] == response["replacement_ref"]
        new, = (member for member in content if member["revision_id"] == chosen["member_ref"]["revision_id"])
        assert new["payload"]["fields"]["quantity"]["raw_literal"] == feedback["suggested_literal"]
        output, result = opts.ack, response | {"cat_ai_status": "acknowledged"}
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
