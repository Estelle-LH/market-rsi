import unittest

from earnings_advisor330_level11 import (
    LEVEL11_SCHEMA,
    MEMORY_PARENTS,
    apply_concentration_gate,
    level11_specs,
)


class Advisor330Level11Tests(unittest.TestCase):
    def test_sixteen_specs_use_all_selected_memory_parents(self):
        rows = level11_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual({parent for row in rows for parent in row["memory_parent_ids"]},
                         set(MEMORY_PARENTS))
        self.assertEqual(LEVEL11_SCHEMA, "advisor330_discovery_level11_v1")

    def test_only_search_concentration_gate_changes(self):
        rows = level11_specs()
        self.assertEqual({row["changed_field"] for row in rows},
                         {"search_evidence_concentration_gate"})
        self.assertEqual(len({(row["quality_metric"], row["comparison"], row["threshold"])
                              for row in rows}), 16)

    def test_maximum_concentration_gate_keeps_or_reverts(self):
        root = {"issuer": {"predictions": [
            {"target_id": "T001", "predicted_value": "1"},
            {"target_id": "T002", "predicted_value": "2"},
        ]}}
        incumbent = {"issuer": {"predictions": [
            {"target_id": "T001", "predicted_value": "1.5"},
            {"target_id": "T002", "predicted_value": "2.5"},
        ]}}
        revisions = {"issuer": {
            "T001": {"candidate_rows": [
                {"opened": True, "weight": "9", "previously_uncaptured": "1"},
                {"opened": True, "weight": "1", "previously_uncaptured": "1"},
            ]},
            "T002": {"candidate_rows": [
                {"opened": True, "weight": "1", "previously_uncaptured": "1"},
                {"opened": True, "weight": "1", "previously_uncaptured": "1"},
            ]},
        }}
        spec = {"quality_metric": "maximum_weight_share", "comparison": "maximum",
                "threshold": "0.60"}
        result = apply_concentration_gate(root, incumbent, revisions, spec)
        self.assertEqual(result["issuer"]["predictions"], [
            {"target_id": "T001", "predicted_value": "1"},
            {"target_id": "T002", "predicted_value": "2.5"},
        ])


if __name__ == "__main__":
    unittest.main()
