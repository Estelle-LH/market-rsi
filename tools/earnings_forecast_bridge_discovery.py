#!/usr/bin/env python3
"""Evaluate frozen public forecast-bridge branches on the Discovery panel."""

from __future__ import annotations

import argparse
from decimal import Decimal
import hashlib
import importlib
import json
from pathlib import Path
import sys

from earnings_public_forecast_candidates import build_forecast_candidates


SCHEMA = "round18_forecast_bridge_discovery_v1"
PARENT_SHA256 = "b6dbb70ac59b4eeac36935de0b990ed0b3e69f2c49036ae22e28f257e3309286"
POLICIES = {
    "level35-child-01": ("management_guidance",),
    "level35-child-02": ("seasonal_bridge",),
    "level35-child-03": ("growth_adjusted_bridge",),
    "level35-child-04": ("management_guidance", "seasonal_bridge"),
    "level35-child-05": ("management_guidance", "growth_adjusted_bridge"),
}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False).encode() + b"\n"
    path.write_bytes(raw)
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}


def _values(record):
    return {row["target_id"]: str(row["predicted_value"])
            for row in record["predictions"]}


def apply_policy(packets, parent, mechanisms):
    if tuple(mechanisms) not in set(POLICIES.values()):
        raise ValueError("Frozen forecast-bridge mechanism set required")
    result, audit = {}, {}
    for cik, parent_record in parent.items():
        values = _values(parent_record)
        rows, company_audit = [], {}
        for target_id in sorted(values):
            packet = packets[cik][target_id]
            candidates = build_forecast_candidates(
                question=packet["standard"], packet=packet)
            allowed = []
            for row in candidates:
                if row["mechanism"] not in mechanisms:
                    continue
                if (row["mechanism"].endswith("_bridge")
                        and isinstance(packet.get("bridge"), dict)
                        and "cash_flow_presentation" in packet["bridge"]):
                    continue
                allowed.append(row)
            chosen = allowed[0] if allowed else None
            value = chosen["value"] if chosen is not None else values[target_id]
            rows.append({"target_id": target_id, "predicted_value": value})
            company_audit[target_id] = {
                "parent": values[target_id],
                "candidate_count": len(candidates),
                "eligible_count": len(allowed),
                "selected_mechanism": chosen["mechanism"] if chosen else None,
                "selected_value": value,
                "changed": value != values[target_id],
            }
        result[cik] = {"predictions": rows}
        audit[cik] = company_audit
    return result, audit


def _score_summary(parent_scores, scores, parent, candidate):
    points = sum(scores.values())
    parent_points = sum(parent_scores.values())
    changed = sum(
        _values(parent[cik])[target] != _values(candidate[cik])[target]
        for cik in parent for target in _values(parent[cik]))
    improved = sum(scores[cik] > parent_scores[cik] for cik in scores)
    harmed = sum(scores[cik] < parent_scores[cik] for cik in scores)
    return {
        "points": format(points, "f"),
        "mean": format(points / Decimal(len(scores)), "f"),
        "delta_points": format(points - parent_points, "f"),
        "changed_targets": changed,
        "improved_companies": improved,
        "harmed_companies": harmed,
        "tied_companies": len(scores) - improved - harmed,
    }


def _validate_proposal(value, parent_sha):
    expected = [{"node_id": node, "mechanisms": list(mechanisms)}
                for node, mechanisms in POLICIES.items()]
    if (value.get("schema") != "round18_public_forecast_bridge_discovery_v1"
            or value.get("status") != "FROZEN_BEFORE_DISCOVERY_SCORE"
            or value.get("active_prediction_parent", {}).get("candidate_sha256") != parent_sha
            or value.get("children") != expected
            or value.get("controls", {}).get("heldout_opened") is not False
            or value.get("controls", {}).get("branches_frozen_before_scoring") is not True):
        raise ValueError("Exact frozen forecast-bridge proposal required")


def run(package, bundle, parent_path, proposal_path, output, source_commit):
    package, bundle, parent_path, proposal_path, output = map(
        lambda value: Path(value).resolve(),
        (package, bundle, parent_path, proposal_path, output))
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    if _sha(parent_path) != PARENT_SHA256:
        raise ValueError("Exact 3.80 parent required")
    parent = json.loads(parent_path.read_text())
    packets = json.loads((package / "filing-packets.json").read_text())
    fixed = json.loads((package / "fixed-inputs.json").read_text())["companies"]
    if len(parent) != 25 or set(parent) != set(packets) or set(parent) != set(fixed):
        raise ValueError("Exact 25-company panel required")
    proposal = json.loads(proposal_path.read_text())
    _validate_proposal(proposal, _sha(parent_path))

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        if sum(parent_scores.values()) / Decimal(25) != Decimal("3.80"):
            raise ValueError("Expected 3.80 Discovery parent")
        output.mkdir(parents=True, exist_ok=True)
        outcomes = []
        for node_id, mechanisms in POLICIES.items():
            candidate, audit = apply_policy(packets, parent, mechanisms)
            candidate_binding = _write(output / "candidates" / f"{node_id}.json", candidate)
            audit_binding = _write(output / "audits" / f"{node_id}.json", audit)
            scores = coauthor.scores(bundle, candidate)
            outcomes.append({
                "node_id": node_id,
                "mechanisms": list(mechanisms),
                "candidate": candidate_binding,
                "audit": audit_binding,
                "score": _score_summary(parent_scores, scores, parent, candidate),
            })
    finally:
        if sys.path and sys.path[0] == str(package):
            sys.path.pop(0)
    best = min(outcomes, key=lambda row: (-Decimal(row["score"]["mean"]), row["node_id"]))
    advance = Decimal(best["score"]["mean"]) > Decimal("3.80")
    result = {
        "schema": SCHEMA,
        "stage": "discovery_complete",
        "source_commit": source_commit,
        "proposal": {"path": str(proposal_path), "sha256": _sha(proposal_path)},
        "parent": {"id": "advisor352-full-discovery@3.80", "mean": "3.80",
                   "candidate_sha256": PARENT_SHA256},
        "children_evaluated": len(outcomes),
        "outcomes": outcomes,
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": best["node_id"] if advance else "advisor352-full-discovery@3.80",
        "decision": "advance_discovery" if advance else "retain_parent",
        "evaluation_scope": "reused_25_company_125_target_discovery",
        "heldout_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    }
    _write(output / "result.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("package", "bundle", "parent", "proposal", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.parent, args.proposal,
                 args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "best_node_id", "best_score",
        "prediction_champion_id", "decision", "provider_calls", "cost_nano_usd")},
        sort_keys=True))


if __name__ == "__main__":
    main()
