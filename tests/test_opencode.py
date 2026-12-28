"""Deterministic checks for the CLI admission and audit. No network or models."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from local_llm_benchmark import opencode as oc
from local_llm_benchmark import opencode_config as config
from local_llm_benchmark import opencode_sandbox as boundary
from local_llm_benchmark.runner import RunnerError, load_json


class OpenCodeTests(unittest.TestCase):
    def test_scoped_tasks(self):
        for row in load_json(oc.PACK)["task_subset"]:
            loaded = oc.definition(Path(row["case_path"]))
            visible, writable, command = oc.policy(loaded)
            self.assertEqual(set(visible) - set(writable), loaded["protected_paths"])
            self.assertIn("unittest discover", command)
            self.assertNotIn("hidden_tests", oc.prompt(loaded, visible, writable, command))
        with self.assertRaises(RunnerError):
            oc.definition(Path("unlisted.json"))

    def test_home_and_environment_private(self):
        with tempfile.TemporaryDirectory() as path:
            env = boundary.environment(Path(path))
            for key in ["HOME", "XDG_DATA_HOME", "OPENCODE_TEST_HOME", "OPENCODE_CONFIG"]:
                self.assertTrue(Path(env[key]).is_relative_to(path))
            self.assertNotIn("OPENAI_API_KEY", env)
            self.assertNotIn("HTTP_PROXY", env)

    def test_no_tool_or_provider_drift(self):
        cfg = config.configuration(Path("/tmp/example"), "model", 131072, 32112,
                                   ["src/file", "test"], ["src/file"], "test-cmd")
        observed = copy.deepcopy(cfg)
        observed["provider"]["benchmark"]["options"]["apiKey"] = "***"
        config.validate_resolved(cfg, observed, [])
        for name, value in [("plugin", ["x"]), ("lsp", True), ("permission", {"*": "allow"}),
                            ("mcp", {"other": {}}), ("enabled_providers", ["cloud"])]:
            with self.assertRaises(RunnerError):
                config.validate_resolved(cfg, {**observed, name: value}, [])
        with self.assertRaises(RunnerError):
            config.validate_resolved(cfg, observed, [{"name": "other"}])

    def test_command_and_path_checks(self):
        with tempfile.TemporaryDirectory() as path:
            ws = Path(path).resolve()
            (ws / "src").touch()
            (ws / "test").touch()
            (ws / "link").symlink_to(ws / "src")

            def check(tool, **kw):
                oc.check_call({"function": {"name": tool, "arguments": kw}}, ws,
                              ["test", "src"], ["src"], "public tests")

            check("read", filePath="test")
            check("edit", filePath=str(ws / "src"))
            check("bash", command="public tests")
            for name, args in [("bash", {"command": "other"}), ("bash", {"command": "public tests",
                                "workdir": ".."}), ("edit", {"filePath": "test"}),
                               ("read", {"filePath": "link"}), ("read", {"filePath": "../x"}),
                               ("task", {})]:
                with self.assertRaises(RunnerError):
                    check(name, **args)

    def test_empty_or_broken_event_stream_never_succeeds(self):
        with tempfile.TemporaryDirectory() as path:
            for body in ("", '{"type":"error","sessionID":"s"}', '{"type":"step_start","sessionID":"s"}'):
                (Path(path) / "stdout.jsonl").write_text(body)
                with self.assertRaises(RunnerError):
                    oc.audit(Path(path), [], [], "model", {"exit": 0})

    def test_changed_evidence_rejected_before_hidden_verifier(self):
        with tempfile.TemporaryDirectory() as path:
            out = Path(path)
            (out / "frozen.json").write_text(json.dumps({}))
            (out / "extra").write_text("unexpected")
            with self.assertRaises(RunnerError):
                oc.finalize(out)
            self.assertFalse((out / "verification-workspace").exists())
