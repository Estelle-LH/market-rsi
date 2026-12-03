#!/usr/bin/env python3
"""Run the advisor fresh-evidence routine through the original metered ledger.

The command has two phases. ``prepare`` freezes the public package, 25-company
baseline, local bundle identity, engine Source files and sole-ledger prefix.
``run`` refuses any drift, holds the original owner lock, and resumes only from
already settled role responses.  It never opens QA or heldout data; scoring is
an explicit later phase in the advisor package.
"""
from __future__ import annotations

import argparse
import ast
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import fcntl
from fractions import Fraction
import hashlib
import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys

import earnings_amount_fresh_company as amount_profile
import earnings_amount_consistency_proposal as amount_proposal
import earnings_bounded_direct_company as bounded_profile
import earnings_bounded_direct_proposal as bounded_proposal
import earnings_family_selector_company as selector_profile
import earnings_next_experiment_proposal as next_proposal
import earnings_verified_amount_company as verified_profile
import earnings_verified_amount_proposal as verified_proposal

sys.dont_write_bytecode = True


SCHEMA = "round18_fresh_evidence_live_plan_v3"
ROLES = ("plan", "select", "forecast")
ROLE_OUTPUT_TOKENS = {"plan": 8_000, "select": 8_000, "forecast": 16_000}
HTTP_TIMEOUT_SECONDS = 600
RESEARCH_PROFILES = {
    "original": None,
    amount_profile.PROFILE: amount_profile.PROMPT_SHA256,
    selector_profile.PROFILE: selector_profile.PROMPT_SHA256,
    verified_profile.PROFILE: verified_profile.PROMPT_SHA256,
    bounded_profile.PROFILE: bounded_profile.PROMPT_SHA256,
}
ENGINE_NON_PYTHON_FILES = (
    "benchmarks/edgar_forecast/openai_runtime.json",
)
ENGINE_ROOT_MODULES = (
    "edgar_forecast_openai",
    "edgar_forecast_tools",
    "earnings_night_budget",
    "earnings_population_budget",
    "earnings_population_model_budget",
    "earnings_population_additional_budget",
    "earnings_population_additional500_budget",
)
SHA256 = re.compile(r"[0-9a-f]{64}")
GIT_SHA = re.compile(r"[0-9a-f]{40}")
CIK = re.compile(r"CIK[0-9]{10}")
ADVISOR_MANIFEST_SHA256 = "7263b33ee639101fa5fc73c932d9f1dc9a2c1ca082c2ee3fce4436d3d92f0944"
FIXED_INPUTS_SHA256 = "1a2b7ff5774f544e630842ef6171e9cfb7eb83eadc1db7553b1caf555ab8d97e"
PARENT_SHA256 = "b6dbb70ac59b4eeac36935de0b990ed0b3e69f2c49036ae22e28f257e3309286"
PARENT_NODE_ID = "advisor352-full-discovery@3.80"
PROPOSAL_SHA256_BY_PROFILE = {
    "original": "e3f7dae0e98fda2ee9178fa3f892ee1ce0f909785df620b0cded995164eb9a2e",
    amount_profile.PROFILE: "e9014946e4067e6a3b0e63ae823ea6c0bcb81241b2747dae13a8474fe73e37c5",
    verified_profile.PROFILE: "ea13c8085cc4950512098bf9395663723c00aa21bd572f93d4666c33603bd7ce",
    bounded_profile.PROFILE: "dd91e99cce64f02b922ff7cbbb191b0c490794f8e678591a445643fc0f8c0580",
}
EXPECTED_CIKS = (
    "CIK0000003545", "CIK0000004457", "CIK0000017313", "CIK0000021076",
    "CIK0000037472", "CIK0000055242", "CIK0000057515", "CIK0000063296",
    "CIK0000069633", "CIK0000080420", "CIK0000090896", "CIK0000100493",
    "CIK0000278166", "CIK0000310354", "CIK0000352991", "CIK0000724004",
    "CIK0000831378", "CIK0000849146", "CIK0000854775", "CIK0000876523",
    "CIK0000880807", "CIK0000927653", "CIK0000936528", "CIK0000946581",
    "CIK0001002638",
)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest_bytes(value):
    return hashlib.sha256(value).hexdigest()


def digest_file(path):
    return digest_bytes(Path(path).read_bytes())


def binding(path):
    path = Path(path).resolve()
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Regular file required: {path.name}")
    return {"path": str(path), "sha256": digest_file(path)}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_new(path, value, *, mode=0o600):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False,
                     allow_nan=False).encode() + b"\n"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = None
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        if fd is not None:
            os.close(fd)
    return {"path": str(path.resolve()), "sha256": digest_bytes(raw)}


def write_bytes_new(path, raw, *, mode=0o600):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(fd, "wb") as stream:
            fd = None
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        if fd is not None:
            os.close(fd)


def bind_engine_source(provenance, commit):
    """Bind committed-clean files and explicitly quarantine dirty Python files."""
    provenance = Path(provenance).resolve()
    result = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", commit, "--", "tools",
         "configs/earnings_coevolution", *ENGINE_NON_PYTHON_FILES], cwd=provenance, check=True,
        capture_output=True, text=True)
    names = []
    for name in result.stdout.splitlines():
        if (name in ENGINE_NON_PYTHON_FILES
                or name.startswith("configs/earnings_coevolution/") and name.endswith(".json")
                or name.startswith("tools/") and name.endswith(".py")):
            names.append(name)
    names = sorted(set(names))
    if not set(ENGINE_NON_PYTHON_FILES) <= set(names):
        raise ValueError("Frozen engine runtime configuration is missing")
    trusted, excluded = {}, {}
    for name in names:
        path = provenance / name
        committed = committed_file(provenance, name, commit)
        if path.is_file() and not path.is_symlink() and path.read_bytes() == committed:
            trusted[name] = binding(path)
        else:
            excluded[name] = {
                "path": str(path),
                "current_sha256": digest_file(path) if path.is_file() else None,
                "committed_sha256": digest_bytes(committed),
            }
    if any(name in excluded for name in ENGINE_NON_PYTHON_FILES):
        raise ValueError("Frozen engine runtime configuration differs from Git")
    return trusted, excluded


def source_status(root):
    raw = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"],
        cwd=root, check=True, capture_output=True).stdout
    return {"sha256": digest_bytes(raw), "bytes": len(raw)}


def materialize_bundle_view(bundle, destination):
    """Copy only executable portable source and link the unchanged visible filings."""
    bundle = Path(bundle).resolve()
    destination = Path(destination).resolve()
    source = bundle / "source-portable" / "tools"
    visible = bundle / "private" / "evaluation-inputs" / "visible"
    if not source.is_dir() or not visible.is_dir():
        raise ValueError("Portable source or fixed visible filing snapshot is missing")
    names = []
    for path in sorted(source.rglob("*.py")):
        name = str(Path("source-portable/tools") / path.relative_to(source))
        write_bytes_new(destination / name, path.read_bytes())
        names.append(name)
    link = destination / "private" / "evaluation-inputs" / "visible"
    link.parent.mkdir(parents=True, mode=0o700)
    os.symlink(str(visible), link, target_is_directory=True)
    return names, visible


def git_value(root, *args):
    result = subprocess.run(["git", *args], cwd=root, check=True,
                            capture_output=True, text=True)
    return result.stdout.strip()


def committed_file(root, relative, commit):
    result = subprocess.run(["git", "show", f"{commit}:{relative}"], cwd=root,
                            check=True, capture_output=True)
    return result.stdout


def loaded_engine_files(engine):
    engine = Path(engine).resolve()
    result = set()
    for module in tuple(sys.modules.values()):
        source = getattr(module, "__file__", None)
        if not source:
            continue
        path = Path(source).resolve()
        if path.suffix == ".py" and path.is_relative_to(engine):
            result.add(str(path.relative_to(engine)))
    return result


def loaded_root_files(root):
    root = Path(root).resolve()
    result = set()
    for module in tuple(sys.modules.values()):
        path = getattr(module, "__file__", None)
        if not path:
            continue
        resolved = Path(path).resolve()
        if resolved.is_relative_to(root) and resolved.suffix == ".py":
            result.add(str(resolved.relative_to(root)))
    return result


def verify_loaded_root(root, expected_files):
    loaded = loaded_root_files(root)
    if not loaded <= set(expected_files):
        raise ValueError("A loaded portable module is outside the frozen Source view")
    for name in loaded:
        item = expected_files[name]
        if (Path(item["path"]) != Path(root).resolve() / name
                or digest_file(item["path"]) != item["sha256"]):
            raise ValueError("Loaded portable Source bytes changed")


def engine_dependency_closure(engine):
    """Return every local Python file reachable by a literal import.

    Imports inside functions are included because AST walking is not limited to
    module-level statements. Literal ``importlib.import_module`` and
    ``__import__`` calls are included as well. The live import check later
    rejects any loaded local module outside this precommitted closure.
    """
    engine = Path(engine).resolve()
    tools = engine / "tools"
    modules = {}
    for path in tools.rglob("*.py"):
        relative = path.relative_to(tools)
        parts = list(relative.with_suffix("").parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        if parts:
            modules[".".join(parts)] = path

    def local_names(tree):
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names.add(node.module)
                names.update(node.module + "." + alias.name for alias in node.names)
            elif (isinstance(node, ast.Call) and node.args
                  and isinstance(node.args[0], ast.Constant)
                  and isinstance(node.args[0].value, str)):
                if isinstance(node.func, ast.Name) and node.func.id == "__import__":
                    names.add(node.args[0].value)
                elif (isinstance(node.func, ast.Attribute)
                      and isinstance(node.func.value, ast.Name)
                      and node.func.value.id == "importlib"
                      and node.func.attr == "import_module"):
                    names.add(node.args[0].value)
        return names

    pending = list(ENGINE_ROOT_MODULES)
    visited = set()
    files = set()
    while pending:
        name = pending.pop()
        candidates = [name]
        while "." in candidates[-1]:
            candidates.append(candidates[-1].rsplit(".", 1)[0])
        local = next((candidate for candidate in candidates if candidate in modules), None)
        if local is None or local in visited:
            continue
        visited.add(local)
        path = modules[local]
        files.add(str(path.relative_to(engine)))
        tree = ast.parse(path.read_bytes(), filename=str(path))
        for imported in local_names(tree):
            if imported in modules or any(imported.startswith(prefix + ".") for prefix in modules):
                pending.append(imported)
            else:
                top = imported.split(".", 1)[0]
                if top in modules:
                    pending.append(top)
    return files


def verify_loaded_engine(engine, expected_files, excluded_files):
    expected = set(expected_files)
    closure = engine_dependency_closure(engine) | set(ENGINE_NON_PYTHON_FILES)
    if not closure <= expected | set(excluded_files):
        raise ValueError("Engine dependency closure escaped the frozen Source export")
    loaded = loaded_engine_files(engine)
    if not loaded <= expected:
        raise ValueError("A loaded engine module is outside the frozen dependency closure")
    for name in loaded:
        item = expected_files[name]
        if (Path(item["path"]) != Path(engine).resolve() / name
                or digest_file(item["path"]) != item["sha256"]):
            raise ValueError("Loaded engine dependency bytes changed")


class BoundSourceLoader(importlib.abc.Loader):
    def __init__(self, path, sha256, is_package):
        self.path = Path(path)
        self.sha256 = sha256
        self.package = is_package

    def create_module(self, spec):
        return None

    def is_package(self, fullname):
        return self.package

    def exec_module(self, module):
        raw = self.path.read_bytes()
        if digest_bytes(raw) != self.sha256:
            raise ImportError("Bound local source changed before execution")
        module.__file__ = str(self.path)
        module.__cached__ = None
        if self.package:
            module.__path__ = [str(self.path.parent)]
        exec(compile(raw, str(self.path), "exec"), module.__dict__)


class BoundSourceFinder(importlib.abc.MetaPathFinder):
    """Fail before execution if a local module is unbound, dirty, or quarantined."""
    def __init__(self, root, expected_files):
        self.lexical_root = Path(os.path.abspath(root))
        self.root = Path(root).resolve()
        self.expected_files = expected_files

    def source_name(self, value):
        lexical = Path(os.path.abspath(value))
        for root in (self.lexical_root, self.root):
            if lexical.is_relative_to(root):
                return str(lexical.relative_to(root))
        return None

    def find_spec(self, fullname, path=None, target=None):
        spec = importlib.machinery.PathFinder.find_spec(fullname, path, target)
        origin = getattr(spec, "origin", None) if spec is not None else None
        locations = getattr(spec, "submodule_search_locations", None) if spec is not None else None
        if not origin or origin in {"built-in", "frozen"}:
            if locations and any(self.source_name(item) is not None for item in locations):
                raise ImportError("Unbound local namespace package is not executable")
            return None
        origin_path = Path(os.path.abspath(origin))
        resolved = Path(origin).resolve()
        name = self.source_name(origin_path)
        if name is not None:
            canonical = self.root / name
            if (resolved.suffix != ".py" or not resolved.is_relative_to(self.root)
                    or resolved != canonical):
                raise ImportError("Local engine import must be a bound in-root Python source file")
            item = self.expected_files.get(name)
            if (item is None or Path(item["path"]) != canonical
                    or digest_file(resolved) != item["sha256"]):
                raise ImportError("Local engine module is not in the committed-clean Source set")
            loader = BoundSourceLoader(resolved, item["sha256"],
                                       spec.submodule_search_locations is not None)
            return importlib.util.spec_from_loader(fullname, loader, origin=str(resolved))
        return None


@contextmanager
def bound_source_guard(root, expected_files):
    finder = BoundSourceFinder(root, expected_files)
    sys.meta_path.insert(0, finder)
    try:
        yield
    finally:
        if finder in sys.meta_path:
            sys.meta_path.remove(finder)


def package_manifest(package):
    package = Path(package).resolve()
    manifest = package / "MANIFEST.sha256"
    if (not manifest.is_file() or manifest.is_symlink()
            or digest_file(manifest) != ADVISOR_MANIFEST_SHA256):
        raise ValueError("Advisor package manifest missing")
    entries = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_./-]+)", line)
        if match is None or match.group(2).startswith("/") or ".." in Path(match.group(2)).parts:
            raise ValueError("Invalid advisor package manifest entry")
        path = package / match.group(2)
        if not path.is_file() or path.is_symlink() or digest_file(path) != match.group(1):
            raise ValueError("Advisor package bytes differ from manifest")
        entries[match.group(2)] = match.group(1)
    required = {"fresh_company.py", "fixed-inputs.json", "filing-packets.json",
                "filing-manifests.json", "search-revisions.json", "coauthor.py"}
    if not required <= entries.keys():
        raise ValueError("Advisor package is incomplete")
    if entries["fixed-inputs.json"] != FIXED_INPUTS_SHA256:
        raise ValueError("Advisor fixed Discovery inputs differ")
    return {"manifest": binding(manifest), "entries": entries}


def baseline_shape(package, baseline):
    companies = read_json(Path(package) / "fixed-inputs.json")["companies"]
    forecasts = read_json(baseline)
    if (digest_file(baseline) != PARENT_SHA256
            or tuple(sorted(companies)) != EXPECTED_CIKS
            or set(forecasts) != set(companies) or len(companies) != 25):
        raise ValueError("Expected the exact 25-company Discovery panel")
    for cik, questions in companies.items():
        if CIK.fullmatch(cik) is None:
            raise ValueError("Invalid CIK identity")
        rows = forecasts[cik].get("predictions", [])
        if len(rows) != 5 or {row.get("target_id") for row in rows} != set(questions):
            raise ValueError("Expected five original targets per company")
    return forecasts, sorted(companies)


def experiment_proposal(path, research_profile="original"):
    path = Path(path).resolve()
    expected = PROPOSAL_SHA256_BY_PROFILE.get(research_profile)
    if (expected is None or not path.is_file() or path.is_symlink()
            or digest_file(path) != expected):
        raise ValueError("Exact frozen post-3.80 experiment proposal required")
    value = read_json(path)
    if research_profile == "original":
        next_proposal.validate(value)
    elif research_profile == amount_profile.PROFILE:
        amount_proposal.validate(value)
    elif research_profile == verified_profile.PROFILE:
        verified_proposal.validate(value)
    elif research_profile == bounded_profile.PROFILE:
        bounded_proposal.validate(value)
    else:
        raise ValueError("Research profile has no frozen experiment proposal")
    return {"binding": binding(path), "proposal_id": value["proposal_id"]}


def ledger_snapshot(ledger):
    ledger = Path(ledger).resolve()
    with closing(sqlite3.connect(f"file:{ledger}?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT rowid,id,model,reserved,charged,status FROM requests "
                          "ORDER BY rowid").fetchall()
        pending = sum(row[5] not in {"settled", "settled_upper_bound"} for row in rows)
        config = db.execute("SELECT cap,model_cap,blocked FROM config WHERE id=1").fetchone()
        grants = {}
        for table in ("population_budget_amendments",
                      "population_model_budget_amendments",
                      "population_additional_budget_amendments",
                      "population_additional500_budget_amendments"):
            exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                                (table,)).fetchone()
            grants[table] = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] if exists else 0
    return {
        "max_rowid": rows[-1][0] if rows else 0,
        "request_count": len(rows),
        "charged_nano_usd": sum(row[4] for row in rows),
        "rows_sha256": digest_bytes(canonical(rows)),
        "pending": pending,
        "config": list(config),
        "grant_counts": grants,
    }


def materialize_carry_forward(source_root, output, companies):
    """Copy one consecutive prefix of fully completed companies into a successor."""
    if source_root is None:
        return {"source_plan": None, "companies": [], "files": {}}
    source_root = Path(source_root).resolve()
    source_plan = source_root / "plan.json"
    if not source_root.is_dir() or not source_plan.is_file() or source_plan.is_symlink():
        raise ValueError("Carry-forward source plan missing")
    source_value = read_json(source_plan)
    if source_value.get("output_root") != str(source_root):
        raise ValueError("Carry-forward source root differs from its plan")
    carried = []
    files = {}
    gap_seen = False
    required = [f"{turn:02d}-{kind}.json" for turn in range(1, 4)
                for kind in ("count", "request", "response")] + ["candidate.json", "audit.json"]
    destination_root = Path(output) / "companies"
    destination_root.mkdir(parents=True, exist_ok=True)
    for cik in companies:
        source = source_root / "companies" / cik
        complete = source.is_dir() and all((source / name).is_file() for name in required)
        if not complete:
            gap_seen = True
            continue
        if gap_seen:
            raise ValueError("Carry-forward companies must be one consecutive panel prefix")
        if any((source / name).is_symlink() for name in required):
            raise ValueError("Carry-forward files must be regular local files")
        destination = destination_root / cik
        shutil.copytree(source, destination, copy_function=shutil.copy2)
        unexpected = sorted(path.name for path in destination.iterdir()
                            if path.name not in required)
        if unexpected:
            raise ValueError("Carry-forward company contains unexpected files")
        carried.append(cik)
        files[cik] = {name: binding(destination / name) for name in required}
    return {"source_plan": binding(source_plan), "companies": carried, "files": files}


def carried_request_ids(plan, output):
    """Return only request IDs from exact plan-bound historical carry files."""
    output = Path(output).resolve()
    carry = plan.get("carry_forward", {})
    result = set()
    for cik in carry.get("companies", []):
        company_files = carry.get("files", {}).get(cik, {})
        for turn in range(1, 4):
            name = f"{turn:02d}-request.json"
            item = company_files.get(name, {})
            path = output / "companies" / cik / name
            if (Path(item.get("path", "")) != path or not path.is_file()
                    or digest_file(path) != item.get("sha256")):
                raise ValueError("Carried request binding changed")
            request_id = read_json(path).get("request_id")
            if type(request_id) is not str or not request_id or request_id in result:
                raise ValueError("Carried request identity is malformed or duplicated")
            result.add(request_id)
    return result


def prepare(args):
    package = Path(args.package).resolve()
    bundle = Path(args.bundle).resolve()
    engine_provenance = Path(args.engine_source).resolve()
    ledger = Path(args.ledger).resolve()
    key_file = Path(args.key_file).resolve()
    output = Path(args.output).resolve()
    if output.exists():
        raise ValueError("Fresh output directory required")
    if not bundle.is_dir() or not engine_provenance.is_dir() or not ledger.is_file():
        raise ValueError("Bundle, engine Source, or sole ledger missing")
    forecasts, companies = baseline_shape(package, args.baseline)
    research_profile = getattr(args, "research_profile", "original")
    if research_profile not in RESEARCH_PROFILES:
        raise ValueError("Unknown research profile")
    proposal_proof = experiment_proposal(args.proposal, research_profile)
    package_proof = package_manifest(package)
    key_info = key_file.stat()
    if (not key_file.is_file() or key_file.is_symlink() or key_info.st_uid != os.getuid()
            or stat.S_IMODE(key_info.st_mode) != 0o600):
        raise ValueError("Credential file must be an owner-only regular file")
    engine_head = git_value(engine_provenance, "rev-parse", "HEAD")
    source_head = git_value(Path(__file__).resolve().parents[1], "rev-parse", "HEAD")
    snapshot = ledger_snapshot(ledger)
    if snapshot["pending"] or snapshot["config"][2] != 0:
        raise ValueError("Sole ledger is not idle")
    if any(snapshot["grant_counts"].get(name) != 1 for name in snapshot["grant_counts"]):
        raise ValueError("Activated append-only budget chain is incomplete")
    output.mkdir(parents=True, mode=0o700)
    engine = engine_provenance
    engine_files, engine_excluded = bind_engine_source(engine, engine_head)
    if not engine_dependency_closure(engine) <= set(engine_files) | set(engine_excluded):
        raise ValueError("Engine dependency closure is incomplete")
    bundle_view = output / "bundle-view"
    bundle_names, visible_root = materialize_bundle_view(bundle, bundle_view)
    bundle_source_files = {name: binding(bundle_view / name) for name in bundle_names}
    carry_forward = materialize_carry_forward(
        getattr(args, "carry_root", None), output, companies)
    plan = {
        "schema": SCHEMA,
        "run_id": args.run_id,
        "model": "gpt-6.1-sol",
        "reasoning_effort": "max",
        "research_profile": research_profile,
        "research_prompt_sha256": RESEARCH_PROFILES[research_profile],
        "evaluation_scope": "original_25_company_125_target_discovery",
        "experiment_proposal": proposal_proof,
        "heldout_opened": False,
        "source_commit": source_head,
        "engine_source_commit": engine_head,
        "engine_source_root": str(engine),
        "engine_source_original_checkout": True,
        "engine_files": engine_files,
        "engine_excluded_files": engine_excluded,
        "engine_worktree_status": source_status(engine),
        "advisor_package": package_proof,
        "bundle_root": str(bundle_view),
        "bundle_provenance_root": str(bundle),
        "bundle_visible_root": str(visible_root),
        "bundle_source_files": bundle_source_files,
        "baseline": binding(args.baseline),
        "companies": companies,
        "roles": list(ROLES),
        "role_max_output_tokens": ROLE_OUTPUT_TOKENS,
        "http_timeout_seconds": HTTP_TIMEOUT_SECONDS,
        "ledger": binding(ledger),
        "ledger_prefix": snapshot,
        "carry_forward": carry_forward,
        "credential_file": {"path": str(key_file), "mode": "0600", "value_logged": False},
        "output_root": str(output),
        "privacy": {
            "provider_destination": "https://api.openai.com/v1/responses",
            "public_filing_and_public_forecast_payloads_only": True,
            "qa_read_during_generation": False,
            "heldout_read": False,
            "credentials_logged": False,
        },
        "calls_expected": 75,
        "candidate_parent_sha256": digest_file(args.baseline),
        "candidate_parent_node_id": PARENT_NODE_ID,
        "status": "PREPARED_NOT_LAUNCHED",
    }
    plan_binding = write_new(output / "plan.json", plan)
    write_new(output / "events" / "000-prepared.json", {
        "schema": "round18_fresh_evidence_event_v1", "event": "prepared",
        "run_id": args.run_id, "plan": plan_binding, "api_calls": 0,
        "cost_nano_usd": 0, "plain_language": (
            "Frozen the 3.80 Discovery parent, exact post-3.80 proposal, public advisor package, 25-company order, "
            f"{research_profile} research profile, engine Source and existing idle ledger. "
            "No model or private scorer was opened."),
    })
    print(json.dumps({"status": "PREPARED", "plan": plan_binding,
                      "companies": len(companies), "expected_calls": 75}, sort_keys=True))


def load_plan(path, expected_sha256):
    path = Path(path).resolve()
    if (type(expected_sha256) is not str or SHA256.fullmatch(expected_sha256) is None
            or digest_file(path) != expected_sha256):
        raise ValueError("Prepared live-plan hash differs")
    plan = read_json(path)
    if plan.get("schema") != SCHEMA or plan.get("status") != "PREPARED_NOT_LAUNCHED":
        raise ValueError("Exact prepared Round18 live plan required")
    if path != Path(plan["output_root"]) / "plan.json":
        raise ValueError("Plan escaped its frozen output root")
    return plan


def credential(path):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Unsafe credential file")
        with os.fdopen(fd) as stream:
            fd = None
            values = [line.split("=", 1)[1].strip() for line in stream
                      if line.startswith("OPENAI_API_KEY=")]
    finally:
        if fd is not None:
            os.close(fd)
    if len(values) != 1 or not values[0] or any(c.isspace() for c in values[0]):
        raise ValueError("OpenAI credential is not configured")
    return values[0]


def verify_plan(plan):
    source_root = Path(__file__).resolve().parents[1]
    if (git_value(source_root, "rev-parse", "HEAD") != plan["source_commit"]
            or git_value(source_root, "status", "--porcelain")):
        raise ValueError("Round18 Source commit or clean-tree identity changed")
    package = Path(plan["advisor_package"]["manifest"]["path"]).parent
    if package_manifest(package) != plan["advisor_package"]:
        raise ValueError("Advisor package no longer matches the frozen plan")
    _, companies = baseline_shape(package, plan["baseline"]["path"])
    proposal = experiment_proposal(
        plan["experiment_proposal"]["binding"]["path"],
        plan.get("research_profile"),
    )
    expected_privacy = {
        "provider_destination": "https://api.openai.com/v1/responses",
        "public_filing_and_public_forecast_payloads_only": True,
        "qa_read_during_generation": False,
        "heldout_read": False,
        "credentials_logged": False,
    }
    if (companies != plan["companies"] or tuple(companies) != EXPECTED_CIKS
            or plan.get("experiment_proposal") != proposal
            or plan.get("model") != "gpt-6.1-sol"
            or plan.get("reasoning_effort") != "max"
            or plan.get("research_profile") not in RESEARCH_PROFILES
            or plan.get("research_prompt_sha256") != RESEARCH_PROFILES[plan["research_profile"]]
            or plan.get("evaluation_scope") != "original_25_company_125_target_discovery"
            or plan.get("roles") != list(ROLES)
            or plan.get("role_max_output_tokens") != ROLE_OUTPUT_TOKENS
            or plan.get("http_timeout_seconds") != HTTP_TIMEOUT_SECONDS
            or plan.get("calls_expected") != 75
            or plan.get("candidate_parent_sha256") != PARENT_SHA256
            or plan.get("candidate_parent_node_id") != PARENT_NODE_ID
            or plan.get("privacy") != expected_privacy):
        raise ValueError("Prepared live-plan research identity changed")
    if digest_file(plan["baseline"]["path"]) != plan["baseline"]["sha256"]:
        raise ValueError("Frozen baseline changed")
    for item in plan["engine_files"].values():
        if digest_file(item["path"]) != item["sha256"]:
            raise ValueError("Reviewed engine Source changed")
        if not Path(item["path"]).is_relative_to(Path(plan["engine_source_root"])):
            raise ValueError("Reviewed engine file escaped its Source root")
    engine = Path(plan["engine_source_root"])
    if (plan.get("engine_source_original_checkout") is not True
            or GIT_SHA.fullmatch(plan.get("engine_source_commit", "")) is None
            or git_value(engine, "rev-parse", "HEAD") != plan["engine_source_commit"]
            or source_status(engine) != plan.get("engine_worktree_status")):
        raise ValueError("Original engine Source identity changed")
    for name, item in plan.get("engine_excluded_files", {}).items():
        path = Path(item["path"])
        current = digest_file(path) if path.is_file() else None
        if (not path.is_relative_to(engine) or current != item.get("current_sha256")
                or item.get("committed_sha256") == current):
            raise ValueError("Quarantined engine Source state changed")
    closure = engine_dependency_closure(engine) | set(ENGINE_NON_PYTHON_FILES)
    if not closure <= set(plan["engine_files"]) | set(plan.get("engine_excluded_files", {})):
        raise ValueError("Engine dependency closure changed")
    bundle = Path(plan["bundle_root"])
    actual_bundle_files = {
        str(path.relative_to(bundle))
        for path in (bundle / "source-portable" / "tools").rglob("*.py")
    }
    visible_link = bundle / "private" / "evaluation-inputs" / "visible"
    if (bundle.parent != Path(plan["output_root"])
            or actual_bundle_files != set(plan.get("bundle_source_files", {}))
            or not visible_link.is_symlink()
            or visible_link.resolve() != Path(plan.get("bundle_visible_root", "")).resolve()):
        raise ValueError("Materialized portable bundle Source identity changed")
    for item in plan["bundle_source_files"].values():
        if digest_file(item["path"]) != item["sha256"]:
            raise ValueError("Materialized portable bundle Source changed")
    current = ledger_snapshot(plan["ledger"]["path"])
    prefix = plan["ledger_prefix"]
    ledger = Path(plan["ledger"]["path"])
    output = Path(plan["output_root"])
    with closing(sqlite3.connect(f"file:{ledger}?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT rowid,id,model,reserved,charged,status FROM requests "
                          "WHERE rowid<=? ORDER BY rowid", (prefix["max_rowid"],)).fetchall()
        historical = {
            "max_rowid": rows[-1][0] if rows else 0,
            "request_count": len(rows),
            "charged_nano_usd": sum(row[4] for row in rows),
            "rows_sha256": digest_bytes(canonical(rows)),
        }
        appended = db.execute("SELECT id,status FROM requests WHERE rowid>? ORDER BY rowid",
                              (prefix["max_rowid"],)).fetchall()
    if historical != {key: prefix[key] for key in historical}:
        raise ValueError("Sole-ledger historical prefix changed")
    carry = plan.get("carry_forward")
    if not isinstance(carry, dict) or set(carry) != {"source_plan", "companies", "files"}:
        raise ValueError("Exact carry-forward contract required")
    carried_companies = carry["companies"]
    if (not isinstance(carried_companies, list)
            or carried_companies != plan["companies"][:len(carried_companies)]
            or set(carry["files"]) != set(carried_companies)):
        raise ValueError("Carry-forward must be one exact company prefix")
    source_plan = carry["source_plan"]
    if carried_companies:
        if (not isinstance(source_plan, dict)
                or set(source_plan) != {"path", "sha256"}
                or not Path(source_plan["path"]).is_file()
                or digest_file(source_plan["path"]) != source_plan["sha256"]):
            raise ValueError("Exact carry-forward source plan binding required")
    elif source_plan is not None:
        raise ValueError("Empty carry-forward must not name a source plan")
    carried_ids = set()
    historical_rows = {row[1]: tuple(row[2:]) for row in rows}
    required = {f"{turn:02d}-{kind}.json" for turn in range(1, 4)
                for kind in ("count", "request", "response")} | {"candidate.json", "audit.json"}
    for cik in carried_companies:
        company_files = carry["files"][cik]
        if set(company_files) != required:
            raise ValueError("Exact carried company files required")
        for name, item in company_files.items():
            expected = output / "companies" / cik / name
            if (Path(item.get("path", "")) != expected
                    or not expected.is_file() or expected.is_symlink()
                    or digest_file(expected) != item.get("sha256")):
                raise ValueError("Carried company bytes changed")
        for turn in range(1, 4):
            request = read_json(output / "companies" / cik / f"{turn:02d}-request.json")
            response = read_json(output / "companies" / cik / f"{turn:02d}-response.json")
            request_id = request.get("request_id")
            reserved = request.get("reserved_nano_usd")
            row = historical_rows.get(request_id)
            if (type(request_id) is not str or request_id in carried_ids
                    or type(reserved) is not int or reserved <= 0
                    or row is None or row[0] != "gpt-6.1-sol" or row[1] != reserved
                    or row[2] != response_charge(response, read_json(
                        engine / "benchmarks/edgar_forecast/openai_runtime.json")["models"]["gpt-6.1-sol"])
                    or row[3] != "settled"):
                raise ValueError("Carried response differs from historical settled ledger row")
            carried_ids.add(request_id)
    owned = set()
    for request_path in (output / "companies").glob("*/??-request.json") if (output / "companies").exists() else ():
        record = read_json(request_path)
        if isinstance(record.get("request_id"), str):
            owned.add(record["request_id"])
    if ({row[0] for row in appended} != owned - carried_ids
            or any(row[1] not in {"settled", "settled_upper_bound"} for row in appended)
            or current["pending"]):
        raise ValueError("Sole ledger has foreign or unresolved post-plan requests")
    if plan["heldout_opened"] or plan["privacy"]["heldout_read"]:
        raise ValueError("Heldout must remain sealed")
    return package


@contextmanager
def owner_lock(ledger):
    path = Path(ledger).parent / ".capacity-runtime.lock"
    if not path.is_file() or path.is_symlink():
        raise ValueError("Canonical owner lock missing")
    with path.open("rb") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def import_live(engine, package, expected_files=None, excluded_files=None):
    sys.path.insert(0, str(package))
    sys.path.insert(0, str(Path(engine) / "tools"))
    modules = {
        "openai": importlib.import_module("edgar_forecast_openai"),
        "night": importlib.import_module("earnings_night_budget"),
        "population": importlib.import_module("earnings_population_budget"),
        "model": importlib.import_module("earnings_population_model_budget"),
        "additional500": importlib.import_module("earnings_population_additional500_budget"),
        "fresh": importlib.import_module("fresh_company"),
    }
    for name in ("openai", "night", "population", "model", "additional500"):
        if not Path(modules[name].__file__).resolve().is_relative_to(Path(engine).resolve() / "tools"):
            raise ValueError("Engine module import escaped its reviewed Source")
    if not Path(modules["fresh"].__file__).resolve().is_relative_to(Path(package).resolve()):
        raise ValueError("Advisor module import escaped its frozen package")
    if expected_files is not None:
        verify_loaded_engine(engine, expected_files, excluded_files or {})
    return modules


def apply_research_profile(plan, package, modules=None):
    profile = plan["research_profile"]
    if profile == "original":
        return {"profile": profile, "prompt_sha256": None}
    if profile == amount_profile.PROFILE:
        applied = amount_profile.configure(package)
        if applied != {"profile": profile, "prompt_sha256": plan["research_prompt_sha256"]}:
            raise ValueError("Applied research profile differs from frozen plan")
        return applied
    if profile == selector_profile.PROFILE:
        if modules is None or "fresh" not in modules:
            raise ValueError("Family selector requires the frozen advisor module")
        applied = selector_profile.configure(package, modules["fresh"])
        if applied != {"profile": profile, "prompt_sha256": plan["research_prompt_sha256"]}:
            raise ValueError("Applied research profile differs from frozen plan")
        return applied
    if profile == verified_profile.PROFILE:
        applied = verified_profile.configure(package)
        if applied != {"profile": profile, "prompt_sha256": plan["research_prompt_sha256"]}:
            raise ValueError("Applied research profile differs from frozen plan")
        return applied
    if profile == bounded_profile.PROFILE:
        applied = bounded_profile.configure(package)
        if applied != {"profile": profile, "prompt_sha256": plan["research_prompt_sha256"]}:
            raise ValueError("Applied research profile differs from frozen plan")
        return applied
    raise ValueError("Unknown frozen research profile")


def open_budget(plan, modules, deadline_utc, baseline):
    return modules["additional500"].Additional500Budget(
        plan["ledger"]["path"],
        additional_amendment_binding=modules["additional500"].binding(),
        amendment_binding=modules["population"].amendment_binding(),
        model_amendment_binding=modules["model"].binding(),
        baseline={key: baseline[key] for key in
                  ("max_rowid", "request_count", "charged_nano_usd", "rows_sha256")},
        deadline_utc=deadline_utc,
        additional_cap_nano_usd=5_000_000_000,
    )


def preflight(args):
    plan = load_plan(args.plan, args.expected_plan_sha256)
    package = verify_plan(plan)
    engine = Path(plan["engine_source_root"])
    sys.meta_path.insert(0, BoundSourceFinder(engine, plan["engine_files"]))
    modules = import_live(engine, package, plan["engine_files"], plan["engine_excluded_files"])
    applied_profile = apply_research_profile(plan, package, modules)
    credential(plan["credential_file"]["path"])
    deadline = (datetime.now(timezone.utc) + timedelta(seconds=300)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with owner_lock(plan["ledger"]["path"]):
        verify_plan(plan)
        snapshot = ledger_snapshot(plan["ledger"]["path"])
        with closing(open_budget(plan, modules, deadline, snapshot)) as budget:
            budget.active()
            verify_loaded_engine(engine, plan["engine_files"], plan["engine_excluded_files"])
            verify_loaded_root(plan["bundle_root"], plan["bundle_source_files"])
            summary = budget.summary()
            verify_loaded_engine(engine, plan["engine_files"], plan["engine_excluded_files"])
            verify_loaded_root(plan["bundle_root"], plan["bundle_source_files"])
    print(json.dumps({
        "status": "PASS",
        "api_calls": 0,
        "cost_nano_usd": 0,
        "companies": 25,
        "expected_logical_calls": 75,
        "heldout_opened": False,
        "ledger_pending": snapshot["pending"],
        "effective_total_cap_usd": summary["cap_usd"],
        "effective_model_cap_usd": summary["dispatch_model_caps_usd"]["gpt-6.1-sol"],
        "window_cap_usd": summary["night_cap_usd"],
        "research_profile": applied_profile,
    }, sort_keys=True))


def rate_unit(value):
    result = Fraction(value) * 1000
    if result.denominator != 1 or result <= 0:
        raise ValueError("Invalid frozen model rate")
    return int(result)


def response_charge(response, rates):
    usage = response.get("usage", {})
    inp = usage.get("input_tokens")
    out = usage.get("output_tokens")
    cached = usage.get("input_tokens_details", {}).get("cached_tokens")
    if any(type(value) is not int or value < 0 for value in (inp, out, cached)) or cached > inp:
        raise ValueError("Saved response usage is invalid")
    ceiling = max(rate_unit(rates[key]) for key in ("input", "cached", "write")
                  if rates[key] is not None)
    return (inp - cached) * ceiling + cached * rate_unit(rates["cached"]) + out * rate_unit(rates["output"])


def reconcile_additional500_timeout(db, evidence, request, financial, prefix, owned_rows):
    """Conservatively book one sole provider-uncertain request at its ceiling."""
    request_id = evidence.get("request_id")
    reserved = evidence.get("reserved_nano_usd")
    model = "gpt-6.1-sol"
    expected = (request_id, model, reserved, 0, "uncertain")
    if (evidence.get("schema") != "round18_provider_uncertainty_evidence_v1"
            or evidence.get("response_file_present") is not False
            or evidence.get("provider_response_id_known") is not False
            or evidence.get("retry_performed") is not False
            or evidence.get("candidate_complete") is not False
            or type(request_id) is not str or not request_id
            or type(reserved) is not int or reserved <= 0
            or request.get("request_id") != request_id
            or request.get("reserved_nano_usd") != reserved):
        raise ValueError("Exact provider uncertainty evidence and request required")
    config = db.execute("SELECT cap,model_cap,blocked FROM config WHERE id=1").fetchone()
    if config != (financial.old.CAP, financial.old.FULL_MODEL_CAP, 1):
        raise ValueError("Original cumulative400/model100 blocked configuration required")
    historical_rows = db.execute(
        "SELECT rowid,id,model,reserved,charged,status FROM requests WHERE rowid<=? ORDER BY rowid",
        (prefix["max_rowid"],)).fetchall()
    historical = {
        "max_rowid": historical_rows[-1][0] if historical_rows else 0,
        "request_count": len(historical_rows),
        "charged_nano_usd": sum(row[4] for row in historical_rows),
        "rows_sha256": digest_bytes(canonical(historical_rows)),
    }
    if historical != {key: prefix[key] for key in historical}:
        raise ValueError("Frozen v11 sole-ledger historical prefix changed")
    appended = db.execute(
        "SELECT id,model,reserved,charged,status FROM requests WHERE rowid>? ORDER BY rowid",
        (prefix["max_rowid"],)).fetchall()
    if (len(appended) != len(owned_rows)
            or {row[0]: tuple(row[1:]) for row in appended} != owned_rows):
        raise ValueError("Post-plan ledger rows differ from the exact owned requests")
    rows = db.execute("SELECT id,model,reserved,charged,status FROM requests "
                      "WHERE status NOT IN ('settled','settled_upper_bound')").fetchall()
    if rows != [expected]:
        raise ValueError("Only the exact sole uncertain request may reconcile")
    if financial.read_grant(db, required_binding=financial.binding()) is None:
        raise ValueError("Activated additional500 grant required")
    before = financial.liabilities(db)
    financial.dispatch_totals(db, model, 0, financial.binding())
    if db.execute("SELECT 1 FROM reconciliations WHERE request_id=?", (request_id,)).fetchone():
        raise ValueError("Uncertain request was already reconciled")
    db.execute("INSERT INTO reconciliations "
               "(request_id,evidence_sha256,prior_status,prior_charge,ceiling,policy) "
               "VALUES(?,?,?,?,?,?)", (request_id, evidence["_binding"]["sha256"],
               "uncertain", 0, reserved,
               "operator_additional500_full_ceiling_actual_charge_unknown"))
    db.execute("UPDATE requests SET charged=reserved,status='settled_upper_bound' WHERE id=?",
               (request_id,))
    financial.read_grant(db, required_binding=financial.binding())
    after = financial.liabilities(db)
    if (after != before or db.execute("SELECT 1 FROM requests WHERE status NOT IN "
            "('settled','settled_upper_bound')").fetchone()):
        raise ValueError("Conservative reconciliation changed liabilities or left unresolved rows")
    expected_after = dict(owned_rows)
    expected_after[request_id] = (model, reserved, reserved, "settled_upper_bound")
    appended_after = db.execute(
        "SELECT id,model,reserved,charged,status FROM requests WHERE rowid>? ORDER BY rowid",
        (prefix["max_rowid"],)).fetchall()
    if {row[0]: tuple(row[1:]) for row in appended_after} != expected_after:
        raise ValueError("Only the exact uncertain row may change during reconciliation")
    db.execute("UPDATE config SET blocked=0 WHERE id=1")
    return {"request_id": request_id, "charged_nano_usd": reserved,
            "status": "settled_upper_bound"}


def resume_response(slot, turn, request, ledger, rates):
    response_path = slot / f"{turn:02d}-response.json"
    request_path = slot / f"{turn:02d}-request.json"
    if not response_path.exists() and not request_path.exists():
        return None
    if not response_path.is_file() or not request_path.is_file():
        raise ValueError("Partial role request cannot be retried")
    request_record = read_json(request_path)
    saved = request_record.get("payload")
    if saved != request:
        raise ValueError("Saved role request differs from frozen payload")
    response = read_json(response_path)
    if (response.get("status") != "completed" or response.get("model") != rates["api_model"]
            or response.get("service_tier") != "default"):
        raise ValueError("Only a completed settled role response may resume")
    request_id = request_record.get("request_id")
    reserved = request_record.get("reserved_nano_usd")
    if type(request_id) is not str or type(reserved) is not int or reserved <= 0:
        raise ValueError("Saved request reservation is invalid")
    with closing(sqlite3.connect(f"file:{Path(ledger).resolve()}?mode=ro", uri=True)) as db:
        row = db.execute("SELECT model,reserved,charged,status FROM requests WHERE id=?",
                         (request_id,)).fetchone()
    charge = response_charge(response, rates)
    if row != (rates["api_model"], reserved, charge, "settled"):
        raise ValueError("Saved role response does not match its settled sole-ledger row")
    return response


def run(args):
    plan = load_plan(args.plan, args.expected_plan_sha256)
    package = verify_plan(plan)
    engine = Path(plan["engine_source_root"])
    sys.meta_path.insert(0, BoundSourceFinder(engine, plan["engine_files"]))
    modules = import_live(engine, package, plan["engine_files"], plan["engine_excluded_files"])
    apply_research_profile(plan, package, modules)
    output = Path(plan["output_root"])
    ledger = Path(plan["ledger"]["path"])
    key = credential(plan["credential_file"]["path"])
    started = datetime.now(timezone.utc)
    deadline = started + timedelta(seconds=args.window_seconds)
    closure_deadline = deadline + timedelta(seconds=600)
    deadline_utc = deadline.strftime("%Y-%m-%dT%H:%M:%SZ")
    baseline = read_json(plan["baseline"]["path"])
    rates = read_json(engine / "benchmarks/edgar_forecast/openai_runtime.json")["models"]["gpt-6.1-sol"]
    completed_before = sum((output / "companies" / cik / "candidate.json").is_file()
                           for cik in plan["companies"])
    with owner_lock(ledger):
        # Close the verify-to-lock race: no foreign ledger row may appear
        # between the initial read-only checks and the owner baseline.
        verify_plan(plan)
        snapshot = ledger_snapshot(ledger)
        window_number = len(list((output / "windows").glob("window-*.json"))) + 1 if (output / "windows").exists() else 1
        write_new(output / "windows" / f"window-{window_number:03d}.json", {
            "schema": "round18_fresh_evidence_window_v1",
            "window_number": window_number,
            "started_at_utc": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "owner_deadline_utc": deadline_utc,
            "closure_deadline_utc": closure_deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "owner_seconds": args.window_seconds,
            "closure_seconds": 600,
            "ledger_prefix": snapshot,
            "max_new_liability_nano_usd": 5_000_000_000,
            "companies_complete_before": completed_before,
        })
        budget = open_budget(plan, modules, deadline_utc, snapshot)
        budget.active()
        verify_loaded_engine(engine, plan["engine_files"], plan["engine_excluded_files"])
        verify_loaded_root(plan["bundle_root"], plan["bundle_source_files"])
        client = modules["openai"].OpenAIHTTP(key, timeout=HTTP_TIMEOUT_SECONDS)
        deadline_client = modules["night"].DeadlineHTTP(
            client, deadline_utc=deadline_utc, rollout_seconds=args.window_seconds)
        try:
            for cik in plan["companies"]:
                company = output / "companies" / cik
                candidate_path = company / "candidate.json"
                audit_path = company / "audit.json"
                if candidate_path.exists() != audit_path.exists():
                    raise ValueError("Partial company candidate cannot resume")
                already_complete = candidate_path.is_file() and audit_path.is_file()
                company.mkdir(parents=True, exist_ok=True)

                def respond(role, payload):
                    if role not in ROLES:
                        raise ValueError("Unexpected advisor role")
                    turn = ROLES.index(role) + 1
                    resumed = resume_response(company, turn, payload, ledger, rates)
                    if resumed is not None:
                        return resumed
                    if already_complete:
                        raise ValueError("Completed company is missing a settled role response")
                    config = {"max_input_tokens": 100_000,
                              "max_output_tokens": ROLE_OUTPUT_TOKENS[role]}
                    return modules["openai"].budgeted_response(
                        deadline_client, payload, rates, config, budget, company, turn)

                candidate, audit = modules["fresh"].fresh_company(
                    plan["bundle_root"], cik, baseline[cik], respond)
                verify_loaded_engine(engine, plan["engine_files"], plan["engine_excluded_files"])
                verify_loaded_root(plan["bundle_root"], plan["bundle_source_files"])
                if already_complete:
                    if read_json(candidate_path) != candidate or read_json(audit_path) != audit:
                        raise ValueError("Sealed company result differs from settled role responses")
                    continue
                write_new(candidate_path, candidate)
                write_new(audit_path, audit)
                completed = sum((output / "companies" / item / "candidate.json").is_file()
                                for item in plan["companies"])
                summary = budget.summary()
                write_new(output / "events" / f"{completed:03d}-company-complete.json", {
                    "schema": "round18_fresh_evidence_event_v1",
                    "event": "company_complete", "run_id": plan["run_id"],
                    "company_ordinal": completed, "company_id": cik,
                    "role_calls_complete": 3,
                    "window_charged_upper_bound_usd": summary["night_charged_upper_bound_usd"],
                    "research_profile": plan["research_profile"],
                    "plain_language": (
                        "The model compared frozen public forecast families, verified one discrete "
                        "anchor per target against public disclosures and sealed five estimates; "
                        "QA and heldout were not opened."
                        if plan["research_profile"] == selector_profile.PROFILE else
                        "The model planned searches, selected filing passages and produced five "
                        "fresh estimates for one Discovery company. The public audit and candidate "
                        "were sealed locally; QA and heldout were not opened."),
                })
                print(json.dumps({"company": cik, "completed": completed,
                                  "total": len(plan["companies"]),
                                  "window_cost_usd": summary["night_charged_upper_bound_usd"]},
                                 sort_keys=True), flush=True)
                if args.max_companies and completed - completed_before >= args.max_companies:
                    break
        finally:
            budget.close()
    completed = [cik for cik in plan["companies"]
                 if (output / "companies" / cik / "candidate.json").is_file()]
    if len(completed) == 25:
        candidate = {cik: read_json(output / "companies" / cik / "candidate.json")
                     for cik in plan["companies"]}
        final_path = output / "candidate.json"
        if final_path.exists():
            if not final_path.is_file() or read_json(final_path) != candidate:
                raise ValueError("Full-panel candidate differs from reconstructed companies")
        else:
            write_new(final_path, candidate)
    print(json.dumps({"status": "COMPLETE" if len(completed) == 25 else "PARTIAL",
                      "companies_complete": len(completed), "total": 25,
                      "heldout_opened": False}, sort_keys=True))


def status(args):
    plan = load_plan(args.plan, args.expected_plan_sha256)
    output = Path(plan["output_root"])
    companies = []
    calls = 0
    for cik in plan["companies"]:
        company = output / "companies" / cik
        roles = sum((company / f"{turn:02d}-response.json").is_file() for turn in range(1, 4))
        calls += roles
        if (company / "candidate.json").is_file():
            companies.append(cik)
    current = ledger_snapshot(plan["ledger"]["path"])
    print(json.dumps({"run_id": plan["run_id"], "companies_complete": len(companies),
                      "calls_complete": calls, "candidate_complete":
                      (output / "candidate.json").is_file(),
                      "new_charged_nano_usd": current["charged_nano_usd"] -
                      plan["ledger_prefix"]["charged_nano_usd"],
                      "pending_requests": current["pending"], "heldout_opened": False},
                     indent=2, sort_keys=True))


def reconcile_timeout(args):
    plan = load_plan(args.plan, args.expected_plan_sha256)
    output = Path(plan["output_root"]).resolve()
    evidence_path = Path(args.evidence).resolve()
    if (digest_file(evidence_path) != args.expected_evidence_sha256
            or evidence_path.parent != output / "events"):
        raise ValueError("Exact local uncertainty evidence binding required")
    evidence = read_json(evidence_path)
    evidence["_binding"] = binding(evidence_path)
    company = evidence.get("company")
    turn = evidence.get("turn")
    if company not in plan["companies"] or turn != 3:
        raise ValueError("Only the failed forecast turn in the frozen panel may reconcile")
    request_path = output / "companies" / str(company) / f"{turn:02d}-request.json"
    response_path = output / "companies" / str(company) / f"{turn:02d}-response.json"
    if (not request_path.is_file() or response_path.exists()
            or digest_file(request_path) != evidence.get("request_file_sha256")):
        raise ValueError("Saved request/absent response differs from uncertainty evidence")
    request = read_json(request_path)
    source_root = Path(__file__).resolve().parents[1]
    if git_value(source_root, "status", "--porcelain"):
        raise ValueError("Operator Source must be committed and clean")
    engine = Path(plan["engine_source_root"])
    if (git_value(engine, "rev-parse", "HEAD") != plan["engine_source_commit"]
            or source_status(engine) != plan["engine_worktree_status"]):
        raise ValueError("Frozen engine Source state changed")
    sys.meta_path.insert(0, BoundSourceFinder(engine, plan["engine_files"]))
    sys.path.insert(0, str(engine / "tools"))
    financial = importlib.import_module("earnings_population_additional500_budget")
    verify_loaded_engine(engine, plan["engine_files"], plan["engine_excluded_files"])
    ledger = Path(plan["ledger"]["path"])
    rates = read_json(engine / "benchmarks/edgar_forecast/openai_runtime.json")["models"]["gpt-6.1-sol"]
    carried_ids = carried_request_ids(plan, output)
    owned_rows = {}
    for saved_request in sorted((output / "companies").glob("*/??-request.json")):
        saved = read_json(saved_request)
        saved_id = saved.get("request_id")
        saved_reserved = saved.get("reserved_nano_usd")
        if saved_id in carried_ids:
            continue
        saved_response = saved_request.with_name(saved_request.name.replace("-request", "-response"))
        if (type(saved_id) is not str or not saved_id or type(saved_reserved) is not int
                or saved_reserved <= 0 or saved_id in owned_rows):
            raise ValueError("Owned request identity is malformed or duplicated")
        if saved_response.is_file():
            response = read_json(saved_response)
            owned_rows[saved_id] = (rates["api_model"], saved_reserved,
                                    response_charge(response, rates), "settled")
        elif saved_id == evidence["request_id"]:
            owned_rows[saved_id] = (rates["api_model"], saved_reserved, 0, "uncertain")
        else:
            raise ValueError("A non-target owned request lacks its response")
    with owner_lock(ledger):
        db = financial.old.connect_existing(ledger)
        try:
            db.execute("BEGIN IMMEDIATE")
            try:
                result = reconcile_additional500_timeout(
                    db, evidence, request, financial, plan["ledger_prefix"], owned_rows)
                db.execute("COMMIT")
            except BaseException:
                db.execute("ROLLBACK")
                raise
        finally:
            db.close()
        current = ledger_snapshot(ledger)
        if current["pending"] or current["config"][2] != 0:
            raise ValueError("Ledger remained blocked after conservative reconciliation")
        receipt = write_new(output / "events" / "002-forecast-timeout-reconciled.json", {
            "schema": "round18_provider_uncertainty_reconciliation_v1",
            "run_id": plan["run_id"],
            "evidence": evidence["_binding"],
            **result,
            "actual_charge_known": False,
            "response_recovered": False,
            "request_retry_authorized": False,
            "candidate_complete": False,
            "ledger_pending": current["pending"],
            "ledger_blocked": bool(current["config"][2]),
        })
    print(json.dumps({"status": "RECONCILED_AT_FULL_CEILING", "receipt": receipt,
                      **result, "candidate_complete": False}, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare")
    for name in ("package", "bundle", "baseline", "proposal", "engine-source", "ledger",
                 "key-file", "output", "run-id"):
        prep.add_argument("--" + name, required=True)
    prep.add_argument("--carry-root")
    prep.add_argument("--research-profile", choices=tuple(RESEARCH_PROFILES), default="original")
    live = sub.add_parser("run")
    live.add_argument("--plan", required=True)
    live.add_argument("--expected-plan-sha256", required=True)
    live.add_argument("--window-seconds", type=int, default=5_400,
                      choices=range(60, 5_401), metavar="[60-5400]")
    live.add_argument("--max-companies", type=int, default=0)
    check = sub.add_parser("status")
    check.add_argument("--plan", required=True)
    check.add_argument("--expected-plan-sha256", required=True)
    ready = sub.add_parser("preflight")
    ready.add_argument("--plan", required=True)
    ready.add_argument("--expected-plan-sha256", required=True)
    reconcile = sub.add_parser("reconcile-timeout")
    reconcile.add_argument("--plan", required=True)
    reconcile.add_argument("--expected-plan-sha256", required=True)
    reconcile.add_argument("--evidence", required=True)
    reconcile.add_argument("--expected-evidence-sha256", required=True)
    args = parser.parse_args()
    {"prepare": prepare, "preflight": preflight,
     "run": run, "status": status,
     "reconcile-timeout": reconcile_timeout}[args.command](args)


if __name__ == "__main__":
    main()
