import json
from decimal import Decimal
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "research/market_rsi/experiments/round18_16x3/analysis/continuous-trajectory-3.00-to-3.64-20261217.json"


class ContinuousTrajectory364Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = json.loads(EVIDENCE.read_text())

    def test_new_levels_are_one_parent_chain(self):
        levels = self.value["new_levels"]
        self.assertEqual([row["level"] for row in levels], [11, 12, 13, 14])
        for left, right in zip(levels, levels[1:]):
            self.assertEqual(left["champion_mean"], right["parent_mean"])

    def test_every_level_freezes_sixteen_children(self):
        self.assertTrue(all(row["children_frozen"] == 16
                            for row in self.value["new_levels"]))

    def test_score_path_ends_at_exact_checkpoint(self):
        path = self.value["score_path"]
        self.assertEqual(path[0], 3.00)
        self.assertEqual(path[-1], 3.64)
        self.assertTrue(all(left <= right for left, right in zip(path, path[1:])))

    def test_budget_and_claim_boundary(self):
        self.assertLessEqual(Decimal(self.value["new_levels_total_provider_cost_usd"]),
                             Decimal("5.0"))
        controls = self.value["controls"]
        self.assertFalse(controls["advisor_prediction_values_included"])
        self.assertFalse(controls["target_period_actuals_included"])
        self.assertFalse(controls["heldout_opened"])
        claims = self.value["claim_boundary"]
        self.assertTrue(claims["continuous_autonomous_3_00_to_3_64"])
        self.assertFalse(claims["continuous_autonomous_3_00_to_3_80"])


if __name__ == "__main__":
    unittest.main()
