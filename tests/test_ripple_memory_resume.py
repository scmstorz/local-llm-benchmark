"""Memory recovery with simulated pressure, clocks and workers. No model calls."""
from contextlib import nullcontext
import json
from pathlib import Path
import signal
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts import qwen4_memory_resume, ripple_memory_resume as resume


class RecoveryTests(unittest.TestCase):
    suite = resume.suite
    entry_point = resume
    ids = ('r001', 'r002', 'r003')

    def setUp(self):
        self.controller = self.suite.controller
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.study = self.root / 'study'
        self.study.mkdir()
        receipt = self.root / 'owner-measured-profile-001.json'
        self.suite.once(receipt, {})
        self.auth = dict(owner_receipt_sha256=self.suite.sha(receipt))
        candidate = dict(model='fixture', model_digest='digest', ollama_version='0.40.22')
        self.plan = dict(mode='suite', python='python', resource_gate={'blocking_process_rules': []},
                         cells=[dict(cell_id=cell_id, system='fixture', condition=dict(candidate=candidate))
                                for cell_id in self.ids])
        self.client = Mock()
        self.client.version.return_value = self.suite.RUNTIME
        self.client.list_running_models.return_value = {'models': []}
        self.gate = Mock(return_value={})
        self.seconds = 0
        self.clock = Mock()
        self.clock.monotonic.side_effect = self.clock.time.side_effect = lambda: self.seconds
        self.clock.sleep.side_effect = self.advance
        self.calls = []
        self.events = []
        self.pressure = 1
        self.interrupt = set()
        for module, name, value in [
                (resume, 'time', self.clock), (self.suite, 'verify', lambda *_: self.plan),
                (self.suite, 'authorization', lambda *_: self.auth),
                (self.controller.subprocess, 'check_output', lambda *a, **k: ''),
                (self.controller.subprocess, 'Popen', Mock()),
                (self.controller, 'LocalClient', lambda *_: self.client),
                (self.suite, 'LocalClient', lambda *_: self.client),
                (self.suite.technical, 'host_memory', lambda: dict(pressure_level=self.pressure)),
                (self.suite.technical, 'registered_services', lambda: []),
                (self.controller.infra, 'run_resource_gate', self.gate),
                (self.controller.infra, 'tree_watchdog', nullcontext),
                (self.controller.infra.workflow_watchdog, 'run_bounded', self.worker)]:
            self.enterContext(patch.object(module, name, value))

    def advance(self, seconds):
        self.seconds += seconds

    def log(self, event, **data):
        self.events.append((event, data))

    def worker(self, argv, output, **kwargs):
        self.assertIn(self.suite.MODULE, argv)
        cell = output.parent.name
        self.calls.append(cell)
        watch = dict(cleanup_finished=True, timed_out=False, monitor_error=None, returncode=0)
        if cell in self.interrupt:
            watch.update(returncode=-15, monitor_error=dict(
                type='ValueError', message='memory_pressure_during_trial:{"pressure_level": 2}'))
        else:
            self.suite.once(output.parent / 'result.json', dict(status='complete'))
        return watch

    def stop_before_trial(self):
        self.pressure = 2
        result = self.suite.execute(self.study, 'fixture')
        self.assertEqual(result['stop_reason']['code'], 'memory_pressure')
        self.pressure = 1

    def supervise(self):
        return resume.supervise(self.study, 'fixture', 'epoch-001', self.log, suite=self.suite)

    def request_pause(self, *args, **kwargs):
        self.suite.once(self.study / 'pause-after-cell.json', {'requested': True})
        return {}

    def test_multiple_stops_never_replay_started_cells(self):
        self.stop_before_trial()
        self.interrupt = set(self.ids[:2])
        self.assertEqual(self.supervise(), 'generation_complete_pending_semantic_review')
        self.assertEqual(self.calls, list(self.ids))
        self.assertEqual(self.seconds, 3 * 180)
        self.assertEqual([row['next_unstarted_cell'] for kind, row in self.events if kind == 'resuming'],
                         self.calls)
        self.assertIs(self.controller.infra.run_resource_gate, self.gate)
        self.assertEqual(self.suite.read(self.study / 'current-status.json')['remaining_attempts'], 0)

    def test_pressure_and_sleep_both_restart_clock(self):
        def delayed(seconds):
            self.advance(seconds)
            self.pressure = 4 if self.seconds == 175 else 1
            if self.seconds == 355:
                self.advance(900)
        self.clock.sleep.side_effect = delayed
        resume.wait_for_normal(lambda: None, self.log, suite=self.suite)
        self.assertEqual(self.seconds, 355 + 900 + 180)
        self.assertEqual(sum(row['gap'] for kind, row in self.events), 1)

    def test_unknown_memory_sample_disarms(self):
        self.stop_before_trial()
        self.pressure = 0
        with self.assertRaisesRegex(ValueError, 'Unknown memory'):
            self.supervise()
        self.assertEqual(self.calls, [])

    def test_manual_request_during_wait_preserves_pause_file(self):
        self.stop_before_trial()
        self.clock.sleep.side_effect = self.request_pause
        with self.assertRaises(resume.OwnerPause):
            self.supervise()
        self.assertTrue((self.study / 'pause-after-cell.json').exists())
        self.assertEqual(self.gate.call_count, 1)

    def test_manual_request_during_gate_does_not_consume_a_cell(self):
        self.stop_before_trial()
        self.gate.side_effect = self.request_pause
        with self.assertRaises(resume.OwnerPause):
            self.supervise()
        self.assertEqual(self.calls, [])
        status = self.suite.read(self.study / 'current-status.json')
        self.assertEqual(status['stop_reason']['code'], 'owner_pause')
        self.assertEqual(status['remaining_attempts'], 3)

    def test_manual_request_racing_with_controller_archive_is_respected(self):
        self.stop_before_trial()
        original = self.controller.execute
        def raced(*args, **kwargs):
            self.request_pause()
            return original(*args, **kwargs)
        with patch.object(self.controller, 'execute', raced), self.assertRaises(resume.OwnerPause):
            self.supervise()
        self.assertEqual(self.calls, [])
        self.assertEqual(self.gate.call_count, 1)
        self.assertEqual(self.suite.read(self.study / 'current-status.json')['status'], 'paused')

    def test_boundary_pause_beats_simultaneous_memory_stop(self):
        self.stop_before_trial()
        self.interrupt = {self.ids[0]}
        def worker(*args, **kwargs):
            self.request_pause()
            return self.worker(*args, **kwargs)
        with patch.object(self.controller.infra.workflow_watchdog, 'run_bounded', worker):
            with self.assertRaises(resume.OwnerPause):
                self.supervise()
        self.assertEqual(self.calls, [self.ids[0]])
        self.assertEqual(self.seconds, 180)

    def test_unsafe_cleanup_and_other_reasons_do_not_qualify(self):
        self.interrupt = {self.ids[0]}
        result = self.suite.execute(self.study, 'fixture')
        cells, reason = result['cells'], result['stop_reason']
        self.assertTrue(resume.memory_stop(reason, cells))
        for failure in (dict(cleanup_finished=False), dict(timed_out=True), dict(final_cleanup_error='failed'),
                        dict(deadline_cleanup_error='failed'), dict(monitor_error=None)):
            self.assertFalse(resume.memory_stop(reason, [dict(cells[0], watchdog={
                **cells[0]['watchdog'], **failure})]))
        for failure in (dict(postflight_clean=False), dict(launch_error='failed'),
                        dict(result={'status': 'infrastructure_failure'})):
            self.assertFalse(resume.memory_stop(reason, [dict(cells[0], **failure)]))
        for code in ('owner_pause', 'foreign_consumer', 'infrastructure_failure', 'cleanup_failed'):
            self.assertFalse(resume.memory_stop(dict(reason, code=code), cells))

    def test_foreign_model_is_left_alone(self):
        self.stop_before_trial()
        self.client.list_running_models.return_value = {'models': [{'name': 'other'}]}
        with self.assertRaisesRegex(ValueError, 'Foreign consumer'):
            self.supervise()
        self.client.unload_model.assert_not_called()
        self.assertEqual(self.calls, [])

    def test_other_stops_and_last_cell_end_supervision(self):
        self.stop_before_trial()
        self.gate.side_effect = ValueError('blocking consumer')
        self.assertEqual(self.supervise(), 'stopped')
        self.assertEqual(self.seconds, 180)
        self.assertEqual(self.calls, [])
        with self.assertRaisesRegex(ValueError, 'isolated memory stop'):
            resume.inspect_stop(self.study, 'fixture', 'epoch-002', suite=self.suite)

    def test_last_attempt_interrupted_never_creates_empty_epoch(self):
        self.stop_before_trial()
        self.interrupt = {self.ids[2]}
        self.assertEqual(self.supervise(), 'stopped')
        self.assertEqual(self.seconds, 180)
        self.assertEqual(len(list((self.study / 'executions').iterdir())), 2)

    def test_refuse_newer_epoch_changed_evidence_or_second_controller(self):
        self.stop_before_trial()
        with resume.exclusive(self.study / 'controller.lock'), self.assertRaises(BlockingIOError):
            self.supervise()
        with self.assertRaisesRegex(ValueError, 'specified stopped epoch'):
            resume.inspect_stop(self.study, 'fixture', 'epoch-002', suite=self.suite)
        (self.study / 'executions/epoch-001/stop-reason.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Changed or escaping input'):
            self.supervise()
        self.assertEqual(self.calls, [])

    def run_cli(self):
        auth = self.study / 'authorization.json'
        self.suite.once(auth, self.auth)
        pointer = self.root / 'current-study.json'
        self.suite.once(pointer, dict(directory=str(self.study), plan_sha256='fixture',
                                 authorization_sha256=self.suite.sha(auth)))
        args = ['resume', '--directory', str(self.study), '--plan-sha256', 'fixture',
                '--from-epoch', 'epoch-001']
        with patch.object(self.suite, 'BASE', self.root), patch.object(resume.sys, 'argv', args):
            self.assertEqual(self.entry_point.main(), 0)
        events = (self.study / 'memory-resume.jsonl').read_text().splitlines()
        return self.suite.read(pointer), [json.loads(row) for row in events]

    def test_cli_writes_transitions_and_disarms_after_completion(self):
        self.stop_before_trial()
        pointer, events = self.run_cli()
        self.assertEqual([x['event'] for x in events if x['event'] != 'sample'],
                         ['waiting_for_normal_memory', 'resuming', 'epoch_finished', 'disarmed'])
        self.assertEqual(pointer['phase'], 'generation_complete_pending_semantic_review')
        self.assertIsNone(pointer['pid'])
        self.assertFalse(pointer['automatic_memory_resume'])

    def test_signal_while_waiting_disarms_and_is_logged(self):
        self.stop_before_trial()
        self.clock.sleep.side_effect = lambda _: signal.raise_signal(signal.SIGTERM)
        pointer, events = self.run_cli()
        self.assertEqual(pointer['phase'], 'paused')
        self.assertEqual(events[-1]['reason'], 'owner_pause')
        self.assertFalse(pointer['automatic_memory_resume'])
        self.assertEqual(self.calls, [])


class Qwen4RecoveryTests(RecoveryTests):
    suite = qwen4_memory_resume.qwen4_suite
    entry_point = qwen4_memory_resume
    ids = ('q001', 'q002', 'q003')
