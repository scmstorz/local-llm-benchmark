"""No model calls: captured identities, deterministic backend, real loopback I/O."""
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

from local_llm_benchmark.core_profile import (
    REGISTRY, ProfileBinding, ProfileSession, activate, active, external_protocol_overlay,
    network_destination, protocol_overlay, route_host,
)
from local_llm_benchmark.core_profile_gateway import CoreProfileGateway
from local_llm_benchmark.core_model_profiles import condition, validate_deployment
from local_llm_benchmark.ollama import OllamaClient
from local_llm_benchmark.runner import load_json
from local_llm_benchmark.workflow_context import ContextAdmission

ROOT = Path(__file__).resolve().parents[1]
PROFILES = json.loads(REGISTRY.read_text())["profiles"]
CASE = Path("tasks/coding/dev/pagination-cycle-guard/case-whole-file-v1.2.json")


def binding(profile=0):
    return ProfileBinding(condition(PROFILES[profile]["profile_id"], num_ctx=131072,
                                    num_predict=131071, seed=42, registry_path=REGISTRY))


class FixtureBackend:
    """Synthetic responses are deliberately NOT performance evidence."""
    def __init__(self, bound, messages=None, *, prompt_tokens=10):
        self.bound, self.requests, self.messages = bound, [], messages
        self.prompt_tokens = prompt_tokens

    def version(self):
        return {"version": self.bound.profile["ollama_version"]}

    def list_models(self):
        p = self.bound.profile
        return {"models": [{"name": p["model"], "digest": p["model_digest"], "size": 1}]}

    def show_model(self, model):
        p = self.bound.profile
        assert model == p["model"]
        return {"capabilities": ["completion", "thinking", "tools"],
                "thinking": {"values": [False, p["think"]]}, "renderer": p["renderer"],
                "parser": p["parser"], "model_info": {"test.context_length": p["maximum_context_tokens"]}}

    def stream_chat(self, request):
        self.requests.append(copy.deepcopy(request))
        message = (self.messages[len(self.requests)-1] if self.messages else
                   {"content": "Fixture answer", "thinking": "Fixture reasoning"})
        yield {"model": request["model"], "message": {"role": "assistant", **message}, "done": False}
        yield {"model": request["model"], "message": {"role": "assistant", "content": ""},
               "done": True, "done_reason": "stop", "prompt_eval_count": self.prompt_tokens,
               "eval_count": 5}


def admission(bound):
    return ContextAdmission(lambda r: {"model": r["model"], "_debug_info": {"rendered_template": "fixture"}},
                            lambda _: 10, context_tokens=bound.condition["limits"]["num_ctx"])


def post(gateway, path, payload):
    request = urllib.request.Request(gateway.origin+path, json.dumps(payload).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=5) as response:
        return response.read()


class CoreProfileTests(unittest.TestCase):
    def test_three_artifacts_have_explicit_distinct_thinking_and_metadata_guards(self):
        self.assertEqual([p["think"] for p in PROFILES], [True, "max", "medium"])
        for index in range(3):
            b = binding(index)
            backend = FixtureBackend(b)
            proof = dict(tag=backend.list_models()["models"][0], runtime=backend.version(),
                         show=backend.show_model(b.profile["model"]))
            validate_deployment(b.condition, **proof, registry_path=REGISTRY)
            for key in ("renderer", "parser"):
                changed = copy.deepcopy(proof)
                changed["show"][key] += "-changed"
                with self.assertRaisesRegex(ValueError, "identity drift"):
                    validate_deployment(b.condition, **changed, registry_path=REGISTRY)

    def test_legacy_behavior_and_scope_restoration(self):
        self.assertIsNone(active())
        p = {"inference_defaults": {"think": False}, "normal_capability_limits": {}}
        self.assertIs(protocol_overlay(p), p)
        self.assertEqual(network_destination(), "localhost:11434")
        self.assertEqual(route_host("http://localhost:11434"), "http://localhost:11434")
        with self.assertRaises(RuntimeError):
            with activate(ProfileSession(binding(), origin="http://127.0.0.1:18789", deadline=time.monotonic()+30)):
                self.assertEqual(route_host("http://127.0.0.1:11434"), "http://127.0.0.1:18789")
                with self.assertRaises(ValueError):
                    route_host("http://example.com")
                raise RuntimeError("scope")
        self.assertIsNone(active())

    def test_controller_cap_policy_is_explicit_and_native_format_history_survive(self):
        for index in range(3):
            b = binding(index)
            original = {"model": b.profile["model"], "messages": [{"role": "user", "content": "task"}],
                        "max_tokens": 1600, "reasoning_effort": "none", "temperature": 0, "seed": 42}
            effective, audit = b.prepare(original, api="openai")
            self.assertEqual(effective["think"], b.profile["think"])
            self.assertEqual(effective["options"]["num_predict"], 131071)
            self.assertEqual(audit["original_controls"]["max_tokens"], 1600)
            self.assertEqual(original["temperature"], 0)
            native = {"model": b.profile["model"], "messages": [
                {"role": "assistant", "content": "action", "thinking": "kept reasoning"}],
                "format": {"type": "object"}, "think": False, "options": {"num_predict": 1600}}
            result, _ = b.prepare(native, api="native")
            self.assertEqual(result["messages"], native["messages"])
            self.assertEqual(result["format"], native["format"])
            self.assertFalse(result["truncate"])
            self.assertFalse(result["shift"])

    def test_model_and_unknown_parameter_fail_closed(self):
        b = binding()
        for api, payload in [("native", {"options": {"mystery": 1}}),
                             ("openai", {"mystery": 1}), ("native", {"images": ["x"]})]:
            with self.assertRaises(ValueError):
                b.prepare({"model": b.profile["model"], "messages": [], **payload}, api=api)
        with self.assertRaises(ValueError):
            b.prepare({"model": "other", "messages": []}, api="native")

    def test_all_core_kernel_families_receive_the_overlay_without_editing_sources(self):
        import importlib
        from local_llm_benchmark.core_profile_adapters import LOADERS
        from local_llm_benchmark import runner
        baseline_writer = runner.write_json
        for index in range(3):
            b = binding(index)
            with activate(ProfileSession(b, origin="http://127.0.0.1:18789", deadline=time.monotonic()+30)):
                for name, loader in LOADERS.items():
                    result = getattr(importlib.import_module("local_llm_benchmark."+name), loader)(ROOT)
                    inference = result["protocol"]["inference_defaults"]
                    self.assertEqual(inference["think"], b.profile["think"], name)
                    self.assertEqual(inference["num_ctx"], 131072, name)
                    self.assertEqual(result["protocol"]["normal_capability_limits"]["maximum_active_wall_time_seconds"], 3600)
                from local_llm_benchmark import multi_format_canonical
                c = multi_format_canonical.load_canonical_condition(ROOT)["condition"]
                self.assertEqual(c["inference_defaults"]["think"], b.profile["think"])
            self.assertIs(runner.write_json, baseline_writer)

    def test_pi_nonstrict_schema_is_translated_but_strict_promise_is_rejected(self):
        b = binding()
        payload = {"model": b.profile["model"], "messages": [], "tools": [{"type": "function",
                   "function": {"name": "read", "parameters": {"type": "object"}, "strict": False}}]}
        request, _ = b.prepare(payload, api="openai")
        self.assertNotIn("strict", request["tools"][0]["function"])
        self.assertIs(payload["tools"][0]["function"]["strict"], False)
        payload["tools"][0]["function"]["strict"] = True
        with self.assertRaises(ValueError):
            b.prepare(payload, api="openai")

    def test_boolean_number_mutation_cannot_change_the_profile(self):
        b = binding()
        b.profile["think"] = 1
        with self.assertRaisesRegex(ValueError, "profile drift"):
            b.prepare({"model": b.profile["model"], "messages": []}, api="native")

    def test_controller_resource_operations_are_separate_and_cannot_unload_another_model(self):
        from local_llm_benchmark import ollama
        original = ollama.OllamaClient
        calls = []
        def response(client, method, path, payload=None):
            calls.append((client.host, path, payload))
            return {"models": []}
        with patch.object(original, "_request_json", response):
            with activate(ProfileSession(binding(), origin="http://127.0.0.1:18789", deadline=time.monotonic()+30)):
                client = ollama.OllamaClient("http://127.0.0.1:11434")
                self.assertEqual(client.host, "http://127.0.0.1:18789/")
                client.list_running_models()
                client.unload_model(PROFILES[0]["model"])
                with self.assertRaises(ValueError):
                    client.unload_model("another-consumer")
                with self.assertRaises(ValueError):
                    client.preload_model(PROFILES[0]["model"], "5m")
        self.assertEqual([row[0] for row in calls], ["http://127.0.0.1:11434/"]*2)
        self.assertEqual([row[1] for row in calls], ["/api/ps", "/api/generate"])


class CoreProfileGatewayTests(unittest.TestCase):
    def test_native_and_openai_tool_history_and_compaction_keep_each_profile(self):
        for index in range(3):
            with self.subTest(profile=index), tempfile.TemporaryDirectory() as temporary:
                b = binding(index)
                backend = FixtureBackend(b)
                with CoreProfileGateway(b, directory=Path(temporary)/"wire", backend=backend,
                                        admission=admission(b), deadline=time.monotonic()+30) as g:
                    initial = {"model": b.profile["model"], "messages": [{"role": "user", "content": "task"}],
                               "stream": True, "think": False, "options": {"num_predict": 1600}}
                    raw = post(g, "/api/chat", initial)
                    self.assertIn(b'"thinking": "Fixture reasoning"', raw)
                    call = {"id": "call-1", "type": "function", "function": {"name": "read", "arguments": "{}"}}
                    messages = [{"role": "user", "content": "task"}, {"role": "assistant", "content": "",
                                "reasoning_content": "retain tool reasoning", "tool_calls": [call]},
                                {"role": "tool", "tool_call_id": "call-1", "content": "source"}]
                    raw = post(g, "/v1/chat/completions", {"model": b.profile["model"], "messages": messages,
                                                          "max_tokens": 1600, "reasoning_effort": "none"})
                    self.assertEqual(json.loads(raw)["choices"][0]["message"]["reasoning_content"], "Fixture reasoning")
                    self.assertEqual(backend.requests[-1]["messages"][1]["thinking"], "retain tool reasoning")
                    self.assertEqual(backend.requests[-1]["messages"][2]["tool_call_id"], "call-1")
                    post(g, "/v1/chat/completions", {"model": b.profile["model"], "messages": [
                        {"role": "user", "content": "Summarize this history for compaction."}], "stream": True})
                self.assertEqual(len(g.requests), 3)
                for request, entry in zip(backend.requests, g.requests):
                    self.assertEqual(entry["status"], "complete")
                    self.assertEqual(request["think"], b.profile["think"])
                    self.assertEqual(request["options"]["num_predict"], 131062)
                    self.assertEqual(request["options"]["num_ctx"], 131072)
                    self.assertEqual(request["options"]["temperature"], 1.0)

    def test_parity_failure_does_not_publish_successful_completion(self):
        with tempfile.TemporaryDirectory() as temporary:
            b = binding()
            with CoreProfileGateway(b, directory=Path(temporary)/"wire", backend=FixtureBackend(b, prompt_tokens=11),
                                    admission=admission(b), deadline=time.monotonic()+30) as g:
                raw = post(g, "/api/chat", {"model": b.profile["model"], "messages": [], "stream": True})
            self.assertNotIn(b'"done": true', raw)
            self.assertEqual(g.requests[0]["status"], "failed")

    def test_wrong_model_and_unload_never_generate(self):
        with tempfile.TemporaryDirectory() as temporary:
            b = binding()
            backend = FixtureBackend(b)
            with CoreProfileGateway(b, directory=Path(temporary)/"wire", backend=backend,
                                    admission=admission(b), deadline=time.monotonic()+30) as g:
                for path, model in [("/api/chat", "other"), ("/api/generate", b.profile["model"])]:
                    with self.assertRaises(urllib.error.HTTPError) as caught:
                        post(g, path, {"model": model, "messages": []})
                    caught.exception.close()
            self.assertEqual(backend.requests, [])

    def test_real_mini_adapter_performs_read_and_next_turn_with_each_profile(self):
        from local_llm_benchmark.mini_v03_adapter import (
            MiniV03StartConfig, start_mini_v03_run, call_mini_v03_model, step_mini_v03_action,
        )
        for index in range(3):
            with self.subTest(profile=index), tempfile.TemporaryDirectory(dir=ROOT/"results") as temporary:
                b = binding(index)
                messages = [{"content": json.dumps({"action": "read_file", "path": "src/paged_sync/sync.py"})},
                            {"content": json.dumps({"action": "finish", "summary": "fixture done"})}]
                backend = FixtureBackend(b, messages)
                with CoreProfileGateway(b, directory=Path(temporary)/"wire", backend=backend,
                                        admission=admission(b), deadline=time.monotonic()+30) as g:
                    with activate(ProfileSession(b, origin=g.origin, deadline=g.deadline)):
                        run = Path(start_mini_v03_run(ROOT, MiniV03StartConfig(
                            model=b.profile["model"], case_path=CASE, results_dir=Path(temporary)))["run_dir"])
                        call_mini_v03_model(ROOT, run)
                        action = step_mini_v03_action(ROOT, run)
                        self.assertEqual(action["action_status"], "complete")
                        call_mini_v03_model(ROOT, run)
                        record = load_json(run/"run.json")
                        self.assertEqual(record["condition_overlay"]["profile_binding_sha256"], b.sha256)
                        self.assertEqual(record["limits"]["maximum_active_wall_time_seconds"], 3600)
                self.assertEqual(len(backend.requests), 2)
                self.assertGreater(len(backend.requests[1]["messages"]), len(backend.requests[0]["messages"]))
                for request in backend.requests:
                    self.assertEqual(request["think"], b.profile["think"])
                self.assertIn("def collect_records(", json.dumps(backend.requests[1]["messages"]))


if __name__ == "__main__":
    unittest.main()
