from decimal import Decimal
import unittest

from earnings_advisor330_discovery import (
    ROOT_POLICY,
    apply_policy,
    variant_specs,
)


class Advisor330DiscoveryTests(unittest.TestCase):
    def value(self, record):
        return Decimal(record["predictions"][0]["predicted_value"])

    def fixture(self):
        companies = {
            "A": {"T": {"kind": "amount", "families": {
                "original": [100, 102], "other": [98], "third": [101]}}},
            "B": {"T": {"kind": "amount", "families": {
                "original": [50, 52], "other": [49], "third": [51]}}},
        }
        baseline = {
            "A": {"predictions": [{"target_id": "T", "predicted_value": "100"}]},
            "B": {"predictions": [{"target_id": "T", "predicted_value": "50"}]},
        }
        revisions = {
            "A": {"T": {"candidate_rows": [{"weight": "1", "previously_uncaptured": "1",
                                                 "opened": True}],
                        "original_forecast": True, "fresh_point": "120", "shown_point": "100"}},
            "B": {"T": {"candidate_rows": [{"weight": "1", "previously_uncaptured": "0",
                                                 "opened": True}],
                        "original_forecast": True, "fresh_point": "60", "shown_point": "50"}},
        }
        return companies, baseline, revisions

    def test_sixteen_unique_single_field_variants(self):
        rows = variant_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({row["node_id"] for row in rows}), 16)
        self.assertEqual(len({tuple(sorted(row["policy"].items())) for row in rows}), 16)
        for row in rows:
            changed = [key for key in ROOT_POLICY if row["policy"][key] != ROOT_POLICY[key]]
            self.assertEqual(changed, [row["changed_field"]])

    def test_root_policy_changes_only_novel_target(self):
        companies, baseline, revisions = self.fixture()
        result = apply_policy(companies, baseline, revisions, ROOT_POLICY)
        self.assertNotEqual(result["A"], baseline["A"])
        self.assertEqual(self.value(result["B"]), self.value(baseline["B"]))

    def test_gain_scale_is_monotonic_in_fixture(self):
        companies, baseline, revisions = self.fixture()
        low = dict(ROOT_POLICY, gain_scale="0.5")
        high = dict(ROOT_POLICY, gain_scale="1.5")
        a = apply_policy(companies, baseline, revisions, low)
        b = apply_policy(companies, baseline, revisions, high)
        low_value = float(a["A"]["predictions"][0]["predicted_value"])
        high_value = float(b["A"]["predictions"][0]["predicted_value"])
        self.assertGreater(high_value, low_value)

    def test_direction_gate_can_suppress_disagreement(self):
        companies, baseline, revisions = self.fixture()
        revisions["A"]["T"]["fresh_point"] = "80"
        policy = dict(ROOT_POLICY, agreement_gate=True)
        result = apply_policy(companies, baseline, revisions, policy)
        self.assertEqual(self.value(result["A"]), self.value(baseline["A"]))


if __name__ == "__main__":
    unittest.main()
