from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_branch_memory as memory
import earnings_frontier16 as frontier
from test_earnings_frontier16 import binding, outcomes_fixture, plan_fixture, selection_fixture


def delta_fixture(plan, outcomes, node_id, index):
    row = next(row for row in outcomes["outcomes"] if row["node_id"] == node_id)
    return {"schema": memory.DELTA_SCHEMA, "experiment_id": plan["experiment_id"],
            "generation": plan["generation"], "plan_sha256": frontier.digest(plan),
            "outcomes_basis_sha256": frontier.outcomes_basis_digest(outcomes), "node_id": node_id,
            "parent_ids": row["parent_ids"], "base_shared_memory": plan["shared_memory"],
            "entries": [{"lesson_id": f"lesson-{index}", "topic": f"topic-{index}",
                         "kind": "reusable_research_lesson", "scope": "shared_next_level",
                         "summary": f"Observed reusable result {index}",
                         "decision_consequence": f"Use result {index} in a later proposal",
                         "evidence": row["evidence"]}],
            "output_branch_memory": binding(f"branch-memory-{index}", "8")}


class BranchMemoryTests(unittest.TestCase):
    def setUp(self):
        self.plan = plan_fixture()
        self.outcomes = outcomes_fixture(self.plan)
        self.selection = selection_fixture(self.plan, self.outcomes)
        self.selected = self.selection["selected_node_ids"]
        self.bindings = {}
        self.deltas = {}
        for index, node_id in enumerate(self.selected):
            row = next(row for row in self.outcomes["outcomes"] if row["node_id"] == node_id)
            self.bindings[node_id] = row["branch_memory_delta"]
            self.deltas[node_id] = delta_fixture(self.plan, self.outcomes, node_id, index)
        self.merge = {"schema": memory.MERGE_SCHEMA, "experiment_id": self.plan["experiment_id"],
            "generation": self.plan["generation"], "plan_sha256": frontier.digest(self.plan),
            "outcomes_sha256": frontier.digest(self.outcomes),
            "selection_sha256": frontier.digest(self.selection),
            "previous_shared_memory": self.plan["shared_memory"],
            "selected_deltas": [{"node_id": node_id, "binding": self.bindings[node_id]}
                                for node_id in self.selected],
            "accepted_shared_lessons": [{"node_id": node_id,
                "lesson_id": self.deltas[node_id]["entries"][0]["lesson_id"]} for node_id in self.selected],
            "retained_branch_memories": [{"node_id": node_id,
                "branch_memory": self.deltas[node_id]["output_branch_memory"]} for node_id in self.selected],
            "conflicts": [], "output_shared_memory": binding("shared-memory-level2", "9")}

    def test_valid_selected_delta_and_merge(self):
        for node_id in self.selected:
            self.assertIs(memory.validate_delta(self.plan, self.outcomes, self.bindings[node_id],
                                                self.deltas[node_id]), self.deltas[node_id])
        self.assertIs(memory.validate_merge(self.plan, self.outcomes, self.selection,
                                            self.bindings, self.deltas, self.merge), self.merge)

    def test_unselected_branch_cannot_enter_merge(self):
        node_id = self.outcomes["outcomes"][0]["node_id"]
        if node_id in self.selected:
            node_id = self.outcomes["outcomes"][1]["node_id"]
        bad_bindings = dict(self.bindings, **{node_id: next(row for row in self.outcomes["outcomes"]
                                                           if row["node_id"] == node_id)["branch_memory_delta"]})
        bad_deltas = dict(self.deltas, **{node_id: delta_fixture(self.plan, self.outcomes, node_id, 9)})
        with self.assertRaisesRegex(ValueError, "Only and all selected"):
            memory.validate_merge(self.plan, self.outcomes, self.selection,
                                  bad_bindings, bad_deltas, self.merge)

    def test_delta_must_bind_outcome_receipt(self):
        node_id = self.selected[0]
        with self.assertRaisesRegex(ValueError, "bound branch delta"):
            memory.validate_delta(self.plan, self.outcomes, binding("other", "a"), self.deltas[node_id])

    def test_candidate_specific_lesson_stays_branch_only(self):
        node_id = self.selected[0]
        bad = deepcopy(self.deltas[node_id])
        bad["entries"][0].update(kind="candidate_specific", scope="shared_next_level")
        with self.assertRaisesRegex(ValueError, "branch-only"):
            memory.validate_delta(self.plan, self.outcomes, self.bindings[node_id], bad)

    def test_branch_only_lesson_cannot_enter_shared_memory(self):
        node_id = self.selected[0]
        self.deltas[node_id]["entries"][0]["scope"] = "branch_only"
        with self.assertRaisesRegex(ValueError, "reusable lessons"):
            memory.validate_merge(self.plan, self.outcomes, self.selection,
                                  self.bindings, self.deltas, self.merge)

    def test_conflicting_shared_topic_requires_resolution(self):
        first, second = self.selected[:2]
        self.deltas[second]["entries"][0]["topic"] = self.deltas[first]["entries"][0]["topic"]
        with self.assertRaisesRegex(ValueError, "explicit conflict"):
            memory.validate_merge(self.plan, self.outcomes, self.selection,
                                  self.bindings, self.deltas, self.merge)
        topic = self.deltas[first]["entries"][0]["topic"]
        self.merge["conflicts"] = [{"topic": topic,
            "lesson_refs": [{"node_id": node_id,
                "lesson_id": self.deltas[node_id]["entries"][0]["lesson_id"]} for node_id in (first, second)],
            "resolution": "keep_separate", "resolution_evidence": []}]
        self.assertIs(memory.validate_merge(self.plan, self.outcomes, self.selection,
                                            self.bindings, self.deltas, self.merge), self.merge)

    def test_prefer_evidence_requires_resolution_evidence(self):
        first, second = self.selected[:2]
        self.deltas[second]["entries"][0]["topic"] = self.deltas[first]["entries"][0]["topic"]
        topic = self.deltas[first]["entries"][0]["topic"]
        self.merge["conflicts"] = [{"topic": topic,
            "lesson_refs": [{"node_id": node_id,
                "lesson_id": self.deltas[node_id]["entries"][0]["lesson_id"]} for node_id in (first, second)],
            "resolution": "prefer_evidence", "resolution_evidence": []}]
        with self.assertRaisesRegex(ValueError, "evidence list"):
            memory.validate_merge(self.plan, self.outcomes, self.selection,
                                  self.bindings, self.deltas, self.merge)

    def test_failed_child_cannot_publish_delta(self):
        node_id = self.selected[0]
        row = next(row for row in self.outcomes["outcomes"] if row["node_id"] == node_id)
        row.update(status="TERMINAL_INELIGIBLE", score=None, evaluation_scope="none", branch_memory_delta=None)
        self.deltas[node_id]["outcomes_basis_sha256"] = frontier.outcomes_basis_digest(self.outcomes)
        with self.assertRaisesRegex(ValueError, "full outcome"):
            memory.validate_delta(self.plan, self.outcomes, self.bindings[node_id], self.deltas[node_id])

    def test_delta_basis_avoids_content_hash_cycle(self):
        node_id = self.selected[0]
        before = frontier.outcomes_basis_digest(self.outcomes)
        changed = deepcopy(self.outcomes)
        row = next(row for row in changed["outcomes"] if row["node_id"] == node_id)
        row["branch_memory_delta"] = binding("actual-materialized-delta", "b")
        self.assertEqual(frontier.outcomes_basis_digest(changed), before)
        self.assertNotEqual(frontier.digest(changed), frontier.digest(self.outcomes))


if __name__ == "__main__":
    unittest.main()
