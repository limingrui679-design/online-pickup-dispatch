"""Construct the registered release-time episodes from publisher-verified city cohorts."""

import argparse
import gzip
import hashlib
import json
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

if __package__:
    from .download import MANIFEST, ROOT, verified
else:
    from download import MANIFEST, ROOT, verified

EPOCH = date(
    2000, 1, 1
)  # A neutral leap year for the publisher's month-day timestamps.
COLUMNS = [
    "order_id",
    "region_id",
    "courier_id",
    "lat",
    "lng",
    "accept_time",
    "time_window_start",
    "time_window_end",
    "pickup_time",
]


def seconds(series):
    dates = pd.to_datetime(
        "2000-" + series.astype("string"), format="%Y-%m-%d %H:%M:%S", errors="coerce"
    )
    raw = (dates - pd.Timestamp("2000-01-01")).dt.total_seconds()
    return raw.fillna(-(10**8)).astype("int32")


def rank(*parts):
    return hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()


def distance(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    term = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return round(1.25 * 2 * 6371008.8 * math.asin(math.sqrt(min(1.0, term))))


def city_episodes(code, raw, select_days=None):
    name, _, size, digest = MANIFEST["files"][code]
    path = raw / f"{code}.parquet"
    if not verified(path, size, digest):
        raise ValueError(f"missing or changed source for {name}")
    file = pq.ParquetFile(path)
    chunks = []
    for batch in file.iter_batches(batch_size=131072, columns=COLUMNS):
        part = batch.to_pandas()
        for old, new in (
            ("accept_time", "release"),
            ("time_window_start", "opens"),
            ("time_window_end", "due"),
            ("pickup_time", "observed"),
        ):
            part[new] = seconds(part.pop(old))
        ok = (
            (part.release >= 0)
            & (part.opens >= 0)
            & (part.due >= part.opens)
            & part.lat.between(15, 55)
            & part.lng.between(70, 140)
        )
        ok &= part[["region_id", "order_id", "courier_id"]].notna().all(axis=1)
        chunks.append(part.loc[ok].copy())
    df = pd.concat(chunks, ignore_index=True)
    flow = {
        "source_rows": int(file.metadata.num_rows),
        "valid_before_deduplication": len(df),
    }
    df = df.drop_duplicates("order_id", keep=False)
    df["day"] = df.release // 86400
    df["slot"] = (df.release % 86400) // 1800
    days = np.sort(df.day.unique())
    cutoff = int(days[29])
    base = df[df.day <= cutoff]
    hubs = base.groupby("region_id").agg(
        lat=("lat", "median"), lng=("lng", "median"), n=("lat", "size")
    )
    hubs = hubs[hubs.n >= 25]
    valid = df[
        (df.day > cutoff) & df.slot.between(16, 35) & df.region_id.isin(hubs.index)
    ].sort_values(["release", "order_id"])
    keys = ["day", "region_id", "slot"]
    first = valid.loc[valid.groupby(keys, sort=False).cumcount() < 24]
    stats = first.groupby(keys).agg(
        n=("order_id", "size"), couriers=("courier_id", "nunique")
    )
    candidates = [
        tuple(map(int, k)) for k in stats.index[(stats.n == 24) & (stats.couriers >= 2)]
    ]
    chosen = {}
    for day, reg, slot in candidates:
        score = rank(371, code, day, reg, slot)
        if day not in chosen or score < chosen[day][0]:
            chosen[day] = (score, (day, reg, slot))
    sampled = sorted(sorted(chosen, key=lambda d: rank(593, code, d))[:36])
    if select_days is not None:
        sampled = select_days(sorted(chosen), sampled)
    grouped = first.groupby(keys, sort=False)
    episodes = []
    for day in sampled:
        _, reg, slot = chosen[day][1]
        group = grouped.get_group((day, reg, slot)).sort_values(["release", "order_id"])
        initial = int(group.release.iloc[0])
        center = hubs.loc[reg]
        points = [(center.lat, center.lng), *list(zip(group.lat, group.lng))]
        jobs = []
        observed = []
        for i, x in enumerate(group.itertuples(), 1):
            jobs.append(
                [
                    i,
                    int(x.release) - initial,
                    int(x.opens) - initial,
                    int(x.due) - initial,
                ]
            )
            observed.append(
                int(x.observed) - initial if x.observed >= x.release else None
            )
        label = (EPOCH + timedelta(days=day)).strftime("%m-%d")
        episodes.append(
            {
                "id": f"{code}-{label}",
                "city": code,
                "day": label,
                "region_token": rank("LaDe-region", code, reg)[:10],
                "local_first_accept_second": initial % 86400,
                "source_couriers": int(group.courier_id.nunique()),
                "jobs": jobs,
                "observed_completion": observed,
                "metres": [[distance(a, b) for b in points] for a in points],
            }
        )
    flow.update(
        unique_eligible_orders=len(df),
        observed_dates=len(days),
        calibration_days=30,
        calibration_orders=len(base),
        depot_regions=len(hubs),
        daytime_evaluation_rows=len(valid),
        eligible_region_half_hours=len(candidates),
        eligible_city_days=len(chosen),
        sampled_episodes=len(episodes),
        sampled_tasks=24 * len(episodes),
    )
    return episodes, flow


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, default=ROOT / ".cache/raw")
    p.add_argument("--out", type=Path, default=ROOT / "data")
    a = p.parse_args()
    episodes = []
    flow = {}
    for code in sorted(MANIFEST["files"]):
        batch, flow[code] = city_episodes(code, a.raw)
        episodes.extend(batch)
        print(code, flow[code], flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    body = "".join(
        json.dumps(e, sort_keys=True, separators=(",", ":")) + "\n" for e in episodes
    ).encode()
    (a.out / "episodes.jsonl.gz").write_bytes(gzip.compress(body, mtime=0))
    (a.out / "cohort.json").write_text(
        json.dumps(
            {"uncompressed_sha256": hashlib.sha256(body).hexdigest(), "cities": flow},
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
