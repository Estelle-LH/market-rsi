from pathlib import Path
import copy
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_bounded_direct_proposal as proposal


class BoundedDirectProposalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = (Path(__file__).resolve().parents[1] / "research" / "market_rsi"
                    / "experiments" / "round18_16x3" / "proposals"
                    / "level32-bounded-direct-selection-v1.json")
        cls.value = json.loads(cls.path.read_text())

    def test_exact_proposal_passes(self):
        self.assertEqual(proposal.validate(copy.deepcopy(self.value))["proposal_id"],
                         "round18-level32-bounded-direct-selection")

    def test_prompt_or_parent_drift_fails(self):
        value = copy.deepcopy(self.value)
        value["research_profile"]["prompt_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "bounded-direct prompt"):
            proposal.validate(value)
        value = copy.deepcopy(self.value)
        value["active_prediction_parent"]["discovery_score"] = 3.81
        with self.assertRaisesRegex(ValueError, "3.80 parent"):
            proposal.validate(value)

    def test_cannot_allow_free_numbers_or_expand_candidates(self):
        value = copy.deepcopy(self.value)
        value["controls"]["model_cannot_write_free_numeric_value"] = False
        with self.assertRaisesRegex(ValueError, "bounded-direct controls"):
            proposal.validate(value)
        value = copy.deepcopy(self.value)
        value["controls"]["candidate_limit_per_target"] = 16
        with self.assertRaisesRegex(ValueError, "bounded-direct controls"):
            proposal.validate(value)


if __name__ == "__main__":
    unittest.main()
