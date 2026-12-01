import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from earnings_advisor330_confirmation_gate import evaluate, REQUIRED_PACKAGE_FILES


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True))


class ConfirmationCoverageGateTests(unittest.TestCase):
    def fixture(self, root, package_companies):
        root = Path(root)
        package = root / "package"
        visible = root / "visible"
        heldout = [f"CIK{i:010d}" for i in range(25)]
        companies = []
        for cik in heldout:
            directory = visible / cik
            directory.mkdir(parents=True)
            companies.append({"cik": cik, "visible_root": str(directory)})
        plan = root / "plan.json"
        write(plan, {"companies": companies})
        split = root / "split.json"
        write(split, {
            "heldout": heldout,
            "data_plan": {"sha256": hashlib.sha256(plan.read_bytes()).hexdigest()},
        })
        for name in REQUIRED_PACKAGE_FILES:
            write(package / name, {"companies": {cik: {} for cik in package_companies}})
        return package, split, plan, heldout

    def test_pass_requires_complete_heldout_coverage(self):
        with TemporaryDirectory() as tmp:
            heldout = [f"CIK{i:010d}" for i in range(25)]
            package, split, plan, _ = self.fixture(tmp, heldout)
            result = evaluate(package, split, plan)
            self.assertTrue(result["confirmation_ready"])
            self.assertEqual(result["status"], "PASS")
            self.assertFalse(result["private_qa_content_read_by_gate"])

    def test_missing_predictor_inputs_fail_closed(self):
        with TemporaryDirectory() as tmp:
            package, split, plan, heldout = self.fixture(tmp, [])
            result = evaluate(package, split, plan)
            self.assertFalse(result["confirmation_ready"])
            self.assertEqual(
                result["status"],
                "BLOCKED_CANDIDATE_UNDEFINED_ON_CONFIRMATION_PANEL",
            )
            self.assertEqual(result["missing_predictor_company_count"], 25)
            for name in REQUIRED_PACKAGE_FILES:
                self.assertEqual(result["missing_predictor_inputs_by_file"][name], heldout)
            self.assertEqual(result["api_calls"], 0)

    def test_plan_hash_must_match_frozen_split(self):
        with TemporaryDirectory() as tmp:
            heldout = [f"CIK{i:010d}" for i in range(25)]
            package, split, plan, _ = self.fixture(tmp, heldout)
            write(plan, {"companies": []})
            with self.assertRaisesRegex(ValueError, "does not bind"):
                evaluate(package, split, plan)


if __name__ == "__main__":
    unittest.main()
