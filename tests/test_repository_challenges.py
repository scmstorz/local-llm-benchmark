"""Second pack: each deliberately faulty solution must pass public tests only."""
from pathlib import Path
import shutil
import tempfile
import unittest

from local_llm_benchmark.coding import load_coding_case, verify_coding_workspace
from tests.test_repository_cases import RepositoryValidation, ROOT, copies


REVIEW, AGENDA, RELEASE = (
    Path("tasks/coding/dev") / name / "case.json"
    for name in ("review-merge", "agenda-recovery", "evidence-release")
)

FAULTS = [
    (REVIEW, "review/positions.py", "length(value) -", "len(value) -"),
    (REVIEW, "review/positions.py", "offset(start, True)", "offset(start, False)"),
    (REVIEW, "review/merge.py", "if a != b or value:", "if a != b:"),
    (REVIEW, "review/merge.py", "for key, a, b in marks:", "for key, a, b in []:"),
    (AGENDA, "agenda/expand.py", "revision >= prior[0]", "revision > prior[0]"),
    (AGENDA, "agenda/expand.py", "utc < end and start < finish", "start <= utc < end"),
    (AGENDA, "agenda/clock.py", "candidates[-1] if fold else candidates[0]", "candidates[0]"),
    (AGENDA, "agenda/expand.py", "if utc is None:\n                continue", "if utc is None:\n                break"),
    (RELEASE, "dossier/catalog.py", "revision >= latest[key][0]", "revision > latest[key][0]"),
    (RELEASE, "dossier/catalog.py", "key=lambda v: (depth[v], v)", "key=lambda v: v"),
    (RELEASE, "dossier/export.py", "[numbers[c] for c in proof[key][1]]",
     "list(dict.fromkeys(numbers[c] for c in proof[key][1]))"),
    (RELEASE, "dossier/catalog.py", "while key in aliases", "if key in aliases"),
]


class RepositoryChallenges(RepositoryValidation, unittest.TestCase):
    index = ROOT / "tasks/coding/track-b/repository-cases-v0.2.json"
    cases = REVIEW, AGENDA, RELEASE

    def test_hidden_tests_distinguish_publicly_green_faults(self):
        for case, module, old, new in FAULTS:
            with self.subTest(case=case, fault=old), tempfile.TemporaryDirectory() as work:
                workspace, ref = copies(case, work)
                shutil.copytree(ref, workspace, dirs_exist_ok=True)
                path = workspace / "src" / module
                source = path.read_text()
                self.assertEqual(source.count(old), 1)
                path.write_text(source.replace(old, new))
                result = verify_coding_workspace(ROOT, case, workspace)
                self.assert_layers(result, load_coding_case(ROOT, case)["card"], True, False)
                self.assertEqual(result["failure_code"], "hidden_tests_failed")
                self.assertIn("FAIL:", result["tests"]["hidden"]["stderr"])
