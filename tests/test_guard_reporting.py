import unittest

from comparisons.service_guard import POLICIES, paired


class PairedReportingTests(unittest.TestCase):
    def test_differences_are_guard_minus_comparator_and_pair_the_same_days(self):
        rows = []
        for city in ("cq", "sh"):
            for day in range(2):
                for policy in POLICIES:
                    guard = policy == "service_guard"
                    rows.append(
                        {
                            "panel": "additional",
                            "speed": 18,
                            "city": city,
                            "episode": f"{city}-{day}",
                            "policy": policy,
                            "jobs": 10,
                            "late_jobs": 2 if guard else 3,
                            "metres": 9000 if guard else 10000,
                        }
                    )
        result = next(paired(reversed(rows)))
        self.assertEqual(result["days"], 4)
        self.assertEqual(result["more_on_time_days"], 4)
        for suffix in ("", "_lo", "_hi"):
            self.assertEqual(float(result["on_time_pp" + suffix]), 10.0)
            self.assertEqual(float(result["km_per_job" + suffix]), -0.1)
