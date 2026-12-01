"""Run a policy-admitted, method-diverse Discovery level from the frozen 3.32 parent."""

from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import date
from decimal import Decimal as D
import hashlib
import importlib
import json
from pathlib import Path
import platform
import re
from statistics import median
import sys

from earnings_advisor330_discovery import ROOT_POLICY, _select, _write, digest, tolerance
from earnings_advisor330_level3 import _score_summary
from earnings_advisor330_level8 import INCUMBENT_ID
from earnings_research_policy import validate_proposal


LEVEL12_SCHEMA = "advisor330_discovery_level12_v1"
INCUMBENT_MEAN = D("3.32")
MEMORY_PARENTS = (
    "advisor330-l11-child-00",
    "advisor330-l11-child-04",
    "advisor330-l11-child-08",
)
ROW_ID = re.compile(
    r"(?:^|/)filings/(?P<form>10-K|10-Q|8-K|8-K-A)_"
    r"(?P<filed>\d{4}-\d{2}-\d{2})_[^/@]+\.md@"
)


def level12_specs():
    recipes = (
        ("filing_form_portfolio", "periodic_only"),
        ("filing_form_portfolio", "quarterly_only"),
        ("filing_form_portfolio", "current_report_only"),
        ("filing_form_portfolio", "multi_form_support"),
        ("filing_recency_policy", "latest_filing"),
        ("filing_recency_policy", "latest_per_form"),
        ("filing_recency_policy", "post_latest_annual"),
        ("filing_recency_policy", "cutoff_calendar_quarter"),
        ("novelty_selection", "positive_novelty"),
        ("novelty_selection", "majority_novelty"),
        ("novelty_selection", "complete_novelty"),
        ("novelty_selection", "top_novelty_per_filing"),
        ("direction_reference", "full_family_disagreement"),
        ("direction_reference", "leave_original_out_disagreement"),
        ("direction_reference", "original_family_disagreement"),
        ("direction_reference", "family_majority_disagreement"),
    )
    rows = []
    for index, (family, strategy) in enumerate(recipes):
        rows.append({
            "node_id": f"advisor330-l12-child-{index:02d}",
            "name": strategy.replace("_", "-"),
            "mechanism_family": family,
            "strategy": strategy,
            "prediction_parent_id": INCUMBENT_ID,
            "memory_parent_ids": [MEMORY_PARENTS[index % len(MEMORY_PARENTS)]],
            "parent_ids": [INCUMBENT_ID, MEMORY_PARENTS[index % len(MEMORY_PARENTS)]],
            "changed_field": ("evidence_selection_strategy"
                              if family != "direction_reference"
                              else "direction_reference_strategy"),
            "support_observation": "Reused-panel mean strictly exceeds 3.32.",
            "refute_observation": "Reused-panel mean does not strictly exceed 3.32.",
        })
    if len(rows) != 16 or len({digest({"family": row["mechanism_family"],
                                      "strategy": row["strategy"]}) for row in rows}) != 16:
        raise AssertionError("Sixteen distinct level-twelve recipes required")
    if {row["mechanism_family"] for row in rows} != {
            "filing_form_portfolio", "filing_recency_policy",
            "novelty_selection", "direction_reference"}:
        raise AssertionError("Four mechanism families required")
    return rows


def _row_meta(row):
    if not isinstance(row, dict) or set(row) != {
            "opened", "previously_uncaptured", "row_id", "weight"}:
        raise ValueError("Exact candidate-row fields required")
    if type(row["opened"]) is not bool:
        raise ValueError("Opened-row flag required")
    weight = D(str(row["weight"]))
    novelty = D(str(row["previously_uncaptured"]))
    if not weight.is_finite() or weight <= 0 or not novelty.is_finite() or not D(0) <= novelty <= D(1):
        raise ValueError("Finite positive weight and bounded novelty required")
    match = ROW_ID.search(row["row_id"])
    if match is None:
        raise ValueError("Canonical filing row ID required")
    return {
        "form": match.group("form"),
        "filed": date.fromisoformat(match.group("filed")),
        "filing": row["row_id"].split("@", 1)[0],
        "weight": weight,
        "novelty": novelty,
    }


def select_evidence(rows, strategy, cutoff):
    annotated = [(row, _row_meta(row)) for row in rows]
    opened = [(row, meta) for row, meta in annotated if row["opened"]]
    if strategy == "periodic_only":
        return [row for row, meta in annotated if meta["form"] in {"10-K", "10-Q"}]
    if strategy == "quarterly_only":
        return [row for row, meta in annotated if meta["form"] == "10-Q"]
    if strategy == "current_report_only":
        return [row for row, meta in annotated if meta["form"] in {"8-K", "8-K-A"}]
    if strategy == "multi_form_support":
        return rows if len({meta["form"] for _, meta in opened}) >= 2 else []
    if strategy == "latest_filing":
        if not opened:
            return []
        latest = max(meta["filed"] for _, meta in opened)
        return [row for row, meta in annotated if meta["filed"] == latest]
    if strategy == "latest_per_form":
        latest = {}
        for _, meta in opened:
            latest[meta["form"]] = max(latest.get(meta["form"], meta["filed"]), meta["filed"])
        return [row for row, meta in annotated if latest.get(meta["form"]) == meta["filed"]]
    if strategy == "post_latest_annual":
        annual = [meta["filed"] for _, meta in opened if meta["form"] == "10-K"]
        if not annual:
            return []
        boundary = max(annual)
        return [row for row, meta in annotated if meta["filed"] >= boundary]
    if strategy == "cutoff_calendar_quarter":
        boundary = date(cutoff.year, 3 * ((cutoff.month - 1) // 3) + 1, 1)
        return [row for row, meta in annotated if boundary <= meta["filed"] <= cutoff]
    if strategy == "positive_novelty":
        return [row for row, meta in annotated if meta["novelty"] > 0]
    if strategy == "majority_novelty":
        return [row for row, meta in annotated if meta["novelty"] >= D("0.5")]
    if strategy == "complete_novelty":
        return [row for row, meta in annotated if meta["novelty"] == 1]
    if strategy == "top_novelty_per_filing":
        maxima = {}
        for _, meta in annotated:
            maxima[meta["filing"]] = max(maxima.get(meta["filing"], D(-1)), meta["novelty"])
        return [row for row, meta in annotated if meta["novelty"] == maxima[meta["filing"]]]
    if strategy in {
            "full_family_disagreement", "leave_original_out_disagreement",
            "original_family_disagreement", "family_majority_disagreement"}:
        return list(rows)
    raise ValueError("Known evidence-selection strategy required")


def _direction_condition(families, x, delta, strategy):
    centers = {name: median(D(str(value)) for value in draws)
               for name, draws in families.items()}
    if strategy == "full_family_disagreement":
        return delta * (median(centers.values()) - x) < 0
    if strategy == "leave_original_out_disagreement":
        remaining = [value for name, value in centers.items() if name != "original"]
        if not remaining:
            return False
        return delta * (median(remaining) - x) < 0
    if strategy == "original_family_disagreement":
        if "original" not in centers:
            return False
        return delta * (centers["original"] - x) < 0
    if strategy == "family_majority_disagreement":
        signed = [1 if value > x else -1 if value < x else 0 for value in centers.values()]
        majority = sum(signed)
        return delta * D(majority) < 0
    return delta * (median(centers.values()) - x) < 0


def apply_diverse_policy(companies, baseline, revisions, cutoffs, spec):
    if baseline.keys() != revisions.keys() or baseline.keys() != cutoffs.keys():
        raise ValueError("Issuer identifiers differ")
    result = {}
    for issuer, prior in baseline.items():
        output_rows = []
        allowed = {row["target_id"] for row in prior["predictions"]}
        if allowed != revisions[issuer].keys():
            raise ValueError(f"Target identifiers differ for {issuer}")
        cutoff = date.fromisoformat(cutoffs[issuer])
        for row in prior["predictions"]:
            target = row["target_id"]
            x = D(str(row["predicted_value"]))
            facts = revisions[issuer][target]
            selected = select_evidence(facts["candidate_rows"], spec["strategy"], cutoff)
            coverage = D(0)
            novelty = D(0)
            weights = []
            for evidence in selected:
                meta = _row_meta(evidence)
                weights.append(meta["weight"])
                if evidence["opened"]:
                    coverage += meta["weight"]
                    novelty += meta["weight"] * meta["novelty"]
            inputs = companies[issuer][target]
            centers = [median(D(str(value)) for value in draws)
                       for draws in inputs["families"].values()]
            center = median(centers)
            dispersion = median(abs(value - center) for value in centers)
            delta = D(str(facts["fresh_point"])) - D(str(facts["shown_point"]))
            policy = deepcopy(ROOT_POLICY)
            if (_direction_condition(inputs["families"], x, delta, spec["strategy"])
                    and coverage >= D("0.75")):
                policy["gain_scale"] = "0.75"
            gain = D(0)
            if coverage and weights and facts["original_forecast"]:
                denominator = coverage + D(str(policy["prior_buffer"])) * max(weights)
                gain = D(str(policy["gain_scale"])) * novelty / denominator
            limit = D(str(policy["cap_multiplier"])) * max(
                dispersion, tolerance(x, inputs["kind"]))
            amount = x + gain * max(-limit, min(limit, delta))
            output_rows.append({"target_id": target, "predicted_value": format(amount, "f")})
        result[issuer] = {"predictions": output_rows}
    return result


def _proposal_matches_specs(proposal, specs):
    expected = [(row["node_id"], row["mechanism_family"]) for row in specs]
    actual = [(row["node_id"], row["mechanism_family"]) for row in proposal["children"]]
    if actual != expected:
        raise ValueError("Proposal children differ from executable specs")


def run(package, bundle, level2, level11, policy_path, proposal_path, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    level2 = Path(level2).resolve()
    level11 = Path(level11).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")
    policy = json.loads(Path(policy_path).read_text())
    proposal = json.loads(Path(proposal_path).read_text())
    validate_proposal(proposal, policy)
    specs = level12_specs()
    _proposal_matches_specs(proposal, specs)
    prior = json.loads((level11 / "result.json").read_text())
    if (prior["selected_node_ids"] != list(MEMORY_PARENTS)
            or prior["prediction_champion_id"] != INCUMBENT_ID
            or D(prior["best_score"]["mean"]) != INCUMBENT_MEAN):
        raise ValueError("Exact completed level-eleven result required")
    level11_manifest_sha = hashlib.sha256((level11 / "manifest.json").read_bytes()).hexdigest()

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        panel = coauthor.read(package / "fixed-inputs.json")["companies"]
        baseline = coauthor.baseline(package / "evidence-predictions.json", panel)
        root_predictions = coauthor.baseline(package / "search-predictions.json", panel)
        revisions = coauthor.read(package / "search-revisions.json")["companies"]
        manifests = coauthor.read(package / "filing-manifests.json")
        root_scores = coauthor.scores(bundle, root_predictions)
        incumbent = json.loads((level2 / f"candidates/{INCUMBENT_ID}.json").read_text())
        incumbent_scores = coauthor.scores(bundle, incumbent)
    finally:
        sys.path.pop(0)
    cutoffs = {issuer: value["cutoff"] for issuer, value in manifests.items()}
    if sum(root_scores.values()) / D(25) != D("3.30"):
        raise ValueError("Expected verified 3.30 root")
    if sum(incumbent_scores.values()) / D(25) != INCUMBENT_MEAN:
        raise ValueError("Expected frozen 3.32 incumbent")

    prescore_binding = _write(output, "pre-score-lock.json", {
        "schema": LEVEL12_SCHEMA,
        "stage": "pre_score_lock",
        "evaluation_scope": "reused_panel_discovery",
        "source_commit": source_commit,
        "level11_manifest_sha256": level11_manifest_sha,
        "policy_sha256": hashlib.sha256(Path(policy_path).read_bytes()).hexdigest(),
        "proposal_sha256": hashlib.sha256(Path(proposal_path).read_bytes()).hexdigest(),
        "prediction_parent": {"node_id": INCUMBENT_ID, "mean": "3.32"},
        "memory_parents": list(MEMORY_PARENTS),
        "children": specs,
        "api_calls": 0,
        "cost_nano_usd": 0,
    })
    outcomes = []
    for spec in specs:
        predictions = apply_diverse_policy(panel, baseline, revisions, cutoffs, spec)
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
            "schema": LEVEL12_SCHEMA,
            "stage": "terminal_discovery_score",
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "recipe_sha256": digest({"family": spec["mechanism_family"],
                                      "strategy": spec["strategy"]}),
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
    memory_binding = _write(output, "memory/shared-memory-level13.json", {
        "schema": LEVEL12_SCHEMA,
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
        "schema": LEVEL12_SCHEMA,
        "stage": "level_complete",
        "source_commit": source_commit,
        "level11_manifest_sha256": level11_manifest_sha,
        "pre_score_lock": prescore_binding,
        "incumbent": {"node_id": INCUMBENT_ID, "mean": "3.32", "points": "83.0"},
        "children_evaluated": 16,
        "selected_node_ids": [row["node_id"] for row in selected],
        "best_node_id": best["node_id"],
        "best_score": best["score"],
        "prediction_champion_id": best["node_id"] if improves else INCUMBENT_ID,
        "shared_memory": memory_binding,
        "outcomes": [{key: row[key] for key in (
            "node_id", "name", "mechanism_family", "parent_ids", "strategy",
            "changed_field", "candidate", "evidence", "score"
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
        "schema": LEVEL12_SCHEMA,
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
    parser.add_argument("--level11", required=True)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args(argv)
    result = run(args.package, args.bundle, args.level2, args.level11,
                 args.policy, args.proposal, args.output, args.source_commit)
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
