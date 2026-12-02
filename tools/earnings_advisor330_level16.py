"""Run fresh-audit evidence-quality Discovery from the frozen 3.32 parent."""

from __future__ import annotations

import argparse
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import sys

from earnings_advisor330_discovery import (
    ROOT_POLICY, _score_summary, _select, _write, apply_policy, digest, variant_specs,
)


LEVEL16_SCHEMA = "advisor330_discovery_level16_v1"


def level16_specs():
    rows = []
    for index, base in enumerate(variant_specs()):
        rows.append({
            **base,
            "node_id": f"advisor330-l16-child-{index:02d}",
            "support_observation": "Fresh-audit Discovery mean strictly exceeds 3.32.",
            "refute_observation": "Fresh-audit Discovery mean does not strictly exceed 3.32.",
        })
    if len(rows) != 16 or len({digest(row["policy"]) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct fresh-audit policies required")
    return rows


def load_fresh_revisions(run_root, company_ids):
    run_root = Path(run_root)
    revisions = {}
    bindings = []
    for cik in company_ids:
        path = run_root / "companies" / cik / "audit.json"
        raw = path.read_bytes()
        audit = json.loads(raw)
        if set(audit) != {"search", "revisions"} or not isinstance(audit["revisions"], dict):
            raise ValueError(f"Exact fresh audit required for {cik}")
        revisions[cik] = audit["revisions"]
        bindings.append({"cik": cik, "path": f"companies/{cik}/audit.json",
                         "sha256": hashlib.sha256(raw).hexdigest()})
    return revisions, bindings


def company_ids_from_plan(plan):
    company_ids = plan.get("companies")
    if (not isinstance(company_ids, list) or len(company_ids) != 25
            or any(not isinstance(cik, str) or not cik.startswith("CIK") for cik in company_ids)
            or len(set(company_ids)) != 25):
        raise ValueError("Exact 25-company run order required")
    return company_ids


def _proposal_matches(proposal, specs, parent_sha256, fresh_sha256, fresh_plan_sha256):
    expected = [(row["node_id"], row["mechanism_family"], row["changed_field"],
                 row["changed_value"], digest(row["policy"])) for row in specs]
    actual = [(row.get("node_id"), row.get("mechanism_family"), row.get("changed_field"),
               row.get("changed_value"), row.get("policy_sha256"))
              for row in proposal.get("children", [])]
    if actual != expected:
        raise ValueError("Proposal children differ from executable specifications")
    if (proposal.get("parent_sha256") != parent_sha256
            or proposal.get("fresh_candidate_sha256") != fresh_sha256
            or proposal.get("fresh_plan_sha256") != fresh_plan_sha256):
        raise ValueError("Proposal input bindings differ")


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

    parent_raw, fresh_raw, plan_raw = (path.read_bytes()
                                        for path in (parent_path, fresh_path, fresh_plan_path))
    parent_sha256, fresh_sha256, fresh_plan_sha256 = (
        hashlib.sha256(raw).hexdigest() for raw in (parent_raw, fresh_raw, plan_raw))
    parent, fresh, fresh_plan = map(json.loads, (parent_raw, fresh_raw, plan_raw))
    if (fresh_plan.get("status") != "PREPARED_NOT_LAUNCHED"
            or fresh_plan.get("heldout_opened") is not False
            or fresh_plan.get("candidate_parent_sha256") != parent_sha256):
        raise ValueError("Fresh run plan does not bind the frozen parent")
    company_ids = company_ids_from_plan(fresh_plan)
    if set(company_ids) != set(parent):
        raise ValueError("Exact 25-company run order required")
    revisions, audit_bindings = load_fresh_revisions(fresh_plan["output_root"], company_ids)
    specs = level16_specs()
    _proposal_matches(json.loads(proposal_path.read_text()), specs,
                      parent_sha256, fresh_sha256, fresh_plan_sha256)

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
    reconstructed = apply_policy(panel, parent, revisions, ROOT_POLICY)
    if digest(reconstructed) != digest(fresh):
        raise ValueError("Default fresh-audit policy does not reconstruct the frozen candidate")

    pre_score = _write(output, "pre-score-lock.json", {
        "schema": LEVEL16_SCHEMA, "stage": "pre_score_lock", "source_commit": source_commit,
        "proposal_sha256": hashlib.sha256(proposal_path.read_bytes()).hexdigest(),
        "parent": {"sha256": parent_sha256, "mean": "3.32"},
        "fresh_negative_evidence": {"sha256": fresh_sha256, "mean": "3.28",
                                    "plan_sha256": fresh_plan_sha256},
        "fresh_audits": audit_bindings, "default_reconstruction_verified": True,
        "children": specs, "evaluation_scope": "reused_panel_discovery",
        "api_calls": 0, "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_policy(panel, parent, revisions, spec["policy"])
        candidate = _write(output, f"candidates/{spec['node_id']}.json", predictions)
        sys.path.insert(0, str(package))
        try:
            scores = coauthor.scores(bundle, predictions)
        finally:
            sys.path.pop(0)
        score = _score_summary(parent_scores, scores, parent, predictions)
        evidence = _write(output, f"evidence/{spec['node_id']}.json", {
            "schema": LEVEL16_SCHEMA, "stage": "terminal_discovery_score",
            "node_id": spec["node_id"], "mechanism_family": spec["mechanism_family"],
            "changed_field": spec["changed_field"], "changed_value": spec["changed_value"],
            "candidate": candidate, "score": score,
            "evaluation_scope": "reused_panel_discovery", "api_calls": 0,
            "cost_nano_usd": 0, "private_truth_emitted": False,
        })
        outcomes.append({**spec, "candidate": candidate, "evidence": evidence, "score": score})

    selected = _select(outcomes)
    best = min(outcomes, key=lambda row: (-D(row["score"]["mean"]), row["node_id"]))
    champion = best["node_id"] if D(best["score"]["mean"]) > D("3.32") else "advisor330-l2-child-00"
    memory = _write(output, "memory/shared-memory-level17.json", {
        "schema": LEVEL16_SCHEMA, "stage": "selected_only_memory",
        "selected_node_ids": [row["node_id"] for row in selected],
        "entries": [{
            "node_id": row["node_id"], "mechanism_family": row["mechanism_family"],
            "changed_field": row["changed_field"], "changed_value": row["changed_value"],
            "score": row["score"],
            "decision": ("advance_discovery_branch" if D(row["score"]["mean"]) > D("3.32")
                         else "retain_for_diagnosis"),
        } for row in selected],
        "warning": "Reused-panel Discovery memory; not independent confirmation.",
    })
    result = {
        "schema": LEVEL16_SCHEMA, "stage": "level_complete", "source_commit": source_commit,
        "pre_score_lock": pre_score,
        "parent": {"node_id": "advisor330-l2-child-00", "mean": "3.32", "points": "83.0"},
        "fresh_negative_evidence": {"mean": "3.28", "points": "82.0",
                                    "candidate_sha256": fresh_sha256},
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
        "schema": LEVEL16_SCHEMA, "stage": "manifest",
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
