"""Replay a latest sequential-quarter delta against same-quarter carry."""

from __future__ import annotations

from decimal import Decimal as D


def sequential_deltas(first_quarter, second_quarter):
    first = [D(str(value)) for value in first_quarter]
    second = [D(str(value)) for value in second_quarter]
    if len(first) != len(second):
        raise ValueError("Quarter series must align")
    if len(first) < 3:
        raise ValueError("At least three historical pairs are required")
    return [later - earlier for earlier, later in zip(first, second)]


def latest_delta_backtest(first_quarter, second_quarter):
    first = [D(str(value)) for value in first_quarter]
    second = [D(str(value)) for value in second_quarter]
    deltas = sequential_deltas(first, second)
    rows = []
    for index in range(1, len(first)):
        delta_forecast = first[index] + deltas[index - 1]
        carry = second[index - 1]
        actual = second[index]
        rows.append({
            "actual": actual,
            "delta_forecast": delta_forecast,
            "carry": carry,
            "delta_error": abs(delta_forecast - actual),
            "carry_error": abs(carry - actual),
        })
    delta_mae = sum(row["delta_error"] for row in rows) / D(len(rows))
    carry_mae = sum(row["carry_error"] for row in rows) / D(len(rows))
    return rows, {"latest_delta": delta_mae, "prior_q2_carry": carry_mae}


def forecast(current_first_quarter, historical_deltas):
    deltas = [D(str(value)) for value in historical_deltas]
    if not deltas:
        raise ValueError("At least one historical delta is required")
    return D(str(current_first_quarter)) + deltas[-1]
