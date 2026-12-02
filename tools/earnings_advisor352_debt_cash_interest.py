"""Forecast cash interest from disclosed debt terms and capitalized interest.

This mechanism is intentionally narrow.  It annualizes each disclosed debt
balance at its contractual rate, converts that amount to one quarter, and
subtracts a robust historical estimate of interest capitalized.  The result is
rounded only after the public calculation has been frozen.
"""

from __future__ import annotations

from decimal import Decimal as D, ROUND_HALF_UP
from statistics import median


def quarterly_cash_interest(debt_rows):
    """Return one quarter of contractual cash interest for debt/rate rows."""
    if not debt_rows:
        raise ValueError("At least one debt row is required")
    total = D("0")
    for principal, annual_rate_percent in debt_rows:
        principal = D(str(principal))
        annual_rate_percent = D(str(annual_rate_percent))
        if principal < 0 or annual_rate_percent < 0:
            raise ValueError("Debt principal and rate must be non-negative")
        total += principal * annual_rate_percent / D("100") / D("4")
    return total


def forecast_net_cash_interest(debt_rows, historical_capitalized_interest,
                               unused_commitment=None):
    capitalized = [D(str(value)) for value in historical_capitalized_interest]
    if len(capitalized) < 3:
        raise ValueError("At least three capitalized-interest observations are required")
    gross = quarterly_cash_interest(debt_rows)
    if unused_commitment is not None:
        unused_balance, annual_fee_percent = unused_commitment
        gross += quarterly_cash_interest([(unused_balance, annual_fee_percent)])
    expected_capitalized = D(str(median(capitalized)))
    return gross - expected_capitalized


def round_to_hundred(value):
    value = D(str(value))
    return (value / D("100")).quantize(D("1"), rounding=ROUND_HALF_UP) * D("100")
