import copy
import unittest
from pathlib import Path

from local_llm_benchmark import multi_format_document_analysis as original
from local_llm_benchmark.rollout_verification import CASE, verify_rollout_report
from local_llm_benchmark.runner import load_json


ROOT = Path(__file__).resolve().parents[1]


class RolloutVerificationTests(unittest.TestCase):
    def setUp(self):
        self.report = load_json(ROOT / CASE.parent / "reference/reference-report-v0.1.json")

    def verify(self, report):
        return verify_rollout_report(ROOT, CASE, report)

    def test_reference_and_known_addition(self):
        self.assertTrue(self.verify(self.report)["semantic_verified_success"])
        ref = next(x["source_ref"] for x in self.report["evidence"] if x["fact_code"] == "REL-EAST")
        self.report["conflicts"][0]["source_refs"].append(ref)
        before = copy.deepcopy(self.report)
        old = original.verify_multi_format_report(ROOT, CASE, self.report)
        new = self.verify(self.report)
        self.assertEqual(self.report, before)
        self.assertFalse(old["semantic_verified_success"])
        self.assertEqual(new["verifier_version"], "1.1.0")
        self.assertTrue(new["semantic_verified_success"])
        self.assertTrue(new["supplemental_free_text_review_required"])
        self.assertEqual(new["essential_pass_count"], new["essential_check_count"])
        for a, b in zip(old["checks"], new["checks"], strict=True):
            if a["check_id"] != "conflict_resolution":
                self.assertEqual(a, b)

    def test_evidence_errors_remain_failures(self):
        for fault in ("duplicate", "unknown", "missing", "swapped", "repeat_code", "omit_code"):
            with self.subTest(fault=fault):
                report = copy.deepcopy(self.report)
                a, b = [item["source_refs"] for item in report["conflicts"]]
                if fault == "duplicate":
                    a.append(a[0])
                elif fault == "unknown":
                    a.append("reliability-review.pdf#page=42")
                elif fault == "missing":
                    a.pop()
                elif fault == "swapped":
                    a[0], b[0] = b[0], a[0]
                elif fault == "repeat_code":
                    report["conflicts"].append(report["conflicts"][0])
                else:
                    report["conflicts"].pop()
                self.assertFalse(self.verify(report)["semantic_verified_success"])

    def test_orthogonal_failure_and_schema(self):
        self.report["recommended_actions"].pop()
        self.assertFalse(self.verify(self.report)["semantic_verified_success"])
        self.assertEqual(self.verify({})["essential_pass_count"], 0)
        with self.assertRaises(ValueError):
            verify_rollout_report(ROOT, Path("other.json"), self.report)
