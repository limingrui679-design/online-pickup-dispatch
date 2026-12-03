"""Certify visible-work decisions with committed legs and unequal courier states."""

import csv
import gzip
import json
import sys
from pathlib import Path

from comparisons.benchmark import solve_visible
from pickup_dispatch.model import Job, Network, Vehicle, episodes
from pickup_dispatch.policies import exact

ROOT = Path(__file__).resolve().parents[1]


def snapshots(episode, visits):
    jobs = [Job(*r) for r in episode["jobs"][:24]]
    for now in sorted({v[2] for v in visits}):
        states = [Vehicle(), Vehicle()]
        dispatched = set()
        for courier, job, departed, finish, load, *_ in sorted(
            visits, key=lambda v: v[2]
        ):
            if departed >= now:
                break
            states[courier] = Vehicle(finish, job, load)
            dispatched.add(job)
        visible = [j for j in jobs if j.release <= now and j.id not in dispatched]
        if states[0] != states[1] and 4 <= len(visible) <= 7:
            yield now, states, visible


def measure():
    cohort = {ep["id"]: ep for ep in episodes()}
    selected = {}
    with gzip.open(ROOT / "results/routes.jsonl.gz", "rt") as src:
        for record in map(json.loads, src):
            if (record["policy"], record["speed"], record["size"]) != (
                "rolling",
                18,
                24,
            ):
                continue
            ep = cohort[record["episode"]]
            for now, states, jobs in snapshots(ep, record["visits"]):
                key = ep["city"], any(s.load == 6 for s in states)
                rank = ep["id"], now
                if key not in selected or rank < selected[key][0]:
                    selected[key] = rank, ep, states, jobs
    for (city, full_bag), ((episode, now), ep, states, jobs) in sorted(
        selected.items()
    ):
        reference = solve_visible(jobs, ep["metres"], 18, states, now)
        roads = Network.from_episode(ep, 18)
        routes = exact(jobs, states, roads, now)
        objective = sum(
            roads.route(state, route, now)[0]
            for state, route in zip(states, routes, strict=True)
        )
        if (
            sorted(j.id for route in routes for j in route)
            != sorted(j.id for j in jobs)
            or objective != reference
        ):
            raise ValueError((episode, now, objective, reference))
        yield (
            city,
            episode,
            now,
            int(full_bag),
            *states[0],
            *states[1],
            len(jobs),
            objective,
            reference,
        )


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        (
            "city",
            "episode",
            "decision_second",
            "has_full_bag",
            "available_0",
            "location_0",
            "load_0",
            "available_1",
            "location_1",
            "load_1",
            "visible_jobs",
            "native_score_s",
            "cp_sat_optimum_s",
        )
    )
    out.writerows(measure())
