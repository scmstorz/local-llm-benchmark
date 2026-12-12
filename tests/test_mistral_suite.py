"""Coverage, approval, lifecycle and interruption checks; no Ollama access."""
from contextlib import contextmanager, ExitStack, nullcontext
import copy
import json
from pathlib import Path
import signal
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from local_llm_benchmark import mistral_suite as suite
from local_llm_benchmark import mistral_suite_runtime as runtime
from local_llm_benchmark import core_profile, agentic, runner
from local_llm_benchmark.mistral_profile import MistralBinding, condition


def registry(root, alias):
    values = suite.read(suite.qualification.REGISTRY)
    p = copy.deepcopy(next(p for p in values['profiles'] if p['alias'] == alias))
    p.update(ollama_version='0.40.22', template_sha256=suite.infra.hashlib.sha256(b'fixture').hexdigest(),
             parameters_sha256=suite.infra.hashlib.sha256(b'').hexdigest())
    path = root/(alias+'.json')
    path.write_text(json.dumps({'schema_version': values['schema_version'], 'profiles': [p]}))
    return path


def coverage():
    cases = []
    for i in range(25):
        systems = ['direct-text'] if i < 17 else ['direct-coding', 'mini-coding', 'pi-coding', 'mirror', 'vibe'] if i < 20 else ['mini-log', 'pi-log'] if i < 24 else ['mini-rollout', 'pi-rollout', 'canonical-rollout']
        cases.append({'case_id': f'case-{i}', 'case_path': f'case-{i}.json', 'case_sha256': 'fixture',
                      'family': 'coding' if 17 <= i < 20 else 'fixture', 'systems': systems})
    rows = []
    for rep, seed in [(1, 42), (2, 314159)]:
        for case in cases:
            for system in case['systems']:
                rows.append({**{k: case[k] for k in ('case_id', 'case_path', 'case_sha256', 'family')},
                             'position_id': f'p{len(rows)+1:03d}', 'model': 'qwen3.8:27b-mlx', 'system': system,
                             'repetition': rep, 'seed': seed, 'block': len(rows)+1, 'comparison_block': 'fixture'})
    return cases, rows


class MistralSuiteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.registries = {a: registry(self.root, a) for a in suite.ALIASES}

    def test_exact_172_coverage_and_counterbalanced_adjacent_models(self):
        cases, rows = coverage(); cells = suite.suite_cells(rows, cases, self.registries)
        self.assertEqual(len(cells), 172)
        self.assertEqual(len({(c['model'], c['case_id'], c['system'], c['seed']) for c in cells}), 172)
        for alias in suite.ALIASES:
            selected = [c for c in cells if c['alias'] == alias]
            self.assertEqual(len(selected), 86)
            self.assertEqual(len({c['case_id'] for c in selected}), 25)
            self.assertEqual(len({(c['case_id'], c['system']) for c in selected}), 43)
        for a, b in zip(cells[::2], cells[1::2]):
            self.assertEqual((a['case_id'], a['system'], a['seed']), (b['case_id'], b['system'], b['seed']))
            self.assertEqual(a['alias'], 'small32' if a['seed'] == 42 else 'ministral_reasoning')
            self.assertNotEqual(a['model'], b['model'])
            self.assertEqual(a['condition']['limits']['num_ctx'], 131072)
            self.assertNotIn('think', a['condition']['candidate'])
            self.assertNotIn('selected_source', a)
        with self.assertRaises(ValueError): suite.suite_cells(rows[:-1], cases, self.registries)
        with self.assertRaises(ValueError): suite.suite_cells(rows, cases, {'small32': self.registries['small32']})

    def test_scoped_overlay_preserves_real_profiles_and_sets_pi_before_hashing(self):
        for alias in suite.ALIASES:
            b = MistralBinding(condition(self.registries[alias]), registry_path=self.registries[alias])
            original = core_profile.protocol_overlay, runner.write_json, agentic._write_pending_request
            class Gateway:
                origin = 'http://127.0.0.1:18789'; deadline = time.monotonic()+90
            with self.assertRaisesRegex(RuntimeError, 'fixture'):
                with runtime.lifecycle(b, Gateway()):
                    from local_llm_benchmark import mini_v03_adapter as mini
                    loaded = mini.load_mini_v03_harness(suite.ROOT)
                    self.assertEqual(loaded['protocol']['inference_defaults']['num_ctx'], 131072)
                    self.assertNotIn('think', b.profile)
                    native, _ = b.prepare({'model': b.profile['model'], 'messages': [], 'think': False}, api='native')
                    self.assertNotIn('think', native)
                    models = {'providers': {'ollama': {'models': [{'id': b.profile['model'], 'reasoning': False}]}}}
                    invocation = {'argv': ['--model', b.profile['model'], '--thinking', 'off']}
                    runner.write_json(self.root/'models.json', models)
                    runner.write_json(self.root/'pi-invocation.json', invocation)
                    reasoning = alias == 'ministral_reasoning'
                    self.assertEqual(suite.read(self.root/'models.json')['providers']['ollama']['models'][0]['reasoning'], reasoning)
                    self.assertEqual(suite.read(self.root/'pi-invocation.json')['argv'][-1], 'high' if reasoning else 'off')
                    self.assertFalse(models['providers']['ollama']['models'][0]['reasoning'])
                    self.assertIsNot(agentic._write_pending_request, original[2])
                    raise RuntimeError('fixture')
            self.assertEqual((core_profile.protocol_overlay, runner.write_json, agentic._write_pending_request), original)
            self.assertIsNone(core_profile.active())

    def test_explicit_final_profiles_and_preserved_failure_decision_required(self):
        plan = {'profiles_sha256': {'small32': 'a', 'ministral_reasoning': 'b'},
                'evaluation_sha256': 'e', 'technical_admission_sha256': 't'}
        (self.root/'plan.json').write_text(json.dumps(plan))
        (self.root/'PLAN.md').write_text('Concrete reviewed scope')
        receipt = {'schema_version': 'mistral-suite-owner-authorization-v1', 'execution_authorized': True,
                   'study_plan_sha256': 'digest', **plan, 'performance_profiles_accepted': True,
                   'working_vibe_interface_with_preserved_strict_failure_accepted': True,
                   'strict_probe_success_waived': False, 'benchmark_task_contracts_unchanged': True,
                   'review_sha256': suite.infra.sha(self.root/'PLAN.md'),
                   'owner_instruction': 'owner selected these exact measured profiles'}
        (self.root/'authorization.json').write_text(json.dumps(receipt))
        self.assertEqual(suite.authorization(self.root, 'digest'), receipt)
        for key, value in [('performance_profiles_accepted', False), ('execution_authorized', False),
                           ('working_vibe_interface_with_preserved_strict_failure_accepted', False),
                           ('strict_probe_success_waived', True), ('benchmark_task_contracts_unchanged', False),
                           ('profiles_sha256', {'small32': 'changed'}), ('study_plan_sha256', 'changed')]:
            with self.subTest(key=key):
                (self.root/'authorization.json').write_text(json.dumps({**receipt, key: value}))
                with self.assertRaises(ValueError): suite.authorization(self.root, 'digest')

    def test_unapproved_preparation_cannot_load_or_start_a_model(self):
        with patch.object(suite, 'verify', return_value={}), patch.object(suite, 'LocalClient') as client:
            with self.assertRaises(FileNotFoundError): suite.execute(self.root, 'unapproved')
            client.assert_not_called()
        self.assertFalse((self.root/'executions').exists())

    def test_worker_rejects_duplicate_or_unadmitted_position_before_backend(self):
        plan = {'cells': [{'cell_id': 'm001', 'case_id': 'fixture', 'model': 'fixture', 'system': 'direct-text'}]}
        cell = self.root/'cells/m001'; cell.mkdir(parents=True)
        with patch.object(suite, 'verify', return_value=plan), patch.object(suite, 'authorization', return_value={}), patch.object(suite.qualification, 'MistralBackend') as backend:
            with self.assertRaisesRegex(ValueError, 'Controller admission'): suite.worker(self.root, 'digest', 'm001')
            (cell/'cell-frozen.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Never repeat'): suite.worker(self.root, 'digest', 'm001')
            (cell/'cell-frozen.json').unlink(); (cell/'resource-gate.json').write_text('{}')
            (cell/'worker-started.json').write_text('{}')
            with self.assertRaises(FileExistsError): suite.worker(self.root, 'digest', 'm001')
            backend.assert_not_called()

    def test_offline_admission_requires_both_profiles_every_system_and_practical_case(self):
        cases = [{'case_id': 'practical-a', 'family': 'practical_text'}, {'case_id': 'practical-b', 'family': 'practical_text'}]
        rows = []
        for alias in suite.ALIASES:
            rows += [{'alias': alias, 'system': s, 'case_id': 'fixture', 'fixture_requests': 1} for s in suite.old.SYSTEMS]
            rows += [{'alias': alias, 'system': 'direct-practical', 'case_id': c['case_id'], 'fixture_requests': 1} for c in cases]
        value = {'real_model_generations': 0, 'installed_cli_execution': True,
                 'real_ollama_generation_guard': 'forbidden', 'observations': rows}
        path = self.root/'offline.json'; path.write_text(json.dumps(value))
        self.assertEqual(len(suite.offline_admission(path, cases)['observations']), 30)
        path.write_text(json.dumps({**value, 'observations': rows[:-1]}))
        with self.assertRaises(ValueError): suite.offline_admission(path, cases)
        path.write_text(json.dumps({**value, 'real_model_generations': 1}))
        with self.assertRaises(ValueError): suite.offline_admission(path, cases)

    @contextmanager
    def controller(self, *, pause=False, pressure=1, interrupt=False, foreign=False, task_failed=False):
        cs = []
        for i, alias in enumerate(['small32', 'ministral_reasoning', 'small32']):
            c = condition(self.registries[alias]); cs.append({'cell_id': f'm{i+1:03d}', 'case_id': 'fixture',
                'system': 'direct-text', 'model': c['candidate']['model'], 'condition': c})
        plan = {'cells': cs, 'python': 'fixture-python', 'mode': 'suite', 'resource_gate': {'blocking_process_rules': []}}
        client = Mock(); client.list_running_models.return_value = {'models': [{'name': 'foreign', 'digest': 'foreign'}]} if foreign else {'models': []}
        calls, gates = [], []
        def gate(value, **kwargs): gates.append(value['deployment']['name']); return {'passed': True}
        def bounded(argv, output, **kwargs):
            output.mkdir(); kwargs['monitor'](); cell = output.parent; calls.append(cell.name)
            if interrupt and len(calls) == 1: signal.raise_signal(signal.SIGTERM)
            suite.once(cell/'result.json', {'status': 'complete', 'task_status': 'failed' if task_failed else 'complete'})
            if pause and len(calls) == 1: suite.once(self.root/'pause-after-cell.json', {'owner_requested': True})
            return {'cleanup_finished': True, 'monitor_error': None, 'timed_out': False, 'returncode': 0}
        with ExitStack() as stack:
            for name, value in [('verify', lambda *a: plan), ('authorization', lambda *a: {}),
                                ('LocalClient', lambda *a: client), ('registered_services', lambda: [])]:
                stack.enter_context(patch.object(suite, name, value))
            stack.enter_context(patch.object(suite.subprocess, 'check_output', return_value=''))
            stack.enter_context(patch.object(suite.subprocess, 'Popen', return_value=Mock()))
            stack.enter_context(patch.object(suite.qualification, 'host_memory', return_value={'pressure_level': pressure}))
            stack.enter_context(patch.object(suite.infra, 'run_resource_gate', gate))
            stack.enter_context(patch.object(suite.infra, 'tree_watchdog', nullcontext))
            stack.enter_context(patch.object(suite.infra.workflow_watchdog, 'run_bounded', bounded))
            stack.enter_context(patch.object(suite, 'StatusMonitor', return_value=lambda *a: {}))
            yield calls, gates, client

    def test_boundary_pause_resume_cross_model_order_and_tamper(self):
        with self.controller(pause=True) as (calls, gates, _):
            first = suite.execute(self.root, 'fixture')
            self.assertEqual(first['status'], 'paused'); self.assertEqual(calls, ['m001'])
            self.assertEqual(suite.read(self.root/'executions/epoch-001/stop-reason.json')['code'], 'owner_pause')
            suite.execute(self.root, 'fixture', resume=True)
            self.assertEqual(calls, ['m001', 'm002', 'm003'])
            self.assertNotEqual(gates[0], gates[1]); self.assertEqual(gates[0], gates[2])
            (self.root/'cells/m001/result.json').write_text('{}')
            with self.assertRaises(ValueError): suite.execute(self.root, 'fixture', resume=True)

    def test_pressure_stop_consumes_no_position(self):
        with self.controller(pressure=2) as (calls, _, _):
            result = suite.execute(self.root, 'fixture')
            self.assertEqual(result['stop_reason']['code'], 'memory_pressure'); self.assertEqual(calls, [])
            self.assertEqual(suite.old.existing_cells(self.root), {})

    def test_urgent_pause_preserves_started_position_and_never_repeats(self):
        with self.controller(interrupt=True) as (calls, _, _):
            result = suite.execute(self.root, 'fixture'); self.assertEqual(result['status'], 'paused')
            self.assertEqual(suite.old.existing_cells(self.root)['m001']['result']['status'], 'interrupted')
            suite.execute(self.root, 'fixture', resume=True)
            self.assertEqual(calls, ['m001', 'm002', 'm003'])

    def test_foreign_model_is_never_unloaded(self):
        with self.controller(foreign=True) as (calls, _, client):
            result = suite.execute(self.root, 'fixture')
            self.assertEqual(result['stop_reason']['code'], 'cleanup_failed')
            self.assertEqual(calls, ['m001']); client.unload_model.assert_not_called()

    def test_task_failure_does_not_stop_the_other_model(self):
        with self.controller(task_failed=True) as (calls, _, _):
            result = suite.execute(self.root, 'fixture')
            self.assertEqual(result['status'], 'generation_complete_pending_semantic_review')
            self.assertEqual(calls, ['m001', 'm002', 'm003'])


if __name__ == '__main__': unittest.main()
