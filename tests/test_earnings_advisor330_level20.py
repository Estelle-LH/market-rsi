from decimal import Decimal as D
import unittest

from earnings_advisor330_level20 import apply_level20_policy, level20_specs


def target(kind="amount", center="120"):
    return {"kind": kind, "families": {name: [center] for name in (
        "original", "public_observations", "annual", "quarterly")}}


def facts(fresh="140", opened=True, novelty="0.75"):
    return {
        "fresh_point": fresh,
        "shown_point": "100",
        "original_forecast": True,
        "candidate_rows": [{
            "weight": "1", "previously_uncaptured": novelty, "opened": opened,
        }],
    }


class Advisor330Level20Tests(unittest.TestCase):
    def test_sixteen_predeclared_factorial_specs(self):
        specs = level20_specs()
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({(row["mechanism_family"], row["gain_scale"])
                              for row in specs}), 16)

    def test_direction_and_novelty_gate_requires_both(self):
        companies = {"C": {"A": target(center="120"), "B": target(center="80")}}
        parent = {"C": {"predictions": [
            {"target_id": "A", "predicted_value": "100"},
            {"target_id": "B", "predicted_value": "100"},
        ]}}
        revisions = {"C": {
            "A": facts(fresh="140", novelty="0.75"),
            "B": facts(fresh="140", novelty="0.25"),
        }}
        spec = next(row for row in level20_specs()
                    if row["mechanism_family"] == "direction_and_novelty_050"
                    and row["gain_scale"] == "2")
        result = apply_level20_policy(companies, parent, revisions, spec)
        values = {row["target_id"]: D(row["predicted_value"])
                  for row in result["C"]["predictions"]}
        self.assertGreater(values["A"], D("100"))
        self.assertEqual(values["B"], D("100"))

    def test_amount_gate_leaves_non_amount_at_parent(self):
        companies = {"C": {"A": target(kind="percentage", center="120")}}
        parent = {"C": {"predictions": [{"target_id": "A", "predicted_value": "100"}]}}
        revisions = {"C": {"A": facts()}}
        spec = next(row for row in level20_specs()
                    if row["mechanism_family"] == "amount_only"
                    and row["gain_scale"] == "4")
        result = apply_level20_policy(companies, parent, revisions, spec)
        self.assertEqual(result, parent)


if __name__ == "__main__":
    unittest.main()
