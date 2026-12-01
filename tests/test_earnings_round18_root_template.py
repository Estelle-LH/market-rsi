from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import earnings_round18_root_template as root_template


class Round18RootTemplateTests(unittest.TestCase):
    def setUp(self):
        self.summary = json.loads((ROOT / "reproduction/round17/kit/reproduction-summary.json").read_text())
        self.receipt = json.loads((ROOT / "research/market_rsi/experiments/round18_16x3/readiness/ROUND18-LOCAL-BRIDGE-PUBLIC-RECEIPT-20261201.json").read_text())
        self.template = json.loads((ROOT / "research/market_rsi/experiments/round18_16x3/ROUND18-ROOT-TEMPLATE.json").read_text())

    def validate(self, template=None):
        return root_template.validate(self.summary, self.receipt, template or self.template)

    def test_verified_root_template(self):
        self.assertIs(self.validate(), self.template)

    def test_root_cannot_relabel_variance_as_algorithmic_gain(self):
        bad = deepcopy(self.template)
        bad["root"]["interpretation"] = "algorithmic_gain"
        with self.assertRaisesRegex(ValueError, "variance interpretation"):
            self.validate(bad)

    def test_root_score_must_equal_verified_reproduction(self):
        bad = deepcopy(self.template)
        bad["root"]["prediction_reference_score"] = 3.25
        with self.assertRaisesRegex(ValueError, "verified 3.24"):
            self.validate(bad)

    def test_private_alias_cannot_be_omitted_or_substituted(self):
        bad = deepcopy(self.template)
        bad["artifact_aliases"].pop("sealed_qa_copy")
        with self.assertRaisesRegex(ValueError, "Every required"):
            self.validate(bad)
        bad = deepcopy(self.template)
        bad["artifact_aliases"]["sealed_qa_copy"] = "sealed_harness_copy"
        with self.assertRaisesRegex(ValueError, "substitute or duplicate"):
            self.validate(bad)

    def test_candidate_independent_template_stays_blocked(self):
        for field, value in (("candidate_status", "CREATED"), ("launch_status", "READY")):
            bad = deepcopy(self.template)
            bad[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "unresolved launch blocker"):
                self.validate(bad)

    def test_template_cannot_fabricate_release(self):
        bad = deepcopy(self.template)
        bad["prospective_source"].update(commit="f" * 40, published=True)
        with self.assertRaisesRegex(ValueError, "cannot fabricate"):
            self.validate(bad)


if __name__ == "__main__":
    unittest.main()
