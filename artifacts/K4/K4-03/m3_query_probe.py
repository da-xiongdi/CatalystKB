"""Read-only SQLite acceptance probe over the frozen K4 review records."""

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from catalystkb.document_ir import _atomic
from catalystkb.offline import encoded
from catalystkb.quality_review import PURPOSE, decide, revision


ROOT = Path(__file__).resolve().parents[3]
PRIVATE = ROOT / ".catalystkb/k4-03"
INPUTS = {
    "repair-result-first-verified.json": "cbf14f368cb743a0599cc141b7b4fa233d0d741c098537f1750fbcf4e9e16d8a",
    "repair-result.json": "01873a82c585e86575bcd8f6fa94fc3a52ad2b3746d4af571655e287c027a2d9",
    "k3-scoped-replay.json": "2275a3299d3d123eab0c755a2786990c9435f73184c35b06f7a84248b9eb8840",
}
ID = "A01-r6-c1"
SCHEMA = """
CREATE TABLE records (
    id TEXT, revision TEXT, source_revision TEXT, family TEXT, channel TEXT,
    method TEXT, metric TEXT, conditions TEXT, subject TEXT,
    PRIMARY KEY (id, revision)
);
CREATE TABLE current_records (id TEXT PRIMARY KEY, revision TEXT, source_revision TEXT);
CREATE TABLE reviews (
    id TEXT, revision TEXT, source_revision TEXT, purpose TEXT, disposition TEXT,
    PRIMARY KEY (id, revision, purpose)
);
"""
SELECT = """
SELECT r.id, r.revision
FROM current_records c
JOIN records r USING (id, revision, source_revision)
JOIN reviews v USING (id, revision, source_revision)
WHERE v.purpose = :purpose AND v.disposition = 'release'
  AND (:id IS NULL OR r.id = :id)
  AND (:family IS NULL OR r.family = :family)
  AND (:channel IS NULL OR r.channel = :channel)
  AND (:method IS NULL OR r.method = :method)
  AND (:metric IS NULL OR r.metric = :metric)
  AND (:conditions IS NULL OR r.conditions = :conditions)
  AND (:subject IS NULL OR r.subject = :subject)
ORDER BY r.id, r.revision
"""


def read(name):
    raw = (PRIVATE / name).read_bytes()
    if sha256(raw).hexdigest() != INPUTS[name]:
        raise ValueError(f"Frozen query input changed: {name}")
    return json.loads(raw)


def project(entry, stable_id=None):
    record = entry["record"]
    decision = decide(record, entry["decision"]["checks"])
    if decision != entry["decision"]:
        raise ValueError("Stored decision failed deterministic replay")
    conditions = {
        x["metric"]: [x["quantity"]["value"], x["quantity"]["raw_unit"]]
        for x in record.get("conditions", [])
    }
    subjects = []
    if stable_id is not None:
        facts = record["candidate"]["facts"]
        subjects = sorted({x["quote"] for x in facts if x["key"] == "subject" and x["quote"]})
        conditions = {"condition": sorted({x["quote"] for x in facts if x["key"] == "condition" and x["quote"]})}
    ident = stable_id if stable_id is not None else record["id"]
    digest = revision(record)
    family = record["family"] if stable_id is None else "A01"
    scope = record["source_revision"]
    scope = encoded(scope).decode() if isinstance(scope, dict) else scope
    row = (ident, digest, scope, family, record.get("channel", "K3"),
           record.get("method"), record.get("metric"), encoded(conditions).decode(),
           encoded(subjects).decode())
    review = (ident, digest, scope, decision["purpose"], decision["disposition"])
    return row, review


def snapshot(records, current, reviews):
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?)", records)
    db.executemany("INSERT INTO current_records VALUES (?,?,?)", [r[:3] for r in current])
    db.executemany("INSERT INTO reviews VALUES (?,?,?,?,?)", reviews)
    db.commit()
    db.execute("PRAGMA query_only = ON")
    return db


def check_query(db, case, expected, **filters):
    if db.execute("PRAGMA query_only").fetchone() != (1,):
        raise ValueError("Read-only query mode is required")
    params = dict.fromkeys(("id", "family", "channel", "method", "metric", "conditions", "subject"))
    params.update(filters, purpose=PURPOSE)
    bindings = params.copy()
    for name in ("conditions", "subject"):
        if bindings[name] is not None:
            bindings[name] = encoded(bindings[name]).decode()
    found = db.execute(SELECT, bindings).fetchall()
    if found != expected:
        raise ValueError(f"Query {case} returned {found!r} instead of {expected!r}")
    return {"case": case, "input": params,
            "rows": [{"id": ident, "revision": digest} for ident, digest in found]}


def compare():
    initial = read("repair-result-first-verified.json")
    final = read("repair-result.json")
    k3 = read("k3-scoped-replay.json")["A01"]["after"]["decisions"]
    old, = (project(x) for x in initial["corrected_A01_K2"] if x["record"]["id"] == ID)
    current_pairs = [project(x) for x in final["corrected_A01_K2"]]
    current_pairs.extend(project(x) for x in final["historical_replay"]["C"]
                         if x["record"]["channel"] == "K2")
    released, = (x for x in k3 if x["row"] == 14 and x["decision"]["disposition"] == "release")
    unresolved, = (x for x in k3 if x["row"] == 0 and x["state"] == "unresolved"
                   and x["decision"]["disposition"] == "isolate")
    good_k3 = project(released, "A01-K3-row14")
    held_k3 = project(unresolved, "A01-K3-row0")
    good_filters = {"family": "A01", "channel": "K3", "subject": json.loads(good_k3[0][8]),
                    "conditions": json.loads(good_k3[0][7])}
    held_filters = {"family": "A01", "channel": "K3", "subject": json.loads(held_k3[0][8]),
                    "conditions": json.loads(held_k3[0][7])}
    if any(not filters["subject"] or not filters["conditions"]["condition"]
           for filters in (good_filters, held_filters)):
        raise ValueError("Both K3 query controls need source-backed subject and condition facts")
    current_pairs += [good_k3, held_k3]
    current, reviews = map(list, zip(*current_pairs, strict=True))
    new, = (r for r in current if r[0] == ID)
    if old[0][1] == new[1]:
        raise ValueError("Revision scenario must exercise two different record revisions")
    new_review, = (r for r in reviews if r[0] == ID)
    records = current + [old[0]]
    condition = {
        "T": ["593", "K"], "P": ["5", "MPa"], "H₂/CO₂": ["4", "-"],
        "GHSV": ["24000", "cm³ h⁻¹ gcat⁻¹"],
    }
    criteria = {"family": "A01", "channel": "K2", "method": "measured", "metric": "XCO₂"}
    with closing(snapshot(records, current, reviews + [old[1]])) as db:
        results = [
            check_query(db, "condition_hit", [new[:2]], **criteria, conditions=condition),
            check_query(db, "condition_mismatch", [], **criteria, conditions=condition | {"T": ["594", "K"]}),
            check_query(db, "k3_subject_and_condition_hit", [good_k3[0][:2]], **good_filters),
            check_query(db, "k3_unresolved_excluded", [], **held_filters),
        ]
    with closing(snapshot(records, [old[0]], [old[1]])) as db:
        results.append(check_query(db, "old_revision_was_visible", [old[0][:2]], id=ID))
    with closing(snapshot(records, [new], [old[1]])) as db:
        results.append(check_query(db, "stale_review_after_switch", [], id=ID))
    with closing(snapshot(records, [new], [old[1], new_review])) as db:
        results.append(check_query(db, "new_revision_with_current_review", [new[:2]], id=ID))
    return {"version": "m3-local-read-only-query-probe-0.2", "source_hashes": INPUTS,
            "query_only": True, "sqlite_version": sqlite3.sqlite_version, "cases": results,
            "scope": "local-exploration gate over verified K4 records in isolated memory snapshots",
            "project_api_calls": 0}


def main():
    result = compare()
    out = PRIVATE / "m3-local-query-probe-v2.json"
    raw = encoded(result)
    if out.exists():
        if out.read_bytes() != raw:
            raise ValueError("Local query replay differs from the locked result")
    else:
        _atomic(out, raw, exclusive=True)
    print(json.dumps({"sha256": sha256(raw).hexdigest(),
                      "rows_by_case": {x["case"]: len(x["rows"]) for x in result["cases"]}}))


if __name__ == "__main__":
    main()
