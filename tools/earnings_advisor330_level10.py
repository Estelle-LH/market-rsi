"""Run a filing-evidence quality-gate Discovery level from the frozen 3.32 parent."""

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


LEVEL10_SCHEMA = "advisor330_discovery_level10_v1"
INCUMBENT_MEAN = D("3.32")
MEMORY_PARENTS = (
    "advisor330-l9-child-00",
    "advisor330-l9-child-04",
    "advisor330-l9-child-12",
)


def level10_specs():
    """Predeclare sixteen gates over one new predictor component."""
    recipes = (
        ("minimum_event_count", [MEMORY_PARENTS[0]], "event_count", (2, 3, 4, 5)),
        ("minimum_distinct_filings", [MEMORY_PARENTS[1]],
         "distinct_filing_count", (1, 2, 3, 4)),
        ("minimum_historical_observations", [MEMORY_PARENTS[2]],
         "historical_observation_count", (1, 2, 3, 4)),
        ("minimum_total_public_records", [MEMORY_PARENTS[0], MEMORY_PARENTS[1]],
         "total_public_record_count", (2, 4, 6, 8)),
    )
    rows = []
    for family, memories, metric, thresholds in recipes:
        for threshold in thresholds:
            rows.append({
                "node_id": f"advisor330-l10-child-{len(rows):02d}",
                "name": f"{family}-{threshold}",
                "mechanism_family": family,
                "prediction_parent_id": INCUMBENT_ID,
                "memory_parent_ids": memories,
                "parent_ids": [INCUMBENT_ID, *memories],
                "changed_field": "filing_evidence_quality_gate",
                "quality_metric": metric,
                "minimum_quality": threshold,
                "support_observation": "Reused-panel mean strictly exceeds 3.32.",
                "refute_observation": "Reused-panel mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16:
        raise AssertionError("Sixteen level-ten recipes required")
    if {parent for row in rows for parent in row["memory_parent_ids"]} != set(MEMORY_PARENTS):
        raise AssertionError("Level ten must use all selected level-nine memory parents")
    if any(len(row["parent_ids"]) > 3 for row in rows):
        raise AssertionError("At most three lineage parents allowed")
    if len({digest({"metric": row["quality_metric"],
                    "minimum": row["minimum_quality"]}) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-ten recipes required")
    return rows


def _quality(packet):
    if not isinstance(packet, dict) or not isinstance(packet.get("events"), list):
        raise ValueError("Packet events required")
    facts = packet.get("facts")
    if not isinstance(facts, dict) or not isinstance(facts.get("historical_observations"), list):
        raise ValueError("Packet historical observations required")
    filings = set()
    for event in packet["events"]:
        if not isinstance(event, dict) or not isinstance(event.get("filing_sha256"), str):
            raise ValueError("Each public event requires a filing SHA-256")
        filings.add(event["filing_sha256"])
    event_count = len(packet["events"])
    historical_count = len(facts["historical_observations"])
    return {
        "event_count": event_count,
        "distinct_filing_count": len(filings),
        "historical_observation_count": historical_count,
        "total_public_record_count": event_count + historical_count,
    }


def apply_quality_gate(root_predictions, incumbent_predictions, packets, spec):
    """Keep a 3.32 correction only when its filing packet passes the gate."""
    if root_predictions.keys() != incumbent_predictions.keys() or root_predictions.keys() != packets.keys():
        raise ValueError("Issuer identifiers differ")
    metric = spec["quality_metric"]
    minimum = spec["minimum_quality"]
    if metric not in {
        "event_count", "distinct_filing_count", "historical_observation_count",
        "total_public_record_count",
    } or type(minimum) is not int or minimum < 0:
        raise ValueError("Known metric and nonnegative integer threshold required")
    result = {}
    for issuer, incumbent in incumbent_predictions.items():
        root = {row["target_id"]: row for row in root_predictions[issuer]["predictions"]}
        current = {row["target_id"]: row for row in incumbent["predictions"]}
        if set(root) != set(current) or set(root) != set(packets[issuer]):
            raise ValueError(f"Target identifiers differ for {issuer}")
        rows = []
        for target in sorted(current):
            source = current[target] if _quality(packets[issuer][target])[metric] >= minimum else root[target]
            rows.append({"target_id": target, "predicted_value": source["predicted_value"]})
        result[issuer] = {"predictions": rows}
    return result


def run(package, bundle, level2, level9, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level2 = Path(level2).resolve()
    level9 = Path(level9).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    prior = json.loads((level9 / "result.json").read_text())
    if (prior["selected_node_ids"] != list(MEMORY_PARENTS)
            or prior["prediction_champion_id"] != INCUMBENT_ID
            or D(prior["best_score"]["mean"]) != INCUMBENT_MEAN):
        raise ValueError("Exact completed level-nine result required")
    level9_manifest_sha = hashlib.sha256((level9 / "manifest.json").read_bytes()).hexdigest()

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        root_predictions = coauthor.baseline(package / "search-predictions.json", panel)
        root_scores = coauthor.scores(bundle, root_predictions)
        incumbent = json.loads((level2 / f"candidates/{INCUMBENT_ID}.json").read_text())
        incumbent_scores = coauthor.scores(bundle, incumbent)
        packets = coauthor.read(package / "filing-packets.json")
    finally:
        sys.path.pop(0)
    if sum(root_scores.values()) / D(25) != D("3.30"):
        raise ValueError("Expected verified 3.30 root")
    if sum(incumbent_scores.values()) / D(25) != INCUMBENT_MEAN:
        raise ValueError("Expected frozen 3.32 incumbent")

    specs = level10_specs()
    prescore_binding = _write(output, "pre-score-lock.json", {
        "schema": LEVEL10_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level9_manifest_sha256": level9_manifest_sha,
        "prediction_parent": {"node_id": INCUMBENT_ID, "mean": "3.32"},
        "memory_parents": list(MEMORY_PARENTS),
        "changed_component": "filing_evidence_quality_gate",
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_quality_gate(root_predictions, incumbent, packets, spec)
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
            "schema": LEVEL10_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest({"metric": spec["quality_metric"],
                                      "minimum": spec["minimum_quality"]}),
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
    memory_binding = _write(output, "memory/shared-memory-level11.json", {
        "schema": LEVEL10_SCHEMA,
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
        "schema": LEVEL10_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level9_manifest_sha256": level9_manifest_sha,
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
            "minimum_quality", "changed_field", "candidate", "evidence", "score"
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
        "schema": LEVEL10_SCHEMA,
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
    parser.add_argument("--level9", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level2, args.level9,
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
