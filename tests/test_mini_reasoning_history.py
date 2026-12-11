from __future__ import annotations

import json
from contextlib import nullcontext as _unchanged
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import mini_reasoning_history as h
from local_llm_benchmark import mini_v03_adapter as coding
from local_llm_benchmark import log_incident_mini_v05 as logs
from local_llm_benchmark import multi_format_mini as documents
from local_llm_benchmark.runner import load_json, sha256_file
from tests.test_mini_v03_adapter import configure_client, PHP_CASE, stream

ROOT = Path(__file__).resolve().parents[1]
THINKING = '  Prüfe die Quelle.\n{"action":"finish","summary":"kein Werkzeug"}\n\n'


def response(action, thinking=THINKING):
    events = stream(json.dumps(action, ensure_ascii=False))
    events.insert(0, {"message": {"role": "assistant", "thinking": thinking[:7]}, "done": False})
    events[1]["message"]["thinking"] = thinking[7:]
    return events


class MiniReasoningHistoryTests(unittest.TestCase):
    def test_exact_whitespace_unicode_and_action_looking_thought_stay_separate(self):
        message = h.assistant_from_events(response({"action": "read_file", "path": "probe.txt"}))
        self.assertEqual(message["thinking"], THINKING)
        self.assertEqual(json.loads(message["content"])["action"], "read_file")

    def test_empty_thinking_does_not_invent_a_field(self):
        self.assertEqual(h.assistant_from_events(stream('ok')), {"role": "assistant", "content": "ok"})

    def test_incomplete_failed_trailing_and_nontext_streams_are_rejected(self):
        for events in [stream('ok')[:-1], [*stream('ok'), {}], [{"error": "failed"}],
                       [{"message": {"thinking": 7}, "done": True}],
                       [{"message": {"role": "user"}, "done": True}],
                       [{"message": [], "done": True}]]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                h.assistant_from_events(events)

    def exercise(self, module, start, call, step, action, *, enabled=True, tamper=False):
        with tempfile.TemporaryDirectory(dir=ROOT/'results') as temporary:
            context = h.configured() if enabled else _unchanged()
            with context:
                run = Path(start(Path(temporary))["run_dir"])
                with patch.object(module, 'OllamaClient') as client_type:
                    configure_client(client_type.return_value, [response(action), response(action)])
                    call(ROOT, run)
                    if tamper:
                        record = load_json(run/'run.json')
                        (run/record['turns'][0]['stream']).write_text('tampered')
                        with self.assertRaisesRegex(Exception, 'hash mismatch'):
                            step(ROOT, run)
                        return
                    observation = step(ROOT, run)['observation']
                    self.assertTrue(observation['ok'])
                    record = load_json(run/'run.json')
                    messages = json.loads((run/record['artifacts']['messages']).read_text())
                    queued = load_json(run/record['artifacts']['pending_request'])
                    self.assertEqual(queued['messages'], messages)
                    self.assertEqual(sha256_file(run/record['artifacts']['messages']), record['artifacts']['messages_sha256'])
                    self.assertEqual(sha256_file(run/record['artifacts']['pending_request']), record['artifacts']['pending_request_sha256'])
                    if enabled:
                        self.assertEqual(record['mini_history_policy']['policy_id'], h.POLICY_ID)
                        self.assertEqual(messages[-2]['thinking'], THINKING)
                        self.assertEqual(record['turns'][0]['history_replay']['thinking_characters'], len(THINKING))
                    else:
                        self.assertNotIn('thinking', messages[-2])
                        self.assertNotIn('mini_history_policy', record)
                    # The next REAL caller reads the queued artifact; the
                    # gateway is not involved in reconstructing the history.
                    call(ROOT, run)
                    actual = client_type.return_value.stream_chat.call_args_list[1].args[0]
                    self.assertEqual(actual['messages'], messages)
                    # A second action must retain the first thinking field.
                    step(ROOT, run)
                    record = load_json(run/'run.json')
                    messages = json.loads((run/record['artifacts']['messages']).read_text())
                    self.assertEqual(len([m for m in messages if m.get('thinking') == THINKING]), 2 if enabled else 0)

    def coding_start(self, parent):
        return coding.start_mini_v03_run(ROOT, coding.MiniV03StartConfig(
            model='test-model:latest', case_path=PHP_CASE, results_dir=parent))

    def test_coding_actual_caller_keeps_thinking_across_two_actions(self):
        self.exercise(coding, self.coding_start, coding.call_mini_v03_model,
                      coding.step_mini_v03_action, {'action':'read_file','path':'src/CheckoutService.php'})

    def test_legacy_coding_behavior_stays_unchanged_without_opt_in(self):
        self.exercise(coding, self.coding_start, coding.call_mini_v03_model,
                      coding.step_mini_v03_action, {'action':'read_file','path':'src/CheckoutService.php'}, enabled=False)

    def test_tampered_source_stream_is_rejected(self):
        self.exercise(coding, self.coding_start, coding.call_mini_v03_model,
                      coding.step_mini_v03_action, {'action':'read_file','path':'src/CheckoutService.php'}, tamper=True)

    def test_log_caller_keeps_thinking(self):
        case = Path(logs.load_mini_log_v05_harness(ROOT)['protocol']['task_subset'][0]['case_path'])
        self.exercise(logs, lambda parent: logs.start_mini_log_v05_run(ROOT, logs.MiniLogV05StartConfig(
            model='test-model:latest', case_path=case, results_dir=parent)), logs.call_mini_log_v05_model,
            logs.step_mini_log_v05_action, {'action':'read_file','path':'logs/payment-api.log'})

    def test_document_caller_keeps_thinking_from_stream_without_separate_thinking_file(self):
        self.exercise(documents, lambda parent: documents.start_mini_multi_format_run(ROOT,
            documents.MiniMultiFormatStartConfig(model='test-model:latest', results_dir=parent)),
            documents.call_mini_multi_format_model, documents.step_mini_multi_format_action,
            {'action':'list_artifacts'})

    def test_existing_unmarked_run_is_not_silently_adopted(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'results') as temporary:
            run = Path(self.coding_start(Path(temporary))['run_dir'])
            with patch.object(coding,'OllamaClient') as client_type:
                configure_client(client_type.return_value,[response({'action':'read_file','path':'src/CheckoutService.php'})])
                coding.call_mini_v03_model(ROOT,run)
            before = {str(p.relative_to(run)):sha256_file(p) for p in run.rglob('*') if p.is_file()}
            with h.configured(), self.assertRaisesRegex(ValueError,'no legacy-run adoption'):
                coding.step_mini_v03_action(ROOT,run)
            self.assertEqual(before, {str(p.relative_to(run)):sha256_file(p) for p in run.rglob('*') if p.is_file()})

    def test_changed_policy_is_rejected_before_a_model_call(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'results') as temporary, h.configured():
            run = Path(self.coding_start(Path(temporary))['run_dir'])
            record = load_json(run/'run.json')
            record['mini_history_policy']['implementation_sha256'] = '0'*64
            (run/'run.json').write_text(json.dumps(record))
            with patch.object(coding,'OllamaClient') as client, self.assertRaisesRegex(ValueError,'policy missing or changed'):
                coding.call_mini_v03_model(ROOT,run)
            client.assert_not_called()

    def test_context_restores_all_aliases_after_error_and_rejects_nesting(self):
        originals = [(coding, coding._write_pending_request), (logs, logs._write_pending_request),
                     (documents, documents._write_pending_request)]
        with self.assertRaisesRegex(RuntimeError,'stop'):
            with h.configured():
                with self.assertRaisesRegex(ValueError,'no nesting'):
                    with h.configured():pass
                raise RuntimeError('stop')
        for module, original in originals:
            self.assertIs(module._write_pending_request, original)


if __name__ == '__main__':unittest.main()
