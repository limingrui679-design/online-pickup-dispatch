import copy
import unittest

from comparisons.guard_reference import audit_trace
from pickup_dispatch.model import episodes
from pickup_dispatch.replay import replay


def line_episode(positions, deadlines):
    return {
        "jobs": [[i, 0, 0, due] for i, due in enumerate(deadlines, 1)],
        "metres": [[abs(x - y) for y in positions] for x in positions],
    }


class GuardReferenceTests(unittest.TestCase):
    def test_on_time_jobs_protected_individually(self):
        # Both candidates predict one late job. Insertion switches it from job 3
        # (246 seconds late) to job 5 (206), while saving 1,782 metres.
        data = line_episode(
            [0, 5209, 4117, 3317, 4343, 4365], [2695, 1065, 1218, 2897, 1148]
        )
        for policy, selected in (
            ("distance_choice", "rolling"),
            ("service_guard", "due"),
        ):
            path = replay(data, policy, trace=True)
            self.assertEqual(path["decisions"][0]["selected"], selected)
            audit_trace(data, policy, 18, path)

    def test_total_lateness_guard_and_shorter_route_and_tie(self):
        cases = [
            # All previously on-time jobs are protected, but 899 seconds of
            # combined lateness rise to 1,093.
            ([0, 4287, 2839, 1425, 295, 4690], [406, 2003, 1211, 2378, 1370], "due"),
            # Insertion saves 5,111 metres and passes both service conditions.
            ([0, 3108, 3113, 5346, 240, 2058], [2962, 1385, 816, 1587, 793], "rolling"),
            # Exactly equal metres revert to deadline priority.
            ([0, 900], [800], "due"),
        ]
        for positions, deadlines, selected in cases:
            with self.subTest(expected=selected):
                data = line_episode(positions, deadlines)
                path = replay(data, "service_guard", trace=True)
                self.assertEqual(path["decisions"][0]["selected"], selected)
                audit_trace(data, "service_guard", 18, path)

    def test_future_order_attributes_and_recorded_outcomes_do_not_change_earlier_plans(
        self,
    ):
        data = next(episodes())
        changed = copy.deepcopy(data)
        future = changed["jobs"][-1]
        boundary = future[1]
        self.assertGreater(boundary, 0)
        future[2:] = [boundary + 10000, boundary + 10001]
        changed["observed_completion"] = [0] * len(changed["jobs"])
        for i in range(len(changed["metres"]) - 1):
            changed["metres"][future[0]][i] = changed["metres"][i][future[0]] = 13579
        for policy in ("distance_choice", "service_guard"):
            base = replay(data, policy, trace=True)
            other = replay(changed, policy, trace=True)
            audit_trace(data, policy, 18, base)
            audit_trace(changed, policy, 18, other)
            self.assertEqual(
                [d for d in base["decisions"] if d["now"] < boundary],
                [d for d in other["decisions"] if d["now"] < boundary],
            )
            self.assertEqual(
                [v for v in base["visits"] if v[2] < boundary],
                [v for v in other["visits"] if v[2] < boundary],
            )

    def test_auditor_rejects_wrong_visibility_plan_selection_and_frozen_legs(self):
        data = next(episodes())
        path = replay(data, "service_guard", trace=True)
        damage = ("visible", "due", "selected", "visit", "changes", "event", "free")
        for field in damage:
            broken = copy.deepcopy(path)
            d = broken["decisions"][0]
            if field == "visible":
                d[field].append(999)
            elif field == "free":
                d[field] = []
            elif field == "due":
                d[field] = [[], []]
            elif field == "selected":
                d[field] = "rolling" if d[field] == "due" else "due"
            elif field == "visit":
                visit = list(broken["visits"][0])
                visit[0] = 1 - visit[0]
                broken["visits"][0] = visit
            elif field == "changes":
                broken["changes"].append((0, 1, 0, 1))
            else:
                broken["decisions"].pop(0)
            with self.subTest(tampered=field), self.assertRaises(ValueError):
                audit_trace(data, "service_guard", 18, broken)


if __name__ == "__main__":
    unittest.main()
