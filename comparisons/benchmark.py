"""Solve a separate route-column set-partitioning model on actual releases and time windows."""

from itertools import permutations

from ortools.sat.python import cp_model

from pickup_dispatch.model import episodes
from pickup_dispatch.replay import replay


def cost(route, metres, speed):
    location = clock = total = 0
    for job, release, opening, deadline in route:
        travel = (18 * metres[location][job] + 5 * speed - 1) // (5 * speed)
        clock = max(opening, max(clock, release) + travel) + 240
        late = max(0, clock - deadline)
        total += travel + 4 * late + 1800 * (late > 0)
        location = job
    return total


def solve(block, speed, size):
    # Up to five tasks per block keeps every route below the six-parcel load capacity.
    jobs = block["jobs"][:size]
    cheapest = {}
    for length in range(1, len(jobs) + 1):
        for perm in permutations(jobs, length):
            key = tuple(sorted(job[0] for job in perm))
            price = cost(perm, block["metres"], speed)
            cheapest[key] = min(cheapest.get(key, price), price)
    model = cp_model.CpModel()
    use = {k: model.new_bool_var(str(k)) for k in cheapest}
    for job in jobs:
        model.add_exactly_one(v for route, v in use.items() if job[0] in route)
    model.add(sum(use.values()) <= 2)
    model.minimize(sum(cheapest[k] * v for k, v in use.items()))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    if solver.solve(model) != cp_model.OPTIMAL:
        raise RuntimeError("Exact CP-SAT certificate unavailable")
    return round(solver.objective_value)


def measure():
    chosen = {}
    for block in episodes():
        chosen.setdefault(block["city"], []).append(block)
    rows = []
    for city, blocks in sorted(chosen.items()):
        for block in (blocks[0], blocks[len(blocks) // 2], blocks[-1]):
            for speed in (12, 18, 24):
                reference = solve(block, speed, 5)
                visits = replay(block, "hindsight", speed, 5)["visits"]
                native = sum(leg[-1] for leg in visits)
                if native != reference:
                    raise ValueError((block["id"], speed, native, reference))
                rows.append([city, block["id"], speed, len(visits), native, reference])
    return [
        "city",
        "episode",
        "km_per_hour",
        "tasks",
        "native_score_seconds",
        "cp_sat_optimum_seconds",
    ], rows


if __name__ == "__main__":
    import csv
    import sys

    columns, records = measure()
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(columns)
    output.writerows(records)
