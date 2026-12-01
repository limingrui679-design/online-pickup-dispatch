"""Times are integer seconds relative to a block's first acceptance, distances are metres."""

import gzip
import json
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

DATA = Path(__file__).resolve().parents[1] / "data/episodes.jsonl.gz"
BAG = 6
SERVICE = 240
UNLOAD = 180


class Job(NamedTuple):
    id: int
    release: int
    opens: int
    due: int


class Vehicle(NamedTuple):
    available: int = 0
    location: int = 0
    load: int = 0


class Leg(NamedTuple):
    job: int
    departed: int
    finished: int
    load: int
    metres: int
    driving: int
    tardy: int
    score: int


@dataclass(frozen=True)
class Network:
    metres: tuple
    seconds: tuple

    @classmethod
    def from_episode(cls, episode, speed):
        if speed <= 0 or not isinstance(speed, int):
            raise ValueError("speed must be a positive whole number of km/h")
        distance = tuple(tuple(row) for row in episode["metres"])
        # Integer ceiling of metres divided by speed in metres per second.
        times = tuple(
            tuple((18 * m + 5 * speed - 1) // (5 * speed) for m in row)
            for row in distance
        )
        return cls(distance, times)

    def serve(self, state, job, now):
        depart = max(state.available, now, job.release)
        start, finish = state.location, job.id
        if state.load == BAG:
            distance = self.metres[start][0] + self.metres[0][finish]
            drive = self.seconds[start][0] + self.seconds[0][finish]
            load, unload = 1, UNLOAD
        else:
            distance = self.metres[start][finish]
            drive = self.seconds[start][finish]
            load, unload = state.load + 1, 0
        finish_time = max(depart + drive + unload, job.opens) + SERVICE
        late = max(0, finish_time - job.due)
        score = drive + 4 * late + 1800 * (late > 0)
        return Leg(job.id, depart, finish_time, load, distance, drive, late, score)

    def route(self, state, jobs, now):
        score = 0
        for job in jobs:
            leg = self.serve(state, job, now)
            state = Vehicle(leg.finished, job.id, leg.load)
            score += leg.score
        return score, max(now, state.available)


def episodes(path=DATA):
    with gzip.open(path, "rt") as f:
        for line in f:
            yield json.loads(line)
