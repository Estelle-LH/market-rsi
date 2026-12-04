"""Build bounded future-period candidates from frozen public filing packets.

Unlike direct-value extraction, these candidates must contain an explicit
forecast bridge: either a management range for the exact requested period or
an arithmetically reproducible seasonal/growth bridge.  This module only
constructs candidates.  It does not decide that a candidate should replace
the frozen parent prediction.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from datetime import datetime
import re


END_DATE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
WRITTEN_DATE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December) "
    r"(\d{1,2}), (20\d{2})\b", re.IGNORECASE)
MONTHS = {
    "three months": 3,
    "six months": 6,
    "nine months": 9,
    "twelve months": 12,
    "year ended": 12,
}


def _decimal(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return result if result.is_finite() else None


def _period(question):
    title = question["title"].lower()
    date = END_DATE.search(title)
    written = WRITTEN_DATE.search(question["title"])
    period_end = date.group(1) if date else (
        datetime.strptime(written.group(0), "%B %d, %Y").date().isoformat()
        if written else None)
    months = next((value for phrase, value in MONTHS.items() if phrase in title), None)
    return period_end, months


def _unit(value):
    return " ".join(str(value).lower().split())


def _midpoint(values):
    numbers = [_decimal(value) for value in values]
    if len(numbers) != 2 or any(value is None for value in numbers):
        return None
    return (numbers[0] + numbers[1]) / Decimal(2)


def _outlook_value(row):
    operands = row.get("operands")
    if not isinstance(operands, list):
        return None
    if row.get("kind") == "direct management range" and len(operands) == 1:
        value = _midpoint(operands[0].get("amounts", []))
    elif row.get("kind") == "implied GAAP gross margin at guidance midpoints" and len(operands) == 2:
        revenue = _midpoint(operands[0].get("amounts", []))
        cost = _midpoint(operands[1].get("amounts", []))
        value = None if revenue in (None, Decimal(0)) or cost is None else (
            (revenue - cost) / revenue * Decimal(100))
    else:
        return None
    stated = _decimal(row.get("central_value"))
    return value if stated is not None and value == stated else None


def _bridge_values(row):
    required = ("earlier_current_year", "prior_seasonal_quarter", "scenarios")
    if not isinstance(row, dict) or any(key not in row for key in required):
        return []
    current = _decimal(row["earlier_current_year"].get("numeric"))
    seasonal = _decimal(row.get("prior_seasonal_quarter"))
    scenarios = row.get("scenarios")
    if current is None or seasonal is None or not isinstance(scenarios, dict):
        return []
    result = []
    stated = _decimal(scenarios.get("seasonal"))
    if stated is not None and current + seasonal == stated:
        result.append(("seasonal_bridge", stated))
    prior_full = _decimal((row.get("prior_year_full_period") or {}).get("numeric"))
    prior_interim = _decimal((row.get("prior_year_interim") or {}).get("numeric"))
    stated = _decimal(scenarios.get("growth_adjusted"))
    if (stated is not None and prior_full is not None
            and prior_interim not in (None, Decimal(0))
            and prior_full * current / prior_interim == stated):
        result.append(("growth_adjusted_bridge", stated))
    return result


def build_forecast_candidates(*, question, packet, limit=4):
    fields = {"cik", "cutoff", "target_id", "title", "unit"}
    if not isinstance(question, dict) or set(question) != fields:
        raise ValueError("Exact public question required")
    if not isinstance(packet, dict) or type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError("Frozen public packet and bounded limit required")
    if packet.get("standard") != question:
        raise ValueError("Packet question differs")
    period_end, months = _period(question)
    result = []
    for index, row in enumerate(packet.get("outlook", [])):
        if (not isinstance(row, dict) or row.get("forecast_period_end") != period_end
                or row.get("months") != months
                or _unit(row.get("requested_unit")) != _unit(question["unit"])):
            continue
        value = _outlook_value(row)
        if value is None:
            continue
        result.append({
            "mechanism": "management_guidance",
            "value": format(value, "f"),
            "packet_field": "outlook",
            "packet_index": index,
            "filing": row.get("filing"),
            "filing_sha256": row.get("filing_sha256"),
        })
    bridge = packet.get("bridge")
    if (isinstance(bridge, dict) and bridge.get("period_end") == period_end
            and bridge.get("months") == months
            and _unit(bridge.get("unit")) == _unit(question["unit"])):
        for mechanism, value in _bridge_values(bridge):
            result.append({
                "mechanism": mechanism,
                "value": format(value, "f"),
                "packet_field": "bridge",
                "packet_index": None,
                "filing": bridge["earlier_current_year"].get("path"),
                "filing_sha256": None,
            })
    unique = []
    seen = set()
    for row in result:
        key = (row["mechanism"], row["value"])
        if key not in seen:
            seen.add(key)
            unique.append(row)
    return unique[:limit]
