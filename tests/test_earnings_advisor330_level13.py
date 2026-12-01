from decimal import Decimal as D
import unittest

from earnings_advisor330_level13 import (
    GROUPS,
    anchor_value,
    apply_anchor_policy,
    level13_specs,
)


class Advisor330Level13Tests(unittest.TestCase):
    def test_sixteen_information_distinct_children_with_family_diversity(self):
        specs = level13_specs()
        self.assertEqual(len(specs), 16)
        self.assertEqual(len({row["anchor"] for row in specs}), 16)
        counts = {}
        for row in specs:
            counts[row["mechanism_family"]] = counts.get(row["mechanism_family"], 0) + 1
        self.assertGreaterEqual(len(counts), 4)
        self.assertLessEqual(max(counts.values()), 4)

    def test_individual_and_group_anchor_values(self):
        target = {
            "kind": "amount",
            "families": {
                "original": ["8", "10", "12"],
                "public_observations": ["20"],
                "annual-view-only-1796103819635": ["30"],
                "quarterly-outlook-1796102098170": ["40"],
                "h-target-tables-1796101312494": ["50"],
                "gcp-forecast-1796113313974": ["60"],
                "r-combined-1796085930343": ["70"],
                "r-evidence-trial-1796078535939": ["80"],
                "r-period-bridge-1796080685655-v2": ["90"],
                "r-valid-tools-1796083824077": ["100"],
            },
        }
        self.assertEqual(anchor_value(target, "original"), D("10"))
        self.assertEqual(anchor_value(target, "origin_public_median"), D("15"))
        self.assertEqual(anchor_value(target, "document_views_median"), D("40"))
        self.assertEqual(set(GROUPS), {
            "all_family_median", "non_original_median", "document_views_median",
            "research_variants_median", "source_guided_median", "origin_public_median",
        })

    def test_move_is_half_blend_capped_at_one_tolerance(self):
        families = {
            "original": ["200"], "public_observations": ["100"],
            "annual-view-only-1796103819635": ["100"],
            "quarterly-outlook-1796102098170": ["100"],
            "h-target-tables-1796101312494": ["100"],
            "gcp-forecast-1796113313974": ["100"],
            "r-combined-1796085930343": ["100"],
            "r-evidence-trial-1796078535939": ["100"],
            "r-period-bridge-1796080685655-v2": ["100"],
            "r-valid-tools-1796083824077": ["100"],
        }
        companies = {"C": {"T": {"kind": "amount", "families": families}}}
        incumbent = {"C": {"predictions": [{"target_id": "T", "predicted_value": "100"}]}}
        spec = next(row for row in level13_specs() if row["anchor"] == "original")
        result = apply_anchor_policy(companies, incumbent, spec)
        self.assertEqual(result["C"]["predictions"][0]["predicted_value"], "105.00")


if __name__ == "__main__":
    unittest.main()
