"""Compare flags from counterfactual routes with each order's recorded pickup status."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction
from itertools import groupby
from pathlib import Path

from pickup_dispatch.model import episodes
from pickup_dispatch.replay import replay

ROOT = Path(__file__).resolve().parents[1]


def field_rows(episode):
    jobs = episode["jobs"]
    times = episode["observed_completion"]
    if len(times) != len(jobs):
        raise ValueError("Unaligned order timestamps")
    for job, when in zip(jobs, times, strict=True):
        order, released, _, due = job
        if when is not None and when < released:
            raise ValueError("Completion before acceptance")
        yield order, due - released, None if when is None else when > due


def fit_cutoff(pairs):
    """Exact F1 over distinct slack cutoffs; no positive reference means no alerts."""
    positives = sum(late for _, late in pairs)
    if not positives:
        return None
    best = Fraction(0)
    threshold = None
    count = hits = 0
    for slack, group in groupby(sorted(pairs), key=lambda pair: pair[0]):
        for _, late in group:
            count += 1
            hits += late
        score = Fraction(2 * hits, count + positives)
        if score > best:
            best, threshold = score, slack
    return threshold


def compare():
    history = defaultdict(list)
    for e in episodes():
        for _, slack, late in field_rows(e):
            if late is not None:
                history[e["city"]].append((e["day"], slack, late))
    daily = []
    for e in episodes(ROOT / "comparisons/guard-panel/episodes.jsonl.gz"):
        past = [(s, late) for day, s, late in history[e["city"]] if day < e["day"]]
        threshold = fit_cutoff(past)
        flagged = {}
        for rule in ("due", "service_guard"):
            flagged[rule] = {v[1] for v in replay(e, rule, 18)["visits"] if v[7] > 0}
        results = []
        for order, slack, observed in field_rows(e):
            results.append(
                [
                    order,
                    observed,
                    threshold is not None and slack <= threshold,
                    order in flagged["due"],
                    order in flagged["service_guard"],
                ]
            )
        daily.append(
            {
                "day": e["id"],
                "city": e["city"],
                "reference": len(past),
                "cutoff": threshold,
                "couriers": e["source_couriers"],
                "orders": results,
            }
        )
    if len(daily) != 180 or sum(len(e["orders"]) for e in daily) != 4320:
        raise ValueError("Unexpected evaluation panel")
    return daily


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    target = ROOT / "showcase/field-times.json"
    result = json.dumps(compare(), separators=(",", ":"), allow_nan=False) + "\n"
    if p.parse_args().write:
        target.write_text(result)
    elif target.read_text() != result:
        raise ValueError("Same-order field evidence differs")


if __name__ == "__main__":
    main()
