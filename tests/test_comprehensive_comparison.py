"""Protect coverage, raw-run admission and failure accounting without inference."""
import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from local_llm_benchmark.comprehensive_comparison import (
    ROOT, MODELS, SEEDS, admit, catalog, compatible, matrix, registry,
)


class ComprehensivePreparationTests(unittest.TestCase):
    def fixture(self):
        # Only the two runtime-migrated candidates need show renderer/parser fields
        # here. Deployment acceptance is a separate captured-metadata check.
        metadata = {"shows": {m: {} for m in MODELS}}
        return registry(ROOT, metadata), catalog(ROOT)

    def test_full_crossed_coverage_and_repetition_order(self):
        profiles, cases = self.fixture()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "profiles.json"
            path.write_text(json.dumps(profiles))
            rows = matrix(cases["cases"], profiles["profiles"], path)
        self.assertEqual(len(rows), 516)
        self.assertEqual(Counter(r["model"] for r in rows), {m: 86 for m in MODELS})
        self.assertEqual({r["seed"] for r in rows[:258]}, {SEEDS[0]})
        self.assertEqual({r["seed"] for r in rows[258:]}, {SEEDS[1]})
        for model in MODELS:
            a = {(r["case_id"], r["system"]) for r in rows if r["model"] == model and r["repetition"] == 1}
            b = {(r["case_id"], r["system"]) for r in rows if r["model"] == model and r["repetition"] == 2}
            self.assertEqual(a, b)
            self.assertEqual(len(a), 43)

    def test_calibration_stays_separate_with_bound_materials(self):
        _, cases = self.fixture()
        practical = [c for c in cases["cases"] if c["family"] == "practical_text"]
        self.assertEqual(len(practical), 2)
        for case in practical:
            self.assertFalse(case["holdout"])
            self.assertFalse(case["scored_benchmark_case"])
            self.assertEqual(case["systems"], ["direct-practical"])
            self.assertEqual(len(case["artifact_sha256"]), 7)

    def test_old_selected_profiles_are_byte_equivalent_json_not_retuned(self):
        before = (ROOT / "models/core-comparison-profiles-v0.2.json").read_bytes()
        profiles, _ = self.fixture()
        old = json.loads(before)["profiles"]
        for profile in old:
            self.assertEqual(profile, next(p for p in profiles["profiles"] if p["model"] == profile["model"]))
        self.assertEqual((ROOT / "models/core-comparison-profiles-v0.2.json").read_bytes(), before)

    def test_failed_attempt_is_reused_external_censor_is_not_a_zero(self):
        for kind in ("complete", "whole_trial_timeout", "native_request_deadline", "infrastructure_failure"):
            row = {"generation_status": "new_attempt_needed", "historical_sources": []}
            result = admit(row, {"terminal_kind": kind}, [])
            self.assertEqual(result, "reuse_raw_attempt")
            self.assertEqual(row["selected_source"]["terminal_kind"], kind)
        for kind in ("owner_censored", "resource_censored"):
            row = {"generation_status": "new_attempt_needed", "historical_sources": []}
            self.assertEqual(admit(row, {"terminal_kind": kind}, []), "external_censor_not_a_model_failure")
            self.assertEqual(row["generation_status"], "new_attempt_needed")
            self.assertNotIn("selected_source", row)
            self.assertTrue(row["replacement_requires_explicit_launch_plan"])

    def test_no_condition_seed_or_task_cap_drift_admitted(self):
        row = {"model": "m", "case_id": "c", "case_path": "case.json", "case_sha256": "s",
               "system": "mini-log", "maximum_model_requests": 10000, "whole_trial_seconds": 3600,
               "condition": {"think": True, "seed": 42, "num_ctx": 131072}}
        source = copy.deepcopy(row)
        self.assertEqual(compatible(row, source, 3600), [])
        for key, value in (("seed", 314159), ("think", 1), ("num_ctx", 65536)):
            changed = copy.deepcopy(source)
            changed["condition"][key] = value
            self.assertIn("condition_differs", compatible(row, changed, 3600))
        changed = copy.deepcopy(source)
        changed["maximum_model_requests"] = 16
        self.assertIn("maximum_model_requests_differs", compatible(row, changed, 3600))
        self.assertIn("whole_trial_seconds_differs", compatible(row, source, 1800))

    def test_no_duplicate_source_or_success_cherry_picking(self):
        row = {"generation_status": "new_attempt_needed", "historical_sources": []}
        admit(row, {"terminal_kind": "infrastructure_failure", "cell_id": "first"}, [])
        with self.assertRaisesRegex(ValueError, "Multiple sources"):
            admit(row, {"terminal_kind": "complete", "cell_id": "later_better"}, [])
        self.assertEqual(row["selected_source"]["cell_id"], "first")
        rejected = {"generation_status": "new_attempt_needed", "historical_sources": []}
        self.assertEqual(admit(rejected, {"terminal_kind": "complete"}, ["condition_differs"]), "incompatible")
        self.assertNotIn("selected_source", rejected)
        with self.assertRaisesRegex(ValueError, "Unknown terminal"):
            admit(rejected, {"terminal_kind": "unknown_failure"}, [])


if __name__ == "__main__":
    unittest.main()
