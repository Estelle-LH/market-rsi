"""Confirm and combine robust multi-family follow-ups localized by the sweep."""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _write, canonical
from earnings_advisor352_atomic import apply_atomic, read, sha256


SCHEMA = "advisor352_robust_followups_v1"


def followup_specs(sweep):
    rows = []
    for observation in sweep["observations"]:
        if (D(observation["delta_points"]) > 0
                and len(observation["source_families"]) >= 2):
            rows.append({
                "node_id": f"advisor352-robust-child-{len(rows):02d}",
                "mechanism_family": "multi_family_supported_atomic_correction",
                "company_id": observation["company_id"],
                "target_id": observation["target_id"],
                "target_title": observation["target_title"],
                "parent_value": observation["parent_value"],
                "candidate_value": observation["candidate_value"],
                "source_families": observation["source_families"],
                "localized_delta_points": observation["delta_points"],
                "hypothesis": (
                    "At least two independent public forecast families support the same "
                    "atomic value, and the frozen localization sweep found a positive "
                    "development interval for this exact company-target pair."
                ),
            })
    rows.sort(key=lambda row: (
        -D(row["localized_delta_points"]), -len(row["source_families"]),
        row["company_id"], row["target_id"], D(row["candidate_value"])))
    for index, row in enumerate(rows):
        row["node_id"] = f"advisor352-robust-child-{index:02d}"
    if not rows:
        raise ValueError("No multi-family positive follow-ups")
    return rows


def select_distinct_companies(outcomes, count=3):
    ranked = sorted(outcomes, key=lambda row: (
        -D(row["score"]["delta_points_vs_root"]),
        -len(row["source_families"]), row["node_id"]))
    selected = []
    companies = set()
    for row in ranked:
        if row["company_id"] in companies:
            continue
        selected.append(row)
        companies.add(row["company_id"])
        if len(selected) == count:
            break
    return selected


def run(package, advisor352, bundle, sweep_path, output, source_commit):
    package = Path(package).resolve()
    advisor352 = Path(advisor352).resolve()
    bundle = Path(bundle).resolve()
    sweep_path = Path(sweep_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    parent = read(advisor352 / "published.json")["installments"]
    sweep = read(sweep_path)
    if (sweep.get("schema") != "advisor352_atomic_target_sweep_v1"
            or sweep.get("candidate_claim") is not False
            or sweep.get("additional_panel_opened") is not False):
        raise ValueError("Exact completed development-only localization sweep required")
    specs = followup_specs(sweep)
    pre_score = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "parent_predictions_sha256": hashlib.sha256(canonical(parent)).hexdigest(),
        "sweep_result_sha256": sha256(sweep_path), "children": specs,
        "selection_rule": "positive exact sweep value supported by at least two public families",
        "evaluation_scope": "reused_panel_discovery", "additional_panel_opened": False,
        "provider_calls": 0, "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        outcomes = []
        for spec in specs:
            candidate = apply_atomic(parent, spec)
            scores = coauthor.scores(bundle, candidate)
            score = _score_summary(parent_scores, scores, parent, candidate)
            if score["delta_points_vs_root"] != spec["localized_delta_points"]:
                raise ValueError("Follow-up does not reproduce frozen localization result")
            outcomes.append({**spec, "score": score,
                             "candidate_predictions_sha256": hashlib.sha256(canonical(candidate)).hexdigest()})
        selected = select_distinct_companies(outcomes)
        combined = parent
        for spec in selected:
            combined = apply_atomic(combined, spec)
        combined_scores = coauthor.scores(bundle, combined)
    finally:
        sys.path.pop(0)

    combined_binding = _write(output, "candidates/top3-combined.json", combined)
    combined_score = _score_summary(parent_scores, combined_scores, parent, combined)
    memory = _write(output, "memory/shared-memory-level2.json", {
        "schema": SCHEMA, "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"], "company_id": row["company_id"],
            "target_id": row["target_id"], "target_title": row["target_title"],
            "candidate_value": row["candidate_value"],
            "source_families": row["source_families"], "score": row["score"],
            "decision": "advance_discovery_branch",
        } for row in selected],
        "combined_score": combined_score,
        "warning": "Reused-panel Discovery; requires historical transfer and no heldout claim.",
    })
    result = {
        "schema": SCHEMA, "stage": "level_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score, "parent": {"points": "88.0", "mean": "3.52"},
        "children_evaluated": len(outcomes), "outcomes": outcomes,
        "selected_node_ids": [row["node_id"] for row in selected],
        "combined_candidate": combined_binding, "combined_score": combined_score,
        "prediction_champion_id": "advisor352-robust-top3-combined",
        "shared_memory": memory, "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False, "additional_panel_opened": False,
        "provider_calls": 0, "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix()
                   for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {"schema": SCHEMA, "stage": "manifest",
        "files": [{"path": name, "sha256": sha256(output / name)} for name in files]})
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "advisor352", "bundle", "sweep_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.advisor352, args.bundle, args.sweep_path,
                 args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "combined_score",
        "prediction_champion_id", "provider_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()
