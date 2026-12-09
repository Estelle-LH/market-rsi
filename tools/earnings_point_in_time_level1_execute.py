#!/usr/bin/env python3
"""Execute a frozen point-in-time 16-child level, then score once.

The model sees public, cutoff-bounded issuer filings and the frozen mechanisms,
but never a reward.  Each issuer is researched once and produces independent
per-child updates.  All sixteen full candidates are written before the reused
development scorer is imported.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import fcntl
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time


MODEL = "gpt-6.1-sol"
MAX_COMPANY_TURNS = 8
FINAL_REASONING_EFFORT = "low"
FULL_PLAN_SHA256 = "d9d301980815170556cbc5cd24a582d423d4e5764e7fef1012a3be7e29418209"
ENGINE_COMMIT = "7d9a346fce1208a2b8aef9d77502386241a628ae"
ENGINE_FILES = (
    "tools/edgar_forecast_openai.py",
    "tools/edgar_forecast_tools.py",
    "tools/edgar_forecast_budget.py",
    "tools/edgar_forecast_model_pilot.py",
    "tools/earnings_http.py",
    "tools/earnings_night_budget.py",
    "tools/earnings_population_budget.py",
    "tools/earnings_population_model_budget.py",
    "tools/earnings_population_additional_budget.py",
    "tools/earnings_population_additional500_budget.py",
    "tools/earnings_population_source_history.py",
    "benchmarks/edgar_forecast/openai_runtime.json",
)
CIK = re.compile(r"CIK[0-9]{10}")
TARGET = re.compile(r"T[0-9]{3}")
TARGET_HEADER = re.compile(
    r"^###\s+(T[0-9]{3})\s+\|\s+(.*?)\s+\|\s+kind=([^|]+)\s+\|\s+unit=(.*)$",
    re.MULTILINE)
LEGAL_SUFFIXES = {"co", "corp", "corporation", "inc", "industries", "international",
                  "group", "holding", "holdings", "ltd", "de", "nv"}


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def pin(path: Path) -> dict:
    return {"path": str(path.resolve()), "sha256": digest(path.read_bytes())}


def read_bound(path: Path, expected: str) -> dict:
    raw = path.read_bytes()
    if path.is_symlink() or digest(raw) != expected:
        raise ValueError(f"Bound input differs: {path.name}")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("Bound JSON object required")
    return value


def write_json(path: Path, value: object) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False,
                     allow_nan=False).encode() + b"\n"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = None
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        if fd is not None:
            os.close(fd)
    return {"path": str(path.resolve()), "sha256": digest(raw)}


def current_history(ledger: Path) -> dict:
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute(
            "SELECT rowid,id,model,reserved,charged,status FROM requests ORDER BY rowid"
        ).fetchall()
        if db.execute("SELECT blocked FROM config WHERE id=1").fetchone() != (0,):
            raise ValueError("Shared ledger is blocked")
        pending = db.execute(
            "SELECT COUNT(*) FROM requests WHERE status NOT IN ('settled','settled_upper_bound')"
        ).fetchone()[0]
        if pending:
            raise ValueError("Shared ledger has pending requests")
    return {"max_rowid": rows[-1][0] if rows else 0,
            "request_count": len(rows),
            "charged_nano_usd": sum(row[4] for row in rows),
            "rows_sha256": digest(json.dumps(rows, separators=(",", ":")).encode())}


def normalized_words(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", value.lower())


def company_aliases(companies: list[dict]) -> dict[str, tuple[str, ...]]:
    candidates = {}
    counts = {}
    generic_single_tokens = {
        "advanced", "american", "capital", "champion", "group", "holding",
        "holdings", "industries", "international", "open", "technologies",
    }
    for company in companies:
        words = normalized_words(company.get("company_name", ""))
        while words and words[-1] in LEGAL_SUFFIXES:
            words.pop()
        values = set()
        minimum = 1 if len(words) == 1 else 2
        for size in range(minimum, min(3, len(words)) + 1):
            alias = " ".join(words[:size])
            if len(alias) >= 4:
                values.add(alias)
        if (len(words) > 1 and len(words[0]) >= 5
                and words[0] not in generic_single_tokens):
            values.add(words[0])
        if words:
            values.add(" ".join(words))
        candidates[company["cik"]] = values
        for alias in values:
            counts[alias] = counts.get(alias, 0) + 1
    return {cik: tuple(sorted((alias for alias in values if counts[alias] == 1),
                              key=lambda value: (-len(value), value)))
            for cik, values in candidates.items()}


def contains_alias(text: str, alias: str) -> bool:
    return f" {alias} " in f" {' '.join(normalized_words(text))} "


def universal_sales_revenue_scope(child: dict) -> bool:
    words = " ".join(normalized_words(child.get("target_selection_rule", "")))
    issuer_scope = any(marker in words for marker in
                       ("for each issuer", "within each issuer", "per issuer"))
    period_scope = ("three month" in words
                    or ("three" in words and "six" in words and "nine month" in words))
    return issuer_scope and period_scope and ("sales" in words or "revenue" in words)


def universal_sales_revenue_targets(child: dict, questions_md: str) -> set[str]:
    if not universal_sales_revenue_scope(child):
        return set()
    rule_words = " ".join(normalized_words(child.get("target_selection_rule", "")))
    periods = ("three months", "six months", "nine months") if (
        "six" in rule_words and "nine month" in rule_words) else ("three months",)
    excluded = ("bookings", "annualized recurring revenue", "arr", "contract liability",
                "increase", "change", "growth", "margin", "gross profit", "percentage",
                "per unit", "average")
    selected = set()
    for match in TARGET_HEADER.finditer(questions_md):
        target_id, title, kind, _unit = match.groups()
        words = " ".join(normalized_words(title))
        if (kind.strip() == "amount" and any(period in words for period in periods)
                and ("sales" in words or "revenue" in words)
                and not any(term in words for term in excluded)):
            selected.add(target_id)
    return selected


def universal_margin_scope(child: dict) -> bool:
    words = " ".join(normalized_words(child.get("target_selection_rule", "")))
    return ("percentage targets" in words and "gross profit margin" in words
            and "three month" in words)


def universal_margin_targets(child: dict, questions_md: str) -> set[str]:
    if not universal_margin_scope(child):
        return set()
    selected = set()
    margin_phrases = ("gross margin", "gross profit margin", "gross profit percentage",
                      "gross profit as a percentage", "operating profit margin")
    excluded = ("increase", "change", "growth", "interest rate", "basis point",
                "expense as a percentage", "expense ratio")
    for match in TARGET_HEADER.finditer(questions_md):
        target_id, title, kind, _unit = match.groups()
        words = " ".join(normalized_words(title))
        if (kind.strip() == "percentage"
                and ("three months" in words or "quarter ended" in words)
                and any(phrase in words for phrase in margin_phrases)
                and not any(term in words for term in excluded)):
            selected.add(target_id)
    return selected


def universal_operating_cash_flow_scope(child: dict) -> bool:
    words = " ".join(normalized_words(child.get("target_selection_rule", "")))
    issuer_scope = any(marker in words for marker in
                       ("all and only packet targets", "for each issuer", "within each issuer"))
    return issuer_scope and ("operating cash flow" in words
                             or "cash provided by or used in operating activities" in words)


def universal_operating_cash_flow_targets(child: dict, questions_md: str) -> set[str]:
    if not universal_operating_cash_flow_scope(child):
        return set()
    phrases = ("net cash provided by operating activities",
               "net cash used in operating activities",
               "cash provided by operating activities",
               "cash used in operating activities",
               "operating cash flow", "cash from operating activities")
    excluded = ("inventory", "contract asset", "noncash", "non cash",
                "component", "change in")
    selected = set()
    for match in TARGET_HEADER.finditer(questions_md):
        target_id, title, kind, _unit = match.groups()
        words = " ".join(normalized_words(title))
        if (kind.strip() == "amount" and any(phrase in words for phrase in phrases)
                and not any(term in words for term in excluded)):
            selected.add(target_id)
    return selected


def child_company_map(children: list[dict], companies: list[dict]) -> dict[str, list[dict]]:
    known = {row["cik"] for row in companies}
    aliases = company_aliases(companies)
    result = {cik: [] for cik in known}
    for child in children:
        text = canonical(child).decode()
        ciks = sorted(set(CIK.findall(text)))
        if not ciks:
            ciks = sorted(cik for cik, names in aliases.items()
                          if any(contains_alias(text, alias) for alias in names))
        if not ciks and universal_sales_revenue_scope(child):
            ciks = sorted(company["cik"] for company in companies
                          if universal_sales_revenue_targets(child, company.get("questions_md", "")))
        if not ciks and universal_margin_scope(child):
            ciks = sorted(company["cik"] for company in companies
                          if universal_margin_targets(child, company.get("questions_md", "")))
        if not ciks and universal_operating_cash_flow_scope(child):
            ciks = sorted(company["cik"] for company in companies
                          if universal_operating_cash_flow_targets(
                              child, company.get("questions_md", "")))
        if not ciks or any(cik not in known for cik in ciks):
            raise ValueError(f"Every child needs explicit known issuer identities: {child.get('child_id')}")
        for cik in ciks:
            result[cik].append(child)
    if len({child["child_id"] for rows in result.values() for child in rows}) != len(children):
        raise ValueError("Every child must map to at least one issuer")
    return {cik: rows for cik, rows in sorted(result.items()) if rows}


def response_schema(child_ids: list[str], target_ids: list[str]) -> dict:
    update = {"type": "object", "properties": {
        "target_id": {"type": "string", "enum": target_ids},
        "predicted_value": {"type": "string"}},
        "required": ["target_id", "predicted_value"], "additionalProperties": False}
    result = {"type": "object", "properties": {
        "child_id": {"type": "string", "enum": child_ids},
        "applied": {"type": "boolean"},
        "updates": {"type": "array", "items": update, "maxItems": len(target_ids)},
        "evidence_files": {"type": "array", "items": {"type": "string"}, "maxItems": 24},
        "explanation": {"type": "string"}},
        "required": ["child_id", "applied", "updates", "evidence_files", "explanation"],
        "additionalProperties": False}
    return {"type": "object", "properties": {
        "schema": {"type": "string", "enum": ["earnings_point_in_time_company_execution_v1"]},
        "results": {"type": "array", "items": result,
                    "minItems": len(child_ids), "maxItems": len(child_ids)}},
        "required": ["schema", "results"], "additionalProperties": False}


def allowed_targets(child: dict, cik: str, aliases: tuple[str, ...] = (),
                    questions_md: str = "") -> set[str]:
    text = child.get("target_selection_rule", "")
    update_only = re.search(
        r"\bupdate\s+only\s+(.+?)(?:,\s*(?:explicitly\s+)?(?:holding|using|while)\b|[.;]|$)",
        text, flags=re.IGNORECASE)
    if (update_only is not None and aliases
            and any(contains_alias(text, alias) for alias in aliases)):
        explicit = set(TARGET.findall(update_only.group(1)))
        if explicit:
            return explicit
    select_only = re.search(r"\bselect\s+only\s+([^.;]+)", text, flags=re.IGNORECASE)
    if (select_only is not None and aliases
            and any(contains_alias(select_only.group(1), alias) for alias in aliases)):
        explicit = set(TARGET.findall(select_only.group(1)))
        if explicit:
            return explicit
    occurrences = list(CIK.finditer(text))
    selected = set()
    for index, match in enumerate(occurrences):
        if match.group() != cik:
            continue
        end = occurrences[index + 1].start() if index + 1 < len(occurrences) else len(text)
        segment = text[match.end():end]
        segment = re.split(r"\b(?:using|with)\b", segment, maxsplit=1,
                           flags=re.IGNORECASE)[0]
        selected.update(TARGET.findall(segment))
    if not selected and aliases:
        for segment in re.split(r",|;|\band\b", text, flags=re.IGNORECASE):
            if any(contains_alias(segment, alias) for alias in aliases):
                selected.update(TARGET.findall(segment))
    if not selected:
        selected.update(universal_sales_revenue_targets(child, questions_md))
    if not selected:
        selected.update(universal_margin_targets(child, questions_md))
    if not selected:
        selected.update(universal_operating_cash_flow_targets(child, questions_md))
    if not selected:
        selected.update(TARGET.findall(text))
    if not selected:
        raise ValueError(f"Child has no declared target for {cik}: {child.get('child_id')}")
    return selected


def parse_execution(response: dict, child_ids: list[str], target_ids: list[str],
                    allowed_by_child: dict[str, set[str]] | None = None,
                    parent_values: dict[str, str] | None = None) -> dict:
    if response.get("status") != "completed":
        raise ValueError("Company execution did not complete")
    text = "".join(part.get("text", "") for item in response.get("output", [])
                   if item.get("type") == "message" for part in item.get("content", [])
                   if part.get("type") == "output_text")
    value = json.loads(text)
    return validate_execution(value, child_ids, target_ids, allowed_by_child, parent_values)


def validate_execution(value: dict, child_ids: list[str], target_ids: list[str],
                       allowed_by_child: dict[str, set[str]] | None = None,
                       parent_values: dict[str, str] | None = None) -> dict:
    rows = value.get("results") if isinstance(value, dict) else None
    if (value.get("schema") != "earnings_point_in_time_company_execution_v1"
            or not isinstance(rows, list)
            or sorted(row.get("child_id") for row in rows) != sorted(child_ids)):
        raise ValueError("Exact per-child execution response required")
    allowed = set(target_ids)
    for row in rows:
        updates = row.get("updates")
        if isinstance(updates, list) and parent_values is not None:
            submitted_updates = bool(updates)
            updates = [update for update in updates if str(update.get("predicted_value"))
                       != parent_values.get(update.get("target_id"))]
            row["updates"] = updates
            if submitted_updates and row.get("applied") is True and not updates:
                row["applied"] = False
        if (not isinstance(updates, list)
                or (row.get("applied") is False and updates)
                or (row.get("applied") is True and not updates)):
            raise ValueError("Applied status and updates disagree")
        ids = [update.get("target_id") for update in updates]
        if len(ids) != len(set(ids)) or any(target not in allowed for target in ids):
            raise ValueError("Invalid or duplicate target update")
        if allowed_by_child is not None and any(
                target not in allowed_by_child[row["child_id"]] for target in ids):
            raise ValueError("Child updated an undeclared target")
        for update in updates:
            number = Decimal(update["predicted_value"])
            if not number.is_finite():
                raise ValueError("Finite prediction required")
    return value


def response_turn(path: Path) -> int:
    return int(path.name.split("-", 1)[0])


def merge_candidates(companies: list[dict], executions: dict[str, dict],
                     children: list[dict]) -> dict[str, dict]:
    parent = {row["cik"]: {"predictions": deepcopy(row["parent_predictions"])}
              for row in companies}
    result = {child["child_id"]: deepcopy(parent) for child in children}
    for cik, execution in executions.items():
        for row in execution["results"]:
            candidate = result[row["child_id"]][cik]["predictions"]
            by_target = {item["target_id"]: item for item in candidate}
            for update in row["updates"]:
                by_target[update["target_id"]]["predicted_value"] = update["predicted_value"]
    return result


def select(outcomes: list[dict]) -> list[dict]:
    chosen, families = [], set()
    for row in sorted(outcomes, key=lambda item: (-Decimal(item["score"]["mean"]), item["child_id"])):
        if Decimal(row["score"]["delta_vs_parent"]) <= 0:
            continue
        family = row["mechanism_family"].split(" / ")[0].split(":")[0]
        if family in families:
            continue
        chosen.append(row)
        families.add(family)
        if len(chosen) == 3:
            break
    return chosen


def execute_bound(*, level1: Path, children_sha256: str, input_sha256: str,
                  full_plan_path: Path, engine: Path, package: Path,
                  bundle: Path, output: Path, repository: Path,
                  source_commit: str,
                  resume_from: Path | list[Path] | tuple[Path, ...] | None = None) -> dict:
    if not re.fullmatch(r"[0-9a-f]{64}", children_sha256) or not re.fullmatch(r"[0-9a-f]{64}", input_sha256):
        raise ValueError("Exact level input hashes required")
    output = output.resolve()
    if output.exists():
        raise ValueError("Output must be new")
    own = Path(__file__).resolve()
    engine_head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=engine,
                                 check=True, capture_output=True, text=True).stdout.strip()
    if engine_head != ENGINE_COMMIT:
        raise ValueError("Transport checkout commit differs")
    for relative in ENGINE_FILES:
        path = engine / relative
        committed_engine = subprocess.run(
            ["git", "show", f"{ENGINE_COMMIT}:{relative}"], cwd=engine,
            check=True, capture_output=True).stdout
        if path.is_symlink() or path.read_bytes() != committed_engine:
            raise ValueError(f"Transport dependency differs: {relative}")
    committed = subprocess.run(["git", "show", f"{source_commit}:tools/{own.name}"],
                               cwd=repository, check=True, capture_output=True).stdout
    if own.read_bytes() != committed:
        raise ValueError("Live executor must equal committed Source")
    children_doc = read_bound(level1 / "children.json", children_sha256)
    packet = read_bound(level1 / "input.json", input_sha256)
    full_plan = read_bound(full_plan_path, FULL_PLAN_SHA256)
    children = children_doc.get("children")
    companies = packet.get("companies")
    if not isinstance(children, list) or len(children) != 16 or not isinstance(companies, list) or len(companies) != 25:
        raise ValueError("Exact frozen level and panel required")
    levels = {int(match.group(1)) for child in children
              if (match := re.fullmatch(r"pit-l([0-9]+)-child-[0-9]{2}", child.get("child_id", "")))}
    if len(levels) != 1:
        raise ValueError("One exact point-in-time level required")
    level = levels.pop()
    mapping = child_company_map(children, companies)
    aliases = company_aliases(companies)
    plan_by_cik = {row["cik"]: row for row in full_plan["companies"]}
    if any(cik not in plan_by_cik for cik in mapping):
        raise ValueError("Mapped issuer missing from public plan")

    engine_tools = str((engine / "tools").resolve())
    sys.path.insert(0, engine_tools)
    transport = importlib.import_module("edgar_forecast_openai")
    tool_module = importlib.import_module("edgar_forecast_tools")
    budget_module = importlib.import_module("earnings_population_additional500_budget")
    old_budget = importlib.import_module("earnings_population_budget")
    model_budget = importlib.import_module("earnings_population_model_budget")
    runtime = json.loads((engine / "benchmarks/edgar_forecast/openai_runtime.json").read_text())
    rates = runtime["models"][MODEL]
    config = {"max_input_tokens": runtime["max_input_tokens"],
              "max_output_tokens": runtime["max_output_tokens"],
              "final_max_output_tokens": 6000}
    ledger = old_budget.LEDGER
    baseline = current_history(ledger)
    deadline = datetime.now(timezone.utc) + timedelta(minutes=90)
    deadline_utc = deadline.strftime("%Y-%m-%dT%H:%M:%SZ")
    captured = time.monotonic() + max(0.0, deadline.timestamp() - time.time())
    resume_inputs = (() if resume_from is None else
                     (resume_from,) if isinstance(resume_from, Path) else resume_from)
    resume_sources, resume_bindings = [], []
    for source in resume_inputs:
        source = source.resolve()
        if (not source.is_dir() or not (source / "failure.json").is_file()
                or not (source / "plan.json").is_file()):
            raise ValueError("Regular closed execution resume directory required")
        prior_failure = json.loads((source / "failure.json").read_text())
        prior_plan = json.loads((source / "plan.json").read_text())
        if (prior_failure.get("status") != "FAILED_NO_RETRY"
                or prior_plan.get("level") != level
                or prior_plan.get("level1", {}).get("sha256") != children_sha256
                or prior_plan.get("input", {}).get("sha256") != input_sha256
                or prior_plan.get("companies_researched") != list(mapping)):
            raise ValueError("Closed execution resume binding differs")
        resume_sources.append(source)
        resume_bindings.append(pin(source / "failure.json"))
    output.mkdir(parents=True, mode=0o700)
    plan = {"schema": "earnings_point_in_time_level_execution_plan_v1", "level": level,
            "source_commit": source_commit, "level1": pin(level1 / "children.json"),
            "input": pin(level1 / "input.json"), "companies_researched": list(mapping),
            "children": 16, "score_visible_during_execution": False,
            "heldout_opened": False, "model": MODEL, "deadline_utc": deadline_utc,
            "window_cap_nano_usd": 5_000_000_000, "ledger_baseline": baseline,
            "resume_from_closed_failures": resume_bindings}
    plan_binding = write_json(output / "plan.json", plan)
    lock_path = ledger.parent / ".capacity-runtime.lock"
    executions, execution_bindings, reused_companies = {}, {}, set()
    budget = None
    started = time.time()
    try:
        with lock_path.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if current_history(ledger) != baseline:
                raise ValueError("Ledger advanced after execution plan freeze")
            budget = budget_module.Additional500Budget(
                ledger, additional_amendment_binding=budget_module.binding(),
                amendment_binding=old_budget.amendment_binding(),
                model_amendment_binding=model_budget.binding(), baseline=baseline,
                deadline_utc=deadline_utc, captured_deadline=captured,
                additional_cap_nano_usd=5_000_000_000)
            client = transport.OpenAIHTTP(transport.credential(), timeout=600)
            turn_global = 0
            for cik, relevant in mapping.items():
                company = plan_by_cik[cik]
                tools = tool_module.FilingTools(company)
                targets = TARGET.findall(tools.files["questions.md"])
                targets = list(dict.fromkeys(targets))
                child_ids = [child["child_id"] for child in relevant]
                allowed_by_child = {child["child_id"]: allowed_targets(
                    child, cik, aliases[cik], tools.files["questions.md"])
                                    for child in relevant}
                parent_values = {row["target_id"]: str(row["predicted_value"])
                                 for row in next(company["parent_predictions"] for company in companies
                                                 if company["cik"] == cik)}
                prior_execution = next((source / "companies" / cik / "execution.json"
                                        for source in resume_sources
                                        if (source / "companies" / cik / "execution.json").is_file()), None)
                if prior_execution is not None:
                    value = validate_execution(json.loads(prior_execution.read_text()), child_ids,
                                               targets, allowed_by_child, parent_values)
                    executions[cik] = value
                    execution_bindings[cik] = pin(prior_execution)
                    reused_companies.add(cik)
                    continue
                recovered = None
                for source in reversed(resume_sources):
                    responses = sorted((source / "companies" / cik).glob("*-response.json"),
                                       key=response_turn, reverse=True)
                    for response_path in responses:
                        response = json.loads(response_path.read_text())
                        if response.get("status") != "completed":
                            continue
                        try:
                            recovered = parse_execution(response, child_ids, targets,
                                                        allowed_by_child, parent_values)
                        except (ValueError, TypeError, KeyError, json.JSONDecodeError):
                            continue
                        break
                    if recovered is not None:
                        break
                if recovered is not None:
                    company_dir = output / "companies" / cik
                    company_dir.mkdir(parents=True, exist_ok=False)
                    executions[cik] = recovered
                    execution_bindings[cik] = write_json(company_dir / "execution.json", recovered)
                    reused_companies.add(cik)
                    continue
                context = {"schema": "earnings_point_in_time_company_task_v1",
                           "company": {"cik": cik, "questions_md": tools.files["questions.md"],
                                       "parent_predictions": next(row["parent_predictions"] for row in companies if row["cik"] == cik)},
                           "frozen_children": relevant, "reward_visible": False,
                           "instruction": "Execute every child independently. Follow its gates and update rule exactly. Abstain when evidence is insufficient. Do not blend children."}
                history = [{"role": "user", "content": json.dumps(context, sort_keys=True, ensure_ascii=False)}]
                company_dir = output / "companies" / cik
                company_dir.mkdir(parents=True, exist_ok=False)
                final_value = None
                for local_turn in range(1, MAX_COMPANY_TURNS + 1):
                    turn_global += 1
                    closing = {"role": "user", "content": (
                        "Research is closed. Return each frozen child independently. Use no new evidence "
                        "and emit only the declared JSON. Keep each explanation concise (at most 80 words).")}
                    final_request = {"model": MODEL, "input": [*history, closing],
                        "instructions": "Use only the public filing sandbox and frozen mechanisms. Never use or infer rewards or hidden answers.",
                        "reasoning": {"effort": FINAL_REASONING_EFFORT}, "parallel_tool_calls": False,
                        "tools": tool_module.TOOLS, "tool_choice": "none",
                        "text": {"format": {"type": "json_schema", "name": "earnings_point_in_time_company_execution_v1",
                                             "strict": True, "schema": response_schema(child_ids, targets)}}}
                    emergency_final_request = deepcopy(final_request)
                    emergency_final_request["reasoning"] = {"effort": rates["effort"]}
                    if local_turn == MAX_COMPANY_TURNS:
                        response = transport.budgeted_response(client, final_request, rates,
                            transport.turn_config(config, True), budget, company_dir, turn_global)
                        final = True
                    else:
                        request = {"model": MODEL, "input": history,
                            "instructions": "Research the supplied frozen mechanisms independently using only the public filing tools. Gather exact cited values and arithmetic. Do not use rewards or hidden answers.",
                            "reasoning": {"effort": rates["effort"]}, "parallel_tool_calls": False,
                            "tools": tool_module.TOOLS, "tool_choice": "auto",
                            "text": {"format": {"type": "json_schema", "name": "earnings_point_in_time_company_execution_v1",
                                                 "strict": True, "schema": response_schema(child_ids, targets)}}}
                        response, final = transport.budgeted_response(client, request, rates, config,
                            budget, company_dir, turn_global,
                            completion_request=emergency_final_request)
                    items = response["output"]
                    history.extend(items)
                    calls = [item for item in items if item.get("type") == "function_call"]
                    if final or not calls:
                        final_value = parse_execution(response, child_ids, targets, allowed_by_child,
                                                      parent_values)
                        break
                    for call in calls:
                        try:
                            observed = tools.dispatch(call["name"], json.loads(call["arguments"]))
                        except (ValueError, TypeError, KeyError, SyntaxError, ArithmeticError):
                            observed = {"error": "Rejected bounded public filing tool request."}
                        item = {"type": "function_call_output", "call_id": call["call_id"],
                                "output": json.dumps(observed)}
                        history.append(item)
                        write_json(company_dir / f"{turn_global:02d}-tool-{digest(call['call_id'].encode())[:12]}.json", item)
                if final_value is None:
                    raise RuntimeError("Company turn ceiling exhausted")
                executions[cik] = final_value
                execution_bindings[cik] = write_json(company_dir / "execution.json", final_value)
            summary = budget.summary()
    except BaseException as error:
        write_json(output / "failure.json", {"schema": "earnings_point_in_time_level_execution_failure_v1",
            "status": "FAILED_NO_RETRY", "error_type": type(error).__name__,
            "plan": plan_binding, "completed_companies": list(executions),
            "elapsed_seconds": time.time() - started})
        raise
    finally:
        if budget is not None:
            budget.close()

    candidates = merge_candidates(companies, executions, children)
    parent_candidate = {row["cik"]: {"predictions": deepcopy(row["parent_predictions"])} for row in companies}
    parent_binding = write_json(output / "candidates" / "input-parent.json", parent_candidate)
    candidate_bindings = {child_id: write_json(output / "candidates" / f"{child_id}.json", value)
                          for child_id, value in candidates.items()}
    freeze = write_json(output / "candidate-freeze.json", {
        "schema": "earnings_point_in_time_candidate_freeze_v1", "children": candidate_bindings,
        "executions": execution_bindings, "score_visible_before_freeze": False,
        "heldout_opened": False})

    # Reward is opened only after all sixteen candidates have been durably frozen.
    sys.path.insert(0, str(package))
    try:
        sys.modules.pop("coauthor", None)
        coauthor = importlib.import_module("coauthor")
        parent = parent_candidate
        parent_scores = coauthor.scores(bundle, parent)
        parent_points = sum(parent_scores.values())
        if level == 1 and parent_points != Decimal("75"):
            raise ValueError("Expected frozen point-in-time parent to score exactly 3.00")
        outcomes = []
        child_by_id = {child["child_id"]: child for child in children}
        for child_id, candidate in candidates.items():
            scores = coauthor.scores(bundle, candidate)
            points = sum(scores.values())
            changed = sum(1 for cik in parent for left, right in zip(parent[cik]["predictions"], candidate[cik]["predictions"])
                          if left["predicted_value"] != right["predicted_value"])
            outcomes.append({"child_id": child_id,
                "mechanism_family": child_by_id[child_id]["mechanism_family"],
                "score": {"points": str(points), "mean": str(points / Decimal(25)),
                          "delta_vs_parent": str((points - parent_points) / Decimal(25)),
                          "changed_targets": changed},
                "candidate": candidate_bindings[child_id]})
    finally:
        sys.path.pop(0)
        sys.modules.pop("coauthor", None)
    selected = select(outcomes)
    champion_binding = selected[0]["candidate"] if selected else parent_binding
    result = {"schema": "earnings_point_in_time_level_result_v1", "status": "COMPLETE", "level": level,
        "evaluation_scope": "reused_25_company_125_target_development_panel",
        "parent": {"points": str(parent_points), "mean": str(parent_points / Decimal(25))},
        "outcomes": sorted(outcomes, key=lambda row: row["child_id"]),
        "selected_child_ids": [row["child_id"] for row in selected],
        "prediction_champion_id": (selected[0]["child_id"] if selected else "input-parent"),
        "champion_candidate": champion_binding,
        "candidate_freeze": freeze, "provider_budget": summary,
        "heldout_opened": False, "true_historical_point_in_time": False}
    result_binding = write_json(output / "result.json", result)
    receipt = {"schema": "earnings_point_in_time_level_execution_receipt_v1", "level": level,
        "status": "COMPLETE", "plan": plan_binding, "result": result_binding,
        "companies_researched": len(mapping), "children_scored": 16,
        "companies_reused": len(reused_companies),
        "heldout_opened": False, "provider_budget": summary}
    write_json(output / "receipt.json", receipt)
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--level1", type=Path, required=True)
    parser.add_argument("--children-sha256", required=True)
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--full-plan", type=Path, required=True)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-repository", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--resume-from", type=Path, action="append")
    args = parser.parse_args()
    result = execute_bound(level1=args.level1, children_sha256=args.children_sha256,
        input_sha256=args.input_sha256, full_plan_path=args.full_plan, engine=args.engine,
        package=args.package, bundle=args.bundle, output=args.output,
        repository=args.source_repository, source_commit=args.source_commit,
        resume_from=args.resume_from)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
