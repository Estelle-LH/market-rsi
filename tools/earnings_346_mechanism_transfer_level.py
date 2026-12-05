#!/usr/bin/env python3
"""Evaluate sixteen frozen one-target mechanisms on an exact continuous parent."""

from __future__ import annotations

import argparse
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import tempfile

from earnings_300_to_330_bridge import (
    _canonical,
    _prediction_map,
    _read,
    _score_pair,
    _set_prediction,
    _sha,
)


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def anchors(artifact_root: Path, chain_path: Path, published_path: Path):
    chain = _read(chain_path)
    result = {node["stage"]: _read(artifact_root / node["path"])
              for node in chain["nodes"]}
    result["root352"] = _read(published_path)["installments"]
    return result


def validate_plan(plan):
    if plan.get("schema") not in {
            "earnings_continuous346_transfer_plan_v1",
            "earnings_continuous_transfer_plan_v2"}:
        raise ValueError("Unknown plan schema")
    children = plan.get("children")
    if not isinstance(children, list) or len(children) != 16:
        raise ValueError("Exactly sixteen children required")
    if len({row["child_id"] for row in children}) != 16:
        raise ValueError("Distinct child IDs required")
    if len({row["mechanism_family"] for row in children}) != 16:
        raise ValueError("Distinct mechanism families required")
    return plan


def transfer_delta(parent, anchor, source):
    before = _prediction_map(anchor)
    after = _prediction_map(source)
    changes = [(key, before[key], after[key]) for key in before if before[key] != after[key]]
    if len(changes) != 1:
        raise ValueError("Each source candidate must contain exactly one frozen target delta")
    (company, target), source_parent_value, candidate_value = changes[0]
    child = deepcopy(parent)
    composition_parent_value = _prediction_map(parent)[(company, target)]
    _set_prediction(child, company, target, candidate_value)
    return child, {
        "company_id": company,
        "target_id": target,
        "source_parent_value": source_parent_value,
        "composition_parent_value": composition_parent_value,
        "candidate_value": candidate_value,
    }


def run(*, plan_path: Path, parent_path: Path, artifact_root: Path,
        chain_path: Path, published_path: Path, package: Path, bundle: Path,
        candidate_output: Path | None = None):
    plan = validate_plan(_read(plan_path))
    parent = _read(parent_path)
    if _sha(parent) != plan["parent"]["sha256"]:
        raise ValueError("Continuous parent hash differs")
    source_anchors = anchors(artifact_root, chain_path, published_path)
    outcomes = []
    candidates = {}
    with tempfile.TemporaryDirectory(prefix="earnings-continuous-transfer-") as raw:
        workspace = Path(raw)
        for row in plan["children"]:
            source_path = artifact_root / row["source_candidate_path"]
            if file_sha(source_path) != row["source_candidate_sha256"]:
                raise ValueError(f"Source candidate hash differs: {row['child_id']}")
            child, delta = transfer_delta(parent, source_anchors[row["source_anchor"]],
                                          _read(source_path))
            score = _score_pair(label=row["child_id"], parent=parent, child=child,
                                package=package, bundle=bundle, workspace=workspace)
            outcomes.append({
                "child_id": row["child_id"],
                "mechanism_family": row["mechanism_family"],
                "company_id": delta["company_id"],
                "target_id": delta["target_id"],
                "candidate_sha256": _sha(child),
                "points": str(score["candidate_points"]),
                "mean": str(score["candidate_mean"]),
                "delta_mean": str(score["mean_change"]),
                "companies": score["companies"],
            })
            candidates[row["child_id"]] = child
    ranked = sorted(outcomes, key=lambda row: (-Decimal(row["points"]), row["child_id"]))
    best = ranked[0]
    advance = Decimal(best["mean"]) > Decimal(plan["parent"]["mean"])
    champion = candidates[best["child_id"]] if advance else parent
    if candidate_output is not None:
        candidate_output.parent.mkdir(parents=True, exist_ok=True)
        with candidate_output.open("xb") as handle:
            handle.write(_canonical(champion))
    distribution = {}
    for row in outcomes:
        distribution[row["mean"]] = distribution.get(row["mean"], 0) + 1
    return {
        "schema": ("earnings_continuous346_transfer_result_v1"
                   if plan["schema"] == "earnings_continuous346_transfer_plan_v1"
                   else "earnings_continuous_transfer_result_v2"),
        "status": "COMPLETE",
        "parent": plan["parent"],
        "children_evaluated": 16,
        "score_distribution": distribution,
        "best_child": best,
        "prediction_decision": "ADVANCE" if advance else "RETAIN_PARENT",
        "prediction_champion_sha256": _sha(champion),
        "selected_node_ids": [row["child_id"] for row in ranked[:3]],
        "outcomes": outcomes,
        "provider_calls": 0,
        "cost_nano_usd": 0,
        "heldout_opened": False,
        "confirmation_claim": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "parent", "artifact_root", "chain", "published", "package", "bundle"):
        parser.add_argument("--" + name.replace("_", "-"), type=Path, required=True)
    parser.add_argument("--candidate-output", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(
        plan_path=args.plan.resolve(), parent_path=args.parent.resolve(),
        artifact_root=args.artifact_root.resolve(), chain_path=args.chain.resolve(),
        published_path=args.published.resolve(), package=args.package.resolve(),
        bundle=args.bundle.resolve(),
        candidate_output=args.candidate_output.resolve() if args.candidate_output else None,
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
