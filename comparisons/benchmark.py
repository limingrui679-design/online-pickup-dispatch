"""Solve a separate route-column set-partitioning model on actual releases and time windows."""

from itertools import permutations

from ortools.sat.python import cp_model

from pickup_dispatch.model import episodes
from pickup_dispatch.replay import replay


def cost(route, metres, speed, state=(0, 0, 0), now=0):
    clock, location, load = state
    clock = max(clock, now)
    total = 0
    for job, release, opening, deadline in route:
        distances = (
            (metres[location][0], metres[0][job])
            if load == 6
            else (metres[location][job],)
        )
        travel = sum(
            (18 * distance + 5 * speed - 1) // (5 * speed) for distance in distances
        )
        unload = 180 if load == 6 else 0
        load = 1 if load == 6 else load + 1
        clock = max(opening, max(clock, release) + travel + unload) + 240
        late = max(0, clock - deadline)
        total += travel + 4 * late + 1800 * (late > 0)
        location = job
    return total


def solve_visible(jobs, metres, speed, states, now):
    model = cp_model.CpModel()
    columns = []
    for courier, state in enumerate(states):
        cheapest = {}
        for length in range(1, len(jobs) + 1):
            for route in permutations(jobs, length):
                key = tuple(sorted(job[0] for job in route))
                price = cost(route, metres, speed, state, now)
                cheapest[key] = min(cheapest.get(key, price), price)
        choices = []
        for key, price in cheapest.items():
            used = model.new_bool_var(f"{courier}_{key}")
            choices.append(used)
            columns.append((key, used, price))
        model.add_at_most_one(choices)
    for job in jobs:
        model.add_exactly_one(used for key, used, _ in columns if job[0] in key)
    model.minimize(sum(price * used for _, used, price in columns))
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    if solver.solve(model) != cp_model.OPTIMAL:
        raise RuntimeError("Exact CP-SAT certificate unavailable")
    return round(solver.objective_value)


def solve(block, speed, size):
    return solve_visible(
        block["jobs"][:size], block["metres"], speed, [(0, 0, 0)] * 2, 0
    )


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
