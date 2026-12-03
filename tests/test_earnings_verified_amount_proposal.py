from pathlib import Path
import copy
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_verified_amount_proposal as proposal


class VerifiedAmountProposalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = (Path(__file__).resolve().parents[1] / "research" / "market_rsi"
                    / "experiments" / "round18_16x3" / "proposals"
                    / "level29-verified-amount-proof-v1.json")
        cls.value = json.loads(cls.path.read_text())

    def test_exact_proposal_passes(self):
        self.assertEqual(proposal.validate(copy.deepcopy(self.value))["proposal_id"],
                         "round18-level29-verified-amount-proof")

    def test_parent_or_prompt_drift_fails(self):
        value = copy.deepcopy(self.value)
        value["active_prediction_parent"]["discovery_score"] = 3.81
        with self.assertRaisesRegex(ValueError, "3.80 parent"):
            proposal.validate(value)
        value = copy.deepcopy(self.value)
        value["research_profile"]["prompt_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "machine-verified prompt"):
            proposal.validate(value)

    def test_cannot_weaken_fail_closed_control(self):
        value = copy.deepcopy(self.value)
        value["controls"]["unverified_revision_falls_back_to_exact_parent"] = False
        with self.assertRaisesRegex(ValueError, "fail-closed controls"):
            proposal.validate(value)


if __name__ == "__main__":
    unittest.main()
