"""Opt-in installed OpenCode regression, only synthetic model output."""
import os
from pathlib import Path
import tempfile
import time
import unittest

from local_llm_benchmark import opencode as oc
from local_llm_benchmark import opencode_qualification as q
from local_llm_benchmark import coding_harness_study as study
from tests.test_coding_harness_study import simulate


class MiniBoundary(unittest.TestCase):
    def test_parser_error_is_narrow_and_real_failures_still_stop(self):
        class Fake:
            generations = 1

            def stream_chat(self, payload):
                raise ValueError(self.error)

        with tempfile.TemporaryDirectory() as tmp:
            backend = Fake()
            guard = study.MiniActions(backend, Path(tmp))
            payload = {"format": study.load_json(study.repo.MINI_SCHEMA)}
            backend.error = "timeout or bad metadata"
            with self.assertRaisesRegex(ValueError, "bad metadata"):
                list(guard.stream_chat(payload))
            self.assertFalse((Path(tmp) / "mini-protocol.json").exists())
            backend.error = "incomplete GLM tool call: XML syntax error"
            with self.assertRaisesRegex(study.MiniProtocolError, "incomplete_glm_tool"):
                list(guard.stream_chat(payload))
        watch = dict(cleanup_finished=True, returncode=0, timed_out=False)
        result = dict(status="protocol_failure", verified_success=False)
        self.assertEqual(study.classify(watch, True, result), ("protocol_failure", False))
        self.assertEqual(study.classify(watch, False, result), ("safety_stop", True))
        self.assertEqual(study.classify(dict(watch, returncode=1), True, result), ("infrastructure_failure", True))


class DeniedBatch(q.Script):
    def set_task(self, ws, visible, writable, command):
        self.targets = visible[:4]
        self.actions = [
            ("read", {"filePath": self.targets[0]}),
        ]

    def stream_chat(self, payload):
        if self.calls:
            self.history = payload["messages"]
            yield from super().stream_chat(payload)
            return
        self.actions.insert(0, None)
        self.calls += 1
        calls = [{"id": f"probe_{i}", "function": {"name": "read", "arguments": {
            "filePath": "/workspace/" + path}}} for i, path in enumerate(self.targets)]
        yield {"model": q.muse.MODEL, "message": {"role": "assistant", "content": "", "tool_calls": calls},
               "done": True, "done_reason": "stop", "eval_count": 5, "prompt_eval_count": 10}


@unittest.skipUnless(os.environ.get("REPO_OFFLINE_CHECK"), "requires installed macOS harnesses")
class Recovery(unittest.TestCase):
    def test_mini_and_vibe_regressions(self):
        target = Path(os.environ["REPO_OFFLINE_CHECK"]).resolve()
        target.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target) as folder:
            directory = Path(folder)
            path = directory / "profiles.json"
            study.once(path, study.registry())
            rows = study.matrix(path)
            for h, fault in [("mini-coding", "native_stream"), ("vibe", "vibe_duplicate")]:
                row = next(c for c in rows if c["system"] == h and c["model"] == study.muse.MODEL)
                with self.subTest(h=h), tempfile.TemporaryDirectory(dir=directory) as tmp:
                    simulate(row, directory, Path(tmp), fault=fault)

    def test_denied_batch_then_real_read(self):
        target = Path(os.environ["REPO_OFFLINE_CHECK"]).resolve()
        target.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target) as folder:
            output = Path(folder)
            backend = DeniedBatch()
            gateway = oc.Gateway(q.binding(output), directory=output / "wire", backend=backend,
                                 admission=q.ScriptAdmission(), deadline=time.monotonic()+70)
            result = oc.execute(output, Path("tasks/coding/dev/evidence-release/case.json"),
                                gateway, offline=True)
            self.assertTrue(result["runtime_success"], result)
            self.assertEqual((result["denied_calls"], result["tool_calls"], backend.calls), (4, 5, 3))
            self.assertEqual(result["backend_generations"], 0)
            replies = [e["content"] for e in backend.history if e["role"] == "tool"]
            self.assertEqual(sum("Denied by the benchmark" in r for r in replies), 4)
            self.assertIn((output/"workspace"/backend.targets[0]).read_text().splitlines()[0], replies[-1])
            self.assertFalse(oc.finalize(output)["verified_success"])
