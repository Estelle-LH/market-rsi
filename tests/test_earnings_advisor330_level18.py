from decimal import Decimal as D
import unittest

from earnings_advisor330_level18 import apply_consistency_gate, level18_specs


def amount_target(anchor="120"):
    families = {name: [anchor] for name in (
        "original", "public_observations", "annual-view-only-1796103819635",
        "quarterly-outlook-1796102098170", "h-target-tables-1796101312494",
        "gcp-forecast-1796113313974", "r-combined-1796085930343",
        "r-evidence-trial-1796078535939", "r-period-bridge-1796080685655-v2",
        "r-valid-tools-1796083824077")}
    return {"kind": "amount", "families": families}


class Advisor330Level18Tests(unittest.TestCase):
    def test_sixteen_amount_consistency_specs(self):
        specs = level18_specs()
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({(row["mechanism_family"], row["anchor"]) for row in specs}), 16)

    def test_direction_gate_accepts_agreement_and_rejects_disagreement(self):
        panel = {"C": {"A": amount_target("120"), "B": amount_target("80")}}
        parent = {"C": {"predictions": [
            {"target_id": "A", "predicted_value": "100"},
            {"target_id": "B", "predicted_value": "100"}]}}
        revised = {"C": {"predictions": [
            {"target_id": "A", "predicted_value": "105"},
            {"target_id": "B", "predicted_value": "105"}]}}
        revisions = {"C": {
            "A": {"fresh_point": "110", "shown_point": "100"},
            "B": {"fresh_point": "110", "shown_point": "100"}}}
        spec = next(row for row in level18_specs()
                    if row["mechanism_family"] == "direction_agreement"
                    and row["anchor"] == "original")
        result = apply_consistency_gate(panel, parent, revised, revisions, spec)
        values = {row["target_id"]: D(row["predicted_value"])
                  for row in result["C"]["predictions"]}
        self.assertEqual(values, {"A": D("105"), "B": D("100")})


if __name__ == "__main__":
    unittest.main()
