import copy
import json
from pathlib import Path
import unittest

from earnings_amount_consistency_proposal import validate


PROPOSAL = (Path(__file__).resolve().parents[1] / "research" / "market_rsi" /
            "experiments" / "round18_16x3" / "proposals" /
            "level28-amount-consistency-v1.json")


class AmountConsistencyProposalTests(unittest.TestCase):
    def fixture(self):
        return json.loads(PROPOSAL.read_text())

    def test_checked_in_proposal_is_exact(self):
        value = validate(self.fixture())
        self.assertEqual(value["research_profile"]["name"], "amount_consistency_v1")
        self.assertFalse(value["controls"]["reward_or_target_answer_available_during_proposal"])

    def test_prompt_or_memory_drift_fails(self):
        for mutate in (
            lambda value: value["research_profile"].update(prompt_sha256="0" * 64),
            lambda value: value["memory_head"].update(sha256="0" * 64),
        ):
            value = copy.deepcopy(self.fixture())
            mutate(value)
            with self.assertRaises(ValueError):
                validate(value)


if __name__ == "__main__":
    unittest.main()
