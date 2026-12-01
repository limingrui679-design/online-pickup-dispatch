"""Independently reconstruct every published route, then compare it with the measured score."""

import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(condition, label):
    if not condition:
        raise ValueError(label)


def drive(distance, speed):
    whole, remainder = divmod(distance * 3600, speed * 1000)
    return whole + bool(remainder)


def replay_record(episode, recorded):
    n, speed = recorded["size"], recorded["speed"]
    source = {j[0]: j for j in episode["jobs"][:n]}
    matrix = episode["metres"]
    visited = set()
    states = {0: (0, 0, 0), 1: (0, 0, 0)}
    metres = driving = late_seconds = late_count = 0
    for who, j, depart, done, load, length, tt, tardy, unit in recorded["visits"]:
        check(
            who in states and j in source and j not in visited,
            "invalid dispatch ownership",
        )
        visited.add(j)
        previous, free, bag = states[who]
        _, release, opens, due = source[j]
        check(
            depart >= max(release, free),
            "in-flight leg changed or job started before acceptance",
        )
        edges = (
            [matrix[previous][j]] if bag < 6 else [matrix[previous][0], matrix[0][j]]
        )
        travel = sum(drive(edge, speed) for edge in edges)
        end = max(depart + travel + 180 * (bag == 6), opens) + 240
        lateness = max(0, end - due)
        required_load = bag + 1 if bag < 6 else 1
        check(
            (done, load, length, tt, tardy, unit)
            == (
                end,
                required_load,
                sum(edges),
                travel,
                lateness,
                travel + 4 * lateness + 1800 * (lateness > 0),
            ),
            "leg times, bag, distance or score",
        )
        states[who] = (j, end, load)
        metres += sum(edges)
        driving += travel
        late_seconds += lateness
        late_count += lateness > 0
    check(visited == set(source), "missing jobs")
    assigned_until = {v[1]: v[2] for v in recorded["visits"]}
    preview = 600 if recorded["policy"] == "notice_10m" else 0
    for t, j, previous, current in recorded["changes"]:
        check(
            source[j][1] - preview <= t <= assigned_until[j]
            and {previous, current} == {0, 1},
            "invalid tentative reassignment",
        )
    if recorded["policy"] in ("locked", "hindsight"):
        check(not recorded["changes"], "ownership change in a locked plan")
    return {
        "jobs": len(visited),
        "late_jobs": late_count,
        "tardy_seconds": late_seconds,
        "metres": metres,
        "drive_seconds": driving,
        "score": driving + 4 * late_seconds + 1800 * late_count,
        "reassignments": len(recorded["changes"]),
        "last_completion": max(v[1] for v in states.values()),
    }


def design():
    return {
        (speed, size, policy)
        for speed in (12, 18, 24)
        for size, policies in (
            (24, ("due", "nearest", "rolling", "locked")),
            (7, ("due", "rolling", "exact_visible", "notice_10m", "hindsight")),
        )
        for policy in policies
        if policy != "notice_10m" or speed == 18
    }


def audit(folder, data=ROOT / "data"):
    raw = gzip.decompress((data / "episodes.jsonl.gz").read_bytes())
    manifest = json.loads((data / "cohort.json").read_text())
    check(
        hashlib.sha256(raw).hexdigest() == manifest["uncompressed_sha256"],
        "episode checksum",
    )
    samples = [json.loads(line) for line in raw.splitlines()]
    episodes = {e["id"]: e for e in samples}
    check(
        len(episodes) == len(samples) == len({(e["city"], e["day"]) for e in samples}),
        "one episode per city/date",
    )
    sizes = Counter(e["city"] for e in samples)
    check(set(sizes) == {"cq", "hz", "sh", "jl", "yt"}, "city coverage")
    for city, n in sizes.items():
        f = manifest["cities"][city]
        check(
            f["sampled_episodes"] == n == min(36, f["eligible_city_days"])
            and f["sampled_tasks"] == 24 * n
            and f["calibration_days"] == 30,
            "cohort accounting",
        )
    for e in samples:
        jobs = e["jobs"]
        graph = e["metres"]
        check(
            [j[0] for j in jobs] == list(range(1, 25))
            and jobs[0][1] == 0
            and [j[1] for j in jobs] == sorted(j[1] for j in jobs),
            "release order",
        )
        check(
            len(e["observed_completion"]) == 24
            and e["source_couriers"] >= 2
            and len(graph) == 25
            and all(len(row) == 25 for row in graph),
            "source dimensions",
        )
        check(
            all(graph[i][j] == graph[j][i] >= 0 for i in range(25) for j in range(25))
            and all(graph[i][i] == 0 for i in range(25)),
            "distance matrix",
        )
    with (folder / "episode_scores.csv").open() as f:
        rows = list(csv.DictReader(f))
    scores = {
        (r["episode"], int(r["speed"]), int(r["size"]), r["policy"]): r for r in rows
    }
    expected = {(e, *k) for e in episodes for k in design()}
    check(
        len(rows) == len(scores) and set(scores) == expected,
        "complete paired experiment",
    )
    seen = set()
    served = 0
    with gzip.open(folder / "routes.jsonl.gz", "rt") as f:
        for line in f:
            record = json.loads(line)
            key = tuple(record[k] for k in ("episode", "speed", "size", "policy"))
            check(
                key in expected
                and key not in seen
                and record["city"] == episodes[key[0]]["city"],
                "route identity",
            )
            seen.add(key)
            row = scores[key]
            check(row["city"] == record["city"], "score city")
            outcome = replay_record(episodes[key[0]], record)
            check(
                all(int(row[k]) == v for k, v in outcome.items()),
                "route disagrees with result",
            )
            served += outcome["jobs"]
    check(seen == expected, "route coverage")
    for (eid, speed, size, policy), r in scores.items():
        if size == 7:
            oracle = int(scores[(eid, speed, 7, "hindsight")]["score"])
            check(
                oracle <= int(r["score"]),
                "a feasible online route beat the exact hindsight optimum",
            )
    print(
        f"Verified {len(episodes)} actual city-days, {len(rows):,} policy runs and {served:,} simulated pickups.",
        flush=True,
    )
    return len(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", type=Path, default=ROOT / "results")
    audit(p.parse_args().folder)
