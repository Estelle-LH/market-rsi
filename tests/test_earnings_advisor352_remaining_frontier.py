import unittest

from earnings_advisor352_remaining_frontier import remaining_positive_specs, representative_specs


class Advisor352RemainingFrontierTests(unittest.TestCase):
    def _sweep(self):
        rows = []
        for index in range(8):
            variants = 2
            for variant in range(variants):
                rows.append({
                    "company_id": f"C{index}", "target_id": "T1", "target_title": "x",
                    "parent_value": "10", "candidate_value": str(11 + variant),
                    "delta_points": ".5", "source_families": ["a"] * (variant + 1),
                })
        return {"observations": rows}

    def test_selects_exactly_sixteen_positive_children(self):
        specs = remaining_positive_specs(self._sweep())
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({row["node_id"] for row in specs}), 16)

    def test_representative_prefers_more_family_support(self):
        specs = remaining_positive_specs(self._sweep())
        selected = representative_specs(specs)
        self.assertEqual(len(selected), 8)
        self.assertTrue(all(row["candidate_value"] == "12" for row in selected))


if __name__ == "__main__":
    unittest.main()
