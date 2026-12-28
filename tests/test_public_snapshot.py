from __future__ import annotations

import hashlib
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.audit_public_snapshot import audit
from scripts.export_public_snapshot import is_public, public_report_payload
from scripts.prepare_public_release import (
    canonical_remote,
    run_full_candidate_diff_check,
    sync_snapshot,
    tree_fingerprint,
)
from scripts.run_public_tests import PUBLIC_TEST_MODULES, REPO_ROOT


class PublicSnapshotPolicyTests(unittest.TestCase):
    def test_nine_profile_export_reproduces_the_frozen_report(self) -> None:
        relative = "reports/comprehensive-comparison-with-mistral-v0.1.json"
        payload = public_report_payload(relative, (REPO_ROOT / relative).read_bytes())
        self.assertEqual(public_report_payload(relative, payload), payload)
        value = json.loads(payload)
        defaults = value.pop("by_case_defaults")
        self.assertEqual(defaults, {"reading_means": {}})
        cases = value["by_case"]
        keys = list(next(row for row in cases if row.get("reading_means")))
        for index, row in enumerate(cases):
            self.assertEqual(len(row["seed_results"]), 2)
            full = {**defaults, **row}
            self.assertEqual(full.keys(), set(keys))
            cases[index] = {key: full[key] for key in keys}
        original = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
        self.assertEqual(
            hashlib.sha256(original).hexdigest(),
            "e8197592ca2b9f22578d5c7c215c3c5a2ceca5ce3c54a367728e23048b5fb56a",
        )

    def test_new_assessment_exports_reject_private_fields_and_unknown_schemas(self) -> None:
        for profile in ("mistral", "ripple"):
            relative = f"reports/comprehensive-comparison-with-{profile}-v0.1.json"
            original = (REPO_ROOT / relative).read_bytes()
            if profile == "ripple":
                self.assertEqual(public_report_payload(relative, original), original)
            with self.assertRaisesRegex(ValueError, "schema"):
                public_report_payload(relative, b"{}")
            value = json.loads(original)
            value["by_case"][0]["seed_results"][0]["owner_instruction"] = "fixture"
            with self.assertRaisesRegex(ValueError, "Private material"):
                public_report_payload(relative, json.dumps(value).encode())

    def test_seven_profile_public_copy_compacts_without_changing_values_or_source(self) -> None:
        value = {"schema_version": "common-seven-model-assessment-with-flint-v0.1",
                 "family_model": [{"model": "model", "quality_mean": 73.4}],
                 "limits": {"tokens": None}, "label": "Quellenprüfung"}
        original = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
        copy = public_report_payload("reports/comprehensive-comparison-with-flint-v0.1.json", original)
        self.assertEqual(json.loads(copy), value)
        self.assertEqual(json.loads(original), value)
        self.assertLess(len(copy), len(original))
        value["private"] = {"candidate_id": "candidate-secret"}
        with self.assertRaisesRegex(ValueError, "Private material"):
            public_report_payload("reports/comprehensive-comparison-with-flint-v0.1.json", json.dumps(value).encode())
        with self.assertRaisesRegex(ValueError, "schema"):
            public_report_payload("reports/comprehensive-comparison-with-flint-v0.1.json", b"{}")

    def test_core_report_publication_removes_mapping_without_changing_results(self) -> None:
        value = {"schema_version": "profiled-core-assessment-v0.1",
                 "cells": [{"cell_id": "cell-001", "candidate_id": "candidate-secret",
                            "model": "model", "quality_score": 83.5}]}
        raw = json.dumps(value).encode()
        public = json.loads(public_report_payload(
            "reports/core-profile-comparison-assessment-v0.1.json", raw))
        self.assertNotIn("candidate_id", public["cells"][0])
        self.assertEqual(public["cells"][0]["quality_score"], 83.5)
        self.assertEqual(json.loads(raw), value)
        self.assertEqual(public_report_payload("tasks/frozen.json", raw), raw)
        value["unexpected"] = "candidate-secret"
        with self.assertRaises(ValueError):
            public_report_payload("reports/core-profile-comparison-assessment-v0.1.json",
                                  json.dumps(value).encode())

    def test_public_project_artifacts_are_included(self) -> None:
        self.assertTrue(is_public(".gitattributes"))
        self.assertTrue(is_public("CHANGELOG.md"))
        self.assertTrue(is_public("README.md"))
        self.assertTrue(is_public("PUBLICATION.md"))
        self.assertTrue(is_public("RELEASING.md"))
        self.assertTrue(is_public("local_llm_benchmark/runner.py"))
        self.assertTrue(is_public("tasks/general-knowledge/README.md"))
        self.assertTrue(is_public("reports/overview.md"))
        self.assertTrue(is_public("docs/benchmark-design.md"))
        self.assertTrue(is_public("docs/ripple-suite-v0.1.md"))
        self.assertTrue(is_public("docs/model-profile-controls-v0.1.md"))
        self.assertTrue(is_public("docs/multi-format-document-analysis-v0.1.md"))
        self.assertTrue(is_public("docs/multi-format-transfer-v0.2.md"))
        self.assertTrue(is_public("docs/multi-format-transfer-smoke-runtime-v0.3.md"))
        self.assertTrue(is_public("docs/multi-format-verification-v0.3.md"))
        self.assertTrue(is_public("docs/performance-reliability-v0.1.md"))
        self.assertTrue(is_public("docs/quality-evaluation-v0.2.md"))
        self.assertTrue(is_public("docs/quality-confirmation-v0.3.md"))
        self.assertTrue(
            is_public("docs/quality-stochasticity-knowledge-v0.2.md")
        )

    def test_local_research_material_is_excluded(self) -> None:
        self.assertFalse(is_public("INTERNAL_LEARNING_CASE_STUDY.md"))
        self.assertFalse(is_public("SESSION_HANDOFF.md"))
        self.assertFalse(is_public("PROJECT_STATUS.md"))
        self.assertFalse(is_public("docs/case-study-log.md"))
        self.assertFalse(is_public("docs/case-study-writing-agent-brief.md"))
        self.assertFalse(
            is_public("docs/learning-workflow-blog-post-agent-brief.md")
        )
        self.assertFalse(is_public("docs/case-study-assets/screenshot.png"))
        self.assertFalse(is_public("data/private/source.md"))
        self.assertFalse(is_public("results/raw/run.json"))
        self.assertFalse(is_public("tasks/studies/quality-confirmation-bayes-v0.3.json"))
        self.assertFalse(is_public("tasks/studies/quality-confirmation-writing-v0.3.json"))
        self.assertFalse(is_public("tasks/studies/practical-model-profiles-v0.1.draft.json"))
        self.assertFalse(is_public("tasks/studies/practical-profile-calibration-v0.1.draft.json"))
        self.assertFalse(is_public("tasks/workflow-drafts/offline-writing-v0.1/conditions.draft.json"))
        self.assertFalse(is_public("tasks/workflow-drafts/offline-writing-v0.1/candidate/brief.md"))
        self.assertFalse(is_public("integrations/.python/bin/python3.12"))
        self.assertFalse(is_public("integrations/mirror/.venv/pyvenv.cfg"))
        self.assertFalse(is_public("integrations/vibe/.venv/bin/vibe"))
        self.assertTrue(is_public("integrations/mirror/uv.lock"))
        self.assertTrue(is_public("integrations/vibe/uv.lock"))

    def test_audit_rejects_owner_plans_even_if_the_export_filter_is_bypassed(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            names = [
                "SESSION_HANDOFF.md",
                "INTERNAL_LEARNING_CASE_STUDY.md",
                "tmp/research-note.md",
                "docs/chess-coach-studienjournal.md",
                "docs/practical-text-review-v0.2.md",
                "tasks/refusal/v0.1/intensity.de.json",
                "local_llm_benchmark/refusal_suite.py",
                "tests/test_refusal_audit.py",
                "tasks/studies/practical-model-profiles-v0.1.draft.json",
                "tasks/studies/practical-profile-calibration-v0.1.draft.json",
                "tasks/workflow-drafts/offline-writing-v0.1/conditions.draft.json",
            ]
            for name in names:
                self.assertFalse(is_public(name), name)
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("{}\n", encoding="utf-8")
            rejected = {finding.path for finding in audit(root)
                        if finding.detail == "path is outside the public boundary"}
            self.assertEqual(rejected, set(names))

    def test_audit_accepts_small_linked_public_tree(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            (root / "README.md").write_text(
                "[Method](docs/method.md)\n", encoding="utf-8"
            )
            (root / "docs/method.md").write_text("# Method\n", encoding="utf-8")

            self.assertEqual(audit(root), [])

    def test_audit_rejects_private_content_and_broken_links(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            synthetic_email = "private" + chr(64) + "example.test"
            (root / "README.md").write_text(
                f"Contact {synthetic_email}. [Missing](missing.md)\n",
                encoding="utf-8",
            )
            private = root / "data/private"
            private.mkdir(parents=True)
            (private / "source.md").write_text("private\n", encoding="utf-8")

            details = {finding.detail for finding in audit(root)}
            self.assertIn("matched email address pattern", details)
            self.assertIn("broken local link: missing.md", details)
            self.assertIn("path is outside the public boundary", details)

    def test_audit_accepts_only_frozen_binary_fixtures(self) -> None:
        relatives = [
            Path(
                "tasks/agentic/multi-format-document-analysis/"
                "rollout-readiness-reconciliation/fixture/rollout-policy.docx"
            ),
            Path(
                "tasks/agentic/multi-format-document-analysis/"
                "rollout-readiness-reconciliation/fixture/regional-readiness.xlsx"
            ),
            Path(
                "tasks/agentic/multi-format-document-analysis/"
                "rollout-readiness-reconciliation/fixture/reliability-review.pdf"
            ),
            Path(
                "tasks/agentic/multi-format-document-analysis/"
                "supplier-award-reconciliation/fixture/supplier-selection-policy.docx"
            ),
            Path(
                "tasks/agentic/multi-format-document-analysis/"
                "supplier-award-reconciliation/fixture/supplier-assurance-review.pdf"
            ),
            Path(
                "tasks/agentic/multi-format-document-analysis/"
                "supplier-award-reconciliation/fixture/bid-evaluation.xlsx"
            ),
        ]
        for mutated_relative in relatives:
            with self.subTest(mutated_relative=mutated_relative):
                with TemporaryDirectory() as directory:
                    root = Path(directory)
                    for relative in relatives:
                        source = REPO_ROOT / relative
                        target = root / relative
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(source.read_bytes())
                    self.assertEqual(audit(root), [])

                    source = REPO_ROOT / mutated_relative
                    target = root / mutated_relative
                    target.write_bytes(source.read_bytes() + b"\x00")
                    details = {finding.detail for finding in audit(root)}
                    self.assertIn(
                        "binary file does not match its frozen SHA-256",
                        details,
                    )

    def test_full_diff_check_includes_new_untracked_files(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(
                ["git", "init", "-b", "main"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            subprocess.run(
                [
                    "git",
                    "config",
                    "user.email",
                    "test" + chr(64) + "example.invalid",
                ],
                cwd=root,
                check=True,
            )
            (root / "tracked.txt").write_text("tracked\n", encoding="utf-8")
            subprocess.run(["git", "add", "tracked.txt"], cwd=root, check=True)
            subprocess.run(
                ["git", "commit", "-m", "baseline"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            candidate = root / "new-file.md"
            candidate.write_text("# New file\n\n", encoding="utf-8")

            with self.assertRaises(subprocess.CalledProcessError):
                run_full_candidate_diff_check(root)

            candidate.write_text("# New file\n", encoding="utf-8")
            run_full_candidate_diff_check(root)

    def test_audit_rejects_an_escaping_directory_symlink(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory) / "snapshot"
            root.mkdir()
            (root / "external").symlink_to(Path(directory).parent)

            details = {finding.detail for finding in audit(root)}
            self.assertIn("symlink escapes the snapshot", details)

    def test_public_test_modules_exist(self) -> None:
        for module in PUBLIC_TEST_MODULES:
            with self.subTest(module=module):
                relative = Path(*module.split(".")).with_suffix(".py")
                self.assertTrue((REPO_ROOT / relative).is_file())

    def test_frozen_ascii_pdf_uses_binary_attributes_without_disabling_text_checks(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test" + chr(64) + "example.invalid"], cwd=root, check=True)
            (root / "README.md").write_text("# Test\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-m", "baseline"], cwd=root, check=True, capture_output=True)
            source = REPO_ROOT / (
                "tasks/agentic/multi-format-document-analysis/"
                "supplier-award-reconciliation/fixture/supplier-assurance-review.pdf"
            )
            data = source.read_bytes()
            self.assertNotIn(b"\x00", data)
            (root / "frozen.pdf").write_bytes(data)
            with self.assertRaises(subprocess.CalledProcessError):
                run_full_candidate_diff_check(root)
            (root / ".gitattributes").write_bytes((REPO_ROOT / ".gitattributes").read_bytes())
            run_full_candidate_diff_check(root)
            self.assertEqual((root / "frozen.pdf").read_bytes(), data)
            (root / "bad.md").write_text("text with trailing spaces  \n", encoding="utf-8")
            with self.assertRaises(subprocess.CalledProcessError):
                run_full_candidate_diff_check(root)

    def test_remote_spellings_are_compared_by_repository(self) -> None:
        ssh = "git" + chr(64) + "github.com:Example/Benchmark.git"
        https = "https://github.com/example/benchmark"
        self.assertEqual(canonical_remote(ssh), canonical_remote(https))

    def test_release_sync_updates_adds_and_removes_tracked_files(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = root / "snapshot"
            public_clone = root / "public"
            snapshot.mkdir()
            public_clone.mkdir()

            (snapshot / "keep.txt").write_text("new\n", encoding="utf-8")
            (snapshot / "added.txt").write_text("added\n", encoding="utf-8")
            (public_clone / "keep.txt").write_text("old\n", encoding="utf-8")
            (public_clone / "removed.txt").write_text("old\n", encoding="utf-8")

            sync_snapshot(
                snapshot,
                public_clone,
                ["keep.txt", "removed.txt"],
            )

            self.assertEqual(
                (public_clone / "keep.txt").read_text(encoding="utf-8"),
                "new\n",
            )
            self.assertEqual(
                (public_clone / "added.txt").read_text(encoding="utf-8"),
                "added\n",
            )
            self.assertFalse((public_clone / "removed.txt").exists())

    def test_tree_fingerprint_detects_test_side_effects(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "artifact.txt"
            artifact.write_text("before\n", encoding="utf-8")
            before = tree_fingerprint(root)

            artifact.write_text("after\n", encoding="utf-8")

            self.assertNotEqual(tree_fingerprint(root), before)


if __name__ == "__main__":
    unittest.main()
