import json
from pathlib import Path
import tempfile
import unittest

import earnings_point_in_time_level1 as level1


class PointInTimeLevel1Tests(unittest.TestCase):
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
                          "target_selection_rule": "fixed rule",
                          "evidence_needed": "public filing history",
                          "forecast_update_rule": "deterministic update",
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

    def test_exact_sixteen_distinct_children_required(self):
        value = level1.parse_response(self.response(self.children()), level1.BATCHES[0][1])
        self.assertEqual(len(value["children"]), 4)
        bad = self.children()
        bad["children"][1]["mechanism_family"] = bad["children"][0]["mechanism_family"]
        with self.assertRaises(ValueError):
            level1.parse_response(self.response(bad), level1.BATCHES[0][1])

    def test_missing_or_extra_child_is_rejected(self):
        for value in (self.children()["children"][:-1], self.children()["children"] + [self.children()["children"][0]]):
            with self.subTest(count=len(value)), self.assertRaises(ValueError):
                level1.parse_response(self.response({
                    "schema": "earnings_point_in_time_level1_children_v1", "children": value}),
                    level1.BATCHES[0][1])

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
