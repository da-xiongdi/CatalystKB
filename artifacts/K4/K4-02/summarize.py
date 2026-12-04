"""Reveal scheme identities only after independent score files are locked."""

import json
from pathlib import Path
import sys


TASK = Path(__file__).resolve().parent
PRIVATE = TASK.parents[2] / ".catalystkb/k4-02"


def load(folder, name):
    return json.loads((folder / name).read_bytes())


def summarize(round_name):
    source = PRIVATE / f"score-{round_name}"
    ids = {opaque: label for label, opaque in load(source, "scheme_map.json").items()}
    summary = {"round": round_name}
    for title in ("primary", "model"):
        scored_file = next((name for name in (f"{title}_independent_replay.json", f"{title}_scored.json")
                            if (source / name).is_file()), None)
        if scored_file is None:
            raise ValueError(f"no independent {title} output")
        scored = load(source, scored_file)
        replay = source / f"{title}_custodian_replay.json"
        if replay.is_file() and scored != json.loads(replay.read_bytes()):
            raise ValueError(f"independent {title} output differs from custodian replay")
        rows = []
        for entry in scored["results"]:
            if entry["channel"] is None:
                continue
            if title == "primary" and entry["layer"] in {"release", "complex"} and entry["family"] is None:
                continue
            row = entry | {"plan": ids[entry["plan"]]}
            if title == "model" and row["layer"] != "source":
                continue
            if title == "model":
                row.pop("threshold_pass")
                row.pop("gate_sufficient")
            rows.append(row)
        paired = []
        for item in scored["paired"]:
            left, right = ids[item["from"]], ids[item["to"]]
            if left == "A" and right == "C" or left == "C" and right == "A":
                continue
            pair = item | {"from": left, "to": right}
            if left > right:
                pair["from"], pair["to"] = right, left
                def flip(counts):
                    return {"->".join(key.split("->")[::-1]): value for key, value in counts.items()}
                pair["target_recall_transitions"] = flip(item["target_recall_transitions"])
                pair["candidate_transitions"] = {name: flip(counts) for name, counts in item["candidate_transitions"].items()}
            paired.append(pair)
        summary[title] = {"results": rows, "paired": paired}
    return summary


if __name__ == "__main__":
    print(json.dumps(summarize(sys.argv[1]), ensure_ascii=False, indent=2, sort_keys=True))
