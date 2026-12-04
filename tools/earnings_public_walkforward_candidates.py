"""Construct future candidates only after public historical walk-forward wins."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
import re
import statistics


DATE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December) "
    r"(\d{1,2}), (20\d{2})\b", re.IGNORECASE)
MONTH = {name.lower(): index for index, name in enumerate(
    ("January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"), 1)}
MONTHS = {"three months": 3, "six months": 6, "nine months": 9,
          "twelve months": 12, "year ended": 12}
SCALE = {"unit": Decimal(1), "thousand": Decimal(1_000),
         "million": Decimal(1_000_000), "billion": Decimal(1_000_000_000),
         "percent": Decimal(1)}


def _decimal(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return result if result.is_finite() else None


def _target_period(question):
    match = DATE.search(question["title"])
    if match is None:
        return None, None
    end = date(int(match.group(3)), MONTH[match.group(1).lower()], int(match.group(2)))
    title = question["title"].lower()
    months = next((value for phrase, value in MONTHS.items() if phrase in title), None)
    return end, months


def _target_scale(unit):
    value = unit.lower()
    if "percent" in value or "%" in value:
        return "percent"
    for name in ("billion", "million", "thousand"):
        if name in value:
            return name
    return "unit"


def _series(question, packet):
    target_end, months = _target_period(question)
    if target_end is None or months is None:
        return []
    observations = packet.get("facts", {}).get("historical_observations", [])
    valid = [row for row in observations
             if isinstance(row, dict) and row.get("months") == months
             and _decimal(row.get("normalized_number")) is not None
             and isinstance(row.get("historical_period_end"), str)]
    if len({row.get("measure") for row in valid}) != 1:
        return []
    result = {}
    target_scale = _target_scale(question["unit"])
    for row in valid:
        try:
            end = date.fromisoformat(row["historical_period_end"])
        except ValueError:
            continue
        if (end.month, end.day) != (target_end.month, target_end.day) or end >= target_end:
            continue
        source_scale = str(row.get("reported_scale", "unit")).lower().rstrip("s")
        if source_scale not in SCALE:
            continue
        value = _decimal(row["normalized_number"]) * SCALE[source_scale] / SCALE[target_scale]
        if end in result and result[end] != value:
            return []
        result[end] = value
    return sorted(result.items())


def _forecast(method, values):
    if len(values) < 2:
        return None
    if method == "linear_trend":
        count = Decimal(len(values))
        mean_x = Decimal(len(values) - 1) / Decimal(2)
        mean_y = sum(values) / count
        denominator = sum((Decimal(index) - mean_x) ** 2 for index in range(len(values)))
        if denominator == 0:
            return None
        slope = sum((Decimal(index) - mean_x) * (value - mean_y)
                    for index, value in enumerate(values)) / denominator
        return mean_y + slope * (Decimal(len(values)) - mean_x)
    if method == "last_growth":
        if values[-2] == 0 or (values[-1] > 0) != (values[-2] > 0):
            return None
        return values[-1] * values[-1] / values[-2]
    if method == "median_growth":
        growth = [values[index] / values[index - 1] - Decimal(1)
                  for index in range(1, len(values))
                  if values[index - 1] != 0
                  and (values[index] > 0) == (values[index - 1] > 0)]
        if len(growth) != len(values) - 1:
            return None
        return values[-1] * (Decimal(1) + statistics.median(growth))
    raise ValueError("Unknown walk-forward method")


def build_walkforward_candidates(*, question, packet, minimum_wins=2):
    fields = {"cik", "cutoff", "target_id", "title", "unit"}
    if (not isinstance(question, dict) or set(question) != fields
            or packet.get("standard") != question):
        raise ValueError("Exact public packet question required")
    if type(minimum_wins) is not int or minimum_wins < 2:
        raise ValueError("At least two walk-forward wins required")
    observations = _series(question, packet)
    values = [value for _, value in observations]
    if len(values) < minimum_wins + 2:
        return []
    rows = []
    for method in ("linear_trend", "last_growth", "median_growth"):
        backtests = []
        for index in range(2, len(values)):
            predicted = _forecast(method, values[:index])
            if predicted is None:
                backtests = []
                break
            baseline_error = abs(values[index - 1] - values[index])
            method_error = abs(predicted - values[index])
            backtests.append({
                "forecast_period_end": observations[index][0].isoformat(),
                "method_error": format(method_error, "f"),
                "baseline_error": format(baseline_error, "f"),
                "strict_win": method_error < baseline_error,
            })
        if len(backtests) < minimum_wins or not all(row["strict_win"] for row in backtests):
            continue
        value = _forecast(method, values)
        if value is None:
            continue
        rows.append({
            "mechanism": "walkforward_" + method,
            "value": format(value, "f"),
            "historical_periods": [end.isoformat() for end, _ in observations],
            "walkforward_tests": backtests,
            "wins": len(backtests),
        })
    return rows
