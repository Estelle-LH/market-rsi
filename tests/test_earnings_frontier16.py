from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_frontier16 as frontier


def binding(name, char="a"):
    return {"path": "round18/" + name + ".json", "sha256": char * 64}


def plan_fixture():
    root = {"node_id": "root-324", "generation": 0, "candidate": binding("candidate-root", "1"),
            "branch_memory": binding("memory-root", "2"), "mechanism_family": "root"}
    shared = binding("shared-memory-level1", "3")
    children = []
    components = ["research_policy", "memory_policy", "tool_interface", "evidence_selection"]
    for index in range(16):
        component = components[index % len(components)]
        children.append({
            "node_id": f"level1-child-{index:02d}", "parent_ids": ["root-324"],
            "hypothesis": f"Distinct observable hypothesis {index}",
            "mechanism_family": component,
            "support_observation": f"Support observation {index}",
            "refute_observation": f"Refute observation {index}",
            "exit_criterion": f"Exit criterion {index}",
            "mutations": [{"parent_id": "root-324", "component": component,
                           "field": f"field_{index}", "value_sha256": f"{index + 16:064x}"}],
            "memory_inputs": {"shared": shared, "parents": [
                {"node_id": "root-324", "branch_memory": root["branch_memory"]}]},
            "combination_policy": None, "estimated_cost_nano_usd": 11_000_000_000,
        })
    return {
        "schema": frontier.PLAN_SCHEMA, "experiment_id": "round18-16x3", "generation": 1,
        "root_id": "root-324", "source_commit": "4" * 40, "shared_memory": shared,
        "retained_parents": [root], "retention_shortfall": 0,
        "retention_shortfall_reason": None, "children": children,
        "prediction_reference": {"node_id": "root-324", "score": 3.24,
                                 "evidence": [binding("root-score", "4")]},
        "selection_rule": deepcopy(frontier.SELECTION_RULE),
        "budget": {"available_nano_usd": 200_000_000_000,
                   "estimated_level_cost_nano_usd": 176_000_000_000,
                   "launch_ready": True, "shortfall_nano_usd": 0},
    }


def outcomes_fixture(plan):
    rows = []
    for index, child in enumerate(plan["children"]):
        rows.append({"node_id": child["node_id"], "parent_ids": child["parent_ids"],
                     "mechanism_family": child["mechanism_family"], "status": "FULL_EVALUATION",
                     "score": 3.0 + index / 100, "evaluation_scope": "discovery",
                     "evidence": [binding(f"result-{index}", "5")],
                     "closure": binding(f"closure-{index}", "6"),
                     "branch_memory_delta": binding(f"delta-{index}", "7"),
                     "cost_nano_usd": 10_000_000_000})
    return {"schema": frontier.OUTCOMES_SCHEMA, "experiment_id": plan["experiment_id"],
            "generation": plan["generation"], "plan_sha256": frontier.digest(plan), "outcomes": rows}


def selection_fixture(plan, outcomes):
    selected, champion = frontier.expected_selection(plan, outcomes)
    return {"schema": frontier.SELECTION_SCHEMA, "experiment_id": plan["experiment_id"],
            "generation": plan["generation"], "plan_sha256": frontier.digest(plan),
            "outcomes_sha256": frontier.digest(outcomes), "decision_scope": "discovery",
            "selection_rule": deepcopy(frontier.SELECTION_RULE), "selected_node_ids": selected,
            "prediction_champion_id": champion,
            "qualification": [{"node_id": row["node_id"], "eligible": True,
                "prediction_quality": "Completed bounded Discovery score",
                "research_capability": "A distinct hypothesis was genuinely evaluated",
                "candidate_h_capability": "Candidate H effect is stated separately",
                "execution_harness_capability": "No outer-harness gain inferred from score",
                "evidence": row["evidence"]} for row in outcomes["outcomes"]]}


def canonical_selection_fixture(plan, outcomes):
    champion, challengers, archived = frontier.expected_canonical_selection(plan, outcomes)
    return {"schema": frontier.CANONICAL_SELECTION_SCHEMA,
            "experiment_id": plan["experiment_id"], "generation": plan["generation"],
            "plan_sha256": frontier.digest(plan),
            "outcomes_sha256": frontier.digest(outcomes), "decision_scope": "discovery",
            "selection_rule": deepcopy(frontier.CANONICAL_SELECTION_RULE),
            "active_prediction_champion_id": champion,
            "temporary_research_challenger_ids": challengers,
            "archived_child_ids": archived,
            "qualification": [{"node_id": row["node_id"], "eligible": True,
                "prediction_quality": "Completed bounded Discovery score",
                "research_capability": "A distinct hypothesis was genuinely evaluated",
                "candidate_h_capability": "Candidate H effect is stated separately",
                "execution_harness_capability": "No outer-harness gain inferred from score",
                "evidence": row["evidence"]} for row in outcomes["outcomes"]]}


class Frontier16Tests(unittest.TestCase):
    def setUp(self):
        self.plan = plan_fixture()

    def resize_plan(self, plan, count):
        plan["children"] = plan["children"][:count]
        required = sum(child["estimated_cost_nano_usd"] for child in plan["children"])
        available = plan["budget"]["available_nano_usd"]
        plan["budget"].update(
            estimated_level_cost_nano_usd=required,
            launch_ready=required <= available,
            shortfall_nano_usd=max(0, required - available),
        )
        return plan

    def test_zero_to_sixteen_admitted_children_and_exact_budget(self):
        self.assertIs(frontier.validate_plan(self.plan), self.plan)
        for count in (0, 1, 3, 15, 16):
            plan = self.resize_plan(deepcopy(self.plan), count)
            with self.subTest(count=count):
                self.assertIs(frontier.validate_plan(plan), plan)
        bad = deepcopy(self.plan)
        extra = deepcopy(bad["children"][-1])
        extra.update(node_id="level1-child-16", hypothesis="Distinct observable hypothesis 16")
        extra["mutations"][0].update(field="field_16", value_sha256=f"{32:064x}")
        bad["children"].append(extra)
        with self.assertRaisesRegex(ValueError, "Zero to sixteen"):
            frontier.validate_plan(bad)

    def test_children_are_distinct(self):
        for field in ("node_id", "hypothesis"):
            bad = deepcopy(self.plan)
            bad["children"][1][field] = bad["children"][0][field]
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "distinct"):
                frontier.validate_plan(bad)
        bad = deepcopy(self.plan)
        bad["children"][1]["mutations"] = deepcopy(bad["children"][0]["mutations"])
        with self.assertRaisesRegex(ValueError, "Duplicate mutation"):
            frontier.validate_plan(bad)

    def test_all_siblings_bind_same_shared_memory(self):
        bad = deepcopy(self.plan)
        bad["children"][4]["memory_inputs"]["shared"] = binding("other-memory", "8")
        with self.assertRaisesRegex(ValueError, "exact shared"):
            frontier.validate_plan(bad)

    def test_child_cannot_read_undeclared_parent_memory(self):
        bad = deepcopy(self.plan)
        bad["children"][0]["memory_inputs"]["parents"].append(
            {"node_id": "sibling", "branch_memory": binding("sibling", "9")})
        with self.assertRaisesRegex(ValueError, "declared parents"):
            frontier.validate_plan(bad)

    def test_multi_parent_combination_requires_distinct_fields_and_ablation(self):
        plan = deepcopy(self.plan)
        plan["generation"] = 2
        parents = []
        for index in range(3):
            parents.append({"node_id": f"p{index}", "generation": 1,
                            "candidate": binding(f"candidate-p{index}", str(index + 1)),
                            "branch_memory": binding(f"memory-p{index}", str(index + 4)),
                            "mechanism_family": f"family-{index}"})
        plan["retained_parents"] = parents
        child = plan["children"][0]
        child["parent_ids"] = ["p0", "p1"]
        child["mutations"] = [
            {"parent_id": "p0", "component": "research_policy", "field": "instructions", "value_sha256": "8" * 64},
            {"parent_id": "p1", "component": "tool_interface", "field": "read_limit", "value_sha256": "9" * 64},
        ]
        child["memory_inputs"]["parents"] = [
            {"node_id": parent["node_id"], "branch_memory": parent["branch_memory"]} for parent in parents[:2]]
        child["combination_policy"] = {"schema": frontier.MERGE_SCHEMA,
                                       "conflict_fields": [], "ablation_required": True}
        for other in plan["children"][1:]:
            other["parent_ids"] = ["p0"]
            other["mutations"][0]["parent_id"] = "p0"
            other["memory_inputs"]["parents"] = [
                {"node_id": "p0", "branch_memory": parents[0]["branch_memory"]}]
        self.assertIs(frontier.validate_plan(plan), plan)
        bad = deepcopy(plan)
        bad["children"][0]["combination_policy"]["ablation_required"] = False
        with self.assertRaisesRegex(ValueError, "ablation"):
            frontier.validate_plan(bad)
        bad = deepcopy(plan)
        bad["children"][0]["mutations"][1]["component"] = "research_policy"
        bad["children"][0]["mutations"][1]["field"] = "instructions"
        with self.assertRaisesRegex(ValueError, "distinct fields"):
            frontier.validate_plan(bad)

    def test_later_generation_requires_top_three_or_explicit_shortfall(self):
        bad = deepcopy(self.plan)
        bad["generation"] = 2
        with self.assertRaisesRegex(ValueError, "top three"):
            frontier.validate_plan(bad)

    def test_exact_budget_controls_launch_ready(self):
        bad = deepcopy(self.plan)
        bad["budget"]["available_nano_usd"] = 100_000_000_000
        with self.assertRaisesRegex(ValueError, "Budget readiness"):
            frontier.validate_plan(bad)
        bad["budget"].update(launch_ready=False, shortfall_nano_usd=76_000_000_000)
        self.assertIs(frontier.validate_plan(bad), bad)

    def test_every_declared_child_needs_terminal_outcome(self):
        outcomes = outcomes_fixture(self.plan)
        self.assertIs(frontier.validate_outcomes(self.plan, outcomes), outcomes)
        outcomes["outcomes"].pop()
        with self.assertRaisesRegex(ValueError, "Every declared child"):
            frontier.validate_outcomes(self.plan, outcomes)

    def test_zero_child_level_converges_to_existing_champion(self):
        plan = self.resize_plan(deepcopy(self.plan), 0)
        outcomes = outcomes_fixture(plan)
        self.assertIs(frontier.validate_outcomes(plan, outcomes), outcomes)
        selected, champion = frontier.expected_selection(plan, outcomes)
        self.assertEqual(selected, [])
        self.assertEqual(champion, "root-324")
        selection = selection_fixture(plan, outcomes)
        self.assertIs(frontier.validate_selection(plan, outcomes, selection), selection)

    def test_failure_cannot_fabricate_score_or_memory(self):
        outcomes = outcomes_fixture(self.plan)
        row = outcomes["outcomes"][0]
        row.update(status="TERMINAL_INELIGIBLE", score=None, evaluation_scope="none",
                   branch_memory_delta=None)
        self.assertIs(frontier.validate_outcomes(self.plan, outcomes), outcomes)
        for field, value in (("score", 3.2), ("evaluation_scope", "discovery"),
                             ("branch_memory_delta", binding("fake-delta", "8"))):
            bad = deepcopy(outcomes)
            bad["outcomes"][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "cannot fabricate"):
                frontier.validate_outcomes(self.plan, bad)

    def test_top_three_uses_score_then_mechanism_diversity(self):
        outcomes = outcomes_fixture(self.plan)
        outcomes["outcomes"][15]["score"] = 4.0
        outcomes["outcomes"][14]["score"] = 3.9
        outcomes["outcomes"][13]["score"] = 3.8
        # 15 and 11 are evidence_selection; the next seat must prefer a new family.
        selected, champion = frontier.expected_selection(self.plan, outcomes)
        self.assertEqual(selected[0], "level1-child-15")
        self.assertEqual(len(selected), 3)
        self.assertEqual(len({next(row["mechanism_family"] for row in outcomes["outcomes"]
                                  if row["node_id"] == node) for node in selected}), 3)
        self.assertEqual(champion, "level1-child-15")

    def test_prediction_reference_survives_non_improving_children(self):
        outcomes = outcomes_fixture(self.plan)
        selected, champion = frontier.expected_selection(self.plan, outcomes)
        self.assertEqual(len(selected), 3)
        self.assertEqual(champion, "root-324")

    def test_canonical_rule_keeps_one_champion_and_zero_losing_challengers(self):
        plan = deepcopy(self.plan)
        plan["selection_rule"] = deepcopy(frontier.CANONICAL_SELECTION_RULE)
        outcomes = outcomes_fixture(plan)
        champion, challengers, archived = frontier.expected_canonical_selection(plan, outcomes)
        self.assertEqual(champion, "root-324")
        self.assertEqual(challengers, [])
        self.assertEqual(archived, [row["node_id"] for row in outcomes["outcomes"]])
        selection = canonical_selection_fixture(plan, outcomes)
        self.assertIs(frontier.validate_selection(plan, outcomes, selection), selection)

    def test_canonical_rule_promotes_strict_winner_and_bounds_diverse_challengers(self):
        plan = deepcopy(self.plan)
        plan["selection_rule"] = deepcopy(frontier.CANONICAL_SELECTION_RULE)
        outcomes = outcomes_fixture(plan)
        outcomes["outcomes"][15]["score"] = 3.50  # evidence_selection champion
        outcomes["outcomes"][14]["score"] = 3.40  # tool_interface challenger
        outcomes["outcomes"][13]["score"] = 3.30  # memory_policy challenger
        outcomes["outcomes"][12]["score"] = 3.29  # research_policy archived by cap
        outcomes["outcomes"][11]["score"] = 3.45  # duplicate champion family, archived
        champion, challengers, archived = frontier.expected_canonical_selection(plan, outcomes)
        self.assertEqual(champion, "level1-child-15")
        self.assertEqual(challengers, ["level1-child-14", "level1-child-13"])
        self.assertIn("level1-child-11", archived)
        self.assertIn("level1-child-12", archived)
        selection = canonical_selection_fixture(plan, outcomes)
        self.assertIs(frontier.validate_selection(plan, outcomes, selection), selection)
        bad = deepcopy(selection)
        bad["temporary_research_challenger_ids"].reverse()
        with self.assertRaisesRegex(ValueError, "bounded diversity"):
            frontier.validate_selection(plan, outcomes, bad)

    def test_canonical_later_generation_requires_champion_first(self):
        plan = deepcopy(self.plan)
        plan["selection_rule"] = deepcopy(frontier.CANONICAL_SELECTION_RULE)
        plan["generation"] = 2
        champion = {"node_id": "root-324", "generation": 1,
                    "candidate": binding("candidate-root", "1"),
                    "branch_memory": binding("memory-root", "2"),
                    "mechanism_family": "root"}
        challenger = {"node_id": "challenger", "generation": 1,
                      "candidate": binding("candidate-challenger", "8"),
                      "branch_memory": binding("memory-challenger", "9"),
                      "mechanism_family": "evidence_selection"}
        plan["retained_parents"] = [champion, challenger]
        plan["retention_shortfall"] = 1
        plan["retention_shortfall_reason"] = "Only one temporary challenger remains unresolved"
        for child in plan["children"]:
            child["memory_inputs"]["parents"] = [
                {"node_id": "root-324", "branch_memory": champion["branch_memory"]}]
        self.assertIs(frontier.validate_plan(plan), plan)
        bad = deepcopy(plan)
        bad["retained_parents"] = [challenger, champion]
        with self.assertRaisesRegex(ValueError, "active champion as first parent"):
            frontier.validate_plan(bad)

    def test_selection_requires_four_separate_capability_fields(self):
        outcomes = outcomes_fixture(self.plan)
        selection = selection_fixture(self.plan, outcomes)
        self.assertIs(frontier.validate_selection(self.plan, outcomes, selection), selection)
        selection["qualification"][0].pop("execution_harness_capability")
        with self.assertRaisesRegex(ValueError, "qualification fields"):
            frontier.validate_selection(self.plan, outcomes, selection)

    def test_selection_cannot_skip_higher_ranked_diverse_child(self):
        outcomes = outcomes_fixture(self.plan)
        selection = selection_fixture(self.plan, outcomes)
        selection["selected_node_ids"] = selection["selected_node_ids"][::-1]
        with self.assertRaisesRegex(ValueError, "score/diversity"):
            frontier.validate_selection(self.plan, outcomes, selection)


if __name__ == "__main__":
    unittest.main()
