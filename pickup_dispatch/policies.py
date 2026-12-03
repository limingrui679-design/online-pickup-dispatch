"""Planning functions receive visible orders and the state after each committed leg."""

from .model import BAG, Vehicle


def chronological(jobs, vehicles, roads, now, nearest):
    routes = [[], []]
    states = list(vehicles)
    waiting = list(jobs)
    while waiting:
        i = min(
            range(2), key=lambda k: (max(now, states[k].available), len(routes[k]), k)
        )

        origin = 0 if states[i].load == BAG else states[i].location
        distances = roads.metres[origin]

        def priority(job, metres=distances):
            distance = metres[job.id]
            return (
                (distance, job.due, job.id) if nearest else (job.due, distance, job.id)
            )

        job = min(waiting, key=priority)
        waiting.remove(job)
        leg = roads.serve(states[i], job, now)
        states[i] = Vehicle(leg.finished, job.id, leg.load)
        routes[i].append(job)
    return routes


def insert(jobs, vehicles, roads, now, fixed_owners):
    routes = [[], []]
    costs = [0, 0]
    ends = [max(now, v.available) for v in vehicles]
    for job in sorted(jobs, key=lambda j: (j.due, j.release, j.id)):
        options = []
        permitted = (fixed_owners[job.id],) if job.id in fixed_owners else (0, 1)
        for i in permitted:
            for pos in range(len(routes[i]) + 1):
                candidate = routes[i][:pos] + [job] + routes[i][pos:]
                cost, finish = roads.route(vehicles[i], candidate, now)
                quality = (cost - costs[i], max(finish, ends[1 - i]), finish, i, pos)
                options.append((quality, i, candidate, cost, finish))
        _, i, routes[i], costs[i], ends[i] = min(options, key=lambda choice: choice[0])
    return routes


def exact(jobs, vehicles, roads, now):
    """Min-cost disjoint partition of all visible jobs using exact single-courier tours."""
    if len(jobs) > 8:
        raise ValueError("exact routing supports up to eight jobs")
    jobs = tuple(sorted(jobs, key=lambda j: j.id))
    full = (1 << len(jobs)) - 1

    def tours(start):
        # For a visited subset, terminal location and load, an earlier and
        # cheaper prefix can serve every remaining suffix at least as well.
        # On equal costs retain the lexicographically earlier route whenever
        # an earlier arrival might later be absorbed by a time window.
        best = {0: (0, ())}
        states = [{} for _ in range(full + 1)]
        states[0][(start.location, start.load)] = [(start.available, 0, ())]
        for mask, terminals in enumerate(states):
            for (location, load), labels in terminals.items():
                for time, cost, route in labels:
                    vehicle = Vehicle(time, location, load)
                    for k, job in enumerate(jobs):
                        bit = 1 << k
                        if mask & bit:
                            continue
                        leg = roads.serve(vehicle, job, now)
                        next_mask = mask | bit
                        next_cost = cost + leg.score
                        next_route = route + (k,)
                        result = (next_cost, next_route)
                        if next_mask not in best or result < best[next_mask]:
                            best[next_mask] = result
                        frontier = states[next_mask].setdefault((job.id, leg.load), [])
                        if any(t <= leg.finished and (c, r) <= result for t, c, r in frontier):
                            continue
                        frontier[:] = [
                            (t, c, r) for t, c, r in frontier
                            if not (leg.finished <= t and result <= (c, r))
                        ]
                        frontier.append((leg.finished, next_cost, next_route))
        return best

    first = tours(vehicles[0])
    second = first if vehicles[0] == vehicles[1] else tours(vehicles[1])
    chosen = min(
        range(full + 1),
        key=lambda m: (
            first[m][0] + second[full ^ m][0],
            first[m][1],
            second[full ^ m][1],
        ),
    )
    return [
        [jobs[k] for k in first[chosen][1]],
        [jobs[k] for k in second[full ^ chosen][1]],
    ]
