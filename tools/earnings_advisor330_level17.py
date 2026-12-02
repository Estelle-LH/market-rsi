"""Run a 4x4 fresh-audit policy by target-kind Discovery factorial."""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import _score_summary, _select, _write, apply_policy, digest
from earnings_advisor330_level16 import company_ids_from_plan, load_fresh_revisions, level16_specs


LEVEL17_SCHEMA = "advisor330_discovery_level17_v1"
QUALITY_FIELDS = (
    ("gain_scale", "0.5"),
    ("prior_buffer", "2"),
    ("cap_multiplier", "1"),
    ("minimum_novelty_share", "0.25"),
)
TARGET_GATES = {
    "amount_only": ("amount",),
    "percentage_only": ("percentage",),
    "sparse_units_only": ("bps", "count", "per_share"),
    "non_amount": ("bps", "count", "per_share", "percentage"),
}


def level17_specs():
    source = {(row["changed_field"], str(row["changed_value"])): row
              for row in level16_specs()}
    rows = []
    for gate_name, kinds in TARGET_GATES.items():
        for field, value in QUALITY_FIELDS:
            base = source[(field, value)]
            rows.append({
                "node_id": f"advisor330-l17-child-{len(rows):02d}",
                "name": f"{gate_name}-{field}-{value.replace('.', '')}",
                "mechanism_family": gate_name,
                "target_kinds": list(kinds),
                "quality_field": field,
                "quality_value": base["changed_value"],
                "quality_policy": base["policy"],
                "hypothesis": (
                    f"Applying fresh audit policy {field}={value} only to {gate_name} "
                    "improves the frozen 3.32 parent."
                ),
                "support_observation": "Discovery mean strictly exceeds 3.32.",
                "refute_observation": "Discovery mean does not strictly exceed 3.32.",
            })
    if len(rows) != 16 or len({digest({"kinds": row["target_kinds"],
                                      "policy": row["quality_policy"]}) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct target-kind factorial recipes required")
    return rows


def apply_kind_gate(companies, parent, revised, allowed_kinds):
    if not (companies.keys() == parent.keys() == revised.keys()):
        raise ValueError("Issuer identifiers differ")
    allowed_kinds = set(allowed_kinds)
    result = {}
    for cik, parent_record in parent.items():
        revised_values = {row["target_id"]: row["predicted_value"]
                          for row in revised[cik]["predictions"]}
        parent_ids = {row["target_id"] for row in parent_record["predictions"]}
        if revised_values.keys() != parent_ids or parent_ids != companies[cik].keys():
            raise ValueError(f"Target identifiers differ for {cik}")
        rows = []
        for row in parent_record["predictions"]:
            target_id = row["target_id"]
            value = (revised_values[target_id]
                     if companies[cik][target_id]["kind"] in allowed_kinds
                     else row["predicted_value"])
            rows.append({"target_id": target_id, "predicted_value": value})
        result[cik] = {"predictions": rows}
    return result


def _proposal_matches(proposal, specs, bindings):
    for key, expected in bindings.items():
        if proposal.get(key) != expected:
            raise ValueError(f"Proposal {key} differs")
    expected = [(row["node_id"], row["mechanism_family"], row["target_kinds"],
                 row["quality_field"], row["quality_value"], digest(row["quality_policy"]))
                for row in specs]
    actual = [(row.get("node_id"), row.get("mechanism_family"), row.get("target_kinds"),
               row.get("quality_field"), row.get("quality_value"), row.get("policy_sha256"))
              for row in proposal.get("children", [])]
    if actual != expected:
        raise ValueError("Proposal children differ from executable specifications")


def run(package, bundle, parent_path, fresh_path, fresh_plan_path, level16_result_path,
        proposal_path, output, source_commit):
    package, bundle, parent_path, fresh_path, fresh_plan_path, level16_result_path, proposal_path, output = map(
        lambda path: Path(path).resolve(),
        (package, bundle, parent_path, fresh_path, fresh_plan_path,
         level16_result_path, proposal_path, output))
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    paths = (parent_path, fresh_path, fresh_plan_path, level16_result_path)
    raws = tuple(path.read_bytes() for path in paths)
    hashes = tuple(hashlib.sha256(raw).hexdigest() for raw in raws)
    parent_sha256, fresh_sha256, fresh_plan_sha256, level16_sha256 = hashes
    parent, fresh, fresh_plan, level16_result = map(json.loads, raws)
    if (fresh_plan.get("status") != "PREPARED_NOT_LAUNCHED"
            or fresh_plan.get("heldout_opened") is not False
            or fresh_plan.get("candidate_parent_sha256") != parent_sha256):
        raise ValueError("Fresh run plan does not bind the frozen parent")
    if (level16_result.get("prediction_champion_id") != "advisor330-l2-child-00"
            or level16_result.get("best_score", {}).get("mean") != "3.3"):
        raise ValueError("Expected completed negative level-sixteen result")
    company_ids = company_ids_from_plan(fresh_plan)
    if set(company_ids) != set(parent):
        raise ValueError("Exact 25-company run order required")
    revisions, audit_bindings = load_fresh_revisions(fresh_plan["output_root"], company_ids)
    specs = level17_specs()
    _proposal_matches(json.loads(proposal_path.read_text()), specs, {
        "parent_sha256": parent_sha256, "fresh_candidate_sha256": fresh_sha256,
        "fresh_plan_sha256": fresh_plan_sha256, "level16_result_sha256": level16_sha256,
    })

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
        "schema": LEVEL17_SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "parent": {"sha256": parent_sha256, "mean": "3.32"},
        "fresh_negative_evidence": {"sha256": fresh_sha256, "mean": "3.28",
                                    "plan_sha256": fresh_plan_sha256},
        "level16_result_sha256": level16_sha256, "fresh_audits": audit_bindings,
        "children": specs, "evaluation_scope": "reused_panel_discovery",
        "api_calls": 0, "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        revised = apply_policy(panel, parent, revisions, spec["quality_policy"])
        predictions = apply_kind_gate(panel, parent, revised, spec["target_kinds"])
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, parent, predictions)
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL17_SCHEMA, "stage": "terminal_discovery_score",
            "node_id": spec["node_id"], "mechanism_family": spec["mechanism_family"],
            "target_kinds": spec["target_kinds"], "quality_field": spec["quality_field"],
            "quality_value": spec["quality_value"], "candidate": candidate, "score": score,
            "evaluation_scope": "reused_panel_discovery", "api_calls": 0,
            "cost_nano_usd": 0, "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence, "score": score})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    champion = best["node_id"] if D(best["score"]["mean"]) > D("3.32") else "advisor330-l2-child-00"
    memory = _write(output, "memory/shared-memory-level18.json", {
        "schema": LEVEL17_SCHEMA, "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"], "mechanism_family": row["mechanism_family"],
            "target_kinds": row["target_kinds"], "quality_field": row["quality_field"],
            "quality_value": row["quality_value"], "score": row["score"],
            "decision": ("advance_discovery_branch" if D(row["score"]["mean"]) > D("3.32")
                         else "retain_for_diagnosis"),
        } for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": LEVEL17_SCHEMA, "stage": "level_complete", "source_commit": source_commit,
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
        "schema": LEVEL17_SCHEMA, "stage": "manifest",
        "files": [{"path": name,
                   "sha256": hashlib.sha256((output / name).read_bytes()).hexdigest()}
                  for name in files],
    })
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "parent", "fresh", "fresh_plan",
                 "level16_result", "proposal", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.parent, args.fresh, args.fresh_plan,
                 args.level16_result, args.proposal, args.output, args.source_commit)
    print(json.dumps({key: result[key] for key in (
        "children_evaluated", "selected_node_ids", "best_node_id", "best_score",
        "prediction_champion_id", "api_calls", "cost_nano_usd")}, sort_keys=True))


if __name__ == "__main__":
    main()
