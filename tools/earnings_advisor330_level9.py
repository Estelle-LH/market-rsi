"""Run the bounded target-kind upper-range Discovery follow-up."""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _select, _write, digest
from earnings_advisor330_level3 import _score_summary
from earnings_advisor330_level8 import INCUMBENT_ID, apply_kind_scale


LEVEL9_SCHEMA = "advisor330_discovery_level9_v1"
INCUMBENT_MEAN = D("3.32")
MEMORY_PARENTS = (
    "advisor330-l8-child-06",
    "advisor330-l8-child-08",
    "advisor330-l8-child-12",
)


def level9_specs():
    recipes = (
        ("percentage_upper_calibration", [MEMORY_PARENTS[0]], ["percentage"],
         ("2.50", "3.00", "4.00", "5.00")),
        ("count_upper_control", [MEMORY_PARENTS[1]], ["count"],
         ("3.00", "5.00", "8.00", "12.00")),
        ("sparse_unit_upper_control", [MEMORY_PARENTS[2]], ["per_share", "bps"],
         ("3.00", "5.00", "8.00", "12.00")),
        ("compatible_percentage_count", [MEMORY_PARENTS[0], MEMORY_PARENTS[1]],
         ["percentage", "count"], ("2.50", "3.00", "4.00", "5.00")),
    )
    rows = []
    for family, memories, kinds, scales in recipes:
        for scale in scales:
            rows.append({
                "node_id": f"advisor330-l9-child-{len(rows):02d}",
                "name": f"{family}-correction-scale-{scale}",
                "mechanism_family": family,
                "prediction_parent_id": INCUMBENT_ID,
                "memory_parent_ids": memories,
                "parent_ids": [INCUMBENT_ID, *memories],
                "target_kinds": kinds,
                "changed_field": "correction_scale",
                "changed_value": scale,
                "support_observation": "Reused-panel mean strictly exceeds 3.32.",
                "refute_observation": "Reused-panel mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16:
        raise AssertionError("Sixteen level-nine recipes required")
    if {parent for row in rows for parent in row["memory_parent_ids"]} != set(MEMORY_PARENTS):
        raise AssertionError("Level nine must use all selected level-eight memory parents")
    if any(len(row["parent_ids"]) > 3 for row in rows):
        raise AssertionError("At most three lineage parents allowed")
    if len({digest({"kinds": row["target_kinds"], "scale": row["changed_value"]})
            for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-nine recipes required")
    return rows


def run(package, bundle, level2, level8, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level2 = Path(level2).resolve()
    level8 = Path(level8).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    prior = json.loads((level8 / "result.json").read_text())
    if (prior["selected_node_ids"] != list(MEMORY_PARENTS)
            or prior["prediction_champion_id"] != INCUMBENT_ID
            or D(prior["best_score"]["mean"]) != INCUMBENT_MEAN):
        raise ValueError("Exact completed level-eight result required")
    level8_manifest_sha = hashlib.sha256((level8 / "manifest.json").read_bytes()).hexdigest()
    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        baseline = coauthor.baseline(package / "evidence-predictions.json", panel)
        root_predictions = coauthor.baseline(package / "search-predictions.json", panel)
        root_scores = coauthor.scores(bundle, root_predictions)
        incumbent = json.loads((level2 / f"candidates/{INCUMBENT_ID}.json").read_text())
        incumbent_scores = coauthor.scores(bundle, incumbent)
    finally:
        sys.path.pop(0)
    if sum(incumbent_scores.values()) / D(25) != INCUMBENT_MEAN:
        raise ValueError("Expected frozen 3.32 incumbent")
    specs = level9_specs()
    prescore_binding = _write(output, "pre-score-lock.json", {
        "schema": LEVEL9_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level8_manifest_sha256": level8_manifest_sha,
        "prediction_parent": {"node_id": INCUMBENT_ID, "mean": "3.32"},
        "memory_parents": list(MEMORY_PARENTS),
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_kind_scale(panel, baseline, incumbent, spec)
        candidate_binding = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            coauthor = importlib.import_module("coauthor")
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(root_scores, incumbent_scores, scores,
                               root_predictions, incumbent, predictions)
        evidence_binding = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL9_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest({"kinds": spec["target_kinds"],
                                      "scale": spec["changed_value"]}),
            "candidate": candidate_binding,
            "score": score,
            "evaluation_scope": "reused_panel_discovery",
            "api_calls": 0,
            "cost_nano_usd": 0,
            "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate_binding,
                         "evidence": evidence_binding, "score": score})
    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    memory_binding = _write(output, "memory/shared-memory-level10.json", {
        "schema": LEVEL9_SCHEMA,
        "stage": "selected_only_memory",
        "incumbent": INCUMBENT_ID,
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"],
            "parent_ids": row["parent_ids"],
            "mechanism_family": row["mechanism_family"],
            "lesson": (f"{row['name']} changed incumbent mean by "
                       f"{row['score']['delta_mean_vs_incumbent']}"),
            "decision": ("advance_discovery_branch"
                         if D(row["score"]["delta_mean_vs_incumbent"]) > 0
                         else "retain_for_diagnosis"),
            "evidence": row["evidence"],
        } for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    improves = D(best["score"]["mean"]) > INCUMBENT_MEAN
    result = {
        "schema": LEVEL9_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level8_manifest_sha256": level8_manifest_sha,
        "pre_score_lock": prescore_binding,
        "incumbent": {"node_id": INCUMBENT_ID, "mean": "3.32", "points": "83.0"},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": best["node_id"] if improves else INCUMBENT_ID,
        "shared_memory": memory_binding,
        "outcomes": [{key: row[key] for key in (
            "node_id", "name", "mechanism_family", "parent_ids", "target_kinds",
            "changed_field", "changed_value", "candidate", "evidence", "score"
        )} for row in outcomes],
        "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False,
        "api_calls": 0,
        "cost_nano_usd": 0,
    }
    result_binding = _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix()
                   for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {
        "schema": LEVEL9_SCHEMA,
        "stage": "manifest",
        "result": result_binding,
        "file_index": {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                       for name in files},
        "api_calls": 0,
        "cost_nano_usd": 0,
        "private_paths_emitted": False,
        "private_truth_emitted": False,
    })
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--level2", required=True)
    parser.add_argument("--level8", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level2, args.level8,
                 args.output, args.source_commit)
    print(json.dumps({
        "children_evaluated": result["children_evaluated"],
        "selected_node_ids": result["selected_node_ids"],
        "best_node_id": result["best_node_id"],
        "best_score": result["best_score"],
        "prediction_champion_id": result["prediction_champion_id"],
        "api_calls": result["api_calls"],
        "cost_nano_usd": result["cost_nano_usd"],
    }, indent=2))


if __name__ == "__main__":
    main()
