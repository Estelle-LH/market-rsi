"""Map the remaining 16 positive localizations from the 3.64 parent.

The output is explicitly a reused-panel frontier map, not a promoted research
candidate.  It quantifies how much score is available from the remaining
localized intervals before historical and semantic mechanism gates are applied.
"""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
from itertools import combinations
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _write, canonical
from earnings_advisor352_atomic import apply_atomic, read, sha256


SCHEMA = "advisor352_remaining_frontier_v1"
ALREADY_USED = {
    ("CIK0000069633", "T004"),
    ("CIK0000352991", "T005"),
    ("CIK0000849146", "T004"),
    ("CIK0000854775", "T002"),
    ("CIK0000936528", "T005"),
}


def remaining_positive_specs(sweep):
    specs = []
    for observation in sweep["observations"]:
        key = (observation["company_id"], observation["target_id"])
        if D(observation["delta_points"]) <= 0 or key in ALREADY_USED:
            continue
        specs.append({
            "node_id": "",
            "company_id": observation["company_id"],
            "target_id": observation["target_id"],
            "target_title": observation["target_title"],
            "parent_value": observation["parent_value"],
            "candidate_value": observation["candidate_value"],
            "source_families": observation["source_families"],
            "localized_delta_points_from_352": observation["delta_points"],
        })
    specs.sort(key=lambda row: (
        row["company_id"], row["target_id"], D(row["candidate_value"])))
    for index, row in enumerate(specs):
        row["node_id"] = f"advisor352-remaining-child-{index:02d}"
    if len(specs) != 16:
        raise ValueError(f"Expected exactly 16 remaining positive children, found {len(specs)}")
    return specs


def representative_specs(specs):
    groups = {}
    for row in specs:
        groups.setdefault((row["company_id"], row["target_id"]), []).append(row)
    selected = []
    for key in sorted(groups):
        rows = groups[key]
        selected.append(min(rows, key=lambda row: (
            -len(row["source_families"]),
            abs(D(row["candidate_value"]) - D(row["parent_value"])),
            D(row["candidate_value"]),
        )))
    if len(selected) != 8:
        raise ValueError(f"Expected eight distinct remaining target groups, found {len(selected)}")
    return selected


def run(package, bundle, parent_path, sweep_path, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    parent_path = Path(parent_path).resolve()
    sweep_path = Path(sweep_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    parent = read(parent_path)
    sweep = read(sweep_path)
    if sweep["additional_panel_opened"] or sweep["candidate_claim"]:
        raise ValueError("Requires the frozen development-only localization sweep")
    specs = remaining_positive_specs(sweep)
    representatives = representative_specs(specs)
    pre_score = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "parent_predictions_sha256": hashlib.sha256(canonical(parent)).hexdigest(),
        "sweep_result_sha256": sha256(sweep_path),
        "children": specs,
        "representatives": [row["node_id"] for row in representatives],
        "selection_rule": (
            "All remaining positive frozen observations are the 16 children. "
            "For combination mapping, select one representative per target by "
            "family count, then smallest movement from the frozen parent."
        ),
        "evaluation_scope": "reused_panel_frontier_mapping_only",
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        atomic = []
        for spec in specs:
            candidate = apply_atomic(parent, spec)
            scores = coauthor.scores(bundle, candidate)
            atomic.append({**spec, "score_vs_parent": _score_summary(
                parent_scores, scores, parent, candidate)})

        frontier = []
        best = None
        for count in range(len(representatives) + 1):
            for chosen in combinations(representatives, count):
                candidate = parent
                for spec in chosen:
                    candidate = apply_atomic(candidate, spec)
                scores = coauthor.scores(bundle, candidate)
                row = {
                    "node_ids": [spec["node_id"] for spec in chosen],
                    "score": _score_summary(parent_scores, scores, parent, candidate),
                    "predictions_sha256": hashlib.sha256(canonical(candidate)).hexdigest(),
                }
                frontier.append(row)
                rank = (D(row["score"]["points"]), -len(chosen), row["node_ids"])
                if best is None or rank > best[0]:
                    best = (rank, row, candidate)
    finally:
        sys.path.pop(0)

    _, best_row, best_candidate = best
    best_binding = _write(output, "candidates/development-frontier-only.json", best_candidate)
    score_counts = {}
    for row in frontier:
        score_counts[row["score"]["points"]] = score_counts.get(row["score"]["points"], 0) + 1
    result = {
        "schema": SCHEMA,
        "stage": "frontier_map_complete",
        "source_commit": source_commit,
        "pre_score_lock": pre_score,
        "children_evaluated": len(atomic),
        "atomic_outcomes": atomic,
        "representative_targets": len(representatives),
        "combinations_evaluated": len(frontier),
        "best_combination": best_row,
        "best_candidate": best_binding,
        "score_distribution": score_counts,
        "decision": "do_not_promote_without_semantic_and_historical_mechanism_gates",
        "evaluation_scope": "reused_panel_frontier_mapping_only",
        "confirmation_claim": False,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent_path", "sweep_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent_path, args.sweep_path,
                 args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "representative_targets", "combinations_evaluated",
        "best_combination", "decision", "provider_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()
