"""Test a frozen rolling-trend mechanism for Matthews net contract assets."""

from __future__ import annotations

import argparse
from decimal import Decimal as D, ROUND_HALF_UP
import importlib
import json
from pathlib import Path
import platform
import re
import sys

from earnings_advisor330_discovery import _score_summary, _write
from earnings_advisor352_atomic import apply_atomic, read, sha256


SCHEMA = "advisor352_contract_asset_trend_v1"
COMPANY_ID = "CIK0000063296"
TARGET_ID = "T002"
EVIDENCE = [
    ("filings/10-Q_2025-02-07_0000063296-25-000006.md", "December 31, 2024", "60229"),
    ("filings/10-Q_2025-04-30_0001628280-25-021118.md", "March 31, 2025", "73402"),
    ("filings/10-Q_2025-08-06_0001628280-25-038175.md", "June 30, 2025", "70159"),
    ("filings/10-K_2025-11-21_0000063296-25-000070.md", "September 30, 2025", "99700"),
]


def extract_contract_asset(text, period_label):
    pattern = re.compile(
        rf"As of {re.escape(period_label)}.*?net contract assets.*?totaling \$(\d[\d,]*)",
        re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError(f"Missing contract-asset evidence for {period_label}")
    return D(match.group(1).replace(",", ""))


def linear_forecast(values):
    values = [D(value) for value in values]
    if len(values) < 3:
        raise ValueError("At least three equally spaced quarters required")
    n = D(len(values))
    mean_x = (n - D(1)) / D(2)
    mean_y = sum(values) / n
    denominator = sum((D(index) - mean_x) ** 2 for index in range(len(values)))
    slope = sum((D(index) - mean_x) * (value - mean_y)
                for index, value in enumerate(values)) / denominator
    return mean_y + slope * (n - mean_x), slope


def round_multiple(value, multiple=D("500")):
    return (D(value) / multiple).quantize(D(1), rounding=ROUND_HALF_UP) * multiple


def score_candidate(coauthor, bundle, parent, value):
    candidate = apply_atomic(parent, {
        "company_id": COMPANY_ID,
        "target_id": TARGET_ID,
        "candidate_value": format(value, "f"),
    })
    parent_scores = coauthor.scores(bundle, parent)
    candidate_scores = coauthor.scores(bundle, candidate)
    return candidate, _score_summary(parent_scores, candidate_scores, parent, candidate)


def run(package, bundle, visible_company_dir, prediction_parent_path,
        strict_parent_path, output, source_commit):
    package = Path(package).resolve()
    bundle = Path(bundle).resolve()
    visible_company_dir = Path(visible_company_dir).resolve()
    prediction_parent_path = Path(prediction_parent_path).resolve()
    strict_parent_path = Path(strict_parent_path).resolve()
    output = Path(output).resolve()
    if platform.python_version() != "3.14.8" or platform.machine() != "arm64":
        raise ValueError("Exact CPython 3.14.8 arm64 environment required")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("Exact lowercase Source commit required")

    values = []
    evidence = []
    for relative, period_label, expected in EVIDENCE:
        path = visible_company_dir / relative
        value = extract_contract_asset(path.read_text(), period_label)
        if value != D(expected):
            raise ValueError(f"Unexpected value for {period_label}")
        values.append(value)
        evidence.append({"path": str(path.relative_to(bundle)), "sha256": sha256(path)})

    backtest_forecast, backtest_slope = linear_forecast(values[:3])
    backtest_error = abs(backtest_forecast - values[3])
    carry_error = abs(values[2] - values[3])
    raw_forecast, slope = linear_forecast(values)
    rounded_forecast = round_multiple(raw_forecast)
    if not backtest_error < carry_error:
        raise ValueError("Rolling trend must beat carry in the frozen backtest")
    if rounded_forecast != D("104500"):
        raise ValueError("Frozen trend no longer produces 104500")

    prediction_parent = read(prediction_parent_path)
    strict_parent = read(strict_parent_path)
    lock = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "mechanism": "ols_on_four_consecutive_quarter_end_balances_rounded_to_500k",
        "company_id": COMPANY_ID,
        "target_id": TARGET_ID,
        "quarter_end_values_usd_thousands": [format(value, "f") for value in values],
        "slope_usd_thousands_per_quarter": format(slope, "f"),
        "raw_forecast_usd_thousands": format(raw_forecast, "f"),
        "frozen_candidate_usd_thousands": format(rounded_forecast, "f"),
        "backtest": {
            "forecast_usd_thousands": format(backtest_forecast, "f"),
            "slope_usd_thousands_per_quarter": format(backtest_slope, "f"),
            "trend_error_usd_thousands": format(backtest_error, "f"),
            "carry_error_usd_thousands": format(carry_error, "f"),
        },
        "evidence": evidence,
        "evaluation_scope": "reused_panel_single_mechanism_discovery",
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    })

    sys.path.insert(0, str(package))
    try:
        coauthor = importlib.import_module("coauthor")
        prediction_candidate, prediction_score = score_candidate(
            coauthor, bundle, prediction_parent, rounded_forecast)
        strict_candidate, strict_score = score_candidate(
            coauthor, bundle, strict_parent, rounded_forecast)
    finally:
        sys.path.pop(0)

    result = {
        "schema": SCHEMA,
        "stage": "contract_asset_trend_complete",
        "source_commit": source_commit,
        "pre_score_lock": lock,
        "mechanism": {
            "company_id": COMPANY_ID,
            "target_id": TARGET_ID,
            "raw_forecast_usd_thousands": format(raw_forecast, "f"),
            "rounded_forecast_usd_thousands": format(rounded_forecast, "f"),
            "backtest_trend_error_usd_thousands": format(backtest_error, "f"),
            "backtest_carry_error_usd_thousands": format(carry_error, "f"),
        },
        "prediction_parent_result": {
            "candidate": _write(output, "candidates/prediction-plus-trend.json", prediction_candidate),
            "score": prediction_score,
        },
        "strict_parent_result": {
            "candidate": _write(output, "candidates/strict-plus-trend.json", strict_candidate),
            "score": strict_score,
        },
        "decision": "retain_as_backtested_balance_trend_discovery",
        "evaluation_scope": "reused_panel_single_mechanism_discovery",
        "confirmation_claim": False,
        "additional_panel_opened": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
    }
    _write(output, "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("package", "bundle", "visible_company_dir", "prediction_parent_path",
                 "strict_parent_path", "output", "source_commit"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args()
    result = run(args.package, args.bundle, args.visible_company_dir,
                 args.prediction_parent_path, args.strict_parent_path,
                 args.output, args.source_commit)
    print(json.dumps({
        "mechanism": result["mechanism"],
        "prediction_score": result["prediction_parent_result"]["score"],
        "strict_score": result["strict_parent_result"]["score"],
        "decision": result["decision"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
