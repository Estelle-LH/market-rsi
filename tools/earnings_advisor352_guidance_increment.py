"""Bridge a cumulative target with an increment scaled by annual guidance."""

from __future__ import annotations

from decimal import Decimal as D
from statistics import median


def increment_guidance_ratios(first_quarter, first_half, annual_guidance):
    first = [D(str(value)) for value in first_quarter]
    half = [D(str(value)) for value in first_half]
    guidance = [D(str(value)) for value in annual_guidance]
    if not (len(first) == len(half) == len(guidance)):
        raise ValueError("Historical series must align")
    if len(first) < 3:
        raise ValueError("At least three historical periods are required")
    if any(value == 0 for value in guidance):
        raise ValueError("Annual guidance must be non-zero")
    return [(h - q) / g for q, h, g in zip(first, half, guidance)]


def rolling_backtest(first_quarter, first_half, annual_guidance, minimum_history=2):
    first = [D(str(value)) for value in first_quarter]
    half = [D(str(value)) for value in first_half]
    guidance = [D(str(value)) for value in annual_guidance]
    ratios = increment_guidance_ratios(first, half, guidance)
    rows = []
    for index in range(minimum_history, len(first)):
        forecast = first[index] + guidance[index] * D(str(median(ratios[:index])))
        carry = half[index - 1]
        actual = half[index]
        rows.append({
            "actual": actual,
            "forecast": forecast,
            "carry": carry,
            "forecast_error": abs(forecast - actual),
            "carry_error": abs(carry - actual),
        })
    if not rows:
        raise ValueError("Insufficient history for replay")
    forecast_mae = sum(row["forecast_error"] for row in rows) / D(len(rows))
    carry_mae = sum(row["carry_error"] for row in rows) / D(len(rows))
    return rows, {"guidance_increment": forecast_mae, "full_period_carry": carry_mae}


def forecast(current_first_quarter, current_annual_guidance, historical_ratios):
    ratios = [D(str(value)) for value in historical_ratios]
    if not ratios:
        raise ValueError("At least one historical ratio is required")
    return D(str(current_first_quarter)) + D(str(current_annual_guidance)) * D(str(median(ratios)))
