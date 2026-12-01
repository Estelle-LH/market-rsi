from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import unittest

from earnings_advisor330_level12 import (
    LEVEL12_SCHEMA,
    _proposal_matches_specs,
    apply_diverse_policy,
    level12_specs,
    select_evidence,
)
from earnings_research_policy import validate_proposal


ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "research/market_rsi/experiments/round18_16x3/rules/advisor-lessons-policy.json"
PROPOSAL = ROOT / "research/market_rsi/experiments/round18_16x3/proposals/level12-diverse-evidence.json"


def row(form, filed, novelty, *, opened=True, suffix="x"):
    return {
        "opened": opened,
        "previously_uncaptured": str(novelty),
        "row_id": f"filings/{form}_{filed}_abc.md@1#{suffix}",
        "weight": "1",
    }


class Advisor330Level12Tests(unittest.TestCase):
    def test_proposal_passes_policy_and_matches_sixteen_specs(self):
        policy = json.loads(POLICY.read_text())
        proposal = json.loads(PROPOSAL.read_text())
        validate_proposal(proposal, policy)
        specs = level12_specs()
        _proposal_matches_specs(proposal, specs)
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({value["mechanism_family"] for value in specs}), 4)
        self.assertEqual(LEVEL12_SCHEMA, "advisor330_discovery_level12_v1")

    def test_form_portfolios_are_semantically_distinct(self):
        rows = [row("10-K", "2025-08-01", 1, suffix="a"),
                row("10-Q", "2025-11-01", 1, suffix="b"),
                row("8-K", "2026-01-01", 1, suffix="c")]
        cutoff = date(2026, 2, 1)
        self.assertEqual(len(select_evidence(rows, "periodic_only", cutoff)), 2)
        self.assertEqual(len(select_evidence(rows, "quarterly_only", cutoff)), 1)
        self.assertEqual(len(select_evidence(rows, "current_report_only", cutoff)), 1)
        self.assertEqual(len(select_evidence(rows, "multi_form_support", cutoff)), 3)

    def test_temporal_and_novelty_selection_use_row_metadata(self):
        rows = [row("10-K", "2025-08-01", 0, suffix="a"),
                row("10-Q", "2025-11-01", ".5", suffix="b"),
                row("8-K", "2026-01-15", 1, suffix="c")]
        cutoff = date(2026, 2, 1)
        self.assertEqual(select_evidence(rows, "latest_filing", cutoff)[0]["row_id"], rows[2]["row_id"])
        self.assertEqual(len(select_evidence(rows, "cutoff_calendar_quarter", cutoff)), 1)
        self.assertEqual(len(select_evidence(rows, "positive_novelty", cutoff)), 2)
        self.assertEqual(len(select_evidence(rows, "complete_novelty", cutoff)), 1)

    def test_diverse_policy_preserves_shape_and_changes_forecast(self):
        companies = {"A": {"T": {"kind": "amount", "families": {
            "original": [110], "other": [90], "third": [95]}}}}
        baseline = {"A": {"predictions": [{"target_id": "T", "predicted_value": "100"}]}}
        revisions = {"A": {"T": {
            "candidate_rows": [row("10-Q", "2026-01-15", 1)],
            "original_forecast": True,
            "fresh_point": "120",
            "shown_point": "100",
        }}}
        cutoffs = {"A": "2026-02-01"}
        spec = level12_specs()[1]
        result = apply_diverse_policy(companies, baseline, revisions, cutoffs, spec)
        value = Decimal(result["A"]["predictions"][0]["predicted_value"])
        self.assertNotEqual(value, Decimal("100"))

    def test_unknown_or_noncanonical_rows_fail_closed(self):
        bad = row("10-Q", "2026-01-15", 1)
        bad["row_id"] = "not-a-filing-row"
        with self.assertRaisesRegex(ValueError, "Canonical filing row ID"):
            select_evidence([bad], "latest_filing", date(2026, 2, 1))
        with self.assertRaisesRegex(ValueError, "Known evidence-selection"):
            select_evidence([row("10-Q", "2026-01-15", 1)], "unknown", date(2026, 2, 1))


if __name__ == "__main__":
    unittest.main()
