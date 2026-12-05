#!/usr/bin/env python3
"""Run the complete archived mechanism pipeline on the exact early 3.18 parent."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from earnings_300_to_330_bridge import (
    _canonical,
    _read,
    _sha,
    _transplant_integration_block,
    _transplant_mechanisms,
    baseline_panel,
    round17_panel,
)


def command_json(command: list[str], cwd: Path) -> dict:
    completed = subprocess.run(command, cwd=cwd, check=True, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Stage produced no receipt")
    value = json.loads(lines[-1])
    if not isinstance(value, dict):
        raise ValueError("Stage receipt must be an object")
    return value


def run(*, baseline_source: Path, round17_source: Path, historical_audit: Path,
        advisor_package: Path, scorer_package: Path, bundle: Path,
        chain_path: Path, artifact_root: Path,
        continuous_output: Path | None = None) -> dict:
    baseline = _read(baseline_source)
    round17 = _read(round17_source)
    audit = _read(historical_audit)
    baseline_panel(baseline)
    parent318 = round17_panel(round17)
    if (audit.get("plain_fixed_model_baseline", {}).get("mean") != 3.0
            or audit.get("early_candidate_variants", {}).get("adopted_advances")
            != [3.12, 3.14, 3.18]):
        raise ValueError("Expected exact historical 3.00-to-3.18 audit")
    if not (advisor_package / "run.py").is_file():
        raise ValueError("Advisor package is incomplete")
    if not (scorer_package / "coauthor.py").is_file() or not bundle.is_dir():
        raise ValueError("Scorer package or private bundle is incomplete")

    with tempfile.TemporaryDirectory(prefix="earnings-full-continuous-") as raw:
        workspace = Path(raw)
        parent_path = workspace / "parent318.json"
        parent_path.write_bytes(_canonical(parent318))
        earlier = advisor_package / "prior/prior/earlier"
        out328 = workspace / "stage328.json"
        out330 = workspace / "stage330.json"
        out332 = workspace / "stage332.json"
        out340 = workspace / "stage340.json"
        receipt328 = command_json([
            sys.executable, str(earlier / "compare.py"), "--bundle", str(bundle),
            "--baseline", str(parent_path), "--out", str(out328)], earlier)
        receipt330 = command_json([
            sys.executable, str(advisor_package / "prior/prior/replay.py"),
            "--bundle", str(bundle), "--baseline", str(parent_path),
            "--out", str(out330)], advisor_package / "prior/prior")
        receipt332 = command_json([
            sys.executable, str(advisor_package / "prior/run.py"),
            "--bundle", str(bundle), "--baseline", str(parent_path),
            "--out", str(out332)], advisor_package / "prior")
        receipt340 = command_json([
            sys.executable, str(advisor_package / "run.py"),
            "--bundle", str(bundle), "--baseline", str(parent_path),
            "--out", str(out340)], advisor_package)

        observed = [
            receipt328.get("starting_mean"), receipt328.get("after_opinion_mean"),
            receipt328.get("final_mean"), receipt330.get("final_mean"),
            receipt332.get("final_mean"), receipt340.get("mean")]
        if observed != [3.18, 3.24, 3.28, 3.3, 3.32, 3.4]:
            raise ValueError("Transferred advisor stage scores differ")

        integration, current = _transplant_integration_block(
            parent=_read(out340),
            advisor352_published=advisor_package / "published.json",
            chain_path=chain_path, artifact_root=artifact_root,
            package=scorer_package, bundle=bundle, workspace=workspace)
        mechanisms, final = _transplant_mechanisms(
            parent=current, chain_path=chain_path, artifact_root=artifact_root,
            package=scorer_package, bundle=bundle, workspace=workspace)
        later_scores = [str(integration["candidate_mean"])] + [
            str(row["candidate_mean"]) for row in mechanisms]
        if later_scores != ["3.48", "3.5", "3.5", "3.54", "3.56"]:
            raise ValueError("Later mechanism scores differ")
        if continuous_output is not None:
            continuous_output.parent.mkdir(parents=True, exist_ok=True)
            with continuous_output.open("xb") as handle:
                handle.write(_canonical(final))

    return {
        "schema": "earnings_full_continuous_trajectory_receipt_v1",
        "status": "COMPLETE",
        "evaluation_scope": "reused_discovery_panel",
        "historical_replayed_path": ["3.00", "3.12", "3.14", "3.18"],
        "recomputed_single_parent_path": [
            "3.18", "3.24", "3.28", "3.30", "3.32", "3.40",
            "3.48", "3.50", "3.50", "3.54", "3.56"],
        "advisor_transfer": {
            "current_opinion": receipt328,
            "division_remaining_quarter": {"final_mean": receipt328["final_mean"]},
            "ezcorp_direct_estimate": {"final_mean": receipt330["final_mean"]},
            "lvpai_reconciliation": {"final_mean": receipt332["final_mean"]},
            "advanced_oxygen_installments": {
                "before_points": receipt340["before_points"],
                "points": receipt340["points"], "mean": receipt340["mean"]}
        },
        "integration_block": integration,
        "later_mechanisms": mechanisms,
        "continuous_final": {
            "points": "89.0", "mean": "3.56", "candidate_sha256": _sha(final)},
        "gap_to_historical_380": "0.24",
        "continuous_candidate_saved": continuous_output is not None,
        "provider_calls": 0,
        "cost_nano_usd": 0,
        "heldout_opened": False,
        "confirmation_claim": False
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline_source", "round17_source", "historical_audit",
                 "advisor_package", "scorer_package", "bundle", "chain",
                 "artifact_root"):
        parser.add_argument("--" + name.replace("_", "-"), type=Path, required=True)
    parser.add_argument("--continuous-output", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(
        baseline_source=args.baseline_source.resolve(),
        round17_source=args.round17_source.resolve(),
        historical_audit=args.historical_audit.resolve(),
        advisor_package=args.advisor_package.resolve(),
        scorer_package=args.scorer_package.resolve(), bundle=args.bundle.resolve(),
        chain_path=args.chain.resolve(), artifact_root=args.artifact_root.resolve(),
        continuous_output=(args.continuous_output.resolve()
                           if args.continuous_output else None))
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

