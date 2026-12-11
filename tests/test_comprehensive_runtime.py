"""Six-model history, source separation and new-controller safety; no inference."""
import copy
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import Mock, patch

from local_llm_benchmark import comprehensive_run as controller
from local_llm_benchmark.comprehensive_comparison import ROOT, MODELS, registry
from local_llm_benchmark.comprehensive_runtime import SixProfileBinding, gguf_metadata_prefix, practical_lifecycle
from local_llm_benchmark.comprehensive_qualification import configured
from local_llm_benchmark.core_model_profiles import condition
from local_llm_benchmark.core_profile import ProfileBinding
from local_llm_benchmark.practical_calibration import materials


class SixProfileRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.profiles = registry(ROOT, {"shows": {m: {} for m in MODELS}})
        self.path = self.root / "profiles.json"
        self.path.write_text(json.dumps(self.profiles))

    def binding(self, model):
        p = next(p for p in self.profiles["profiles"] if p["model"] == model)
        value = condition(p["profile_id"], num_ctx=131072, num_predict=131071, seed=42, registry_path=self.path)
        return SixProfileBinding(value, registry_path=self.path)

    def test_current_three_preserve_exact_legacy_native_and_openai_requests(self):
        for model in (MODELS[0], MODELS[2], MODELS[3]):
            binding = self.binding(model)
            legacy = ProfileBinding(binding.condition, registry_path=self.path)
            for api in ("native", "openai"):
                payload = {"model": model, "messages": [{"role": "user", "content": "fixture"}], "stream": True}
                self.assertEqual(binding.prepare(payload, api=api), legacy.prepare(payload, api=api))

    def test_gemma_drops_old_reasoning_retains_current_tool_reasoning(self):
        binding = self.binding(MODELS[1])
        messages = [{"role": "assistant", "content": "old", "thinking": "old-thought"},
                    {"role": "user", "content": "current"},
                    {"role": "assistant", "content": "", "thinking": "tool-thought", "tool_calls": [{"function": {"name": "read", "arguments": {}}}]},
                    {"role": "tool", "content": "nonce", "tool_name": "read"},
                    {"role": "assistant", "content": "answer", "thinking": "final-thought"}]
        payload = {"model": MODELS[1], "messages": messages}
        before = copy.deepcopy(payload)
        request, audit = binding.prepare(payload, api="native")
        self.assertEqual(payload, before)
        self.assertNotIn("thinking", request["messages"][0])
        self.assertEqual(request["messages"][2]["thinking"], "tool-thought")
        self.assertNotIn("thinking", request["messages"][4])
        self.assertEqual(request["messages"][3], messages[3])
        self.assertEqual(audit["history"]["reasoning_characters_preserved"], len("tool-thought"))
        self.assertTrue(request["think"])
        self.assertEqual(request["options"]["num_ctx"], 131072)

    def test_ornith_native_replay_uses_exact_installed_template_encoding(self):
        binding = self.binding(MODELS[5])
        payload = {"model": MODELS[5], "messages": [{"role": "assistant", "content": "answer", "thinking": "reason"}]}
        request, audit = binding.prepare(payload, api="native")
        self.assertEqual(request["messages"][0]["content"], "<think>\nreason\n</think>\n\nanswer")
        self.assertNotIn("thinking", request["messages"][0])
        self.assertEqual(audit["history"]["reasoning_characters_preserved"], 6)
        payload["messages"][0]["content"] = "<think>already</think>"
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            binding.prepare(payload, api="native")

    def test_six_profile_controls_cannot_drift_or_route_to_another_model(self):
        binding = self.binding(MODELS[1])
        with self.assertRaises(ValueError):
            binding.prepare({"model": MODELS[5], "messages": []}, api="native")
        binding.condition["candidate"]["think"] = False
        with self.assertRaises(ValueError):
            binding.prepare({"model": MODELS[1], "messages": []}, api="native")

    def test_missing_reasoning_is_never_fabricated(self):
        for model in (MODELS[1], MODELS[5]):
            binding = self.binding(model)
            request, audit = binding.prepare({"model": model, "messages": [{"role": "assistant", "content": "plain"}]}, api="native")
            self.assertEqual(request["messages"][0], {"role": "assistant", "content": "plain"})
            self.assertEqual(audit["history"]["reasoning_characters_supplied"], 0)

    def test_practical_adapter_delivers_only_existing_visible_sources_once(self):
        path = "tasks/calibration/practical-profiles-v0.1/document-decision/calibration-case.json"
        binding = self.binding(MODELS[1])
        client = Mock()
        client.stream_chat.return_value = iter([{"message": {"content": "A German answer", "thinking": "reason"}},
                                               {"done": True, "done_reason": "stop", "message": {}}])
        result = practical_lifecycle(ROOT, {"case_path": path, "condition": binding.condition}, self.root / "practical", client)
        client.stream_chat.assert_called_once()
        request = client.stream_chat.call_args.args[0]
        data = materials(ROOT, path)
        self.assertEqual(request["messages"], data["messages"])
        self.assertNotIn("reference", request)
        self.assertEqual((self.root / "practical/answer.md").read_text(), "A German answer")
        self.assertIsNone(result["deterministic_verified_success"])
        self.assertTrue(result["semantic_review_required"])
        with self.assertRaises(FileExistsError):
            practical_lifecycle(ROOT, {"case_path": path, "condition": binding.condition}, self.root / "practical", client)
        self.assertEqual(client.stream_chat.call_count, 1)

    def test_practical_truncated_native_response_is_not_regular_completion(self):
        binding = self.binding(MODELS[1])
        client = Mock()
        client.stream_chat.return_value = iter([{"message": {"content": "partial"}}])
        with self.assertRaisesRegex(ValueError, "unique final"):
            practical_lifecycle(ROOT, {"case_path": "tasks/calibration/practical-profiles-v0.1/library-article/calibration-case.json",
                                      "condition": binding.condition}, self.root / "partial", client)

    def test_gguf_prefix_reader_ignores_tensor_bytes_and_non_utf8_token_strings(self):
        def text(raw):
            return struct.pack("<Q", len(raw)) + raw
        metadata = text(b"general.architecture") + struct.pack("<I", 8) + text(b"llama")
        metadata += text(b"tokenizer.ggml.add_bos_token") + struct.pack("<I?", 7, True)
        metadata += text(b"tokenizer.ggml.tokens") + struct.pack("<IIQ", 9, 8, 1) + text(b"\xff")
        prefix = b"GGUF" + struct.pack("<IQQ", 3, 100, 3) + metadata
        path = self.root / "synthetic.gguf"
        path.write_bytes(prefix + b"not-read-weight-tensors")
        result = gguf_metadata_prefix(path)
        self.assertEqual(result["metadata_prefix_bytes"], len(prefix))
        self.assertEqual(result["metadata_prefix_sha256"], hashlib.sha256(prefix).hexdigest())
        self.assertTrue(result["selected"]["tokenizer.ggml.add_bos_token"])
        self.assertFalse(result["weight_tensor_bytes_rehashed"])
        path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 1) + struct.pack("<Q", 129*1024*1024))
        with self.assertRaisesRegex(ValueError, "bounded"):
            gguf_metadata_prefix(path)

    def test_probe_composition_restores_all_legacy_functions_on_failure(self):
        from local_llm_benchmark import core_live_qualification as base
        original = base.MODULE, base.verify, base.ProfileBinding, base.Backend, base.configure_cli
        with self.assertRaises(RuntimeError):
            with configured():
                self.assertIs(base.ProfileBinding, SixProfileBinding)
                raise RuntimeError("fixture")
        self.assertEqual((base.MODULE, base.verify, base.ProfileBinding, base.Backend, base.configure_cli), original)

    def test_large_execution_cannot_use_technical_authorization_or_unbound_eval(self):
        path = self.root / "authorization.json"
        path.write_text(json.dumps({"technical_integration_and_bounded_probes_authorized": True}))
        with self.assertRaisesRegex(ValueError, "exact large plan"):
            controller.authorization(path, "plan")
        with self.assertRaisesRegex(ValueError, "Exact evaluation"):
            controller.verify_evaluation(self.root, "plan", {})

    def test_controller_continues_task_failure_but_stops_shared_failure(self):
        for initial_status, expected_calls in (("task_limit", 2), ("infrastructure_failure", 1)):
            directory = self.root / initial_status
            directory.mkdir()
            cells = [{"cell_id": f"position-{i:03d}", "model": "fixture", "condition": {"candidate": {"ollama_version": "fixture", "model_digest": "digest"}}} for i in (1, 2)]
            plan = {"cells": cells, "resource_gate": {"blocking_process_rules": []}, "python": "fixture"}
            calls = []
            def bounded(argv, watchdog, **kwargs):
                watchdog.mkdir()
                calls.append(argv)
                (watchdog.parent / "result.json").write_text(json.dumps({"status": initial_status if len(calls) == 1 else "complete"}))
                self.assertEqual(kwargs["seconds"], 3600)
                return {"cleanup_finished": True, "timed_out": False, "monitor_error": None, "returncode": 2 if initial_status == "infrastructure_failure" else 0}
            client = Mock()
            client.list_running_models.return_value = {"models": []}
            with ExitStack() as stack:
                stack.enter_context(patch.object(controller, "verify", return_value=plan))
                stack.enter_context(patch.object(controller, "verify_evaluation"))
                stack.enter_context(patch.object(controller, "LocalClient", return_value=client))
                stack.enter_context(patch.object(controller.infra, "run_resource_gate", return_value={"admitted": True}))
                stack.enter_context(patch.object(controller.infra.workflow_watchdog, "run_bounded", side_effect=bounded))
                stack.enter_context(patch.object(controller.subprocess, "Popen", return_value=Mock()))
                (directory / "evaluation-protocol-frozen.json").write_text("{}")
                auth_path = directory / "owner.json"
                auth_path.write_text("{}")
                result = controller._execute(directory, "plan", auth_path, {}, plan, False)
                self.assertEqual(len(calls), expected_calls)
                self.assertEqual(result["status"], "stopped" if expected_calls == 1 else "generation_complete_pending_semantic_review")
                self.assertTrue((directory / "cells/position-001/cell-frozen.json").is_file())
                self.assertTrue((directory / "executions/epoch-001/execution-frozen.json").is_file())
                with self.assertRaisesRegex(ValueError, "Explicit continuation"):
                    controller._execute(directory, "plan", auth_path, {}, plan, False)
                self.assertEqual(len(calls), expected_calls)


if __name__ == "__main__":
    unittest.main()
