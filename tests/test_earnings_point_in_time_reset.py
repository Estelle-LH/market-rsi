import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import earnings_point_in_time_reset as pit


class PointInTimeResetTests(unittest.TestCase):
    def baseline(self):
        return {
            "schema": "edgar_training25_plain_baseline_summary_v1",
            "company_count": 25, "target_count": 125, "sum_points": 75.0,
            "company_equal_mean_out_of5": 3.0,
            "rows": [{"cik": f"CIK{i:010d}", "points": 5.0,
                      "target_scores": [{"target_id": f"T{j:03d}", "points_awarded": 1.0}
                                        for j in range(5)],
                      "predictions": [{"target_id": f"T{j:03d}", "predicted_value": str(i+j)}
                                      for j in range(5)]}
                     for i in range(25)]}

    def split(self):
        return {
            "schema": "edgar_retrospective_prospectively_sealed_split_v1",
            "source_commit": pit.SOURCE_COMMIT,
            "historical_isolation_certified": False,
            "heldout_contents_opened_now": False,
            "training": [f"CIK{i:010d}" for i in range(25)],
            "heldout": [f"CIK{i+25:010d}" for i in range(25)],
            "known_adaptive_training_floor": ["CIK0000000000"] * 3,
            "baseline": {"serving_snapshot": "unknown"}}

    def config(self):
        return {
            "schema": "edgar_train25_plain_baseline_window_v1",
            "source_commit": pit.SOURCE_COMMIT, "model": pit.MODEL,
            "execution": "plain_original_forecast_no_capacity_worker_no_recipe",
            "prepared_utc": "2026-10-19T15:52:12.037489+00:00",
            "source_bindings": {"tools/example.py": {"sha256": "a" * 64}}}

    def test_parent_strips_every_reward_field(self):
        parent = pit.parent_without_rewards(self.baseline())
        encoded = json.dumps(parent)
        self.assertNotIn("target_scores", encoded)
        self.assertNotIn("points_awarded", encoded)
        self.assertNotIn('"points"', encoded)
        self.assertEqual(sum(len(row["predictions"]) for row in parent["companies"]), 125)

    def test_historical_limit_is_explicit(self):
        pit.validate_inputs(self.baseline(), self.split(), self.config())
        value = self.split()
        self.assertFalse(value["historical_isolation_certified"])
        self.assertEqual(value["baseline"]["serving_snapshot"], "unknown")

    def test_wrong_score_or_source_is_rejected(self):
        bad = self.baseline()
        bad["company_equal_mean_out_of5"] = 3.8
        with self.assertRaises(ValueError):
            pit.validate_inputs(bad, self.split(), self.config())
        bad_config = self.config()
        bad_config["source_commit"] = "b" * 40
        with self.assertRaises(ValueError):
            pit.validate_inputs(self.baseline(), self.split(), bad_config)

    def test_materialized_source_comes_from_commit_not_worktree(self):
        raw = b"frozen source\n"
        config = self.config()
        config["source_bindings"]["tools/example.py"]["sha256"] = pit.digest(raw)
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "source"
            result = type("Result", (), {"stdout": "commit\n"})()
            with patch("subprocess.run", return_value=result), patch.object(
                    pit, "git_bytes", return_value=raw):
                bindings = pit.materialize_source(Path(temporary), config, destination)
            self.assertEqual((destination / "tools/example.py").read_bytes(), raw)
            self.assertEqual(bindings["tools/example.py"]["sha256"], pit.digest(raw))


if __name__ == "__main__":
    unittest.main()
