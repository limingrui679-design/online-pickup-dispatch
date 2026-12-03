"""Protect the on-time orders in the current EDF plan when choosing shorter routes."""

from typing import NamedTuple

from .model import Vehicle
from .policies import chronological, insert

POLICIES = ("distance_choice", "service_guard")


class Profile(NamedTuple):
    metres: int
    tardiness: int
    late: frozenset


def profile(plans, vehicles, roads, now):
    metres = tardiness = 0
    late = set()
    for state, plan in zip(vehicles, plans):
        for job in plan:
            leg = roads.serve(state, job, now)
            if leg.tardy:
                late.add(job.id)
            metres += leg.metres
            tardiness += leg.tardy
            state = Vehicle(leg.finished, job.id, leg.load)
    return Profile(metres, tardiness, frozenset(late))


def prefer_insertion(due, rolling, policy):
    if policy not in POLICIES:
        raise ValueError(f"unknown comparison {policy}")
    shorter = rolling.metres < due.metres
    if policy == "distance_choice":
        return shorter
    return shorter and rolling.late <= due.late and rolling.tardiness <= due.tardiness


def choose(jobs, vehicles, roads, now, policy):
    due = chronological(jobs, vehicles, roads, now, nearest=False)
    rolling = insert(jobs, vehicles, roads, now, {})
    take_rolling = prefer_insertion(
        profile(due, vehicles, roads, now),
        profile(rolling, vehicles, roads, now),
        policy,
    )
    return due, rolling, take_rolling
