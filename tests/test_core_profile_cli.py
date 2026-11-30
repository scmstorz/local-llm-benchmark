"""Opt-in real installed CLIs and Seatbelt, with synthetic model responses only."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
import urllib.request

from local_llm_benchmark.core_profile import ProfileSession, activate
from local_llm_benchmark.core_profile_gateway import CoreProfileGateway
from local_llm_benchmark.runner import load_json
from tests.test_core_profile import ROOT, CASE, FixtureBackend, admission, binding


@unittest.skipUnless(os.environ.get("CORE_PROFILE_CLI_QUALIFICATION") == "1",
                     "Opt in to installed CLI and macOS containment qualification; no model calls")
class CoreProfileCLITests(unittest.TestCase):
    def test_three_profiles_through_real_pi_mirror_vibe_with_native_read(self):
        from local_llm_benchmark.pi_v03_adapter import (
            PiV03PrepareConfig, prepare_pi_v03_agent_run, execute_pi_v03_agent_run,
        )
        from local_llm_benchmark.macos_sandbox_v03 import validate_pi_v03_seatbelt
        from local_llm_benchmark.external_cli import prepare, execute
        from local_llm_benchmark.external_cli_sandbox import check_sandbox

        observations = []
        for index in range(3):
            for harness in os.environ.get("CORE_PROFILE_TEST_HARNESSES", "pi,mirror,vibe").split(","):
                with self.subTest(profile=index, harness=harness), tempfile.TemporaryDirectory(dir=ROOT/"results") as temporary:
                    b = binding(index)
                    tool = "read_file" if harness == "vibe" else "read"
                    argument = "path" if harness == "pi" else "file_path"
                    messages = [{"content": "", "thinking": "Fixture tool reasoning", "tool_calls": [
                        {"id": "qualification-read", "type": "function", "function": {
                            "name": tool, "arguments": {argument: "src/paged_sync/sync.py"}}}]},
                                {"content": "Offline transport qualification finished."}]
                    backend = FixtureBackend(b, messages)
                    with CoreProfileGateway(b, directory=Path(temporary)/"wire", backend=backend,
                                            admission=admission(b), deadline=time.monotonic()+60) as gateway:
                        with activate(ProfileSession(b, origin=gateway.origin, deadline=gateway.deadline)):
                            if harness == "pi":
                                run = Path(prepare_pi_v03_agent_run(ROOT, PiV03PrepareConfig(
                                    model=b.profile["model"], case_path=CASE, results_dir=Path(temporary)))["run_dir"])
                                accepted = validate_pi_v03_seatbelt(run)
                                self.assertTrue(accepted["passed"], accepted)
                                outcome = execute_pi_v03_agent_run(ROOT, run)
                            else:
                                # The native CLI talks to its normal inner journal;
                                # that journal's offline responder crosses the outer
                                # core gateway. No live authorization is fabricated.
                                run = Path(prepare(ROOT, harness=harness, model=b.profile["model"],
                                                   case_path=CASE, results_dir=Path(temporary), condition="v0.3")["run_dir"])
                                accepted = check_sandbox(run)
                                self.assertTrue(accepted["passed"], accepted)

                                def responder(payload, _sequence):
                                    request = urllib.request.Request(gateway.origin+"/v1/chat/completions",
                                        json.dumps({**payload, "stream": False}).encode(), {"Content-Type": "application/json"})
                                    with urllib.request.urlopen(request, timeout=10) as response:
                                        result = json.load(response)
                                    return {"message": result["choices"][0]["message"], "usage": result["usage"]}
                                outcome = execute(ROOT, run, responder=responder, offline_timeout=30)
                    self.assertTrue(outcome["runtime_success"], outcome)
                    self.assertEqual(len(backend.requests), 2, {"journal": gateway.requests,
                        "client_request": load_json(Path(temporary)/"wire/request-0001.json")})
                    self.assertIn("def collect_records(", json.dumps(backend.requests[1]["messages"]))
                    for request in backend.requests:
                        self.assertEqual(request["think"], b.profile["think"])
                        self.assertEqual(request["options"]["num_ctx"], 131072)
                        self.assertGreater(request["options"]["num_predict"], 32768)
                    self.assertEqual(load_json(run/"run.json")["condition_overlay"]["profile_binding_sha256"], b.sha256)
                    observations.append({"model": b.profile["model"], "harness": harness,
                        "profile_binding_sha256": b.sha256, "think": b.profile["think"],
                        "num_ctx": 131072, "synthetic_backend_requests": len(backend.requests),
                        "native_read_and_continuation_passed": True,
                        "native_history_reasoning_supplied": [entry["profile_audit"]["history"].get(
                            "reasoning_characters_supplied", 0) for entry in gateway.requests],
                        "os_sandbox_acceptance_passed": accepted["passed"]})
        report = os.environ.get("CORE_PROFILE_QUALIFICATION_REPORT")
        if report:
            with Path(report).open("x") as output:
                json.dump({"schema_version": "core-profile-offline-cli-qualification-v1",
                           "live_model_generations": 0, "performance_evidence": False,
                           "observations": observations}, output, indent=2)
                output.write("\n")


if __name__ == "__main__":
    unittest.main()
