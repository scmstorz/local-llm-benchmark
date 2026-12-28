"""Qwen supervisor checks without model calls or access to live studies."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts import qwen4_memory_resume as recovery
from scripts import ripple_memory_resume as shared


suite = recovery.qwen4_suite
infra = suite.controller.infra


def snapshot(*pids):
    rows = {os.getpid(): dict(parent=1, group=1001, state='R')}
    rows.update({pid: dict(parent=1, group=pid, state='S') for pid in pids})
    return rows


class CleanupTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(suite, 'BASE', root))
        self.study = root / 'study'
        self.folder = self.study / 'cells/q001/watchdog'
        self.folder.mkdir(parents=True)
        self.worker = Mock(pid=900001, args=['--directory', str(self.study), '--cell', 'q001'])
        self.initial = dict(passed=False, remaining_owned_processes=[900002])
        self.enterContext(patch.object(recovery, 'POLL_SECONDS', 0))

    @contextmanager
    def simulated(self, frames):
        with (patch.object(infra, '_terminate_tree', return_value=self.initial) as original,
              patch.object(recovery.external_cli, '_process_snapshot', side_effect=frames),
              recovery.cleanup_scope(), infra.tree_watchdog()):
            yield
        original.assert_called_once_with(self.worker)

    def test_detached_survivor_exits_after_root_and_two_empty_checks(self):
        original = infra._terminate_tree
        child = snapshot(900002)
        child[900003] = dict(parent=900002, group=900003, state='R')
        with self.simulated([child, snapshot(900003), snapshot(), snapshot()]):
            result = infra.workflow_watchdog.stop_group(self.worker)
        self.assertIs(infra._terminate_tree, original)
        self.assertTrue(result['passed'])
        self.assertEqual(result['initially_remaining'], [900002])
        self.assertEqual(result['remaining_owned_processes'], [])
        self.assertFalse(self.initial['passed'])
        log = [json.loads(row) for row in (self.folder/'cleanup-recheck.jsonl').read_text().splitlines()]
        self.assertEqual([x['live'] for x in log if x['event'] == 'sample'],
                         [[900002, 900003], [900003], [], []])
        self.assertTrue(log[-1]['passed'])

    def test_one_empty_sample_then_live_pid_stops(self):
        with (self.simulated([snapshot(), snapshot(900002)]),
              patch.object(recovery.time, 'monotonic', side_effect=[0, .1, 3.1]),
              self.assertRaisesRegex(RuntimeError, 'descendants remain')):
            infra.workflow_watchdog.stop_group(self.worker)
        lines = (self.folder/'cleanup-recheck.jsonl').read_text().splitlines()
        self.assertFalse(json.loads(lines[-1])['passed'])

    def test_unavailable_os_evidence_cannot_clear_failure(self):
        with self.simulated([{}]), self.assertRaisesRegex(RuntimeError, 'Incomplete process'):
            infra.workflow_watchdog.stop_group(self.worker)

    def test_successful_first_cleanup_unchanged(self):
        self.initial = dict(passed=True, remaining_owned_processes=[])
        with self.simulated([]):
            self.assertIs(infra.workflow_watchdog.stop_group(self.worker), self.initial)
        self.assertFalse((self.folder/'cleanup-recheck.jsonl').exists())

    def test_operator_review_is_removed_before_automatic_continuation(self):
        manual_review = Mock()
        error = dict(type='ValueError', message='memory_pressure_before_trial:{"pressure_level": 2}')
        reason = dict(code='memory_pressure', explanation=error['message'], evidence=error)
        first = dict(status='stopped', cells=[], stop_reason=reason)
        second = dict(status='stopped', cells=[], stop_reason=dict(code='infrastructure_failure'))
        with (patch.object(shared, 'inspect_stop', return_value={}) as inspect,
              patch.object(shared, 'wait_for_normal'),
              patch.object(shared, 'execute_epoch', side_effect=[first, second]) as execute,
              patch.object(suite, 'read', return_value=dict(remaining_attempts=1))):
            status = shared.supervise(self.study, 'digest', 'epoch-001', Mock(),
                                      suite=suite, initial_review=manual_review)
        self.assertEqual(status, 'stopped')
        self.assertEqual(execute.call_count, 2)
        self.assertEqual([call.kwargs['initial_review'] for call in inspect.call_args_list],
                         [manual_review, manual_review, None, None])

    def test_review_only_accepts_exact_seal_and_clean_independent_checks(self):
        failure = dict(type='RuntimeError', message='Owned worker descendants remain')
        reason = dict(code='infrastructure_failure', evidence=failure, explanation=failure['message'])
        cells = [dict(cell_id='q001', decision='stop_shared_failure', launch_error=failure,
                      result=dict(status='interrupted'), watchdog=None, postflight_clean=True, stop_reason=reason)]
        error = dict(type='ValueError', message='memory_pressure_during_trial:{"pressure_level": 2}')
        watch = dict(owned_process_group=900001, cleanup_finished=True, timed_out=False, monitor_error=error,
                     cleanup=[dict(reason='final', result=dict(passed=True, remaining_owned_processes=[]))])
        suite.once(self.folder/'watchdog.json', watch)
        suite.once(self.folder.parent/'postflight.json', dict(clean=True, after=dict(models=[])))
        frozen = self.study/'execution-frozen.json'
        suite.once(frozen, dict(artifacts_sha256={str(p.relative_to(self.study)): suite.sha(p)
                                                 for p in self.folder.parent.rglob('*') if p.is_file()}))
        args = (self.study, frozen, reason, cells)
        review = recovery.reviewed_cleanup(suite.sha(frozen))
        self.assertFalse(shared.memory_stop(reason, cells))
        self.assertFalse(recovery.reviewed_cleanup('different')(*args))
        with (patch.object(recovery.external_cli, '_process_snapshot', return_value=snapshot()) as ps,
              patch.object(suite.technical, 'processes', return_value=[]) as consumers):
            self.assertTrue(review(*args))
            ps.return_value = snapshot(900001)
            self.assertFalse(review(*args))
            ps.return_value = snapshot()
            consumers.return_value = [dict(command='/bin/vibe run')]
            self.assertFalse(review(*args))
            consumers.return_value = []
            cells[0]['postflight_clean'] = False
            self.assertFalse(review(*args))
