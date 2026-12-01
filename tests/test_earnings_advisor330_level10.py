import unittest

from earnings_advisor330_level10 import (
    LEVEL10_SCHEMA,
    MEMORY_PARENTS,
    apply_quality_gate,
    level10_specs,
)


class Advisor330Level10Tests(unittest.TestCase):
    def test_sixteen_specs_use_all_selected_memory_parents(self):
        rows = level10_specs()
        self.assertEqual(len(rows), 16)
        self.assertEqual({parent for row in rows for parent in row["memory_parent_ids"]},
                         set(MEMORY_PARENTS))
        self.assertEqual(LEVEL10_SCHEMA, "advisor330_discovery_level10_v1")

    def test_only_filing_quality_gate_changes(self):
        rows = level10_specs()
        self.assertEqual({row["changed_field"] for row in rows},
                         {"filing_evidence_quality_gate"})
        self.assertEqual(len({(row["quality_metric"], row["minimum_quality"])
                              for row in rows}), 16)

    def test_quality_gate_keeps_or_reverts_incumbent_prediction(self):
        root = {"issuer": {"predictions": [
            {"target_id": "T001", "predicted_value": "1"},
            {"target_id": "T002", "predicted_value": "2"},
        ]}}
        incumbent = {"issuer": {"predictions": [
            {"target_id": "T001", "predicted_value": "1.5"},
            {"target_id": "T002", "predicted_value": "2.5"},
        ]}}
        packets = {"issuer": {
            "T001": {"events": [{"filing_sha256": "a"}],
                     "facts": {"historical_observations": []}},
            "T002": {"events": [{"filing_sha256": "a"}, {"filing_sha256": "b"}],
                     "facts": {"historical_observations": []}},
        }}
        spec = {"quality_metric": "distinct_filing_count", "minimum_quality": 2}
        result = apply_quality_gate(root, incumbent, packets, spec)
        self.assertEqual(result["issuer"]["predictions"], [
            {"target_id": "T001", "predicted_value": "1"},
            {"target_id": "T002", "predicted_value": "2.5"},
        ])


if __name__ == "__main__":
    unittest.main()
