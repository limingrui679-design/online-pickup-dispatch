"""Retain training counts and per-slot first candidates only, with no package identifiers."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from product.validation.extension import experiment as stream
from tools.download import fetch, verified

from .audit import transfer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def compress(path):
    a, due, pickup, ids = stream.read(path)
    close = stream.slots(a)
    opened = (close < due) & (close < pickup)
    at_risk = opened & (a < stream.START) & (pickup < stream.START)
    codes = stream.features(a, due, close)[-1]
    truth = pickup > due
    n = np.bincount(codes[at_risk], minlength=546)
    late = np.bincount(codes[at_risk & truth], minlength=546)
    seen = a >= stream.START
    if not (a[seen] < stream.START + stream.DAY * 61).all():
        raise ValueError("test window")
    candidates = np.flatnonzero(opened & seen)
    order = np.lexsort((ids[candidates], a[candidates], close[candidates]))
    positions = candidates[order]
    slots, first = np.unique(close[positions], return_index=True)
    days = (slots - stream.START - 1) // stream.DAY
    logs = [[] for _ in range(61)]
    for day, left, right in zip(days, first, [*first[1:], len(positions)]):
        if len(logs[day]) >= 20:
            continue
        live = positions[left:right]
        # For equal scores the earliest arrival wins. Keep that row per risk cell.
        _, index = np.unique(codes[live], return_index=True)
        earliest = live[np.argmin(due[live])]
        reps = live[np.sort(index)]
        logs[day].append(
            [
                int(truth[earliest]),
                codes[reps].tolist(),
                truth[reps].astype(int).tolist(),
            ]
        )
    if any(len(entries) != 20 for entries in logs):
        raise ValueError("review day lacks 20 slots")
    local, trained = stream.fit(a[~seen], due[~seen], pickup[~seen])
    _, reference = stream.replay(local, a[seen], due[seen], pickup[seen], ids[seen])
    if sum(n) != trained:
        raise ValueError("training mismatch")
    for method in ("risk", "deadline"):
        expected = reference["first_20"][method][0].astype(int)
        actual = [
            y[int(np.argmax(local[key]))] if method == "risk" else baseline
            for day in logs
            for baseline, key, y in day
        ]
        np.testing.assert_array_equal(expected, actual)
    return {
        "trials": n.tolist(),
        "late": late.tolist(),
        "arrivals": int(seen.sum()),
        "days": logs,
    }


def verify_donors(panel, sources):
    """Run both transported policies against all candidates before compression."""
    training = {}
    for name, path in sorted(sources.items()):
        a, d, p, _ = stream.read(path)
        training[name] = tuple(x[a < stream.START] for x in (a, d, p))
    for city, path in sorted(sources.items()):
        donors = [v for k, v in training.items() if k != city]
        pooled = stream.fit(*(np.concatenate(group) for group in zip(*donors)))[0]
        average = sum(stream.fit(*v)[0] for v in donors) / len(donors)
        reference = transfer(panel, city)
        data = stream.read(path)
        batch = [x[data[0] >= stream.START] for x in data]
        for name, model in (("pooled", pooled), ("equal_city", average)):
            np.testing.assert_allclose(model, reference[name], rtol=0, atol=1e-14)
            _, out = stream.replay(model, *batch)
            hits = [
                y[int(np.argmax(model[key]))]
                for day in panel[city]["days"]
                for _, key, y in day
            ]
            np.testing.assert_array_equal(hits, out["first_20"]["risk"][0].astype(int))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/city-transfer")
    parser.add_argument("--write", action="store_true")
    opts = parser.parse_args()
    manifest = (ROOT / "data/sources.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != stream.PIN:
        raise ValueError("unexpected source manifest")
    out, sources = {}, {}
    opts.cache.mkdir(parents=True, exist_ok=True)
    for key, (city, _, size, digest) in sorted(json.loads(manifest)["files"].items()):
        path = opts.cache / f"{key}.parquet"
        if not path.exists():
            fetch(key, opts.cache)
        if not verified(path, size, digest):
            raise ValueError(f"input mismatch for {city}")
        sources[city] = path
        out[city] = compress(path)
        print(city, out[city]["arrivals"], flush=True)
    verify_donors(out, sources)
    raw = json.dumps(out, sort_keys=True, separators=(",", ":")).encode()
    dest = HERE / "cells.json.gz"
    if opts.write:
        dest.write_bytes(gzip.compress(raw, mtime=0))
    if gzip.decompress(dest.read_bytes()) != raw:
        raise ValueError("unexpected compressed cohort")


if __name__ == "__main__":
    main()
