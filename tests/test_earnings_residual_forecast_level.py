import sys
import unittest
from pathlib import Path


TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import earnings_residual_forecast_level as subject


class ResidualForecastLevelTests(unittest.TestCase):
    def test_exactly_sixteen_unique_children(self):
        self.assertEqual(len(subject.CHILDREN), 16)
        self.assertEqual(len({row["child_id"] for row in subject.CHILDREN}), 16)
        self.assertEqual(len({row["mechanism_family"] for row in subject.CHILDREN}), 16)

    def test_children_are_level_twelve(self):
        self.assertTrue(all(row["child_id"].startswith("pit-l12-child-")
                            for row in subject.CHILDREN))

    def test_rules_are_forecasts_not_target_actual_lookups(self):
        for row in subject.CHILDREN:
            combined = " ".join(row.values()).lower()
            self.assertIn("forecast", combined)
            self.assertNotIn("use the exact target", combined)
            self.assertNotIn("target-quarter actuals", row["evidence_needed"].lower())

    def test_every_child_is_narrowly_targeted(self):
        for row in subject.CHILDREN:
            self.assertIn("holding every other target fixed", row["target_selection_rule"])

    def test_recipe_material_is_unique(self):
        recipes = {
            subject.digest(subject.canonical({
                key: row[key]
                for key in ("target_selection_rule", "evidence_needed", "forecast_update_rule")
            }))
            for row in subject.CHILDREN
        }
        self.assertEqual(len(recipes), 16)


if __name__ == "__main__":
    unittest.main()
