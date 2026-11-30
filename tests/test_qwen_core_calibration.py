import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import qwen_core_calibration as calibration
from local_llm_benchmark.core_model_profiles import condition
from local_llm_benchmark.core_profile import REGISTRY, ProfileBinding
from tests.test_core_profile import FixtureBackend


class QwenCalibrationTests(unittest.TestCase):
    def preparation(self, directory):
        p = next(p for p in json.loads(REGISTRY.read_text())["profiles"] if p["model"] == calibration.MODEL)
        b = ProfileBinding(condition(p["profile_id"], num_ctx=131072, num_predict=131071,
                                     seed=42, registry_path=REGISTRY))
        backend = FixtureBackend(b)
        show = backend.show_model(calibration.MODEL)
        show["thinking"]["values"].append("xhigh")
        metadata = {"version": backend.version(), "models": backend.list_models(), "show": show}
        (directory/"metadata-before.json").write_text(json.dumps(metadata))
        for name in ("manifest", "tokenizer"):
            (directory/name).write_text("fixture")
        (directory/"runtime").mkdir()
        (directory/"tokenizer-binding.json").write_text(json.dumps({
            "model_manifest_path": str(directory/"manifest"), "tokenizer_path": str(directory/"tokenizer"),
            "tokenizer_sha256": calibration.sha(directory/"tokenizer"),
            "tokenizer_runtime": str(directory/"runtime")}))
        return calibration.prepare(directory, {"blocking_process_rules": [], "empty_state_observation_seconds": 30})

    def test_plan_has_six_task_attempts_two_separate_probes_and_no_implicit_profile_choice(self):
        base = calibration.ROOT/"results/agentic-dry-runs"
        with tempfile.TemporaryDirectory(dir=base) as temporary:
            directory = Path(temporary)
            result = self.preparation(directory)
            plan = calibration.verify(directory, result["plan_sha256"])
            self.assertEqual(len(plan["trials"]), 8)
            self.assertEqual(sum(t["maximum_model_requests"] for t in plan["trials"]), 38)
            self.assertIsNone(plan["aggregate_token_cap"])
            self.assertEqual([(t["kind"], t["think"]) for t in plan["trials"]], calibration.ORDER)
            for trial in plan["trials"]:
                self.assertEqual(trial["condition"]["limits"]["num_ctx"], 131072)
                expected = 1 if trial["kind"] == "qualification" else 131071
                self.assertEqual(trial["condition"]["limits"]["num_predict"], expected)
            (directory/"tokenizer").write_text("drift")
            with self.assertRaisesRegex(ValueError, "dependency changed"):
                calibration.verify(directory, result["plan_sha256"])

    @unittest.skipUnless(sys.platform == "darwin", "macOS verifier containment")
    def test_node_verifier_passes_reference_and_denies_outside_read_and_network(self):
        from local_llm_benchmark import coding
        from tests.test_coding import REFERENCE_ASYNC_CACHE_RESPONSE
        with tempfile.TemporaryDirectory(dir=calibration.ROOT/"results/agentic-dry-runs") as temporary:
            directory = Path(temporary)
            with calibration.coding_containment(directory, str(Path(shutil.which("node")).resolve())):
                result = coding.verify_candidate_artifact(calibration.ROOT, Path(calibration.CASES["coding"]),
                                                          REFERENCE_ASYNC_CACHE_RESPONSE)
            self.assertTrue(result["verified_success"], result)
            workspace = directory/"workspace"
            workspace.mkdir()
            secret = directory/"private-sentinel.txt"
            secret.write_text("must not be read")
            # A new containment directory avoids overwriting its bound hidden file.
            probes = directory/"probes"
            probes.mkdir()
            code = ("const fs=require('fs'); let denied=false; try {fs.readFileSync("+json.dumps(str(secret))+
                    ");} catch(e) {denied=true;} if(!denied) process.exit(1);"
                    "const s=require('net').connect(11434,'127.0.0.1');"
                    "s.on('connect',()=>process.exit(2));s.on('error',()=>process.exit(0));")
            with calibration.coding_containment(probes, str(Path(shutil.which("node")).resolve())):
                checked = coding._run_process([shutil.which("node"), "-e", code], cwd=workspace, timeout_seconds=5)
            self.assertTrue(checked["passed"], checked)

    def test_worker_replays_qualification_knowledge_and_tools_without_ollama(self):
        from local_llm_benchmark.workflow_context import ContextAdmission
        for trial_id in ("t01", "t03", "t05", "t07"):
            with self.subTest(trial=trial_id), tempfile.TemporaryDirectory(
                    dir=calibration.ROOT/"results/agentic-dry-runs") as temporary:
                directory = Path(temporary)
                prepared = self.preparation(directory)
                plan = calibration.verify(directory, prepared["plan_sha256"])
                trial = next(t for t in plan["trials"] if t["trial_id"] == trial_id)
                output = directory/"trials"/trial_id
                output.mkdir(parents=True)
                bound = ProfileBinding(trial["condition"], registry_path=directory/"profiles.json")
                if trial["kind"] == "tools":
                    case = json.loads((calibration.ROOT/trial["case_path"]).read_text())
                    report = json.loads((calibration.ROOT/case["verification"]["reference_report_path"]).read_text())
                    messages = [{"content": json.dumps({"action": "read_file", "path": "logs/orders.jsonl"})},
                                {"content": json.dumps({"action": "finish_report", "report": report})}]
                elif trial["kind"] == "coding":
                    from tests.test_coding import REFERENCE_ASYNC_CACHE_RESPONSE
                    messages = [{"content": REFERENCE_ASYNC_CACHE_RESPONSE}]
                else:
                    messages = [{"content": "Eine strukturierte deutsche Fixture-Antwort zur Vorprüfung."}]
                class Backend(FixtureBackend):
                    def render(self, request):
                        return {"model": request["model"], "_debug_info": {"rendered_template": "fixture"}}

                    def stream_chat(self, request):
                        for event in super().stream_chat(request):
                            if event.get("done"):
                                event["eval_count"] = min(5, request["options"]["num_predict"])
                            yield event
                backend = Backend(bound, messages)
                def context(render, count, *, context_tokens):
                    return ContextAdmission(lambda r: {"model": r["model"], "_debug_info": {
                        "rendered_template": "fixture"}}, lambda _: 10, context_tokens=context_tokens)
                with patch.object(calibration, "NativeBackend", return_value=backend), \
                        patch.object(calibration, "ArtifactTokenizer", return_value=lambda _: 10), \
                        patch.object(calibration, "ContextAdmission", side_effect=context), \
                        patch.dict(os.environ, {"LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC": str(time.monotonic()+30)}):
                    exit_code = calibration.worker(directory, prepared["plan_sha256"], trial_id)
                result = json.loads((output/"result.json").read_text())
                self.assertEqual(exit_code, 0, result)
                self.assertEqual(result["status"], "complete")
                self.assertEqual(len(backend.requests), 2 if trial["kind"] == "tools" else 1)


if __name__ == "__main__":
    unittest.main()
