"""Test one frozen market-growth persistence mechanism for Powell T001."""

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


SCHEMA = "advisor352_market_growth_persistence_v1"
COMPANY_ID = "CIK0000080420"
TARGET_ID = "T001"
CURRENT_ANNUAL_PATTERN = re.compile(
    r"Fiscal 2025, revenue from our electric utility market increased by (\d+)%, or \$(\d+(?:\.\d+)?) million, to \$(\d+(?:\.\d+)?) million")
PRIOR_ANNUAL_PATTERN = re.compile(
    r"Fiscal 2024,.*?revenue from our electric utility market increased by (\d+)%, or \$(\d+(?:\.\d+)?) million, to \$(\d+(?:\.\d+)?) million")
Q1_PATTERN = re.compile(
    r"first quarter of Fiscal 2025,.*?revenue from our electric utility market increased by (\d+)%, or \$(\d+(?:\.\d+)?) million, to \$(\d+(?:\.\d+)?) million")


def one_match(text, pattern, label):
    match = pattern.search(text)
    if not match:
        raise ValueError(f"Missing {label} evidence")
    return tuple(D(value) for value in match.groups())


def growth_forecast(prior_q1, annual_growth_percent, rounding_multiple=D("5")):
    raw = D(prior_q1) * (D(1) + D(annual_growth_percent) / D(100))
    rounded = (raw / rounding_multiple).quantize(D(1), rounding=ROUND_HALF_UP) * rounding_multiple
    return raw, rounded


def historical_gate(prior_q1, actual_q1, prior_annual_growth_percent):
    forecast, _ = growth_forecast(prior_q1, prior_annual_growth_percent, D("0.001"))
    growth_error = abs(forecast - D(actual_q1))
    carry_error = abs(D(prior_q1) - D(actual_q1))
    return forecast, growth_error, carry_error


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

    current_annual_path = visible_company_dir / "filings/10-K_2025-11-19_0000080420-25-000152.md"
    prior_annual_path = visible_company_dir / "filings/10-K_2024-11-20_0000080420-24-000086.md"
    q1_path = visible_company_dir / "filings/10-Q_2025-02-07_0000080420-25-000029.md"
    current_growth, current_increase, current_total = one_match(
        current_annual_path.read_text(), CURRENT_ANNUAL_PATTERN, "FY2025 annual growth")
    prior_growth, prior_increase, prior_total = one_match(
        prior_annual_path.read_text(), PRIOR_ANNUAL_PATTERN, "FY2024 annual growth")
    q1_growth, q1_increase, q1_total = one_match(
        q1_path.read_text(), Q1_PATTERN, "FY2025 Q1 growth")
    if (current_growth, current_increase, current_total) != (D("50"), D("92.4"), D("279.0")):
        raise ValueError("Unexpected current annual evidence")
    if (prior_growth, prior_increase, prior_total) != (D("18"), D("28.1"), D("186.5")):
        raise ValueError("Unexpected prior annual evidence")
    if (q1_growth, q1_increase, q1_total) != (D("26"), D("10.5"), D("51.2")):
        raise ValueError("Unexpected Q1 evidence")

    prior_q1 = q1_total - q1_increase
    backtest_forecast, backtest_error, carry_error = historical_gate(
        prior_q1, q1_total, prior_growth)
    raw_forecast, rounded_forecast = growth_forecast(q1_total, current_growth)
    if not backtest_error < carry_error:
        raise ValueError("Growth persistence must beat Q1 carry in the frozen backtest")
    if rounded_forecast != D("75"):
        raise ValueError("Frozen mechanism no longer produces 75")

    prediction_parent = read(prediction_parent_path)
    strict_parent = read(strict_parent_path)
    lock = _write(output, "pre-score-lock.json", {
        "schema": SCHEMA,
        "stage": "pre_score_lock",
        "source_commit": source_commit,
        "mechanism": "prior_q1_times_latest_realized_same_market_annual_growth_rounded_to_5m",
        "company_id": COMPANY_ID,
        "target_id": TARGET_ID,
        "fy2025_q1_usd_millions": format(q1_total, "f"),
        "fy2025_realized_annual_growth_percent": format(current_growth, "f"),
        "raw_forecast_usd_millions": format(raw_forecast, "f"),
        "frozen_candidate_usd_millions": format(rounded_forecast, "f"),
        "backtest": {
            "fy2024_q1_usd_millions": format(prior_q1, "f"),
            "fy2024_realized_annual_growth_percent": format(prior_growth, "f"),
            "fy2025_q1_actual_usd_millions": format(q1_total, "f"),
            "growth_forecast_usd_millions": format(backtest_forecast, "f"),
            "growth_error_usd_millions": format(backtest_error, "f"),
            "carry_error_usd_millions": format(carry_error, "f"),
        },
        "evidence": [
            {"path": str(current_annual_path.relative_to(bundle)), "sha256": sha256(current_annual_path)},
            {"path": str(prior_annual_path.relative_to(bundle)), "sha256": sha256(prior_annual_path)},
            {"path": str(q1_path.relative_to(bundle)), "sha256": sha256(q1_path)},
        ],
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
        "stage": "market_growth_persistence_complete",
        "source_commit": source_commit,
        "pre_score_lock": lock,
        "mechanism": {
            "company_id": COMPANY_ID,
            "target_id": TARGET_ID,
            "raw_forecast_usd_millions": format(raw_forecast, "f"),
            "rounded_forecast_usd_millions": format(rounded_forecast, "f"),
            "backtest_growth_error_usd_millions": format(backtest_error, "f"),
            "backtest_carry_error_usd_millions": format(carry_error, "f"),
        },
        "prediction_parent_result": {
            "candidate": _write(output, "candidates/prediction-plus-growth.json", prediction_candidate),
            "score": prediction_score,
        },
        "strict_parent_result": {
            "candidate": _write(output, "candidates/strict-plus-growth.json", strict_candidate),
            "score": strict_score,
        },
        "decision": "retain_as_backtested_same_market_growth_discovery",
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
