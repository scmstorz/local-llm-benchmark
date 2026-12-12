from __future__ import annotations

import copy
import json
import signal
from pathlib import Path
import sys
import tempfile
import time
import unittest
import urllib.request
from unittest.mock import patch

from local_llm_benchmark import mistral_profile as p
from local_llm_benchmark import mistral_qualification as q
from local_llm_benchmark.workflow_context import ContextAdmission


class MistralTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.profiles = json.loads(q.REGISTRY.read_text())["profiles"]

    def binding(self, alias):
        selected = next(x for x in self.profiles if x["alias"] == alias)
        registry = self.root / (alias + ".json")
        registry.write_text(json.dumps({"schema_version": "mistral-technical-profiles-v1", "profiles": [selected]}))
        return p.MistralBinding(p.condition(registry), registry_path=registry)

    def events(self, pieces, reason="stop", thinking="", tools=None):
        events = [{"model": "test", "message": {"role": "assistant", "content": x}, "done": False} for x in pieces]
        if thinking:
            events[0]["message"]["thinking"] = thinking
        if tools:
            events[-1]["message"]["tool_calls"] = tools
        events.append({"model": "test", "message": {"role": "assistant", "content": ""}, "done": True,
                       "done_reason": reason, "prompt_eval_count": 11, "eval_count": 30})
        return events

    def test_exact_owner_sampler_and_digest_binding_reject_drift(self):
        b = self.binding("small32")
        changed = copy.deepcopy(b.condition)
        changed["candidate"]["sampling"]["temperature"] = 1.0
        with self.assertRaisesRegex(ValueError, "profile changed"):
            p.validate_condition(changed, b.registry_path)
        changed = copy.deepcopy(b.condition)
        changed["limits"]["num_ctx"] = 262144
        with self.assertRaisesRegex(ValueError, "capacity"):
            p.validate_condition(changed, b.registry_path)

    def test_no_invented_thinking_switch_and_cli_caps_do_not_limit_profile(self):
        for alias in ["small32", "ministral_reasoning"]:
            with self.subTest(alias=alias):
                b = self.binding(alias)
                payload = {"model": b.profile["model"], "stream": True, "messages": [{"role": "user", "content": "hello"}],
                           "reasoning_effort": "none", "temperature": 0.0, "max_tokens": 9}
                native, audit = b.prepare(payload, api="openai")
                self.assertNotIn("think", native)
                self.assertEqual(native["options"]["num_predict"], 131071)
                self.assertEqual(native["options"]["temperature"], b.profile["sampling"]["temperature"])
                self.assertEqual(audit["original_controls"]["max_tokens"], 9)

    def test_post_reboot_runtime_remains_exactly_bound(self):
        for alias in ["small32", "ministral_reasoning"]:
            b = self.binding(alias)
            value = json.loads(b.registry_path.read_text())
            value["profiles"][0]["ollama_version"] = "0.40.22"
            b.registry_path.write_text(json.dumps(value))
            b = p.MistralBinding(p.condition(b.registry_path), registry_path=b.registry_path)
            show = {"capabilities": ["completion", "tools"], "details": {"quantization_level": "Q8_0"},
                    "model_info": {"mistral3.context_length": b.profile["maximum_context_tokens"]},
                    "template": "fixture", "parameters": ""}
            value["profiles"][0].update(template_sha256=q.hashlib.sha256(b"fixture").hexdigest(),
                                       parameters_sha256=q.hashlib.sha256(b"").hexdigest())
            b.registry_path.write_text(json.dumps(value))
            b = p.MistralBinding(p.condition(b.registry_path), registry_path=b.registry_path)
            metadata = {"registry": b.registry_path, "tag": {"name": b.profile["model"], "digest": b.profile["model_digest"]}, "show": show}
            p.validate_deployment(b.condition, runtime={"version": "0.40.22"}, **metadata)
            with self.assertRaisesRegex(ValueError, "identity drift"):
                p.validate_deployment(b.condition, runtime={"version": "0.40.17"}, **metadata)

    def test_prepare_does_not_silently_adopt_updated_runtime(self):
        (self.root / "owner-profile-selection.json").write_text(json.dumps({"owner_answer": "Ja, diese Startprofile", "context": 131072}))
        with patch.object(q, "BASE", self.root.resolve()), patch.object(q, "LocalClient") as client:
            client.return_value.version.return_value = {"version": "0.40.22"}
            with self.assertRaisesRegex(ValueError, "Explicit pinned Ollama version"):
                q.prepare(self.root / "new", alias="small32", intake=self.root)
        self.assertFalse((self.root / "new").exists())

    def test_reasoning_prompt_and_exact_history_replay_under_existing_system(self):
        b = self.binding("ministral_reasoning")
        messages = [{"role": "system", "content": "Original harness instructions."}, {"role": "user", "content": "Read."},
                    {"role": "assistant", "content": "action", "thinking": "actual model reasoning"}, {"role": "user", "content": "observation"}]
        before = copy.deepcopy(messages)
        native, audit = b.prepare({"model": b.profile["model"], "messages": messages, "stream": True}, api="native")
        self.assertEqual(messages, before)
        self.assertTrue(native["messages"][0]["content"].endswith("\n\nOriginal harness instructions."))
        self.assertEqual(native["messages"][2]["content"], "[THINK]actual model reasoning[/THINK]action")
        self.assertNotIn("thinking", native["messages"][2])
        self.assertEqual(audit["history"]["reasoning_characters_preserved"], len("actual model reasoning"))

    def test_json_grammar_condition_is_explicit_and_small_unchanged(self):
        for alias in ["small32", "ministral_reasoning"]:
            b = self.binding(alias)
            schema = {"type": "object", "required": ["action"]}
            native, audit = b.prepare({"model": b.profile["model"], "messages": [{"role": "user", "content": "read"}],
                                      "stream": True, "format": schema}, api="native")
            self.assertEqual(native["format"], schema)
            self.assertFalse(audit["client_format_recorded_but_not_forwarded"])

    def test_native_reasoning_schema_preserves_publisher_prompt_and_strict_parser(self):
        b = self.binding("ministral_reasoning")
        schema = {"type": "object", "required": ["action"], "properties": {"action": {"const": "read_file"}}}
        payload = {"model": b.profile["model"], "messages": [{"role": "system", "content": "Original Mini prompt."},
                   {"role": "user", "content": "Read."}], "format": schema}
        before = copy.deepcopy(payload)
        native, _ = b.prepare(payload, api="native")
        prefix = native["messages"][0]["content"]
        self.assertEqual(payload, before)
        self.assertTrue(prefix.startswith(b.profile["system_prompt_prefix"]))
        self.assertTrue(prefix.endswith("\n\nOriginal Mini prompt."))
        self.assertIn("[THINK]", prefix)
        self.assertIn("[/THINK]", prefix)
        self.assertEqual(native["format"], schema)
        self.assertEqual(q.mini.parse_mini_agent_action('```json\n{"action":"read_file","path":"probe.txt"}\n```')["status"], "invalid")
        ordinary, _ = b.prepare({k: v for k, v in payload.items() if k != "format"}, api="native")
        self.assertTrue(ordinary["messages"][0]["content"].startswith(b.profile["system_prompt_prefix"]))

    def test_unknown_reasoning_json_contract_fails_closed(self):
        b = self.binding("ministral_reasoning")
        for value in [False, {}, "xml", None]:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "JSON format"):
                b.prepare({"model": b.profile["model"], "messages": [{"role": "user", "content": "Read."}], "format": value}, api="native")

    def test_ambiguous_replay_and_strict_tool_promises_fail_closed(self):
        b = self.binding("ministral_reasoning")
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            b.prepare({"model": b.profile["model"], "messages": [{"role": "assistant", "content": "[THINK]already[/THINK]answer", "thinking": "duplicate"}]}, api="native")
        with self.assertRaisesRegex(ValueError, "Strict"):
            b.prepare({"model": b.profile["model"], "messages": [{"role": "user", "content": "read"}],
                       "tools": [{"type": "function", "function": {"name": "read", "parameters": {}, "strict": True}}]}, api="native")

    def test_tag_split_across_any_chunk_boundary_preserves_tools_usage_and_final_literals(self):
        text = "[THINK]real thought[/THINK]answer mentions [THINK] literally"
        tool = [{"function": {"name": "read", "arguments": {"path": "probe.txt"}}}]
        for cut in range(1, len(text)):
            with self.subTest(cut=cut):
                source = self.events([text[:cut], text[cut:]], tools=tool)
                normalized, audit = p.normalize_events(source, "tagged_mistral_thinking")
                self.assertEqual("".join(e["message"].get("thinking", "") for e in normalized), "real thought")
                self.assertEqual("".join(e["message"]["content"] for e in normalized), "answer mentions [THINK] literally")
                self.assertEqual(normalized[-1], {**source[-1], "message": {**source[-1]["message"], "thinking": ""}})
                self.assertEqual(normalized[-2]["message"]["tool_calls"], tool)
                self.assertTrue(audit["tool_objects_unchanged"])
                self.assertNotIn("thinking", source[0]["message"])

    def test_no_fabricated_reasoning_and_only_intentional_length_allows_open_frame(self):
        source = self.events(["plain answer"])
        normalized, audit = p.normalize_events(source, "tagged_mistral_thinking")
        self.assertEqual(normalized, source)
        self.assertEqual(audit["representation"], "unframed_final_no_thinking")
        with self.assertRaisesRegex(ValueError, "Unterminated"):
            p.normalize_events(self.events(["[THINK]unfinished"]), "tagged_mistral_thinking")
        normalized, audit = p.normalize_events(self.events(["[THINK]unfinished"], reason="length"), "tagged_mistral_thinking")
        self.assertEqual("".join(e["message"]["content"] for e in normalized), "")
        self.assertTrue(audit["frame_incomplete_due_to_output_length"])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            p.normalize_events(source[:-1], "tagged_mistral_thinking")

    def test_native_reasoning_is_preserved_and_double_framing_rejected(self):
        source = self.events(["answer"], thinking="real native reasoning")
        normalized, audit = p.normalize_events(source, "tagged_mistral_thinking")
        self.assertEqual(normalized, source)
        self.assertEqual(audit["representation"], "actual_native_thinking")
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            p.normalize_events(self.events(["[THINK]duplicate[/THINK]answer"], thinking="native"), "tagged_mistral_thinking")

    def test_tool_history_requires_real_correlated_result(self):
        b = self.binding("small32")
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            b.prepare({"model": b.profile["model"], "messages": [{"role": "tool", "tool_call_id": "invented", "content": "nonce"}]}, api="native")

    def test_instruct_mirror_empty_reasoning_placeholder_does_not_break_real_tool_cycle(self):
        b = self.binding("small32")
        for api, key in [("openai", "reasoning_content"), ("native", "thinking")]:
            for whitespace in [" ", "\n\t "]:
                with self.subTest(api=api, whitespace=repr(whitespace)):
                    payload = {"model": b.profile["model"], "messages": [
                        {"role": "user", "content": "Read probe.txt."},
                        {"role": "assistant", key: whitespace, "tool_calls": [
                            {"id": "actual-call", "type": "function", "function": {"name": "read", "arguments": {"file_path": "probe.txt"}}}]},
                        {"role": "tool", "tool_call_id": "actual-call", "content": "actual nonce"}]}
                    original = copy.deepcopy(payload)
                    native, audit = b.prepare(payload, api=api)
                    self.assertEqual(payload, original)
                    self.assertNotIn("thinking", native["messages"][1])
                    self.assertEqual(native["messages"][1]["tool_calls"][0]["id"], "actual-call")
                    self.assertEqual(native["messages"][2]["content"], "actual nonce")
                    self.assertEqual(audit["history"]["reasoning_characters_supplied"], len(whitespace))
                    self.assertEqual(audit["history"]["reasoning_characters_preserved"], 0)
                    self.assertEqual(audit["history"]["reasoning_characters_dropped"], len(whitespace))
                    self.assertEqual(audit["history"]["empty_reasoning_characters_omitted"], len(whitespace))

    def test_instruct_substantive_reasoning_still_rejected(self):
        b = self.binding("small32")
        with self.assertRaisesRegex(ValueError, "Unqualified thinking history"):
            b.prepare({"model": b.profile["model"], "messages": [
                {"role": "assistant", "reasoning_content": " actual reasoning "}]}, api="openai")

    def test_gateway_separates_real_reasoning_and_preserves_usage_without_ollama(self):
        b = self.binding("ministral_reasoning")
        profile = json.loads(b.registry_path.read_text())
        profile["profiles"][0]["template_sha256"] = q.hashlib.sha256(b"fixture template").hexdigest()
        profile["profiles"][0]["parameters_sha256"] = q.hashlib.sha256(b"").hexdigest()
        b.registry_path.write_text(json.dumps(profile))
        b = p.MistralBinding(p.condition(b.registry_path), registry_path=b.registry_path)
        test = self

        class FixtureBackend:
            def version(self):
                return {"version": "0.40.17"}

            def list_models(self):
                return {"models": [{"name": b.profile["model"], "digest": b.profile["model_digest"]}]}

            def show_model(self, model):
                return {"capabilities": ["completion", "tools", "vision"], "details": {"quantization_level": "Q8_0"},
                        "model_info": {"mistral3.context_length": 262144}, "template": "fixture template", "parameters": ""}

            def render(self, request):
                self.request = request
                return {"model": b.profile["model"], "_debug_info": {"rendered_template": "fixture prompt", "image_count": 0}}

            def stream_chat(self, request):
                test.assertNotIn("think", request)
                test.assertEqual(request["options"]["num_predict"], 131061)
                events = test.events(["[THI", "NK]actual thought[/TH", "INK]final answer"])
                for event in events:
                    event["model"] = b.profile["model"]
                events[-1]["prompt_eval_count"] = 11
                normalized, _ = p.normalize_events(events, b.profile["reasoning_control"])
                yield from normalized

        backend = FixtureBackend()
        admission = ContextAdmission(backend.render, lambda text: 11, context_tokens=131072)
        with p.MistralGateway(b, directory=self.root / "wire", backend=backend, admission=admission,
                              deadline=time.monotonic() + 30) as gateway:
            request = urllib.request.Request(gateway.origin + "/v1/chat/completions", json.dumps({
                "model": b.profile["model"], "messages": [{"role": "user", "content": "probe"}], "stream": False,
            }).encode(), {"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=5) as response:
                value = json.load(response)
        self.assertEqual(value["choices"][0]["message"]["content"], "final answer")
        self.assertEqual(value["choices"][0]["message"]["reasoning_content"], "actual thought")
        self.assertEqual(value["usage"]["prompt_tokens"], 11)
        self.assertEqual(gateway.requests[0]["observed_thinking_characters"], len("actual thought"))

    def test_scoped_adapter_restored_after_exception(self):
        old = q.base.ProfileSession, q.base.configure_cli, q.mini._request_payload
        with self.assertRaisesRegex(RuntimeError, "stop"):
            with q.configured_tools():
                self.assertIs(q.base.ProfileSession, p.MistralSession)
                raise RuntimeError("stop")
        self.assertEqual((q.base.ProfileSession, q.base.configure_cli, q.mini._request_payload), old)

    def test_owner_pause_signal_unwinds_and_restores_original_handlers(self):
        previous = signal.getsignal(signal.SIGTERM)
        with self.assertRaisesRegex(q.OwnerPause, "owner_requested_pause_signal"):
            with q.owner_pause_signals():
                signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
        self.assertIs(signal.getsignal(signal.SIGTERM), previous)

    def test_dirty_worktree_rejected_before_backend_or_generation(self):
        with patch.object(q, "verify", return_value={"model": "test"}), patch.object(q.subprocess, "check_output", return_value="?? pending.py\n"), patch.object(q, "LocalClient") as client:
            with self.assertRaisesRegex(ValueError, "Commit the reviewed"):
                q.execute(self.root, "unused")
            client.assert_not_called()

    def test_extra_probe_or_changed_bound_source_rejected(self):
        source = self.root / "source"
        source.write_text("fixed")
        blob = self.root / "blob"
        blob.write_bytes(b"bounded metadata")
        plan = {"schema_version": "mistral-technical-qualification-v5", "binding_condition_id": p.CONDITION, "runtime": {"version": "0.40.17"}, "python_version": sys.version, "trial_seconds": 3600,
                "maximum_model_requests": 15, "aggregate_token_cap": None, "automatic_retries": False,
                "trials": [{"kind": k, "maximum_model_requests": n} for k, n in q.KINDS],
                "source_sha256": {str(source): q.sha(source)}, "tokenizer": {"model_blob": str(blob), "model_bytes": blob.stat().st_size,
                "metadata_prefix": {"metadata_prefix_bytes": blob.stat().st_size, "metadata_prefix_sha256": q.sha(blob)}}}
        target = self.root / "plan.json"
        target.write_text(json.dumps(plan))
        q.verify(self.root, q.sha(target))
        extra = copy.deepcopy(plan)
        extra["trials"].append(extra["trials"][-1])
        target.write_text(json.dumps(extra))
        with self.assertRaisesRegex(ValueError, "scope changed"):
            q.verify(self.root, q.sha(target))
        target.write_text(json.dumps(plan))
        source.write_text("changed")
        with self.assertRaisesRegex(ValueError, "source changed"):
            q.verify(self.root, q.sha(target))


if __name__ == "__main__":
    unittest.main()
