"""Can a city trade hourly review slots across the day without future arrivals?"""
import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PIN = "1f9f9c84d1185ab906cf5152045d8a5734d1e5364e58d472b0fbf1b0a13e1723"
PROJECTION = "0ddff3533b89de34ee3dd038f9b71bc84f3d7d4c6a9de73d3cdd2e3fad94adc6"
CODES = "abcdefghijklABCDEFGHIJKL0123456789XY"
CITIES = ("cq", "hz", "jl", "sh", "yt")
FIRST, LAST, CAP = 8, 18, 24
RULES = ["first", "hourly", "slack", "pooled", "offline"]
NAMES = ["First two per hour", "Risk · two per hour", "Urgency · daily pool",
         "Risk · daily pool", "Full roster · risk"]


def days(month, n):
    return [(date(2000, month, 1) + timedelta(days=i)).strftime("%m-%d") for i in range(n)]


TRAIN, TEST = days(7, 55), days(9, 61)


def load(root):
    pins = (root / "data/sources.json").read_bytes()
    assert hashlib.sha256(pins).hexdigest() == PIN
    path = HERE / "arrival_bands.csv"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == PROJECTION
    data = {}
    with path.open() as file:
        for row in csv.DictReader(file):
            city, day, hour = row["city"], row["day"], int(row["hour"])
            assert city in CITIES and day in TRAIN + TEST and FIRST <= hour < LAST
            key = (city, day, hour)
            assert key not in data and 0 < len(row["sequence"]) <= CAP
            data[key] = [divmod(CODES.index(code), 12) for code in row["sequence"]]
            assert all(label in (0, 1) for label, _ in data[key])
    return data


def fit(data, cities):
    """Shrink city-hour-band rates to same-city band rates and a city prior."""
    joint = np.zeros((LAST - FIRST, 12, 2))
    mass = np.zeros(((LAST - FIRST) * CAP, 12))
    for city, day in ((c, d) for c in cities for d in TRAIN):
        for hour in range(FIRST, LAST):
            for pos, (label, bucket) in enumerate(data.get((city, day, hour), [])):
                joint[hour - FIRST, bucket, label] += 1
                mass[(hour - FIRST) * CAP + pos, bucket] += 1
    prior = joint[:, :, 1].sum() / joint.sum()
    parent = (joint[:, :, 1].sum(axis=0) + 100 * prior) / (joint.sum(axis=(0, 2)) + 100)
    rate = (joint[:, :, 1] + 50 * parent) / (joint.sum(axis=2) + 50)
    scores = np.repeat(rate, CAP, axis=0)
    slack = np.broadcast_to(1 / (1 + np.arange(12)), scores.shape)
    mass /= len(TRAIN) * len(cities)
    assert np.max(mass.sum(axis=1)) < 1.000001
    return scores, slack, mass


def thresholds(score, mass, k):
    """Opportunity cost of spending one of k slots at each possible arrival position."""
    future = np.zeros(k + 1)
    result = np.full((len(score), k + 1), np.inf)
    for i in reversed(range(len(score))):
        opportunity = np.diff(future)
        result[i, 1:] = opportunity
        extra = mass[i] @ np.maximum(0, score[i, :, None] - opportunity)
        future[1:] += extra
        assert min(np.diff(future)) > -1e-10
    return result


def allocate(reveals, utility, cut, budget, reset):
    """Consume an iterator. At each release, the choice is irrevocable."""
    used, remaining, previous = [], budget, -1
    for slot, band in reveals:
        assert slot > previous
        if reset and slot // CAP != previous // CAP:
            remaining = budget
        if remaining and utility[slot, band] + 1e-12 >= cut[slot, remaining]:
            used.append(slot)
            remaining -= 1
        previous = slot
    return used


def evaluate(data, city, k, held_out=False):
    pool = [c for c in CITIES if c != city] if held_out else [city]
    score, urgency, mass = fit(data, pool)
    day_limit = k * (LAST - FIRST)
    hourly = np.vstack([thresholds(score[i:i + CAP], mass[i:i + CAP], k)
                        for i in range(0, len(score), CAP)])
    pooled, short = thresholds(score, mass, day_limit), thresholds(urgency, mass, day_limit)
    results = []
    for day in TEST:
        stream = []
        truth = set()
        for hour in range(FIRST, LAST):
            for j, (late, band) in enumerate(data.get((city, day, hour), [])):
                slot = (hour - FIRST) * CAP + j
                stream.append((slot, band))
                if late:
                    truth.add(slot)
        picked = {
            "first": [slot for slot, _ in stream if slot % CAP < k],
            "hourly": allocate(iter(stream), score, hourly, k, True),
            "slack": allocate(iter(stream), urgency, short, day_limit, False),
            "pooled": allocate(iter(stream), score, pooled, day_limit, False),
            "offline": [s for s, b in sorted(stream, key=lambda x: (-score[x], x[0]))[:day_limit]],
        }
        assert all(len(set(v)) == len(v) <= day_limit for v in picked.values())
        assert max(Counter(i // CAP for i in picked["hourly"]).values(), default=0) <= k
        # The same observed prefix must produce exactly the same decisions.
        if k == 2:
            for end in (47, 120, 199):
                prefix = ((s, b) for s, b in stream if s < end)
                assert allocate(prefix, score, pooled, day_limit, False) == [
                    s for s in picked["pooled"] if s < end]
        # A score-based hindsight bound concerns estimated reward only.
        weights = {i: score[i, b] for i, b in stream}
        hindsight = sum(sorted(weights.values(), reverse=True)[:day_limit])
        assert all(sum(weights[i] for i in picks) <= hindsight + 1e-10 for picks in picked.values())
        assert abs(sum(weights[i] for i in picked["offline"]) - hindsight) <= 1e-10
        hits = {name: len(truth.intersection(seq)) for name, seq in picked.items()}
        assert all(x <= len(truth) for x in hits.values())
        results.append({"city": city, "day": day, "n": len(stream), "late": len(truth),
                        "count": {name: len(seq) for name, seq in picked.items()}, "hits": hits})
    return results


def stats(records):
    n, labels = sum(d["n"] for d in records), sum(d["late"] for d in records)
    out = {"requests": n, "late": labels, "city_days": len(records)}
    for rule in RULES:
        used = sum(r["count"][rule] for r in records)
        hits = sum(r["hits"][rule] for r in records)
        expected = sum(r["count"][rule] * r["late"] / max(1, r["n"]) for r in records)
        out[rule] = {"alerts": used, "hits": hits, "precision_pct": round(100 * hits / used, 3),
                     "recall_pct": round(100 * hits / labels, 3), "random_same_count": round(expected, 2)}
    return out


def report(data):
    policies = {str(k): [r for city in CITIES for r in evaluate(data, city, k)] for k in (1, 2, 3)}
    cases = {k: stats(records) for k, records in policies.items()}
    records, base = policies["2"], cases["2"]
    assert base["requests"] == 69719 and base["late"] == 781
    city = {c: stats([r for r in records if r["city"] == c]) for c in CITIES}
    transfer = stats([r for c in CITIES for r in evaluate(data, c, 2, held_out=True)])
    by_month = {m: stats([r for r in records if r["day"][:2] == m]) for m in ("09", "10")}
    # Exact matched-use diagnostic. The main analysis retains sparse hours and unused slots.
    matched = [r for r in records if all(n == 20 for n in r["count"].values())]
    daily = [sum(r["hits"]["pooled"] - r["hits"]["hourly"] for r in records if r["day"] == day)
             for day in TEST]
    rng = np.random.default_rng(731)
    starts = rng.integers(len(daily), size=(10000, 9))
    ids = ((starts[:, :, None] + np.arange(7)) % len(daily)).reshape(-1, 63)[:, :61]
    diffs = np.array(daily)[ids].sum(axis=1)
    lo, hi = (int(v) for v in np.quantile(diffs, [0.025, 0.975], method="nearest"))
    assert sum(daily) == base["pooled"]["hits"] - base["hourly"]["hits"]
    first_delta = [sum(r["hits"]["hourly"] - r["hits"]["first"] for r in records if r["day"] == day)
                   for day in TEST]
    hourly_ci = [int(x) for x in np.quantile(np.array(first_delta)[ids].sum(axis=1),
                                             [0.025, 0.975], method="nearest")]
    rows = [[name, base[rule]["hits"],
             f"{base[rule]['alerts']:,} alerts · {base[rule]['precision_pct']:.2f}% precision"]
            for name, rule in zip(NAMES, RULES)]
    return {
        "title": "Should pickup alerts share a daily budget?",
        "answer": (f"Across {base['requests']:,} arrivals, hourly risk alerts caught {base['hourly']['hits']} "
                   f"of {base['late']} late pickups. Pooling the same daily cap caught {base['pooled']['hits']}. "
                   f"The paired weekly resampling range for pooling was {lo} to +{hi} hits, including zero."),
        "metric": "Late pickups flagged (orders)",
        "unit": "", "digits": 0, "rows": rows,
        "method": "Fit on July 1–August 24, then replay September–October releases in five cities. At each arrival, compare its score to the estimated value of saving one review. Reserve two slots per hour or pool 20 per city-day. Full roster ranks all daily scores in hindsight, without outcomes.",
        "boundary": "These are the first 24 eligible orders in each daytime hour. Alert counts vary under the same daily cap. A correct flag does not establish that a delay could have been prevented.",
        "source": "Cainiao AI · LaDe-P · five published city files",
        "sourceUrl": "https://huggingface.co/datasets/Cainiao-AI/LaDe-P",
        "details": {"fitting_orders": sum(len(v) for (_, d, _), v in data.items() if d in TRAIN),
                    "by_daily_budget": {str(10 * int(k)): x for k, x in cases.items()},
                    "cities": city, "months": by_month, "other_cities_training": transfer,
                    "hourly_minus_first": {"paired_daily": first_delta, "week_resample": hourly_ci}, "matched_full_use": stats(matched),
                    "pooled_minus_hourly": {"paired_daily": daily, "week_resample": [lo, hi]}},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = report(load(args.root))
    file = HERE / "results.json"
    if args.check:
        if json.loads(file.read_text()) != result:
            raise SystemExit("Pickup result mismatch")
    else:
        file.write_text(json.dumps(result, indent=2) + "\n")
    print(result["answer"])
