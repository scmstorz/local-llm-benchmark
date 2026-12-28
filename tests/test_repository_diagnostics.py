"""Synthetic streams and optional comparison to the private offline receipts."""
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from scripts import flint_mini_diagnostic as probe
from scripts import repository_diagnostics as audit


class DiagnosticTests(unittest.TestCase):
    def observe(self, *events):
        client = Mock()
        client.opener.open.return_value = BytesIO(b"".join(json.dumps(e).encode() + b"\n" for e in events))
        with tempfile.TemporaryDirectory() as output:
            result = probe.replay({"model": "fixture"}, client, Path(output) / "stream", 10)
        client.opener.open.assert_called_once()
        return result

    def test_only_a_complete_json_action_is_valid(self):
        message = {"content": json.dumps({"action": "run_public_tests"})}
        self.assertEqual(self.observe({"message": message})["result"], "unexpected_output")
        done = dict(message=message, done=True, done_reason="stop")
        self.assertEqual(self.observe(done)["result"], "mini_action")
        done["message"]["tool_calls"] = [{}]
        self.assertEqual(self.observe(done)["result"], "unexpected_output")

    def test_native_call_count_and_parser_error(self):
        result = self.observe({"message": {"tool_calls": [{}] * 3}},
                              {"error": "incomplete GLM tool call: synthetic"})
        self.assertEqual((result["result"], result["native_calls"]), ("glm_parse_error", 3))
        self.assertEqual(self.observe({"error": "other"})["result"], "server_error")
        result = self.observe({"message": {"tool_calls": [{}] * 128}})
        self.assertEqual(result["result"], "diagnostic_stop")

    @unittest.skipUnless((audit.CHECKS / "transport-cli-01.json").exists(), "private probes unavailable")
    def test_summary_from_frozen_inputs(self):
        report = audit.summary()
        self.assertEqual(report, audit.load(audit.ROOT / "reports/coding/repository-diagnostics-v0.5.json"))
        self.assertFalse(report["performance_evidence"])
        self.assertEqual(len({o["input_sha256"] for o in report["mini"]}), 6)
        self.assertEqual(len(report["mini"]), 7)
        self.assertEqual(report["mini_actions_executed"], 0)
        self.assertEqual(report["vibe_total"]["denied"], 87)
        self.assertEqual(report["vibe_total"]["newly_allowed"], 62)
        self.assertNotIn("/Users/", json.dumps(report))
