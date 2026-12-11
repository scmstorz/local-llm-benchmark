"""Keep a strict probe failure visible and never repeat an already started one."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import comprehensive_run as run
from local_llm_benchmark import comprehensive_qualification_remaining as remaining


class TechnicalAdmissionTests(unittest.TestCase):
    def test_transport_success_cannot_silently_replace_a_failed_strict_probe(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            evidence = root / "evidence"
            evidence.mkdir()
            (evidence / "execution-frozen.json").write_text(json.dumps({"artifacts_sha256": {}}))
            trials = [{"qualified": True, "backend_empty": True, "watchdog_passed": True} for _ in range(15)]
            trials[13].update(qualified=False, transport_and_tools=True)
            (evidence / "progress.json").write_text(json.dumps({"status": "complete", "trials": trials}))
            output = root / "results/agentic-studies/comprehensive-comparison-v0.1/large"
            with patch.object(run, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "fifteen bounded"):
                    run.prepare(output, root / "program", evidence)
            self.assertFalse(output.exists())
            self.assertFalse(json.loads((evidence / "progress.json").read_text())["trials"][13]["qualified"])

    def test_remaining_probe_refuses_an_existing_original_trial_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            prior = root / "prior"
            (prior / "trials/m02").mkdir(parents=True)
            (prior / "execution-frozen.json").write_text(json.dumps({"plan_sha256": "fixture", "artifacts_sha256": {}}))
            (prior / "progress.json").write_text(json.dumps({"status": "stopped", "trials": [{}]}))
            output = root / "results/agentic-studies/comprehensive-comparison-v0.1/remaining"
            with patch.object(remaining.q, "ROOT", root), patch.object(remaining.previous, "verify", return_value={}):
                with self.assertRaisesRegex(ValueError, "genuinely unstarted"):
                    remaining.prepare(output, prior)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
