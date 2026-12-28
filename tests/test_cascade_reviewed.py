"""Recheck the concrete runtime along with the narrowly scoped Vibe decision."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import cascade_reviewed_suite as study
from tests import test_cascade as fixtures
from tests.test_cascade_probe_review import DIRECTORY


class ReviewTests(unittest.TestCase):
    @unittest.skipUnless(study.DECISION.is_file(), "Local decision required")
    def test_scoped_decision(self):
        result, _ = study.technical_admission(DIRECTORY, study.PROBE_DIGEST)
        self.assertEqual(result["strict_passes"], 4)
        self.assertEqual(result["decision_sha256"], study.sha(study.DECISION))
        original = study.read(study.DECISION)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "decision.json"
            study.once(path, dict(original, response_repair=True))
            with patch.object(study, "DECISION", path):
                with self.assertRaisesRegex(ValueError, "Explicit decision"):
                    study.technical_admission(DIRECTORY, study.PROBE_DIGEST)

    @unittest.skipUnless(os.environ.get("CASCADE_REVIEWED_REPORT") and
                         os.environ.get("CASCADE_OFFLINE_REGISTRY"), "Installed CLI fixtures required")
    def test_fifteen_lifecycles(self):
        self.assertEqual(Path(os.environ["CASCADE_OFFLINE_REGISTRY"]), DIRECTORY / "profiles.json")
        env = {"CASCADE_OFFLINE_REPORT":os.environ["CASCADE_REVIEWED_REPORT"]}
        with patch.object(fixtures, "suite", study), patch.dict(os.environ, env):
            fixtures.CascadeTests("test_worker_lifecycles").test_worker_lifecycles()
