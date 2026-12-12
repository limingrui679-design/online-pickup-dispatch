import unittest
from comparisons.prior_days import ORDER, replay


def rows(day, panel, quicker):
    return [
        dict(
            city="sh",
            speed="18",
            episode=f"sh-09-{day:02}",
            panel=panel,
            policy=p,
            late_jobs="1" if p == "rolling" else "0",
            metres="1" if p == "rolling" else "2" if p == quicker else "10",
        )
        for p in ORDER
    ]


class PriorDays(unittest.TestCase):
    def test_earlier_service_constraint_and_future_isolation(self):
        earlier = [
            r for d in range(1, 8) for r in rows(d, "original", "distance_choice")
        ]
        for winner in ORDER:
            data = earlier + rows(8, "additional", winner) + rows(9, "original", winner)
            self.assertEqual(replay(reversed(data))[0]["selected"], "distance_choice")
        with self.assertRaises(ValueError):
            replay(earlier + rows(7, "additional", "rolling"))
