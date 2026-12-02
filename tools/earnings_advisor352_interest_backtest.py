"""Backtest the Matthews interest-expense trend candidate.

This is a reused-development-panel mechanism check.  It uses only public
quarterly figures that were already available in the visible filing sandbox;
the additional evaluation panel remains sealed.
"""

from __future__ import annotations

import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path


SCHEMA = "advisor352_interest_backtest_v1"


def three_point_linear_forecast(values):
    """Forecast t=3 from observations at t=0,1,2 using OLS."""
    if len(values) != 3:
        raise ValueError("Exactly three observations are required")
    first, second, third = map(F, values)
    return (-2 * first + second + 4 * third) / 3


def rolling_backtest(series):
    rows = []
    for index in range(3, len(series)):
        actual = F(series[index])
        trend = three_point_linear_forecast(series[index - 3:index])
        carry = F(series[index - 1])
        row = {
            "index": index,
            "actual": actual,
            "three_point_trend": trend,
            "prior_quarter_carry": carry,
        }
        if index >= 4:
            row["prior_year_same_quarter"] = F(series[index - 4])
        rows.append(row)
    if not rows:
        raise ValueError("At least four quarterly observations are required")
    maes = {}
    for name in ("three_point_trend", "prior_quarter_carry", "prior_year_same_quarter"):
        comparable = [row for row in rows if name in row]
        maes[name] = sum(abs(row[name] - row["actual"]) for row in comparable) / len(comparable)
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


def run(bundle, output):
    bundle = Path(bundle).resolve()
    output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    visible = bundle / "private/evaluation-inputs/visible/CIK0000063296/filings"
    evidence = [
        ("10-Q_2023-07-28_0000063296-23-000063.md", "| (12136) | (6659) | (35944) | (19426) |"),
        ("10-K_2023-11-17_0000063296-23-000103.md", "| (48690) | (28771) | (28684) |"),
        ("10-Q_2024-02-02_0000063296-24-000008.md", "| (12751) | (10671) |"),
        ("10-Q_2024-05-03_0000063296-24-000045.md", "| (13783) | (13137) | (26534) | (23808) |"),
        ("10-Q_2024-08-02_0000063296-24-000063.md", "| (14005) | (12136) | (40539) | (35944) |"),
        ("10-K_2024-11-22_0000063296-24-000094.md", "| (55364) | (48690) | (28771) |"),
        ("10-Q_2025-02-07_0000063296-25-000006.md", "| (16854) | (12751) |"),
        ("10-Q_2025-04-30_0001628280-25-021118.md", "| (17010) | (13783) | (33864) | (26534) |"),
        ("10-Q_2025-08-06_0001628280-25-038175.md", "| (16804) | (14005) | (50668) | (40539) |"),
        ("8-K_2025-11-21_0000063296-25-000068.md", "| 16147 | 14825 | 66815 | 55364 |"),
    ]
    evidence_bindings = []
    for filename, fragment in evidence:
        path = visible / filename
        text = path.read_text()
        if "Interest expense, including RPA and factoring financing fees" not in text or fragment not in text:
            raise ValueError(f"Expected public interest evidence missing from {filename}")
        evidence_bindings.append({"path": str(path.relative_to(bundle)), "sha256": sha256(path)})

    # Fiscal quarters from Dec-2022 through Sep-2025.  September quarters are
    # annual values less the public nine-month cumulative values.
    series = [10671, 13137, 12136, 12746, 12751, 13783,
              14005, 14825, 16854, 17010, 16804, 16147]
    rows, maes = rolling_backtest(series)
    next_forecast = three_point_linear_forecast(series[-3:])
    decision = "reject_trend_candidate"
    if maes["three_point_trend"] < maes["prior_quarter_carry"]:
        decision = "retain_trend_candidate"
    result = {
        "schema": SCHEMA,
        "stage": "historical_mechanism_audit_complete",
        "evaluation_scope": "reused_panel_discovery_plus_public_historical_backtest",
        "additional_panel_opened": False,
        "confirmation_claim": False,
        "provider_calls": 0,
        "cost_nano_usd": 0,
        "company_id": "CIK0000063296",
        "target_id": "T004",
        "candidate_value_thousands_usd": "15900",
        "quarterly_series_thousands_usd": series,
        "rolling_rows": rows,
        "mae_thousands_usd": maes,
        "current_three_point_forecast_thousands_usd": next_forecast,
        "decision": decision,
        "reason": (
            "The three-point trend has higher historical MAE than prior-quarter carry; "
            "its exact current extrapolation is about 15.791m rather than 15.9m."
        ),
        "evidence": evidence_bindings,
    }
    (output / "result.json").write_text(json.dumps(render(result), indent=2, sort_keys=True) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run(args.bundle, args.output)
    print(json.dumps(render({
        "decision": result["decision"],
        "mae_thousands_usd": result["mae_thousands_usd"],
        "current_three_point_forecast_thousands_usd": result["current_three_point_forecast_thousands_usd"],
    }), sort_keys=True))


if __name__ == "__main__":
    main()
