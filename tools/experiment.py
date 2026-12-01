"""Replay complete blocks and small exact instances under identical operating conditions."""

import argparse
import csv
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pickup_dispatch.model import episodes
from pickup_dispatch.replay import ONLINE, SMALL, metrics, replay

ROOT = Path(__file__).resolve().parents[1]


def cells(episode):
    output = []
    for speed in (12, 18, 24):
        for size, policies in ((24, ONLINE), (7, SMALL)):
            for policy in policies:
                if policy == "notice_10m" and speed != 18:
                    continue
                route = replay(episode, policy, speed, size)
                key = {
                    "episode": episode["id"],
                    "city": episode["city"],
                    "speed": speed,
                    "size": size,
                    "policy": policy,
                }
                output.append((dict(key, **metrics(route)), dict(key, **route)))
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "results")
    p.add_argument("--workers", type=int, default=3)
    a = p.parse_args()
    if a.workers < 1:
        p.error("workers must be positive")
    a.out.mkdir(parents=True, exist_ok=True)
    blocks = list(episodes())
    if not blocks:
        raise ValueError("no registered episodes")
    with (
        ProcessPoolExecutor(max_workers=a.workers) as pool,
        (a.out / "episode_scores.csv").open("w", newline="") as f,
        (a.out / "routes.jsonl.gz").open("wb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as record,
    ):
        writer = None
        for index, batch in enumerate(pool.map(cells, blocks), 1):
            for stats, path in batch:
                if writer is None:
                    writer = csv.DictWriter(
                        f, fieldnames=list(stats), lineterminator="\n"
                    )
                    writer.writeheader()
                writer.writerow(stats)
                record.write((json.dumps(path, separators=(",", ":")) + "\n").encode())
            if index % 30 == 0:
                print(f"Replayed {index}/{len(blocks)} city-days.", flush=True)


if __name__ == "__main__":
    main()
