"""Replay the two panels, independently check decisions and reconstruct published tables."""

import argparse
import csv
import io
import math
import random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from statistics import mean

from pickup_dispatch import guard
from pickup_dispatch.model import DATA, episodes
from pickup_dispatch.replay import metrics, replay
from tools.audit import replay_record

from .guard_reference import audit_trace

ROOT = DATA.parents[1]
PANELS = {
    "original": DATA,
    "additional": ROOT / "comparisons/guard-panel/episodes.jsonl.gz",
}
OUT = ROOT / "comparisons/promise-guard"
POLICIES = ("due", "rolling", *guard.POLICIES)
SPEEDS = (12, 18, 24)


def episode_rows(task):
    panel, episode = task
    rows = []
    for speed in SPEEDS:
        for policy in POLICIES:
            tracing = policy in guard.POLICIES
            path = replay(episode, policy, speed, trace=tracing)
            score = metrics(path)
            verified = replay_record(
                episode, dict(path, size=24, speed=speed, policy=policy)
            )
            if score != verified:
                raise ValueError(
                    f"route audit failed on {episode['id']}, {speed}, {policy}"
                )
            events = chose = changed = ""
            if tracing:
                events = audit_trace(episode, policy, speed, path)
                selected = [d for d in path["decisions"] if d["selected"] == "rolling"]
                chose = len(selected)
                changed = sum(
                    any(d["due"][k][:1] != d["rolling"][k][:1] for k in d["free"])
                    for d in selected
                )
            rows.append(
                dict(
                    panel=panel,
                    episode=episode["id"],
                    city=episode["city"],
                    speed=speed,
                    policy=policy,
                    **score,
                    decisions=events,
                    insertion_selected=chose,
                    insertion_changed_next_leg=changed,
                )
            )
    return rows


def tasks():
    used = set()
    for panel, source in PANELS.items():
        records = list(episodes(source))
        counts = defaultdict(int)
        for e in records:
            key = e["city"], e["day"]
            if key in used or len(e["jobs"]) != 24:
                raise ValueError(f"overlapping dates or invalid cohort: {key}")
            counts[e["city"]] += 1
            used.add(key)
        if counts != dict.fromkeys(("cq", "hz", "jl", "sh", "yt"), 36):
            raise ValueError(f"unexpected panel composition: {counts}")
        for e in records:
            yield panel, e


def verify_archive(rows):
    with (ROOT / "results/episode_scores.csv").open() as f:
        archived = {
            (r["episode"], int(r["speed"]), r["policy"]): r
            for r in csv.DictReader(f)
            if r["size"] == "24" and r["policy"] in ("due", "rolling")
        }
    for r in rows:
        if r["panel"] == "original" and r["policy"] in ("due", "rolling"):
            a = archived.pop((r["episode"], r["speed"], r["policy"]))
            if any(
                int(a[k]) != r[k]
                for k in a
                if k not in {"episode", "city", "speed", "size", "policy"}
            ):
                raise ValueError(f"published baseline changed: {r}")
    if archived:
        raise ValueError("unmatched historical rows")


def total(group, key):
    return sum(row[key] for row in group)


def summary(rows):
    groups = defaultdict(list)
    for r in rows:
        for area in ("all", r["city"]):
            groups[r["panel"], area, r["speed"], r["policy"]].append(r)
    for (panel, area, speed, policy), group in sorted(groups.items()):
        jobs = total(group, "jobs")
        yield {
            "panel": panel,
            "area": area,
            "speed": speed,
            "policy": policy,
            "days": len(group),
            "jobs": jobs,
            "on_time_pct": f"{100 * (jobs - total(group, 'late_jobs')) / jobs:.4f}",
            "km_per_job": f"{total(group, 'metres') / (1000 * jobs):.6f}",
            "late_seconds_per_job": f"{total(group, 'tardy_seconds') / jobs:.4f}",
            "score_per_job": f"{total(group, 'score') / jobs:.4f}",
            "decisions": total(group, "decisions") if policy in guard.POLICIES else "",
            "chosen": total(group, "insertion_selected")
            if policy in guard.POLICIES
            else "",
            "changed_next_leg": total(group, "insertion_changed_next_leg")
            if policy in guard.POLICIES
            else "",
        }


def quantile(ordered, p):
    pos = (len(ordered) - 1) * p
    lo = math.floor(pos)
    return ordered[lo] + (ordered[math.ceil(pos)] - ordered[lo]) * (pos - lo)


def paired(rows):
    idx = defaultdict(dict)
    for r in rows:
        if r["panel"] == "additional" and r["speed"] == 18:
            idx[r["city"], r["episode"]][r["policy"]] = r
    for comparison in ("due", "rolling", "distance_choice"):
        cities = defaultdict(list)
        for (city, _), policies in sorted(idx.items()):
            candidate, base = policies["service_guard"], policies[comparison]
            n = candidate["jobs"]
            cities[city].append(
                (
                    (base["late_jobs"] - candidate["late_jobs"]) * 100 / n,
                    (candidate["metres"] - base["metres"]) / (1000 * n),
                )
            )
        for area in ["all", *sorted(cities)]:
            strata = list(cities.values()) if area == "all" else [cities[area]]
            days = [day for stratum in strata for day in stratum]
            n = len(days)
            rng = random.Random(371)
            boot = [[], []]
            for _ in range(2000):
                sample = [
                    day for group in strata for day in rng.choices(group, k=len(group))
                ]
                for i in (0, 1):
                    boot[i].append(sum(day[i] for day in sample) / n)
            result = {
                "panel": "additional",
                "area": area,
                "speed": 18,
                "comparison": comparison,
                "days": n,
                "more_on_time_days": sum(d[0] > 0 for d in days),
                "equal_on_time_days": sum(d[0] == 0 for d in days),
                "fewer_on_time_days": sum(d[0] < 0 for d in days),
            }
            for i, label in enumerate(("on_time_pp", "km_per_job")):
                ordered = sorted(boot[i])
                result[label] = f"{mean(day[i] for day in days):.6f}"
                result[label + "_lo"] = f"{quantile(ordered, 0.025):.6f}"
                result[label + "_hi"] = f"{quantile(ordered, 0.975):.6f}"
            yield result


def csv_text(records):
    rows = iter(records)
    first = next(rows)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, first.keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument(
        "--write", action="store_true", help="regenerate the published tables"
    )
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = [
            r for result in pool.map(episode_rows, tasks(), chunksize=2) for r in result
        ]
    verify_archive(rows)
    tables = {
        "by-day.csv": rows,
        "summary.csv": summary(rows),
        "paired.csv": paired(rows),
    }
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        rendered = csv_text(table)
        path = OUT / name
        if args.write:
            path.write_text(rendered)
        elif path.read_text() != rendered:
            raise SystemExit(f"{path} differs from replay")
    print(
        f"Verified {len(rows):,} routes and {sum(r['decisions'] or 0 for r in rows):,} decisions."
    )


if __name__ == "__main__":
    main()
