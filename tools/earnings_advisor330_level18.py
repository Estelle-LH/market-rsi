"""Run amount-only fresh-evidence consistency gates from the frozen 3.32 parent."""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _select, _write, apply_policy, tolerance
from earnings_advisor330_level13 import anchor_value
from earnings_advisor330_level16 import company_ids_from_plan, level16_specs, load_fresh_revisions


LEVEL18_SCHEMA = "advisor330_discovery_level18_v1"
ANCHORS = ("original", "public_observations", "document_views_median", "research_variants_median")
GATES = ("direction_agreement", "triple_consensus", "bounded_by_anchor", "strong_anchor")


def level18_specs():
    gain_policy = next(row["policy"] for row in level16_specs()
                       if row["changed_field"] == "gain_scale" and row["changed_value"] == "0.5")
    rows = []
    for gate in GATES:
        for anchor in ANCHORS:
            rows.append({
                "node_id": f"advisor330-l18-child-{len(rows):02d}",
                "name": f"amount-{gate}-{anchor}",
                "mechanism_family": gate,
                "anchor": anchor,
                "quality_policy": gain_policy,
                "hypothesis": (
                    f"Applying gain-scale 0.5 fresh revisions to amount targets only when {gate} "
                    f"holds against {anchor} improves the frozen 3.32 parent."
                ),
                "support_observation": "Discovery mean strictly exceeds 3.32.",
                "refute_observation": "Discovery mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16 or len({(row["mechanism_family"], row["anchor"]) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct amount-consistency recipes required")
    return rows


def _sign(value):
    return D(1) if value > 0 else D(-1) if value < 0 else D(0)


def apply_consistency_gate(companies, parent, revised, revisions, spec):
    if not (companies.keys() == parent.keys() == revised.keys() == revisions.keys()):
        raise ValueError("Issuer identifiers differ")
    result = {}
    for cik, parent_record in parent.items():
        revised_values = {row["target_id"]: D(str(row["predicted_value"]))
                          for row in revised[cik]["predictions"]}
        parent_values = {row["target_id"]: D(str(row["predicted_value"]))
                         for row in parent_record["predictions"]}
        if parent_values.keys() != revised_values.keys() or parent_values.keys() != companies[cik].keys():
            raise ValueError(f"Target identifiers differ for {cik}")
        rows = []
        for row in parent_record["predictions"]:
            target_id = row["target_id"]
            target = companies[cik][target_id]
            current = parent_values[target_id]
            value = current
            if target["kind"] == "amount":
                facts = revisions[cik][target_id]
                fresh_delta = D(str(facts["fresh_point"])) - D(str(facts["shown_point"]))
                anchor_delta = anchor_value(target, spec["anchor"]) - current
                all_delta = anchor_value(target, "all_family_median") - current
                agreement = _sign(fresh_delta) != 0 and _sign(fresh_delta) == _sign(anchor_delta)
                gate = {
                    "direction_agreement": agreement,
                    "triple_consensus": agreement and _sign(fresh_delta) == _sign(all_delta),
                    "bounded_by_anchor": agreement and abs(fresh_delta) <= abs(anchor_delta),
                    "strong_anchor": agreement and abs(anchor_delta) >= tolerance(current, target["kind"]),
                }[spec["mechanism_family"]]
                if gate:
                    value = revised_values[target_id]
            rows.append({"target_id": target_id, "predicted_value": format(value, "f")})
        result[cik] = {"predictions": rows}
    return result


def _proposal_matches(proposal, specs, bindings):
    if any(proposal.get(key) != value for key, value in bindings.items()):
        raise ValueError("Proposal input binding differs")
    expected = [(row["node_id"], row["mechanism_family"], row["anchor"])
                for row in specs]
    actual = [(row.get("node_id"), row.get("mechanism_family"), row.get("anchor"))
              for row in proposal.get("children", [])]
    if actual != expected:
        raise ValueError("Proposal children differ from executable specifications")


def run(package, bundle, parent_path, fresh_path, fresh_plan_path, level17_result_path,
        proposal_path, output, source_commit):
    package, bundle, parent_path, fresh_path, fresh_plan_path, level17_result_path, proposal_path, output = map(
        lambda path: Path(path).resolve(),
        (package, bundle, parent_path, fresh_path, fresh_plan_path,
         level17_result_path, proposal_path, output))
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    paths = (parent_path, fresh_path, fresh_plan_path, level17_result_path)
    raws = tuple(path.read_bytes() for path in paths)
    parent_sha256, fresh_sha256, fresh_plan_sha256, level17_sha256 = (
        hashlib.sha256(raw).hexdigest() for raw in raws)
    parent, fresh, fresh_plan, level17_result = map(json.loads, raws)
    if (fresh_plan.get("status") != "PREPARED_NOT_LAUNCHED"
            or fresh_plan.get("heldout_opened") is not False
            or fresh_plan.get("candidate_parent_sha256") != parent_sha256):
        raise ValueError("Fresh run plan does not bind the frozen parent")
    if (level17_result.get("prediction_champion_id") != "advisor330-l2-child-00"
            or level17_result.get("best_score", {}).get("mean") != "3.32"):
        raise ValueError("Expected completed level-seventeen plateau")
    company_ids = company_ids_from_plan(fresh_plan)
    revisions, audit_bindings = load_fresh_revisions(fresh_plan["output_root"], company_ids)
    specs = level18_specs()
    _proposal_matches(json.loads(proposal_path.read_text()), specs, {
        "parent_sha256": parent_sha256, "fresh_candidate_sha256": fresh_sha256,
        "fresh_plan_sha256": fresh_plan_sha256, "level17_result_sha256": level17_sha256,
    })
    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        parent_scores = coauthor.scores(bundle, parent)
        fresh_scores = coauthor.scores(bundle, fresh)
    finally:
        sys.path.pop(0)
    if sum(parent_scores.values()) / D(25) != D("3.32") or sum(fresh_scores.values()) / D(25) != D("3.28"):
        raise ValueError("Expected verified 3.32 parent and 3.28 fresh branch")

    pre_score = _write(output, "pre-score-lock.json", {
        "schema": LEVEL18_SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "parent": {"sha256": parent_sha256, "mean": "3.32"},
        "fresh_negative_evidence": {"sha256": fresh_sha256, "mean": "3.28",
                                    "plan_sha256": fresh_plan_sha256},
        "level17_result_sha256": level17_sha256, "fresh_audits": audit_bindings,
        "children": specs, "evaluation_scope": "reused_panel_discovery",
        "api_calls": 0, "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        revised = apply_policy(panel, parent, revisions, spec["quality_policy"])
        predictions = apply_consistency_gate(panel, parent, revised, revisions, spec)
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, parent, predictions)
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL18_SCHEMA, "stage": "terminal_discovery_score",
            "node_id": spec["node_id"], "mechanism_family": spec["mechanism_family"],
            "anchor": spec["anchor"], "candidate": candidate, "score": score,
            "evaluation_scope": "reused_panel_discovery", "api_calls": 0,
            "cost_nano_usd": 0, "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence, "score": score})
    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    champion = best["node_id"] if D(best["score"]["mean"]) > D("3.32") else "advisor330-l2-child-00"
    memory = _write(output, "memory/shared-memory-level19.json", {
        "schema": LEVEL18_SCHEMA, "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{"node_id": row["node_id"], "mechanism_family": row["mechanism_family"],
                     "anchor": row["anchor"], "score": row["score"],
                     "decision": ("advance_discovery_branch" if D(row["score"]["mean"]) > D("3.32")
                                  else "retain_for_diagnosis")} for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": LEVEL18_SCHEMA, "stage": "level_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score,
        "parent": {"node_id": "advisor330-l2-child-00", "mean": "3.32", "points": "83.0"},
        "children_evaluated": 16, "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"], "best_score": best["score"],
        "prediction_champion_id": champion, "shared_memory": memory, "outcomes": outcomes,
        "evaluation_scope": "reused_panel_discovery", "confirmation_claim": False,
        "api_calls": 0, "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    files = sorted(path.relative_to(output).as_posix() for path in output.rglob("*") if path.is_file())
    _write(output, "manifest.json", {"schema": LEVEL18_SCHEMA, "stage": "manifest",
        "files": [{"path": name, "sha256": hashlib.sha256((output / name).read_bytes()).hexdigest()}
                  for name in files]})
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent", "fresh", "fresh_plan",
                 "level17_result", "proposal", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent, args.fresh, args.fresh_plan,
                 args.level17_result, args.proposal, args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "best_node_id", "best_score",
        "prediction_champion_id", "api_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()
