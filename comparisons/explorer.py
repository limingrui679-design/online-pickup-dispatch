"""Build example deadline timelines and check them against the published city-day scores."""

import argparse
import csv
import json
from pathlib import Path

from pickup_dispatch.model import episodes
from pickup_dispatch.replay import metrics, replay

ROOT = Path(__file__).resolve().parents[1]


def data():
    with (ROOT / "comparisons/promise-guard/by-day.csv").open() as stream:
        scores = {
            (r["episode"], int(r["speed"]), r["policy"]): r
            for r in csv.DictReader(stream)
            if r["panel"] == "additional"
        }
    records = list(episodes(ROOT / "comparisons/guard-panel/episodes.jsonl.gz"))
    selected = set()
    for city in sorted({e["city"] for e in records}):
        selected.add(min(e["id"] for e in records if e["city"] == city))
    selected.add("cq-09-23")
    days = {}
    for e in records:
        if e["id"] not in selected:
            continue
        for speed in (12, 18, 24):
            day = {}
            for policy in ("due", "rolling", "distance_choice", "service_guard"):
                path = replay(e, policy, speed)
                result = metrics(path)
                saved = scores[e["id"], speed, policy]
                if any(int(saved[k]) != v for k, v in result.items()):
                    raise ValueError((e["id"], policy))
                jobs = {j[0]: j for j in e["jobs"]}
                day[policy] = {
                    "m": result["metres"],
                    "late": result["late_jobs"],
                    "visits": [
                        [v[0], v[1], v[2], v[3], jobs[v[1]][3], v[7]]
                        for v in path["visits"]
                    ],
                }
            days[f"{e['id']}/{speed}"] = day
    return days


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    content = json.dumps(data(), sort_keys=True, separators=(",", ":")) + "\n"
    output = ROOT / "showcase/days.json"
    if parser.parse_args().write:
        output.write_text(content)
    elif output.read_text() != content:
        raise SystemExit("Displayed routes differ from episode results")
