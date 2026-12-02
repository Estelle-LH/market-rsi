import unittest

from earnings_advisor352_robust_followups import followup_specs, select_distinct_companies


class Advisor352RobustFollowupTests(unittest.TestCase):
    def test_requires_positive_and_multiple_families(self):
        base = {"company_id": "A", "target_id": "T", "target_title": "x",
                "parent_value": "1", "candidate_value": "2"}
        sweep = {"observations": [
            {**base, "delta_points": "0.5", "source_families": ["a", "b"]},
            {**base, "company_id": "B", "delta_points": "0.5", "source_families": ["a"]},
            {**base, "company_id": "C", "delta_points": "0", "source_families": ["a", "b"]},
        ]}
        rows = followup_specs(sweep)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["company_id"], "A")

    def test_selects_distinct_companies(self):
        def row(node, company, delta, support):
            return {"node_id": node, "company_id": company,
                    "source_families": list(range(support)),
                    "score": {"delta_points_vs_root": delta}}
        selected = select_distinct_companies([
            row("a", "A", "1", 2), row("b", "A", ".5", 5),
            row("c", "B", ".5", 4), row("d", "C", ".5", 3)])
        self.assertEqual([x["node_id"] for x in selected], ["a", "c", "d"])


if __name__ == "__main__":
    unittest.main()
