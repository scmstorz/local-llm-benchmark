"""Exercise the actual Ripple workers with installed CLIs and synthetic answers."""
import copy
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import external_cli
from local_llm_benchmark import ripple_suite as suite
from local_llm_benchmark.ollama import OllamaClient
from tests.test_mistral_suite_lifecycles import MistralFixtureBackend
from tests.test_coding import REFERENCE_ASYNC_CACHE_RESPONSE


class RippleFixture(MistralFixtureBackend):
    def show_model(self, model):
        return {'renderer':'ripple','parser':'ripple','capabilities':['completion','tools','thinking'],
                'model_info':{'ricursive.context_length':1048576}}

    def render(self, request):
        return {'model':suite.MODEL, '_debug_info':{'rendered_template':'fixture'}}

    def count(self, prompt):
        return 10

    @property
    def generations(self):
        return len(self.requests)


def replies(cell):
    system = cell['system']
    report = None
    if cell['family'] in {'log_investigation','multi_format_documents'}:
        case = suite.read(suite.ROOT/cell['case_path'])
        report = suite.read(suite.ROOT/case['verification']['reference_report_path'])
    if system == 'direct-coding':
        return [{'content':REFERENCE_ASYNC_CACHE_RESPONSE}]
    if system == 'mini-coding':
        from local_llm_benchmark.coding import load_coding_case, parse_candidate_artifact
        loaded = load_coding_case(suite.ROOT, Path(cell['case_path']))
        file = parse_candidate_artifact(REFERENCE_ASYNC_CACHE_RESPONSE, loaded['artifact_contract'])['files'][0]
        return [{'content':json.dumps(x), 'thinking':'Synthetic reasoning'} for x in [
            {'action':'write_file','path':file['path'],'content':file['content']},
            {'action':'run_public_tests'}, {'action':'finish','summary':'Verified'}]]
    if system.startswith('mini-'):
        return [{'content':json.dumps({'action':'finish_report','report':report})}]
    if system in {'pi-coding','mirror','vibe'}:
        tool = 'read_file' if system == 'vibe' else 'read'
        key = {'pi-coding':'path','vibe':'filePath','mirror':'file_path'}[system]
        return [{'content':'','tool_calls':[{'id':'fixture-read','type':'function',
                  'function':{'name':tool,'arguments':{key:'src/async-cache.mjs'}}}]},
                {'content':'Synthetic completion without code edit.'}]
    if system == 'pi-supplier':
        return [{'content':'','tool_calls':[{'id':'fixture-finish','type':'function',
                 'function':{'name':'finish_report','arguments':{'report':report}}}]}, {'content':'Done.'}]
    return [{'content':json.dumps(report) if report else 'Synthetische Antwort zur Ablaufprüfung.'}]


@unittest.skipUnless(os.environ.get('RIPPLE_OFFLINE_REGISTRY'), 'Requires installed CLI fixtures and Ripple profile')
class RippleInstalledTests(unittest.TestCase):
    def test_worker_lifecycles(self):
        registry = Path(os.environ['RIPPLE_OFFLINE_REGISTRY'])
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
                binding = suite.RippleBinding(cell['condition'],registry_path=registry)
                backend = RippleFixture(binding,copy.deepcopy(replies(cell)))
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
                        self.assertNotIn('think',request)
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
        if os.environ.get('RIPPLE_OFFLINE_REPORT'):
            suite.once(Path(os.environ['RIPPLE_OFFLINE_REPORT']),dict(real_model_generations=0,installed_cli_execution=True,
                real_ollama_generation_guard='forbidden',observations=observations,profile_sha256=suite.sha(registry)))
