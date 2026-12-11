"""A pre-generation path failure must not repeat accepted model probes."""
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import comprehensive_qualification_paths as paths


class QualificationPathTests(unittest.TestCase):
    def test_cli_resolves_relative_directory_before_sandbox_delegation(self):
        with patch.object(paths.q.base, "execute", return_value={"status": "complete"}) as execute:
            self.assertEqual(paths.main(["execute", "--directory", "relative-fixture", "--plan-sha256", "hash"]), 0)
        directory, digest = execute.call_args.args
        self.assertTrue(directory.is_absolute())
        self.assertEqual(directory, Path("relative-fixture").resolve())
        self.assertEqual(digest, "hash")

    def fixture(self, root, requests=0):
        prior = root / "prior"
        prior.mkdir()
        (prior / "profiles.json").write_text("{}")
        progress = {"status": "stopped", "trials": [{"qualified": True, "model_requests": 1 if i < 3 else 2} for i in range(6)] + [
            {"qualified": False, "model_requests": requests, "wire_requests": requests,
             "error": {"type": "RunnerError", "message": "Seatbelt paths must be absolute single-line paths: fixture"}}]}
        (prior / "progress.json").write_text(json.dumps(progress))
        (prior / "execution-frozen.json").write_text(json.dumps({"plan_sha256": "fixture", "artifacts_sha256": {}}))
        kinds = ["parity", "mini_json", "pi", "mirror", "vibe"]
        old = {"trials": [{"trial_id": f"t{i+1:02d}", "model": paths.q.NEW_MODELS[i%3], "kind": kinds[i//3], "nonce": "old"} for i in range(15)],
               "source_sha256": {}, "maximum_model_requests": 45}
        return prior, old

    def test_only_nine_remaining_cli_conditions_and_no_profile_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            prior, old = self.fixture(root)
            frozen_progress = (prior / "progress.json").read_bytes()
            with ExitStack() as stack:
                stack.enter_context(patch.object(paths.q, "ROOT", root))
                stack.enter_context(patch.object(paths.q, "verify", return_value=old))
                stack.enter_context(patch.object(paths.q.base, "sha", return_value="hash"))
                output = root / "results/agentic-studies/comprehensive-comparison-v0.1/next"
                result = paths.prepare(output, prior)
            new = json.loads((output / "plan.json").read_text())
            self.assertEqual(result["maximum_combined_generations"], 45)
            self.assertEqual(result["previous_generations"], 9)
            self.assertEqual({t["kind"] for t in new["trials"]}, {"pi", "mirror", "vibe"})
            self.assertEqual(len(new["trials"]), 9)
            self.assertEqual((prior / "progress.json").read_bytes(), frozen_progress)
            self.assertEqual(old["maximum_model_requests"], 45)
            self.assertEqual(old["trials"][6]["trial_id"], "t07")

    def test_observed_generation_cannot_be_silently_called_a_path_only_retry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            prior, old = self.fixture(root, requests=1)
            with patch.object(paths.q, "ROOT", root), patch.object(paths.q, "verify", return_value=old):
                with self.assertRaisesRegex(ValueError, "pre-generation"):
                    paths.prepare(root / "results/agentic-studies/comprehensive-comparison-v0.1/next", prior)


if __name__ == "__main__":
    unittest.main()
