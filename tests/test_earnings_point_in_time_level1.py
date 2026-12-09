import json
from pathlib import Path
import tempfile
import unittest

import earnings_point_in_time_level1 as level1


class PointInTimeLevel1Tests(unittest.TestCase):
    def test_prior_memory_carries_retained_public_mechanism(self):
        outcomes = [{"child_id": f"c{i}", "mechanism_family": f"family-{i}",
                     "score": {"delta_vs_parent": "0.02" if i == 4 else "0",
                               "changed_targets": 3 if i == 4 else 0}}
                    for i in range(16)]
        value = level1.prior_level_memory(
            {"outcomes": outcomes, "selected_child_ids": ["c4"],
             "parent": {"mean": "3.0"}}, 4)
        self.assertEqual(value["facts"][0]["children_improving_parent"], 1)
        self.assertEqual(value["mechanisms"], [{"child_id": "c4",
                                                "mechanism_family": "family-4",
                                                "changed_targets": 3,
                                                "decision": "retained_for_next_level"}])
        self.assertIn("compatible", value["facts"][0]["aggregate_lesson"])
        self.assertEqual(value["prior_scores"][0]["parent_score"], "redacted")
        self.assertNotIn("3.0", json.dumps(value, sort_keys=True))

    def test_prior_memory_distinguishes_applied_neutral_plateau(self):
        outcomes = [{"child_id": f"c{i}", "mechanism_family": f"family-{i}",
                     "score": {"delta_vs_parent": "0",
                               "changed_targets": 1 if i < 4 else 0}}
                    for i in range(16)]
        value = level1.prior_level_memory(
            {"outcomes": outcomes, "selected_child_ids": [],
             "parent": {"mean": "3.56"}}, 8)
        self.assertIn("stronger", value["facts"][0]["aggregate_lesson"])
        self.assertNotIn("3.56", json.dumps(value, sort_keys=True))

    def test_bridge_memory_carries_only_aggregate_no_gain_lessons(self):
        parent_sha = "a" * 64
        outcomes = [{"child_id": f"legacy-{i:02d}",
                     "mechanism_family": f"legacy-family-{i:02d}",
                     "delta_mean": "-0.02" if i < 3 else "0.0",
                     "target_id": f"T{i:03d}",
                     "candidate_value": str(100 + i)}
                    for i in range(16)]
        result = {"schema": "earnings_continuous_transfer_result_v2",
                  "status": "COMPLETE", "children_evaluated": 16,
                  "parent": {"sha256": parent_sha, "mean": "3.56"},
                  "prediction_decision": "RETAIN_PARENT", "outcomes": outcomes}
        value = level1.bridge_level_memory(result, parent_sha, 7)
        self.assertEqual(value["facts"][0]["children_harming_parent"], 3)
        self.assertEqual(value["facts"][0]["children_tying_parent"], 13)
        self.assertEqual(value["prior_scores"], [])
        encoded = json.dumps(value, sort_keys=True)
        self.assertNotIn("3.56", encoded)
        self.assertNotIn("candidate_value", encoded)
        self.assertNotIn("target_id", encoded)

    def test_bridge_memory_rejects_any_positive_predecessor(self):
        parent_sha = "b" * 64
        outcomes = [{"child_id": f"legacy-{i:02d}",
                     "mechanism_family": f"family-{i:02d}",
                     "delta_mean": "0.02" if i == 0 else "0"}
                    for i in range(16)]
        result = {"schema": "earnings_continuous_transfer_result_v2",
                  "status": "COMPLETE", "children_evaluated": 16,
                  "parent": {"sha256": parent_sha},
                  "prediction_decision": "RETAIN_PARENT", "outcomes": outcomes}
        with self.assertRaisesRegex(ValueError, "no-gain predecessor"):
            level1.bridge_level_memory(result, parent_sha, 7)

    def packet(self):
        return {
            "schema": "earnings_point_in_time_level1_input_v1",
            "starting_point": "reward-free parent",
            "score_visible": False,
            "memory": {"facts": [], "hypotheses": [], "mechanisms": [], "prior_scores": []},
            "tree_policy": {"children_per_level": 16, "retain_global": 3,
                            "compatible_combinations": True, "sibling_memory_isolated": True},
            "companies": [{"cik": "CIK0000000001", "company_name": "Example",
                           "cutoff": "2026-01-01", "questions_md": "# Questions",
                           "parent_predictions": [{"target_id": "T001", "predicted_value": "1"}]}],
        }

    def children(self, start=0, count=4):
        return {
            "schema": "earnings_point_in_time_level1_children_v1",
            "children": [{"child_id": f"pit-l1-child-{i:02d}",
                          "hypothesis": f"hypothesis {i}",
                          "mechanism_family": f"family-{i}",
                          "target_selection_rule": f"fixed rule {i}",
                          "evidence_needed": f"public filing history {i}",
                          "forecast_update_rule": f"deterministic update {i}",
                          "expected_failure_mode": "no stable history"}
                         for i in range(start, start + count)]}

    def response(self, value):
        return {"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(value)}]}]}

    def test_request_contains_no_score_or_later_trajectory(self):
        request = level1.request(self.packet(), {"api_model": level1.MODEL, "effort": "max"},
                                 axis="test_axis", child_ids=level1.BATCHES[0][1])
        encoded = json.dumps(request)
        self.assertNotIn("target_scores", encoded)
        self.assertNotIn("points_awarded", encoded)
        self.assertNotIn("advisor352", encoded)
        self.assertEqual(request["tool_choice"], "none")
        self.assertEqual(request["reasoning"], {"effort": "high"})

    def test_exact_sixteen_distinct_children_required(self):
        value = level1.parse_response(self.response(self.children()), level1.BATCHES[0][1])
        self.assertEqual(len(value["children"]), 4)
        bad = self.children()
        bad["children"][1]["target_selection_rule"] = bad["children"][0]["target_selection_rule"]
        bad["children"][1]["evidence_needed"] = bad["children"][0]["evidence_needed"]
        bad["children"][1]["forecast_update_rule"] = bad["children"][0]["forecast_update_rule"]
        with self.assertRaises(ValueError):
            level1.parse_response(self.response(bad), level1.BATCHES[0][1])

    def test_family_label_may_repeat_when_recipes_are_distinct(self):
        value = self.children()
        for row in value["children"]:
            row["mechanism_family"] = "shared-axis"
        parsed = level1.parse_response(self.response(value), level1.BATCHES[0][1])
        self.assertEqual(len(parsed["children"]), 4)

    def test_complete_level_allows_shared_family_labels_but_not_duplicate_recipes(self):
        children = []
        for index in range(16):
            children.append({
                "child_id": f"pit-l2-child-{index:02d}",
                "mechanism_family": f"axis-{index // 4}",
                "target_selection_rule": f"fixed rule {index}",
                "evidence_needed": f"public filing history {index}",
                "forecast_update_rule": f"deterministic update {index}",
            })
        level1.validate_level_children(children, 2)
        children[-1]["target_selection_rule"] = children[0]["target_selection_rule"]
        children[-1]["evidence_needed"] = children[0]["evidence_needed"]
        children[-1]["forecast_update_rule"] = children[0]["forecast_update_rule"]
        with self.assertRaises(ValueError):
            level1.validate_level_children(children, 2)

    def test_later_level_schema_and_ids_are_distinct(self):
        ids = tuple(f"pit-l2-child-{i:02d}" for i in range(4))
        packet = self.packet()
        packet["schema"] = "earnings_point_in_time_level2_input_v1"
        packet["memory"]["facts"] = [{"aggregate_lesson": "lower evidence burden"}]
        request = level1.request(packet, {"api_model": level1.MODEL, "effort": "max"},
                                 axis="one_or_two_filing_rollforwards",
                                 child_ids=ids, level=2)
        self.assertEqual(request["text"]["format"]["name"],
                         "earnings_point_in_time_level2_children_v1")
        value = {"schema": "earnings_point_in_time_level2_children_v1",
                 "children": [{**row, "child_id": ids[index]}
                              for index, row in enumerate(self.children()["children"])]}
        parsed = level1.parse_response(self.response(value), ids, level=2)
        self.assertEqual([row["child_id"] for row in parsed["children"]], list(ids))

    def test_target_family_profile_is_complete_and_distinct(self):
        axes = level1.BATCH_PROFILES["target_family"]
        self.assertEqual(len(axes), 4)
        self.assertEqual(len(set(axes)), 4)
        self.assertTrue(any("amounts" in axis for axis in axes))
        self.assertTrue(any("percentages" in axis for axis in axes))
        self.assertTrue(any("per_share" in axis for axis in axes))
        self.assertTrue(any("cash_flow" in axis for axis in axes))

    def test_public_filing_inventory_is_bounded_metadata_only(self):
        allowed = [
            {"path": "questions.md", "bytes": 99},
            {"path": "filings/10-Q_2025-11-05_0000000001-25-000001.md", "bytes": 1000},
            {"path": "filings/8-K_2025-12-10_0000000001-25-000002.md", "bytes": 2000},
            {"path": "filings/4_2025-12-11_0000000001-25-000003.md", "bytes": 3000},
        ]
        value = level1.public_filing_inventory(allowed, limit=1)
        self.assertEqual(value["recent_financial_reports"], [{
            "form": "8-K", "filing_date": "2025-12-10",
            "path": "filings/8-K_2025-12-10_0000000001-25-000002.md", "bytes": 2000,
        }])
        self.assertEqual(value["form_counts"], [
            {"form": "10-Q", "count": 1}, {"form": "4", "count": 1},
            {"form": "8-K", "count": 1},
        ])
        self.assertFalse(value["contents_included"])

    def test_public_filing_inventory_rejects_non_filing_paths(self):
        with self.assertRaisesRegex(ValueError, "Unexpected public-file path"):
            level1.public_filing_inventory([
                {"path": "private/heldout.json", "bytes": 10},
            ])

    def test_missing_or_extra_child_is_rejected(self):
        for value in (self.children()["children"][:-1], self.children()["children"] + [self.children()["children"][0]]):
            with self.subTest(count=len(value)), self.assertRaises(ValueError):
                level1.parse_response(self.response({
                    "schema": "earnings_point_in_time_level1_children_v1", "children": value}),
                    level1.BATCHES[0][1])

    def test_resume_ignores_incomplete_batch_and_uses_completed_batch(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            incomplete = root / "incomplete"
            complete = root / "complete"
            incomplete.mkdir()
            complete.mkdir()
            for source in (incomplete, complete):
                (source / "batch-01-request.json").write_text("{}")
            (incomplete / "01-response.json").write_text(json.dumps({"status": "incomplete"}))
            (complete / "01-response.json").write_text(json.dumps(self.response(self.children())))
            source, value = level1.reusable_batch(
                [incomplete, complete], 1, level1.BATCHES[0][1], 1)
            self.assertEqual(source, complete)
            self.assertEqual(len(value["children"]), 4)

    def test_current_history_excludes_reserved_amount_for_settled_rows(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "ledger.sqlite3"
            import sqlite3
            with sqlite3.connect(path) as db:
                db.execute("create table config(id integer, cap integer, model_cap integer, blocked integer)")
                db.execute("insert into config values(1,100,100,0)")
                db.execute("create table requests(id text,model text,reserved integer,charged integer,status text)")
                db.execute("insert into requests values('a','m',100,7,'settled')")
            value = level1.current_history(path)
            self.assertEqual(value["charged_nano_usd"], 7)
            self.assertEqual(value["request_count"], 1)


if __name__ == "__main__":
    unittest.main()
