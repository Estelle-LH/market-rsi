"""Run a search-evidence concentration Discovery level from the frozen 3.32 parent."""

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
from earnings_advisor330_level8 import INCUMBENT_ID


LEVEL11_SCHEMA = "advisor330_discovery_level11_v1"
INCUMBENT_MEAN = D("3.32")
MEMORY_PARENTS = (
    "advisor330-l10-child-00",
    "advisor330-l10-child-04",
    "advisor330-l10-child-12",
)


def level11_specs():
    recipes = (
        ("minimum_opened_rows", [MEMORY_PARENTS[0]], "opened_row_count", "minimum",
         ("4", "5", "6", "7")),
        ("minimum_novel_rows", [MEMORY_PARENTS[1]], "novel_row_count", "minimum",
         ("1", "2", "3", "4")),
        ("maximum_weight_concentration", [MEMORY_PARENTS[2]], "maximum_weight_share",
         "maximum", ("0.30", "0.35", "0.45", "0.55")),
        ("minimum_effective_rows", [MEMORY_PARENTS[0], MEMORY_PARENTS[1]],
         "effective_row_count", "minimum", ("2.50", "3.00", "3.50", "4.50")),
    )
    rows = []
    for family, memories, metric, comparison, thresholds in recipes:
        for threshold in thresholds:
            rows.append({
                "node_id": f"advisor330-l11-child-{len(rows):02d}",
                "name": f"{family}-{threshold}",
                "mechanism_family": family,
                "prediction_parent_id": INCUMBENT_ID,
                "memory_parent_ids": memories,
                "parent_ids": [INCUMBENT_ID, *memories],
                "changed_field": "search_evidence_concentration_gate",
                "quality_metric": metric,
                "comparison": comparison,
                "threshold": threshold,
                "support_observation": "Reused-panel mean strictly exceeds 3.32.",
                "refute_observation": "Reused-panel mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16:
        raise AssertionError("Sixteen level-eleven recipes required")
    if {parent for row in rows for parent in row["memory_parent_ids"]} != set(MEMORY_PARENTS):
        raise AssertionError("Level eleven must use all selected level-ten memory parents")
    if any(len(row["parent_ids"]) > 3 for row in rows):
        raise AssertionError("At most three lineage parents allowed")
    if len({digest({"metric": row["quality_metric"], "comparison": row["comparison"],
                    "threshold": row["threshold"]}) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-eleven recipes required")
    return rows


def _quality(rows):
    if not isinstance(rows, list):
        raise ValueError("Candidate rows required")
    opened = []
    for row in rows:
        if not isinstance(row, dict) or type(row.get("opened")) is not bool:
            raise ValueError("Opened-row flag required")
        weight = D(str(row.get("weight")))
        novelty = D(str(row.get("previously_uncaptured")))
        if not weight.is_finite() or weight <= 0 or not novelty.is_finite() or not D(0) <= novelty <= D(1):
            raise ValueError("Finite positive weight and bounded novelty required")
        if row["opened"]:
            opened.append((weight, novelty))
    if not opened:
        return {"opened_row_count": D(0), "novel_row_count": D(0),
                "maximum_weight_share": D(1), "effective_row_count": D(0)}
    weights = [weight for weight, _ in opened]
    total = sum(weights)
    return {
        "opened_row_count": D(len(opened)),
        "novel_row_count": D(sum(novelty > 0 for _, novelty in opened)),
        "maximum_weight_share": max(weights) / total,
        "effective_row_count": total * total / sum(weight * weight for weight in weights),
    }


def apply_concentration_gate(root_predictions, incumbent_predictions, revisions, spec):
    if root_predictions.keys() != incumbent_predictions.keys() or root_predictions.keys() != revisions.keys():
        raise ValueError("Issuer identifiers differ")
    threshold = D(spec["threshold"])
    if spec["comparison"] not in {"minimum", "maximum"} or not threshold.is_finite():
        raise ValueError("Known comparison and finite threshold required")
    result = {}
    for issuer, incumbent in incumbent_predictions.items():
        root = {row["target_id"]: row for row in root_predictions[issuer]["predictions"]}
        current = {row["target_id"]: row for row in incumbent["predictions"]}
        if set(root) != set(current) or set(root) != set(revisions[issuer]):
            raise ValueError(f"Target identifiers differ for {issuer}")
        rows = []
        for target in sorted(current):
            value = _quality(revisions[issuer][target]["candidate_rows"])[spec["quality_metric"]]
            passes = value >= threshold if spec["comparison"] == "minimum" else value <= threshold
            source = current[target] if passes else root[target]
            rows.append({"target_id": target, "predicted_value": source["predicted_value"]})
        result[issuer] = {"predictions": rows}
    return result


def run(package, bundle, level2, level10, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level2 = Path(level2).resolve()
    level10 = Path(level10).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    prior = json.loads((level10 / "result.json").read_text())
    if (prior["selected_node_ids"] != list(MEMORY_PARENTS)
            or prior["prediction_champion_id"] != INCUMBENT_ID
            or D(prior["best_score"]["mean"]) != INCUMBENT_MEAN):
        raise ValueError("Exact completed level-ten result required")
    level10_manifest_sha = hashlib.sha256((level10 / "manifest.json").read_bytes()).hexdigest()

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        root_predictions = coauthor.baseline(package / "search-predictions.json", panel)
        root_scores = coauthor.scores(bundle, root_predictions)
        incumbent = json.loads((level2 / f"candidates/{INCUMBENT_ID}.json").read_text())
        incumbent_scores = coauthor.scores(bundle, incumbent)
        revisions = coauthor.read(package / "search-revisions.json")["companies"]
    finally:
        sys.path.pop(0)
    if sum(root_scores.values()) / D(25) != D("3.30"):
        raise ValueError("Expected verified 3.30 root")
    if sum(incumbent_scores.values()) / D(25) != INCUMBENT_MEAN:
        raise ValueError("Expected frozen 3.32 incumbent")

    specs = level11_specs()
    prescore_binding = _write(output, "pre-score-lock.json", {
        "schema": LEVEL11_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level10_manifest_sha256": level10_manifest_sha,
        "prediction_parent": {"node_id": INCUMBENT_ID, "mean": "3.32"},
        "memory_parents": list(MEMORY_PARENTS),
        "changed_component": "search_evidence_concentration_gate",
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_concentration_gate(root_predictions, incumbent, revisions, spec)
        candidate_binding = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            coauthor = importlib.import_module("coauthor")
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(root_scores, incumbent_scores, scores,
                               root_predictions, incumbent, predictions)
        recipe = {"metric": spec["quality_metric"], "comparison": spec["comparison"],
                  "threshold": spec["threshold"]}
        evidence_binding = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL11_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest(recipe),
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
    memory_binding = _write(output, "memory/shared-memory-level12.json", {
        "schema": LEVEL11_SCHEMA,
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
        "schema": LEVEL11_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level10_manifest_sha256": level10_manifest_sha,
        "pre_score_lock": prescore_binding,
        "incumbent": {"node_id": INCUMBENT_ID, "mean": "3.32", "points": "83.0"},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": best["node_id"] if improves else INCUMBENT_ID,
        "shared_memory": memory_binding,
        "outcomes": [{key: row[key] for key in (
            "node_id", "name", "mechanism_family", "parent_ids", "quality_metric",
            "comparison", "threshold", "changed_field", "candidate", "evidence", "score"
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
        "schema": LEVEL11_SCHEMA,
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
    parser.add_argument("--level10", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level2, args.level10,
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
