from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from earnings_forecast_consensus_gate import apply_consensus_gate


def q(target):
    return {"cik": "CIK0000000001", "cutoff": "2026-01-01", "target_id": target,
            "title": "Revenue for the three months ended 2025-12-31",
            "unit": "USD millions"}


def packet(question, midpoint):
    return {"standard": question, "bridge": None, "outlook": [{
        "kind": "direct management range", "forecast_period_end": "2025-12-31",
        "months": 3, "requested_unit": "USD millions", "central_value": str(midpoint),
        "filing": "filings/a.md", "filing_sha256": "a" * 64,
        "operands": [{"amounts": [str(midpoint - 1), str(midpoint + 1)]}],
    }]}


class ForecastConsensusGateTests(unittest.TestCase):
    def setUp(self):
        cik = "CIK0000000001"
        self.parent = {cik: {"predictions": [
            {"target_id": "T001", "predicted_value": "90"},
            {"target_id": "T002", "predicted_value": "99"},
        ]}}
        self.packets = {cik: {"T001": packet(q("T001"), 102),
                              "T002": packet(q("T002"), 80)}}
        families = {f"family-{index}": [str(value)]
                    for index, value in enumerate(range(96, 111))}
        self.fixed = {cik: {
            "T001": {"kind": "amount", "families": families},
            "T002": {"kind": "amount", "families": families},
        }}

    def test_selects_only_candidate_closer_to_consensus(self):
        candidate, audit = apply_consensus_gate(self.packets, self.fixed, self.parent)
        rows = candidate["CIK0000000001"]["predictions"]
        self.assertEqual([row["predicted_value"] for row in rows], ["102", "99"])
        self.assertEqual(audit["CIK0000000001"]["T001"]["eligible_count"], 1)
        self.assertEqual(audit["CIK0000000001"]["T002"]["eligible_count"], 0)

    def test_requires_common_panel(self):
        with self.assertRaisesRegex(ValueError, "common"):
            apply_consensus_gate({}, self.fixed, self.parent)


if __name__ == "__main__":
    unittest.main()
