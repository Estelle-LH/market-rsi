import unittest

from earnings_advisor352_score_headroom import project_points, summarize


class Advisor352ScoreHeadroomTests(unittest.TestCase):
    def test_projects_only_ids_and_awards(self):
        score = {"per_target": [
            {"target_id": f"T{index:03d}", "points_awarded": award,
             "benchmark_value": "must-not-survive"}
            for index, award in enumerate((1, 0.5, 0, 1, 0.5), 1)
        ]}
        projected = project_points(score)
        self.assertEqual(set(projected[0]), {"target_id", "points_awarded"})
        self.assertNotIn("benchmark_value", projected[0])

    def test_summary_counts_headroom(self):
        rows = {
            "A": [{"target_id": f"T{index:03d}", "points_awarded": award}
                  for index, award in enumerate((1, 0.5, 0, 1, 0.5), 1)],
            "B": [{"target_id": f"T{index:03d}", "points_awarded": award}
                  for index, award in enumerate((0, 0, 1, 1, 1), 1)],
        }
        result = summarize(rows)
        self.assertEqual(result["targets"], 10)
        self.assertEqual(result["points"], 6)
        self.assertEqual(result["zero_award_targets"], 3)
        self.assertEqual(result["half_award_targets"], 2)
        self.assertEqual(result["full_award_targets"], 5)

    def test_rejects_invalid_award(self):
        with self.assertRaises(ValueError):
            project_points({"per_target": [
                {"target_id": f"T{index:03d}", "points_awarded": 0.25}
                for index in range(1, 6)
            ]})


if __name__ == "__main__":
    unittest.main()
