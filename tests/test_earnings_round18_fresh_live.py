from pathlib import Path
import hashlib
import importlib
import json
import os
import py_compile
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import earnings_round18_fresh_live as live


class Round18FreshLiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_write_new_is_exclusive_and_owner_only(self):
        path = self.root / "receipt.json"
        live.write_new(path, {"ok": True})
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            live.write_new(path, {"ok": False})

    def test_load_plan_requires_external_exact_hash(self):
        root = self.root / "out"; root.mkdir()
        path = root / "plan.json"
        path.write_text(json.dumps({"schema": live.SCHEMA,
            "status": "PREPARED_NOT_LAUNCHED", "output_root": str(root.resolve())}))
        sha = live.digest_file(path)
        self.assertEqual(live.load_plan(path, sha)["schema"], live.SCHEMA)
        with self.assertRaisesRegex(ValueError, "hash differs"):
            live.load_plan(path, "0" * 64)

    def test_research_profiles_bind_exact_prompt(self):
        self.assertEqual(live.RESEARCH_PROFILES["original"], None)
        self.assertEqual(live.RESEARCH_PROFILES["amount_consistency_v1"],
                         live.amount_profile.PROMPT_SHA256)
        with patch.object(live.amount_profile, "configure", return_value={
                "profile": "amount_consistency_v1",
                "prompt_sha256": live.amount_profile.PROMPT_SHA256}):
            applied = live.apply_research_profile({
                "research_profile": "amount_consistency_v1",
                "research_prompt_sha256": live.amount_profile.PROMPT_SHA256}, self.root)
        self.assertEqual(applied["profile"], "amount_consistency_v1")
        self.assertEqual(live.RESEARCH_PROFILES["family_selector_v1"],
                         live.selector_profile.PROMPT_SHA256)
        frozen = object()
        modules = {"fresh": frozen}
        with patch.object(live.selector_profile, "configure", return_value={
                "profile": "family_selector_v1",
                "prompt_sha256": live.selector_profile.PROMPT_SHA256}) as configured:
            applied = live.apply_research_profile({
                "research_profile": "family_selector_v1",
                "research_prompt_sha256": live.selector_profile.PROMPT_SHA256}, self.root, modules)
        configured.assert_called_once_with(self.root, frozen)
        self.assertEqual(applied["profile"], "family_selector_v1")
        self.assertEqual(live.RESEARCH_PROFILES["verified_amount_proof_v1"],
                         live.verified_profile.PROMPT_SHA256)
        with patch.object(live.verified_profile, "configure", return_value={
                "profile": "verified_amount_proof_v1",
                "prompt_sha256": live.verified_profile.PROMPT_SHA256}):
            applied = live.apply_research_profile({
                "research_profile": "verified_amount_proof_v1",
                "research_prompt_sha256": live.verified_profile.PROMPT_SHA256}, self.root)
        self.assertEqual(applied["profile"], "verified_amount_proof_v1")
        self.assertEqual(live.RESEARCH_PROFILES["bounded_direct_candidate_v1"],
                         live.bounded_profile.PROMPT_SHA256)
        with patch.object(live.bounded_profile, "configure", return_value={
                "profile": "bounded_direct_candidate_v1",
                "prompt_sha256": live.bounded_profile.PROMPT_SHA256}):
            applied = live.apply_research_profile({
                "research_profile": "bounded_direct_candidate_v1",
                "research_prompt_sha256": live.bounded_profile.PROMPT_SHA256}, self.root)
        self.assertEqual(applied["profile"], "bounded_direct_candidate_v1")

    def test_package_manifest_verifies_every_declared_byte(self):
        package = self.root / "package"
        package.mkdir()
        names = ["fresh_company.py", "fixed-inputs.json", "filing-packets.json",
                 "filing-manifests.json", "search-revisions.json", "coauthor.py"]
        lines = []
        for name in names:
            body = (name + "\n").encode()
            (package / name).write_bytes(body)
            lines.append(hashlib.sha256(body).hexdigest() + "  " + name)
        manifest = package / "MANIFEST.sha256"
        manifest.write_text("\n".join(lines) + "\n")
        with (patch.object(live, "ADVISOR_MANIFEST_SHA256", live.digest_file(manifest)),
              patch.object(live, "FIXED_INPUTS_SHA256",
                           hashlib.sha256(("fixed-inputs.json\n").encode()).hexdigest())):
            self.assertEqual(set(live.package_manifest(package)["entries"]), set(names))
            (package / names[0]).write_text("changed")
            with self.assertRaisesRegex(ValueError, "bytes differ"):
                live.package_manifest(package)

    def test_package_and_rewritten_manifest_cannot_move_together(self):
        package = self.root / "package2"; package.mkdir()
        names = ["fresh_company.py", "fixed-inputs.json", "filing-packets.json",
                 "filing-manifests.json", "search-revisions.json", "coauthor.py"]
        def rewrite():
            lines = []
            for name in names:
                body = (package / name).read_bytes()
                lines.append(hashlib.sha256(body).hexdigest() + "  " + name)
            (package / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
        for name in names:
            (package / name).write_text(name + "\n")
        rewrite()
        original_manifest = live.digest_file(package / "MANIFEST.sha256")
        fixed_inputs = live.digest_file(package / "fixed-inputs.json")
        with (patch.object(live, "ADVISOR_MANIFEST_SHA256", original_manifest),
              patch.object(live, "FIXED_INPUTS_SHA256", fixed_inputs)):
            live.package_manifest(package)
            (package / "fresh_company.py").write_text("changed\n")
            rewrite()
            with self.assertRaisesRegex(ValueError, "manifest missing"):
                live.package_manifest(package)

    def test_baseline_requires_25_by_5_exact_panel(self):
        package = self.root / "package"
        package.mkdir()
        companies = {}
        forecasts = {}
        for i in range(25):
            cik = "CIK" + str(i).zfill(10)
            companies[cik] = {f"T{j:03d}": {} for j in range(1, 6)}
            forecasts[cik] = {"predictions": [
                {"target_id": f"T{j:03d}", "predicted_value": str(j)}
                for j in range(1, 6)]}
        (package / "fixed-inputs.json").write_text(json.dumps({"companies": companies}))
        baseline = self.root / "baseline.json"
        baseline.write_text(json.dumps(forecasts))
        with (patch.object(live, "PARENT_SHA256", live.digest_file(baseline)),
              patch.object(live, "EXPECTED_CIKS", tuple(sorted(companies)))):
            _, order = live.baseline_shape(package, baseline)
            self.assertEqual(len(order), 25)
            forecasts.pop(next(iter(forecasts)))
            baseline.write_text(json.dumps(forecasts))
            with self.assertRaisesRegex(ValueError, "25-company"):
                live.baseline_shape(package, baseline)

    def test_live_runner_is_bound_to_post_380_parent_and_proposal(self):
        proposal = (Path(__file__).resolve().parents[1] / "research" / "market_rsi"
                    / "experiments" / "round18_16x3" / "proposals"
                    / "level23-fresh-public-evidence-v2.json")
        proof = live.experiment_proposal(proposal)
        self.assertEqual(live.PARENT_NODE_ID, "advisor352-full-discovery@3.80")
        self.assertEqual(live.PARENT_SHA256,
                         "b6dbb70ac59b4eeac36935de0b990ed0b3e69f2c49036ae22e28f257e3309286")
        self.assertEqual(proof["proposal_id"], "round18-level23-fresh-public-evidence")

    def test_amount_profile_requires_its_exact_frozen_proposal(self):
        proposal = (Path(__file__).resolve().parents[1] / "research" / "market_rsi"
                    / "experiments" / "round18_16x3" / "proposals"
                    / "level28-amount-consistency-v1.json")
        proof = live.experiment_proposal(proposal, "amount_consistency_v1")
        self.assertEqual(proof["proposal_id"], "round18-level28-amount-consistency")
        with self.assertRaisesRegex(ValueError, "Exact frozen post-3.80"):
            live.experiment_proposal(proposal, "original")

    def test_verified_amount_profile_requires_its_exact_frozen_proposal(self):
        proposal = (Path(__file__).resolve().parents[1] / "research" / "market_rsi"
                    / "experiments" / "round18_16x3" / "proposals"
                    / "level29-verified-amount-proof-v1.json")
        proof = live.experiment_proposal(proposal, "verified_amount_proof_v1")
        self.assertEqual(proof["proposal_id"], "round18-level29-verified-amount-proof")
        with self.assertRaisesRegex(ValueError, "Exact frozen post-3.80"):
            live.experiment_proposal(proposal, "amount_consistency_v1")

    def test_bounded_direct_profile_requires_its_exact_frozen_proposal(self):
        proposal = (Path(__file__).resolve().parents[1] / "research" / "market_rsi"
                    / "experiments" / "round18_16x3" / "proposals"
                    / "level32-bounded-direct-selection-v1.json")
        proof = live.experiment_proposal(proposal, "bounded_direct_candidate_v1")
        self.assertEqual(proof["proposal_id"], "round18-level32-bounded-direct-selection")
        with self.assertRaisesRegex(ValueError, "Exact frozen post-3.80"):
            live.experiment_proposal(proposal, "verified_amount_proof_v1")

    def test_live_runner_rejects_proposal_copy_or_drift(self):
        source = (Path(__file__).resolve().parents[1] / "research" / "market_rsi"
                  / "experiments" / "round18_16x3" / "proposals"
                  / "level23-fresh-public-evidence-v2.json")
        copied = self.root / "proposal.json"
        copied.write_bytes(source.read_bytes())
        self.assertEqual(live.experiment_proposal(copied)["proposal_id"],
                         "round18-level23-fresh-public-evidence")
        value = json.loads(copied.read_text())
        value["active_prediction_parent"]["id"] = "advisor330-l2-child-00@3.32"
        copied.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "Exact frozen post-3.80"):
            live.experiment_proposal(copied)

    def test_resume_requires_exact_completed_request(self):
        slot = self.root / "slot"
        slot.mkdir()
        request = {"model": "gpt-6.1-sol", "input": []}
        rates = {"api_model": "gpt-6.1-sol", "input": "2", "cached": "0.1",
                 "write": "2.5", "output": "10"}
        response = {"status": "completed", "model": "gpt-6.1-sol",
                    "service_tier": "default", "usage": {"input_tokens": 10,
                    "output_tokens": 2, "input_tokens_details": {"cached_tokens": 0}}}
        charge = live.response_charge(response, rates)
        ledger = self.root / "ledger.sqlite3"
        with sqlite3.connect(ledger) as db:
            db.execute("create table requests(id text,model text,reserved integer,charged integer,status text)")
            db.execute("insert into requests values(?,?,?,?,?)",
                       ("internal", "gpt-6.1-sol", 100000, charge, "settled"))
        (slot / "01-request.json").write_text(json.dumps({"request_id": "internal",
            "reserved_nano_usd": 100000, "payload": request}))
        (slot / "01-response.json").write_text(json.dumps(response))
        self.assertEqual(live.resume_response(slot, 1, request, ledger, rates)["status"], "completed")
        with self.assertRaisesRegex(ValueError, "differs"):
            live.resume_response(slot, 1, {"model": "other", "input": []}, ledger, rates)

    def test_resume_rejects_unsettled_or_wrong_charge(self):
        slot = self.root / "slot2"; slot.mkdir()
        request = {"model": "gpt-6.1-sol", "input": []}
        rates = {"api_model": "gpt-6.1-sol", "input": "2", "cached": "0.1",
                 "write": "2.5", "output": "10"}
        response = {"status": "completed", "model": "gpt-6.1-sol",
                    "service_tier": "default", "usage": {"input_tokens": 10,
                    "output_tokens": 2, "input_tokens_details": {"cached_tokens": 0}}}
        ledger = self.root / "ledger2.sqlite3"
        with sqlite3.connect(ledger) as db:
            db.execute("create table requests(id text,model text,reserved integer,charged integer,status text)")
            db.execute("insert into requests values('internal','gpt-6.1-sol',100000,1,'settled')")
        (slot / "01-request.json").write_text(json.dumps({"request_id": "internal",
            "reserved_nano_usd": 100000, "payload": request}))
        (slot / "01-response.json").write_text(json.dumps(response))
        with self.assertRaisesRegex(ValueError, "settled sole-ledger"):
            live.resume_response(slot, 1, request, ledger, rates)

    def test_ledger_snapshot_counts_unresolved_without_opening_payloads(self):
        ledger = self.root / "ledger.sqlite3"
        with sqlite3.connect(ledger) as db:
            db.execute("create table config(id integer primary key, cap integer, model_cap integer, blocked integer)")
            db.execute("insert into config values(1,100,100,0)")
            db.execute("create table requests(id text, model text, reserved integer, charged integer, status text)")
            db.execute("insert into requests values('one','gpt-6.1-sol',10,5,'settled')")
            for name in ("population_budget_amendments", "population_model_budget_amendments",
                         "population_additional_budget_amendments",
                         "population_additional500_budget_amendments"):
                db.execute(f"create table {name}(id text)")
                db.execute(f"insert into {name} values('one')")
        snapshot = live.ledger_snapshot(ledger)
        self.assertEqual(snapshot["pending"], 0)
        self.assertEqual(snapshot["charged_nano_usd"], 5)

    def test_carry_forward_materializes_only_consecutive_complete_prefix(self):
        source = self.root / "source-run"
        source.mkdir()
        (source / "plan.json").write_text(json.dumps({"output_root": str(source.resolve())}))
        companies = ["CIK0000000001", "CIK0000000002", "CIK0000000003"]
        required = [f"{turn:02d}-{kind}.json" for turn in range(1, 4)
                    for kind in ("count", "request", "response")] + ["candidate.json", "audit.json"]
        for cik in companies[:2]:
            company = source / "companies" / cik
            company.mkdir(parents=True)
            for name in required:
                (company / name).write_text(json.dumps({"file": name, "company": cik}))
        output = self.root / "successor"
        output.mkdir()
        carried = live.materialize_carry_forward(source, output, companies)
        self.assertEqual(carried["companies"], companies[:2])
        self.assertEqual(set(carried["files"]), set(companies[:2]))
        self.assertTrue((output / "companies" / companies[0] / "candidate.json").is_file())

    def test_carry_forward_rejects_completed_company_after_gap(self):
        source = self.root / "gapped-run"
        source.mkdir()
        (source / "plan.json").write_text(json.dumps({"output_root": str(source.resolve())}))
        companies = ["CIK0000000001", "CIK0000000002", "CIK0000000003"]
        required = [f"{turn:02d}-{kind}.json" for turn in range(1, 4)
                    for kind in ("count", "request", "response")] + ["candidate.json", "audit.json"]
        company = source / "companies" / companies[2]
        company.mkdir(parents=True)
        for name in required:
            (company / name).write_text("{}")
        output = self.root / "gapped-successor"
        output.mkdir()
        with self.assertRaisesRegex(ValueError, "consecutive panel prefix"):
            live.materialize_carry_forward(source, output, companies)

    def test_carried_request_ids_exclude_exact_historical_requests(self):
        output = self.root / "carry-ids"
        company = output / "companies" / "CIK0000000001"
        company.mkdir(parents=True)
        files = {}
        for turn in range(1, 4):
            path = company / f"{turn:02d}-request.json"
            path.write_text(json.dumps({"request_id": f"historical-{turn}"}))
            files[path.name] = live.binding(path)
        plan = {"carry_forward": {"companies": ["CIK0000000001"],
                                  "files": {"CIK0000000001": files}}}
        self.assertEqual(live.carried_request_ids(plan, output),
                         {"historical-1", "historical-2", "historical-3"})
        files["01-request.json"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "binding changed"):
            live.carried_request_ids(plan, output)

    def test_open_budget_passes_exact_activated_bindings_and_window(self):
        calls = {}
        class Budget:
            def __init__(self, *args, **kwargs):
                calls["args"] = args
                calls["kwargs"] = kwargs
        class Add500:
            Additional500Budget = Budget
            @staticmethod
            def binding(): return {"path": "/grant500", "sha256": "5" * 64}
        class Population:
            @staticmethod
            def amendment_binding(): return {"path": "/grant400", "sha256": "4" * 64}
        class Model:
            @staticmethod
            def binding(): return {"path": "/grant300", "sha256": "3" * 64}
        plan = {"ledger": {"path": "/ledger"}}
        prefix = {"max_rowid": 1, "request_count": 1,
                  "charged_nano_usd": 2, "rows_sha256": "a" * 64}
        live.open_budget(plan, {"additional500": Add500, "population": Population,
                                "model": Model}, "2026-12-02T02:00:00Z", prefix)
        self.assertEqual(calls["args"], ("/ledger",))
        self.assertEqual(calls["kwargs"]["additional_cap_nano_usd"], 5_000_000_000)
        self.assertEqual(calls["kwargs"]["baseline"], prefix)

    def test_engine_root_is_explicit_not_inferred_from_sorted_files(self):
        plan = {"engine_source_root": "/engine",
                "engine_files": {"benchmarks/x/z.json": {"path": "/engine/benchmarks/x/z.json"},
                                 "tools/a.py": {"path": "/engine/tools/a.py"}}}
        self.assertEqual(Path(plan["engine_source_root"]), Path("/engine"))
        self.assertNotEqual(Path(next(iter(plan["engine_files"].values()))["path"]).parents[1],
                            Path(plan["engine_source_root"]))

    def test_dependency_closure_includes_function_local_imports(self):
        engine = self.root / "engine"; tools = engine / "tools"; tools.mkdir(parents=True)
        (tools / "root.py").write_text("def later():\n    import lazy_dep\n")
        (tools / "lazy_dep.py").write_text("VALUE = 1\n")
        with patch.object(live, "ENGINE_ROOT_MODULES", ("root",)):
            self.assertEqual(live.engine_dependency_closure(engine),
                             {"tools/root.py", "tools/lazy_dep.py"})

    def test_engine_binding_quarantines_dirty_tracked_python(self):
        source = self.root / "source"; (source / "tools").mkdir(parents=True)
        runtime = source / live.ENGINE_NON_PYTHON_FILES[0]
        runtime.parent.mkdir(parents=True)
        (source / "tools" / "root.py").write_text("VALUE = 'committed'\n")
        runtime.write_text("{}\n")
        subprocess.run(["git", "init", "-q"], cwd=source, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.invalid"],
                       cwd=source, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=source, check=True)
        subprocess.run(["git", "add", "tools/root.py", str(runtime.relative_to(source))],
                       cwd=source, check=True)
        subprocess.run(["git", "commit", "-qm", "fixture"], cwd=source, check=True)
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=source, check=True,
                                capture_output=True, text=True).stdout.strip()
        (source / "tools" / "root.py").write_text("VALUE = 'dirty'\n")
        trusted, excluded = live.bind_engine_source(source, commit)
        self.assertEqual(set(trusted), {live.ENGINE_NON_PYTHON_FILES[0]})
        self.assertEqual(set(excluded), {"tools/root.py"})
        self.assertNotEqual(excluded["tools/root.py"]["current_sha256"],
                            excluded["tools/root.py"]["committed_sha256"])

    def test_bundle_view_materializes_code_and_links_only_visible_snapshot(self):
        bundle = self.root / "bundle"
        tools = bundle / "source-portable" / "tools"; tools.mkdir(parents=True)
        visible = bundle / "private" / "evaluation-inputs" / "visible"
        visible.mkdir(parents=True)
        (tools / "adaptive_search.py").write_text("VALUE = 1\n")
        destination = self.root / "bundle-view"
        names, original_visible = live.materialize_bundle_view(bundle, destination)
        self.assertEqual(names, ["source-portable/tools/adaptive_search.py"])
        self.assertEqual(original_visible, visible.resolve())
        self.assertEqual((destination / names[0]).read_text(), "VALUE = 1\n")
        link = destination / "private" / "evaluation-inputs" / "visible"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), visible.resolve())

    def test_bound_source_guard_rejects_unbound_local_module_before_execution(self):
        root = self.root / "guarded"; tools = root / "tools"; tools.mkdir(parents=True)
        marker = self.root / "executed"
        name = "round18_unbound_guard_fixture"
        (tools / f"{name}.py").write_text(
            f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n")
        sys.path.insert(0, str(tools))
        self.addCleanup(lambda: sys.path.remove(str(tools)) if str(tools) in sys.path else None)
        sys.modules.pop(name, None)
        with live.bound_source_guard(root, {}):
            with self.assertRaisesRegex(ImportError, "not in the committed-clean"):
                importlib.import_module(name)
        self.assertFalse(marker.exists())

    def test_bound_source_guard_rejects_out_of_root_python_symlink(self):
        root = self.root / "symlink-guarded"; tools = root / "tools"; tools.mkdir(parents=True)
        marker = self.root / "symlink-executed"
        outside = self.root / "outside.py"
        outside.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n")
        name = "round18_symlink_guard_fixture"
        (tools / f"{name}.py").symlink_to(outside)
        sys.path.insert(0, str(tools))
        self.addCleanup(lambda: sys.path.remove(str(tools)) if str(tools) in sys.path else None)
        sys.modules.pop(name, None)
        with live.bound_source_guard(root, {}):
            with self.assertRaisesRegex(ImportError, "bound in-root"):
                importlib.import_module(name)
        self.assertFalse(marker.exists())

    def test_bound_source_guard_rejects_out_of_root_package_directory_symlink(self):
        root = self.root / "package-symlink-guarded"
        tools = root / "tools"; tools.mkdir(parents=True)
        marker = self.root / "package-symlink-executed"
        outside = self.root / "outside-package"; outside.mkdir()
        name = "round18_package_symlink_guard_fixture"
        (outside / "__init__.py").write_text(
            f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n")
        (tools / name).symlink_to(outside, target_is_directory=True)
        sys.path.insert(0, str(tools))
        self.addCleanup(lambda: sys.path.remove(str(tools)) if str(tools) in sys.path else None)
        sys.modules.pop(name, None)
        with live.bound_source_guard(root, {}):
            with self.assertRaisesRegex(ImportError, "bound in-root"):
                importlib.import_module(name)
        self.assertFalse(marker.exists())

    def test_bound_source_guard_rejects_alias_to_different_trusted_file(self):
        root = self.root / "trusted-alias-guarded"
        tools = root / "tools"; tools.mkdir(parents=True)
        trusted = tools / "round18_trusted_guard_fixture.py"
        trusted.write_text("VALUE = 'trusted'\n")
        alias = "round18_alias_guard_fixture"
        (tools / f"{alias}.py").symlink_to(trusted)
        expected = {"tools/round18_trusted_guard_fixture.py": live.binding(trusted)}
        sys.path.insert(0, str(tools))
        self.addCleanup(lambda: sys.path.remove(str(tools)) if str(tools) in sys.path else None)
        sys.modules.pop(alias, None)
        with live.bound_source_guard(root, expected):
            with self.assertRaisesRegex(ImportError, "bound in-root"):
                importlib.import_module(alias)

    def test_bound_source_guard_rejects_sourceless_bytecode(self):
        root = self.root / "pyc-guarded"; tools = root / "tools"; tools.mkdir(parents=True)
        marker = self.root / "pyc-executed"
        name = "round18_pyc_guard_fixture"
        source = tools / f"{name}.py"
        source.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n")
        py_compile.compile(str(source), cfile=str(tools / f"{name}.pyc"), doraise=True)
        source.unlink()
        sys.path.insert(0, str(tools))
        self.addCleanup(lambda: sys.path.remove(str(tools)) if str(tools) in sys.path else None)
        sys.modules.pop(name, None)
        with live.bound_source_guard(root, {}):
            with self.assertRaisesRegex(ImportError, "bound in-root"):
                importlib.import_module(name)
        self.assertFalse(marker.exists())

    def test_bound_source_guard_executes_verified_source_not_stale_bytecode(self):
        root = self.root / "stale-pyc-guarded"; tools = root / "tools"; tools.mkdir(parents=True)
        name = "round18_stale_pyc_guard_fixture"
        source = tools / f"{name}.py"
        source.write_text("VALUE = 'old___'\n")
        original = source.stat()
        py_compile.compile(str(source), doraise=True)
        source.write_text("VALUE = 'source'\n")
        os.utime(source, ns=(original.st_atime_ns, original.st_mtime_ns))
        expected = {f"tools/{name}.py": live.binding(source)}
        sys.path.insert(0, str(tools))
        self.addCleanup(lambda: sys.path.remove(str(tools)) if str(tools) in sys.path else None)
        sys.modules.pop(name, None)
        with live.bound_source_guard(root, expected):
            module = importlib.import_module(name)
        self.assertEqual(module.VALUE, "source")
        sys.modules.pop(name, None)

    def test_additional500_timeout_reconcile_preserves_liability_and_closes_only_row(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("create table config(id integer primary key,cap integer,model_cap integer,blocked integer)")
        db.execute("insert into config values(1,400000000000,100000000000,1)")
        db.execute("create table requests(id text,model text,reserved integer,charged integer,status text)")
        db.execute("insert into requests values('req','gpt-6.1-sol',230860000,0,'uncertain')")
        db.execute("create table reconciliations(request_id text primary key,evidence_sha256 text,prior_status text,prior_charge integer,ceiling integer,policy text)")

        class Old:
            CAP = 400_000_000_000
            FULL_MODEL_CAP = 100_000_000_000
        class Financial:
            old = Old
            @staticmethod
            def binding(): return {"path": "/grant", "sha256": "a" * 64}
            @staticmethod
            def read_grant(db, required_binding=None): return {"grant": True}
            @staticmethod
            def liabilities(db):
                rows = db.execute("select reserved,charged,status from requests").fetchall()
                return (sum(charged + (reserved if status not in
                        ('settled','settled_upper_bound') else 0)
                        for reserved,charged,status in rows), {"gpt-6.1-sol": 230860000})
            @staticmethod
            def dispatch_totals(db, model, amount, optin):
                if amount != 0: raise AssertionError("uncertain liability was counted twice")
                return (230860000, 230860000, 900000000000)

        evidence = {"schema": "round18_provider_uncertainty_evidence_v1",
                    "request_id": "req", "reserved_nano_usd": 230860000,
                    "response_file_present": False, "provider_response_id_known": False,
                    "retry_performed": False, "candidate_complete": False,
                    "_binding": {"sha256": "b" * 64}}
        request = {"request_id": "req", "reserved_nano_usd": 230860000}
        prefix = {"max_rowid": 0, "request_count": 0, "charged_nano_usd": 0,
                  "rows_sha256": live.digest_bytes(live.canonical([]))}
        owned = {"req": ("gpt-6.1-sol", 230860000, 0, "uncertain")}
        result = live.reconcile_additional500_timeout(
            db, evidence, request, Financial, prefix, owned)
        self.assertEqual(result["status"], "settled_upper_bound")
        self.assertEqual(db.execute("select charged,status from requests").fetchone(),
                         (230860000, "settled_upper_bound"))
        self.assertEqual(db.execute("select blocked from config").fetchone(), (0,))
        self.assertEqual(db.execute("select ceiling,policy from reconciliations").fetchone(),
                         (230860000, "operator_additional500_full_ceiling_actual_charge_unknown"))


if __name__ == "__main__":
    unittest.main()
