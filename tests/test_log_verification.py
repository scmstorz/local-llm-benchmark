import copy
import unittest
from pathlib import Path

from local_llm_benchmark.log_incident_v05 import load_log_incident_case_v05, verify_incident_report_v05
from local_llm_benchmark.log_verification import verify_log_report
from local_llm_benchmark.runner import load_json

ROOT = Path(__file__).resolve().parents[1]
BASE = Path("tasks/agentic/log-incident-analysis")
CASE = BASE / "checkout-pool-regression/case-v0.5.json"


class LogVerificationTests(unittest.TestCase):
    def setUp(self):
        self.report = load_json(load_log_incident_case_v05(ROOT, CASE)["reference_report_path"])
        self.entries = self.report["rejected_hypotheses"]
        self.auth = next(e for e in self.entries if e["code"] == "authentication_failure")

    def test_reference_cases_and_missing_report(self):
        for case in (ROOT / BASE).glob("*/case-v0.5.json"):
            fixture = load_log_incident_case_v05(ROOT, case.relative_to(ROOT))
            self.assertTrue(verify_log_report(ROOT, case, load_json(fixture["reference_report_path"]))["verified_success"])
        self.assertFalse(verify_log_report(ROOT, CASE, None)["verified_success"])

    def test_alternative_and_partial(self):
        self.auth["evidence_ids"] = ["GATE-104", "AUTH-502"]
        previous = copy.deepcopy(self.report)
        self.assertFalse(verify_incident_report_v05(ROOT, CASE, self.report)["verified_success"])
        self.assertTrue(verify_log_report(ROOT, CASE, self.report)["verified_success"])
        self.assertEqual(self.report, previous)
        self.auth["evidence_ids"].pop()
        self.assertFalse(verify_log_report(ROOT, CASE, self.report)["verified_success"])
        self.entries.append(dict(self.auth, evidence_ids=["AUTH-502"]))
        self.assertFalse(verify_log_report(ROOT, CASE, self.report)["verified_success"])

    def test_duplicate_cannot_hide_unknown_event(self):
        self.entries.insert(0, dict(self.auth, evidence_ids=["UNLISTED-999"]))
        for _ in range(2):
            result = verify_log_report(ROOT, CASE, self.report)
            self.assertFalse(result["verified_success"])
            self.assertEqual(result["essential_pass_count"], 14)
            self.entries.reverse()
