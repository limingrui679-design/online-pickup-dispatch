"""Additional sampling and window sensitivities following the registered primary experiment."""

import argparse
import csv
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pickup_dispatch.model import episodes
from pickup_dispatch.replay import metrics, replay
from tools.audit import check, replay_record

ROOT = Path(__file__).resolve().parents[1]
SPREAD = (0, 4, 8, 12, 16, 20, 23)


def transform(episode, case):
    changed = dict(episode)
    if case == "spread":
        changed["jobs"] = [episode["jobs"][i] for i in SPREAD]
        changed["observed_completion"] = [
            episode["observed_completion"][i] for i in SPREAD
        ]
    elif case == "early_allowed":
        changed["jobs"] = [
            [i, release, release, due] for i, release, _, due in episode["jobs"]
        ]
    else:
        raise ValueError(case)
    return changed


def run_one(episode):
    output = []
    for case, policies in (
        ("spread", ("exact_visible", "notice_10m", "hindsight")),
        ("early_allowed", ("due", "rolling", "nearest", "locked")),
    ):
        e = transform(episode, case)
        size = len(e["jobs"])
        for p in policies:
            path = replay(e, p, 18, size)
            key = {
                "episode": e["id"],
                "city": e["city"],
                "case": case,
                "speed": 18,
                "size": size,
                "policy": p,
            }
            output.append((dict(key, **metrics(path)), dict(key, **path)))
    return output


def validate(out):
    source = {e["id"]: e for e in episodes()}
    with (out / "sensitivity.csv").open() as f:
        rows = list(csv.DictReader(f))
    scores = {(r["episode"], r["case"], r["policy"]): r for r in rows}
    expected = {
        (i, c, p)
        for i in source
        for c, policies in (
            ("spread", ("exact_visible", "notice_10m", "hindsight")),
            ("early_allowed", ("due", "rolling", "nearest", "locked")),
        )
        for p in policies
    }
    check(
        len(scores) == len(rows) == len(expected) and set(scores) == expected,
        "sensitivity sample",
    )
    seen = set()
    with gzip.open(out / "sensitivity_routes.jsonl.gz", "rt") as f:
        for line in f:
            record = json.loads(line)
            key = (record["episode"], record["case"], record["policy"])
            check(key not in seen and key in expected, "sensitivity duplicates")
            seen.add(key)
            ep = transform(source[key[0]], key[1])
            check(
                record["size"] == len(ep["jobs"])
                and record["speed"] == 18
                and record["city"] == ep["city"] == scores[key]["city"],
                "sensitivity identity",
            )
            result = replay_record(ep, record)
            check(
                all(int(scores[key][k]) == v for k, v in result.items()),
                "reconstructed sensitivity route",
            )
    check(seen == expected, "sensitivity policies")
    for eid in source:
        best = int(scores[eid, "spread", "hindsight"]["score"])
        check(
            all(
                best <= int(scores[eid, "spread", p]["score"])
                for p in ("exact_visible", "notice_10m")
            ),
            "spread oracle lower bound",
        )
    print(f"Verified {len(rows):,} additional matched route evaluations.", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "results")
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    if not a.verify_only:
        a.out.mkdir(parents=True, exist_ok=True)
        with (
            ProcessPoolExecutor(max_workers=a.workers) as pool,
            (a.out / "sensitivity.csv").open("w", newline="") as f,
            (a.out / "sensitivity_routes.jsonl.gz").open("wb") as raw,
            gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as archive,
        ):
            w = None
            for group in pool.map(run_one, episodes()):
                for row, path in group:
                    if w is None:
                        w = csv.DictWriter(f, fieldnames=list(row), lineterminator="\n")
                        w.writeheader()
                    w.writerow(row)
                    archive.write(
                        (json.dumps(path, separators=(",", ":")) + "\n").encode()
                    )
    validate(a.out)


if __name__ == "__main__":
    main()
