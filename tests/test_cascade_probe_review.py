"""Only the recorded format failure fits the separate, optional transport review."""
import unittest
from unittest.mock import patch

from local_llm_benchmark import cascade_probe_review as review
from local_llm_benchmark import cascade_suite as strict

DIRECTORY = review.PROBES / "probes-20261225T1626Z"


@unittest.skipUnless((DIRECTORY / "execution-frozen.json").is_file(), "Local probe archive required")
class ProbeReview(unittest.TestCase):
    def test_strict_failure_stays_visible(self):
        with self.assertRaisesRegex(ValueError, "five technical checks"):
            strict.technical_admission(DIRECTORY, review.PROBE_DIGEST)
        result, _ = review.audit_probes(DIRECTORY, review.PROBE_DIGEST)
        self.assertEqual(result["strict_passes"], 4)
        self.assertEqual(result["transport_passes"], 5)
        self.assertEqual(result["contract_exceptions"], ["vibe.exact_final_nonce"])
        self.assertEqual(result["trials"][-1]["failed_checks"], ["exact_final_nonce"])
        self.assertFalse(result["trials"][-1]["strict_pass"])
        self.assertEqual(sum(r["requests"] for r in result["trials"]), 11)

    def test_other_failures_do_not_match(self):
        def changed(path):
            result = strict.read(path)
            if path == DIRECTORY / "trials/c05/result.json":
                result["final_answer"] = "Unexpected answer"
            return result

        with patch.object(review, "read", changed):
            with self.assertRaisesRegex(ValueError, "observed Vibe"):
                review.audit_probes(DIRECTORY, review.PROBE_DIGEST)
