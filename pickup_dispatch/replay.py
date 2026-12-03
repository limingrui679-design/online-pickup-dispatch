"""Event-driven dispatcher. Once a leg starts, subsequent plans cannot move it."""

from . import guard
from .model import Job, Network, Vehicle
from .policies import chronological, exact, insert

ONLINE = ("due", "nearest", "rolling", "locked")
SMALL = ("due", "rolling", "exact_visible", "notice_10m", "hindsight")


def replay(episode, policy, speed=18, limit=24, *, trace=False):
    if policy not in set(ONLINE + SMALL + guard.POLICIES):
        raise ValueError(f"unknown policy {policy}")
    jobs = [Job(*v) for v in episode["jobs"][:limit]]
    if not jobs or limit < 1:
        raise ValueError("at least one job is required")
    roads = Network.from_episode(episode, speed)
    states = [Vehicle(), Vehicle()]
    visits = []
    changes = []
    owners = {}
    decisions = []
    if policy == "hindsight":
        plans = exact(jobs, states, roads, 0)
        for i, plan in enumerate(plans):
            for job in plan:
                leg = roads.serve(states[i], job, 0)
                visits.append((i, *leg))
                states[i] = Vehicle(leg.finished, job.id, leg.load)
    else:
        lookahead = 600 if policy == "notice_10m" else 0
        waiting = {job.id: job for job in jobs}
        now = 0
        while waiting:
            visible = [
                job for job in waiting.values() if job.release <= now + lookahead
            ]
            if policy in guard.POLICIES:
                due, rolling, take_rolling = guard.choose(
                    visible, states, roads, now, policy
                )
                plans = rolling if take_rolling else due
                if trace and visible:
                    decisions.append(
                        {
                            "now": now,
                            "visible": sorted(job.id for job in visible),
                            "due": [[job.id for job in route] for route in due],
                            "rolling": [[job.id for job in route] for route in rolling],
                            "selected": "rolling" if take_rolling else "due",
                            "free": [
                                i
                                for i, state in enumerate(states)
                                if state.available <= now
                            ],
                        }
                    )
            elif policy in ("due", "nearest"):
                plans = chronological(visible, states, roads, now, policy == "nearest")
            elif policy in ("rolling", "locked"):
                plans = insert(
                    visible, states, roads, now, owners if policy == "locked" else {}
                )
            else:
                plans = exact(visible, states, roads, now)
            for i, plan in enumerate(plans):
                for job in plan:
                    previous = owners.get(job.id)
                    if previous is not None and previous != i:
                        changes.append((now, job.id, previous, i))
                    owners[job.id] = i
            for i, plan in enumerate(plans):
                if not plan or states[i].available > now or plan[0].release > now:
                    continue
                job = plan[0]
                leg = roads.serve(states[i], job, now)
                visits.append((i, *leg))
                states[i] = Vehicle(leg.finished, job.id, leg.load)
                del waiting[job.id]
                del owners[job.id]
            if waiting:
                events = [s.available for s in states if s.available > now]
                for job in waiting.values():
                    events.extend(
                        t for t in (job.release, job.release - lookahead) if t > now
                    )
                if not events:
                    raise RuntimeError("no event can advance the dispatch plan")
                now = min(events)
    return {
        **({"decisions": decisions} if trace and policy in guard.POLICIES else {}),
        "visits": sorted(visits, key=lambda v: (v[2], v[0], v[1])),
        "changes": changes,
    }


def metrics(path):
    visits = path["visits"]
    return {
        "jobs": len(visits),
        "late_jobs": sum(x[7] > 0 for x in visits),
        "tardy_seconds": sum(x[7] for x in visits),
        "metres": sum(x[5] for x in visits),
        "drive_seconds": sum(x[6] for x in visits),
        "score": sum(x[8] for x in visits),
        "reassignments": len(path["changes"]),
        "last_completion": max(x[3] for x in visits),
    }
