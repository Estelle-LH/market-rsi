from decimal import Decimal
import unittest

from earnings_advisor330_level3 import (
    LEVEL3_SCHEMA,
    SELECTED_LEVEL2,
    _policy_for,
    apply_level3_policy,
    level3_specs,
)


class Advisor330Level3Tests(unittest.TestCase):
    def fixture(self):
        companies = {
            "A": {"T": {"kind": "amount", "families": {
                "original": [100, 102], "other": [98], "third": [99]}}},
            "B": {"T": {"kind": "amount", "families": {
                "original": [50, 52], "other": [60], "third": [58]}}},
        }
        baseline = {
            "A": {"predictions": [{"target_id": "T", "predicted_value": "100"}]},
            "B": {"predictions": [{"target_id": "T", "predicted_value": "50"}]},
        }
        revisions = {
            "A": {"T": {"candidate_rows": [
                {"weight": "1", "previously_uncaptured": "1", "opened": True}],
                "original_forecast": True, "fresh_point": "120", "shown_point": "100"}},
            "B": {"T": {"candidate_rows": [
                {"weight": "1", "previously_uncaptured": "0.3", "opened": True}],
                "original_forecast": True, "fresh_point": "60", "shown_point": "50"}},
        }
        return companies, baseline, revisions

    def value(self, record):
        return Decimal(record["predictions"][0]["predicted_value"])

    def test_sixteen_specs_use_exact_selected_parents(self):
        rows = level3_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({row["node_id"] for row in rows}), 16)
        self.assertEqual({parent for row in rows for parent in row["parent_ids"]},
                         set(SELECTED_LEVEL2))

    def test_agreement_gain_changes_only_agreement_side(self):
        companies, baseline, revisions = self.fixture()
        result = apply_level3_policy(companies, baseline, revisions, level3_specs()[0])
        self.assertGreater(self.value(result["A"]), Decimal("100"))
        self.assertGreater(self.value(result["B"]), Decimal("50"))
        policy_disagreement = _policy_for(
            level3_specs()[0], True, False, Decimal("1"), Decimal("1"))
        policy_agreement = _policy_for(
            level3_specs()[0], False, True, Decimal("1"), Decimal("1"))
        self.assertEqual(policy_disagreement["gain_scale"], "0.75")
        self.assertEqual(policy_agreement["gain_scale"], "1.10")

    def test_novelty_gate_preserves_root_below_threshold(self):
        spec = level3_specs()[11]
        low = _policy_for(spec, True, False, Decimal("1"), Decimal("0.30"))
        high = _policy_for(spec, True, False, Decimal("1"), Decimal("0.50"))
        self.assertEqual(low["gain_scale"], "1")
        self.assertEqual(high["gain_scale"], "0.75")
        self.assertEqual(high["prior_buffer"], "0.5")

    def test_recombination_contains_both_selected_mechanisms(self):
        spec = level3_specs()[12]
        policy = _policy_for(spec, True, False, Decimal("0.75"), Decimal("0.5"))
        self.assertEqual(policy["gain_scale"], "0.75")
        self.assertEqual(policy["cap_multiplier"], "1.5")
        self.assertEqual(LEVEL3_SCHEMA, "advisor330_discovery_level3_v1")


if __name__ == "__main__":
    unittest.main()
