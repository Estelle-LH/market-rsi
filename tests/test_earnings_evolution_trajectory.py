from copy import deepcopy
import json
from pathlib import Path
import unittest

from earnings_evolution_trajectory import render, validate_trajectory


ROOT = Path(__file__).resolve().parents[1]
TRAJECTORY = ROOT / "research/market_rsi/experiments/round18_16x3/logs/evolution-trajectory.json"


class EvolutionTrajectoryTests(unittest.TestCase):
    def fixture(self):
        return json.loads(TRAJECTORY.read_text())

    def test_checked_in_trajectory_has_sixty_one_valid_levels(self):
        value = validate_trajectory(self.fixture())
        self.assertEqual(len(value["entries"]), 61)
        self.assertEqual(
            value["entries"][14]["changed_component"],
            "Import distinct advisor352 frozen parent",
        )
        self.assertEqual(
            value["entries"][20]["changed_component"],
            "Candidate, evidence, score and test reproducibility seal",
        )
        self.assertEqual(
            value["entries"][38]["changed_component"],
            "Complete 125-target mechanism map and Discovery review freeze",
        )
        self.assertEqual(
            value["entries"][39]["changed_component"],
            "No-prior-memory 16-child Discovery baseline",
        )
        self.assertEqual(
            value["entries"][41]["changed_component"],
            "Full paper narrative from the verified 3.00 baseline",
        )
        self.assertEqual(
            value["entries"][42]["changed_component"],
            "Historical named-model baseline recovery and paper correction",
        )
        self.assertEqual(
            value["entries"][43]["changed_component"],
            "Three-stage paper narrative and external-root boundary",
        )
        self.assertEqual(
            value["entries"][60]["changed_component"],
            "NeurIPS-aligned claim, evaluation matrix and reproducibility plan",
        )

    def test_positive_delta_requires_origin(self):
        value = self.fixture()
        value["entries"][1]["prediction_improvement_origin"]["kind"] = "none"
        with self.assertRaisesRegex(ValueError, "requires an attributed origin"):
            validate_trajectory(value)

    def test_flat_round_cannot_claim_prediction_origin(self):
        value = self.fixture()
        value["entries"][0]["prediction_improvement_origin"]["kind"] = "predictor_rule"
        with self.assertRaisesRegex(ValueError, "must not claim"):
            validate_trajectory(value)

    def test_render_exposes_origin_learning_and_next_use(self):
        text = render(self.fixture())
        self.assertIn("Improvement origin", text)
        self.assertIn("Research learning", text)
        self.assertIn("Used next", text)


if __name__ == "__main__":
    unittest.main()
