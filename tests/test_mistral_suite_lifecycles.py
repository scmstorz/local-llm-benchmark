"""Installed task/CLI/Sandbox lifecycles, synthetic responses, zero inference."""
from contextlib import nullcontext
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import core_comparison_cells as cells
from local_llm_benchmark import core_comparison_run as core
from local_llm_benchmark import mistral_suite as suite
from local_llm_benchmark import mistral_suite_runtime as runtime
from local_llm_benchmark.mistral_profile import MistralBinding, condition
from local_llm_benchmark.ollama import OllamaClient
from local_llm_benchmark.workflow_context import ContextAdmission
from tests.test_mistral_suite import registry
from tests.test_core_profile import FixtureBackend
from tests.test_coding import REFERENCE_ASYNC_CACHE_RESPONSE


class MistralFixtureBackend(FixtureBackend):
    def show_model(self, model):
        p = self.bound.profile
        return {'capabilities': ['completion', 'tools', 'vision'], 'thinking': None,
                'renderer': None, 'parser': None, 'template': 'fixture', 'parameters': '',
                'details': {'quantization_level': 'Q8_0'},
                'model_info': {'mistral3.context_length': p['maximum_context_tokens']}}

    def stream_chat(self, request):
        # Vibe's real tool expects an absolute filePath, unlike Pi/Mirror.
        next_message = self.messages[len(self.requests)]
        for call in next_message.get('tool_calls', []):
            if call['function']['name'] == 'read_file':
                workspace = next(self.output.glob('kernel/*/workspace'))
                call['function']['arguments']['filePath'] = str(workspace/'src/async-cache.mjs')
        yield from super().stream_chat(request)


@unittest.skipUnless(os.environ.get('CORE_COMPARISON_CLI_QUALIFICATION') == '1',
                     'Opt in to installed lifecycles/Sandbox; synthetic responses, zero model calls')
class MistralLifecycleTests(unittest.TestCase):
    def test_both_profiles_all_systems_and_both_practical_cases(self):
        cases = suite.read(suite.HISTORICAL/'program-v1/catalog.json')['cases']
        rows = suite.read(suite.HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions']
        observations = []
        original_stream = OllamaClient.stream_chat
        def guarded_stream(client, payload):
            if client.host.rstrip('/') in {'http://127.0.0.1:11434', 'http://localhost:11434'}:
                raise AssertionError('Offline fixture attempted real Ollama generation')
            yield from original_stream(client, payload)
        for alias in suite.ALIASES:
            with tempfile.TemporaryDirectory() as registry_dir:
                reg = registry(Path(registry_dir), alias)
                # The matrix requires both profiles, but the selected lifecycle
                # uses its own exact one-profile binding throughout.
                regs = {a: registry(Path(registry_dir), a) for a in suite.ALIASES}
                matrix = suite.suite_cells(rows, cases, regs)
                profile = suite.read(reg)['profiles'][0]
                selected = [next(c for c in matrix if c['system'] == s and c['alias'] == alias
                                 and (c['family'] != 'coding' or 'async-cache' in c['case_id']))
                            for s in sorted(core.SYSTEMS)]
                selected += [next(c for c in matrix if c['case_id'] == case['case_id'] and c['alias'] == alias)
                             for case in cases if case['family'] == 'practical_text']
                self.assertEqual(len(selected), 15)
                for cell in selected:
                    system = cell['system']; case = suite.read(suite.ROOT/cell['case_path'])
                    report = None
                    if cell['family'] in {'log_investigation', 'multi_format_documents'}:
                        report = suite.read(suite.ROOT/case['verification']['reference_report_path'])
                    thought = {'thinking': 'Exact synthetic reasoning\n'} if alias == 'ministral_reasoning' else {}
                    if system == 'direct-coding': answers = [{'content': REFERENCE_ASYNC_CACHE_RESPONSE, **thought}]
                    elif system == 'mini-coding':
                        from local_llm_benchmark.coding import load_coding_case, parse_candidate_artifact
                        loaded = load_coding_case(suite.ROOT, Path(cell['case_path']))
                        file = parse_candidate_artifact(REFERENCE_ASYNC_CACHE_RESPONSE, loaded['artifact_contract'])['files'][0]
                        answers = [{'content': json.dumps(x), **thought} for x in [
                            {'action': 'write_file', 'path': file['path'], 'content': file['content']},
                            {'action': 'run_public_tests'}, {'action': 'finish', 'summary': 'Synthetic code verified'}]]
                    elif system.startswith('mini-'): answers = [{'content': json.dumps({'action': 'finish_report', 'report': report}), **thought}]
                    elif system in {'pi-coding', 'mirror', 'vibe'}:
                        tool = 'read_file' if system == 'vibe' else 'read'
                        key = 'path' if system == 'pi-coding' else 'filePath' if system == 'vibe' else 'file_path'
                        answers = [{'content': '', **thought, 'tool_calls': [{'id': 'fixture-read', 'type': 'function',
                                    'function': {'name': tool, 'arguments': {key: 'src/async-cache.mjs'}}}]},
                                   {'content': 'Synthetic completion, no code edit.', **thought}]
                    elif system == 'pi-supplier':
                        answers = [{'content': '', **thought, 'tool_calls': [{'id': 'fixture-finish', 'type': 'function',
                                    'function': {'name': 'finish_report', 'arguments': {'report': report}}}]}, {'content': 'Done.', **thought}]
                    elif report is not None: answers = [{'content': json.dumps(report), **thought}]
                    else: answers = [{'content': 'Künstliche Antwort ausschließlich zur Prüfung der Ablaufsteuerung.', **thought}]
                    with self.subTest(alias=alias, system=system), tempfile.TemporaryDirectory(dir=suite.ROOT/'results') as name:
                        output = Path(name); b = MistralBinding(condition(reg), registry_path=reg)
                        backend = MistralFixtureBackend(b, copy.deepcopy(answers)); backend.output = output
                        def metadata(client, method, path, payload=None):
                            if path == '/api/version': return backend.version()
                            if path == '/api/tags': return backend.list_models()
                            if path == '/api/show': return backend.show_model(payload['model'])
                            if path == '/api/ps': return {'models': []}
                            if path == '/api/generate' and payload.get('keep_alive') == 0: return {'done': True}
                            raise AssertionError('Unexpected metadata endpoint: ' + path)
                        def external_gate(root, path, invocation, permission):
                            a = suite.read(permission)
                            self.assertEqual(a['run_manifest_sha256'], suite.infra.sha(path/'run.json'))
                            self.assertEqual(a['master_authorization']['study_plan_sha256'], 'offline-fixture-only')
                            return {'passed': True, 'fixture_admission': True}
                        from local_llm_benchmark import external_cli
                        admission = ContextAdmission(lambda r: {'model': b.profile['model'], '_debug_info': {'rendered_template': 'fixture'}},
                                                     lambda _: 10, context_tokens=131072)
                        with patch.object(OllamaClient, '_request_json', metadata), patch.object(OllamaClient, 'stream_chat', guarded_stream), patch.object(external_cli, '_live_gate', external_gate):
                            with runtime.SuiteGateway(b, directory=output/'wire', backend=backend, admission=admission,
                                                      deadline=time.monotonic()+90) as gateway:
                                with runtime.lifecycle(b, gateway), cells.test_runtime_selection(), cells.sandbox_metadata_probe():
                                    if system == 'direct-practical':
                                        normalized = runtime.practical_lifecycle(suite.ROOT, cell, output/'practical', OllamaClient(gateway.origin, 90))
                                    else:
                                        with cells.coding_containment(output/'candidate-tests', cell['case_path']) if cell['family'] == 'coding' else nullcontext():
                                            result = cells.dispatch(cell, output, deadline=gateway.deadline,
                                                authorization={'study_plan_sha256': 'offline-fixture-only'}, gate={'passed': True},
                                                resource_gate={'empty_state_observation_seconds': 30, 'blocking_process_rules': [{'pattern': 'fixture', 'rule_id': 'fixture'}]}, maximum_steps=20)
                                        normalized = cells.outcome(cell, result, output)
                        self.assertTrue(backend.requests)
                        self.assertTrue(all('think' not in r and r['options']['num_ctx'] == 131072 for r in backend.requests))
                        self.assertTrue(all(r['options']['temperature'] == profile['sampling']['temperature'] for r in backend.requests))
                        if system == 'mini-coding' and thought:
                            replay = [m for m in backend.requests[1]['messages'] if m['role'] == 'assistant'][-1]
                            self.assertEqual(replay['content'], '[THINK]Exact synthetic reasoning\n[/THINK]' + answers[0]['content'])
                        if system in {'direct-coding', 'mini-coding'}: self.assertTrue(normalized['deterministic_verified_success'], normalized)
                        if system in {'pi-coding', 'mirror', 'vibe'}: self.assertFalse(normalized['deterministic_verified_success'])
                        if system.startswith('pi-'):
                            invocation = suite.read(next((output/'kernel').glob('*/pi-invocation.json')))
                            self.assertEqual(invocation['argv'][invocation['argv'].index('--thinking')+1], 'high' if thought else 'off')
                        self.assertTrue(all(e['status'] == 'complete' for e in suite.read(output/'wire/journal.json')))
                        observations.append({'alias': alias, 'system': system, 'case_id': cell['case_id'],
                                             'fixture_requests': len(backend.requests), 'task_status': normalized['task_status']})
        self.assertEqual(len(observations), 30)
        report = os.environ.get('CORE_COMPARISON_OFFLINE_REPORT')
        if report: suite.once(Path(report), {'real_model_generations': 0, 'installed_cli_execution': True,
                                            'real_ollama_generation_guard': 'forbidden', 'observations': observations})


if __name__ == '__main__': unittest.main()
