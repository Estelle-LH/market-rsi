import unittest

from tools.earnings_300_to_330_bridge import baseline_panel, round17_panel


class BridgePanelTest(unittest.TestCase):
    def test_reconstructs_baseline(self):
        source = {
            "company_count": 25,
            "company_equal_mean_out_of5": 3.0,
            "rows": [
                {"cik": f"C{i}", "predictions": [
                    {"target_id": f"T{j}", "predicted_value": i + j}
                    for j in range(5)
                ]}
                for i in range(25)
            ],
        }
        panel = baseline_panel(source)
        self.assertEqual(len(panel), 25)
        self.assertEqual(panel["C0"]["predictions"][0]["predicted_value"], "0")

    def test_reconstructs_round17(self):
        source = {"comparison": {
            "candidate_mean": 3.18,
            "scored": 25,
            "rows": [
                {"company_id": f"C{i}", "targets": [
                    {"target_id": f"T{j}", "candidate_prediction": i + j}
                    for j in range(5)
                ]}
                for i in range(25)
            ],
        }}
        panel = round17_panel(source)
        self.assertEqual(len(panel), 25)
        self.assertEqual(panel["C24"]["predictions"][4]["predicted_value"], "28")


if __name__ == "__main__":
    unittest.main()
