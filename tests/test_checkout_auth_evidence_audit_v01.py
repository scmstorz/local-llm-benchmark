"""Positive and negative controls for the isolated evidence-list audit.

The production v0.5 verifier retains its historical behavior. These tests
qualify a separately identified amendment in a disposable fixture copy.
"""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from local_llm_benchmark.log_incident_v05 import (
    load_log_incident_case_v05,
    verify_incident_report_v05,
)
from scripts.audit_checkout_auth_evidence_v01 import (
    AMENDMENT, ROOT, amended_checkout, read, sha,
)

CASE = Path("tasks/agentic/log-incident-analysis/checkout-pool-regression/case-v0.5.json")


def failed(result: dict) -> set[str]:
    return {c["check_id"] for c in result["checks"] if not c["passed"]}


class CheckoutAuthEvidenceAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rule = read(ROOT / AMENDMENT)
        cls.original_hashes = {p: sha(ROOT / p) for p in cls.rule["base_sha256"]}
        loaded = load_log_incident_case_v05(ROOT, CASE)
        cls.reference = read(loaded["reference_report_path"])
        cls.context = amended_checkout()
        cls.amended_root, _, _ = cls.context.__enter__()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.context.__exit__(None, None, None)
        if cls.original_hashes != {p: sha(ROOT / p) for p in cls.original_hashes}:
            raise AssertionError("Audit changed original source bytes")

    def report(self, event_ids: list[str]) -> dict:
        report = copy.deepcopy(self.reference)
        for item in report["rejected_hypotheses"]:
            if item["code"] == "authentication_failure":
                item["evidence_ids"] = event_ids
                item["reason"] = (
                    "Customer-token validation is healthy; the expired-token401 "
                    "belongs to an unrelated /admin probe."
                )
        report["evidence"].append({
            "event_id": "GATE-104", "file": "logs/gateway-2026-09-05.log",
            "supports": "rejected_hypothesis",
        })
        return report

    def test_gateway_probe_is_equivalent_to_the_accepted_auth_probe(self) -> None:
        fixture = ROOT / CASE.parent / "fixture/logs"
        auth = [json.loads(line) for line in (fixture / "auth.jsonl").read_text().splitlines()]
        probe = next(r for r in auth if r["event_id"] == "AUTH-500")
        gateway = next(line for line in (fixture / "gateway-2026-09-05.log").read_text().splitlines() if line.startswith("GATE-104 "))
        self.assertIn("trace_id=" + probe["trace_id"], gateway)
        self.assertIn("route=" + probe["route"], gateway)
        self.assertIn("expired_token", gateway)
        self.assertIn("expired access token", probe["message"])

    def test_qualified_pair_reproduces_the_false_negative_and_repairs_only_it(self) -> None:
        report = self.report(["AUTH-502", "GATE-104"])
        baseline = verify_incident_report_v05(ROOT, CASE, report)
        amended = verify_incident_report_v05(self.amended_root, CASE, report)
        self.assertEqual(failed(baseline), {"distractor_rejection"})
        self.assertEqual(baseline["essential_pass_count"], 14)
        self.assertTrue(amended["semantic_verified_success"])
        self.assertEqual(amended["essential_pass_count"], 15)
        for a, b in zip(baseline["checks"], amended["checks"]):
            if a["check_id"] != "distractor_rejection":
                self.assertEqual(a, b)

    def test_old_accepted_groups_remain_accepted(self) -> None:
        for group in (["AUTH-500", "AUTH-502"], ["AUTH-501", "AUTH-502"]):
            with self.subTest(group=group):
                report = self.report(group)
                self.assertTrue(verify_incident_report_v05(ROOT, CASE, report)["semantic_verified_success"])
                self.assertTrue(verify_incident_report_v05(self.amended_root, CASE, report)["semantic_verified_success"])

    def test_partial_or_irrelevant_groups_still_fail(self) -> None:
        for group in (["AUTH-502"], ["GATE-104"], ["AUTH-500", "GATE-104"],
                      ["AUTH-502", "GATE-103"], ["AUTH-502", "NO-SUCH-EVENT"]):
            with self.subTest(group=group):
                result = verify_incident_report_v05(self.amended_root, CASE, self.report(group))
                self.assertEqual(failed(result), {"distractor_rejection"})

    def test_probe_mentioned_only_in_prose_or_global_evidence_does_not_count(self) -> None:
        report = self.report(["AUTH-502"])
        for item in report["rejected_hypotheses"]:
            if item["code"] == "authentication_failure":
                item["reason"] += " GATE-104 is the unrelated expired-token probe."
        result = verify_incident_report_v05(self.amended_root, CASE, report)
        self.assertEqual(failed(result), {"distractor_rejection"})

    def test_wrong_source_file_still_fails_citation_integrity(self) -> None:
        report = self.report(["AUTH-502", "GATE-104"])
        report["evidence"][-1]["file"] = "logs/auth.jsonl"
        result = verify_incident_report_v05(self.amended_root, CASE, report)
        self.assertEqual(failed(result), {"citation_integrity"})

    def test_new_group_cannot_reject_a_different_hypothesis(self) -> None:
        report = self.report(["AUTH-502", "GATE-104"])
        for item in report["rejected_hypotheses"]:
            if item["code"] == "database_outage":
                item["evidence_ids"] = ["AUTH-502", "GATE-104"]
        result = verify_incident_report_v05(self.amended_root, CASE, report)
        self.assertEqual(failed(result), {"distractor_rejection"})

    def test_unrelated_requirements_are_not_relaxed(self) -> None:
        report = self.report(["AUTH-502", "GATE-104"])
        report["uncertainties"] = []
        result = verify_incident_report_v05(self.amended_root, CASE, report)
        self.assertEqual(failed(result), {"uncertainty"})

    def test_fixture_truth_changes_by_exactly_one_group(self) -> None:
        original = load_log_incident_case_v05(ROOT, CASE)
        amended = load_log_incident_case_v05(self.amended_root, CASE)
        expected = copy.deepcopy(original["ground_truth"])
        expected["accepted_rejected_hypothesis_evidence_groups"]["authentication_failure"].append(["AUTH-502", "GATE-104"])
        self.assertEqual(amended["ground_truth"], expected)
        self.assertEqual(sha(amended["task_path"]), sha(original["task_path"]))
        self.assertEqual(sha(amended["criteria_path"]), sha(original["criteria_path"]))
        self.assertEqual(amended["manifest"], original["manifest"])


if __name__ == "__main__":
    unittest.main()
