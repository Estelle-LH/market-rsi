"""Backtest the three atomic corrections behind the 3.60 discovery score.

This is a development-panel mechanism audit.  It does not open the additional
125-target panel and does not make a confirmation claim.
"""

from __future__ import annotations

import argparse
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


SCHEMA = "advisor352_mechanism_backtest_v1"


def mean(values):
    values = list(values)
    return sum(values, F(0)) / len(values)


def napco_backtest(september, december):
    """Compare three public-information rules on historical December R&D."""
    rows = []
    for year in sorted(december):
        if year - 1 not in december or year - 1 not in september or year not in september:
            continue
        actual = F(december[year])
        scaled = F(december[year - 1]) * F(september[year], september[year - 1])
        carry = F(december[year - 1])
        current = F(september[year])
        rows.append({
            "year": year,
            "actual": actual,
            "scaled_prior_december": scaled,
            "carry_prior_december": carry,
            "current_september": current,
        })
    if not rows:
        raise ValueError("NAPCO backtest requires at least one comparable year")
    maes = {
        name: mean(abs(row[name] - row["actual"]) for row in rows)
        for name in ("scaled_prior_december", "carry_prior_december", "current_september")
    }
    return rows, maes


def oxygen_backtest(history):
    """Compare the public carry, seasonal, and recent-installment rules."""
    rows = [history[year]["T005"] for year in sorted(history)]
    maes = {
        name: mean(abs(F(row[name]) - F(row["actual"])) for row in rows)
        for name in ("carry", "seasonal", "recent")
    }
    return rows, maes


def render(value):
    if isinstance(value, F):
        return str(value.numerator) if value.denominator == 1 else str(value)
    if isinstance(value, dict):
        return {str(key): render(item) for key, item in value.items()}
    if isinstance(value, list):
        return [render(item) for item in value]
    return value


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load_settlements(advisor):
    path = advisor / "settlements.py"
    spec = importlib.util.spec_from_file_location("advisor352_settlements", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run(advisor, bundle, sweep_path, robust_path, output):
    advisor = Path(advisor).resolve()
    bundle = Path(bundle).resolve()
    sweep_path = Path(sweep_path).resolve()
    robust_path = Path(robust_path).resolve()
    output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)

    sweep = json.loads(sweep_path.read_text())
    robust = json.loads(robust_path.read_text())
    if sweep["additional_panel_opened"] or robust["additional_panel_opened"]:
        raise ValueError("Historical audit requires the additional panel to remain sealed")

    visible = bundle / "private/evaluation-inputs/visible"
    digi_10k = visible / "CIK0000854775/filings/10-K_2025-11-21_0000854775-25-000026.md"
    digi_8k = visible / "CIK0000854775/filings/8-K_2025-11-12_0000854775-25-000024.md"
    digi_10k_text = digi_10k.read_text()
    digi_8k_text = digi_8k.read_text()
    regime_change = "changed from segment gross profit to operating income" in digi_10k_text
    latest_q4 = "Operating margins decreased 640 basis points to 5.6%" in digi_8k_text
    if not regime_change or not latest_q4:
        raise ValueError("Expected Digi public metric-regime evidence not found")

    september = {2021: 1931, 2022: 2428, 2023: 2437, 2024: 3057, 2025: 3240}
    december = {2021: 1978, 2022: 2222, 2023: 2542, 2024: 3107}
    napco_rows, napco_mae = napco_backtest(september, december)
    napco_2025 = F(december[2024]) * F(september[2025], september[2024])

    settlements = _load_settlements(advisor)
    inputs = json.loads((advisor / "inputs.json").read_text())
    root = visible / settlements.CIK
    oxygen = settlements.calculate({
        "visible_root": str(root), "allowed_files": inputs["filings"],
        "cutoff": inputs["cutoff"],
    })
    oxygen_rows, oxygen_mae = oxygen_backtest(oxygen["history"])

    result = {
        "schema": SCHEMA,
        "stage": "historical_mechanism_audit_complete",
        "evaluation_scope": "reused_panel_discovery_plus_public_historical_backtest",
        "additional_panel_opened": False,
        "confirmation_claim": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
        "inputs": {
            "sweep_sha256": sha256(sweep_path),
            "robust_followup_sha256": sha256(robust_path),
            "advisor_inputs_sha256": sha256(advisor / "inputs.json"),
        },
        "mechanisms": [
            {
                "company_id": "CIK0000854775", "target_id": "T002",
                "candidate_value": "350",
                "classification": "development_localization_only",
                "decision": "do_not_promote_as_reusable_rule",
                "evidence": {
                    "metric_regime_changed_in_fiscal_2025": regime_change,
                    "latest_public_q4_change_bps": "-640",
                    "latest_public_q4_margin_percent": "5.6",
                    "filings": [
                        {"path": str(digi_10k.relative_to(bundle)), "sha256": sha256(digi_10k)},
                        {"path": str(digi_8k.relative_to(bundle)), "sha256": sha256(digi_8k)},
                    ],
                },
                "reason": (
                    "The company changed its segment profitability metric from gross profit "
                    "to operating income only in fiscal 2025, so no same-definition historical "
                    "Q1 series exists for a genuine backtest."
                ),
            },
            {
                "company_id": "CIK0000069633", "target_id": "T004",
                "candidate_value": "3300000",
                "classification": "historically_supported_rounding_candidate",
                "decision": "retain_as_candidate_not_universal_rule",
                "historical_rows_thousands_usd": napco_rows,
                "mae_thousands_usd": napco_mae,
                "current_unrounded_forecast_thousands_usd": napco_2025,
                "reason": (
                    "Scaling prior December by current September year-over-year growth beats "
                    "prior-December carry, and yields about 3.293m for 2025, but direct current-"
                    "September carry had still lower historical MAE."
                ),
            },
            {
                "company_id": "CIK0000352991", "target_id": "T005",
                "candidate_value": "17200",
                "classification": "historically_supported_disagreement_guard",
                "decision": "promote_guardrail_not_exact_number",
                "historical_rows_usd": oxygen_rows,
                "mae_usd": oxygen_mae,
                "current_forecasts_usd": oxygen["current"],
                "reason": (
                    "The historical seasonal rule strongly beats carry and the recent-installment "
                    "rule.  The reusable capability is to keep the historically supported parent "
                    "when model families disagree, rather than hard-code 17,200."
                ),
            },
        ],
        "trajectory_decision": {
            "prediction_score": "3.60",
            "research_status": "development_discovery_not_confirmation",
            "promoted_capabilities": [
                "public historical backtest before promotion",
                "disagreement guard that favors historically supported parent values",
                "year-over-year scaled seasonal candidate with explicit baseline comparison",
            ],
            "rejected_capabilities": ["hard-code exact development-panel winner"],
        },
    }
    output_path = output / "result.json"
    output_path.write_text(json.dumps(render(result), indent=2, sort_keys=True) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--advisor", required=True)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--sweep-path", required=True)
    parser.add_argument("--robust-path", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.advisor, args.bundle, args.sweep_path, args.robust_path, args.output)
    print(json.dumps(render(result["trajectory_decision"]), sort_keys=True))


if __name__ == "__main__":
    main()
