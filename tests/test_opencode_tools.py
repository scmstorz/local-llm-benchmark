"""Regression coverage for refusals and tool loops without inference or CLI dependencies."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest

from local_llm_benchmark.opencode_tools import Repetition, ToolSession, TOOLS
from local_llm_benchmark.runner import RunnerError


def action(path="a", *, denied=False, result="contents"):
    return {"tool": "read", "args": {"filePath": path}, "denied": denied, "result": result}


class LoopTests(unittest.TestCase):
    def test_exact_repeat_and_alternating_cycles(self):
        for width, repeats in ((1, 4), (2, 3), (3, 3), (4, 3)):
            check = Repetition()
            for i in range(width * repeats):
                turn = action(str(i % width))
                turn["args"].update(description=str(i), timeout=1000+i)
                reason = check.observe([turn], "same")
                if i < width * repeats - 1:
                    self.assertIsNone(reason)
            self.assertEqual((reason["period"], reason["repetitions"]), (width, repeats))

    def test_progress_and_genuine_changes(self):
        check = Repetition()
        for i in range(24):
            self.assertIsNone(check.observe([action()], f"revision-{i}"))
        for i in range(24):
            self.assertIsNone(check.observe([action(result=str(i))], "same"))
        for i in range(9):
            self.assertIsNone(check.observe([action(), action(str(i))], "same"))

    def test_denial_limit_and_recovery(self):
        check = Repetition()
        for i in range(7):
            self.assertIsNone(check.observe([action(str(i), denied=True)], "same"))
        self.assertIsNone(check.observe([action("ok")], "same"))
        for i in range(7):
            self.assertIsNone(check.observe([action(str(i), denied=True)], "same"))
        self.assertEqual(check.observe([action("new", denied=True)], "same")["reason"],
                         "consecutive_denied_turns")


class Fake:
    context_tokens = 4096

    def admit(self, native):
        self.admitted = copy.deepcopy(native)
        return native, {}

    def stream_chat(self, payload):
        yield from self.events


class ToolSessionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "file").write_text("a")
        self.base = Fake()
        self.session = ToolSession(self.base, self.base, self.root)
        self.session.set_task(self.root, ["file"], ["file"], "test-cmd")
        self.native = {"messages": [], "tools": [
            {"function": {"name": name, "parameters": {"required": ["argument"]}}}
            for name in sorted(TOOLS)]}

    def call(self, tool, args, key=None):
        call = {"function": {"name": tool, "arguments": args}}
        if key is not None:
            call["id"] = key
        return call

    def test_parallel_denials_are_correlated_before_counting(self):
        self.session.admit(self.native)
        self.base.events = [{"message": {"tool_calls": [
            self.call("read", {"filePath": "file"}, "ok"),
            self.call("read", {"filePath": "/workspace/docs/delivery.md"}, "bad")]}},
            {"message": {"tool_calls": [self.call("bash", {"command": "ls > file"})]}}]
        out = list(self.session.stream_chat(self.native))
        calls = [c for e in out for c in e["message"]["tool_calls"]]
        self.assertEqual(calls[0]["function"]["arguments"], {"filePath": "file"})
        for c in calls[1:]:
            self.assertEqual(set(c["function"]["arguments"]), {"benchmarkDenial"})
        self.assertEqual(self.base.events[1]["message"]["tool_calls"][0]["function"]["arguments"]["command"],
                         "ls > file")
        calls[-1]["id"] = "native-1-2"
        self.native["messages"] = [{"role": "assistant", "tool_calls": calls}] + [
            {"role": "tool", "tool_call_id": key, "content": "a" if key == "ok" else "invalid arguments"}
            for key in ("native-1-2", "ok", "bad")]
        self.session.admit(self.native)
        history = self.base.admitted["messages"]
        self.assertIn("test-cmd", history[1]["content"])
        self.assertEqual(history[2]["content"], "a")
        self.assertIn("Readable files", history[3]["content"])
        self.assertEqual(history[0]["tool_calls"][-1]["function"]["arguments"], {"command": "ls > file"})
        self.assertEqual(len(list(self.root.glob("denial-*.json"))), 2)

    def test_denial_markers_distinguish_targets_but_not_new_ids(self):
        paths = ["a", "b", "c", "d", "a"]
        self.base.events = [{"message": {"tool_calls": [
            self.call("read", {"filePath": "/workspace/" + p}, str(i)) for i, p in enumerate(paths)]}}]
        result, = self.session.stream_chat(self.native)
        markers = [c["function"]["arguments"] for c in result["message"]["tool_calls"]]
        self.assertEqual(len({m["benchmarkDenial"] for m in markers}), 4)
        self.assertEqual(markers[0], markers[-1])
        self.assertNotIn("/workspace", str(markers))
        markers[0]["benchmarkDenial"] = "unexpected"
        self.native["messages"] = [dict(result["message"], role="assistant")] + [
            {"role": "tool", "tool_call_id": str(i), "content": "invalid arguments"} for i in range(5)]
        with self.assertRaisesRegex(RunnerError, "unexpected native tool denial"):
            self.session.admit(self.native)

    def test_unexpected_schema_or_missing_native_error_fails_closed(self):
        bad = copy.deepcopy(self.native)
        bad["tools"][0]["function"]["parameters"] = {}
        with self.assertRaises(RunnerError):
            self.session.admit(bad)
        self.base.events = [{"message": {"tool_calls": [self.call("bash", {"command": "other"}, "x")]}}]
        out, = self.session.stream_chat(self.native)
        self.native["messages"] = [dict(out["message"], role="assistant"),
                                  {"role": "tool", "tool_call_id": "x", "content": "success"}]
        with self.assertRaises(RunnerError):
            self.session.admit(self.native)
        self.assertFalse(hasattr(self.base, "admitted"))

    def test_policy_stops_before_a_fifth_call_and_latches(self):
        for n in range(4):
            self.session.admit(copy.deepcopy(self.native))
            key = str(n)
            self.base.events = [{"message": {"tool_calls": [self.call("bash", {"command": "other"}, key)]}}]
            out, = self.session.stream_chat(self.native)
            self.native["messages"].extend([dict(out["message"], role="assistant"),
                {"role": "tool", "tool_call_id": key, "content": "invalid arguments"}])
        with self.assertRaisesRegex(RunnerError, "tool loop"):
            self.session.admit(copy.deepcopy(self.native))
        stop = json.loads((self.root / "stop.json").read_text())
        self.assertEqual((stop["code"], stop["model_turns"]), ("tool_loop", 4))
        with self.assertRaises(RunnerError):
            list(self.session.stream_chat(self.native))
        with self.assertRaises(RunnerError):
            self.session.admit(self.native)
        self.assertTrue(self.session.stopped.is_set())
