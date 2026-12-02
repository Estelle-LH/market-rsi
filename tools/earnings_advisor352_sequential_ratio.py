"""Backtest a robust sequential-quarter ratio bridge.

The mechanism is deliberately narrow: use the trailing median of historical
Q1-to-Q2 ratios for an identically defined metric, then compare the rolling
forecast with a prior-year Q2 carry before touching the current score panel.
"""

from __future__ import annotations

from decimal import Decimal as D
from statistics import median


def sequential_ratios(first_quarter, second_quarter):
    first = [D(str(value)) for value in first_quarter]
    second = [D(str(value)) for value in second_quarter]
    if len(first) != len(second):
        raise ValueError("Quarter series must align")
    if len(first) < 3:
        raise ValueError("At least three historical pairs are required")
    if any(value == 0 for value in first):
        raise ValueError("First-quarter values must be non-zero")
    return [later / earlier for earlier, later in zip(first, second)]


def rolling_ratio_backtest(first_quarter, second_quarter, minimum_history=2):
    first = [D(str(value)) for value in first_quarter]
    second = [D(str(value)) for value in second_quarter]
    ratios = sequential_ratios(first, second)
    if minimum_history < 1 or len(first) <= minimum_history:
        raise ValueError("Insufficient history for ratio replay")
    rows = []
    for index in range(minimum_history, len(first)):
        forecast = first[index] * D(str(median(ratios[:index])))
        carry = second[index - 1]
        actual = second[index]
        rows.append({
            "actual": actual,
            "ratio_forecast": forecast,
            "carry": carry,
            "ratio_error": abs(forecast - actual),
            "carry_error": abs(carry - actual),
        })
    ratio_mae = sum(row["ratio_error"] for row in rows) / D(len(rows))
    carry_mae = sum(row["carry_error"] for row in rows) / D(len(rows))
    return rows, {"trailing_median_ratio": ratio_mae, "prior_q2_carry": carry_mae}


def forecast(current_first_quarter, historical_ratios):
    ratios = [D(str(value)) for value in historical_ratios]
    if not ratios:
        raise ValueError("At least one historical ratio is required")
    return D(str(current_first_quarter)) * D(str(median(ratios)))


def jackknife_forecast_range(current_first_quarter, historical_ratios):
    """Return the full and leave-one-ratio-out forecasts.

    This is a fragility diagnostic, not a candidate selector.  It answers
    whether a median-ratio forecast is being held up by one historical pair.
    At least four ratios are required so that every leave-one-out median still
    has three observations.
    """
    ratios = [D(str(value)) for value in historical_ratios]
    if len(ratios) < 4:
        raise ValueError("At least four historical ratios are required")
    current = D(str(current_first_quarter))
    leave_one_out = []
    for index in range(len(ratios)):
        retained = ratios[:index] + ratios[index + 1:]
        leave_one_out.append(current * D(str(median(retained))))
    return {
        "full": current * D(str(median(ratios))),
        "leave_one_out": leave_one_out,
        "minimum": min(leave_one_out),
        "maximum": max(leave_one_out),
    }


def latest_ratio_backtest(first_quarter, second_quarter):
    """Replay the latest observed sequential ratio against prior-Q2 carry."""
    first = [D(str(value)) for value in first_quarter]
    second = [D(str(value)) for value in second_quarter]
    ratios = sequential_ratios(first, second)
    rows = []
    for index in range(1, len(first)):
        ratio_forecast = first[index] * ratios[index - 1]
        carry = second[index - 1]
        actual = second[index]
        rows.append({
            "actual": actual,
            "ratio_forecast": ratio_forecast,
            "carry": carry,
            "ratio_error": abs(ratio_forecast - actual),
            "carry_error": abs(carry - actual),
        })
    ratio_mae = sum(row["ratio_error"] for row in rows) / D(len(rows))
    carry_mae = sum(row["carry_error"] for row in rows) / D(len(rows))
    return rows, {"latest_ratio": ratio_mae, "prior_q2_carry": carry_mae}


def latest_ratio_forecast(current_first_quarter, historical_ratios):
    ratios = [D(str(value)) for value in historical_ratios]
    if not ratios:
        raise ValueError("At least one historical ratio is required")
    return D(str(current_first_quarter)) * ratios[-1]
