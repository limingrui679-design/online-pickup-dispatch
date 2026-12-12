"""Reproduce from https://github.com/limingrui679-design/online-pickup-dispatch/tree/088c630b605352cc851544fcc3d5945abddf7f8f."""

import argparse
import gzip
import hashlib
import json
import math
import random
from bisect import bisect_right
from collections import Counter
from datetime import date
from pathlib import Path

FILES = {
    "data/episodes.jsonl.gz": "17f0bc1baddd71b5c8bd1f1c33986f0925e916a0632ef97bf7a8c011e9d62ce3",
    "comparisons/guard-panel/episodes.jsonl.gz": "2d3584a4257ef8e72bf97a5ca1740d4a597521e7f3372b211957f46beaa978e2",
    "showcase/field-times.json": "44a832e0e4b338b66360604f572f805791755d8751f73548360ec4f520346713",
}
HERE = Path(__file__).resolve().parent


def verify_inputs(root):
    for name, digest in FILES.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected file digest: {name}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path, nargs="?", default=Path.cwd())
    cli.add_argument(
        "--write", action="store_true", help="replace the output next to the script"
    )
    args = cli.parse_args()
    root = args.repo.resolve()
    verify_inputs(root)
    result = compute(root)
    out = HERE / "results.json"
    if args.write:
        out.write_text(
            json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    elif not out.exists() or json.loads(out.read_text()) != result:
        raise ValueError(f"Results disagree with {out.name}")
    print(f"Verified {len(FILES)} inputs and {out.name}.")


def ordinal(day):
    # The source provides month and day. Only date differences within May-October matter.
    return date.fromisoformat("2001-" + day).toordinal()


def describe(e):
    earlier = []
    for order, release, opens, due in e["jobs"]:
        assert not earlier or release >= earlier[-1][1]
        slack = due - release
        # Use previously released locations and the visible order only.
        distance = min(
            (e["metres"][order][j] for j, t in earlier if t < release), default=-1
        )
        tokens = (
            bisect_right([3600, 5400, 7200, 9000, 10800, 14400], slack),
            bisect_right([5400, 9000], due - opens),
            (e["local_first_accept_second"] + release) // 7200,
            bisect_right([0, 100, 500, 1500], distance),
            bisect_right([500, 1500, 3000], e["metres"][0][order]),
        )
        tie = hashlib.sha256(f"triage-1|{e['id']}|{order}".encode()).hexdigest()
        yield order, slack, tokens, tie
        earlier.append((order, release))


def labels(e):
    assert len(e["jobs"]) == len(e["observed_completion"]) == 24
    return {job[0] for job, t in zip(e["jobs"], e["observed_completion"]) if t > job[3]}


def fit(train):
    totals, late = Counter(), Counter()
    positives = n = 0
    for e in train:
        truth = labels(e)
        for order, _, tokens, _ in describe(e):
            totals.update(enumerate(tokens))
            if order in truth:
                late.update(enumerate(tokens))
                positives += 1
            n += 1
    rate = positives / n

    def score(tokens):
        # Product of smoothed empirical bin rates; a ranking score, not a probability.
        return math.prod(
            (late[k] + 100 * rate) / (totals[k] + 100) for k in enumerate(tokens)
        )

    return score, {"orders": n, "late": positives}


def trial(e, guard_rows, score):
    rows = list(describe(e))
    guard = {a[0] for a in guard_rows if a[4]}
    k = len(guard)
    windows = sorted(rows, key=lambda r: (r[1], r[3]))
    risk = sorted(rows, key=lambda r: (-score(r[2]), r[3]))
    shuffled = sorted(rows, key=lambda r: r[3])
    orders = {"guard": guard}
    for name, ranked in [("window", windows), ("risk", risk), ("shuffle", shuffled)]:
        orders[name] = {r[0] for r in ranked[:k]}
        orders[name + "_fixed"] = {r[0] for r in ranked[:2]}
    assert all(
        len(s) == (2 if name.endswith("_fixed") else k) for name, s in orders.items()
    )
    truth = labels(e)
    assert {a[0] for a in guard_rows if a[1]} == truth
    counts = {name: len(s & truth) for name, s in orders.items()}
    return dict(counts, late=len(truth), budget=k, uniform_mean=k * len(truth) / 24)


def summarize(rows):
    totals = {k: sum(r[k] for r in rows) for k in rows[0]}
    totals["uniform_mean"] = round(totals["uniform_mean"], 4)
    totals["fixed_budget"] = len(rows) * 2
    totals["zero_budget_days"] = sum(not r["budget"] for r in rows)
    totals["late_on_zero_budget_days"] = sum(r["late"] for r in rows if not r["budget"])
    return totals


def random_tail(rows, hit_count):
    # Independent uniform k-of-24 subsets, conditional on each day's slot and late counts.
    pmf = [1.0]
    for row in rows:
        k, m = row["budget"], row["late"]
        if not k * m:
            continue
        probs = [
            math.comb(m, h) * math.comb(24 - m, k - h) / math.comb(24, k)
            for h in range(min(k, m) + 1)
        ]
        updated = [0.0] * (len(pmf) + len(probs) - 1)
        for i, a in enumerate(pmf):
            for j, b in enumerate(probs):
                updated[i + j] += a * b
        pmf = updated
    assert abs(sum(pmf) - 1) < 1e-9
    return round(sum(pmf[hit_count:]), 6)


def compute(root):
    source, panel, export = FILES
    with gzip.open(root / source, "rt") as stream:
        original = [json.loads(r) for r in stream]
    with gzip.open(root / panel, "rt") as stream:
        test = [json.loads(r) for r in stream]
    existing = {r["day"]: r["orders"] for r in json.loads((root / export).read_text())}
    assert {e["id"] for e in test} == set(existing) and len(existing) == 180
    start = min(ordinal(e["day"]) for e in test)
    history = [e for e in original if ordinal(e["day"]) < start - 7]
    assert all(
        ordinal(e["day"]) * 86400
        + e["local_first_accept_second"]
        + max(e["observed_completion"])
        < start * 86400
        for e in history
    )
    city_results, rows, training = {}, {}, {}
    for city in sorted({e["city"] for e in test}):
        score, training[city] = fit([e for e in history if e["city"] != city])
        rows[city] = [
            trial(e, existing[e["id"]], score) for e in test if e["city"] == city
        ]
        assert len(rows[city]) == 36
        city_results[city] = summarize(rows[city])
    all_rows = [r for days in rows.values() for r in days]
    overall = summarize(all_rows)
    assert (overall["budget"], overall["guard"], overall["late"]) == (285, 10, 46)
    rng = random.Random(9186)
    ci = {
        "guard_minus_window": [],
        "risk_minus_guard": [],
        "risk_minus_window_fixed": [],
    }
    for _ in range(10000):
        draw = [day for days in rows.values() for day in rng.choices(days, k=len(days))]
        for key, (a, b) in zip(
            ci, (("guard", "window"), ("risk", "guard"), ("risk_fixed", "window_fixed"))
        ):
            ci[key].append(sum(r[a] - r[b] for r in draw))
    return {
        "training_last_day": max(e["day"] for e in history),
        "test_first_day": min(e["day"] for e in test),
        "training_by_excluded_city": training,
        "total": overall,
        "by_city": city_results,
        "uniform_probability_at_least_guard_hits": random_tail(
            all_rows, overall["guard"]
        ),
        "paired_hit_difference_ci95": {
            k: [sorted(v)[249], sorted(v)[9749]] for k, v in ci.items()
        },
    }


if __name__ == "__main__":
    main()
