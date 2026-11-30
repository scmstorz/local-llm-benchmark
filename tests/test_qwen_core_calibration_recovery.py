import unittest
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from local_llm_benchmark import qwen_core_calibration as base
from local_llm_benchmark import qwen_core_calibration_recovery as recovery


class QwenRecoveryTests(unittest.TestCase):
    def test_service_detection_blocks_registered_idle_services_without_command_names(self):
        output = "-\t0\tlocal.localservices.news-app\n123\t0\tlocal.localservices.chess-coach\n9\t0\tcom.apple.example\n"
        with patch.object(recovery.subprocess, "check_output", return_value=output):
            found = recovery.registered_services()
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0]["pid"], None)
        self.assertTrue(all(r["command"].startswith("resource-service:") for r in found))

    def test_composition_checks_services_at_gate_and_monitor_and_restores_every_dependency(self):
        original = (base.ORDER, base.run_resource_gate, base.activity, base.run_bounded)
        with patch.object(recovery, "registered_services", return_value=[{"pid": 1}]), recovery.configured():
            self.assertEqual(base.ORDER, original[0][2:])
            with self.assertRaisesRegex(ValueError, "consumer service"):
                base.activity(None, "model", [])
        self.assertEqual((base.ORDER, base.run_resource_gate, base.activity, base.run_bounded), original)

    def test_child_worker_uses_the_same_recovery_adapter(self):
        with patch.object(base, "run_bounded", return_value={"passed": True}) as bounded:
            with recovery.configured():
                base.run_bounded(["python", "-m", "local_llm_benchmark.qwen_core_calibration", "worker"], "d")
        self.assertEqual(bounded.call_args.args[0][2], "local_llm_benchmark.qwen_core_calibration_recovery")

    def test_recovery_preserves_prior_evidence_and_declares_every_additional_attempt(self):
        from tests.test_qwen_core_calibration import QwenCalibrationTests
        with tempfile.TemporaryDirectory(dir=base.ROOT/"results/agentic-dry-runs") as temporary:
            prior = Path(temporary)/"prior"
            prior.mkdir()
            QwenCalibrationTests().preparation(prior)
            (prior/"render-source-review.json").write_text('{"source_sha256": {}}')
            (prior/"tokenizer-runtime-verification.json").write_text('{}')
            for trial in ("t01", "t02"):
                output = prior/"trials"/trial
                output.mkdir(parents=True)
                (output/"result.json").write_text('{"qualified": true}')
            output = prior/"trials/t03"
            (output/"watchdog").mkdir(parents=True)
            (output/"watchdog/watchdog.json").write_text('{"monitor_error": {"type": "ValueError"}}')
            (output/"postflight.json").write_text('{"before": {"models": [{"name": "nomic-fixture"}]}}')
            (prior/"progress.json").write_text('{"status": "stopped"}')
            frozen = {str(p.relative_to(prior)): base.sha(p) for p in prior.rglob("*") if p.is_file()}
            (prior/"execution-frozen.json").write_text(json.dumps({
                "plan_sha256": base.sha(prior/"plan.json"), "artifacts_sha256": frozen}))
            result = recovery.prepare(Path(temporary)/"recovery", prior)
            self.assertEqual(result["maximum_new_model_requests"], 36)
            self.assertEqual(result["maximum_combined_attempts"], 39)
            plan = base.load(Path(temporary)/"recovery/plan.json")
            self.assertEqual(len(plan["trials"]), 6)
            self.assertEqual(sum(t["maximum_model_requests"] for t in plan["trials"]), 36)
            self.assertFalse(plan["protocol_amendment"]["further_automatic_recovery"])
            for name, digest in frozen.items():
                self.assertEqual(base.sha(prior/name), digest)


if __name__ == "__main__":
    unittest.main()
