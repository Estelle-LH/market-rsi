"""Gate public forecast bridges with an independent frozen-family consensus."""

from __future__ import annotations

from decimal import Decimal
import statistics

from earnings_public_forecast_candidates import build_forecast_candidates


def _values(record):
    return {row["target_id"]: str(row["predicted_value"])
            for row in record["predictions"]}


def _same_sign(left, right):
    return left == 0 or right == 0 or (left > 0) == (right > 0)


def _family_distribution(target):
    values = sorted(Decimal(str(value))
                    for rows in target["families"].values() for value in rows)
    if len(values) < 8:
        raise ValueError("At least eight frozen family forecasts required")
    median = statistics.median(values)
    q1 = values[len(values) // 4]
    q3 = values[(3 * len(values)) // 4]
    return values, median, q1, q3


def apply_consensus_gate(packets, fixed, parent):
    if set(packets) != set(fixed) or set(parent) != set(fixed):
        raise ValueError("Exact common company panel required")
    result, audit = {}, {}
    for cik, parent_record in parent.items():
        parent_values = _values(parent_record)
        rows, company_audit = [], {}
        for target_id in sorted(parent_values):
            packet = packets[cik][target_id]
            candidates = build_forecast_candidates(
                question=packet["standard"], packet=packet)
            _, median, q1, q3 = _family_distribution(fixed[cik][target_id])
            parent_value = Decimal(parent_values[target_id])
            eligible = []
            for candidate in candidates:
                if (candidate["mechanism"].endswith("_bridge")
                        and isinstance(packet.get("bridge"), dict)
                        and "cash_flow_presentation" in packet["bridge"]):
                    continue
                value = Decimal(candidate["value"])
                distance = abs(value - median)
                if (_same_sign(value, parent_value)
                        and distance < abs(parent_value - median)
                        and distance <= abs(q3 - q1)):
                    eligible.append((distance, candidate))
            chosen = min(eligible, key=lambda item: (item[0], item[1]["mechanism"],
                                                      Decimal(item[1]["value"])))[1] if eligible else None
            value = chosen["value"] if chosen else parent_values[target_id]
            rows.append({"target_id": target_id, "predicted_value": value})
            company_audit[target_id] = {
                "parent": parent_values[target_id],
                "family_median": format(median, "f"),
                "family_q1": format(q1, "f"),
                "family_q3": format(q3, "f"),
                "candidate_count": len(candidates),
                "eligible_count": len(eligible),
                "selected_mechanism": chosen["mechanism"] if chosen else None,
                "selected_value": value,
                "changed": value != parent_values[target_id],
            }
        result[cik] = {"predictions": rows}
        audit[cik] = company_audit
    return result, audit
