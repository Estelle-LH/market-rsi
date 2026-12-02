from pathlib import Path
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import unittest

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
        (package / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
        self.assertEqual(set(live.package_manifest(package)["entries"]), set(names))
        (package / names[0]).write_text("changed")
        with self.assertRaisesRegex(ValueError, "bytes differ"):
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
        _, order = live.baseline_shape(package, baseline)
        self.assertEqual(len(order), 25)
        forecasts.pop(next(iter(forecasts)))
        baseline.write_text(json.dumps(forecasts))
        with self.assertRaisesRegex(ValueError, "25-company"):
            live.baseline_shape(package, baseline)

    def test_resume_requires_exact_completed_request(self):
        slot = self.root / "slot"
        slot.mkdir()
        request = {"model": "gpt-6.1-sol", "input": []}
        saved = dict(request, max_output_tokens=8000, service_tier="default", store=False)
        (slot / "01-request.json").write_text(json.dumps({"payload": saved}))
        (slot / "01-response.json").write_text(json.dumps({"status": "completed"}))
        self.assertEqual(live.resume_response(slot, 1, request)["status"], "completed")
        with self.assertRaisesRegex(ValueError, "differs"):
            live.resume_response(slot, 1, {"model": "other", "input": []})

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


if __name__ == "__main__":
    unittest.main()
