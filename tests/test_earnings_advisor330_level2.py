from decimal import Decimal
import unittest

from earnings_advisor330_level2 import (
    LEVEL2_SCHEMA,
    SELECTED_LEVEL1,
    apply_conditional_policy,
    level2_specs,
)
from earnings_advisor330_discovery import ROOT_POLICY, apply_policy


class Advisor330Level2Tests(unittest.TestCase):
    def fixture(self):
        companies = {
            "A": {"T": {"kind": "amount", "families": {
                "original": [100, 102], "other": [98], "third": [99]}}},
            "B": {"T": {"kind": "amount", "families": {
                "original": [50, 52], "other": [48], "third": [49]}}},
        }
        baseline = {
            "A": {"predictions": [{"target_id": "T", "predicted_value": "100"}]},
            "B": {"predictions": [{"target_id": "T", "predicted_value": "50"}]},
        }
        revisions = {
            "A": {"T": {"candidate_rows": [
                {"weight": "1", "previously_uncaptured": "1", "opened": True},
                {"weight": "0.25", "previously_uncaptured": "1", "opened": True}],
                "original_forecast": True, "fresh_point": "120", "shown_point": "100"}},
            "B": {"T": {"candidate_rows": [
                {"weight": "0.5", "previously_uncaptured": "1", "opened": True}],
                "original_forecast": True, "fresh_point": "60", "shown_point": "50"}},
        }
        return companies, baseline, revisions

    def value(self, record):
        return Decimal(record["predictions"][0]["predicted_value"])

    def test_sixteen_distinct_specs_use_all_selected_parents(self):
        rows = level2_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({row["node_id"] for row in rows}), 16)
        self.assertEqual({parent for row in rows for parent in row["parent_ids"]},
                         set(SELECTED_LEVEL1))

    def test_high_coverage_disagreement_is_conditionally_changed(self):
        companies, baseline, revisions = self.fixture()
        spec = level2_specs()[1]  # gain scale 0.75, minimum coverage 1.00
        result = apply_conditional_policy(companies, baseline, revisions, spec)
        root = apply_policy(companies, baseline, revisions, ROOT_POLICY)
        self.assertNotEqual(self.value(result["A"]), self.value(root["A"]))
        self.assertEqual(self.value(result["B"]), self.value(root["B"]))

    def test_low_coverage_target_keeps_root_policy(self):
        companies, baseline, revisions = self.fixture()
        low_threshold = level2_specs()[0]
        high_threshold = level2_specs()[3]
        low = apply_conditional_policy(companies, baseline, revisions, low_threshold)
        high = apply_conditional_policy(companies, baseline, revisions, high_threshold)
        self.assertNotEqual(self.value(low["A"]), self.value(high["A"]))

    def test_level2_schema_is_distinct(self):
        self.assertEqual(LEVEL2_SCHEMA, "advisor330_discovery_level2_v1")


if __name__ == "__main__":
    unittest.main()
