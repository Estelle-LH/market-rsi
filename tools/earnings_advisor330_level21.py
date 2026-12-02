"""Test direct blends of raw level-19 forecasts against the 3.32 parent.

Level twenty showed that increasing the existing evidence-gain scale through
four remained score-neutral.  This level bypasses that gain/cap formula while
retaining predeclared public evidence gates, isolating whether the raw model
forecast contains incremental signal.
"""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _select, _write
from earnings_advisor330_level16 import company_ids_from_plan, load_fresh_revisions
from earnings_advisor330_level20 import GATES, _direction_agrees, _novelty_share


LEVEL21_SCHEMA = "advisor330_discovery_level21_v1"
BLENDS = ("0.25", "0.5", "0.75", "1")


def level21_specs():
    rows = []
    for gate in GATES:
        for blend in BLENDS:
            rows.append({
                "node_id": f"advisor330-l21-child-{len(rows):02d}",
                "name": f"raw-live-{gate}-blend-{blend.replace('.', '')}",
                "mechanism_family": gate,
                "raw_blend": blend,
                "hypothesis": (
                    f"Blending {blend} of the raw level-19 model delta into amount targets "
                    f"only when {gate} holds improves the frozen 3.32 parent."
                ),
                "support_observation": "Discovery mean strictly exceeds 3.32.",
                "refute_observation": "Discovery mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16 or len({(row["mechanism_family"], row["raw_blend"])
                               for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-twenty-one recipes required")
    return rows


def apply_level21_policy(companies, parent, revisions, spec):
    if spec["mechanism_family"] not in GATES or spec["raw_blend"] not in BLENDS:
        raise ValueError("Unknown level-twenty-one recipe")
    blend = D(spec["raw_blend"])
    result = {}
    for cik, parent_record in parent.items():
        rows = []
        for row in parent_record["predictions"]:
            target_id = row["target_id"]
            current = D(str(row["predicted_value"]))
            target = companies[cik][target_id]
            facts = revisions[cik][target_id]
            amount = target["kind"] == "amount"
            direction = _direction_agrees(target, current, facts)
            novel = _novelty_share(facts) >= D("0.5")
            allowed = {
                "amount_only": amount,
                "direction_agreement": amount and direction,
                "novelty_050": amount and novel,
                "direction_and_novelty_050": amount and direction and novel,
            }[spec["mechanism_family"]]
            value = current
            if allowed and facts["original_forecast"]:
                raw_delta = D(str(facts["fresh_point"])) - D(str(facts["shown_point"]))
                value += blend * raw_delta
            rows.append({"target_id": target_id, "predicted_value": format(value, "f")})
        result[cik] = {"predictions": rows}
    return result


def _proposal_matches(proposal, specs, bindings):
    for key, expected in bindings.items():
        if proposal.get(key) != expected:
            raise ValueError(f"Proposal {key} differs")
    expected = [(row["node_id"], row["mechanism_family"], row["raw_blend"])
                for row in specs]
    actual = [(row.get("node_id"), row.get("mechanism_family"), row.get("raw_blend"))
              for row in proposal.get("children", [])]
    if actual != expected:
        raise ValueError("Proposal children differ from executable specifications")


def run(package, bundle, parent_path, live_path, live_plan_path, level20_result_path,
        proposal_path, output, source_commit):
    package, bundle, parent_path, live_path, live_plan_path, level20_result_path, proposal_path, output = map(
        lambda path: Path(path).resolve(),
        (package, bundle, parent_path, live_path, live_plan_path,
         level20_result_path, proposal_path, output))
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    paths = (parent_path, live_path, live_plan_path, level20_result_path)
    raws = tuple(path.read_bytes() for path in paths)
    parent_sha256, live_sha256, plan_sha256, level20_sha256 = (
        hashlib.sha256(raw).hexdigest() for raw in raws)
    parent, live, plan, level20 = map(json.loads, raws)
    if (plan.get("status") != "PREPARED_NOT_LAUNCHED"
            or plan.get("heldout_opened") is not False
            or plan.get("candidate_parent_sha256") != parent_sha256
            or plan.get("research_profile") != "amount_consistency_v1"):
        raise ValueError("Exact completed level-nineteen plan binding required")
    if (level20.get("prediction_champion_id") != "advisor330-l2-child-00"
            or level20.get("best_score", {}).get("mean") != "3.32"):
        raise ValueError("Expected completed level-twenty plateau")
    company_ids = company_ids_from_plan(plan)
    if set(company_ids) != set(parent) or set(live) != set(parent):
        raise ValueError("Exact 25-company panel required")
    revisions, audit_bindings = load_fresh_revisions(plan["output_root"], company_ids)
    specs = level21_specs()
    _proposal_matches(json.loads(proposal_path.read_text()), specs, {
        "parent_sha256": parent_sha256,
        "live_candidate_sha256": live_sha256,
        "live_plan_sha256": plan_sha256,
        "level20_result_sha256": level20_sha256,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        parent_scores = coauthor.scores(bundle, parent)
        live_scores = coauthor.scores(bundle, live)
    finally:
        sys.path.pop(0)
    if sum(parent_scores.values()) / D(25) != D("3.32") or live_scores != parent_scores:
        raise ValueError("Expected verified 3.32 parent and level-nineteen tie")

    pre_score = _write(output, "pre-score-lock.json", {
        "schema": LEVEL21_SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "parent": {"sha256": parent_sha256, "mean": "3.32", "points": "83.0"},
        "live_tie": {"sha256": live_sha256, "mean": "3.32", "points": "83.0",
                     "plan_sha256": plan_sha256},
        "level20_result_sha256": level20_sha256,
        "fresh_audits": audit_bindings, "children": specs,
        "evaluation_scope": "reused_panel_discovery", "api_calls": 0,
        "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_level21_policy(panel, parent, revisions, spec)
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, parent, predictions)
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL21_SCHEMA, "stage": "terminal_discovery_score",
            "node_id": spec["node_id"], "mechanism_family": spec["mechanism_family"],
            "raw_blend": spec["raw_blend"], "candidate": candidate, "score": score,
            "evaluation_scope": "reused_panel_discovery", "api_calls": 0,
            "cost_nano_usd": 0, "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence, "score": score})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    champion = best["node_id"] if D(best["score"]["mean"]) > D("3.32") else "advisor330-l2-child-00"
    memory = _write(output, "memory/shared-memory-level22.json", {
        "schema": LEVEL21_SCHEMA, "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"], "mechanism_family": row["mechanism_family"],
            "raw_blend": row["raw_blend"], "score": row["score"],
            "decision": ("advance_discovery_branch" if D(row["score"]["mean"]) > D("3.32")
                         else "retain_for_diagnosis"),
        } for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": LEVEL21_SCHEMA, "stage": "level_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score,
        "parent": {"node_id": "advisor330-l2-child-00", "mean": "3.32", "points": "83.0"},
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
        "schema": LEVEL21_SCHEMA, "stage": "manifest",
        "files": [{"path": name,
                   "sha256": hashlib.sha256((output / name).read_bytes()).hexdigest()}
                  for name in files],
    })
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent", "live", "live_plan", "level20_result",
                 "proposal", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent, args.live, args.live_plan,
                 args.level20_result, args.proposal, args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "best_node_id", "best_score",
        "prediction_champion_id", "api_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()
