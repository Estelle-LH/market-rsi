from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from earnings_public_amount_candidates import build_direct_candidates


def question(title="2025 net sales", unit="USD millions"):
    return {"cik": "CIK0000000001", "cutoff": "2025-01-01", "target_id": "T001",
            "title": title, "unit": unit}


class PublicAmountCandidateTests(unittest.TestCase):
    def test_extracts_and_normalizes_explicit_public_amount(self):
        rows = build_direct_candidates(question=question(), opened={"E1": [{
            "text": "For 2025, net sales were $1.5 billion and net sales costs were $400 million."
        }]})
        self.assertEqual([row["value"] for row in rows], ["400"])
        self.assertTrue(all(row["evidence_id"] == "E1" for row in rows))

    def test_requires_year_metric_and_unit_in_same_span(self):
        opened = {
            "NO_YEAR": [{"text": "Net sales were $10 million."}],
            "NO_METRIC": [{"text": "For 2025, operating leases were $10 million."}],
            "NO_UNIT": [{"text": "For 2025, net sales were 10."}],
        }
        self.assertEqual(build_direct_candidates(question=question(), opened=opened), [])

    def test_percentage_and_basis_points_do_not_cross_units(self):
        percent = build_direct_candidates(
            question=question("2025 gross margin", "percentage of net sales"),
            opened={"E1": [{"text": "2025 gross margin was 44.6% and increased 240 basis points."}]})
        self.assertEqual([row["value"] for row in percent], ["44.6"])
        bps = build_direct_candidates(
            question=question("2025 gross margin change", "basis points"),
            opened={"E1": [{"text": "2025 gross margin change was 240 basis points to 44.6%."}]})
        self.assertEqual([row["value"] for row in bps], ["240"])

    def test_parentheses_and_global_table_scale_are_normalized(self):
        rows = build_direct_candidates(
            question=question("2025 operating cash flow", "USD millions"),
            opened={"E1": [{"text": "Operating cash flow, 2025 (amounts in millions): (12.5)"}]})
        self.assertEqual([row["value"] for row in rows], ["-12.5"])

    def test_is_bounded_and_deduplicated_per_evidence_value(self):
        rows = build_direct_candidates(
            question=question(),
            opened={"E1": [{"text": "2025 net sales were $1 million and $1 million and $2 million."}]},
            limit=1)
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
