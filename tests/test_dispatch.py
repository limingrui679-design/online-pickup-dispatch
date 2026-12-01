import copy
import itertools
import unittest

from pickup_dispatch.model import Job, Network, Vehicle
from pickup_dispatch.policies import exact
from pickup_dispatch.replay import replay
from tools.audit import drive, replay_record


def fixture():
    points = [0, 920, 210, 1580, 280, 1800, 910, 1400]
    return {
        "jobs": [
            [i + 1, r, o, d]
            for i, (r, o, d) in enumerate(
                (
                    (0, 180, 700),
                    (0, 0, 850),
                    (75, 0, 960),
                    (300, 450, 950),
                    (420, 0, 960),
                    (845, 0, 1240),
                    (1100, 1550, 1900),
                )
            )
        ],
        "metres": [[abs(i - j) for j in points] for i in points],
    }


def independently_scored(matrix, route, start, clock, speed):
    place, bag, free = start.location, start.load, start.available
    value = 0
    for j in route:
        dist = [matrix[place][j.id]] if bag < 6 else [matrix[place][0], matrix[0][j.id]]
        transit = sum(drive(x, speed) for x in dist)
        departure = max(free, clock, j.release)
        free = max(j.opens, departure + transit + (180 if bag == 6 else 0)) + 240
        late = max(free - j.due, 0)
        value += transit + 4 * late + 1800 * (late > 0)
        place, bag = j.id, 1 if bag == 6 else bag + 1
    return value


class DispatchTests(unittest.TestCase):
    def test_exact_against_permutations_and_every_two_vehicle_split(self):
        ep = fixture()
        for n, speed, states, clock in [
            (5, 18, [Vehicle(), Vehicle()], 0),
            (6, 12, [Vehicle(300, 2, 6), Vehicle(500, 1, 3)], 250),
            (4, 24, [Vehicle(110, 1, 5), Vehicle(290, 3, 6)], 700),
        ]:
            jobs = [Job(*j) for j in ep["jobs"][:n]]

            def objective(a, b, clock=clock, speed=speed, states=states):
                return sum(
                    independently_scored(ep["metres"], r, s, clock, speed)
                    for r, s in zip((a, b), states)
                )

            value = min(
                objective(p[:i], p[i:])
                for p in itertools.permutations(jobs)
                for i in range(n + 1)
            )
            routes = exact(jobs, states, Network.from_episode(ep, speed), clock)
            self.assertEqual(objective(*routes), value)

    def test_unreleased_orders_and_later_observed_outcomes_do_not_change_committed_actions(
        self,
    ):
        ep = fixture()
        changed = copy.deepcopy(ep)
        changed["observed_completion"] = [99999] * 7
        changed["jobs"][5][3] = 845
        changed["jobs"][6][2] = 1100
        for policy in ("due", "nearest", "rolling", "locked", "exact_visible"):
            old = replay(ep, policy, 18, 7)
            new = replay(changed, policy, 18, 7)
            self.assertEqual(
                [v for v in old["visits"] if v[2] < 845],
                [v for v in new["visits"] if v[2] < 845],
            )

    def test_larger_information_set_never_authorises_early_service(self):
        ep = fixture()
        for name in ("exact_visible", "notice_10m", "hindsight", "locked", "rolling"):
            path = replay(ep, name, 18, 7)
            state = replay_record(ep, dict(path, size=7, speed=18, policy=name))
            self.assertEqual(state["jobs"], 7)
            if name == "locked":
                self.assertEqual(state["reassignments"], 0)
            broken = copy.deepcopy(path)
            changed = list(broken["visits"][0])
            changed[2] = -1
            broken["visits"][0] = changed
            with self.assertRaises(ValueError):
                replay_record(ep, dict(broken, size=7, speed=18, policy=name))

    def test_full_bag_returns_to_depot_before_the_next_stop(self):
        board = Network.from_episode(fixture(), 18)
        leg = board.serve(Vehicle(90, 1, 6), Job(2, 0, 0, 10000), 100)
        self.assertEqual((leg.metres, leg.load, leg.departed), (1130, 1, 100))
        self.assertEqual(
            leg.finished, 100 + drive(920, 18) + drive(210, 18) + 180 + 240
        )


if __name__ == "__main__":
    unittest.main()
