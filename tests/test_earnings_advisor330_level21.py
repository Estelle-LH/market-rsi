from decimal import Decimal as D
import unittest

from earnings_advisor330_level21 import apply_level21_policy, level21_specs


def target(kind="amount", center="120"):
    return {"kind": kind, "families": {name: [center] for name in (
        "original", "public_observations", "annual", "quarterly")}}


def facts(fresh="140", novelty="0.75", original=True):
    return {
        "fresh_point": fresh, "shown_point": "100", "original_forecast": original,
        "candidate_rows": [{"weight": "1", "previously_uncaptured": novelty, "opened": True}],
    }


class Advisor330Level21Tests(unittest.TestCase):
    def test_sixteen_predeclared_blend_specs(self):
        specs = level21_specs()
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({(row["mechanism_family"], row["raw_blend"])
                              for row in specs}), 16)

    def test_direct_blend_bypasses_gain_formula(self):
        companies = {"C": {"A": target()}}
        parent = {"C": {"predictions": [{"target_id": "A", "predicted_value": "100"}]}}
        revisions = {"C": {"A": facts(fresh="140")}}
        spec = next(row for row in level21_specs()
                    if row["mechanism_family"] == "amount_only" and row["raw_blend"] == "0.5")
        result = apply_level21_policy(companies, parent, revisions, spec)
        self.assertEqual(D(result["C"]["predictions"][0]["predicted_value"]), D("120"))

    def test_rejected_or_non_amount_forecast_stays_at_parent(self):
        companies = {"C": {"A": target(kind="percentage")}}
        parent = {"C": {"predictions": [{"target_id": "A", "predicted_value": "100"}]}}
        revisions = {"C": {"A": facts(fresh="140")}}
        spec = next(row for row in level21_specs()
                    if row["mechanism_family"] == "amount_only" and row["raw_blend"] == "1")
        self.assertEqual(apply_level21_policy(companies, parent, revisions, spec), parent)


if __name__ == "__main__":
    unittest.main()
