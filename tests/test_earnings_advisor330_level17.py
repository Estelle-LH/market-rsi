from decimal import Decimal as D
import unittest

from earnings_advisor330_level17 import apply_kind_gate, level17_specs


class Advisor330Level17Tests(unittest.TestCase):
    def test_sixteen_quality_by_kind_specs(self):
        specs = level17_specs()
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({(tuple(row["target_kinds"]), row["quality_field"])
                              for row in specs}), 16)

    def test_kind_gate_reverts_unselected_targets(self):
        panel = {"C": {"A": {"kind": "amount"}, "P": {"kind": "percentage"}}}
        parent = {"C": {"predictions": [
            {"target_id": "A", "predicted_value": "100"},
            {"target_id": "P", "predicted_value": "10"},
        ]}}
        revised = {"C": {"predictions": [
            {"target_id": "A", "predicted_value": "110"},
            {"target_id": "P", "predicted_value": "11"},
        ]}}
        result = apply_kind_gate(panel, parent, revised, ["percentage"])
        values = {row["target_id"]: D(row["predicted_value"])
                  for row in result["C"]["predictions"]}
        self.assertEqual(values, {"A": D("100"), "P": D("11")})


if __name__ == "__main__":
    unittest.main()
