"""Shadow the two candidate planners and their committed actions using release-time events.

Run python -m comparisons.guard_reference for the first city-day of each city at
three speeds. Add --all to replay the full frozen cohort.
"""

import argparse
from itertools import chain
from typing import NamedTuple

from tools.audit import check, drive, replay_record


class Courier(NamedTuple):
    place: int = 0
    free: int = 0
    bag: int = 0


class Stop(NamedTuple):
    departed: int
    done: int
    bag: int
    distance: int
    travel: int
    late: int
    penalty: int


def serve(state, job, now, matrix, speed):
    number, released, opens, due = job
    lengths = [matrix[state.place][number]]
    unload = state.bag == 6
    if unload:
        lengths = [matrix[state.place][0], matrix[0][number]]
    travel = sum(drive(m, speed) for m in lengths)
    departed = max(state.free, now, released)
    done = max(opens, departed + travel + 180 * unload) + 240
    late = max(done - due, 0)
    return Stop(
        departed,
        done,
        1 if unload else state.bag + 1,
        sum(lengths),
        travel,
        late,
        travel + 4 * late + 1800 * (late > 0),
    )


class Forecast(NamedTuple):
    distance: int
    late: dict
    cost: int
    end: int


def forecast(route, state, jobs, now, matrix, speed):
    distance = cost = 0
    late = {}
    for number in route:
        stop = serve(state, jobs[number], now, matrix, speed)
        state = Courier(number, stop.done, stop.bag)
        distance += stop.distance
        cost += stop.penalty
        late[number] = stop.late
    return Forecast(distance, late, cost, max(now, state.free))


def alternatives(visible, couriers, now, matrix, speed):
    """Construct both candidates from raw job fields without the dispatch package."""
    priority = [[], []]
    pending = set(visible)
    states = couriers.copy()
    while pending:
        i = min(range(2), key=lambda k: (max(now, states[k].free), len(priority[k]), k))
        start = 0 if states[i].bag == 6 else states[i].place
        number = min(pending, key=lambda j: (visible[j][3], matrix[start][j], j))
        stop = serve(states[i], visible[number], now, matrix, speed)
        states[i] = Courier(number, stop.done, stop.bag)
        priority[i].append(number)
        pending.remove(number)

    routes = [[], []]
    estimates = [
        forecast(route, state, visible, now, matrix, speed)
        for route, state in zip(routes, couriers)
    ]
    for number in sorted(visible, key=lambda j: (visible[j][3], visible[j][1], j)):
        options = []
        for i, route in enumerate(routes):
            for position in range(len(route) + 1):
                trial = route[:position] + [number] + route[position:]
                projected = forecast(trial, couriers[i], visible, now, matrix, speed)
                key = (
                    projected.cost - estimates[i].cost,
                    max(projected.end, estimates[1 - i].end),
                    projected.end,
                    i,
                    position,
                )
                options.append((key, trial, projected))
        key, chosen, estimate = min(options, key=lambda item: item[0])
        routes[key[3]], estimates[key[3]] = chosen, estimate
    return {"due": priority, "rolling": routes}


def select(policy, baseline_metres, trial_metres, baseline_late, trial_late):
    """Job IDs map to predicted seconds late, including zero for on-time service."""
    if trial_metres >= baseline_metres:
        return "due"
    if policy == "service_guard":
        if any(late == 0 and trial_late[j] > 0 for j, late in baseline_late.items()):
            return "due"
        if sum(trial_late.values()) > sum(baseline_late.values()):
            return "due"
    return "rolling"


def audit_trace(episode, policy, speed, path, *, limit=None):
    """Check every visible event, counterfactual candidate, commitment and reassignment."""
    check(policy in ("distance_choice", "service_guard"), "unexpected policy")
    rows = episode["jobs"][:limit]
    matrix = episode["metres"]
    waiting = {j[0]: j for j in rows}
    couriers = [Courier(), Courier()]
    expected_visits = []
    expected_changes = []
    assigned = {}
    records = iter(path["decisions"])
    decision_count = now = 0
    while waiting:
        visible = {n: job for n, job in waiting.items() if job[1] <= now}
        if visible:
            decision = next(records, None)
            check(
                decision is not None and decision["now"] == now,
                "missing or mistimed decision",
            )
            check(decision["visible"] == sorted(visible), "available order set")
            free = [i for i, state in enumerate(couriers) if state.free <= now]
            check(decision["free"] == free, "free courier set")
            candidates = alternatives(visible, couriers, now, matrix, speed)
            for name, routes in candidates.items():
                check(decision[name] == routes, f"{name} candidate routes")
            evidence = {}
            for name, routes in candidates.items():
                estimates = [
                    forecast(route, state, visible, now, matrix, speed)
                    for route, state in zip(routes, couriers)
                ]
                combined = dict(chain.from_iterable(e.late.items() for e in estimates))
                evidence[name] = (sum(e.distance for e in estimates), combined)
            distance, late = evidence["due"]
            trial_distance, trial_late = evidence["rolling"]
            selected = select(policy, distance, trial_distance, late, trial_late)
            check(decision["selected"] == selected, "candidate selection")
            for i, route in enumerate(candidates[selected]):
                for n in route:
                    if n in assigned and assigned[n] != i:
                        expected_changes.append((now, n, assigned[n], i))
                    assigned[n] = i
                if not route or couriers[i].free > now:
                    continue
                n = route[0]
                stop = serve(couriers[i], waiting.pop(n), now, matrix, speed)
                couriers[i] = Courier(n, stop.done, stop.bag)
                expected_visits.append((i, n, *stop))
                del assigned[n]
            decision_count += 1
        if waiting:
            upcoming = [c.free for c in couriers if c.free > now]
            upcoming += [v[1] for v in waiting.values() if v[1] > now]
            check(bool(upcoming), "no pending release or courier completion")
            now = min(upcoming)
    check(next(records, None) is None, "extra decision")
    check(
        [tuple(v) for v in path["visits"]] == expected_visits,
        "committed first stops or leg outcomes",
    )
    check(
        [tuple(v) for v in path["changes"]] == expected_changes,
        "tentative owner history",
    )
    replay_record(episode, dict(path, size=len(rows), speed=speed, policy=policy))
    return decision_count


def main():
    from pickup_dispatch.model import episodes
    from pickup_dispatch.replay import replay

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--all", action="store_true", help="audit all 180 archived city-days"
    )
    options = parser.parse_args()
    seen = set()
    runs = events = 0
    for episode in episodes():
        if episode["city"] in seen and not options.all:
            continue
        seen.add(episode["city"])
        for speed in (12, 18, 24):
            for policy in ("distance_choice", "service_guard"):
                path = replay(episode, policy, speed, trace=True)
                events += audit_trace(episode, policy, speed, path)
                runs += 1
    print(
        f"Audited {events:,} decisions across {runs:,} policy runs in {len(seen)} cities."
    )


if __name__ == "__main__":
    main()
