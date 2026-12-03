"""Materialize and verify one zero-cost synthetic frontier16 level.

This tool exercises artifact wiring only.  Its scores, evidence and lessons are
synthetic and cannot support a research or prediction claim.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path, PurePosixPath

import earnings_branch_memory as memory
import earnings_frontier16 as frontier


MANIFEST_SCHEMA = "earnings_frontier16_dryrun_manifest_v1"
SOURCE_COMMIT = "0" * 40


def _bytes(value):
    return frontier.canonical(value) + b"\n"


def _safe_path(root, relative):
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or relative in {"", "."}:
        raise ValueError("Dry-run paths must remain below the output directory")
    return Path(root).joinpath(*path.parts)


def _write_json(root, relative, value):
    path = _safe_path(root, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _bytes(value)
    path.write_bytes(data)
    return {"path": relative, "sha256": hashlib.sha256(data).hexdigest()}


def _verify_binding(root, binding):
    frontier._binding(binding, "materialized artifact")
    path = _safe_path(root, binding["path"])
    if not path.is_file():
        raise ValueError(f"Missing materialized artifact: {binding['path']}")
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != binding["sha256"]:
        raise ValueError(f"Materialized artifact hash differs: {binding['path']}")
    return path


def _load_json(root, binding):
    path = _verify_binding(root, binding)
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        raise ValueError(f"Invalid JSON artifact: {binding['path']}") from None


def _walk_bindings(value):
    if isinstance(value, dict):
        if set(value) == {"path", "sha256"}:
            yield value
        else:
            for nested in value.values():
                yield from _walk_bindings(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _walk_bindings(nested)


def _child(index, root_parent, shared):
    components = ["research_policy", "memory_policy", "tool_interface", "evidence_selection"]
    component = components[index % len(components)]
    return {
        "node_id": f"dry-child-{index:02d}",
        "parent_ids": [root_parent["node_id"]],
        "hypothesis": f"Synthetic wiring hypothesis {index:02d}",
        "mechanism_family": component,
        "support_observation": f"Synthetic support condition {index:02d}",
        "refute_observation": f"Synthetic refutation condition {index:02d}",
        "exit_criterion": f"Stop after synthetic terminal outcome {index:02d}",
        "mutations": [{
            "parent_id": root_parent["node_id"],
            "component": component,
            "field": f"synthetic_field_{index:02d}",
            "value_sha256": f"{index + 1:064x}",
        }],
        "memory_inputs": {
            "shared": shared,
            "parents": [{"node_id": root_parent["node_id"],
                         "branch_memory": root_parent["branch_memory"]}],
        },
        "combination_policy": None,
        "estimated_cost_nano_usd": 1_000_000,
    }


def materialize(output, *, source_commit=SOURCE_COMMIT):
    output = Path(output)
    if output.exists() and any(output.iterdir()):
        raise ValueError("Dry-run output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)

    root_candidate = _write_json(output, "inputs/root-candidate.json", {
        "classification": "synthetic", "candidate_id": "dry-root-324"})
    root_memory = _write_json(output, "inputs/root-branch-memory.json", {
        "classification": "synthetic", "entries": []})
    shared = _write_json(output, "inputs/shared-memory-level1.json", {
        "classification": "synthetic", "entries": []})
    root_score = _write_json(output, "evidence/root-score.json", {
        "classification": "synthetic", "score": 3.24,
        "warning": "Wiring fixture only; not evaluation evidence."})
    parent = {"node_id": "dry-root-324", "generation": 0,
              "candidate": root_candidate, "branch_memory": root_memory,
              "mechanism_family": "synthetic_root"}
    children = [_child(index, parent, shared) for index in range(16)]
    plan = {
        "schema": frontier.PLAN_SCHEMA,
        "experiment_id": "round18-16x3-dryrun",
        "generation": 1,
        "root_id": parent["node_id"],
        "source_commit": source_commit,
        "shared_memory": shared,
        "retained_parents": [parent],
        "retention_shortfall": 0,
        "retention_shortfall_reason": None,
        "children": children,
        "prediction_reference": {"node_id": parent["node_id"], "score": 3.24,
                                 "evidence": [root_score]},
        "selection_rule": deepcopy(frontier.DEFAULT_SELECTION_RULE),
        "budget": {"available_nano_usd": 16_000_000,
                   "estimated_level_cost_nano_usd": 16_000_000,
                   "launch_ready": True, "shortfall_nano_usd": 0},
    }
    frontier.validate_plan(plan)
    plan_binding = _write_json(output, "level/plan.json", plan)

    rows = []
    for index, child in enumerate(children):
        evidence = _write_json(output, f"evidence/child-{index:02d}.json", {
            "classification": "synthetic", "node_id": child["node_id"],
            "observation": f"Synthetic terminal observation {index:02d}"})
        closure = _write_json(output, f"closures/child-{index:02d}.json", {
            "classification": "synthetic", "node_id": child["node_id"],
            "terminal": True, "cost_nano_usd": 0})
        rows.append({
            "node_id": child["node_id"], "parent_ids": child["parent_ids"],
            "mechanism_family": child["mechanism_family"],
            "status": "FULL_EVALUATION", "score": 3.0 + index / 100,
            "evaluation_scope": "discovery", "evidence": [evidence],
            "closure": closure,
            "branch_memory_delta": {"path": f"deltas/child-{index:02d}.json",
                                    "sha256": "0" * 64},
            "cost_nano_usd": 0,
        })
    outcomes = {"schema": frontier.OUTCOMES_SCHEMA,
                "experiment_id": plan["experiment_id"], "generation": 1,
                "plan_sha256": frontier.digest(plan), "outcomes": rows}
    frontier.validate_outcomes(plan, outcomes)
    basis_sha256 = frontier.outcomes_basis_digest(outcomes)

    delta_bindings = {}
    deltas = {}
    for index, row in enumerate(rows):
        branch_memory = _write_json(output, f"memory/branch-{index:02d}.json", {
            "classification": "synthetic", "node_id": row["node_id"],
            "entries": [f"Synthetic reusable lesson {index:02d}"]})
        delta = {
            "schema": memory.DELTA_SCHEMA,
            "experiment_id": plan["experiment_id"], "generation": 1,
            "plan_sha256": frontier.digest(plan),
            "outcomes_basis_sha256": basis_sha256,
            "node_id": row["node_id"], "parent_ids": row["parent_ids"],
            "base_shared_memory": shared,
            "entries": [{
                "lesson_id": f"dry-lesson-{index:02d}",
                "topic": f"synthetic-topic-{index:02d}",
                "kind": "reusable_research_lesson", "scope": "shared_next_level",
                "summary": f"Synthetic reusable result {index:02d}",
                "decision_consequence": f"Exercise next-level wiring for result {index:02d}",
                "evidence": row["evidence"],
            }],
            "output_branch_memory": branch_memory,
        }
        binding = _write_json(output, f"deltas/child-{index:02d}.json", delta)
        row["branch_memory_delta"] = binding
        delta_bindings[row["node_id"]] = binding
        deltas[row["node_id"]] = delta

    frontier.validate_outcomes(plan, outcomes)
    for node_id, delta in deltas.items():
        memory.validate_delta(plan, outcomes, delta_bindings[node_id], delta)
    outcomes_binding = _write_json(output, "level/outcomes.json", outcomes)

    champion, challengers, archived = frontier.expected_canonical_selection(plan, outcomes)
    selection = {
        "schema": frontier.CANONICAL_SELECTION_SCHEMA,
        "experiment_id": plan["experiment_id"], "generation": 1,
        "plan_sha256": frontier.digest(plan),
        "outcomes_sha256": frontier.digest(outcomes),
        "decision_scope": "discovery",
        "selection_rule": deepcopy(frontier.CANONICAL_SELECTION_RULE),
        "active_prediction_champion_id": champion,
        "temporary_research_challenger_ids": challengers,
        "archived_child_ids": archived,
        "qualification": [{
            "node_id": row["node_id"], "eligible": True,
            "prediction_quality": "Synthetic score present; no prediction claim",
            "research_capability": "Synthetic hypothesis path completed",
            "candidate_h_capability": "Synthetic candidate path completed",
            "execution_harness_capability": "Content-addressed closure verified",
            "evidence": row["evidence"],
        } for row in rows],
    }
    frontier.validate_selection(plan, outcomes, selection)
    selection_binding = _write_json(output, "level/selection.json", selection)

    learning = [row["node_id"] for row in outcomes["outcomes"] if row["status"] == "FULL_EVALUATION"]
    live_children = ([champion] if champion in deltas else []) + challengers
    next_shared = _write_json(output, "memory/shared-memory-level2.json", {
        "classification": "synthetic", "active_prediction_champion_id": champion,
        "temporary_research_challenger_ids": challengers,
        "archived_child_ids": archived,
        "entries": [deltas[node_id]["entries"][0]["lesson_id"] for node_id in learning]})
    merge = {
        "schema": memory.CANONICAL_MERGE_SCHEMA,
        "experiment_id": plan["experiment_id"], "generation": 1,
        "plan_sha256": frontier.digest(plan),
        "outcomes_sha256": frontier.digest(outcomes),
        "selection_sha256": frontier.digest(selection),
        "previous_shared_memory": shared,
        "terminal_learning_deltas": [{"node_id": node_id, "binding": delta_bindings[node_id]}
                                     for node_id in learning],
        "accepted_shared_lessons": [{"node_id": node_id,
            "lesson_id": deltas[node_id]["entries"][0]["lesson_id"]}
            for node_id in learning],
        "retained_branch_memories": [{"node_id": node_id,
            "branch_memory": deltas[node_id]["output_branch_memory"]}
            for node_id in live_children],
        "archived_child_ids": archived,
        "conflicts": [],
        "output_shared_memory": next_shared,
    }
    memory.validate_merge(plan, outcomes, selection, delta_bindings, deltas, merge)
    merge_binding = _write_json(output, "level/memory-merge.json", merge)

    files = sorted(path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file())
    file_index = {relative: hashlib.sha256(_safe_path(output, relative).read_bytes()).hexdigest()
                  for relative in files}
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "classification": "synthetic_engineering_only",
        "research_claim": "none",
        "prediction_claim": "none",
        "api_calls": 0,
        "cost_nano_usd": 0,
        "artifacts": {"plan": plan_binding, "outcomes": outcomes_binding,
                      "selection": selection_binding, "merge": merge_binding,
                      "deltas": [{"node_id": node_id, "binding": delta_bindings[node_id]}
                                 for node_id in sorted(delta_bindings)]},
        "file_index": file_index,
    }
    _write_json(output, "manifest.json", manifest)
    return verify(output)


def verify(output):
    output = Path(output)
    manifest_path = output / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError("Dry-run manifest is missing")
    try:
        manifest = json.loads(manifest_path.read_text())
    except json.JSONDecodeError:
        raise ValueError("Dry-run manifest is invalid JSON") from None
    fields = {"schema", "classification", "research_claim", "prediction_claim",
              "api_calls", "cost_nano_usd", "artifacts", "file_index"}
    if (not isinstance(manifest, dict) or set(manifest) != fields
            or manifest["schema"] != MANIFEST_SCHEMA
            or manifest["classification"] != "synthetic_engineering_only"
            or manifest["research_claim"] != "none"
            or manifest["prediction_claim"] != "none"
            or manifest["api_calls"] != 0 or manifest["cost_nano_usd"] != 0):
        raise ValueError("Exact synthetic-only manifest required")
    actual_files = sorted(path.relative_to(output).as_posix() for path in output.rglob("*")
                          if path.is_file() and path != manifest_path)
    if set(actual_files) != set(manifest["file_index"]):
        raise ValueError("Dry-run file inventory differs")
    for relative, expected in manifest["file_index"].items():
        actual = hashlib.sha256(_safe_path(output, relative).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"Dry-run indexed file hash differs: {relative}")
    artifacts = manifest["artifacts"]
    if not isinstance(artifacts, dict) or set(artifacts) != {"plan", "outcomes", "selection", "merge", "deltas"}:
        raise ValueError("Exact dry-run artifact index required")
    plan = _load_json(output, artifacts["plan"])
    outcomes = _load_json(output, artifacts["outcomes"])
    selection = _load_json(output, artifacts["selection"])
    merge = _load_json(output, artifacts["merge"])
    frontier.validate_plan(plan)
    frontier.validate_outcomes(plan, outcomes)
    frontier.validate_selection(plan, outcomes, selection)
    for document in (plan, outcomes, selection, merge):
        for binding in _walk_bindings(document):
            _verify_binding(output, binding)
    declared = artifacts["deltas"]
    if (not isinstance(declared, list)
            or {row.get("node_id") for row in declared} != {row["node_id"] for row in outcomes["outcomes"]}):
        raise ValueError("Every outcome requires one indexed delta")
    delta_bindings = {}
    deltas = {}
    for item in declared:
        if not isinstance(item, dict) or set(item) != {"node_id", "binding"}:
            raise ValueError("Exact delta index required")
        node_id = item["node_id"]
        delta_bindings[node_id] = item["binding"]
        deltas[node_id] = _load_json(output, item["binding"])
        memory.validate_delta(plan, outcomes, item["binding"], deltas[node_id])
        for binding in _walk_bindings(deltas[node_id]):
            _verify_binding(output, binding)
    if plan["selection_rule"] == frontier.CANONICAL_SELECTION_RULE:
        learning = [row["node_id"] for row in outcomes["outcomes"]
                    if row["status"] == "FULL_EVALUATION"]
        memory.validate_merge(plan, outcomes, selection,
                              {node_id: delta_bindings[node_id] for node_id in learning},
                              {node_id: deltas[node_id] for node_id in learning}, merge)
        champion = selection["active_prediction_champion_id"]
        challengers = selection["temporary_research_challenger_ids"]
        archived = selection["archived_child_ids"]
    else:
        selected = selection["selected_node_ids"]
        memory.validate_merge(plan, outcomes, selection,
                              {node_id: delta_bindings[node_id] for node_id in selected},
                              {node_id: deltas[node_id] for node_id in selected}, merge)
        champion = selection["prediction_champion_id"]
        challengers = selected
        archived = []
    return {"valid": True, "synthetic_only": True, "children": 16,
            "temporary_challengers": challengers, "archived_children": archived,
            "prediction_champion_id": champion,
            "api_calls": 0, "cost_nano_usd": 0, "files": len(actual_files) + 1}


def _main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    create = sub.add_parser("create")
    create.add_argument("--output", required=True)
    create.add_argument("--source-commit", default=SOURCE_COMMIT)
    check = sub.add_parser("verify")
    check.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    result = materialize(args.output, source_commit=args.source_commit) if args.action == "create" else verify(args.output)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    _main()
