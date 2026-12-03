from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_next_experiment_proposal as proposal


PATH = (Path(__file__).resolve().parents[1] / "research" / "market_rsi" / "experiments"
        / "round18_16x3" / "proposals" / "level23-fresh-public-evidence-v2.json")


class NextExperimentProposalTests(unittest.TestCase):
    def setUp(self):
        self.value = json.loads(PATH.read_text())

    def test_checked_in_proposal_is_exact_frozen_post_380_plan(self):
        self.assertIs(proposal.validate(self.value), self.value)

    def test_old_332_parent_is_rejected(self):
        bad = deepcopy(self.value)
        bad["active_prediction_parent"]["id"] = "advisor330-l2-child-00@3.32"
        bad["active_prediction_parent"]["discovery_score"] = 3.32
        with self.assertRaisesRegex(ValueError, "exact 3.80 canonical champion"):
            proposal.validate(bad)

    def test_source_or_memory_drift_is_rejected(self):
        bad = deepcopy(self.value)
        bad["source_parent_commit"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "Exact parent Source"):
            proposal.validate(bad)
        bad = deepcopy(self.value)
        bad["memory_head"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Exact pre-proposal memory"):
            proposal.validate(bad)

    def test_legacy_top_three_rule_is_rejected(self):
        bad = deepcopy(self.value)
        bad["selection_policy"]["rule"] = {
            "schema": "score_diversity_v1", "width": 3, "primary": "score_desc",
            "diversity_field": "mechanism_family", "prediction_champion_separate": True,
        }
        with self.assertRaisesRegex(ValueError, "Canonical champion/challenger"):
            proposal.validate(bad)

    def test_reward_exposure_or_open_heldout_is_rejected(self):
        for field, value in (("reward_or_target_answer_available_during_proposal", True),
                             ("heldout_remains_sealed", False)):
            bad = deepcopy(self.value)
            bad["controls"][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "no-reward privacy"):
                proposal.validate(bad)

    def test_child_capacity_above_sixteen_is_rejected(self):
        bad = deepcopy(self.value)
        bad["selection_policy"]["child_capacity"]["maximum"] = 17
        with self.assertRaisesRegex(ValueError, "Canonical champion/challenger"):
            proposal.validate(bad)


if __name__ == "__main__":
    unittest.main()
