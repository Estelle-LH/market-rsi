"""Backtest a latest-increment bridge for cumulative disclosures.

The rule is intentionally narrow: when a company reports the same cumulative
metric after one and two quarters, forecast the next two-quarter cumulative
value as the observed first quarter plus the most recent historical second-
quarter increment.  The historical gate compares that rule with a trailing
median-increment baseline before any current-panel score is consulted.
"""

from __future__ import annotations

from decimal import Decimal as D
from statistics import median


def second_quarter_increments(first_quarter, first_half):
    if len(first_quarter) != len(first_half):
        raise ValueError("First-quarter and first-half series must align")
    if len(first_quarter) < 3:
        raise ValueError("At least three historical years are required")
    return [D(str(half)) - D(str(first))
            for first, half in zip(first_quarter, first_half)]


def rolling_backtest(increments):
    values = [D(str(value)) for value in increments]
    if len(values) < 3:
        raise ValueError("At least three increments are required")
    rows = []
    for index in range(2, len(values)):
        latest = values[index - 1]
        baseline = D(str(median(values[:index])))
        actual = values[index]
        rows.append({
            "actual": actual,
            "latest_increment": latest,
            "trailing_median": baseline,
            "latest_error": abs(latest - actual),
            "median_error": abs(baseline - actual),
        })
    latest_mae = sum(row["latest_error"] for row in rows) / D(len(rows))
    median_mae = sum(row["median_error"] for row in rows) / D(len(rows))
    return rows, {"latest_increment": latest_mae, "trailing_median": median_mae}


def forecast(current_first_quarter, historical_increments):
    values = [D(str(value)) for value in historical_increments]
    if not values:
        raise ValueError("At least one historical increment is required")
    return D(str(current_first_quarter)) + values[-1]


def median_increment_forecast(current_first_quarter, historical_increments):
    """Bridge a cumulative target with the robust historical increment.

    This variant is useful when rolling replay shows that the latest increment
    is noisy but the distribution of same-definition increments is stable.
    The caller is responsible for comparing the bridge against a simple
    same-period carry before using it on a current target.
    """
    values = [D(str(value)) for value in historical_increments]
    if not values:
        raise ValueError("At least one historical increment is required")
    return D(str(current_first_quarter)) + D(str(median(values)))


def cumulative_bridge_backtest(first_quarter, first_half, minimum_history=2):
    """Replay a trailing-median increment bridge against full-period carry."""
    first = [D(str(value)) for value in first_quarter]
    half = [D(str(value)) for value in first_half]
    if len(first) != len(half):
        raise ValueError("First-quarter and first-half series must align")
    if minimum_history < 1 or len(first) <= minimum_history:
        raise ValueError("Insufficient history for cumulative bridge replay")
    increments = second_quarter_increments(first, half)
    rows = []
    for index in range(minimum_history, len(first)):
        bridge = first[index] + D(str(median(increments[:index])))
        carry = half[index - 1]
        actual = half[index]
        rows.append({
            "actual": actual,
            "bridge": bridge,
            "carry": carry,
            "bridge_error": abs(bridge - actual),
            "carry_error": abs(carry - actual),
        })
    bridge_mae = sum(row["bridge_error"] for row in rows) / D(len(rows))
    carry_mae = sum(row["carry_error"] for row in rows) / D(len(rows))
    return rows, {"median_increment_bridge": bridge_mae, "full_period_carry": carry_mae}


def period_extension_forecast(observed_cumulative, latest_period):
    """Extend a cumulative value by one exactly matching disclosed period.

    This is narrower than an estimated increment: both inputs must describe
    the same entity, metric and unit, and their periods must tile the target
    horizon without overlap.  Semantic validation remains the caller's job.
    """
    return D(str(observed_cumulative)) + D(str(latest_period))


def period_extension_backtest(observed_cumulative, latest_period,
                              target_cumulative, minimum_history=1):
    """Replay an exact-period extension against prior target-period carry."""
    observed = [D(str(value)) for value in observed_cumulative]
    latest = [D(str(value)) for value in latest_period]
    target = [D(str(value)) for value in target_cumulative]
    if not (len(observed) == len(latest) == len(target)):
        raise ValueError("Cumulative, period, and target series must align")
    if minimum_history < 1 or len(target) <= minimum_history:
        raise ValueError("Insufficient history for period-extension replay")
    rows = []
    for index in range(minimum_history, len(target)):
        bridge = period_extension_forecast(observed[index], latest[index])
        carry = target[index - 1]
        actual = target[index]
        rows.append({
            "actual": actual,
            "period_extension": bridge,
            "carry": carry,
            "extension_error": abs(bridge - actual),
            "carry_error": abs(carry - actual),
        })
    extension_mae = sum(row["extension_error"] for row in rows) / D(len(rows))
    carry_mae = sum(row["carry_error"] for row in rows) / D(len(rows))
    return rows, {
        "period_extension": extension_mae,
        "prior_target_carry": carry_mae,
    }
