"""Validate and render the per-level earnings evolution trajectory."""

from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path, PurePosixPath
import re


SCHEMA = "earnings_evolution_trajectory_v1"
ENTRY_FIELDS = {
    "level", "prediction_parent", "memory_trigger", "changed_component",
    "prediction_score", "delta_mean", "prediction_improvement_origin",
    "research_learning", "decision", "next_round_use", "evidence",
}
ORIGIN_FIELDS = {"kind", "description"}
ORIGINS = {"none", "predictor_rule", "data", "memory", "harness", "evaluation"}
DECISIONS = {"advance", "retain_parent", "stop_recipe"}
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def _text(value, label, limit=2000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{label} must be a bounded string")


def _binding(value, label):
    if not isinstance(value, dict) or set(value) != {"path", "sha256"}:
        raise ValueError(f"{label} must be an exact path/SHA-256 binding")
    _text(value["path"], label + ".path", 1000)
    path = PurePosixPath(value["path"])
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"{label} path must be repository relative")
    if not isinstance(value["sha256"], str) or SHA256.fullmatch(value["sha256"]) is None:
        raise ValueError(f"{label} requires lowercase SHA-256")


def validate_trajectory(value):
    if not isinstance(value, dict) or set(value) != {"schema", "trajectory_id", "entries"}:
        raise ValueError("Exact trajectory fields required")
    if value["schema"] != SCHEMA:
        raise ValueError("Unknown trajectory schema")
    _text(value["trajectory_id"], "trajectory_id", 200)
    entries = value["entries"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("Nonempty trajectory entries required")
    for expected_level, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or set(entry) != ENTRY_FIELDS:
            raise ValueError("Exact trajectory-entry fields required")
        if entry["level"] != expected_level:
            raise ValueError("Trajectory levels must be consecutive")
        for label in ("prediction_parent", "memory_trigger", "changed_component",
                      "research_learning", "next_round_use"):
            _text(entry[label], f"level[{expected_level}].{label}")
        try:
            score = Decimal(str(entry["prediction_score"]))
            delta = Decimal(str(entry["delta_mean"]))
        except (InvalidOperation, ValueError):
            raise ValueError("Finite decimal score and delta required") from None
        if not score.is_finite() or not delta.is_finite():
            raise ValueError("Finite decimal score and delta required")
        origin = entry["prediction_improvement_origin"]
        if not isinstance(origin, dict) or set(origin) != ORIGIN_FIELDS:
            raise ValueError("Exact improvement-origin fields required")
        if origin["kind"] not in ORIGINS:
            raise ValueError("Known improvement-origin kind required")
        _text(origin["description"], "prediction_improvement_origin.description")
        if delta > 0 and origin["kind"] == "none":
            raise ValueError("Positive prediction delta requires an attributed origin")
        if delta <= 0 and origin["kind"] != "none":
            raise ValueError("No prediction gain must not claim an improvement origin")
        if entry["decision"] not in DECISIONS:
            raise ValueError("Known trajectory decision required")
        if delta > 0 and entry["decision"] != "advance":
            raise ValueError("Positive prediction delta must advance")
        _binding(entry["evidence"], f"level[{expected_level}].evidence")
    return value


def render(value):
    validate_trajectory(value)
    lines = [
        "# Evolution trajectory",
        "",
        "This is the per-level record of where prediction improvement came from,",
        "what was learned when it did not improve, and how that learning changed",
        "the next level.",
        "",
    ]
    for entry in value["entries"]:
        origin = entry["prediction_improvement_origin"]
        lines.extend([
            f"## Level {entry['level']}: {entry['changed_component']}",
            "",
            f"- Prediction parent: `{entry['prediction_parent']}`",
            f"- Memory trigger: {entry['memory_trigger']}",
            f"- Score: **{entry['prediction_score']}**",
            f"- Delta mean: **{entry['delta_mean']}**",
            f"- Improvement origin: `{origin['kind']}` — {origin['description']}",
            f"- Decision: `{entry['decision']}`",
            "",
            f"**Research learning:** {entry['research_learning']}",
            "",
            f"**Used next:** {entry['next_round_use']}",
            "",
            f"Evidence: `{entry['evidence']['path']}` (`{entry['evidence']['sha256']}`)",
            "",
        ])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("verify", "render"))
    parser.add_argument("--trajectory", required=True)
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    value = json.loads(Path(args.trajectory).read_text())
    validate_trajectory(value)
    if args.command == "verify":
        print(json.dumps({"levels": len(value["entries"]), "valid": True}, sort_keys=True))
        return
    if not args.output:
        raise ValueError("render requires --output")
    Path(args.output).write_text(render(value) + "\n")


if __name__ == "__main__":
    main()
