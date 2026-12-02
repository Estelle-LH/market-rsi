import unittest

from earnings_advisor352_target_sweep import sweep_specs


class Advisor352TargetSweepTests(unittest.TestCase):
    def test_sweep_deduplicates_equal_family_centers(self):
        companies = {"C": {"T": {"families": {
            "a": ["10"], "b": ["10"], "c": ["20"], "d": ["30"]}}}}
        parent = {"C": {"predictions": [{"target_id": "T", "predicted_value": "17"}]}}
        packets = {"C": {"T": {"standard": {"title": "Example target"}}}}
        specs = sweep_specs(companies, parent, packets)
        self.assertEqual([row["candidate_value"] for row in specs], ["10", "15", "20", "30"])
        consensus = next(row for row in specs if row["candidate_value"] == "15")
        self.assertEqual(consensus["source_families"], ["median_of_family_centers"])

    def test_sweep_excludes_parent_value(self):
        companies = {"C": {"T": {"families": {
            "a": ["10"], "b": ["20"], "c": ["30"]}}}}
        parent = {"C": {"predictions": [{"target_id": "T", "predicted_value": "20"}]}}
        packets = {"C": {"T": {"standard": {"title": "Example target"}}}}
        specs = sweep_specs(companies, parent, packets)
        self.assertEqual([row["candidate_value"] for row in specs], ["10", "30"])


if __name__ == "__main__":
    unittest.main()
