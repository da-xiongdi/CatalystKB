"""Focused scoring regressions for K4-02's two denominator directions."""

from score import score


def main():
    plans = ["one", "two"]
    targets = [
        {"id": "t1", "family": "f", "channel": "K2", "layer": "source", "status": "known", "group": "g1"},
        {"id": "t2", "family": "f", "channel": "K2", "layer": "source", "status": "known", "group": "g2"},
        {"id": "unchecked", "family": "f", "channel": "K2", "layer": "source", "status": "unchecked"},
    ]
    candidates = []

    def add(plan, name, target, support, disposition, eligible, *, critical=False):
        candidates.append({
            "id": f"{plan}/{name}", "plan": plan, "family": "f", "channel": "K2", "layer": "source",
            "target": target, "support": support, "disposition": disposition, "eligible": eligible,
            "lineage": name, "critical": critical,
        })

    add("one", "main", "t1", "correct", "release", "yes")
    add("one", "duplicate", "t1", "correct", "release", "no", critical=True)
    add("one", "isolated", "t2", "correct", "isolate", "yes")
    add("one", "unjudged", "unchecked", "unchecked", "release", "unknown")
    add("two", "main", "t1", "correct", "reject", "yes")
    add("two", "isolated", "t2", "correct", "release", "yes")
    output = score({"plans": plans, "families": ["f"], "channels": ["K2", "K3"],
                    "targets": targets, "candidates": candidates, "pair_order": [plans]})
    pooled = {(x["plan"], x["channel"]): x for x in output["results"]
              if x["family"] is None and x["layer"] == "source"}
    one, two = pooled["one", "K2"], pooled["two", "K2"]
    assert (one["candidate_accuracy"]["numerator"], one["candidate_accuracy"]["denominator"]) == (2, 3)
    assert (one["source_recall"]["numerator"], one["source_recall"]["denominator"]) == (1, 2)
    assert one["k2_group_omission"]["numerator"] == one["eligible_isolated"] == 1
    assert one["false_release"]["numerator"] == one["critical_false_release"] == 1
    assert two["source_recall"]["numerator"] == two["false_reject"]["numerator"] == 1
    assert not one["gate_sufficient"] and one["threshold_pass"] is None
    empty = pooled["one", "K3"]
    assert empty["candidate_accuracy"]["value"] is None and empty["source_recall"]["value"] is None
    pair = output["paired"][0]
    assert pair["target_recall_transitions"] == {"0->1": 1, "1->0": 1}
    assert pair["aligned_lineages"] == pair["unpaired_lineages"] == 2
    print("K4 scoring counterexamples passed")


if __name__ == "__main__":
    main()
