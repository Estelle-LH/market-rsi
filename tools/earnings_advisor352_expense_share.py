"""Allocate guided total expense using the latest observed component share."""

from __future__ import annotations

from decimal import Decimal as D, ROUND_HALF_UP


def guided_component_forecast(component, total, guidance_low, guidance_high,
                              quantum="1"):
    component, total = D(component), D(total)
    low, high = D(guidance_low), D(guidance_high)
    quantum = D(quantum)
    if component < 0 or total <= 0 or component > total:
        raise ValueError("Component and total must define a valid share")
    if low > high or low < 0:
        raise ValueError("Guidance range must be ordered and non-negative")
    if quantum <= 0:
        raise ValueError("Rounding quantum must be positive")
    share = component / total
    midpoint = (low + high) / D(2)
    raw = share * midpoint
    rounded = (raw / quantum).quantize(D(1), rounding=ROUND_HALF_UP) * quantum
    return {
        "component_share": share,
        "guidance_midpoint": midpoint,
        "raw": raw,
        "rounded": rounded,
    }


def mean_absolute_error(predictions, actuals):
    predictions, actuals = list(map(D, predictions)), list(map(D, actuals))
    if not predictions or len(predictions) != len(actuals):
        raise ValueError("Equal non-empty histories required")
    return sum(abs(a - p) for p, a in zip(predictions, actuals)) / D(len(actuals))
