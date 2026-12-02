import unittest

from earnings_advisor352_portfolio_transfer import apply_corrections, corrections


class Advisor352PortfolioTransferTests(unittest.TestCase):
    def test_extracts_and_applies_three_company_corrections(self):
        parent = {c: {"predictions": [{"target_id": "T", "predicted_value": "1"}]}
                  for c in ("A", "B", "C")}
        combined = {c: {"predictions": [{"target_id": "T", "predicted_value": "2"}]}
                    for c in ("A", "B", "C")}
        rows = corrections(parent, combined)
        self.assertEqual(len(rows), 3)
        result = apply_corrections(parent, rows)
        self.assertTrue(all(result[c]["predictions"][0]["predicted_value"] == "2"
                            for c in result))
        self.assertTrue(all(parent[c]["predictions"][0]["predicted_value"] == "1"
                            for c in parent))


if __name__ == "__main__":
    unittest.main()
