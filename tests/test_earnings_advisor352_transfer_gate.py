import copy
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from earnings_advisor352_transfer_gate import evaluate, validate_policy


POLICY_PATH = ROOT / "research/market_rsi/experiments/round18_16x3/rules/advisor352-zero-reward-transfer-policy.json"


class Advisor352TransferGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads(POLICY_PATH.read_text())

    def candidate(self, mechanism):
        return {
            "schema": "advisor352_zero_reward_transfer_candidate_v1",
            "company_id": "CIK-UNSEEN",
            "target_id": "T001",
            "mechanism": mechanism,
            "parameter_source": "frozen_rule",
            "semantic_contract": {
                "metric_match": True,
                "entity_match": True,
                "unit_match": True,
                "horizon_match": True,
            },
            "current_target_answer_seen": False,
            "current_target_reward_seen": False,
            "mechanism_checks": {},
            "rolling_history": {
                "trials": 0,
                "wins": 0,
                "candidate_mae": None,
                "baseline_mae": None,
            },
        }

    def test_checked_in_policy_is_valid(self):
        self.assertEqual(validate_policy(self.policy), self.policy)

    def test_exact_period_identity_is_eligible_without_reward(self):
        candidate = self.candidate("exact_period_identity")
        candidate["mechanism_checks"] = {"periods_tile_exactly": True}
        self.assertEqual(evaluate(self.policy, candidate)["decision"], "ELIGIBLE_ZERO_REWARD")

    def test_exact_period_identity_fails_closed_on_period_overlap(self):
        candidate = self.candidate("exact_period_identity")
        candidate["mechanism_checks"] = {"periods_tile_exactly": False}
        result = evaluate(self.policy, candidate)
        self.assertEqual(result["decision"], "ABSTAIN")
        self.assertIn("periods_do_not_tile_exactly", result["reasons"])

    def test_complete_components_require_completeness_and_reconciliation(self):
        candidate = self.candidate("complete_component_arithmetic")
        candidate["mechanism_checks"] = {
            "components_complete": True,
            "components_reconcile": False,
        }
        result = evaluate(self.policy, candidate)
        self.assertEqual(result["decision"], "ABSTAIN")
        self.assertIn("mechanism_check_failed:components_reconcile", result["reasons"])

    def test_short_history_mechanism_requires_three_trials(self):
        candidate = self.candidate("same_definition_seasonal_ratio")
        candidate["rolling_history"] = {
            "trials": 2,
            "wins": 2,
            "candidate_mae": "1.0",
            "baseline_mae": "2.0",
        }
        result = evaluate(self.policy, candidate)
        self.assertEqual(result["decision"], "ABSTAIN")
        self.assertIn("insufficient_rolling_trials:2<3", result["reasons"])

    def test_short_history_mechanism_can_pass_frozen_gate(self):
        candidate = self.candidate("latest_increment_cumulative_bridge")
        candidate["parameter_source"] = "pre_target_public_history"
        candidate["rolling_history"] = {
            "trials": 3,
            "wins": 3,
            "candidate_mae": "1.0",
            "baseline_mae": "2.0",
        }
        self.assertEqual(evaluate(self.policy, candidate)["decision"], "ELIGIBLE_ZERO_REWARD")

    def test_current_target_reward_forces_abstention(self):
        candidate = self.candidate("exact_period_identity")
        candidate["mechanism_checks"] = {"periods_tile_exactly": True}
        candidate["current_target_reward_seen"] = True
        result = evaluate(self.policy, candidate)
        self.assertEqual(result["decision"], "ABSTAIN")
        self.assertIn("current_target_reward_seen", result["reasons"])

    def test_semantic_mismatch_forces_abstention(self):
        candidate = self.candidate("exact_period_identity")
        candidate["mechanism_checks"] = {"periods_tile_exactly": True}
        candidate["semantic_contract"]["entity_match"] = False
        result = evaluate(self.policy, candidate)
        self.assertEqual(result["decision"], "ABSTAIN")
        self.assertIn("semantic_contract_failed:entity_match", result["reasons"])

    def test_unapproved_parameter_source_is_rejected(self):
        candidate = self.candidate("exact_period_identity")
        candidate["mechanism_checks"] = {"periods_tile_exactly": True}
        candidate["parameter_source"] = "current_target_reward_search"
        with self.assertRaisesRegex(ValueError, "Unapproved parameter source"):
            evaluate(self.policy, candidate)


if __name__ == "__main__":
    unittest.main()
