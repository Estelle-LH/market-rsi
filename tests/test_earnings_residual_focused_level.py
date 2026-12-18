import unittest

from earnings_residual_focused_level import CHILDREN, LEVEL, canonical, digest


class ResidualFocusedLevelTests(unittest.TestCase):
    def test_exact_distinct_sixteen_child_level(self):
        self.assertEqual(len(CHILDREN), 16)
        self.assertEqual(
            [row["child_id"] for row in CHILDREN],
            [f"pit-l{LEVEL}-child-{index:02d}" for index in range(16)],
        )
        recipes = {
            digest(canonical({
                key: row[key]
                for key in ("target_selection_rule", "evidence_needed",
                            "forecast_update_rule")
            }))
            for row in CHILDREN
        }
        self.assertEqual(len(recipes), 16)

    def test_children_do_not_contain_advisor_values_or_rewards(self):
        encoded = canonical(CHILDREN).decode()
        for forbidden in ("3.80", "95.0", "points_awarded", "target_scores"):
            self.assertNotIn(forbidden, encoded)


if __name__ == "__main__":
    unittest.main()
