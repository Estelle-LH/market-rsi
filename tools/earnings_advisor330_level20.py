"""Test evidence-conditioned revision magnitude on the level-19 live forecasts.

The paid amount-consistency run changed 44 predictions but no target score.
This zero-provider-call Discovery predeclares a 4x4 factorial that asks whether
larger moves can cross a scoring boundary when restricted by public evidence.
"""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
from statistics import median
import sys

from earnings_advisor330_discovery import (
    ROOT_POLICY, _score_summary, _select, _write, apply_policy, digest,
)
from earnings_advisor330_level16 import company_ids_from_plan, load_fresh_revisions


LEVEL20_SCHEMA = "advisor330_discovery_level20_v1"
SCALES = ("1.5", "2", "3", "4")
GATES = ("amount_only", "direction_agreement", "novelty_050", "direction_and_novelty_050")


def level20_specs():
    rows = []
    for gate in GATES:
        for scale in SCALES:
            policy = deepcopy(ROOT_POLICY)
            policy["gain_scale"] = scale
            rows.append({
                "node_id": f"advisor330-l20-child-{len(rows):02d}",
                "name": f"live-amount-{gate}-scale-{scale.replace('.', '')}",
                "mechanism_family": gate,
                "gain_scale": scale,
                "policy": policy,
                "hypothesis": (
                    f"Applying the level-19 live amount revision at {scale}x only when "
                    f"{gate} holds crosses a score boundary without reducing the 3.32 parent."
                ),
                "support_observation": "Discovery mean strictly exceeds 3.32.",
                "refute_observation": "Discovery mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16 or len({(row["mechanism_family"], row["gain_scale"])
                               for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-twenty recipes required")
    return rows


def _novelty_share(facts):
    coverage = D(0)
    novelty = D(0)
    for evidence in facts["candidate_rows"]:
        weight = D(str(evidence["weight"]))
        missing = D(str(evidence["previously_uncaptured"]))
        if weight <= 0 or not D(0) <= missing <= D(1) or type(evidence["opened"]) is not bool:
            raise ValueError("Invalid evidence row")
        if evidence["opened"]:
            coverage += weight
            novelty += weight * missing
    return novelty / coverage if coverage else D(0)


def _direction_agrees(target, current, facts):
    centers = [median(D(str(value)) for value in draws)
               for draws in target["families"].values()]
    family_delta = median(centers) - current
    fresh_delta = D(str(facts["fresh_point"])) - D(str(facts["shown_point"]))
    return fresh_delta * family_delta > 0


def apply_level20_policy(companies, parent, revisions, spec):
    if spec["mechanism_family"] not in GATES or spec["gain_scale"] not in SCALES:
        raise ValueError("Unknown level-twenty recipe")
    revised = apply_policy(companies, parent, revisions, spec["policy"])
    result = {}
    for cik, parent_record in parent.items():
        parent_values = {row["target_id"]: D(str(row["predicted_value"]))
                         for row in parent_record["predictions"]}
        revised_values = {row["target_id"]: row["predicted_value"]
                          for row in revised[cik]["predictions"]}
        if parent_values.keys() != revised_values.keys() or parent_values.keys() != companies[cik].keys():
            raise ValueError(f"Target identifiers differ for {cik}")
        rows = []
        for row in parent_record["predictions"]:
            target_id = row["target_id"]
            target = companies[cik][target_id]
            facts = revisions[cik][target_id]
            amount = target["kind"] == "amount"
            direction = _direction_agrees(target, parent_values[target_id], facts)
            novel = _novelty_share(facts) >= D("0.5")
            allowed = {
                "amount_only": amount,
                "direction_agreement": amount and direction,
                "novelty_050": amount and novel,
                "direction_and_novelty_050": amount and direction and novel,
            }[spec["mechanism_family"]]
            rows.append({
                "target_id": target_id,
                "predicted_value": revised_values[target_id] if allowed else row["predicted_value"],
            })
        result[cik] = {"predictions": rows}
    return result


def _proposal_matches(proposal, specs, bindings):
    for key, expected in bindings.items():
        if proposal.get(key) != expected:
            raise ValueError(f"Proposal {key} differs")
    expected = [(row["node_id"], row["mechanism_family"], row["gain_scale"],
                 digest(row["policy"])) for row in specs]
    actual = [(row.get("node_id"), row.get("mechanism_family"), row.get("gain_scale"),
               row.get("policy_sha256")) for row in proposal.get("children", [])]
    if actual != expected:
        raise ValueError("Proposal children differ from executable specifications")


def run(package, bundle, parent_path, live_path, live_plan_path,
        proposal_path, output, source_commit):
    package, bundle, parent_path, live_path, live_plan_path, proposal_path, output = map(
        lambda path: Path(path).resolve(),
        (package, bundle, parent_path, live_path, live_plan_path, proposal_path, output))
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    parent_raw, live_raw, plan_raw = (path.read_bytes()
                                      for path in (parent_path, live_path, live_plan_path))
    parent_sha256, live_sha256, plan_sha256 = (
        hashlib.sha256(raw).hexdigest() for raw in (parent_raw, live_raw, plan_raw))
    parent, live, plan = map(json.loads, (parent_raw, live_raw, plan_raw))
    if (plan.get("status") != "PREPARED_NOT_LAUNCHED"
            or plan.get("heldout_opened") is not False
            or plan.get("candidate_parent_sha256") != parent_sha256
            or plan.get("research_profile") != "amount_consistency_v1"):
        raise ValueError("Exact completed level-nineteen plan binding required")
    company_ids = company_ids_from_plan(plan)
    if set(company_ids) != set(parent) or set(live) != set(parent):
        raise ValueError("Exact 25-company panel required")
    revisions, audit_bindings = load_fresh_revisions(plan["output_root"], company_ids)
    specs = level20_specs()
    _proposal_matches(json.loads(proposal_path.read_text()), specs, {
        "parent_sha256": parent_sha256,
        "live_candidate_sha256": live_sha256,
        "live_plan_sha256": plan_sha256,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        parent_scores = coauthor.scores(bundle, parent)
        live_scores = coauthor.scores(bundle, live)
    finally:
        sys.path.pop(0)
    if sum(parent_scores.values()) / D(25) != D("3.32"):
        raise ValueError("Expected verified 3.32 parent")
    if live_scores != parent_scores:
        raise ValueError("Expected level-nineteen live candidate to tie every company")
    if digest(apply_policy(panel, parent, revisions, ROOT_POLICY)) != digest(live):
        raise ValueError("Default audit policy does not reconstruct the live candidate")

    pre_score = _write(output, "pre-score-lock.json", {
        "schema": LEVEL20_SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "parent": {"sha256": parent_sha256, "mean": "3.32", "points": "83.0"},
        "live_tie": {"sha256": live_sha256, "mean": "3.32", "points": "83.0",
                     "plan_sha256": plan_sha256},
        "fresh_audits": audit_bindings, "default_reconstruction_verified": True,
        "children": specs, "evaluation_scope": "reused_panel_discovery",
        "api_calls": 0, "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_level20_policy(panel, parent, revisions, spec)
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, parent, predictions)
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL20_SCHEMA, "stage": "terminal_discovery_score",
            "node_id": spec["node_id"], "mechanism_family": spec["mechanism_family"],
            "gain_scale": spec["gain_scale"], "candidate": candidate, "score": score,
            "evaluation_scope": "reused_panel_discovery", "api_calls": 0,
            "cost_nano_usd": 0, "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence, "score": score})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    champion = best["node_id"] if D(best["score"]["mean"]) > D("3.32") else "advisor330-l2-child-00"
    memory = _write(output, "memory/shared-memory-level21.json", {
        "schema": LEVEL20_SCHEMA, "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"], "mechanism_family": row["mechanism_family"],
            "gain_scale": row["gain_scale"], "score": row["score"],
            "decision": ("advance_discovery_branch" if D(row["score"]["mean"]) > D("3.32")
                         else "retain_for_diagnosis"),
        } for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": LEVEL20_SCHEMA, "stage": "level_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score,
        "parent": {"node_id": "advisor330-l2-child-00", "mean": "3.32", "points": "83.0"},
        "live_tie": {"mean": "3.32", "points": "83.0", "candidate_sha256": live_sha256},
        "children_evaluated": 16, "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"], "best_score": best["score"],
        "prediction_champion_id": champion, "shared_memory": memory, "outcomes": outcomes,
        "evaluation_scope": "reused_panel_discovery", "confirmation_claim": False,
        "api_calls": 0, "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix()
                   for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {
        "schema": LEVEL20_SCHEMA, "stage": "manifest",
        "files": [{"path": name,
                   "sha256": hashlib.sha256((output / name).read_bytes()).hexdigest()}
                  for name in files],
    })
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent", "live", "live_plan",
                 "proposal", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent, args.live, args.live_plan,
                 args.proposal, args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "best_node_id", "best_score",
        "prediction_champion_id", "api_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()
