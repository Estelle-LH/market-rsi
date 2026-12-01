"""Fail-closed prospective admission contract for one frozen earnings run.

Validation never launches a process or calls a provider.  It proves only that
the declared Source, candidate, evaluation, privacy, financial, runtime, owner,
clock and closure receipts form one internally consistent launch package.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import earnings_evaluation_protocol as evaluation
import earnings_frontier16 as frontier


SCHEMA = "earnings_live_admission_v1"
DESTINATION = "https://api.openai.com/v1/responses"
LOCAL_EXCLUSIONS = {
    "complete_local_memory", "private_archives", "private_reasoning",
    "credentials", "qa", "heldout",
}
TERMINAL_STATES = ["COMPLETE", "FAILED", "BLOCKED", "EXPIRED"]


def _time(value, label):
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        raise ValueError(f"{label} must be RFC3339 UTC") from None
    if not value.endswith("Z") or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{label} must be RFC3339 UTC")
    return parsed


def _bool(value, label, expected=True):
    if type(value) is not bool or value is not expected:
        raise ValueError(f"{label} must be {expected}")


def _int(value, label, *, positive=False):
    if type(value) is not int or value < (1 if positive else 0):
        raise ValueError(f"{label} must be a {'positive' if positive else 'nonnegative'} integer")


def validate(eval_plan, admission, *, now=None):
    evaluation.validate_plan(eval_plan)
    fields = {"schema", "experiment_id", "run_id", "source", "candidate",
              "evaluation_plan", "review", "input", "financial", "runtime",
              "owner", "privacy", "clock", "closure", "decision"}
    if (not isinstance(admission, dict) or set(admission) != fields
            or admission["schema"] != SCHEMA
            or admission["experiment_id"] != eval_plan["experiment_id"]):
        raise ValueError("Exact live-admission manifest required")
    frontier._identifier(admission["run_id"], "run ID")

    source = admission["source"]
    source_fields = {"commit", "manifest", "annotated_tag", "tag_receipt",
                     "published_to_user_origin", "working_tree_clean"}
    if (not isinstance(source, dict) or set(source) != source_fields
            or source["commit"] != eval_plan["source_commit"]
            or frontier.COMMIT.fullmatch(source["commit"]) is None):
        raise ValueError("Admission Source must equal the frozen evaluation Source")
    frontier._binding(source["manifest"], "Source manifest")
    frontier._text(source["annotated_tag"], "annotated release tag", 200)
    frontier._binding(source["tag_receipt"], "published tag receipt")
    _bool(source["published_to_user_origin"], "published Source release")
    _bool(source["working_tree_clean"], "clean Source worktree")

    if admission["candidate"] != eval_plan["candidate"]:
        raise ValueError("Admission candidate must equal the frozen evaluation candidate")
    frontier._binding(admission["candidate"]["artifact"], "admission candidate")
    frontier._binding(admission["evaluation_plan"], "evaluation plan artifact")

    review = admission["review"]
    review_fields = {"tests", "independent_static_review", "synthetic_canary",
                     "tests_passed", "review_passed", "canary_passed",
                     "reviewed_source_commit"}
    if (not isinstance(review, dict) or set(review) != review_fields
            or review["reviewed_source_commit"] != source["commit"]):
        raise ValueError("Review must bind the exact Source commit")
    for key in ("tests", "independent_static_review", "synthetic_canary"):
        frontier._binding(review[key], key.replace("_", " "))
    for key in ("tests_passed", "review_passed", "canary_passed"):
        _bool(review[key], key.replace("_", " "))

    inputs = admission["input"]
    input_fields = {"sealed_input", "token_count_receipt", "counted_tokens",
                    "max_input_tokens", "count_matches_sealed_input"}
    if not isinstance(inputs, dict) or set(inputs) != input_fields:
        raise ValueError("Exact sealed-input declaration required")
    frontier._binding(inputs["sealed_input"], "sealed input")
    frontier._binding(inputs["token_count_receipt"], "token count receipt")
    _int(inputs["counted_tokens"], "counted tokens", positive=True)
    _int(inputs["max_input_tokens"], "maximum input tokens", positive=True)
    if inputs["counted_tokens"] > inputs["max_input_tokens"]:
        raise ValueError("Sealed input exceeds its frozen token ceiling")
    _bool(inputs["count_matches_sealed_input"], "sealed-input count match")

    financial = admission["financial"]
    financial_fields = {"ledger", "activation_receipt", "available_nano_usd",
                        "reserved_nano_usd", "pending_nano_usd",
                        "shared_window_limit_nano_usd", "registration_repeated"}
    if not isinstance(financial, dict) or set(financial) != financial_fields:
        raise ValueError("Exact financial declaration required")
    frontier._binding(financial["ledger"], "sole ledger")
    frontier._binding(financial["activation_receipt"], "activated budget receipt")
    for key in ("available_nano_usd", "reserved_nano_usd", "pending_nano_usd",
                "shared_window_limit_nano_usd"):
        _int(financial[key], key.replace("_", " "))
    if financial["registration_repeated"] is not False:
        raise ValueError("Existing budget registration must not be repeated")
    if financial["shared_window_limit_nano_usd"] != 5_000_000_000:
        raise ValueError("Original shared USD5 window limit required")
    liability = financial["reserved_nano_usd"] + financial["pending_nano_usd"]
    if liability > financial["available_nano_usd"] or liability > financial["shared_window_limit_nano_usd"]:
        raise ValueError("Reserved plus pending liability exceeds an active financial limit")

    runtime = admission["runtime"]
    runtime_fields = {"python_runtime", "dependency_lock", "docker_image_digest",
                      "docker_identity_receipt", "docker_probe_seconds", "provider",
                      "destination", "model"}
    if not isinstance(runtime, dict) or set(runtime) != runtime_fields:
        raise ValueError("Exact runtime declaration required")
    frontier._binding(runtime["python_runtime"], "Python runtime")
    frontier._binding(runtime["dependency_lock"], "dependency lock")
    if (not isinstance(runtime["docker_image_digest"], str)
            or not runtime["docker_image_digest"].startswith("sha256:")
            or frontier.SHA256.fullmatch(runtime["docker_image_digest"][7:]) is None):
        raise ValueError("Exact Docker image digest required")
    frontier._binding(runtime["docker_identity_receipt"], "Docker identity receipt")
    if type(runtime["docker_probe_seconds"]) not in (int, float) or type(runtime["docker_probe_seconds"]) is bool:
        raise ValueError("Numeric Docker probe duration required")
    if not 0 <= runtime["docker_probe_seconds"] <= 8:
        raise ValueError("Docker identity probe must pass within eight seconds")
    if runtime["provider"] != "openai" or runtime["destination"] != DESTINATION:
        raise ValueError("Approved OpenAI Responses destination required")
    frontier._text(runtime["model"], "model identity", 200)

    owner = admission["owner"]
    owner_fields = {"owner_id", "single_owner", "max_company_concurrency",
                    "serial_controller_author_review", "one_request_per_company"}
    if not isinstance(owner, dict) or set(owner) != owner_fields:
        raise ValueError("Exact owner declaration required")
    frontier._identifier(owner["owner_id"], "owner ID")
    _bool(owner["single_owner"], "single owner")
    _int(owner["max_company_concurrency"], "company concurrency", positive=True)
    if owner["max_company_concurrency"] > 8:
        raise ValueError("Company concurrency exceeds the original rolling-eight limit")
    _bool(owner["serial_controller_author_review"], "serial Controller/Author/Review")
    _bool(owner["one_request_per_company"], "one request per company")

    privacy = admission["privacy"]
    privacy_fields = {"payload_manifest", "public_source_qualified_only", "destination",
                      "local_exclusions", "private_fields_logged"}
    if not isinstance(privacy, dict) or set(privacy) != privacy_fields:
        raise ValueError("Exact privacy declaration required")
    frontier._binding(privacy["payload_manifest"], "public payload manifest")
    _bool(privacy["public_source_qualified_only"], "public Source-qualified payload")
    if privacy["destination"] != DESTINATION:
        raise ValueError("Privacy destination must equal the approved endpoint")
    if not isinstance(privacy["local_exclusions"], list) or set(privacy["local_exclusions"]) != LOCAL_EXCLUSIONS:
        raise ValueError("Every required private category must remain local")
    if privacy["private_fields_logged"] is not False:
        raise ValueError("Private fields must not be logged")

    clock = admission["clock"]
    clock_fields = {"prepared_at_utc", "planned_start_utc", "latest_start_utc",
                    "owner_deadline_utc", "closure_deadline_utc",
                    "owner_seconds", "closure_seconds"}
    if not isinstance(clock, dict) or set(clock) != clock_fields:
        raise ValueError("Exact fixed-clock declaration required")
    prepared = _time(clock["prepared_at_utc"], "prepared_at_utc")
    planned = _time(clock["planned_start_utc"], "planned_start_utc")
    latest = _time(clock["latest_start_utc"], "latest_start_utc")
    owner_deadline = _time(clock["owner_deadline_utc"], "owner_deadline_utc")
    closure_deadline = _time(clock["closure_deadline_utc"], "closure_deadline_utc")
    if clock["owner_seconds"] != 5400 or clock["closure_seconds"] != 600:
        raise ValueError("Original 90-minute owner and 600-second closure clocks required")
    if not prepared <= planned <= latest:
        raise ValueError("Prepared, planned and latest-start times are inconsistent")
    if latest + timedelta(seconds=clock["owner_seconds"]) > owner_deadline:
        raise ValueError("A full owner clock does not fit after the latest start")
    if owner_deadline + timedelta(seconds=clock["closure_seconds"]) != closure_deadline:
        raise ValueError("Closure deadline must preserve the full 600-second closure")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("Admission validation time must be timezone-aware")
    if current < prepared or current > latest:
        raise ValueError("Admission is not currently within its fixed preparation/start window")

    closure = admission["closure"]
    closure_fields = {"operator", "fee_reconciliation", "memory_reconciliation",
                      "terminal_states", "append_only_history", "cleanup_receipt_required"}
    if not isinstance(closure, dict) or set(closure) != closure_fields:
        raise ValueError("Exact closure declaration required")
    for key in ("operator", "fee_reconciliation", "memory_reconciliation"):
        frontier._binding(closure[key], key.replace("_", " "))
    if closure["terminal_states"] != TERMINAL_STATES:
        raise ValueError("Every truthful terminal state must be supported")
    _bool(closure["append_only_history"], "append-only history")
    _bool(closure["cleanup_receipt_required"], "cleanup receipt")

    if admission["decision"] != "READY":
        raise ValueError("A fully valid admission package must declare READY")
    return admission
