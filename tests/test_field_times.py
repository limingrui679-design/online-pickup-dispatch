import unittest
from itertools import product

from comparisons.field_times import field_rows, fit_cutoff


class FieldTimeTest(unittest.TestCase):
    def test_cutoff_matches_brute_force_including_ties(self):
        slacks = [90, 100, 100, 500]
        for flags in product((False, True), repeat=len(slacks)):
            candidates = sorted(set(slacks))
            if any(flags):

                def score(cut):
                    decisions = [s <= cut for s in slacks]
                    hits = sum(a and b for a, b in zip(flags, decisions))
                    return (2 * hits / (sum(flags) + sum(decisions)), -cut)

                expected = max(candidates, key=score)
            else:
                expected = None
            self.assertEqual(fit_cutoff(list(zip(slacks, flags))), expected)

    def test_unknown_time_and_exact_deadline(self):
        source = {
            "jobs": [[1, 0, 0, 100], [2, 0, 0, 101]],
            "observed_completion": [100, None],
        }
        self.assertEqual(list(field_rows(source)), [(1, 100, False), (2, 101, None)])
