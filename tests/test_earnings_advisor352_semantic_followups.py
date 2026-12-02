import unittest

from earnings_advisor352_semantic_followups import semantic_mismatches


class Advisor352SemanticFollowupTests(unittest.TestCase):
    def test_rejects_wrong_metric_period_and_entity_even_when_value_scores(self):
        target = {"metric": "segment_sales", "period_months": 3,
                  "entity_scope": "segment", "unit": "thousands_usd"}
        evidence = {"metric": "disposed_business_sales", "period_months": 12,
                    "entity_scope": "disposed_business", "unit": "thousands_usd"}
        self.assertEqual(
            semantic_mismatches(target, evidence),
            ["metric", "period_months", "entity_scope"],
        )

    def test_accepts_exact_semantic_contract(self):
        target = {"metric": "product_line_revenue", "period_months": 3,
                  "entity_scope": "product_line", "unit": "thousands_usd"}
        self.assertEqual(semantic_mismatches(target, dict(target)), [])


if __name__ == "__main__":
    unittest.main()
