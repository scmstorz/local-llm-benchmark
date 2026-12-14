from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
import urllib.request

from local_llm_benchmark.ripple_profile import (
    RippleBinding, RippleGateway, RippleSession, condition, profile, validate_deployment,
)
from local_llm_benchmark.workflow_context import ContextAdmission


class RippleProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.registry = Path(self.tmp.name) / "profiles.json"
        self.candidate = {
            "profile_id": "ripple-technical-defaults-v1", "model": "ripple-preview:65b",
            "model_digest": "a" * 64, "ollama_version": "0.40.17",
            "reasoning_control": "model_managed_no_switch", "history_policy": "preserve_supplied",
            "renderer": "ripple", "parser": "ripple", "maximum_context_tokens": 1048576,
            "sampling": {"temperature": .8, "top_p": .9, "top_k": 40, "min_p": 0.,
                         "repeat_penalty": 1., "presence_penalty": 0.},
        }
        self.write_profile(self.candidate)
        self.value = condition(self.registry)
        self.binding = RippleBinding(self.value, registry_path=self.registry)

    def write_profile(self, p):
        self.registry.write_text(json.dumps({"schema_version": "ripple-starting-profile-v1", "profiles": [p]}))

    def payload(self):
        return {"model": self.candidate["model"], "messages": [{"role": "user", "content": "Read probe.txt."}], "stream": False}

    def metadata(self):
        return {"runtime": {"version": "0.40.17"},
                "tag": {"name": self.candidate["model"], "digest": "a" * 64},
                "show": {"renderer": "ripple", "parser": "ripple", "capabilities": ["completion", "tools", "thinking"],
                         "model_info": {"ricursive.context_length": 2097152}}}

    def test_native_client_think_is_audited_but_never_forwarded(self):
        p = self.payload()
        p.update(think=True, options={"num_ctx": 8192, "num_predict": 1600, "temperature": 0.})
        wire, audit = self.binding.prepare(p, api="native")
        self.assertNotIn("think", wire)
        self.assertEqual(wire["options"]["num_ctx"], 131072)
        self.assertEqual(wire["options"]["num_predict"], 131071)
        self.assertEqual(wire["options"]["temperature"], .8)
        self.assertTrue(audit["original_controls"]["think"])
        self.assertEqual(audit["reasoning_control"], "model_managed_no_switch")
        self.assertEqual(p["options"]["num_predict"], 1600)

    def test_pinned_runtime_is_not_interchangeable(self):
        self.write_profile({**self.candidate, "ollama_version": "0.40.22"})
        selected = condition(self.registry)
        metadata = self.metadata()
        with self.assertRaisesRegex(ValueError, "deployment"):
            validate_deployment(selected, registry=self.registry, **metadata)
        metadata["runtime"]["version"] = "0.40.22"
        result = validate_deployment(selected, registry=self.registry, **metadata)
        self.assertEqual(result["requested_context"], 131072)
        self.write_profile({**self.candidate, "ollama_version": "0.40.23"})
        with self.assertRaises(ValueError):
            condition(self.registry)

    def test_openai_effort_is_not_a_fake_backend_control(self):
        p = self.payload()
        p.update(reasoning_effort="max", max_tokens=1600, temperature=0.)
        wire, audit = self.binding.prepare(p, api="openai")
        self.assertNotIn("think", wire)
        self.assertEqual(wire["options"]["num_predict"], 131071)
        self.assertEqual(audit["original_controls"]["reasoning_effort"], "max")

    def test_openai_reasoning_and_tool_return_correlation_preserved(self):
        p = self.payload()
        p["messages"] += [
            {"role": "assistant", "content": "", "reasoning_content": "Read the file first.",
             "tool_calls": [{"id": "call-1", "type": "function", "function": {"name": "read", "arguments": '{"path":"probe.txt"}'}}]},
            {"role": "tool", "tool_call_id": "call-1", "content": "NONCE-123"},
        ]
        wire, audit = self.binding.prepare(p, api="openai")
        self.assertEqual(wire["messages"][1]["thinking"], "Read the file first.")
        self.assertEqual(wire["messages"][2]["tool_name"], "read")
        self.assertEqual(wire["messages"][2]["tool_call_id"], "call-1")
        self.assertEqual(audit["history"]["reasoning_characters_dropped"], 0)
        p["messages"].append(p["messages"][-1])
        with self.assertRaisesRegex(ValueError, "repeated"):
            self.binding.prepare(p, api="openai")

    def test_native_tool_history_uses_the_real_tool_name(self):
        p = self.payload()
        p["messages"] += [
            {"role": "assistant", "content": "", "thinking": "Read first.",
             "tool_calls": [{"function": {"name": "read_file", "arguments": {"path": "probe.txt"}, "index": 0}}]},
            {"role": "tool", "tool_name": "read_file", "content": "NONCE-123"},
        ]
        wire, _ = self.binding.prepare(p, api="native")
        self.assertEqual(wire["messages"][1]["thinking"], "Read first.")
        p["messages"][-1]["tool_name"] = "wrong"
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            self.binding.prepare(p, api="native")

    def test_strict_function_promise_is_rejected(self):
        p = self.payload()
        p["tools"] = [{"type": "function", "function": {"name": "read", "parameters": {"type": "object"}, "strict": True}}]
        with self.assertRaisesRegex(ValueError, "Strict"):
            self.binding.prepare(p, api="openai")
        p["tools"][0]["function"]["strict"] = False
        wire, _ = self.binding.prepare(p, api="openai")
        self.assertNotIn("strict", wire["tools"][0]["function"])

    def test_json_action_schema_and_text_are_preserved(self):
        p = self.payload()
        p["format"] = {"type": "object", "required": ["action"]}
        wire, _ = self.binding.prepare(p, api="native")
        self.assertEqual(wire["format"], p["format"])
        self.assertEqual(wire["messages"], p["messages"])
        self.assertIsNot(wire["format"], p["format"])

    def test_unknown_fields_images_and_unmatched_results_fail_closed(self):
        for field in ["images", "response_format", "frequency_penalty"]:
            p = self.payload(); p[field] = []
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.binding.prepare(p, api="openai")
        p = self.payload(); p["messages"] = [{"role": "tool", "tool_call_id": "none", "content": "x"}]
        with self.assertRaises(ValueError):
            self.binding.prepare(p, api="openai")

    def test_no_reasoning_switch_can_be_declared_in_profile(self):
        p = copy.deepcopy(self.candidate); p["think"] = True; self.write_profile(p)
        with self.assertRaises(ValueError):profile(self.registry)

    def test_deployment_requires_exact_model_digest_and_control_metadata(self):
        meta = self.metadata()
        proof = validate_deployment(self.value, registry=self.registry, **meta)
        self.assertEqual(proof["upstream_think_parameter"], "omitted")
        meta["tag"]["digest"] = "b" * 64
        with self.assertRaises(ValueError):validate_deployment(self.value, registry=self.registry, **meta)
        meta = self.metadata(); meta["show"]["thinking"] = {"values": [True, False]}
        with self.assertRaises(ValueError):validate_deployment(self.value, registry=self.registry, **meta)

    def test_invalid_sampler_boolean_and_profile_drift_rejected(self):
        p = copy.deepcopy(self.candidate); p["sampling"]["temperature"] = True; self.write_profile(p)
        with self.assertRaises(ValueError):profile(self.registry)
        self.write_profile(self.candidate)
        self.binding.profile["sampling"]["temperature"] = 1.
        with self.assertRaisesRegex(ValueError, "drift"):
            self.binding.prepare(self.payload(), api="native")

    def test_session_stamp_does_not_claim_thinking_control(self):
        session = RippleSession(self.binding, origin="http://127.0.0.1:19001", deadline=time.monotonic()+60)
        self.assertEqual(session.stamp()["reasoning_control"], "model_managed_no_switch")
        self.assertIn("no upstream think", session.stamp()["native_thinking_control"])

    def test_gateway_exercises_new_admission_and_both_transport_apis_without_a_model(self):
        metadata = self.metadata()
        captured = []

        class FixtureBackend:
            def version(self):return metadata["runtime"]
            def list_models(self):return {"models": [metadata["tag"]]}
            def show_model(self, model):return metadata["show"]
            def stream_chat(self, payload):
                captured.append(copy.deepcopy(payload))
                if "think" in payload:raise AssertionError("Fake thinking control forwarded")
                yield {"model": payload["model"], "message": {"role": "assistant", "thinking": "Consider.", "content": "ok"}, "done": False}
                yield {"model": payload["model"], "message": {"role": "assistant", "content": ""}, "done": True,
                       "done_reason": "stop", "prompt_eval_count": 11, "eval_count": 2}

        admission = ContextAdmission(lambda p: {"model": p["model"], "_debug_info": {"rendered_template": "fixture", "image_count": 0}},
                                     lambda _: 11, context_tokens=131072)
        with RippleGateway(self.binding, directory=Path(self.tmp.name)/"wire", backend=FixtureBackend(),
                           admission=admission, deadline=time.monotonic()+30) as gateway:
            for path, control in [("/api/chat", {"think": True}), ("/v1/chat/completions", {"reasoning_effort": "max"})]:
                p = {**self.payload(), **control}
                request = urllib.request.Request(gateway.origin+path, json.dumps(p).encode(), {"Content-Type": "application/json"})
                with urllib.request.urlopen(request, timeout=5) as response:reply=json.load(response)
                self.assertEqual(reply.get("message", reply.get("choices", [{}])[0].get("message", {}))["content"], "ok")
        self.assertEqual(len(captured), 2)
        self.assertTrue(all("think" not in p for p in captured))
        self.assertTrue(all(p["options"]["num_predict"] == 131061 for p in captured))


if __name__ == "__main__":
    unittest.main()
