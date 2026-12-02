"""Blend exact quarterly guidance with year-over-year bookings momentum."""

from __future__ import annotations

from decimal import Decimal as D, ROUND_HALF_UP


def momentum_projection(prior_target, current_lead, prior_lead):
    values = tuple(map(D, (prior_target, current_lead, prior_lead)))
    if values[2] <= 0:
        raise ValueError("Prior lead value must be positive")
    return values[0] * values[1] / values[2]


def guidance_momentum_forecast(guidance_low, guidance_high, prior_target,
                               current_lead, prior_lead, quantum="10"):
    low, high = D(guidance_low), D(guidance_high)
    if low > high:
        raise ValueError("Guidance low must not exceed high")
    midpoint = (low + high) / D(2)
    momentum = momentum_projection(prior_target, current_lead, prior_lead)
    raw = (midpoint + momentum) / D(2)
    quantum = D(quantum)
    if quantum <= 0:
        raise ValueError("Rounding quantum must be positive")
    rounded = (raw / quantum).quantize(D(1), rounding=ROUND_HALF_UP) * quantum
    return {"guidance_midpoint": midpoint, "momentum_projection": momentum,
            "raw": raw, "rounded": rounded}


def mean_absolute_error(predictions, actuals):
    predictions, actuals = list(map(D, predictions)), list(map(D, actuals))
    if not predictions or len(predictions) != len(actuals):
        raise ValueError("Equal non-empty histories required")
    return sum(abs(a - p) for p, a in zip(predictions, actuals)) / D(len(actuals))
