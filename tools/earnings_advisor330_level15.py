"""Run a 16-child shrinkage Discovery from one fresh evidence candidate.

The fresh candidate is an observed losing branch, not a new parent.  Children
are declared before target-level scoring and differ only in how much of that
candidate's revision is applied to the frozen 3.32 parent.
"""

from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _select, _write, digest, tolerance


LEVEL15_SCHEMA = "advisor330_discovery_level15_v1"
FAMILIES = {
    "global_shrinkage": ("0.125", "0.25", "0.5", "0.75"),
    "largest_delta_topk": (1, 2, 3, 4),
    "smallest_delta_topk": (1, 2, 3, 4),
    "normalized_delta_clip": ("0.125", "0.25", "0.5", "1"),
}


def level15_specs():
    rows = []
    for family, values in FAMILIES.items():
        for value in values:
            rows.append({
                "node_id": f"advisor330-l15-child-{len(rows):02d}",
                "name": f"fresh-{family}-{str(value).replace('.', '')}",
                "mechanism_family": family,
                "parameter": value,
                "hypothesis": (
                    f"Applying the fresh evidence revision with {family}={value} "
                    "improves the frozen 3.32 parent."
                ),
                "support_observation": "Discovery mean strictly exceeds 3.32.",
                "refute_observation": "Discovery mean does not strictly exceed 3.32.",
            })
    counts = Counter(row["mechanism_family"] for row in rows)
    if len(rows) != 16 or set(counts.values()) != {4}:
        raise AssertionError("Sixteen balanced level-fifteen recipes required")
    if len({digest({"family": row["mechanism_family"], "value": row["parameter"]})
            for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-fifteen recipes required")
    return rows


def _prediction_map(record):
    rows = record.get("predictions")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Nonempty prediction rows required")
    result = {}
    for row in rows:
        if set(row) != {"target_id", "predicted_value"} or row["target_id"] in result:
            raise ValueError("Exact distinct prediction rows required")
        result[row["target_id"]] = D(str(row["predicted_value"]))
    return result


def apply_fresh_policy(companies, parent, fresh, spec):
    if not (companies.keys() == parent.keys() == fresh.keys()):
        raise ValueError("Issuer identifiers differ")
    family = spec["mechanism_family"]
    if family not in FAMILIES or spec["parameter"] not in FAMILIES[family]:
        raise ValueError("Unknown level-fifteen recipe")
    result = {}
    for issuer, parent_record in parent.items():
        parent_values = _prediction_map(parent_record)
        fresh_values = _prediction_map(fresh[issuer])
        if parent_values.keys() != fresh_values.keys() or parent_values.keys() != companies[issuer].keys():
            raise ValueError(f"Target identifiers differ for {issuer}")
        ranked = []
        for target_id, current in parent_values.items():
            radius = tolerance(current, companies[issuer][target_id]["kind"])
            if radius <= 0:
                raise ValueError("Positive target tolerance required")
            delta = fresh_values[target_id] - current
            ranked.append((abs(delta) / radius, target_id, delta, radius))
        changed = [row for row in ranked if row[2] != 0]
        selected = set()
        if family == "largest_delta_topk":
            selected = {row[1] for row in sorted(changed, key=lambda row: (-row[0], row[1]))[:spec["parameter"]]}
        elif family == "smallest_delta_topk":
            selected = {row[1] for row in sorted(changed, key=lambda row: (row[0], row[1]))[:spec["parameter"]]}

        rows = []
        for _ratio, target_id, delta, radius in ranked:
            if family == "global_shrinkage":
                move = D(spec["parameter"]) * delta
            elif family in {"largest_delta_topk", "smallest_delta_topk"}:
                move = D("0.5") * delta if target_id in selected else D(0)
            else:
                limit = D(spec["parameter"]) * radius
                move = max(-limit, min(limit, delta))
            rows.append({
                "target_id": target_id,
                "predicted_value": format(parent_values[target_id] + move, "f"),
            })
        result[issuer] = {"predictions": rows}
    return result


def _score_summary(parent_scores, scores, parent_predictions, predictions):
    counts = Counter("higher" if scores[key] > parent_scores[key]
                     else "lower" if scores[key] < parent_scores[key] else "tied"
                     for key in scores)
    points, parent_points = sum(scores.values()), sum(parent_scores.values())
    changed = 0
    for issuer, record in parent_predictions.items():
        values = _prediction_map(predictions[issuer])
        changed += sum(D(str(row["predicted_value"])) != values[row["target_id"]]
                       for row in record["predictions"])
    return {
        "points": str(points), "mean": str(points / D(25)),
        "delta_points_vs_parent": str(points - parent_points),
        "delta_mean_vs_parent": str((points - parent_points) / D(25)),
        "changed_targets_vs_parent": changed,
        "companies": {key: counts.get(key, 0) for key in ("higher", "lower", "tied")},
    }


def _proposal_matches(proposal, specs, parent_sha256, fresh_sha256, fresh_plan_sha256):
    if proposal.get("parent_sha256") != parent_sha256:
        raise ValueError("Proposal parent differs")
    if proposal.get("fresh_candidate_sha256") != fresh_sha256:
        raise ValueError("Proposal fresh candidate differs")
    if proposal.get("fresh_plan_sha256") != fresh_plan_sha256:
        raise ValueError("Proposal fresh plan differs")
    expected = [(row["node_id"], row["mechanism_family"], row["parameter"]) for row in specs]
    actual = [(row.get("node_id"), row.get("mechanism_family"), row.get("parameter"))
              for row in proposal.get("children", [])]
    if actual != expected:
        raise ValueError("Proposal children differ from executable specifications")


def run(package, bundle, parent_path, fresh_path, fresh_plan_path,
        proposal_path, output, source_commit):
    package, bundle, parent_path, fresh_path, fresh_plan_path, proposal_path, output = map(
        lambda path: Path(path).resolve(),
        (package, bundle, parent_path, fresh_path, fresh_plan_path, proposal_path, output))
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    parent_sha256 = hashlib.sha256(parent_path.read_bytes()).hexdigest()
    fresh_sha256 = hashlib.sha256(fresh_path.read_bytes()).hexdigest()
    fresh_plan_sha256 = hashlib.sha256(fresh_plan_path.read_bytes()).hexdigest()
    parent = json.loads(parent_path.read_text())
    fresh = json.loads(fresh_path.read_text())
    fresh_plan = json.loads(fresh_plan_path.read_text())
    if (fresh_plan.get("status") != "PREPARED_NOT_LAUNCHED"
            or fresh_plan.get("heldout_opened") is not False
            or fresh_plan.get("candidate_parent_sha256") != parent_sha256):
        raise ValueError("Fresh evidence plan does not bind the frozen parent")
    specs = level15_specs()
    proposal = json.loads(proposal_path.read_text())
    _proposal_matches(proposal, specs, parent_sha256, fresh_sha256, fresh_plan_sha256)

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        parent_scores = coauthor.scores(bundle, parent)
        fresh_scores = coauthor.scores(bundle, fresh)
    finally:
        sys.path.pop(0)
    if sum(parent_scores.values()) / D(25) != D("3.32"):
        raise ValueError("Expected verified 3.32 parent")
    if sum(fresh_scores.values()) / D(25) != D("3.28"):
        raise ValueError("Expected observed 3.28 fresh branch")

    pre_score = _write(output, "pre-score-lock.json", {
        "schema": LEVEL15_SCHEMA, "stage": "pre_score_lock",
        "source_commit": source_commit,
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "parent": {"sha256": parent_sha256, "mean": "3.32"},
        "fresh_negative_evidence": {"sha256": fresh_sha256, "mean": "3.28",
                                    "plan_sha256": fresh_plan_sha256},
        "children": specs, "evaluation_scope": "reused_panel_discovery",
        "api_calls": 0, "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_fresh_policy(panel, parent, fresh, spec)
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, parent, predictions)
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL15_SCHEMA, "stage": "terminal_discovery_score",
            "node_id": spec["node_id"], "mechanism_family": spec["mechanism_family"],
            "parameter": spec["parameter"], "candidate": candidate, "score": score,
            "evaluation_scope": "reused_panel_discovery", "api_calls": 0,
            "cost_nano_usd": 0, "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence, "score": score})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    champion = best["node_id"] if D(best["score"]["mean"]) > D("3.32") else "advisor330-l2-child-00"
    memory = _write(output, "memory/shared-memory-level16.json", {
        "schema": LEVEL15_SCHEMA, "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"], "mechanism_family": row["mechanism_family"],
            "parameter": row["parameter"], "score": row["score"],
            "decision": ("advance_discovery_branch" if D(row["score"]["mean"]) > D("3.32")
                         else "retain_for_diagnosis"),
        } for row in selected],
        "fresh_branch_lesson": (
            "The full fresh revision changed 51/125 targets and scored 3.28 versus the 3.32 parent; "
            "retain only prospectively declared shrinkage evidence."
        ),
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": LEVEL15_SCHEMA, "stage": "level_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score,
        "parent": {"node_id": "advisor330-l2-child-00", "mean": "3.32", "points": "83.0"},
        "fresh_negative_evidence": {"mean": "3.28", "points": "82.0",
                                    "candidate_sha256": fresh_sha256},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"], "best_score": best["score"],
        "prediction_champion_id": champion, "shared_memory": memory,
        "outcomes": outcomes, "evaluation_scope": "reused_panel_discovery",
        "confirmation_claim": False, "api_calls": 0, "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix()
                   for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {
        "schema": LEVEL15_SCHEMA, "stage": "manifest",
        "files": [{"path": name,
                   "sha256": hashlib.sha256((output / name).read_bytes()).hexdigest()}
                  for name in files],
    })
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent", "fresh", "fresh_plan",
                 "proposal", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent, args.fresh, args.fresh_plan,
                 args.proposal, args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "best_node_id", "best_score",
        "prediction_champion_id", "api_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()
