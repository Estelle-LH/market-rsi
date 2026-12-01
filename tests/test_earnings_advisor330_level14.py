from decimal import Decimal as D
import unittest

from earnings_advisor330_level14 import apply_sparse_policy, level14_specs


def target(original, public="110"):
    return {"kind": "amount", "families": {
        "original": [str(original)], "public_observations": [public],
        "annual-view-only-1796103819635": ["110"],
        "quarterly-outlook-1796102098170": ["110"],
        "h-target-tables-1796101312494": ["110"],
        "gcp-forecast-1796113313974": ["110"],
        "r-combined-1796085930343": ["110"],
        "r-evidence-trial-1796078535939": ["110"],
        "r-period-bridge-1796080685655-v2": ["110"],
        "r-valid-tools-1796083824077": ["110"],
    }}


class Advisor330Level14Tests(unittest.TestCase):
    def test_sixteen_balanced_sparse_specs(self):
        specs = level14_specs()
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({(row["mechanism_family"], row["anchor"]) for row in specs}), 16)
        self.assertEqual({row["maximum_changed_targets_per_company"] for row in specs}, {1})

    def test_agreement_changes_only_strongest_target(self):
        companies = {"C": {"T1": target(120), "T2": target(150)}}
        incumbent = {"C": {"predictions": [
            {"target_id": "T1", "predicted_value": "100"},
            {"target_id": "T2", "predicted_value": "100"},
        ]}}
        root = {"C": {"predictions": [
            {"target_id": "T1", "predicted_value": "100"},
            {"target_id": "T2", "predicted_value": "100"},
        ]}}
        revisions = {"C": {
            "T1": {"fresh_point": "110", "shown_point": "100"},
            "T2": {"fresh_point": "120", "shown_point": "100"},
        }}
        spec = next(row for row in level14_specs()
                    if row["mechanism_family"] == "search_agreement_nudge" and row["anchor"] == "original")
        result = apply_sparse_policy(companies, root, incumbent, revisions, spec)
        values = {row["target_id"]: D(row["predicted_value"]) for row in result["C"]["predictions"]}
        self.assertEqual(values["T1"], D("100"))
        self.assertEqual(values["T2"], D("102.5"))

    def test_disagreement_can_revert_one_incumbent_change(self):
        companies = {"C": {"T1": target(80), "T2": target(80)}}
        incumbent = {"C": {"predictions": [
            {"target_id": "T1", "predicted_value": "102"},
            {"target_id": "T2", "predicted_value": "103"},
        ]}}
        root = {"C": {"predictions": [
            {"target_id": "T1", "predicted_value": "100"},
            {"target_id": "T2", "predicted_value": "100"},
        ]}}
        revisions = {"C": {
            "T1": {"fresh_point": "110", "shown_point": "100"},
            "T2": {"fresh_point": "120", "shown_point": "100"},
        }}
        spec = next(row for row in level14_specs()
                    if row["mechanism_family"] == "disagreement_revert" and row["anchor"] == "original")
        result = apply_sparse_policy(companies, root, incumbent, revisions, spec)
        changed = [row for row in result["C"]["predictions"]
                   if D(row["predicted_value"]) != D(incumbent["C"]["predictions"][["T1", "T2"].index(row["target_id"])]["predicted_value"])]
        self.assertEqual(len(changed), 1)


if __name__ == "__main__":
    unittest.main()
