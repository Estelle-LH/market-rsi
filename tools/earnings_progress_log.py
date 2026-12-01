"""Append-only, evidence-bound progress logging for earnings research.

The machine log and human diary describe observable actions and decisions. They
must never contain credentials, protected payload bodies, or hidden reasoning.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile


SCHEMA = "earnings_research_progress_event_v1"
LAYERS = {
    "execution_harness", "research_process", "predictor_R", "predictor_H",
    "memory", "data", "evaluation", "mixed", "none",
}
STATUSES = {"PLANNED", "IN_PROGRESS", "PASS", "FAIL", "BLOCKED", "COMPLETE"}
EVALUATION_SCOPES = {"none", "engineering", "discovery", "confirmation"}
PREDICTION_DECISIONS = {
    "not_evaluated", "discovery_advance", "confirmed_advance", "retain_parent",
    "inconclusive", "variance_only", "not_applicable",
}
DEVELOPMENT_DECISIONS = {
    "test_promising_idea", "adopt_capability", "advance_prediction_branch",
    "retain_followup", "stop_recipe", "not_yet_decided", "not_applicable",
}
ATTRIBUTION = {"attributed", "mixed", "unconfirmed", "variance", "not_applicable"}
CLAIMS = {
    "execution_harness_improvement", "research_process_improvement",
    "prediction_discovery_improvement", "prediction_confirmed_improvement",
}
FIELDS = {
    "schema", "event_id", "experiment_id", "sequence", "timestamp_utc", "step",
    "status", "change_layers", "author", "actual_parents", "observed_problem",
    "proposed_change", "expected_benefit", "actual_result_or_uncertainty",
    "what_persists", "plain_language", "evaluation_scope", "prediction_decision",
    "development_decision", "attribution_status", "attribution_evidence",
    "actual_use", "measured_benefit", "improvement_claims", "evidence",
    "cost_nano_usd", "next_action", "previous_event_sha256", "event_sha256",
}
PLAIN_FIELDS = {"what", "why", "observed", "next"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"OPENAI_API_KEY\s*=\s*\S+", re.I),
    re.compile(r"(?:passphrase|password|secret)\s*[:=]\s*\S+", re.I),
    re.compile(r"Authorization\s*:\s*Bearer\s+\S+", re.I),
    re.compile(r"/Users/[^/\s]+/"),
)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _text(value, label, *, optional=False, limit=4000):
    if value is None and optional:
        return
    if not isinstance(value, str) or (not optional and not value.strip()) or len(value) > limit:
        raise ValueError(f"{label} must be a bounded {'optional ' if optional else ''}string")
    if any(pattern.search(value) for pattern in SECRET_PATTERNS):
        raise ValueError(f"{label} contains a credential or personal absolute path")


def _binding(value, label):
    if not isinstance(value, dict) or set(value) != {"path", "sha256"}:
        raise ValueError(f"{label} must be an exact path/SHA-256 binding")
    path = value["path"]
    _text(path, label + ".path", limit=1000)
    posix = PurePosixPath(path)
    if posix.is_absolute() or ".." in posix.parts or path in {"", "."}:
        raise ValueError(f"{label} path must be repository/package relative")
    if not isinstance(value["sha256"], str) or SHA256.fullmatch(value["sha256"]) is None:
        raise ValueError(f"{label} requires lowercase SHA-256")


def _bindings(values, label):
    if not isinstance(values, list):
        raise ValueError(f"{label} must be a list")
    for index, value in enumerate(values):
        _binding(value, f"{label}[{index}]")


def event_hash(event):
    return digest({key: value for key, value in event.items() if key != "event_sha256"})


def validate_event(event, previous=None):
    """Validate one event and its optional preceding event."""
    if not isinstance(event, dict) or set(event) != FIELDS:
        raise ValueError("Exact progress-event fields required")
    if event["schema"] != SCHEMA:
        raise ValueError("Unknown progress-event schema")
    for label in ("event_id", "experiment_id"):
        if not isinstance(event[label], str) or ID.fullmatch(event[label]) is None:
            raise ValueError(f"Bounded {label} required")
    if type(event["sequence"]) is not int or event["sequence"] < 1:
        raise ValueError("Positive integer sequence required")
    _text(event["step"], "step", limit=300)
    _text(event["author"], "author", limit=200)
    for label in ("observed_problem", "proposed_change", "expected_benefit",
                  "actual_result_or_uncertainty", "what_persists", "next_action"):
        _text(event[label], label)
    try:
        stamp = datetime.fromisoformat(event["timestamp_utc"].replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        raise ValueError("RFC3339 UTC timestamp required") from None
    if not event["timestamp_utc"].endswith("Z") or stamp.utcoffset() != timezone.utc.utcoffset(stamp):
        raise ValueError("RFC3339 UTC timestamp required")
    if event["status"] not in STATUSES:
        raise ValueError("Unknown progress status")
    layers = event["change_layers"]
    if (not isinstance(layers, list) or not layers or len(layers) != len(set(layers))
            or any(layer not in LAYERS for layer in layers)):
        raise ValueError("Distinct declared change layers required")
    parents = event["actual_parents"]
    if not isinstance(parents, list) or len(parents) != len(set(parents)):
        raise ValueError("Distinct actual parents required")
    for index, parent in enumerate(parents):
        _text(parent, f"actual_parents[{index}]", limit=200)
    plain = event["plain_language"]
    if not isinstance(plain, dict) or set(plain) != PLAIN_FIELDS:
        raise ValueError("Exact plain-language explanation required")
    for key in sorted(PLAIN_FIELDS):
        _text(plain[key], "plain_language." + key)
    if event["evaluation_scope"] not in EVALUATION_SCOPES:
        raise ValueError("Unknown evaluation scope")
    if event["prediction_decision"] not in PREDICTION_DECISIONS:
        raise ValueError("Unknown prediction decision")
    if event["development_decision"] not in DEVELOPMENT_DECISIONS:
        raise ValueError("Unknown development decision")
    if event["attribution_status"] not in ATTRIBUTION:
        raise ValueError("Unknown attribution status")
    _bindings(event["attribution_evidence"], "attribution_evidence")
    _bindings(event["evidence"], "evidence")
    if type(event["actual_use"]) is not bool:
        raise ValueError("actual_use must be boolean")
    _text(event["measured_benefit"], "measured_benefit", optional=True)
    if not event["actual_use"] and event["measured_benefit"] is not None:
        raise ValueError("Unused capability cannot claim measured benefit")
    claims = event["improvement_claims"]
    if (not isinstance(claims, list) or len(claims) != len(set(claims))
            or any(claim not in CLAIMS for claim in claims)):
        raise ValueError("Known distinct improvement claims required")
    if type(event["cost_nano_usd"]) is not int or event["cost_nano_usd"] < 0:
        raise ValueError("Nonnegative integer cost required")
    if len(layers) > 1 and event["attribution_status"] == "attributed" and not event["attribution_evidence"]:
        raise ValueError("Multi-layer attribution requires ablation evidence")
    if event["attribution_status"] == "variance":
        if event["prediction_decision"] != "variance_only" or claims:
            raise ValueError("Variance cannot be labelled improvement")
    evidence = event["evidence"]
    if "execution_harness_improvement" in claims:
        if ("execution_harness" not in layers or not event["actual_use"]
                or not event["measured_benefit"] or not evidence
                or event["development_decision"] != "adopt_capability"):
            raise ValueError("Harness improvement requires actual use and measured evidence")
    if "research_process_improvement" in claims:
        if (not {"research_process", "memory"}.intersection(layers) or not event["actual_use"]
                or not event["measured_benefit"] or not evidence
                or event["development_decision"] != "adopt_capability"):
            raise ValueError("Research improvement requires later use and measured evidence")
    if "prediction_discovery_improvement" in claims:
        if (event["evaluation_scope"] != "discovery"
                or event["prediction_decision"] != "discovery_advance" or not evidence):
            raise ValueError("Discovery gain requires matching evaluated evidence")
    if "prediction_confirmed_improvement" in claims:
        if (event["evaluation_scope"] != "confirmation"
                or event["prediction_decision"] != "confirmed_advance" or not evidence):
            raise ValueError("Confirmed gain requires untouched confirmation evidence")
    if event["prediction_decision"] == "confirmed_advance" and event["evaluation_scope"] != "confirmation":
        raise ValueError("Only confirmation evaluation can confirm prediction improvement")
    if event["prediction_decision"] == "discovery_advance" and event["evaluation_scope"] != "discovery":
        raise ValueError("Discovery advancement requires Discovery scope")
    previous_hash = event["previous_event_sha256"]
    if previous is None:
        if event["sequence"] != 1 or previous_hash is not None:
            raise ValueError("First event must start sequence and hash chain")
    else:
        if (event["sequence"] != previous["sequence"] + 1
                or previous_hash != previous["event_sha256"]
                or event["experiment_id"] != previous["experiment_id"]):
            raise ValueError("Progress sequence/hash/experiment chain differs")
    if not isinstance(event["event_sha256"], str) or event["event_sha256"] != event_hash(event):
        raise ValueError("Progress event hash differs")
    return event


def read_log(path):
    path = Path(path)
    if not path.exists():
        return []
    data = path.read_bytes()
    if data and not data.endswith(b"\n"):
        raise ValueError("Incomplete final JSONL record")
    events = []
    for number, line in enumerate(data.splitlines(), 1):
        try:
            event = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError(f"Invalid JSONL record {number}") from None
        validate_event(event, events[-1] if events else None)
        events.append(event)
    if len({event["event_id"] for event in events}) != len(events):
        raise ValueError("Duplicate event ID")
    return events


def prepare_event(value, previous=None, *, now=None):
    """Fill chain-managed fields, then validate a caller-supplied event body."""
    event = dict(value)
    event["schema"] = SCHEMA
    event["sequence"] = 1 if previous is None else previous["sequence"] + 1
    event["timestamp_utc"] = event.get("timestamp_utc") or (now or datetime.now(timezone.utc)).isoformat().replace("+00:00", "Z")
    event["previous_event_sha256"] = None if previous is None else previous["event_sha256"]
    event["event_sha256"] = ""
    event["event_sha256"] = event_hash(event)
    return validate_event(event, previous)


def render_diary(events):
    lines = ["# Research progress diary", "",
             "Generated from the verified append-only event log. It records observable",
             "actions and evidence, not credentials or hidden reasoning.", ""]
    for event in events:
        plain = event["plain_language"]
        lines += [f"## Step {event['sequence']}: {event['step']}", "",
                  f"- Event: `{event['event_id']}`", f"- Status: `{event['status']}`",
                  f"- Change layer(s): `{', '.join(event['change_layers'])}`",
                  f"- Attribution: `{event['attribution_status']}`",
                  f"- Cost: `${event['cost_nano_usd'] / 1_000_000_000:.9f}`", "",
                  "**What we did**", "", plain["what"], "", "**Why**", "", plain["why"], "",
                  "**What happened**", "", plain["observed"], "", "**Decision**", "",
                  f"Prediction: `{event['prediction_decision']}`. Development: `{event['development_decision']}`.", "",
                  "**What persists**", "", event["what_persists"], "", "**Next**", "", plain["next"], ""]
    return "\n".join(lines).rstrip() + "\n"


def _atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except BaseException:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def append_event(log_path, diary_path, value, *, now=None):
    log_path, diary_path = Path(log_path), Path(diary_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = log_path.with_suffix(log_path.suffix + ".lock")
    with lock_path.open("a+b") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        events = read_log(log_path)
        event = prepare_event(value, events[-1] if events else None, now=now)
        line = canonical(event) + b"\n"
        descriptor = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            if os.write(descriptor, line) != len(line):
                raise OSError("Short append to progress log")
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        events.append(event)
        _atomic_write(diary_path, render_diary(events).encode())
        return event


def _main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    append = sub.add_parser("append")
    append.add_argument("--log", required=True)
    append.add_argument("--diary", required=True)
    append.add_argument("--event", required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--log", required=True)
    render = sub.add_parser("render")
    render.add_argument("--log", required=True)
    render.add_argument("--diary", required=True)
    args = parser.parse_args(argv)
    if args.action == "append":
        value = json.loads(Path(args.event).read_text())
        print(json.dumps(append_event(args.log, args.diary, value), sort_keys=True))
    elif args.action == "verify":
        events = read_log(args.log)
        print(json.dumps({"schema": SCHEMA, "events": len(events), "valid": True}, sort_keys=True))
    else:
        events = read_log(args.log)
        _atomic_write(Path(args.diary), render_diary(events).encode())
        print(json.dumps({"events": len(events), "rendered": True}, sort_keys=True))


if __name__ == "__main__":
    _main()
