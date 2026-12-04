from decimal import Decimal
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_insample_paper_audit as audit


class InSamplePaperAuditTests(unittest.TestCase):
    def test_prefix_best_preserves_ordered_search_diagnostic(self):
        scores = [Decimal("3.28"), Decimal("3.30")] + [Decimal("3.28")] * 14
        self.assertEqual(audit.prefix_best(scores), {
            "1": "3.28", "2": "3.30", "4": "3.30", "8": "3.30", "16": "3.30",
        })

    def test_aggregate_levels_counts_children_and_advances(self):
        def level(parent, values):
            return {
                "children_evaluated": 16,
                "evaluation_scope": "reused_panel_discovery",
                "root": {"mean": parent},
                "outcomes": [{"score": {"mean": value}} for value in values],
                "selected_node_ids": ["a", "b", "c"],
            }
        result = audit.aggregate_levels([
            level("3.30", ["3.30"] * 16),
            level("3.30", ["3.32"] + ["3.30"] * 15),
        ])
        self.assertEqual(result["children_evaluated"], 32)
        self.assertEqual(result["levels_advancing_parent"], 1)
        self.assertEqual(result["aggregate_score_distribution"], {"3.32": 1, "3.30": 31})
        self.assertEqual(sum(x["selected_children"] for x in result["levels"]), 6)

    def test_incomplete_level_is_rejected(self):
        bad = {
            "children_evaluated": 15,
            "evaluation_scope": "reused_panel_discovery",
            "root": {"mean": "3.30"},
            "outcomes": [{"score": {"mean": "3.30"}}] * 15,
            "selected_node_ids": [],
        }
        with self.assertRaisesRegex(ValueError, "complete 16-child"):
            audit.aggregate_levels([bad])

    def test_post_champion_cost_counts_only_selected_sequence(self):
        events = [
            {"sequence": 42, "cost_nano_usd": 99, "prediction_decision": "retain_parent"},
            {"sequence": 43, "cost_nano_usd": 2_000_000_000, "prediction_decision": "retain_parent"},
            {"sequence": 44, "cost_nano_usd": 3_000_000_000, "prediction_decision": "discovery_advance"},
        ]
        result = audit.post_champion_cost(events)
        self.assertEqual(result["provider_cost_nano_usd"], 5_000_000_000)
        self.assertEqual(result["provider_cost_usd"], "5.0000000")
        self.assertEqual(result["discovery_advances"], 1)


if __name__ == "__main__":
    unittest.main()
