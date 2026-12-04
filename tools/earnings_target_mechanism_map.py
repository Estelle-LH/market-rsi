#!/usr/bin/env python3
"""Build a reviewable 125-target research map without target answers."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path


def _read(path): return json.loads(Path(path).read_text())


def _dispositions(half, zero):
    result = {}
    for row in half["dispositions"]:
        result[(row["company_id"], row["target_id"])] = {
            "status": row["status"], "reason": row["reason"], "category": "half_award"}
    for row in zero["dispositions"]:
        result[(row["company_id"], row["target_id"])] = {
            "status": row["status"], "reason": row["reason"],
            "category": row.get("category", "zero_award")}
    return result


def _accepted(checkpoint):
    return {(row["company_id"], row["target_id"]): {
        "mechanism": row["mechanism"], "tier": row["tier"],
        "marginal_points": row["marginal_points_each_branch"]}
        for row in checkpoint["accepted_mechanisms"]}


def _state(points, disposition, accepted):
    if accepted is not None: return "accepted_local_mechanism"
    if points == 1: return "full_award_no_headroom"
    status = disposition["status"]
    if status.startswith("tested_"): return "resolved_scored_no_advance"
    if status.startswith("reject_"): return "resolved_prescore_rejection"
    if status.startswith("accepted_") or status.startswith("retain_"):
        return "resolved_retain_parent"
    raise ValueError("Unknown disposition state")


def build_map(packets, fixed, headroom, half, zero, checkpoint):
    if not (set(packets) == set(fixed) == set(headroom["target_awards"])) or len(packets) != 25:
        raise ValueError("Exact common 25-company panel required")
    dispositions = _dispositions(half, zero)
    accepted = _accepted(checkpoint)
    targets = []
    for cik in sorted(packets):
        awards = {row["target_id"]: row["points_awarded"]
                  for row in headroom["target_awards"][cik]}
        if set(awards) != set(packets[cik]) or set(awards) != set(fixed[cik]):
            raise ValueError("Exact five-target company panel required")
        for target_id in sorted(awards):
            points = awards[target_id]
            disposition = dispositions.get((cik, target_id))
            if points < 1 and disposition is None:
                raise ValueError("Every headroom target requires a disposition")
            if points == 1 and disposition is not None:
                raise ValueError("Full-award target cannot have headroom disposition")
            packet = packets[cik][target_id]
            observations = packet.get("facts", {}).get("historical_observations", [])
            event_categories = Counter(row.get("category", "unknown")
                                       for row in packet.get("events", []))
            accepted_row = accepted.get((cik, target_id))
            state = _state(points, disposition, accepted_row)
            targets.append({
                "cik": cik,
                "target_id": target_id,
                "title": packet["standard"]["title"],
                "unit": packet["standard"]["unit"],
                "kind": fixed[cik][target_id]["kind"],
                "points_awarded": points,
                "award_class": {1: "full", 0.5: "half", 0: "zero"}[points],
                "research_state": state,
                "accepted_mechanism": accepted_row,
                "disposition": disposition,
                "public_evidence_shape": {
                    "historical_observations": len(observations),
                    "historical_periods": len({(row.get("historical_period_end"), row.get("months"))
                                               for row in observations}),
                    "outlook_candidates": len(packet.get("outlook", [])),
                    "has_cumulative_bridge": isinstance(packet.get("bridge"), dict),
                    "event_categories": dict(sorted(event_categories.items())),
                    "forecast_families": len(fixed[cik][target_id]["families"]),
                },
                "next_eligibility": (
                    "prospective_observation_only" if accepted_row is not None else
                    "none_full_award" if points == 1 else
                    "new_public_component_event_or_longer_same_definition_history_only"
                ),
            })
    if len(targets) != 125:
        raise ValueError("Exact 125-target map required")
    award_classes = Counter(row["award_class"] for row in targets)
    if award_classes != Counter({"full": 89, "half": 12, "zero": 24}):
        raise ValueError("Frozen Discovery award distribution differs")
    if len(dispositions) != 36 or len(accepted) != 4:
        raise ValueError("Frozen disposition or accepted-mechanism count differs")
    if set(accepted) - {(row["cik"], row["target_id"]) for row in targets}:
        raise ValueError("Accepted mechanism falls outside the frozen panel")
    summary = {
        "companies": 25,
        "targets": 125,
        "points": sum(row["points_awarded"] for row in targets),
        "mean": sum(row["points_awarded"] for row in targets) / 25,
        "award_classes": dict(award_classes),
        "research_states": dict(Counter(row["research_state"] for row in targets)),
        "accepted_local_mechanisms": len(accepted),
        "headroom_targets": len(dispositions),
        "headroom_with_complete_disposition": sum(row["disposition"] is not None for row in targets),
        "immediately_eligible_for_same_panel_research": 0,
        "eligibility_reason": "All 36 headroom targets have a completed disposition; reopen only on new public evidence or longer same-definition history.",
    }
    return {"schema": "round18_target_mechanism_map_v1",
            "evaluation_scope": "reused_25_company_125_target_discovery",
            "heldout_opened": False, "target_answers_included": False,
            "summary": summary, "targets": targets}


def render_markdown(value):
    summary = value["summary"]
    lines = ["# Round18 target mechanism map", "",
             "This map separates current score headroom from actual research eligibility.",
             "It contains point awards and public evidence structure, not benchmark answers.", "",
             "## Executive status", "",
             f"- Current Discovery result: **{summary['points']}/125 = {summary['mean']:.2f}**.",
             f"- Full / half / zero targets: **{summary['award_classes']['full']} / {summary['award_classes']['half']} / {summary['award_classes']['zero']}**.",
             f"- Accepted local mechanisms: **{summary['accepted_local_mechanisms']}**.",
             f"- Headroom targets with explicit dispositions: **{summary['headroom_targets']}/{summary['headroom_targets']}**.",
             "- Immediately eligible same-panel targets: **0**. A new child needs new public evidence, longer same-definition history, or a genuine prospective observation.", "",
             "## State counts", ""]
    for key, count in sorted(summary["research_states"].items()):
        lines.append(f"- `{key}`: {count}")
    lines += ["", "## Headroom targets", "",
              "| Company | Target | Award | State | Disposition | Reopen condition |",
              "|---|---:|---:|---|---|---|"]
    for row in value["targets"]:
        if row["points_awarded"] == 1: continue
        disposition = row["disposition"]
        lines.append(f"| {row['cik']} | {row['target_id']} | {row['points_awarded']} | "
                     f"{row['research_state']} | {disposition['status']} | "
                     "New public component/event or longer same-definition history |")
    lines += ["", "## Review decision", "",
              "The 3.80 candidate is a complete Discovery checkpoint, not a confirmed unseen-company result. "
              "Further same-panel mutations are paused because every known headroom target already has a recorded outcome or pre-score rejection. "
              "The next scientifically useful action is prospective validation of the four accepted local mechanisms or a genuinely new evidence event.", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("packets", "fixed", "headroom", "half", "zero", "checkpoint", "output_json", "output_md"):
        parser.add_argument("--" + name.replace("_", "-"), required=True)
    args = parser.parse_args(argv)
    fixed_input = _read(args.fixed)
    if set(fixed_input) != {"companies", "model"}:
        raise ValueError("Expected the frozen fixed-inputs envelope")
    value = build_map(
        _read(args.packets),
        fixed_input["companies"],
        _read(args.headroom),
        _read(args.half),
        _read(args.zero),
        _read(args.checkpoint),
    )
    Path(args.output_json).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    Path(args.output_md).write_text(render_markdown(value))
    print(json.dumps(value["summary"], sort_keys=True))


if __name__ == "__main__": main()
