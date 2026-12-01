"""Prospective branch-memory delta and selected-frontier merge contracts."""

from __future__ import annotations

from collections import defaultdict

import earnings_frontier16 as frontier


DELTA_SCHEMA = "earnings_branch_memory_delta_v2"
MERGE_SCHEMA = "earnings_selected_memory_merge_v1"
KINDS = {
    "observed_fact", "reusable_research_lesson", "candidate_specific",
    "negative_result", "unresolved_hypothesis", "harness_lesson",
}
SCOPES = {"shared_next_level", "branch_only"}


def _entry(value):
    fields = {"lesson_id", "topic", "kind", "scope", "summary",
              "decision_consequence", "evidence"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("Exact memory-lesson fields required")
    frontier._identifier(value["lesson_id"], "lesson ID")
    frontier._text(value["topic"], "lesson topic", 300)
    if value["kind"] not in KINDS or value["scope"] not in SCOPES:
        raise ValueError("Known memory kind and scope required")
    frontier._text(value["summary"], "lesson summary")
    frontier._text(value["decision_consequence"], "decision consequence")
    frontier._evidence(value["evidence"], "memory lesson")
    if value["kind"] == "candidate_specific" and value["scope"] != "branch_only":
        raise ValueError("Candidate-specific lesson must remain branch-only")


def validate_delta(plan, outcomes, binding, delta):
    frontier.validate_outcomes(plan, outcomes)
    frontier._binding(binding, "branch delta")
    fields = {"schema", "experiment_id", "generation", "plan_sha256",
              "outcomes_basis_sha256", "node_id", "parent_ids", "base_shared_memory",
              "entries", "output_branch_memory"}
    if (not isinstance(delta, dict) or set(delta) != fields or delta["schema"] != DELTA_SCHEMA
            or delta["experiment_id"] != plan["experiment_id"]
            or delta["generation"] != plan["generation"]
            or delta["plan_sha256"] != frontier.digest(plan)
            or delta["outcomes_basis_sha256"] != frontier.outcomes_basis_digest(outcomes)
            or delta["base_shared_memory"] != plan["shared_memory"]):
        raise ValueError("Branch delta must bind the exact level and shared memory")
    children = {child["node_id"]: child for child in plan["children"]}
    rows = {row["node_id"]: row for row in outcomes["outcomes"]}
    if delta["node_id"] not in children or delta["parent_ids"] != children[delta["node_id"]]["parent_ids"]:
        raise ValueError("Branch delta must retain exact child lineage")
    row = rows[delta["node_id"]]
    if row["status"] != "FULL_EVALUATION" or row["branch_memory_delta"] != binding:
        raise ValueError("Only a genuine full outcome may publish its bound branch delta")
    entries = delta["entries"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("At least one evidence-backed memory entry required")
    for entry in entries:
        _entry(entry)
    if len({entry["lesson_id"] for entry in entries}) != len(entries):
        raise ValueError("Distinct lesson IDs required within a branch delta")
    frontier._binding(delta["output_branch_memory"], "output branch memory")
    return delta


def _lookup(deltas):
    if not isinstance(deltas, dict) or any(not isinstance(key, str) for key in deltas):
        raise ValueError("Node-indexed selected deltas required")
    return deltas


def validate_merge(plan, outcomes, selection, delta_bindings, deltas, merge):
    frontier.validate_selection(plan, outcomes, selection)
    deltas = _lookup(deltas)
    selected = selection["selected_node_ids"]
    if set(deltas) != set(selected) or set(delta_bindings) != set(selected):
        raise ValueError("Only and all selected branches may enter memory merge")
    for node_id in selected:
        validate_delta(plan, outcomes, delta_bindings[node_id], deltas[node_id])
    fields = {"schema", "experiment_id", "generation", "plan_sha256",
              "outcomes_sha256", "selection_sha256", "previous_shared_memory",
              "selected_deltas", "accepted_shared_lessons", "retained_branch_memories",
              "conflicts", "output_shared_memory"}
    if (not isinstance(merge, dict) or set(merge) != fields or merge["schema"] != MERGE_SCHEMA
            or merge["experiment_id"] != plan["experiment_id"]
            or merge["generation"] != plan["generation"]
            or merge["plan_sha256"] != frontier.digest(plan)
            or merge["outcomes_sha256"] != frontier.digest(outcomes)
            or merge["selection_sha256"] != frontier.digest(selection)
            or merge["previous_shared_memory"] != plan["shared_memory"]):
        raise ValueError("Memory merge must bind exact completed selection")
    declared = merge["selected_deltas"]
    if (not isinstance(declared, list) or {row.get("node_id") for row in declared} != set(selected)
            or any(not isinstance(row, dict) or set(row) != {"node_id", "binding"}
                   or row["binding"] != delta_bindings[row["node_id"]] for row in declared)):
        raise ValueError("Merge must bind each selected branch delta exactly")
    retained = merge["retained_branch_memories"]
    if (not isinstance(retained, list) or {row.get("node_id") for row in retained} != set(selected)
            or any(not isinstance(row, dict) or set(row) != {"node_id", "branch_memory"}
                   or row["branch_memory"] != deltas[row["node_id"]]["output_branch_memory"] for row in retained)):
        raise ValueError("Each selected branch retains its own exact memory")
    entries = {(node_id, entry["lesson_id"]): entry for node_id in selected
               for entry in deltas[node_id]["entries"]}
    accepted = merge["accepted_shared_lessons"]
    if not isinstance(accepted, list) or len(accepted) != len({(row.get("node_id"), row.get("lesson_id")) for row in accepted}):
        raise ValueError("Distinct accepted shared lesson references required")
    accepted_entries = []
    for row in accepted:
        if not isinstance(row, dict) or set(row) != {"node_id", "lesson_id"}:
            raise ValueError("Exact shared lesson reference required")
        key = (row["node_id"], row["lesson_id"])
        if key not in entries or entries[key]["scope"] != "shared_next_level":
            raise ValueError("Only selected reusable lessons may enter shared memory")
        accepted_entries.append((key, entries[key]))
    conflict_topics = defaultdict(list)
    for key, entry in accepted_entries:
        conflict_topics[entry["topic"]].append((key, entry["summary"]))
    required = {topic: rows for topic, rows in conflict_topics.items()
                if len({summary for _, summary in rows}) > 1}
    conflicts = merge["conflicts"]
    if not isinstance(conflicts, list) or len({row.get("topic") for row in conflicts}) != len(conflicts):
        raise ValueError("Distinct explicit memory conflicts required")
    supplied = {}
    for row in conflicts:
        fields = {"topic", "lesson_refs", "resolution", "resolution_evidence"}
        if (not isinstance(row, dict) or set(row) != fields
                or row["resolution"] not in {"keep_separate", "prefer_evidence", "unresolved"}):
            raise ValueError("Exact conflict resolution required")
        refs = [(ref.get("node_id"), ref.get("lesson_id")) for ref in row["lesson_refs"]]
        if any(not isinstance(ref, dict) or set(ref) != {"node_id", "lesson_id"} for ref in row["lesson_refs"]):
            raise ValueError("Exact conflict lesson references required")
        if set(refs) != {key for key, _ in required.get(row["topic"], [])}:
            raise ValueError("Conflict must cover every differing accepted lesson")
        frontier._evidence(row["resolution_evidence"], "conflict resolution",
                           required=row["resolution"] == "prefer_evidence")
        supplied[row["topic"]] = row
    if set(supplied) != set(required):
        raise ValueError("Every differing shared topic requires explicit conflict resolution")
    frontier._binding(merge["output_shared_memory"], "output shared memory")
    return merge
