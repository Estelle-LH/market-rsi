import sys
import unittest
from pathlib import Path


TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

import earnings_validated_combination_level as subject


class ValidatedCombinationLevelTests(unittest.TestCase):
    def test_exactly_sixteen_unique_level_fourteen_children(self):
        self.assertEqual(len(subject.CHILDREN), 16)
        self.assertEqual(len({row["child_id"] for row in subject.CHILDREN}), 16)
        self.assertTrue(all(row["child_id"].startswith("pit-l14-child-")
                            for row in subject.CHILDREN))

    def test_every_child_contains_validated_cavco_component(self):
        for row in subject.CHILDREN:
            self.assertIn("CIK0000278166", row["target_selection_rule"])
            self.assertIn("1.5 times", row["forecast_update_rule"])
            self.assertIn("holding every other target fixed", row["target_selection_rule"])

    def test_no_target_actual_or_advisor_dependency(self):
        for row in subject.CHILDREN:
            combined = " ".join(row.values()).lower()
            self.assertNotIn("advisor", combined)
            self.assertNotIn("target-quarter actual", combined)
            self.assertNotIn("ground truth", combined)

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
