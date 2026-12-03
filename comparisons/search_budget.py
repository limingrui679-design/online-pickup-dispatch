"""Count transitions for the exact dispatch solver against exhaustive eight-job tours."""

import csv
import sys
from pickup_dispatch.model import Job, Network, Vehicle, episodes
from pickup_dispatch.policies import exact


class CountingRoads:
    def __init__(self, roads):
        self.roads = roads
        self.transitions = 0

    def serve(self, vehicle, job, now):
        self.transitions += 1
        return self.roads.serve(vehicle, job, now)


def exhaustive(jobs, roads):
    best = {}

    def visit(route, state, cost, remaining):
        mask = frozenset(j.id for j in route)
        result = (cost, tuple(j.id for j in route))
        if mask not in best or result < best[mask]:
            best[mask] = result
        for job in remaining:
            leg = roads.serve(state, job, 0)
            visit(
                route + (job,),
                Vehicle(leg.finished, job.id, leg.load),
                cost + leg.score,
                tuple(j for j in remaining if j != job),
            )

    visit((), Vehicle(), 0, jobs)
    full = frozenset(j.id for j in jobs)
    return min(
        (a[0] + best[full - key][0], a[1], best[full - key][1])
        for key, a in best.items()
    )


def measure():
    samples = {}
    for ep in sorted(episodes(), key=lambda item: item["id"]):
        samples.setdefault(ep["id"].split("-")[0], ep)
    for city, ep in sorted(samples.items()):
        roads = Network.from_episode(ep, 18)
        jobs = tuple(Job(*v) for v in ep["jobs"][:8])
        assert len(jobs) == 8
        enum, labels = CountingRoads(roads), CountingRoads(roads)
        reference = exhaustive(jobs, enum)
        plans = exact(jobs, [Vehicle(), Vehicle()], labels, 0)
        cost = sum(roads.route(Vehicle(), plan, 0)[0] for plan in plans)
        actual = (cost, *(tuple(j.id for j in plan) for plan in plans))
        if actual != reference:
            raise AssertionError((city, actual, reference))
        yield (city, ep["id"], len(jobs), cost, enum.transitions, labels.transitions)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        (
            "city",
            "episode",
            "tasks",
            "optimal_score_s",
            "exhaustive_transitions",
            "label_transitions",
        )
    )
    writer.writerows(measure())
