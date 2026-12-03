import json
import shutil
import tempfile
import unittest
from pathlib import Path

from comparisons.guard_panel import PANEL, latest_unused, verify
from pickup_dispatch.model import episodes


class AdditionalPanelTests(unittest.TestCase):
    def test_selection_uses_chronology_and_excludes_used_dates_before_limiting(self):
        self.assertEqual(latest_unused([8, 1, 8, 3, 9, 7], {8, 9}, 2), [3, 7])
        self.assertEqual(latest_unused([1, 2, 3], {1, 3}), [2])

    def test_published_fixture_and_model_reader_agree(self):
        report = verify()
        rows = list(episodes(PANEL / "episodes.jsonl.gz"))
        self.assertEqual(report["panel_episodes"], len(rows))
        self.assertEqual(report["panel_tasks"], sum(len(e["jobs"]) for e in rows))
        self.assertEqual(len(rows), 180)
        self.assertTrue(
            all(len(c["panel_days"]) == 36 for c in report["cities"].values())
        )

    def test_offline_verification_rejects_a_wrong_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            shutil.copyfile(PANEL / "episodes.jsonl.gz", folder / "episodes.jsonl.gz")
            manifest = json.loads((PANEL / "manifest.json").read_text())
            city = manifest["cities"]["cq"]
            city["panel_days"][0] = city["base_last_day"]
            (folder / "manifest.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "date selection"):
                verify(folder)
