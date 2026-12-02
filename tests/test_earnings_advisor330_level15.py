from decimal import Decimal as D
import unittest

from earnings_advisor330_level15 import apply_fresh_policy, level15_specs


def target(kind="amount"):
    return {"kind": kind}


class Advisor330Level15Tests(unittest.TestCase):
    def setUp(self):
        self.companies = {"C": {"T1": target(), "T2": target(), "T3": target()}}
        self.parent = {"C": {"predictions": [
            {"target_id": "T1", "predicted_value": "100"},
            {"target_id": "T2", "predicted_value": "100"},
            {"target_id": "T3", "predicted_value": "100"},
        ]}}
        self.fresh = {"C": {"predictions": [
            {"target_id": "T1", "predicted_value": "101"},
            {"target_id": "T2", "predicted_value": "104"},
            {"target_id": "T3", "predicted_value": "110"},
        ]}}

    def spec(self, family, value):
        return next(row for row in level15_specs()
                    if row["mechanism_family"] == family and row["parameter"] == value)

    def values(self, result):
        return {row["target_id"]: D(row["predicted_value"])
                for row in result["C"]["predictions"]}

    def test_sixteen_balanced_prospective_specs(self):
        specs = level15_specs()
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({(row["mechanism_family"], str(row["parameter"]))
                              for row in specs}), 16)

    def test_global_shrinkage(self):
        result = apply_fresh_policy(
            self.companies, self.parent, self.fresh,
            self.spec("global_shrinkage", "0.25"))
        self.assertEqual(self.values(result), {"T1": D("100.25"),
                                               "T2": D("101"),
                                               "T3": D("102.5")})

    def test_largest_and_smallest_select_different_targets(self):
        largest = self.values(apply_fresh_policy(
            self.companies, self.parent, self.fresh,
            self.spec("largest_delta_topk", 1)))
        smallest = self.values(apply_fresh_policy(
            self.companies, self.parent, self.fresh,
            self.spec("smallest_delta_topk", 1)))
        self.assertEqual(largest, {"T1": D("100"), "T2": D("100"), "T3": D("105")})
        self.assertEqual(smallest, {"T1": D("100.5"), "T2": D("100"), "T3": D("100")})

    def test_normalized_clip_limits_each_delta(self):
        result = apply_fresh_policy(
            self.companies, self.parent, self.fresh,
            self.spec("normalized_delta_clip", "0.5"))
        self.assertEqual(self.values(result), {"T1": D("101"),
                                               "T2": D("102.5"),
                                               "T3": D("102.5")})


if __name__ == "__main__":
    unittest.main()
