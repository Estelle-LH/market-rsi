from copy import deepcopy
import json
from pathlib import Path
import unittest

from earnings_research_policy import validate_policy, validate_proposal


ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "research/market_rsi/experiments/round18_16x3/rules/advisor-lessons-policy.json"


class EarningsResearchPolicyTests(unittest.TestCase):
    def policy(self):
        return json.loads(POLICY.read_text())

    def proposal(self):
        families = (
            ("query_decomposition", "information_acquisition", "relevance"),
            ("source_range_selection", "evidence_selection", "novelty"),
            ("period_unit_matching", "evidence_selection", "temporal_match"),
            ("conflict_resolution", "prediction_rule", "consistency"),
        )
        children = []
        for family, stage, quality in families:
            for variant in range(4):
                children.append({
                    "node_id": f"future-child-{len(children):02d}",
                    "mechanism_family": family,
                    "changed_stage": stage,
                    "research_question": f"Does {family} variant {variant} improve the paired forecast?",
                    "parameter_only": False,
                    "evidence_quality_basis": quality,
                    "role": "candidate",
                })
        return {
            "schema": "earnings_evolution_proposal_v1",
            "proposal_id": "future-diverse-level",
            "prior_nonadvancing_levels": 9,
            "panel_status": "reused",
            "requested_claim": "discovery_improvement",
            "score_comparison": {
                "kind": "paired_ab", "parent_score": "3.32",
                "candidate_score": "3.34", "attributed_to": "predictor",
            },
            "children": children,
        }

    def test_checked_in_policy_accepts_diverse_information_level(self):
        policy = validate_policy(self.policy())
        self.assertEqual(validate_proposal(self.proposal(), policy)["proposal_id"],
                         "future-diverse-level")

    def test_historical_rerun_gap_cannot_be_predictor_gain(self):
        proposal = self.proposal()
        proposal["score_comparison"] = {
            "kind": "historical_vs_rerun", "parent_score": "3.18",
            "candidate_score": "3.30", "attributed_to": "predictor",
        }
        with self.assertRaisesRegex(ValueError, "cannot be attributed"):
            validate_proposal(proposal, self.policy())

    def test_reused_panel_cannot_confirm(self):
        proposal = self.proposal()
        proposal["requested_claim"] = "confirmed_improvement"
        with self.assertRaisesRegex(ValueError, "independent panel"):
            validate_proposal(proposal, self.policy())

    def test_post_plateau_threshold_swarm_is_rejected(self):
        proposal = self.proposal()
        for child in proposal["children"]:
            child["mechanism_family"] = "gain_threshold"
            child["changed_stage"] = "prediction_rule"
            child["parameter_only"] = True
        with self.assertRaisesRegex(ValueError, "method-diverse"):
            validate_proposal(proposal, self.policy())

    def test_quantity_can_be_control_but_not_quality_claim(self):
        proposal = self.proposal()
        proposal["children"][0]["evidence_quality_basis"] = "quantity"
        with self.assertRaisesRegex(ValueError, "negative control"):
            validate_proposal(proposal, self.policy())
        proposal["children"][0]["role"] = "negative_control"
        validate_proposal(proposal, self.policy())


if __name__ == "__main__":
    unittest.main()
