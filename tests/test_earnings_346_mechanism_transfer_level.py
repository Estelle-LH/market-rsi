import unittest

from earnings_346_mechanism_transfer_level import transfer_delta, validate_plan


class Continuous346TransferTests(unittest.TestCase):
    def test_requires_sixteen_distinct_mechanisms(self):
        children = [{"child_id": f"c{i}", "mechanism_family": f"m{i}"} for i in range(16)]
        plan = {"schema": "earnings_continuous346_transfer_plan_v1", "children": children}
        self.assertIs(validate_plan(plan), plan)
        children[-1]["mechanism_family"] = "m0"
        with self.assertRaisesRegex(ValueError, "Distinct mechanism"):
            validate_plan(plan)

    def test_accepts_parent_generic_v2_plan(self):
        children = [{"child_id": f"c{i}", "mechanism_family": f"m{i}"}
                    for i in range(16)]
        plan = {"schema": "earnings_continuous_transfer_plan_v2",
                "children": children}
        self.assertIs(validate_plan(plan), plan)

    def test_transfers_exactly_one_target(self):
        parent = {"C": {"predictions": [{"target_id": "T", "predicted_value": "10"}]}}
        anchor = {"C": {"predictions": [{"target_id": "T", "predicted_value": "20"}]}}
        source = {"C": {"predictions": [{"target_id": "T", "predicted_value": "30"}]}}
        child, delta = transfer_delta(parent, anchor, source)
        self.assertEqual(child["C"]["predictions"][0]["predicted_value"], "30")
        self.assertEqual(delta["composition_parent_value"], "10")


if __name__ == "__main__":
    unittest.main()
