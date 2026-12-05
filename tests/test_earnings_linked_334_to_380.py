import unittest

from earnings_linked_334_to_380 import difference_count


def panel(offset=0):
    return {
        f"C{company}": {"predictions": [
            {"target_id": f"T{target}", "predicted_value": str(offset + company * 10 + target)}
            for target in range(5)
        ]}
        for company in range(25)
    }


class LinkedTrajectoryTests(unittest.TestCase):
    def test_counts_one_changed_target(self):
        parent = panel()
        child = panel()
        child["C7"]["predictions"][2]["predicted_value"] = "999"
        self.assertEqual(difference_count(parent, child), 1)

    def test_rejects_non_125_target_panel(self):
        parent = panel()
        child = panel()
        child.pop("C24")
        with self.assertRaises(ValueError):
            difference_count(parent, child)


if __name__ == "__main__":
    unittest.main()
