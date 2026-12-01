"""Inspect one episode and one replay from the command line."""

import argparse
import json

from .model import episodes
from .replay import ONLINE, SMALL, metrics, replay


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--episode", help="registered city-date code; --list shows all IDs")
    p.add_argument("--list", action="store_true")
    p.add_argument("--policy", choices=sorted(set(ONLINE + SMALL)), default="rolling")
    p.add_argument("--speed", type=int, default=18)
    p.add_argument("--jobs", type=int, choices=(7, 24), default=24)
    a = p.parse_args()
    data = list(episodes())
    if a.list:
        print("\n".join(e["id"] for e in data))
        return
    chosen = next(
        (e for e in data if e["id"] == a.episode),
        data[0] if a.episode is None else None,
    )
    if chosen is None:
        p.error("unknown city-date ID")
    if a.policy in ("exact_visible", "notice_10m", "hindsight") and a.jobs > 7:
        p.error("use --jobs 7 for exact comparisons")
    path = replay(chosen, a.policy, a.speed, a.jobs)
    print(
        json.dumps(
            {
                "episode": chosen["id"],
                "policy": a.policy,
                "speed_kmh": a.speed,
                "metrics": metrics(path),
                "visit_columns": [
                    "courier",
                    "job",
                    "departed",
                    "finished",
                    "load",
                    "metres",
                    "driving_seconds",
                    "tardy_seconds",
                    "score",
                ],
                **path,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
