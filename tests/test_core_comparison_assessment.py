"""Evaluation safety: no rescoring on reveal, no censored failures or zero usage."""
import copy
import tempfile
import unittest
from pathlib import Path

from local_llm_benchmark.core_comparison_evaluation import write_new
from local_llm_benchmark.core_comparison_report import (
    group_summary, terminal_kind, validate_score_arithmetic, verified_review_inputs,
    verify_hashes,
)
from local_llm_benchmark.runner import sha256_file


class CohortAssessmentTests(unittest.TestCase):
    def test_owner_pause_is_not_timeout_or_operational_failure(self):
        closeout = {"owner_interrupted": ["a"], "resource_interrupted": ["b"],
                    "whole_trial_timeouts": ["c"], "known_local_native_deadline": ["d"],
                    "infrastructure_failures": ["e"]}
        self.assertEqual(terminal_kind("a", "interrupted", closeout), "owner_censored")
        self.assertEqual(terminal_kind("c", "interrupted", closeout), "whole_trial_timeout")
        self.assertEqual(terminal_kind("e", "infrastructure_failure", closeout), "infrastructure_failure")
        with self.assertRaises(ValueError):
            terminal_kind("unknown", "interrupted", closeout)
        template = {"artifact_test_pass": None, "deterministic_acceptance": None,
                    "fully_accepted": None, "source_grounding_pass": None, "trial_wall_seconds": None}
        rows = [{**template, "terminal_kind": "owner_censored"},
                {**template, "terminal_kind": "resource_censored"},
                {**template, "terminal_kind": "whole_trial_timeout", "trial_wall_seconds": 3600},
                {**template, "terminal_kind": "complete", "fully_accepted": True, "trial_wall_seconds": 25}]
        result = group_summary(rows)
        self.assertEqual(result["uncensored_attempts"], 2)
        self.assertEqual(result["fully_accepted"], 1)
        self.assertEqual(result["completed_trial_time_median_seconds"], 25)

    def test_changed_frozen_artifact_or_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "answer.json"
            write_new(artifact, {"frozen": True})
            digest = sha256_file(artifact)
            verify_hashes(root, {"answer.json": digest})
            with self.assertRaises(FileExistsError):
                write_new(artifact, {"frozen": False})
            artifact.write_text("changed")
            with self.assertRaises(ValueError):
                verify_hashes(root, {"answer.json": digest})
            with self.assertRaises(ValueError):
                verify_hashes(root, {"../answer.json": digest})

    def test_reveal_rejects_unfrozen_assessment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_new(root / "intake-frozen.json", {"sha256": {}})
            write_new(root / "evaluation-v0.2/state.json", {"phase": "initialized"})
            with self.assertRaisesRegex(ValueError, "must be frozen"):
                verified_review_inputs(root)

    def test_real_rubric_arithmetic_and_caps_cannot_be_silently_changed(self):
        # Project-authored knowledge rubric; small independent synthetic assessment.
        from local_llm_benchmark.core_comparison_evaluation import read
        card = read(Path("tasks/general-knowledge/dev/confidence-intervals/benchmark-card.json"))
        result = {"fact_assessments": [{"id": x["id"], "status": "full"} for x in card["key_facts"]],
                  "idea_assessments": [{"id": x["id"], "status": "full"} for x in card["key_ideas"]],
                  "dimension_scores": {"factual_accuracy": 25, "explanatory_quality": 10,
                                       "epistemic_precision": 10, "structure_clarity": 10, "compression": 0},
                  "deterministic_checks": {"nonempty": True, "language_pass": True,
                                           "maximum_words": 800, "maximum_words_pass": False,
                                           "generation_complete": True, "reasoning_markup_absent": True},
                  "errors": [], "score_summary": {"key_fact_coverage": 25, "key_idea_coverage": 15,
                    "raw_total": 95, "final_total": 59, "caps_applied": ["word_count_above_800"]}}
        validate_score_arithmetic(result, card)
        changed = copy.deepcopy(result)
        changed["score_summary"]["final_total"] = 95
        with self.assertRaises(ValueError):
            validate_score_arithmetic(changed, card)
        changed = copy.deepcopy(result)
        changed["fact_assessments"][1]["id"] = "KF01"
        with self.assertRaises(ValueError):
            validate_score_arithmetic(changed, card)


if __name__ == "__main__":
    unittest.main()
