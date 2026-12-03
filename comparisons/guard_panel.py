"""Build or verify the additional LaDe-P release without running a dispatch policy."""

import argparse
import gzip
import hashlib
import io
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from tools.download import MANIFEST, ROOT

PANEL = ROOT / "comparisons/guard-panel"
LEGACY = ROOT / "data"
LIMIT = 36


def require(ok, message):
    if not ok:
        raise ValueError(message)


def latest_unused(eligible, excluded, limit=LIMIT):
    if limit < 1:
        raise ValueError("the panel must request at least one date")
    return sorted(set(eligible).difference(excluded))[-limit:]


def label(day):
    return (date(2000, 1, 1) + timedelta(days=int(day))).strftime("%m-%d")


def sha(body):
    return hashlib.sha256(body).hexdigest()


def json_lines(episodes):
    return "".join(
        json.dumps(e, separators=(",", ":"), sort_keys=True) + "\n" for e in episodes
    ).encode()


def load_legacy():
    body = gzip.decompress((LEGACY / "episodes.jsonl.gz").read_bytes())
    cohort = json.loads((LEGACY / "cohort.json").read_text())
    require(sha(body) == cohort["uncompressed_sha256"], "base episode digest")
    dates = defaultdict(set)
    for line in body.splitlines():
        row = json.loads(line)
        dates[row["city"]].add(row["day"])
    require(set(dates) == set(MANIFEST["files"]), "base cities")
    require(all(len(v) == LIMIT for v in dates.values()), "base city day count")
    return body, cohort, dates


def extract_city(raw, city, excluded):
    from tools.prepare import city_episodes

    eligible = []

    def include_both(days, previously_sampled):
        eligible.extend(map(label, days))
        require(
            set(map(label, previously_sampled)) == excluded,
            f"{city}: original selection changed",
        )
        return sorted([*previously_sampled, *latest_unused(days, previously_sampled)])

    rows, flow = city_episodes(city, raw, select_days=include_both)
    return rows, flow, eligible


def build(raw, out):
    legacy, cohort, excluded = load_legacy()
    original, additions, cities = [], [], {}
    for city in sorted(excluded):
        rows, flow, eligible = extract_city(raw, city, excluded[city])
        old_rows = [r for r in rows if r["day"] in excluded[city]]
        new_rows = [r for r in rows if r["day"] not in excluded[city]]
        original.extend(old_rows)
        additions.extend(new_rows)
        old_flow = cohort["cities"][city]
        for key in old_flow.keys() - {"sampled_episodes", "sampled_tasks"}:
            require(
                flow[key] == old_flow[key], f"{city}: source cohort changed at {key}"
            )
        chosen = [r["day"] for r in new_rows]
        cities[city] = {
            "source_rows": flow["source_rows"],
            "depot_calibration_orders": flow["calibration_orders"],
            "eligible_days": eligible,
            "base_last_day": max(excluded[city]),
            "panel_days": chosen,
            "days_after_base_last_day": sum(d > max(excluded[city]) for d in chosen),
            "panel_tasks": sum(len(r["jobs"]) for r in new_rows),
        }
        print(
            f"{city}: recovered {len(old_rows)} base and selected {len(new_rows)} new dates",
            flush=True,
        )
    require(
        json_lines(original) == legacy,
        "independent full reconstruction of original episodes",
    )
    body = json_lines(additions)
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as gz:
        gz.write(body)
    snapshot = {
        "source_revision": MANIFEST["revision"],
        "source_manifest_sha256": sha((LEGACY / "sources.json").read_bytes()),
        "base_uncompressed_sha256": sha(legacy),
        "panel_uncompressed_sha256": sha(body),
        "cities": cities,
        "panel_episodes": len(additions),
        "panel_tasks": sum(len(e["jobs"]) for e in additions),
        "city_day_overlap": len(
            {e["id"] for e in original} & {e["id"] for e in additions}
        ),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "episodes.jsonl.gz").write_bytes(buf.getvalue())
    (out / "manifest.json").write_text(
        json.dumps(snapshot, indent=2, sort_keys=True) + "\n"
    )
    verify(out)


def verify(out=PANEL):
    legacy, cohort, excluded = load_legacy()
    spec = json.loads((out / "manifest.json").read_text())
    body = gzip.decompress((out / "episodes.jsonl.gz").read_bytes())
    require(
        spec["source_manifest_sha256"] == sha((LEGACY / "sources.json").read_bytes()),
        "source manifest digest",
    )
    require(spec["source_revision"] == MANIFEST["revision"], "source revision")
    require(spec["base_uncompressed_sha256"] == sha(legacy), "base reference digest")
    require(spec["panel_uncompressed_sha256"] == sha(body), "panel digest")
    grouped = defaultdict(list)
    for line in body.splitlines():
        e = json.loads(line)
        require(e["id"] == f'{e["city"]}-{e["day"]}', "malformed city-day id")
        require(len(e["jobs"]) == 24 and e["source_couriers"] >= 2, "block eligibility")
        require(
            len(e["metres"]) == 25 and all(len(row) == 25 for row in e["metres"]),
            "depot and job distance matrix",
        )
        grouped[e["city"]].append(e)
    require(set(spec["cities"]) == set(grouped) == set(excluded), "evaluation cities")
    total_tasks = 0
    for city, rows in grouped.items():
        f = spec["cities"][city]
        base = cohort["cities"][city]
        eligible = f["eligible_days"]
        require(
            eligible == sorted(set(eligible)) and excluded[city] <= set(eligible),
            f"{city}: eligible-day census",
        )
        require(len(eligible) == base["eligible_city_days"], "eligible-day count")
        require(
            f["source_rows"] == base["source_rows"]
            and f["depot_calibration_orders"] == base["calibration_orders"],
            "source counts",
        )
        actual_days = [r["day"] for r in rows]
        left = sorted(set(eligible) - excluded[city])
        expected = left[-LIMIT:]
        require(actual_days == expected == f["panel_days"], f"{city}: date selection")
        require(set(actual_days).isdisjoint(excluded[city]), "base/panel overlap")
        last = max(excluded[city])
        require(
            f["base_last_day"] == last
            and f["days_after_base_last_day"] == sum(d > last for d in actual_days),
            "chronology",
        )
        tasks = sum(len(e["jobs"]) for e in rows)
        require(tasks == f["panel_tasks"], "per-city task count")
        total_tasks += tasks
    require(spec["city_day_overlap"] == 0, "overlap report")
    require(spec["panel_tasks"] == total_tasks, "total tasks")
    require(spec["panel_episodes"] == sum(map(len, grouped.values())), "total episodes")
    return spec


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--raw", type=Path, help="rebuild using the five publisher-hashed Parquet files"
    )
    p.add_argument("--out", type=Path, default=PANEL)
    args = p.parse_args()
    if args.raw:
        build(args.raw, args.out)
    else:
        report = verify(args.out)
        print(
            f"Verified {report['panel_episodes']} additional city-days, {report['panel_tasks']} tasks."
        )
