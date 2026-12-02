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
