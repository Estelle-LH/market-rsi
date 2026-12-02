"""Gate a zero forecast for a fully exited, separately defined activity."""

from __future__ import annotations

from decimal import Decimal as D


REQUIRED_EVIDENCE = {
    "final_operating_cycle_completed",
    "customer_contract_terminated_and_settled",
    "workforce_reduction_completed",
    "operating_assets_substantially_sold",
}


def terminal_exit_forecast(evidence, target_scope_is_exited_activity):
    observed = set(evidence)
    missing = REQUIRED_EVIDENCE - observed
    if missing:
        raise ValueError(f"Missing terminal-exit evidence: {sorted(missing)}")
    if not target_scope_is_exited_activity:
        raise ValueError("Target scope must be the exited activity itself")
    return D("0")
