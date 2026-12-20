"""Cold-city review ranking. All fits and decisions replay from anonymous sufficient statistics."""

import argparse
import gzip
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
POLICIES = ("deadline", "local", "pooled", "equal_city")


def fit(histories):
    trials = [sum(values) for values in zip(*(h["trials"] for h in histories))]
    late = [sum(values) for values in zip(*(h["late"] for h in histories))]
    if (
        len(trials) != 546
        or len(late) != 546
        or not sum(trials)
        or any(p < 0 or p > n for p, n in zip(late, trials))
    ):
        raise ValueError("bad training counts")
    parent = [sum(late) / sum(trials)]
    for width, strength in [(42, 100), (6, 50), (1, 50)]:
        repeat = 546 // width // len(parent)
        parent = [
            (sum(late[j : j + width]) + strength * parent[j // width // repeat])
            / (sum(trials[j : j + width]) + strength)
            for j in range(0, 546, width)
        ]
    return parent


def transfer(training, city):
    others = [h for name, h in sorted(training.items()) if name != city]
    if len(others) != 4:
        raise ValueError("four donor cities required")
    equally = [sum(v) / 4 for v in zip(*(fit([h]) for h in others))]
    return {"pooled": fit(others), "equal_city": equally}


def winner(cells, model):
    """Repeated scores keep the first candidate in acceptance order."""
    return max(range(len(cells)), key=lambda j: model[cells[j]])


def score(days, models):
    if len(days) != 61 or any(len(slots) != 20 for slots in days):
        raise ValueError("missing dates or budget discrepancy")
    by_day = {rule: [] for rule in POLICIES}
    for slots in days:
        counts = dict.fromkeys(POLICIES, 0)
        for deadline, cells, labels in slots:
            if (
                not cells
                or len(cells) != len(set(cells))
                or min(cells) < 0
                or max(cells) >= 546
            ):
                raise ValueError("candidate representation")
            choices = {policy: winner(cells, model) for policy, model in models.items()}
            if len(cells) != len(labels) or any(
                y not in (0, 1) for y in [deadline, *labels]
            ):
                raise ValueError("bad outcomes")
            counts["deadline"] += deadline
            for name, idx in choices.items():
                counts[name] += labels[idx]
        for policy in POLICIES:
            by_day[policy].append(counts[policy])
    return by_day


def analyze(panel):
    if len(panel) != 5:
        raise ValueError("expected five cities")
    training = {
        city: {k: v[k] for k in ("trials", "late")} for city, v in panel.items()
    }
    daily = {}
    for name, v in sorted(panel.items()):
        scores = transfer(training, name)
        scores["local"] = fit([training[name]])
        daily[name] = score(v["days"], scores)
    combined = {
        p: [sum(v) for v in zip(*(r[p] for r in daily.values()))] for p in POLICIES
    }
    result = {
        "accepted": sum(h["arrivals"] for h in panel.values()),
        "slots": 61 * 20 * 5,
        "city_hits": {
            city: {r: sum(y) for r, y in d.items()} for city, d in daily.items()
        },
        "daily_hits": combined,
        "comparisons": {},
    }
    if (sum(combined["local"]), sum(combined["deadline"])) != (204, 209):
        raise ValueError("published references changed")
    rng = random.Random(918)
    samples = [
        [
            (start + j) % 61
            for start in (rng.randrange(61) for _ in range(9))
            for j in range(7)
        ][:61]
        for _ in range(10000)
    ]
    for policy in ("pooled", "equal_city"):
        for ref in ("deadline", "local"):
            delta = [x - y for x, y in zip(combined[policy], combined[ref])]
            totals = sorted(sum(delta[i] for i in s) for s in samples)
            drops = {
                city: sum(delta) - sum(v[policy]) + sum(v[ref])
                for city, v in daily.items()
            }
            result["comparisons"][policy + " minus " + ref] = {
                "gain": sum(delta),
                "seven_day_range": [totals[249], totals[9749]],
                "excluding_target": drops,
            }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    with gzip.open(HERE / "cells.json.gz", "rt") as f:
        result = analyze(json.load(f))
    out = HERE / "results.json"
    if parser.parse_args().write:
        out.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    if result != json.loads(out.read_text()):
        raise ValueError("review ledger mismatch")
    print(
        "Rebuilt 6,100 slots for four policies with five separate training exclusions."
    )
