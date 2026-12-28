"""Muse Glimmer 1.5 uses native xhigh and its own sampling for every interface."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import muse_glimmer_qualification as tech
from local_llm_benchmark import muse_glimmer_suite as suite


class MuseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.registry = self.root / "profiles.json"
        self.profile = copy.deepcopy(tech.PROFILE)
        self.write_profile()

    def write_profile(self):
        self.registry.write_text(json.dumps({"schema_version": "model-starting-profiles-v2",
                                              "profiles": [self.profile]}))

    def test_native_and_translated_controls(self):
        for seed in (42, 314159):
            binding = tech.ProfileBinding(tech.condition(self.registry, seed=seed), registry_path=self.registry)
            for api in ("native", "openai"):
                msg = {"model": "muse-glimmer-1.5:latest", "messages": [{"role": "user", "content": "Hallo"}]}
                if api == "native":
                    msg.update(think=False, options={"temperature": 0, "top_k": 20, "seed": 1})
                else:
                    msg.update(temperature=0, reasoning_effort="low", max_tokens=50)
                result, _ = binding.prepare(msg, api=api)
                self.assertEqual(result["think"], "xhigh")
                self.assertEqual(result["options"], dict(temperature=1, top_p=.95, top_k=64,
                                                         seed=seed, num_ctx=131072, num_predict=131071))
                self.assertIs(result["truncate"], False)
                self.assertIs(result["shift"], False)

    def test_deployment(self):
        show = {"capabilities": ["completion", "vision", "tools", "thinking"],
                "parameters": "temperature 1\ntop_k 64\ntop_p 0.95",
                "model_info": {"general.architecture": "muse_glimmer", "muse_glimmer.context_length": 1048576},
                "details": {"runner": "mlx", "format": "safetensors", "quantization_level": "nvfp4"},
                "renderer": "glimmer-1.5", "parser": "glimmer",
                "thinking": {"values": ["low", "medium", "high", "xhigh"], "default": "xhigh"}}

        def verify(**update):
            return tech.validate_deployment(tech.condition(self.registry), registry=self.registry,
                 runtime={"version": "0.40.25"}, tag={"name": tech.MODEL, "digest": tech.DIGEST},
                 show={**show, **update})

        self.assertEqual(verify()["requested_think"], "xhigh")
        for altered in ({"renderer": "glimmer"}, {"details": {**show["details"], "runner": "llamacpp"}},
                        {"parameters": show["parameters"].replace("64", "20")}, {"thinking": {"values": ["high"]}}):
            with self.assertRaises(ValueError):
                verify(**altered)

    def test_only_mini_actions_get_recipient_hint(self):
        binding = tech.ProfileBinding(tech.condition(self.registry), registry_path=self.registry)
        for system, prompt, schema in tech.mini_interfaces():
            msg = {"model": tech.MODEL, "format": tech.read(schema),
                   "messages": [{"role": "system", "content": prompt.read_text().strip()},
                                {"role": "user", "content": "Probe"}]}
            original = copy.deepcopy(msg)
            expected, audit = tech.CoreBinding.prepare(binding, msg, api="native")
            expected["messages"][0]["content"] += "\n\n" + tech.CHANNEL_HINT
            audit["muse_mini_channel"] = system
            self.assertEqual(binding.prepare(msg, api="native"), (expected, audit))
            self.assertEqual(msg, original)
            with self.assertRaises(ValueError):
                binding.prepare(expected, api="native")
            msg.pop("format")
            self.assertEqual(binding.prepare(msg, api="native"), tech.CoreBinding.prepare(binding, msg, api="native"))
        raw = 'Reading probe.txt to capture its exact value.{"action":"read_file","path":"probe.txt"}'
        self.assertEqual(tech.mini.parse_mini_agent_action(raw)["failure_code"], "malformed_action")

    def test_changed_profile_and_capacity_refused(self):
        for key, value in (("think", "high"), ("model_digest", "1"*64), ("model", "muse-glimmer:30b-mlx")):
            self.profile = {**tech.PROFILE, key: value}
            self.write_profile()
            with self.assertRaises(ValueError):
                tech.condition(self.registry)
        self.profile = tech.PROFILE
        self.write_profile()
        for changed in ({"seed": 0}, {"output": 32768}, {"context": 1048576}):
            with self.assertRaises(ValueError):
                tech.condition(self.registry, **changed)

    def test_controller_restoration_and_no_self_authorization(self):
        prior = suite.controller.MODULE, suite.controller.verify, suite.controller.runtime
        with suite.configured():
            self.assertEqual(suite.controller.MODULE, suite.MODULE)
            with self.assertRaises(RuntimeError):
                with suite.configured():
                    pass
        self.assertEqual(prior, (suite.controller.MODULE, suite.controller.verify, suite.controller.runtime))
        tech.once(self.root / "plan.json", {})
        tech.once(self.root / "authorization.json", {"execution_authorized": True})
        with self.assertRaises(ValueError):
            suite.authorization(self.root, tech.sha(self.root / "plan.json"))

    @unittest.skipUnless((suite.HISTORICAL / "study-v0.1/coverage-and-reuse.json").is_file()
                         and suite.SECOND_REPORT.is_file(), "Local archives required")
    def test_matching_both_archived_qwens(self):
        rows = tech.read(suite.HISTORICAL / "study-v0.1/coverage-and-reuse.json")["positions"]
        cases = tech.read(suite.HISTORICAL / "program-v1/catalog.json")["cases"]
        cells = suite.suite_cells(rows, cases, self.registry)
        suite.check_archives(cells)
        self.assertEqual(len({c["cell_id"] for c in cells}), 86)
        second = tech.read(suite.SECOND_REPORT)
        row = next(r for r in second["by_case"] if r["model"] == suite.SECOND_MODEL)
        row["seed_results"][0]["seed"] = -1
        invalid = self.root / "altered.json"
        tech.once(invalid, second)
        with patch.object(suite, "SECOND_REPORT", invalid), self.assertRaises(ValueError):
            suite.check_archives(cells)
        baseline = next(r for r in rows if r["model"] == tech.REFERENCE)
        baseline["condition"]["candidate"]["sampling"]["top_k"] = 64
        with self.assertRaises(ValueError):
            suite.suite_cells(rows, cases, self.registry)

    @unittest.skipUnless(os.environ.get("MUSE_OFFLINE_REGISTRY"), "Installed CLI fixtures required")
    def test_live_programs_with_synthetic_answers(self):
        # Reuse the xhigh fixture including its real-generation guard and CLI assertions.
        from tests import test_qwen4_suite_lifecycles as fixture
        registry = Path(os.environ["MUSE_OFFLINE_REGISTRY"])
        report = Path(os.environ["MUSE_OFFLINE_REPORT"])
        raw_report = self.root / "fixture.json"
        env = {"QWEN4_OFFLINE_REGISTRY": str(registry), "QWEN4_OFFLINE_REPORT": str(raw_report)}
        worker = suite.worker
        checked = []

        def verify_worker(directory, digest, cell_id):
            code = worker(directory, digest, cell_id)
            output = directory / "cells" / cell_id
            system = tech.read(output / "result.json")["system"]
            wire = output / "wire"
            journal = tech.read(wire / "journal.json")
            self.assertTrue(journal)
            for n, entry in enumerate(journal, 1):
                request = tech.read(wire / f"request-{n:04d}.upstream.json")
                expected = system if system.startswith("mini-") else None
                self.assertEqual(entry["profile_audit"].get("muse_mini_channel"), expected)
                self.assertEqual(sum(m.get("content", "").count(tech.CHANNEL_HINT)
                                     for m in request["messages"]), int(bool(expected)))
                if entry["path"] == "/api/chat":
                    original = tech.read(wire / f"request-{n:04d}.json")
                    if expected:
                        original["messages"][0]["content"] += "\n\n" + tech.CHANNEL_HINT
                    self.assertEqual(original["messages"], request["messages"])
            checked.append(system)
            return code

        with patch.object(fixture, "suite", suite), patch.dict(os.environ, env), patch.object(suite, "worker", verify_worker):
            fixture.QwenInstalledTests("test_worker_lifecycles").test_worker_lifecycles()
        data = tech.read(raw_report)
        self.assertEqual(checked, [r["system"] for r in data["observations"]])
        tech.once(report, dict(data, verified_mini_channel_policy=tech.channel_policy()))
        cases = tech.read(suite.HISTORICAL / "program-v1/catalog.json")["cases"]
        suite.offline_admission(report, cases, registry)
