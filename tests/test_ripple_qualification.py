from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import ripple_qualification as q


class RippleQualificationTests(unittest.TestCase):
    def test_mini_preserves_actual_reasoning_and_all_tool_checks(self):
        for emitted, replayed, read, expected in [
                (True, True, True, True), (True, False, True, False),
                (False, False, True, True), (False, False, False, False)]:
            checks = {"nonempty_first_response_thinking": emitted,
                      "exact_thinking_replay_in_second_client_request": replayed,
                      "one_real_file_read": read}
            with patch.object(q, "history_probe", return_value={"checks": checks}):
                result = q.mini_probe()
            self.assertIs(result["qualified"], expected)
            self.assertIs(result["first_response_thinking_present"], emitted)

    def test_cli_identity_drift_fails_before_backend(self):
        plan = {"trials": [{"trial_id": "r03", "kind": "pi"}], "identities": {"pi": {"version": "old"}}}
        with patch.object(q, "verify", return_value=plan), patch.object(q, "cli_identity", return_value={"version":"new"}):
            with self.assertRaisesRegex(ValueError, "CLI identity"):
                q.worker(Path("/unused"), "unused", "r03")

    def test_historical_probe_is_not_executable(self):
        with patch.object(q, "verify", return_value={"schema_version": "ripple-technical-qualification-v1"}), \
                patch.object(q.subprocess, "check_output", return_value=""), patch.object(q, "LocalClient") as client:
            with self.assertRaisesRegex(ValueError, "read-only"):
                q.execute(Path("/unused"), "unused")
            client.assert_not_called()

    def test_scoped_mini_prompt_and_session_are_restored_after_exception(self):
        old_session, old_cli, old_payload = q.base.ProfileSession, q.base.configure_cli, q.mini._request_payload
        with self.assertRaisesRegex(RuntimeError, "test-stop"):
            with q.configured_tools():
                self.assertIs(q.base.ProfileSession,q.RippleSession)
                self.assertIsNot(q.mini._request_payload,old_payload)
                raise RuntimeError("test-stop")
        self.assertIs(q.base.ProfileSession,old_session)
        self.assertIs(q.base.configure_cli,old_cli)
        self.assertIs(q.mini._request_payload,old_payload)

    def test_exact_five_probe_plan_rejects_extra_trial_or_source_drift(self):
        with tempfile.TemporaryDirectory() as temporary:
            d=Path(temporary);source=d/'source';source.write_text('fixed')
            plan={"schema_version":"ripple-technical-qualification-v1","python_version":sys.version,
                  "trial_seconds":3600,"maximum_model_requests":15,
                  "trials":[{"kind":k,"maximum_model_requests":n} for k,n in [("parity",1),("mini_json",2),("pi",4),("mirror",4),("vibe",4)]],
                  "source_sha256":{str(source):q.sha(source)}}
            (d/'plan.json').write_text(json.dumps(plan));digest=q.sha(d/'plan.json')
            self.assertEqual(len(q.verify(d,digest)['trials']),5)
            extra=copy.deepcopy(plan);extra['trials'].append(extra['trials'][-1]);(d/'plan.json').write_text(json.dumps(extra))
            with self.assertRaisesRegex(ValueError,'scope changed'):q.verify(d,q.sha(d/'plan.json'))
            (d/'plan.json').write_text(json.dumps(plan));source.write_text('changed')
            with self.assertRaisesRegex(ValueError,'source changed'):q.verify(d,q.sha(d/'plan.json'))

    def test_dirty_worktree_is_rejected_before_backend_or_generation(self):
        with patch.object(q,'verify',return_value={}),patch.object(q.subprocess,'check_output',return_value=' M tracked.py\n'),patch.object(q,'LocalClient') as client:
            with self.assertRaisesRegex(ValueError,'Commit the reviewed'):
                q.execute(Path('/unused'),'irrelevant')
            client.assert_not_called()

    def test_native_mini_receives_existing_prompt_not_a_repaired_prompt(self):
        messages=[{'role':'system','content':'old'},{'role':'user','content':'Read probe.txt'}]
        record={'deployment':{'requested_model':q.MODEL,'options':{'think':False,'keep_alive':'5m','temperature':0.,'seed':42,'num_ctx':8192,'num_predict_per_turn':1600}}}
        schema=q.read(q.mini.SCHEMA)
        with q.configured_tools():payload=q.mini._request_payload(record,messages,schema)
        self.assertEqual(payload['messages'][0]['content'],q.PROMPT.read_text().strip())
        self.assertEqual(payload['format'],schema)
        self.assertEqual(messages[0]['content'],'old')


if __name__=='__main__':unittest.main()
