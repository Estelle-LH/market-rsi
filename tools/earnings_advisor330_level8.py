"""Run a target-kind calibration Discovery level from the frozen 3.32 champion."""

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


LEVEL8_SCHEMA = "advisor330_discovery_level8_v1"
INCUMBENT_ID = "advisor330-l2-child-00"
INCUMBENT_MEAN = D("3.32")
MEMORY_PARENTS = (
    "advisor330-l7-child-12",
    "advisor330-l7-child-00",
    "advisor330-l7-child-04",
)
TARGET_GROUPS = {
    "amount_calibration": ("amount",),
    "percentage_calibration": ("percentage",),
    "count_calibration": ("count",),
    "sparse_unit_calibration": ("per_share", "bps"),
}


def level8_specs():
    scales = ("0", "0.50", "1.50", "2.00")
    memory_map = {
        "amount_calibration": [MEMORY_PARENTS[0]],
        "percentage_calibration": [MEMORY_PARENTS[1]],
        "count_calibration": [MEMORY_PARENTS[2]],
        "sparse_unit_calibration": [MEMORY_PARENTS[0], MEMORY_PARENTS[1]],
    }
    rows = []
    for family, kinds in TARGET_GROUPS.items():
        for scale in scales:
            rows.append({
                "node_id": f"advisor330-l8-child-{len(rows):02d}",
                "name": f"{family}-correction-scale-{scale}",
                "mechanism_family": family,
                "prediction_parent_id": INCUMBENT_ID,
                "memory_parent_ids": memory_map[family],
                "parent_ids": [INCUMBENT_ID, *memory_map[family]],
                "target_kinds": list(kinds),
                "changed_field": "correction_scale",
                "changed_value": scale,
                "support_observation": "Reused-panel mean strictly exceeds 3.32.",
                "refute_observation": "Reused-panel mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16:
        raise AssertionError("Sixteen level-eight recipes required")
    if {parent for row in rows for parent in row["memory_parent_ids"]} != set(MEMORY_PARENTS):
        raise AssertionError("Level eight must use all selected level-seven memory parents")
    if any(len(row["parent_ids"]) > 3 for row in rows):
        raise AssertionError("At most three lineage parents allowed")
    if len({digest({"kinds": row["target_kinds"], "scale": row["changed_value"]})
            for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-eight recipes required")
    return rows


def apply_kind_scale(companies, baseline, incumbent, spec):
    kinds = set(spec["target_kinds"])
    scale = D(spec["changed_value"])
    result = {}
    for issuer, prior in baseline.items():
        baseline_map = {row["target_id"]: D(str(row["predicted_value"]))
                        for row in prior["predictions"]}
        rows = []
        for row in incumbent[issuer]["predictions"]:
            target = row["target_id"]
            x = baseline_map[target]
            y = D(str(row["predicted_value"]))
            amount = x + scale * (y - x) if companies[issuer][target]["kind"] in kinds else y
            rows.append({"target_id": target, "predicted_value": format(amount, "f")})
        result[issuer] = {"predictions": rows}
    return result


def run(package, bundle, level2, level7, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level2 = Path(level2).resolve()
    level7 = Path(level7).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    prior = json.loads((level7 / "result.json").read_text())
    if (prior["selected_node_ids"] != list(MEMORY_PARENTS)
            or prior["prediction_champion_id"] != INCUMBENT_ID
            or D(prior["best_score"]["mean"]) != INCUMBENT_MEAN):
        raise ValueError("Exact completed level-seven result required")
    level7_manifest_sha = hashlib.sha256((level7 / "manifest.json").read_bytes()).hexdigest()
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
    specs = level8_specs()
    prescore_binding = _write(output, "pre-score-lock.json", {
        "schema": LEVEL8_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level7_manifest_sha256": level7_manifest_sha,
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
            "schema": LEVEL8_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest({
                "prediction_parent": spec["prediction_parent_id"],
                "memory_parents": spec["memory_parent_ids"],
                "kinds": spec["target_kinds"], "scale": spec["changed_value"],
            }),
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
    memory_binding = _write(output, "memory/shared-memory-level9.json", {
        "schema": LEVEL8_SCHEMA,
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
        "schema": LEVEL8_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level7_manifest_sha256": level7_manifest_sha,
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
        "schema": LEVEL8_SCHEMA,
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
    parser.add_argument("--level7", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level2, args.level7,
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
