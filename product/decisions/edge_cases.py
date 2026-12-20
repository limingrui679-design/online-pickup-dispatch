import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "replay", Path(__file__).with_name("check.py")
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class TestTransfers(unittest.TestCase):
    def test_prior_counts(self):
        with self.assertRaises(ValueError):
            mod.fit([{"trials": [0] * 546, "late": [0] * 546}])
        with self.assertRaises(ValueError):
            mod.fit([{"trials": [1] * 546, "late": [1] * 545 + [2]}])

    def test_first_in_cell_order(self):
        self.assertEqual(mod.pick([5, 1, 4], [0.8] * 6), 0)
        self.assertEqual(mod.pick([1, 5, 4], [0.1, 0.4, 0.2, 0.3, 0.5, 0.5]), 1)
        self.assertEqual(
            mod.replay([(1, [1, 0], [0, 1]), (0, [0, 1], [1, 0])], [0.1, 0.3], [1, 0]),
            [0, 2, 0, 2, 0, 1],
        )

    def test_smoothing_has_no_holdout(self):
        source = {i: {"trials": [10] * 546, "late": [i] * 546} for i in (2, 4, 8)}
        models = {c: mod.fit([v]) for c, v in source.items()}
        choices = mod.models([2, 4], models, source)
        source[8]["late"] = [999] * 546
        self.assertEqual(choices, mod.models([2, 4], models, source))
        for row, value in zip(choices, [0.3, 0.3, 0.2], strict=True):
            self.assertAlmostEqual(row[144], value)
        for row in mod.models([2], models, source):
            self.assertEqual(row, models[2])
        for idx in ([], [2, 2]):
            with self.assertRaises(ValueError):
                mod.models(idx, models, source)


if __name__ == "__main__":
    unittest.main()
