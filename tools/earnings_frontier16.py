"""Prospective up-to-16-child / convergent frontier contract.

This module validates offline plans and completed Discovery outcomes. It does
not prepare runtimes, grant money, call a provider, or alter historical trees.
"""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import PurePosixPath
import re


PLAN_SCHEMA = "earnings_frontier16_plan_v1"
OUTCOMES_SCHEMA = "earnings_frontier16_outcomes_v1"
SELECTION_SCHEMA = "earnings_frontier16_selection_v1"
CANONICAL_SELECTION_SCHEMA = "earnings_frontier16_selection_v2"
MERGE_SCHEMA = "compatible_field_merge_v1"
LEGACY_SELECTION_RULE = {
    "schema": "score_diversity_v1",
    "width": 3,
    "primary": "score_desc",
    "diversity_field": "mechanism_family",
    "prediction_champion_separate": True,
}
SELECTION_RULE = LEGACY_SELECTION_RULE
CANONICAL_SELECTION_RULE = {
    "schema": "canonical_champion_challengers_v2",
    "active_prediction_parents": 1,
    "max_temporary_challengers": 2,
    "primary": "score_desc",
    "diversity_field": "mechanism_family",
    "challenger_floor": "not_below_prediction_reference",
    "strict_champion_promotion": True,
}
DEFAULT_SELECTION_RULE = CANONICAL_SELECTION_RULE
MAX_CHILDREN = 16
COMPONENTS = {"research_policy", "memory_policy", "tool_interface", "evidence_selection"}
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def outcomes_basis(outcomes):
    """Return the non-circular outcome basis used by branch-memory deltas.

    A completed outcome points to its branch-memory delta by content hash.  The
    delta therefore cannot also bind the hash of that completed outcome without
    creating a hash cycle.  The basis preserves every outcome field but clears
    only the delta pointer, so the delta can bind the terminal observations that
    caused it while the completed outcome can still bind the actual delta file.
    """
    basis = deepcopy(outcomes)
    for row in basis.get("outcomes", []):
        if isinstance(row, dict):
            row["branch_memory_delta"] = None
    return basis


def outcomes_basis_digest(outcomes):
    return digest(outcomes_basis(outcomes))


def _text(value, label, limit=2000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"Bounded nonblank {label} required")


def _identifier(value, label):
    if not isinstance(value, str) or IDENTIFIER.fullmatch(value) is None:
        raise ValueError(f"Bounded {label} required")


def _binding(value, label):
    if not isinstance(value, dict) or set(value) != {"path", "sha256"}:
        raise ValueError(f"Exact {label} binding required")
    path = value["path"]
    if (not isinstance(path, str) or not path or PurePosixPath(path).is_absolute()
            or ".." in PurePosixPath(path).parts or path == "."):
        raise ValueError(f"Relative {label} path required")
    if not isinstance(value["sha256"], str) or SHA256.fullmatch(value["sha256"]) is None:
        raise ValueError(f"Lowercase {label} SHA-256 required")


def _evidence(values, label, *, required=True):
    if not isinstance(values, list) or (required and not values):
        raise ValueError(f"{label} evidence list required")
    for index, value in enumerate(values):
        _binding(value, f"{label}[{index}]")


def _parent(value):
    fields = {"node_id", "generation", "candidate", "branch_memory", "mechanism_family"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("Exact retained-parent fields required")
    _identifier(value["node_id"], "parent node ID")
    if type(value["generation"]) is not int or value["generation"] < 0:
        raise ValueError("Nonnegative parent generation required")
    _binding(value["candidate"], "parent candidate")
    _binding(value["branch_memory"], "parent branch memory")
    _text(value["mechanism_family"], "parent mechanism family", 200)


def _mutation(value, parents):
    fields = {"parent_id", "component", "field", "value_sha256"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("Exact mutation-component fields required")
    if value["parent_id"] not in parents or value["component"] not in COMPONENTS:
        raise ValueError("Mutation must bind one declared parent and component")
    _text(value["field"], "mutation field", 200)
    if not isinstance(value["value_sha256"], str) or SHA256.fullmatch(value["value_sha256"]) is None:
        raise ValueError("Mutation value hash required")


def _child(value, parents, shared_memory):
    fields = {"node_id", "parent_ids", "hypothesis", "mechanism_family",
              "support_observation", "refute_observation", "exit_criterion",
              "mutations", "memory_inputs", "combination_policy",
              "estimated_cost_nano_usd"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("Exact frontier-child fields required")
    _identifier(value["node_id"], "child node ID")
    parent_ids = value["parent_ids"]
    if (not isinstance(parent_ids, list) or not 1 <= len(parent_ids) <= 3
            or len(parent_ids) != len(set(parent_ids)) or not set(parent_ids) <= set(parents)):
        raise ValueError("Each child requires one to three distinct retained parents")
    for label in ("hypothesis", "mechanism_family", "support_observation",
                  "refute_observation", "exit_criterion"):
        _text(value[label], label)
    mutations = value["mutations"]
    if not isinstance(mutations, list) or len(mutations) != len(parent_ids):
        raise ValueError("Exactly one attributable mutation per child parent required")
    for mutation in mutations:
        _mutation(mutation, parents)
    if ({mutation["parent_id"] for mutation in mutations} != set(parent_ids)
            or len({(mutation["component"], mutation["field"]) for mutation in mutations}) != len(mutations)):
        raise ValueError("Combination mutations require every parent and distinct fields")
    memory = value["memory_inputs"]
    if not isinstance(memory, dict) or set(memory) != {"shared", "parents"} or memory["shared"] != shared_memory:
        raise ValueError("Every sibling must bind the exact shared level memory")
    rows = memory["parents"]
    if (not isinstance(rows, list) or {row.get("node_id") for row in rows} != set(parent_ids)
            or any(not isinstance(row, dict) or set(row) != {"node_id", "branch_memory"}
                   or row["branch_memory"] != parents[row["node_id"]]["branch_memory"] for row in rows)):
        raise ValueError("Child memory must bind only its declared parents")
    combination = value["combination_policy"]
    if len(parent_ids) == 1:
        if combination is not None:
            raise ValueError("Single-parent mutation cannot claim combination policy")
    elif (not isinstance(combination, dict)
            or set(combination) != {"schema", "conflict_fields", "ablation_required"}
            or combination["schema"] != MERGE_SCHEMA or combination["conflict_fields"] != []
            or combination["ablation_required"] is not True):
        raise ValueError("Multi-parent child requires conflict-free merge and ablation")
    if type(value["estimated_cost_nano_usd"]) is not int or value["estimated_cost_nano_usd"] <= 0:
        raise ValueError("Positive child cost estimate required")


def validate_plan(plan):
    fields = {"schema", "experiment_id", "generation", "root_id", "source_commit",
              "shared_memory", "retained_parents", "retention_shortfall",
              "retention_shortfall_reason", "children", "prediction_reference",
              "selection_rule", "budget"}
    if not isinstance(plan, dict) or set(plan) != fields or plan["schema"] != PLAN_SCHEMA:
        raise ValueError("Exact frontier16 plan required")
    _identifier(plan["experiment_id"], "experiment ID")
    _identifier(plan["root_id"], "root ID")
    if type(plan["generation"]) is not int or plan["generation"] < 1:
        raise ValueError("Positive generation required")
    if not isinstance(plan["source_commit"], str) or COMMIT.fullmatch(plan["source_commit"]) is None:
        raise ValueError("Exact Source commit required")
    _binding(plan["shared_memory"], "shared memory")
    retained = plan["retained_parents"]
    if not isinstance(retained, list) or not retained:
        raise ValueError("Retained parents required")
    for parent in retained:
        _parent(parent)
    parents = {parent["node_id"]: parent for parent in retained}
    if len(parents) != len(retained):
        raise ValueError("Distinct retained parents required")
    if plan["generation"] == 1:
        if (len(retained) != 1 or retained[0]["node_id"] != plan["root_id"]
                or retained[0]["generation"] != 0 or plan["retention_shortfall"] != 0
                or plan["retention_shortfall_reason"] is not None):
            raise ValueError("Generation one must branch only the exact root")
    else:
        shortfall = 3 - len(retained)
        if (not 1 <= len(retained) <= 3 or any(parent["generation"] != plan["generation"] - 1 for parent in retained)
                or plan["retention_shortfall"] != shortfall
                or (shortfall == 0) != (plan["retention_shortfall_reason"] is None)):
            raise ValueError("Later generation requires top three or explicit genuine shortfall")
        if shortfall:
            _text(plan["retention_shortfall_reason"], "retention shortfall reason")
    children = plan["children"]
    if not isinstance(children, list) or len(children) > MAX_CHILDREN:
        raise ValueError("Zero to sixteen admitted children required per level")
    for child in children:
        _child(child, parents, plan["shared_memory"])
    if len({child["node_id"] for child in children}) != len(children):
        raise ValueError("distinct child IDs required")
    if len({child["hypothesis"] for child in children}) != len(children):
        raise ValueError("distinct child hypotheses required")
    signatures = [tuple(sorted((mutation["component"], mutation["field"], mutation["value_sha256"])
                               for mutation in child["mutations"])) for child in children]
    if len(set(signatures)) != len(children):
        raise ValueError("Duplicate mutation recipes are not distinct children")
    reference = plan["prediction_reference"]
    if not isinstance(reference, dict) or set(reference) != {"node_id", "score", "evidence"}:
        raise ValueError("Exact protected prediction reference required")
    _identifier(reference["node_id"], "prediction reference ID")
    if type(reference["score"]) not in (int, float) or type(reference["score"]) is bool or not 0 <= reference["score"] <= 5:
        raise ValueError("Prediction reference score must be in [0,5]")
    _evidence(reference["evidence"], "prediction reference")
    if plan["selection_rule"] not in (LEGACY_SELECTION_RULE, CANONICAL_SELECTION_RULE):
        raise ValueError("Supported frozen frontier selection rule required")
    if plan["selection_rule"] == CANONICAL_SELECTION_RULE:
        if retained[0]["node_id"] != reference["node_id"]:
            raise ValueError("Canonical frontier requires the active champion as first parent")
    budget = plan["budget"]
    if (not isinstance(budget, dict)
            or set(budget) != {"available_nano_usd", "estimated_level_cost_nano_usd", "launch_ready", "shortfall_nano_usd"}
            or any(type(budget[key]) is not int or budget[key] < 0 for key in ("available_nano_usd", "estimated_level_cost_nano_usd", "shortfall_nano_usd"))
            or type(budget["launch_ready"]) is not bool):
        raise ValueError("Exact nonnegative frontier budget declaration required")
    required = sum(child["estimated_cost_nano_usd"] for child in children)
    shortfall = max(0, required - budget["available_nano_usd"])
    if (budget["estimated_level_cost_nano_usd"] != required
            or budget["shortfall_nano_usd"] != shortfall
            or budget["launch_ready"] is not (shortfall == 0)):
        raise ValueError("Budget readiness must equal the exact admitted-child estimate")
    return plan


def validate_outcomes(plan, outcomes):
    validate_plan(plan)
    fields = {"schema", "experiment_id", "generation", "plan_sha256", "outcomes"}
    if (not isinstance(outcomes, dict) or set(outcomes) != fields
            or outcomes["schema"] != OUTCOMES_SCHEMA
            or outcomes["experiment_id"] != plan["experiment_id"]
            or outcomes["generation"] != plan["generation"]
            or outcomes["plan_sha256"] != digest(plan)):
        raise ValueError("Outcomes must bind the exact frontier16 plan")
    rows = outcomes["outcomes"]
    planned = {child["node_id"]: child for child in plan["children"]}
    if (not isinstance(rows, list) or len(rows) != len(planned)
            or {row.get("node_id") for row in rows} != set(planned)):
        raise ValueError("Every declared child requires one terminal outcome")
    for row in rows:
        fields = {"node_id", "parent_ids", "mechanism_family", "status", "score",
                  "evaluation_scope", "evidence", "closure", "branch_memory_delta",
                  "cost_nano_usd"}
        child = planned[row["node_id"]]
        if (not isinstance(row, dict) or set(row) != fields or row["parent_ids"] != child["parent_ids"]
                or row["mechanism_family"] != child["mechanism_family"]):
            raise ValueError("Outcome must retain exact child lineage")
        if row["status"] not in {"FULL_EVALUATION", "TERMINAL_INELIGIBLE"}:
            raise ValueError("Every child must have a genuine terminal status")
        _evidence(row["evidence"], "outcome")
        _binding(row["closure"], "outcome closure")
        if type(row["cost_nano_usd"]) is not int or row["cost_nano_usd"] < 0:
            raise ValueError("Settled nonnegative outcome cost required")
        if row["status"] == "FULL_EVALUATION":
            if (type(row["score"]) not in (int, float) or type(row["score"]) is bool
                    or not 0 <= row["score"] <= 5 or row["evaluation_scope"] != "discovery"):
                raise ValueError("Full child requires a bounded Discovery score")
            _binding(row["branch_memory_delta"], "branch memory delta")
        elif row["score"] is not None or row["evaluation_scope"] != "none" or row["branch_memory_delta"] is not None:
            raise ValueError("Ineligible child cannot fabricate score or memory learning")
    return outcomes


def expected_selection(plan, outcomes):
    validate_outcomes(plan, outcomes)
    if plan["selection_rule"] != LEGACY_SELECTION_RULE:
        raise ValueError("Legacy top-three selection requires the v1 frontier rule")
    eligible = [row for row in outcomes["outcomes"] if row["status"] == "FULL_EVALUATION"]
    ranked = sorted(eligible, key=lambda row: (-row["score"], row["node_id"]))
    selected = []
    families = set()
    if ranked:
        selected.append(ranked[0])
        families.add(ranked[0]["mechanism_family"])
    for row in ranked[1:]:
        if len(selected) == 3:
            break
        if row["mechanism_family"] not in families:
            selected.append(row)
            families.add(row["mechanism_family"])
    for row in ranked:
        if len(selected) == 3:
            break
        if row not in selected:
            selected.append(row)
    reference = plan["prediction_reference"]
    champion = reference["node_id"]
    if ranked and ranked[0]["score"] > reference["score"]:
        champion = ranked[0]["node_id"]
    return [row["node_id"] for row in selected], champion


def expected_canonical_selection(plan, outcomes):
    """Return one active champion, zero-to-two challengers and the archive.

    Challengers are research hypotheses, not parallel production predictors.
    They must at least tie the incoming prediction reference and contribute a
    mechanism family not already represented by the active champion or another
    challenger.  Every remaining child is archived after its terminal lesson
    has been written to memory.
    """
    validate_outcomes(plan, outcomes)
    if plan["selection_rule"] != CANONICAL_SELECTION_RULE:
        raise ValueError("Canonical selection requires the v2 frontier rule")
    eligible = [row for row in outcomes["outcomes"] if row["status"] == "FULL_EVALUATION"]
    ranked = sorted(eligible, key=lambda row: (-row["score"], row["node_id"]))
    reference = plan["prediction_reference"]
    champion = reference["node_id"]
    champion_family = next(
        (parent["mechanism_family"] for parent in plan["retained_parents"]
         if parent["node_id"] == champion), None)
    if ranked and ranked[0]["score"] > reference["score"]:
        champion = ranked[0]["node_id"]
        champion_family = ranked[0]["mechanism_family"]
    families = {champion_family} if champion_family is not None else set()
    challengers = []
    for row in ranked:
        if row["node_id"] == champion or row["score"] < reference["score"]:
            continue
        if row["mechanism_family"] in families:
            continue
        challengers.append(row["node_id"])
        families.add(row["mechanism_family"])
        if len(challengers) == CANONICAL_SELECTION_RULE["max_temporary_challengers"]:
            break
    live = set(challengers)
    if champion != reference["node_id"]:
        live.add(champion)
    archived = [row["node_id"] for row in outcomes["outcomes"] if row["node_id"] not in live]
    return champion, challengers, archived


def _validate_qualifications(outcomes, qualifications):
    rows = {row["node_id"]: row for row in outcomes["outcomes"]}
    if (not isinstance(qualifications, list) or len(qualifications) != len(rows)
            or any(not isinstance(row, dict) for row in qualifications)
            or {row.get("node_id") for row in qualifications} != set(rows)):
        raise ValueError("One qualification is required for every child")
    for item in qualifications:
        fields = {"node_id", "eligible", "prediction_quality", "research_capability",
                  "candidate_h_capability", "execution_harness_capability", "evidence"}
        outcome = rows[item["node_id"]]
        if not isinstance(item, dict) or set(item) != fields or type(item["eligible"]) is not bool:
            raise ValueError("Exact qualification fields required")
        if item["eligible"] is not (outcome["status"] == "FULL_EVALUATION"):
            raise ValueError("Eligibility must equal genuine full evaluation")
        for label in ("prediction_quality", "research_capability", "candidate_h_capability",
                      "execution_harness_capability"):
            _text(item[label], label)
        _evidence(item["evidence"], "qualification")


def validate_selection(plan, outcomes, selection):
    validate_outcomes(plan, outcomes)
    if plan["selection_rule"] == CANONICAL_SELECTION_RULE:
        fields = {"schema", "experiment_id", "generation", "plan_sha256", "outcomes_sha256",
                  "decision_scope", "selection_rule", "active_prediction_champion_id",
                  "temporary_research_challenger_ids", "archived_child_ids", "qualification"}
        if (not isinstance(selection, dict) or set(selection) != fields
                or selection["schema"] != CANONICAL_SELECTION_SCHEMA
                or selection["experiment_id"] != plan["experiment_id"]
                or selection["generation"] != plan["generation"]
                or selection["plan_sha256"] != digest(plan)
                or selection["outcomes_sha256"] != digest(outcomes)
                or selection["decision_scope"] != "discovery"
                or selection["selection_rule"] != CANONICAL_SELECTION_RULE):
            raise ValueError("Canonical selection must bind the exact Discovery generation")
        _validate_qualifications(outcomes, selection["qualification"])
        champion, challengers, archived = expected_canonical_selection(plan, outcomes)
        if selection["active_prediction_champion_id"] != champion:
            raise ValueError("Active champion changes only on strict Discovery improvement")
        if selection["temporary_research_challenger_ids"] != challengers:
            raise ValueError("Temporary challengers must follow the bounded diversity rule")
        if selection["archived_child_ids"] != archived:
            raise ValueError("Every non-live child must be archived after terminal learning")
        return selection
    fields = {"schema", "experiment_id", "generation", "plan_sha256", "outcomes_sha256",
              "decision_scope", "selection_rule", "selected_node_ids",
              "prediction_champion_id", "qualification"}
    if (not isinstance(selection, dict) or set(selection) != fields
            or selection["schema"] != SELECTION_SCHEMA
            or selection["experiment_id"] != plan["experiment_id"]
            or selection["generation"] != plan["generation"]
            or selection["plan_sha256"] != digest(plan)
            or selection["outcomes_sha256"] != digest(outcomes)
            or selection["decision_scope"] != "discovery"
            or selection["selection_rule"] != LEGACY_SELECTION_RULE):
        raise ValueError("Selection must bind the exact Discovery generation")
    _validate_qualifications(outcomes, selection["qualification"])
    expected, champion = expected_selection(plan, outcomes)
    if selection["selected_node_ids"] != expected:
        raise ValueError("Selection must follow frozen score/diversity top-three rule")
    if selection["prediction_champion_id"] != champion:
        raise ValueError("Prediction champion changes only on strict Discovery improvement")
    return selection
