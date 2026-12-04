#!/usr/bin/env python3
"""Score one frozen family-consensus public-bridge child."""

from __future__ import annotations

import argparse
from decimal import Decimal
import hashlib
import importlib
import json
from pathlib import Path
import sys

from earnings_forecast_bridge_discovery import _score_summary
from earnings_forecast_consensus_gate import apply_consensus_gate


PARENT_SHA256 = "b6dbb70ac59b4eeac36935de0b990ed0b3e69f2c49036ae22e28f257e3309286"


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, indent=2, sort_keys=True).encode() + b"\n"
    path.write_bytes(raw)
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()}


def run(package, bundle, parent_path, proposal_path, output, source_commit):
    package, bundle, parent_path, proposal_path, output = map(
        lambda value: Path(value).resolve(),
        (package, bundle, parent_path, proposal_path, output))
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output must be absent or empty")
    if _sha(parent_path) != PARENT_SHA256:
        raise ValueError("Exact 3.80 parent required")
    proposal = json.loads(proposal_path.read_text())
    if (proposal.get("status") != "FROZEN_BEFORE_DISCOVERY_SCORE"
            or proposal.get("mechanism", {}).get("eligible_candidates_before_score") != 2
            or proposal.get("controls", {}).get("heldout_opened") is not False):
        raise ValueError("Exact frozen consensus proposal required")
    parent = json.loads(parent_path.read_text())
    packets = json.loads((package / "filing-packets.json").read_text())
    fixed = json.loads((package / "fixed-inputs.json").read_text())["companies"]
    candidate, audit = apply_consensus_gate(packets, fixed, parent)
    changed = sum(row["changed"] for company in audit.values() for row in company.values())
    if changed != 2:
        raise ValueError("Exact two-candidate pre-score gate required")
    output.mkdir(parents=True, exist_ok=True)
    candidate_binding = _write(output / "candidate.json", candidate)
    audit_binding = _write(output / "audit.json", audit)
    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        parent_scores = coauthor.scores(bundle, parent)
        scores = coauthor.scores(bundle, candidate)
    finally:
        if sys.path and sys.path[0] == str(package): sys.path.pop(0)
    score = _score_summary(parent_scores, scores, parent, candidate)
    advance = Decimal(score["mean"]) > Decimal("3.80")
    result = {
        "schema": "round18_forecast_consensus_discovery_v1",
        "stage": "discovery_complete",
        "source_commit": source_commit,
        "proposal": {"path": str(proposal_path), "sha256": _sha(proposal_path)},
        "parent": {"id": "advisor352-full-discovery@3.80", "mean": "3.80",
                   "candidate_sha256": PARENT_SHA256},
        "node_id": "level36-family-consensus-bridge",
        "candidate": candidate_binding,
        "audit": audit_binding,
        "score": score,
        "prediction_champion_id": "level36-family-consensus-bridge" if advance else "advisor352-full-discovery@3.80",
        "decision": "advance_discovery" if advance else "retain_parent_and_archive_rule",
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
    print(json.dumps({"node_id": result["node_id"], "score": result["score"],
                      "decision": result["decision"], "provider_calls": 0,
                      "cost_nano_usd": 0}, sort_keys=True))


if __name__ == "__main__":
    main()
