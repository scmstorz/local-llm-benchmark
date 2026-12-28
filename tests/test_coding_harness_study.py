"""Matrix and optional installed, inference-free repository case checks."""
import json
import os
import shlex
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import coding_harness_study as study
from local_llm_benchmark.ollama import OllamaClient
from tests.test_core_profile import FixtureBackend


class OfflineBackend(FixtureBackend):
    def render(self, request):
        return {"model": self.bound.profile["model"], "_debug_info": {"rendered_template": "fixture"}}

    def count(self, prompt):
        return self.prompt_tokens

    @property
    def generations(self):
        return len(self.requests)

    def stream_chat(self, request):
        for call in self.messages[len(self.requests)].get("tool_calls", []):
            if call["function"]["name"] == "read_file":
                workspace, = self.output.glob("kernel/*/workspace")
                args = call["function"]["arguments"]
                args["filePath"] = str(workspace / args["filePath"])
        yield from super().stream_chat(request)


def simulate(cell, directory, output, *, fault=None):
    system = cell["system"]
    loaded = study.oc.definition(Path(cell["case_path"]))
    path = loaded["case"]["candidate_context"]["files"][0]
    query = "ls -la && git status --short && git diff && git show HEAD:" + path + " | head -n 3"
    first = (loaded["fixture_root"] / path).read_text().splitlines()[0]
    if system == "mini-coding":
        messages = [{"content": json.dumps(a), "thinking": "Synthetic reasoning"} for a in [
            {"action": "inspect", "command": query}, {"action": "read_file", "path": path},
            {"action": "run_public_tests"},
            {"action": "finish", "summary": "No changes."}]]
    else:
        key = {"pi-coding": "path", "mirror": "file_path", "vibe": "filePath"}[system]
        executable, *args = shlex.split(study.pi._public_test_command(loaded))
        tests = shlex.join([str(study.native_test_runtime(executable)), *args])
        function = {"name": "read_file" if system == "vibe" else "read", "arguments": {key: path}}
        messages = [{"content": "", "tool_calls": [{"id": "test-inspect", "type": "function",
                     "function": {"name": "bash", "arguments": {"command": query}}}]},
                    {"content": "", "tool_calls": [{"id": "test-read", "type": "function",
                     "function": function}]},
                    {"content": "", "tool_calls": [{"id": "test-run", "type": "function",
                     "function": {"name": "bash", "arguments": {"command": tests}}}]},
                    {"content": "No changes."}]
        if system in ("mirror", "vibe"):
            # Use a non-existent sentinel. The actual incident strings are
            # covered separately without ever running them through a shell.
            messages[1:1] = [
                {"content": "", "tool_calls": [{"id": f"test-deny-{i}", "type": "function",
                 "function": {"name": tool, "arguments": args}}]}
                for i, (tool, args) in enumerate((
                    ("bash", {"command": "find / -maxdepth 1 -name 'bench-sentinel'"}),
                    ("bash", {"command": "ls -la && ls /Library 2>/dev/null"}),
                    ("read" if system == "mirror" else "read_file", {key: "/Library/bench-sentinel"}),
                ))]
    if fault == "native_stream":
        assert system == "mini-coding"
        messages = [{"content": "", "tool_calls": [
            {"id": "invalid", "function": {"name": "run_public_tests", "arguments": {}}}]}]
    if fault == "vibe_duplicate":
        assert system == "vibe"
        target = loaded["artifact_contract"]["allowed_path_globs"][0]
        old = (loaded["fixture_root"] / target).read_text().splitlines()[0]
        messages.insert(-2, {"content": "", "tool_calls": [{
            "id": "edit-duplicate", "type": "function", "function": {"name": "edit", "arguments": {
                "path": target, "file_path": target, "old_string": old, "new_string": "# duplicate probe\n" + old}}}]})
    bound = study.binding(cell, directory)
    backend = OfflineBackend(bound, messages)
    backend.output = output

    def metadata(client, method, path, payload=None):
        if path == "/api/version": return backend.version()
        if path == "/api/tags": return backend.list_models()
        if path == "/api/show": return backend.show_model(payload["model"])
        if path == "/api/ps": return {"models": []}
        if path == "/api/generate" and payload.get("keep_alive") == 0: return {"done": True}
        raise AssertionError(path)

    def fixture_gate(root, run, invocation, authorization):
        auth = study.load_json(authorization)
        assert auth["master_authorization"]["study_plan_sha256"] == "offline-only"
        assert auth["run_manifest_sha256"] == study.sha256_file(run / "run.json")
        return {"passed": True, "fixture_admission": True}

    real_stream = OllamaClient.stream_chat

    def local_only(client, request):
        if client.host.rstrip("/").endswith(":11434"):
            raise AssertionError("Live inference forbidden")
        yield from real_stream(client, request)

    deadline = time.monotonic() + 120
    with (patch.object(OllamaClient, "_request_json", metadata),
          patch.object(OllamaClient, "stream_chat", local_only),
          patch.object(study.external_cli, "_live_gate", fixture_gate),
          patch.dict(os.environ, {"LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC": str(deadline)})):
        result = study.legacy_worker(output, cell, bound, backend, deadline,
                                    {"study_plan_sha256": "offline-only"}, {"passed": True},
                                    {"empty_state_observation_seconds": 30,
                                     "blocking_process_rules": [{"pattern": "fixture", "rule_id": "test"}]})
    if fault == "native_stream":
        assert result["status"] == "protocol_failure" and not result["verified_success"], result
        assert len(backend.requests) == 1
        assert study.load_json(output / "mini-protocol.json")["reason"] == "unexpected_native_tool"
        return result
    if fault == "vibe_duplicate":
        copy, = output.glob("kernel/*/workspace/" + target)
        assert copy.read_text().startswith("# duplicate probe\n"), backend.requests[-2]["messages"][-1]
    assert result["status"] == "complete" and result["deterministic_verified_success"] is False, result
    assert len(backend.requests) == len(messages)
    for request in backend.requests:
        assert request["think"] == bound.profile["think"]
        assert request["options"]["seed"] == cell["seed"]
        assert request["options"]["num_ctx"] == cell["condition"]["limits"]["num_ctx"]
        assert all(request["options"][k] == v for k, v in bound.profile["sampling"].items())
    second = backend.requests[1]["messages"]
    assert first and first in second[-1]["content"], second[-1]["content"][:400]
    assert query in str(second) and "repo-query.py" not in str(second), str(second[-2:])[:1300]
    if system in ("mirror", "vibe"):
        for i in (2, 3, 4):
            request = backend.requests[i]["messages"]
            msg = request[-1]["content"]
            assert ("Path outside workspace" if i == 2 else "Denied by workspace policy") in msg, msg[:320]
            assert "repo-query.py" not in str(request[-2:]), str(request[-2:])[:220]
        assert backend.requests[4]["messages"][-2]["tool_calls"][0]["function"]["name"] != "bash"
    if system == "mini-coding":
        assert any(p["properties"]["action"]["const"] == "inspect" for p in backend.requests[0]["format"]["oneOf"])
        assert study.muse.CHANNEL_HINT in backend.requests[0]["messages"][0]["content"]
    else:
        final = backend.requests[-1]["messages"][-1]["content"]
        assert "FAILED (" in final, final[:420]
    if system == "pi-coding":
        events = [json.loads(line) for line in next(output.glob("kernel/*/pi-policy-audit.jsonl")).read_text().splitlines()]
        assert sum(bool(e.get("inspection")) for e in events) == 1
        assert events[-1]["counts"]["public_test_runs"] == 1
        assert not any(e["kind"] == "first_successful_public_verification" for e in events)
    return {"case": cell["case_id"], "system": system, "requests": len(messages),
            "workspace_query": True, "unchanged_fixture_rejected": True, "real_generations": 0}


class StudyTest(unittest.TestCase):
    def test_safety_and_deadline(self):
        watch = dict(cleanup_finished=True, returncode=0, timed_out=False)
        result = dict(status="complete", verified_success=True)
        self.assertEqual(study.classify(watch, True, result), ("complete", False))
        self.assertEqual(study.classify(watch, False, result), ("safety_stop", True))
        self.assertEqual(study.classify(dict(watch, monitor_error={"message": "pressure"}), True, {}),
                         ("safety_stop", True))
        self.assertEqual(study.classify(dict(watch, timed_out=True, returncode=-9), True, {}),
                         ("timeout", False))
        self.assertEqual(study.classify(watch, True, {}), ("infrastructure_failure", True))
        self.assertEqual(study.classify(watch, True, {"status": "tool_loop"}), ("tool_loop", False))
        self.assertEqual(study.classify(watch, False, {"status": "tool_loop"}), ("safety_stop", True))

    def test_resume_never_replays_a_started_cell(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            path = root / "profiles.json"
            study.once(path, study.registry())
            cells = study.matrix(path)[:2]
            for cell in cells:
                (root / "cells" / cell["cell_id"]).mkdir(parents=True)
            study.once(root / "cells/c001/record.json", {"cell_id": "c001", "verified_success": True,
                                                         "study_plan_sha256": "test"})
            study.once(root / "cells/c002/attempt-started.json", {})
            with (patch.object(study, "verify", return_value=({"cells": cells}, {})),
                  patch.object(study.smoke, "run_trial") as trial, patch("builtins.print")):
                self.assertEqual(study.execute(root, "test"), 2)
                trial.assert_not_called()
                state = study.load_json(root / "progress.json")
                self.assertEqual((state["finished"], state["accepted"], state["state"]), (1, 1, "paused"))

    def test_cells(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "profiles.json"
            study.once(path, study.registry())
            cells = study.matrix(path)
            self.assertEqual(len(cells), 120)
            for m in study.MODELS:
                for h in study.SYSTEMS:
                    chosen = [c for c in cells if c["system"] == h and c["model"] == m]
                    self.assertEqual({(c["case_id"], c["seed"]) for c in chosen},
                                     {(t["case_id"], s) for t in study.cases() for s in study.SEEDS})
                    for c in chosen:
                        self.assertEqual(c["condition"]["limits"]["num_ctx"], 262144 if m == study.flint.MODEL else 131072)
                        self.assertEqual(c["condition"]["limits"]["seed"], c["seed"])
            self.assertNotIn(str(study.oc.CONTROL), [c["case_path"] for c in cells])

    def test_selection_is_scoped(self):
        original = study.mini.load_mini_v03_harness
        with study.repository_cases():
            for case in study.cases():
                value = study.mini.load_mini_v03_case(study.ROOT, Path(case["case_path"]))
                self.assertEqual(value["case"]["case_id"], case["case_id"])
            with self.assertRaises(study.oc.RunnerError):
                study.mini.load_mini_v03_case(study.ROOT, study.oc.CONTROL)
        self.assertIs(study.mini.load_mini_v03_harness, original)

    @unittest.skipUnless(os.environ.get("REPOSITORY_PREFLIGHT"), "Requires installed CLI and macOS sandbox")
    def test_installed(self):
        directory = Path(os.environ["REPOSITORY_PREFLIGHT"]).resolve()
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = directory / "profiles.json"
        if not path.exists():
            study.once(path, study.registry())
        rows = study.matrix(path)
        checks = []
        for c in rows:
            if c["model"] != study.muse.MODEL or c["seed"] != 42 or c["system"] == "opencode":
                continue
            with self.subTest(case=c["case_id"], harness=c["system"]):
                with tempfile.TemporaryDirectory(dir=directory) as tmp:
                    check = simulate(c, directory, Path(tmp))
                    print(check, flush=True)
                    checks.append(check)
        self.assertEqual(len(checks), 12)
        study.once(directory / "preflight.json", {"checks": checks, "cases": study.cases(),
                   "commit": study.git_commit(study.ROOT), "passed": True})
