"""Compare irrevocable review choices on the full five-city stream, with equal usage."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
PIN = "1f9f9c84d1185ab906cf5152045d8a5734d1e5364e58d472b0fbf1b0a13e1723"
STEP = 1800
START = int(np.datetime64("2000-09-01", "s").astype(int))
DAY = 86400
MODES = ("first_20", "all_windows")
RULES = ("fifo", "deadline", "risk")
LAGS = [2, 5, 10, 15, 20, 25]
SLACK = [5, 15, 30, 45, 60, 90, 120, 150, 180, 240, 360, 480]


def read(path):
    table = pq.read_table(path, columns=["order_id", "accept_time", "time_window_end", "pickup_time"])
    assert pc.count_distinct(table["order_id"]).as_py() == table.num_rows
    accepted = table["accept_time"]
    keep = pc.or_(pc.and_(pc.greater_equal(accepted, "07-01"), pc.less(accepted, "08-25")),
                  pc.and_(pc.greater_equal(accepted, "09-01"), pc.less(accepted, "11-01")))
    selected = table.filter(keep)
    assert all(not x.null_count for x in selected.columns)
    times = [pc.strptime(pc.binary_join_element_wise("2000-", selected[k], ""),
                         format="%Y-%m-%d %H:%M:%S", unit="s").to_numpy().astype(np.int64)
             for k in ("accept_time", "time_window_end", "pickup_time")]
    # Anonymous within-city ordering is used only to resolve timestamp ties.
    return (*times, selected["order_id"].to_numpy())


def slots(a):
    return (a // STEP + 1) * STEP


def features(a, due, close):
    wait = np.searchsorted(LAGS, (close - a) / 60)
    slack = np.searchsorted(SLACK, (due - close) / 60)
    clock = ((close - 1) % DAY) // (4 * 3600)
    return slack, slack * 7 + wait, (slack * 7 + wait) * 6 + clock


def fit(a, due, pickup):
    t = slots(a)
    usable = (t < due) & (t < pickup) & (pickup < START)
    actual = (pickup[usable] > due[usable]).astype(int)
    keys = features(a[usable], due[usable], t[usable])
    prior = np.array([actual.mean()])
    for key, count, strength in zip(keys, (13, 91, 546), (100, 50, 50)):
        n = np.bincount(key, minlength=count)
        late = np.bincount(key, weights=actual, minlength=count)
        parent = np.repeat(prior, count // len(prior))
        prior = (late + strength * parent) / (n + strength)
    return prior, int(usable.sum())


def choose(a, due, close, identity, table):
    """Only records live at close are passed in. No future pickup or label is visible."""
    risk = table[features(a, due, close)[-1]]
    indices = {}
    for name, key in (("fifo", a), ("deadline", due), ("risk", -risk)):
        order = np.lexsort((identity, a, key, close))
        changes = np.r_[True, np.diff(close[order]) > 0]
        indices[name] = order[changes]
        assert np.array_equal(key[indices[name]], np.minimum.reduceat(key[order], np.flatnonzero(changes)))
    return indices


def replay(table, a, due, pickup, identity):
    assert (a >= START).all() and (a < START + 61 * DAY).all() and (pickup >= a).all()
    t = slots(a)
    live = (pickup > t) & (due > t)
    truth = pickup > due
    pos = np.flatnonzero(live)
    picks = {rule: pos[idx] for rule, idx in choose(a[pos], due[pos], t[pos], identity[pos], table).items()}
    unique = np.unique(t[pos])
    for idx in picks.values():
        assert np.array_equal(t[idx], unique) and live[idx].all()
        assert min(t[idx] - a[idx]) > 0 and max(t[idx] - a[idx]) <= STEP
    # Replaying a time-truncated prefix cannot change any earlier selection.
    cutoff = START + 7 * DAY
    before = pos[t[pos] <= cutoff]
    small = choose(a[before], due[before], t[before], identity[before], table)
    for name, idx in picks.items():
        assert np.array_equal(before[small[name]], idx[t[idx] <= cutoff])
    day = (unique - START - 1) // DAY
    windows = np.bincount(day, minlength=61)
    assert len(windows) == 61 and windows.min() >= 20
    local_no = np.arange(len(unique)) - np.repeat(windows.cumsum() - windows, windows)
    # This ordering is known incrementally. Eligibility ends at the first review.
    possible = np.isin(unique, np.unique(t[live & truth]))
    flow = {"accepted": len(a), "late": int(truth.sum()), "completed_by_close": int(sum(pickup <= t)),
            "expired_before_review": int(sum((pickup > t) & (due <= t))),
            "live": len(pos), "late_live": int(sum(live & truth))}
    assert flow["accepted"] == flow["live"] + flow["completed_by_close"] + flow["expired_before_review"]
    outputs = {}
    for mode, take in (("first_20", local_no < 20), ("all_windows", np.ones(len(day), dtype=bool))):
        batch = {"windows": int(take.sum()), "oracle_hits": int(possible[take].sum())}
        if mode == "first_20":
            assert np.array_equal(np.bincount(day[take], minlength=61), np.full(61, 20))
        for name, idx in picks.items():
            selected = idx[take]
            hits = truth[selected]
            assert np.all(~hits | possible[take])
            batch[name] = (hits, (t[selected] - a[selected]) / 60,
                           np.bincount(day[take], weights=hits, minlength=61).astype(int))
        outputs[mode] = batch
    return flow, outputs


def describe(hits, wait):
    return {"hits": int(hits.sum()), "false_alerts": int((~hits).sum()),
            "precision_pct": round(float(hits.mean()) * 100, 3),
            "mean_minutes": round(float(wait.mean()), 3),
            "median_minutes": float(np.median(wait)), "p95_minutes": round(float(np.quantile(wait, .95)), 3)}


def run(root, cache):
    manifest = (root / "data/sources.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != PIN:
        raise ValueError("Unexpected source manifest")
    from tools.download import fetch, verified

    cache.mkdir(parents=True, exist_ok=True)
    output, logs = {}, {}
    for key, (name, _, size, sha) in sorted(json.loads(manifest)["files"].items()):
        path = cache / f"{key}.parquet"
        if not path.exists():
            fetch(key, cache)
        if not verified(path, size, sha):
            raise ValueError(f"Unexpected archive for {name}")
        a, due, pickup, identity = read(path)
        train = a < START
        model, n = fit(a[train], due[train], pickup[train])
        flow, rows = replay(model, a[~train], due[~train], pickup[~train], identity[~train])
        output[name] = {"training_accepted": int(train.sum()), "training_eligible": n, "test": flow}
        for mode, row in rows.items():
            output[name][mode] = {"reviews": row["windows"], "oracle_hits": row["oracle_hits"],
                                  **{rule: describe(*row[rule][:2]) for rule in RULES}}
        logs[name] = rows
        print(name, flow["accepted"], flush=True)
    detail = {"cities": output, "test": {k: sum(x["test"][k] for x in output.values())
                                           for k in next(iter(output.values()))["test"]}}
    starts = np.random.default_rng(731).integers(61, size=(10000, 9))
    ids = ((starts[:, :, None] + np.arange(7)) % 61).reshape(-1, 63)[:, :61]
    for mode in MODES:
        rows = [both[mode] for both in logs.values()]
        summary = {"reviews": sum(x["windows"] for x in rows), "oracle_hits": sum(x["oracle_hits"] for x in rows)}
        for rule in RULES:
            hits, wait, daily = zip(*(r[rule] for r in rows))
            metrics = describe(np.concatenate(hits), np.concatenate(wait))
            metrics["daily_hits"] = np.sum(daily, axis=0).tolist()
            assert sum(metrics["daily_hits"]) == metrics["hits"]
            assert metrics["hits"] + metrics["false_alerts"] == summary["reviews"]
            summary[rule] = metrics
        for ref in ("fifo", "deadline"):
            delta = np.subtract(summary["risk"]["daily_hits"], summary[ref]["daily_hits"])
            boot = delta[ids].sum(axis=1)
            summary["risk_minus_" + ref] = {"observed": int(delta.sum()), "paired_week_range": [
                int(v) for v in np.quantile(boot, [0.025, 0.975], method="nearest")]}
        detail[mode] = summary
    return detail


def report(data):
    rows = []
    for name, city in data["cities"].items():
        r = city["first_20"]
        detail = f"Oldest {r['fifo']['hits']} · earliest due {r['deadline']['hits']} · median wait {r['risk']['median_minutes']:g} min"
        rows.append([name, r["risk"]["hits"], detail])
    return {
        "title": "Can every city spend the same 20 reviews on better alerts?",
        "answer": "Among 2,212,845 arrivals, each policy used 6,100 reviews. The risk score caught 204 late pickups versus 209 for earliest deadline, with a shorter median wait (20 vs 27 minutes).",
        "metric": "Late orders flagged with 1,220 reviews per city",
        "unit": "", "digits": 0, "rows": rows,
        "method": "Keep the full September–October arrival stream. At each half-hour close, choose one still-open request from that interval if time remains before its deadline. Compare oldest first, earliest deadline and a frozen risk score on identical slots, with and without the 20-per-day limit.",
        "boundary": "Waiting time is the simulated delay from acceptance to review. The hindsight bound uses future outcomes. Alerts measure identification only. They do not establish prevention.",
        "source": "Cainiao AI · LaDe-P · five original city files",
        "sourceUrl": "https://huggingface.co/datasets/Cainiao-AI/LaDe-P",
        "details": data,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", required=True, type=Path)
    cli.add_argument("--cache", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve()))
    with TemporaryDirectory() as tmp:
        result = report(run(args.root, args.cache or Path(tmp)))
    output = HERE / "results.json"
    if args.check:
        if json.loads(output.read_text()) != result:
            raise SystemExit("Replay differs")
    else:
        output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["answer"])
