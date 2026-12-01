"""Aggregate matched city-day replays and draw the operational decision surface."""

import argparse
import csv
import gzip
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CITIES = {
    "cq": "Chongqing",
    "hz": "Hangzhou",
    "jl": "Jilin",
    "sh": "Shanghai",
    "yt": "Yantai",
}


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def effects(a, b, grouping):
    """Paired percentile interval for the mean reduction in minutes per city-day."""
    delta = defaultdict(list)
    for eid in sorted(a):
        delta[grouping[eid]].append((b[eid]["score"] - a[eid]["score"]) / 60)
    all_d = [x for values in delta.values() for x in values]
    rng = random.Random(731973)
    draws = []
    for _ in range(2000):
        sampled = sum(
            sum(rng.choices(values, k=len(values))) for values in delta.values()
        )
        draws.append(sampled / len(all_d))
    draws.sort()
    return (
        statistics.mean(all_d),
        draws[49],
        draws[1949],
        sum(x > 0 for x in all_d),
        sum(x < 0 for x in all_d),
    )


def aggregate(data):
    jobs = sum(r["jobs"] for r in data)
    return {
        "episodes": len(data),
        "scheduled": jobs,
        "on_time_pct": 100 * (1 - sum(r["late_jobs"] for r in data) / jobs),
        "km_per_task": sum(r["metres"] for r in data) / 1000 / jobs,
        "late_min_per_task": sum(r["tardy_seconds"] for r in data) / 60 / jobs,
        "score_min_per_episode": sum(r["score"] for r in data) / 60 / len(data),
        "reassignments_per_episode": sum(r["reassignments"] for r in data) / len(data),
    }


def run(out, plot=False):
    with (out / "episode_scores.csv").open() as f:
        raw = [
            {
                k: (v if k in ("episode", "city", "policy") else int(v))
                for k, v in r.items()
            }
            for r in csv.DictReader(f)
        ]
    bundles = defaultdict(dict)
    cities = {}
    for r in raw:
        cities[r["episode"]] = r["city"]
        geos = (
            ("all", r["city"], "development")
            if r["city"] != "sh"
            else ("all", r["city"])
        )
        for g in geos:
            bundles[g, r["speed"], r["size"], r["policy"]][r["episode"]] = r
    table = []
    mapped = {}
    for (g, s, n, p), data in sorted(bundles.items()):
        row = {
            "cohort": g,
            "speed": s,
            "size": n,
            "policy": p,
            **aggregate(data.values()),
        }
        table.append(row)
        mapped[g, s, n, p] = row
    write_csv(out / "operating_points.csv", table)
    pairs = []
    for g in ("all", "development", "sh", *tuple(x for x in CITIES if x != "sh")):
        for s in (12, 18, 24):
            for n, policy, baseline in [
                (24, "rolling", "due"),
                (24, "rolling", "nearest"),
                (24, "rolling", "locked"),
                (7, "hindsight", "exact_visible"),
            ] + (
                [(7, "notice_10m", "exact_visible"), (7, "hindsight", "notice_10m")]
                if s == 18
                else []
            ):
                a = bundles[g, s, n, policy]
                b = bundles[g, s, n, baseline]
                mean, lo, hi, wins, losses = effects(a, b, cities)
                pairs.append(
                    {
                        "cohort": g,
                        "speed": s,
                        "size": n,
                        "policy": policy,
                        "baseline": baseline,
                        "paired_days": len(a),
                        "score_reduction_min_per_day": mean,
                        "bootstrap_lower": lo,
                        "bootstrap_upper": hi,
                        "lower_score_days": wins,
                        "equal_score_days": len(a) - wins - losses,
                        "higher_score_days": losses,
                    }
                )
    write_csv(out / "paired.csv", pairs)

    def pair(g, s, n, p, b):
        return next(
            v
            for v in pairs
            if (v["cohort"], v["speed"], v["size"], v["policy"], v["baseline"])
            == (g, s, n, p, b)
        )

    base = mapped["all", 18, 24, "due"]
    rolling = mapped["all", 18, 24, "rolling"]
    d = pair("all", 18, 24, "rolling", "due")
    sh = pair("sh", 18, 24, "rolling", "due")
    note = pair("all", 18, 7, "notice_10m", "exact_visible")
    oracle = pair("all", 18, 7, "hindsight", "exact_visible")
    lines = [
        "# Dispatch decision memo",
        "",
        f"The working scenario has two couriers, six places in each bag and 18 km/h travel. On {base['episodes']} region half-hours ({base['scheduled']:,} actual accepted requests), earliest-due and rolling insertion finished {base['on_time_pct']:.1f}% and {rolling['on_time_pct']:.1f}% of simulated services on time. They travelled {base['km_per_task']:.2f} and {rolling['km_per_task']:.2f} modelled km per pickup.",
        "",
        f"Changing from earliest-due to insertion reduced the prespecified score by {d['score_reduction_min_per_day']:.1f} minutes of score per sampled block on average (paired city-day bootstrap 95% interval {d['bootstrap_lower']:.1f} to {d['bootstrap_upper']:.1f}). A positive reduction favours insertion. It won {d['lower_score_days']} blocks, tied {d['equal_score_days']} and lost {d['higher_score_days']}. Shanghai was reserved for geographic replication. Its corresponding change was {sh['score_reduction_min_per_day']:.1f} [{sh['bootstrap_lower']:.1f}, {sh['bootstrap_upper']:.1f}].",
        "",
        "## Main service and travel trade-offs",
        "",
        "| Policy | On-time pickups | km / pickup | Late min / pickup | Tentative owner changes / block | Score min / block |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for p in ("due", "nearest", "rolling", "locked"):
        v = mapped["all", 18, 24, p]
        lines.append(
            f"| {p} | {v['on_time_pct']:.1f}% | {v['km_per_task']:.3f} | {v['late_min_per_task']:.2f} | {v['reassignments_per_episode']:.1f} | {v['score_min_per_episode']:.1f} |"
        )
    lines.extend(
        [
            "",
            "The locked policy keeps existing tentative courier assignments and can still reorder each route. Its comparison with rolling insertion measures the cost or benefit of permitting a pending pickup to change hands. Dispatched legs are irrevocable in all replays.",
            "",
            "## Five-city comparison at the primary speed",
            "",
            "| City | Sampled days | Due / rolling on time | Due / rolling km per pickup | Mean score reduction and paired 95% interval (min/block) |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for city, full in CITIES.items():
        a = mapped[city, 18, 24, "due"]
        b = mapped[city, 18, 24, "rolling"]
        v = pair(city, 18, 24, "rolling", "due")
        lines.append(
            f"| {full}{' (holdout)' if city == 'sh' else ''} | {a['episodes']} | {a['on_time_pct']:.1f}% / {b['on_time_pct']:.1f}% | {a['km_per_task']:.3f} / {b['km_per_task']:.3f} | {v['score_reduction_min_per_day']:.1f} [{v['bootstrap_lower']:.1f}, {v['bootstrap_upper']:.1f}] |"
        )
    lines.extend(
        [
            "",
            "## Information available to the dispatcher",
            "",
            f"For matched seven-job prefixes at 18 km/h, giving the same rolling exact solver ten minutes of additional notice reduced its score by {note['score_reduction_min_per_day']:.2f} minutes per block [{note['bootstrap_lower']:.2f}, {note['bootstrap_upper']:.2f}]. With knowledge of the complete seven-job instance, the verified optimum improved on zero-notice exact replanning by {oracle['score_reduction_min_per_day']:.2f} minutes per block. Early notice allowed the planner to wait for a better sequence. Every departure still occurred after the recorded acceptance.",
            "",
            "| Travel speed | Zero-notice exact score (min/block) | Hindsight optimum | Paired gap [95% interval] |",
            "|---:|---:|---:|---:|",
        ]
    )
    for s in (12, 18, 24):
        a = mapped["all", s, 7, "exact_visible"]
        b = mapped["all", s, 7, "hindsight"]
        v = pair("all", s, 7, "hindsight", "exact_visible")
        lines.append(
            f"| {s} km/h | {a['score_min_per_episode']:.2f} | {b['score_min_per_episode']:.2f} | {v['score_reduction_min_per_day']:.2f} [{v['bootstrap_lower']:.2f}, {v['bootstrap_upper']:.2f}] |"
        )
    with gzip.open(ROOT / "data/episodes.jsonl.gz", "rt") as f:
        inputs = [json.loads(x) for x in f]
    historical = [
        (obs, j[2], j[3])
        for ep in inputs
        for obs, j in zip(ep["observed_completion"], ep["jobs"])
        if obs is not None
    ]
    with (out / "sensitivity.csv").open() as f:
        variants = defaultdict(dict)
        for row in csv.DictReader(f):
            values = {
                k: int(v)
                for k, v in row.items()
                if k not in ("case", "city", "policy", "episode")
            }
            variants[row["case"], row["policy"]][row["episode"]] = values
    first_visible = sum(e["jobs"][6][1] <= 600 for e in inputs)
    spread_visible = sum(e["jobs"][23][1] <= 600 for e in inputs)
    zero = variants["spread", "exact_visible"]
    notice = variants["spread", "notice_10m"]
    perfect = variants["spread", "hindsight"]
    gain, low, high, better, worse = effects(notice, zero, cities)
    remaining = statistics.mean(
        (notice[i]["score"] - perfect[i]["score"]) / 60 for i in notice
    )
    med = statistics.median(
        (zero[i]["score"] - notice[i]["score"]) / 60 for i in notice
    )
    e_due, e_roll = (
        aggregate(variants["early_allowed", p].values()) for p in ("due", "rolling")
    )
    lines.extend(
        [
            "",
            "## Sensitivity to sample timing and early service",
            "",
            f"The first seven acceptances fit inside ten minutes in **{first_visible}/{len(inputs)}** blocks. The ten-minute rule therefore sees the complete prefix at time zero in most of the primary information comparison. Taking the first, fifth, ninth, thirteenth, seventeenth, twenty-first and twenty-fourth accepted jobs reduced the corresponding count to **{spread_visible}/{len(inputs)}**.",
            "",
            f"On these more widely spaced jobs, the mean gain from ten minutes of notice was {gain:.2f} weighted minutes [{low:.2f}, {high:.2f}]. The median paired gain was {med:.2f}. Notice lowered the score on {better} days, raised it on {worse}, and tied on {len(inputs) - better - worse}. The remaining mean gap to the exact hindsight optimum was {remaining:.2f}. The two samples describe different arrival patterns.",
            "",
            f"In a separate sensitivity allowing service immediately after acceptance, earliest-due and insertion achieved {e_due['on_time_pct']:.2f}% and {e_roll['on_time_pct']:.2f}% on time, with {e_due['km_per_task']:.2f} and {e_roll['km_per_task']:.2f} km per pickup. The original records include early pickups, so the meaning of the opening time matters to the operational recommendation.",
            "",
            "These two comparisons followed inspection of the primary sample. [Sensitivity results](sensitivity.csv) · [Additional route histories](sensitivity_routes.jsonl.gz)",
        ]
    )
    lines.extend(
        [
            "",
            "## Original operations and a field decision",
            "",
            f"The sample contains {len(historical):,} observed completions at or after acceptance out of {base['scheduled']:,} tasks. Of these, {sum(t <= end for t, _, end in historical):,} completed by the recorded deadline and {sum(t < start for t, start, _ in historical):,} finished before the window opened. Historical couriers could serve early. The replay requires service to begin at or after opening, uses a shared historical region-centre proxy and assumes fixed capacity and speed. Its measures apply to the sampled busy blocks.",
            "",
            "A dispatcher who prioritises deadlines can compare the late-stop and distance columns, then inspect individual routes in the CLI. A field trial would record vehicle locations at availability, actual travel times, bag capacity and the operational cost of changing a tentative assignment. Those measurements would determine whether the replay's preferred policy transfers to an actual service area.",
            "",
            "[All city and speed combinations](operating_points.csv) · [Paired differences](paired.csv) · [Episode scores](episode_scores.csv) · [Route decisions](routes.jsonl.gz) · [Sampling flow](../data/cohort.json) · [Source and methods](../PROTOCOL.md)",
        ]
    )
    (out / "REPORT.md").write_text("\n".join(lines) + "\n")
    if plot:
        from tools.figure import draw

        draw(mapped, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT / "results")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.plot)
