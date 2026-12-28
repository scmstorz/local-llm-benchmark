"""Exercise the actual Qwen 4 workers with installed CLIs and synthetic answers."""
import copy
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import external_cli
from local_llm_benchmark import qwen4_suite as suite
from local_llm_benchmark.ollama import OllamaClient
from tests.test_mistral_suite_lifecycles import MistralFixtureBackend
from tests.test_core_profile import FixtureBackend
from tests.test_ripple_suite_lifecycles import replies


class QwenFixture(MistralFixtureBackend):
    show_model = FixtureBackend.show_model

    def render(self, request):
        return {'model':suite.MODEL, '_debug_info':{'rendered_template':'fixture'}}

    def count(self, prompt):
        return 10

    @property
    def generations(self):
        return len(self.requests)


@unittest.skipUnless(os.environ.get('QWEN4_OFFLINE_REGISTRY'), 'Requires installed CLI fixtures and Qwen profile')
class QwenInstalledTests(unittest.TestCase):
    def test_worker_lifecycles(self):
        registry = Path(os.environ['QWEN4_OFFLINE_REGISTRY'])
        cases = suite.read(suite.HISTORICAL/'program-v1/catalog.json')['cases']
        rows = suite.read(suite.HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions']
        matrix = suite.suite_cells(rows, cases, registry)
        selected = [next(c for c in matrix if c['system']==system and
                         (c['family']!='coding' or 'async-cache' in c['case_id'])) for system in sorted(suite.core.SYSTEMS)]
        selected += [next(c for c in matrix if c['case_id']==case['case_id'])
                     for case in cases if case['family']=='practical_text']
        identities = {h:suite.cli_identity(h) for h in ('pi','mirror','vibe')}
        original = OllamaClient.stream_chat
        observations = []

        def guarded(client,payload):
            if client.host.rstrip('/').endswith(':11434'):
                raise AssertionError('Real Ollama generation forbidden')
            yield from original(client,payload)

        def metadata(client,method,path,payload=None):
            if path == '/api/version': return backend.version()
            if path == '/api/tags': return backend.list_models()
            if path == '/api/show': return backend.show_model(payload['model'])
            if path == '/api/ps': return {'models':[]}
            if path == '/api/generate' and payload.get('keep_alive') == 0: return {'done':True}
            raise AssertionError('Unexpected endpoint '+path)

        def external_gate(root,path,invocation,permission):
            a = suite.read(permission)
            self.assertEqual(a['run_manifest_sha256'],suite.sha(path/'run.json'))
            self.assertEqual(a['master_authorization']['study_plan_sha256'],'offline-only')
            return {'passed':True,'fixture_admission':True}

        with tempfile.TemporaryDirectory(dir=suite.ROOT/'results') as name:
            d = Path(name)
            (d/'profiles.json').write_bytes(registry.read_bytes())
            plan = {'cells':selected,'tokenizers':{suite.ALIAS:{}},'identities':identities,
                    'emergency_controller_steps':20,'resource_gate':{'empty_state_observation_seconds':30,
                    'blocking_process_rules':[{'pattern':'fixture','rule_id':'fixture'}]}}
            for cell in selected:
                system = cell['system']
                output = d/'cells'/cell['cell_id']
                output.mkdir(parents=True)
                suite.once(output/'resource-gate.json', {'passed':True})
                binding = suite.ProfileBinding(cell['condition'],registry_path=registry)
                backend = QwenFixture(binding,copy.deepcopy(replies(cell)))
                backend.output = output
                with (self.subTest(system=system,case=cell['case_id']),
                      patch.object(suite,'verify',return_value=plan),
                      patch.object(suite,'authorization',return_value={'study_plan_sha256':'offline-only'}),
                      patch.object(suite.core,'StudyBackend',return_value=backend),
                      patch.object(OllamaClient,'_request_json',metadata),
                      patch.object(OllamaClient,'stream_chat',guarded),
                      patch.object(external_cli,'_live_gate',external_gate),
                      patch.dict(os.environ, {'LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC':str(time.monotonic()+90)})):
                    code = suite.worker(d,'offline-only',cell['cell_id'])
                    result = suite.read(output/'result.json')
                    self.assertEqual(code,0,result)
                    self.assertEqual(result['status'],'complete')
                    self.assertTrue(backend.requests)
                    for request in backend.requests:
                        self.assertEqual(request['think'], 'xhigh')
                        self.assertFalse(request['truncate'] or request['shift'])
                        for k, v in suite.PROFILE['sampling'].items():
                            self.assertEqual(request['options'][k], v)
                        self.assertEqual(request['options']['num_ctx'],131072)
                        self.assertEqual(request['options']['temperature'],binding.profile['sampling']['temperature'])
                        self.assertEqual(request['options']['seed'],cell['seed'])
                    if system == 'mini-coding':
                        m = [m for m in backend.requests[1]['messages'] if m['role']=='assistant'][-1]
                        self.assertEqual(m['thinking'],'Synthetic reasoning')
                    if system in {'direct-coding','mini-coding'}:
                        self.assertTrue(result['deterministic_verified_success'])
                    if system in {'pi-coding','mirror','vibe'}:
                        self.assertFalse(result['deterministic_verified_success'])
                    observations.append(dict(alias=suite.ALIAS,system=system,case_id=cell['case_id'],
                                             fixture_requests=backend.generations,task_status=result['task_status']))
        self.assertEqual(len(observations),15)
        if os.environ.get('QWEN4_OFFLINE_REPORT'):
            suite.once(Path(os.environ['QWEN4_OFFLINE_REPORT']),dict(real_model_generations=0,installed_cli_execution=True,
                real_ollama_generation_guard='forbidden',observations=observations,profile_sha256=suite.sha(registry)))
