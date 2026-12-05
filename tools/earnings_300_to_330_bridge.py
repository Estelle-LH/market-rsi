#!/usr/bin/env python3
"""Run a matched offline bridge test from the 3.00 and 3.18 forecasts.

The tool reconstructs two frozen public forecast panels, applies the archived
advisor 3.30 filing-evidence revision exactly once, and scores each parent and
child with the same private Round 17 scorer. Forecast bodies remain in a
temporary directory; the emitted receipt contains only aggregate results and
content hashes.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from earnings_advisor330_level2 import apply_conditional_policy, level2_specs


def _canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf-8")


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _read(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected object: {path}")
    return value


def baseline_panel(source: dict[str, Any]) -> dict[str, Any]:
    if source.get("company_count") != 25 or source.get("company_equal_mean_out_of5") != 3.0:
        raise ValueError("Expected the frozen 25-company 3.00 baseline")
    rows = source.get("rows")
    if not isinstance(rows, list) or len(rows) != 25:
        raise ValueError("Baseline must contain exactly 25 rows")
    panel: dict[str, Any] = {}
    for row in rows:
        cik = row["cik"]
        predictions = row["predictions"]
        if cik in panel or len(predictions) != 5:
            raise ValueError("Baseline company IDs and targets must be unique")
        panel[cik] = {"predictions": [
            {"target_id": item["target_id"], "predicted_value": str(item["predicted_value"])}
            for item in predictions
        ]}
    return panel


def round17_panel(source: dict[str, Any]) -> dict[str, Any]:
    comparison = source.get("comparison", {})
    if comparison.get("candidate_mean") != 3.18 or comparison.get("scored") != 25:
        raise ValueError("Expected the frozen complete Round 17 3.18 comparison")
    rows = comparison.get("rows")
    if not isinstance(rows, list) or len(rows) != 25:
        raise ValueError("Round 17 comparison must contain exactly 25 rows")
    panel: dict[str, Any] = {}
    for row in rows:
        cik = row["company_id"]
        targets = row["targets"]
        if cik in panel or len(targets) != 5:
            raise ValueError("Round 17 company IDs and targets must be unique")
        panel[cik] = {"predictions": [
            {"target_id": item["target_id"], "predicted_value": str(item["candidate_prediction"])}
            for item in targets
        ]}
    return panel


def _run(command: list[str], cwd: Path) -> str:
    completed = subprocess.run(command, cwd=cwd, check=True, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return completed.stdout


def _score_pair(*, label: str, parent: dict[str, Any], child: dict[str, Any],
                package: Path, bundle: Path, workspace: Path) -> dict[str, Any]:
    parent_path = workspace / f"{label}-parent.json"
    child_path = workspace / f"{label}-child.json"
    parent_path.write_bytes(_canonical(parent))
    child_path.write_bytes(_canonical(child))
    score = json.loads(_run([
        sys.executable, "coauthor.py", "score-ab", "--bundle", str(bundle),
        "--baseline", str(parent_path), "--candidate", str(child_path),
    ], package))
    return {
        "label": label,
        "parent_sha256": _sha(parent),
        "child_sha256": _sha(child),
        **score,
    }


def _apply_and_score(*, label: str, parent: dict[str, Any], package: Path,
                     bundle: Path, workspace: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    parent_path = workspace / f"{label}-apply-parent.json"
    child_path = workspace / f"{label}-apply-child.json"
    parent_path.write_bytes(_canonical(parent))
    _run([sys.executable, "coauthor.py", "apply", "--baseline", str(parent_path),
          "--output", str(child_path)], package)
    child = _read(child_path)
    return (_score_pair(label=label, parent=parent, child=child, package=package,
                        bundle=bundle, workspace=workspace), child)


def _level2_transfer(*, parent: dict[str, Any], package: Path, bundle: Path,
                     workspace: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    companies = _read(package / "fixed-inputs.json")["companies"]
    revisions = _read(package / "search-revisions.json")["companies"]
    outcomes = []
    candidates = {}
    for spec in level2_specs():
        child = apply_conditional_policy(companies, parent, revisions, spec)
        receipt = _score_pair(label=spec["node_id"], parent=parent, child=child,
                              package=package, bundle=bundle, workspace=workspace)
        outcomes.append({
            "node_id": spec["node_id"],
            "mechanism_family": spec["mechanism_family"],
            "minimum_coverage": spec["condition"]["minimum_coverage"],
            "candidate_points": receipt["candidate_points"],
            "candidate_mean": receipt["candidate_mean"],
            "mean_change": receipt["mean_change"],
            "changed_targets": receipt["changed_targets"],
            "companies": receipt["companies"],
            "child_sha256": receipt["child_sha256"],
        })
        candidates[spec["node_id"]] = child
    best = min(outcomes, key=lambda row: (-Decimal(str(row["candidate_points"])), row["node_id"]))
    distribution: dict[str, int] = {}
    for row in outcomes:
        key = str(row["candidate_mean"])
        distribution[key] = distribution.get(key, 0) + 1
    return ({
        "children_evaluated": len(outcomes),
        "score_distribution": distribution,
        "best": best,
    }, candidates[best["node_id"]])


def _prediction_map(panel: dict[str, Any]) -> dict[tuple[str, str], str]:
    return {
        (cik, row["target_id"]): str(row["predicted_value"])
        for cik, record in panel.items() for row in record["predictions"]
    }


def _set_prediction(panel: dict[str, Any], company: str, target: str, value: str) -> None:
    matches = [row for row in panel[company]["predictions"] if row["target_id"] == target]
    if len(matches) != 1:
        raise ValueError("Expected exactly one target while transplanting mechanism")
    matches[0]["predicted_value"] = value


def _transplant_mechanisms(*, parent: dict[str, Any], chain_path: Path,
                           artifact_root: Path, package: Path, bundle: Path,
                           workspace: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    chain = _read(chain_path)
    nodes = chain.get("nodes")
    if not isinstance(nodes, list) or len(nodes) != 5:
        raise ValueError("Expected the exact five-node 3.70 to 3.80 chain")
    source_panels = [_read(artifact_root / node["path"]) for node in nodes]
    current = deepcopy(parent)
    receipts = []
    for index, node in enumerate(nodes[1:], start=1):
        before = _prediction_map(source_panels[index - 1])
        after = _prediction_map(source_panels[index])
        changes = [(key, before[key], after[key]) for key in before if before[key] != after[key]]
        if len(changes) != 1:
            raise ValueError("Each audited mechanism must change exactly one target")
        (company, target), source_parent_value, candidate_value = changes[0]
        child = deepcopy(current)
        composition_parent_value = _prediction_map(current)[(company, target)]
        _set_prediction(child, company, target, candidate_value)
        score = _score_pair(label=f"mechanism-{index}", parent=current, child=child,
                            package=package, bundle=bundle, workspace=workspace)
        receipts.append({
            "stage": node["stage"],
            "company_id": company,
            "target_id": target,
            "source_parent_value": source_parent_value,
            "composition_parent_value": composition_parent_value,
            "candidate_value": candidate_value,
            **score,
        })
        current = child
    return receipts, current


def _transplant_integration_block(*, parent: dict[str, Any], advisor352_published: Path,
                                  chain_path: Path, artifact_root: Path,
                                  package: Path, bundle: Path,
                                  workspace: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    published = _read(advisor352_published)
    source_parent = published.get("installments")
    if not isinstance(source_parent, dict):
        raise ValueError("Expected advisor352 installments root")
    chain = _read(chain_path)
    source_child = _read(artifact_root / chain["nodes"][0]["path"])
    before = _prediction_map(source_parent)
    after = _prediction_map(source_child)
    changes = [(key, before[key], after[key]) for key in before if before[key] != after[key]]
    if len(changes) != 8:
        raise ValueError("Expected the frozen eight-target 3.52 to 3.70 integration block")
    child = deepcopy(parent)
    public_changes = []
    for (company, target), source_parent_value, candidate_value in changes:
        composition_parent_value = _prediction_map(child)[(company, target)]
        _set_prediction(child, company, target, candidate_value)
        public_changes.append({
            "company_id": company,
            "target_id": target,
            "source_parent_value": source_parent_value,
            "composition_parent_value": composition_parent_value,
            "candidate_value": candidate_value,
        })
    score = _score_pair(label="integration-352-to-370", parent=parent, child=child,
                        package=package, bundle=bundle, workspace=workspace)
    return ({
        "classification": "batch_transfer_not_one_factor_attribution",
        "changed_targets": public_changes,
        **score,
    }, child)


def _transplant_advisor352_root(*, parent: dict[str, Any], advisor352_published: Path,
                                package: Path, bundle: Path,
                                workspace: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    published = _read(advisor352_published)
    source_parent = published.get("primary")
    source_child = published.get("installments")
    if not isinstance(source_parent, dict) or not isinstance(source_child, dict):
        raise ValueError("Expected advisor352 primary and installments portfolios")
    before = _prediction_map(source_parent)
    after = _prediction_map(source_child)
    changes = [(key, before[key], after[key]) for key in before if before[key] != after[key]]
    if len(changes) != 4:
        raise ValueError("Expected the frozen four-target advisor352 root mechanism")
    child = deepcopy(parent)
    public_changes = []
    for (company, target), source_parent_value, candidate_value in changes:
        composition_parent_value = _prediction_map(child)[(company, target)]
        _set_prediction(child, company, target, candidate_value)
        public_changes.append({
            "company_id": company,
            "target_id": target,
            "source_parent_value": source_parent_value,
            "composition_parent_value": composition_parent_value,
            "candidate_value": candidate_value,
        })
    score = _score_pair(label="advisor352-root-transfer", parent=parent, child=child,
                        package=package, bundle=bundle, workspace=workspace)
    return ({
        "classification": "four_target_mechanism_transfer",
        "changed_targets": public_changes,
        **score,
    }, child)


def _terminal_checkpoint_import(*, parent: dict[str, Any], chain_path: Path,
                                artifact_root: Path, package: Path, bundle: Path,
                                workspace: Path) -> dict[str, Any]:
    chain = _read(chain_path)
    checkpoint = _read(artifact_root / chain["nodes"][-1]["path"])
    parent_values = _prediction_map(parent)
    checkpoint_values = _prediction_map(checkpoint)
    residual = [key for key in parent_values if parent_values[key] != checkpoint_values[key]]
    score = _score_pair(label="terminal-checkpoint-import", parent=parent,
                        child=checkpoint, package=package, bundle=bundle,
                        workspace=workspace)
    return {
        "classification": "wholesale_checkpoint_import_not_research_improvement",
        "residual_targets_replaced": len(residual),
        **score,
    }


def run(*, baseline_source: Path, round17_source: Path, package: Path,
        bundle: Path, mechanism_chain: Path | None = None,
        artifact_root: Path | None = None,
        advisor352_published: Path | None = None,
        continuous_output: Path | None = None) -> dict[str, Any]:
    if not (package / "coauthor.py").is_file():
        raise ValueError("Advisor package is incomplete")
    if not bundle.is_dir():
        raise ValueError("Private scorer bundle is missing")
    baseline = baseline_panel(_read(baseline_source))
    round17 = round17_panel(_read(round17_source))
    if baseline.keys() != round17.keys():
        raise ValueError("The baseline and Round 17 panels differ")

    with tempfile.TemporaryDirectory(prefix="earnings-300-330-bridge-") as raw:
        workspace = Path(raw)
        baseline_result, _ = _apply_and_score(
            label="baseline300", parent=baseline, package=package,
            bundle=bundle, workspace=workspace)
        round17_result, round17_child = _apply_and_score(
            label="round17-318", parent=round17, package=package,
            bundle=bundle, workspace=workspace)
        level2_result, level2_child = _level2_transfer(
            parent=round17, package=package, bundle=bundle, workspace=workspace)
        if Decimal(str(level2_result["best"]["candidate_points"])) > Decimal(
                str(round17_result["candidate_points"])):
            composition_parent = level2_child
            composition_parent_source = "best_transferred_level2_child"
        else:
            composition_parent = round17_child
            composition_parent_source = "advisor_root_rule_child"
        mechanism_results = []
        final_composition = composition_parent
        advisor352_root_result = None
        integration_result = None
        terminal_import = None
        if mechanism_chain is not None or artifact_root is not None:
            if mechanism_chain is None or artifact_root is None:
                raise ValueError("Mechanism chain and artifact root must be supplied together")
            if advisor352_published is not None:
                advisor352_root_result, final_composition = _transplant_advisor352_root(
                    parent=composition_parent, advisor352_published=advisor352_published,
                    package=package, bundle=bundle, workspace=workspace)
                integration_result, final_composition = _transplant_integration_block(
                    parent=final_composition, advisor352_published=advisor352_published,
                    chain_path=mechanism_chain, artifact_root=artifact_root,
                    package=package, bundle=bundle, workspace=workspace)
            mechanism_results, final_composition = _transplant_mechanisms(
                parent=final_composition, chain_path=mechanism_chain,
                artifact_root=artifact_root, package=package, bundle=bundle,
                workspace=workspace)
            terminal_import = _terminal_checkpoint_import(
                parent=final_composition, chain_path=mechanism_chain,
                artifact_root=artifact_root, package=package, bundle=bundle,
                workspace=workspace)
        if continuous_output is not None:
            continuous_output.parent.mkdir(parents=True, exist_ok=True)
            with continuous_output.open("xb") as handle:
                handle.write(_canonical(final_composition))

    return {
        "schema": "earnings_300_to_330_bridge_receipt_v1",
        "status": "PASS",
        "scope": "reused_25_company_125_target_development_panel",
        "intervention": "archived_advisor330_filing_evidence_revision_applied_once",
        "arms": [baseline_result, round17_result],
        "transferred_level2_gate": level2_result,
        "composition_parent_source": composition_parent_source,
        "advisor352_root_transfer": advisor352_root_result,
        "integration_block_transfer": integration_result,
        "audited_mechanism_transplants": mechanism_results,
        "final_composition_sha256": _sha(final_composition),
        "continuous_candidate_saved": continuous_output is not None,
        "terminal_checkpoint_import": terminal_import,
        "provider_calls": 0,
        "cost_nano_usd": 0,
        "heldout_opened": False,
        "claim_boundary": (
            "Matched offline composition test only; development-panel evidence, "
            "not unseen-company confirmation."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-source", type=Path, required=True)
    parser.add_argument("--round17-source", type=Path, required=True)
    parser.add_argument("--advisor-package", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--mechanism-chain", type=Path)
    parser.add_argument("--artifact-root", type=Path)
    parser.add_argument("--advisor352-published", type=Path)
    parser.add_argument("--continuous-output", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(
        baseline_source=args.baseline_source.resolve(),
        round17_source=args.round17_source.resolve(),
        package=args.advisor_package.resolve(),
        bundle=args.bundle.resolve(),
        mechanism_chain=args.mechanism_chain.resolve() if args.mechanism_chain else None,
        artifact_root=args.artifact_root.resolve() if args.artifact_root else None,
        advisor352_published=(args.advisor352_published.resolve()
                              if args.advisor352_published else None),
        continuous_output=(args.continuous_output.resolve()
                           if args.continuous_output else None),
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
