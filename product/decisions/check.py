"""Refit city donors while keeping target reviews and their outcomes fixed."""

import gzip
import hashlib
import json
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "comparisons/city_transfer"
PIN = "a90b990ef21b2d869348344986f29ed8da66c79512b57f7c2dae7f17d016b3fd"


def fit(cities):
    """Compute each cell directly along its three ancestors."""
    n = [sum(x) for x in zip(*(c["trials"] for c in cities), strict=True)]
    y = [sum(x) for x in zip(*(c["late"] for c in cities), strict=True)]
    if (
        len(n) != 546
        or len(y) != 546
        or sum(n) == 0
        or any(a < 0 or a > b for a, b in zip(y, n))
    ):
        raise ValueError("Invalid training table")
    rate = sum(y) / sum(n)
    result = []
    for j in range(546):
        v = rate
        for w, k in ((42, 100), (6, 50), (1, 50)):
            start = j // w * w
            v = (sum(y[start : start + w]) + k * v) / (sum(n[start : start + w]) + k)
        result.append(v)
    return result


def models(donors, fitted, source):
    if not donors or len(set(donors)) != len(donors):
        raise ValueError("Expected distinct donors")
    means = [sum(v) / len(v) for v in zip(*(fitted[c] for c in donors))]
    # An adversary drops the highest contributor to each candidate's score.
    # Sum the remaining values directly to keep exact ties deterministic.
    floor = [
        sum(sorted(v)[:-1]) / (len(v) - 1) if len(v) > 1 else v[0]
        for v in zip(*(fitted[c] for c in donors))
    ]
    return (means, fit([source[c] for c in donors]), floor)


def pick(cells, scores):
    # Input retains the first accepted candidate per cell, in tie order.
    return max(range(len(cells)), key=lambda i: scores[cells[i]])


def replay(slots, model, reference):
    totals = [0] * 6
    for (deadline, cells, outcomes), base in zip(slots, reference, strict=True):
        index = pick(cells, model)
        hit = outcomes[index]
        totals[0] += hit
        totals[1] += index != base
        totals[2] += hit > outcomes[base]
        totals[3] += hit < outcomes[base]
        totals[4] += hit > deadline
        totals[5] += hit < deadline
    return totals


def build():
    raw = (DATA / "cells.json.gz").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Changed sufficient statistics")
    source = json.loads(gzip.decompress(raw))
    old = json.loads((DATA / "results.json").read_text())["city_hits"]
    cities = sorted(source)
    if len(cities) != 5:
        raise ValueError("Expected five cities")
    fitted = {k: fit([v]) for k, v in source.items()}
    panel = []
    for i, target in enumerate(cities):
        others = [j for j in range(5) if i != j]
        days = source[target]["days"]
        if len(days) != 61 or any(len(day) != 20 for day in days):
            raise ValueError("Review calendar")
        # The target is absent from both the smoothing prior and donor fits.
        allowed = {j: source[cities[j]] for j in others}
        hist = {j: fitted[cities[j]] for j in others}
        whole = models(others, hist, allowed)
        references = []
        for block in (days[:30], days[30:]):
            slots = [s for d in block for s in d]
            refs = [[pick(c, m) for _, c, _ in slots] for m in whole]
            references.append((slots, refs))
        rows = {}
        for size in range(1, 5):
            for combo in combinations(others, size):
                key = "".join(map(str, combo))
                rules = models(combo, hist, allowed)
                rows[key] = [
                    [replay(slots, m, ref) for m, ref in zip(rules, refs)]
                    for slots, refs in references
                ]
        baseline = [sum(y for y, _, _ in slots) for slots, _ in references]
        key = "".join(map(str, others))
        for method, field in enumerate(("equal_city", "pooled")):
            if sum(b[method][0] for b in rows[key]) != old[target][field]:
                raise ValueError("Four-city replay")
        if sum(baseline) != old[target]["deadline"]:
            raise ValueError("Deadline comparator")
        for group in rows.values():
            for month, ms in enumerate(group):
                for j, (h, changed, win, loss, up, down) in enumerate(ms):
                    if (
                        h - win + loss != rows[key][month][j][0]
                        or h - up + down != baseline[month]
                        or changed < win + loss
                    ):
                        raise ValueError("Unpaired review changes")
        panel.append({"deadline": baseline, "full": key, "results": rows})
    return {"cities": cities, "panel": panel}


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    body = build()
    payload = (
        "export const measurements = "
        + json.dumps(body, separators=(",", ":"), sort_keys=True)
        + ";\n"
    )
    target = HERE.parent / "public" / "decision-data.js"
    if args.write:
        target.write_text(payload, encoding="utf-8")
    if target.read_text(encoding="utf-8") != payload:
        raise ValueError("Product replay changed")
    print("Replayed 6,100 paired slots under 15 donor sets and three ranking rules.")


if __name__ == "__main__":
    main()
