"""Offline regression checks for the Qwen 4 vs archived Qwen 3.8 campaign."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest

from local_llm_benchmark import qwen4_qualification as q
from local_llm_benchmark import qwen4_suite as suite


class QwenComparisonTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.registry = self.directory / "profiles.json"
        self.profile = copy.deepcopy(q.PROFILE)
        self.write_profile()

    def write_profile(self):
        self.registry.write_text(json.dumps({"schema_version": "model-starting-profiles-v2",
                                             "profiles": [self.profile]}))

    def test_exact_native_and_cli_controls_on_both_seeds(self):
        for seed in (42, 314159):
            c = q.condition(self.registry, seed=seed)
            b = q.ProfileBinding(c, registry_path=self.registry)
            for api in ("native", "openai"):
                payload = {"model": q.MODEL, "messages": [{"role": "user", "content": "Hallo"}]}
                if api == "openai":
                    payload.update(reasoning_effort="low", max_tokens=50, temperature=.1)
                else:
                    payload.update(think=False, options={"seed": 3})
                request, _ = b.prepare(payload, api=api)
                self.assertEqual(request["think"], "xhigh")
                self.assertEqual(request["options"], dict(q.PROFILE["sampling"], seed=seed,
                                                           num_ctx=131072, num_predict=131071))
                self.assertFalse(request["truncate"] or request["shift"])

    def test_changed_profile_and_capacity_refused(self):
        for key, value in (("think", "high"), ("model_digest", "1"*64), ("renderer", "qwen3.8")):
            self.profile = {**q.PROFILE, key: value}
            self.write_profile()
            with self.assertRaises(ValueError):
                q.condition(self.registry)
        self.profile = q.PROFILE
        self.write_profile()
        for changed in ({"seed": 0}, {"output": 32768}, {"context": 262144}):
            with self.assertRaises(ValueError):
                q.condition(self.registry, **changed)

    def test_technical_override_is_scoped(self):
        previous = q.base.configure_cli, q.base.ProfileSession, q.mini._request_payload
        with self.assertRaisesRegex(RuntimeError, "test"):
            with q.configured_tools():
                self.assertIsNot(q.base.configure_cli, previous[0])
                raise RuntimeError("test")
        self.assertEqual(previous, (q.base.configure_cli, q.base.ProfileSession, q.mini._request_payload))

    def test_controller_restored_and_plan_not_self_authorizing(self):
        previous = suite.controller.MODULE, suite.controller.verify, suite.controller.runtime
        with suite.configured():
            self.assertEqual(suite.controller.MODULE, suite.MODULE)
            self.assertIs(suite.controller.MistralBinding, q.ProfileBinding)
            with self.assertRaises(RuntimeError):
                with suite.configured():
                    pass
        self.assertEqual(previous, (suite.controller.MODULE, suite.controller.verify, suite.controller.runtime))
        plan = self.directory / "plan.json"
        q.once(plan, {})
        q.once(self.directory/"authorization.json", {"execution_authorized": True})
        with self.assertRaises(ValueError):
            suite.authorization(self.directory, q.sha(plan))

    @unittest.skipUnless((suite.HISTORICAL/"study-v0.1/coverage-and-reuse.json").is_file()
                         and suite.REFERENCE_REPORT.is_file(), "Local archived study required")
    def test_archived_reference_including_both_seeds_and_failures(self):
        rows = q.read(suite.HISTORICAL/"study-v0.1/coverage-and-reuse.json")["positions"]
        cases = q.read(suite.HISTORICAL/"program-v1/catalog.json")["cases"]
        report = q.read(suite.REFERENCE_REPORT)
        matrix = suite.suite_cells(rows, cases, self.registry)
        suite.check_reference(matrix, report)
        self.assertEqual(len({c["case_id"] for c in matrix}), 25)
        self.assertEqual(len({(c["case_id"], c["system"]) for c in matrix}), 43)
        self.assertEqual(len({c["cell_id"] for c in matrix}), 86)
        matrix[0]["reference_position_id"] = "missing"
        with self.assertRaises(ValueError):
            suite.check_reference(matrix, report)
        first = next(r for r in rows if r["model"] == q.REFERENCE)
        first["condition"]["candidate"]["think"] = "medium"
        with self.assertRaises(ValueError):
            suite.suite_cells(rows, cases, self.registry)
