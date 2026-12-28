"""Offline acceptance checks for the three new repository tasks."""
from __future__ import annotations

import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from local_llm_benchmark.coding import (
    load_coding_case,
    run_public_tests_in_workspace,
    verify_candidate_artifact,
    verify_coding_workspace,
)
from local_llm_benchmark.pi_v03_adapter import _public_test_command

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "tasks/coding/track-b/repository-cases-v0.1.json"
MERGE, REPLAY, BRIEF = (
    Path("tasks/coding/dev") / name / "case.json"
    for name in ("bulletin-merge", "stockroom-replay", "brief-publication")
)
CASES = (MERGE, REPLAY, BRIEF)


def copies(case_path, directory):
    base = ROOT / case_path.parent
    workspace = Path(directory) / "workspace"
    shutil.copytree(base / "fixture", workspace)
    return workspace, base / "reference"


class RepositoryValidation:
    """Same delivery, isolation and inventory invariants for both case packs."""
    index = INDEX
    cases = CASES

    def assert_layers(self, result, card, public, hidden):
        self.assertTrue(result["integrity"]["passed"], result["integrity"])
        for layer, expected in (("public", public), ("hidden", hidden)):
            run = result["tests"][layer]
            self.assertEqual(run["status"], "complete")
            self.assertIn(f"Ran {card[layer + '_tests']} tests in ", run["stderr"])
            self.assertEqual(run["passed"], expected, run["stderr"])
        self.assertEqual(result["verified_success"], public and hidden)

    def test_inventory_and_separation(self):
        pack = json.loads(self.index.read_text())
        self.assertEqual([row["case_path"] for row in pack["task_subset"]],
                         [str(case) for case in self.cases])
        for case_path, entry in zip(self.cases, pack["task_subset"]):
            with self.subTest(case=case_path):
                loaded = load_coding_case(ROOT, case_path)
                self.assertEqual(entry["case_id"], loaded["case"]["case_id"])
                visible = set(loaded["case"]["candidate_context"]["files"])
                writable = set(loaded["artifact_contract"]["allowed_path_globs"])
                self.assertEqual(visible - writable, loaded["protected_paths"])
                self.assertEqual(visible, set(loaded["baseline_inventory"]))
                self.assertFalse(any("verifier" in p or "reference/" in p for p in visible))
                for path in [loaded["hidden_test_path"], *(ROOT / case_path.parent / "reference").rglob("*")]:
                    if path.is_file():
                        self.assertFalse(path.is_relative_to(loaded["fixture_root"]))
                        self.assertNotIn(path.read_text().strip(), loaded["user_message"])
                inputs = {loaded[key] for key in ("case_path", "manifest_path", "task_path",
                                                  "card_path", "hidden_test_path")}
                inputs.add(ROOT / loaded["case"]["prompt"]["system_path"])
                for name in ("reference", "branches"):
                    inputs.update(p for p in (ROOT / case_path.parent / name).rglob("*")
                                  if p.is_file() and "__pycache__" not in p.parts)
                self.assertEqual(entry["sha256"],
                                 {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in inputs})

    def test_baselines_and_reference_in_both_delivery_modes(self):
        for case_path in self.cases:
            with self.subTest(case=case_path), tempfile.TemporaryDirectory() as directory:
                loaded = load_coding_case(ROOT, case_path)
                card = loaded["card"]
                workspace, ref = copies(case_path, directory)
                red = verify_coding_workspace(ROOT, case_path, workspace)
                self.assert_layers(red, card, False, False)
                shutil.copytree(ref, workspace, dirs_exist_ok=True)
                probe = run_public_tests_in_workspace(ROOT, case_path, workspace)
                self.assertTrue(probe["passed"])
                self.assertFalse(probe["hidden_tests_executed"])
                green = verify_coding_workspace(ROOT, case_path, workspace)
                self.assert_layers(green, card, True, True)
                response = "\n".join(
                    f'<<<FILE path="{path}">>>\n{(ref / path).read_text()}<<<END FILE>>>'
                    for path in green["integrity"]["changed_paths"]
                )
                direct = verify_candidate_artifact(ROOT, case_path, response)
                self.assertTrue(direct["verified_success"], direct)

    def test_fixture_modifications_cannot_change_public_tests(self):
        for case_path in self.cases:
            with self.subTest(case=case_path), tempfile.TemporaryDirectory() as directory:
                workspace, _ = copies(case_path, directory)
                next((workspace / "tests").glob("test_*.py")).write_text("")
                result = verify_coding_workspace(ROOT, case_path, workspace)
                self.assertEqual(result["failure_code"], "workspace_scope_violation")
                self.assertIsNone(result["tests"])

    @unittest.skipUnless(sys.platform == "darwin" and os.getenv("CHECK_REPOSITORY_SEATBELT") == "1",
                         "requires permission to start the macOS benchmark sandbox")
    def test_isolated_final_verification(self):
        from local_llm_benchmark.core_comparison_cells import coding_containment

        for case_path in self.cases:
            with self.subTest(case=case_path), tempfile.TemporaryDirectory() as directory:
                work = Path(directory).resolve()
                w, ref = copies(case_path, work)
                trace = work / "traces"
                with coding_containment(trace, str(case_path)):
                    result = run_public_tests_in_workspace(ROOT, case_path, w)
                    self.assertIn("FAILED (", result["public"]["stderr"])
                    shutil.copytree(ref, w, dirs_exist_ok=True)
                    result = verify_coding_workspace(ROOT, case_path, w)
                    self.assert_layers(result, load_coding_case(ROOT, case_path)["card"], True, True)
                admissions = [json.loads(p.read_text())["hidden_script_admitted"]
                              for p in sorted(trace.glob("tests-*.json"))]
                self.assertEqual(admissions, [False, False, True])

    def test_exact_public_command_with_no_inherited_import_path(self):
        for case_path in self.cases:
            with self.subTest(case=case_path), tempfile.TemporaryDirectory() as directory:
                w, ref = copies(case_path, directory)
                loaded = load_coding_case(ROOT, case_path)
                command = shlex.split(_public_test_command(loaded))
                env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
                for stage in ("original", "reference"):
                    if stage == "reference":
                        shutil.copytree(ref, w, dirs_exist_ok=True)
                    result = subprocess.run(command, cwd=w, env=env, text=True,
                                            capture_output=True, timeout=30)
                    self.assertIn(f"Ran {loaded['card']['public_tests']} tests in ", result.stderr)
                    self.assertEqual(result.returncode, int(stage == "original"), result.stderr)
                self.assertFalse(list(w.rglob("*.pyc")))


class RepositoryCases(RepositoryValidation, unittest.TestCase):
    def test_brief_module_entrypoint(self):
        with tempfile.TemporaryDirectory() as directory:
            w, ref = copies(BRIEF, directory)
            shutil.copytree(ref, w, dirs_exist_ok=True)
            raw = (w / "examples/import.json").read_text()
            for value in (raw, "{"):
                result = subprocess.run(
                    [sys.executable, "-B", "-m", "brief", "--edition", "public", "--format", "json"],
                    input=value, capture_output=True, text=True, timeout=10,
                    env={**os.environ, "PYTHONPATH": str(w / "src")}, cwd=w,
                )
                if value == raw:
                    self.assertEqual((result.returncode, result.stderr), (0, ""))
                    self.assertEqual(json.loads(result.stdout)["items"][1]["refs"], [2, 1])
                else:
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (2, "", "Cannot export brief\n"))

    def test_reproduce_git_merge_and_reject_either_parent(self):
        # Print to stdout. Never touch the project's index or a real working tree.
        for ext, filename, conflicts in (("sql", "audience.sql", 1), ("py", "dispatch.py", 0)):
            base = ROOT / MERGE.parent
            labels = ("consent", "base", "batching")
            merge = subprocess.run(
                ["git", "merge-file", "-p", "--diff3", "--marker-size=9",
                 *[part for label in labels for part in ("-L", label)],
                 *[f"{label}.{ext}" for label in labels]],
                cwd=base / "branches", capture_output=True, timeout=10,
            )
            self.assertEqual(merge.returncode, conflicts, merge.stderr)
            self.assertEqual(merge.stdout, (base / "fixture/src/bulletin" / filename).read_bytes())
        for side in ("consent", "batching"):
            with self.subTest(side=side), tempfile.TemporaryDirectory() as directory:
                w, ref = copies(MERGE, directory)
                shutil.copytree(ref, w, dirs_exist_ok=True)
                shutil.copyfile(base / "branches" / f"{side}.sql", w / "src/bulletin/audience.sql")
                r = verify_coding_workspace(ROOT, MERGE, w)
                self.assertEqual(r["failure_code"], "public_tests_failed")
                self.assertFalse(r["tests"]["hidden"]["passed"])

    def test_publicly_green_regressions_still_fail_hidden_acceptance(self):
        # Controlled faults target documented behaviour outside the public examples.
        changes = [
            (MERGE, "bulletin/audience.sql", "changed DESC, revision DESC",
             "changed DESC, revision ASC", "revision_ties"),
            (MERGE, "bulletin/audience.sql", "position = 1 AND enabled",
             "position = 1 AND reader > :after AND enabled", "duplicate_after_boundary"),
            (MERGE, "bulletin/audience.sql", "AND r.campaign = :campaign", "",
             "receipt_scope"),
            (REPLAY, "stockroom/worker.py", "    return count",
             "        if len(page) < page_size:\n            break\n    return count", "short_pages"),
            (REPLAY, "stockroom/posting.py", "feed.warehouse, feed.stream",
             'feed.warehouse + ":" + feed.stream', "namespace_survives_separator_collision"),
            (REPLAY, "stockroom/posting.py", "feed.warehouse, feed.stream",
             "id(ledger), feed.warehouse, feed.stream",
             "lost_ledger_acknowledgement"),
            (REPLAY, "stockroom/position.py", "type(v) is int", "isinstance(v, int)",
             "bad_checkpoint"),
            (BRIEF, "brief/references.py", 'if source.get("private"):',
             'if source.get("private") and "title" in source:', "private_alias"),
            (BRIEF, "brief/export.py", "if numbers[key] not in refs:",
             'if book["sources"][key]["title"] not in [sources[i-1]["title"] for i in refs]:',
             "canonical_identity"),
            (BRIEF, "brief/cli.py", 'stderr.write("Cannot export brief',
             'stderr.write("broken link: Cannot export brief', "option_and_parse_failures"),
        ]
        for case_path, target, old, new, sentinel in changes:
            with self.subTest(fault=sentinel), tempfile.TemporaryDirectory() as directory:
                w, ref = copies(case_path, directory)
                shutil.copytree(ref, w, dirs_exist_ok=True)
                path = w / "src" / target
                source = path.read_text()
                self.assertEqual(source.count(old), 1)
                path.write_text(source.replace(old, new))
                result = verify_coding_workspace(ROOT, case_path, w)
                self.assertEqual(result["failure_code"], "hidden_tests_failed", result)
                hidden = result["tests"]["hidden"]
                self.assertEqual(hidden["exit_code"], 1)
                self.assertRegex(hidden["stderr"], rf"(FAIL|ERROR): test_{sentinel}")


if __name__ == "__main__":
    unittest.main()
