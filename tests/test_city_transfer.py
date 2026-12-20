import gzip
import json
import unittest

from comparisons.city_transfer.audit import HERE, fit, score, transfer, winner


class HeldOutCity(unittest.TestCase):
    def test_local_history_is_not_a_donor(self):
        with gzip.open(HERE / "cells.json.gz", "rt") as f:
            panel = json.load(f)
        for city in panel:
            others = transfer(panel, city)
            self.assertEqual(others, transfer({**panel, city: {}}, city))
            self.assertTrue(all(0 <= x <= 1 for v in others.values() for x in v))

    def test_strict_ties_take_first(self):
        self.assertEqual(winner([3, 2, 0], [0.2, 0.1, 0.7, 0.7]), 0)
        self.assertEqual(winner([2, 3, 0], [0.2, 0.1, 0.7, 0.7]), 0)

    def test_invalid_training_counts(self):
        with self.assertRaises(ValueError):
            fit([{"trials": [1] * 546, "late": [2] * 546}])

    def test_budget_and_labels(self):
        model = [0.1, 0.4]
        rules = dict.fromkeys(("pooled", "local", "equal_city"), model)
        days = [[[0, [0, 1], [0, 1]]] * 20] * 61
        self.assertEqual(sum(score(days, rules)["pooled"]), 1220)
        with self.assertRaises(ValueError):
            score(days[:-1], rules)
        with self.assertRaises(ValueError):
            score([[[0, [1, 1], [0, 1]]] * 20] * 61, rules)
