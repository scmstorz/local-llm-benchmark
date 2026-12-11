"""Flint's new profile/history through real installed lifecycles; zero inference.

The frozen historical lifecycle fixture is retained separately. This variant
qualifies the prospective262K/boolean-thinking/Mini-history composition.
"""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import core_comparison_run as run
from local_llm_benchmark import core_comparison_cells as cells
from local_llm_benchmark import flint_suite_runtime as runtime
from local_llm_benchmark import flint_suite as suite
from local_llm_benchmark.core_model_profiles import condition
from local_llm_benchmark.core_profile import ProfileBinding,ProfileSession,activate
from local_llm_benchmark.core_profile_gateway import CoreProfileGateway
from local_llm_benchmark.ollama import OllamaClient
from tests.test_core_profile import FixtureBackend,admission
from tests.test_coding import REFERENCE_ASYNC_CACHE_RESPONSE


@unittest.skipUnless(os.environ.get('CORE_COMPARISON_CLI_QUALIFICATION')=='1',
                     'Opt in to installed lifecycle/Sandbox qualification; synthetic responses, zero model calls')
class FlintLifecycleTests(unittest.TestCase):
    def test_thirteen_system_lifecycles_including_real_cli_and_verifier_boundaries(self):
        cases=suite.read(suite.HISTORICAL/'program-v1/catalog.json')['cases']
        rows=suite.read(suite.HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions']
        matrix=suite.suite_cells(rows,cases,runtime.REGISTRY)
        profile=run.infra.load(runtime.REGISTRY)['profiles'][0]
        observations=[]
        for system in sorted(run.SYSTEMS):
            cell=next(c for c in matrix if c['system']==system and c['model']==profile['model']
                      and (c['family']!='coding' or 'async-cache' in c['case_id']))
            case=run.infra.load(run.ROOT/cell['case_path'])
            report=None
            if cell['family'] in {'log_investigation','multi_format_documents'}:
                report=run.infra.load(run.ROOT/case['verification']['reference_report_path'])
            if system=='direct-coding':answers=[{'content':REFERENCE_ASYNC_CACHE_RESPONSE}]
            elif system=='mini-coding':
                from local_llm_benchmark.coding import load_coding_case,parse_candidate_artifact
                loaded=load_coding_case(run.ROOT,Path(cell['case_path']));file=parse_candidate_artifact(REFERENCE_ASYNC_CACHE_RESPONSE,loaded['artifact_contract'])['files'][0]
                answers=[{'content':json.dumps(x),'thinking':'Exact fixture reasoning\n'} for x in [{'action':'write_file','path':file['path'],'content':file['content']},{'action':'run_public_tests'},{'action':'finish','summary':'Fixture code and tests completed'}]]
            elif system.startswith('mini-'):
                answers=[{'content':json.dumps({'action':'finish_report','report':report})}]
            elif system in {'pi-coding','mirror','vibe'}:
                tool='read_file' if system=='vibe' else 'read';key='path' if system=='pi-coding' else 'file_path'
                answers=[{'content':'','thinking':'Fixture file-read reasoning','tool_calls':[{'id':'fixture-read','type':'function','function':{'name':tool,'arguments':{key:'src/async-cache.mjs'}}}]},{'content':'Fixture completion; no code edit.'}]
            elif system=='pi-supplier':
                answers=[{'content':'','thinking':'Fixture structured report','tool_calls':[{'id':'fixture-finish','type':'function','function':{'name':'finish_report','arguments':{'report':report}}}]},{'content':'Done.'}]
            elif report is not None:answers=[{'content':json.dumps(report)}]
            else:answers=[{'content':'Dies ist eine künstliche Antwort für die Offline-Prüfung der Ablaufsteuerung.'}]
            with self.subTest(system=system),tempfile.TemporaryDirectory(dir=run.ROOT/'results') as d:
                output=Path(d);c=condition(profile['profile_id'],num_ctx=262144,num_predict=262143,seed=42,registry_path=runtime.REGISTRY)
                cell={**cell,'condition':c};b=ProfileBinding(c,registry_path=runtime.REGISTRY);backend=FixtureBackend(b,answers)
                def metadata(client,method,path,payload=None):
                    if path=='/api/version':return backend.version()
                    if path=='/api/tags':return backend.list_models()
                    if path=='/api/show':return backend.show_model(payload['model'])
                    if path=='/api/ps':return {'models':[]}
                    if path=='/api/generate' and payload.get('keep_alive')==0:return {'done':True}
                    raise AssertionError('Unexpected metadata/control endpoint: '+path)
                def external_gate(root,path,invocation,permission):
                    authorization=run.infra.load(permission)
                    self.assertEqual(authorization['run_manifest_sha256'],run.infra.sha(path/'run.json'))
                    self.assertEqual(authorization['master_authorization']['study_plan_sha256'],'offline-fixture-only')
                    return {'passed':True,'fixture_admission':True}
                from local_llm_benchmark import external_cli
                with patch.object(OllamaClient,'_request_json',metadata),patch.object(external_cli,'_live_gate',external_gate):
                    with CoreProfileGateway(b,directory=output/'wire',backend=backend,admission=admission(b),deadline=time.monotonic()+90) as gateway:
                        with runtime.lifecycle(b,gateway),cells.test_runtime_selection(),cells.sandbox_metadata_probe():
                            with cells.coding_containment(output/'candidate-tests',cell['case_path']) if cell['family']=='coding' else nullcontext():
                                result=cells.dispatch(cell,output,deadline=gateway.deadline,authorization={'study_plan_sha256':'offline-fixture-only'},gate={'passed':True},resource_gate={'empty_state_observation_seconds':30,'blocking_process_rules':[{'pattern':'fixture','rule_id':'fixture'}]},maximum_steps=20)
                normalized=cells.outcome(cell,result,output)
                self.assertTrue(backend.requests,{'system':system,'result':result})
                self.assertTrue(all(x['think'] is True and x['options']['num_ctx']==262144 for x in backend.requests))
                if system=='mini-coding':
                    replay=[m for m in backend.requests[1]['messages'] if m['role']=='assistant']
                    self.assertEqual(replay[-1]['thinking'],'Exact fixture reasoning\n')
                if system in {'direct-coding','mini-coding'}:self.assertTrue(normalized['deterministic_verified_success'],normalized)
                if system in {'pi-coding','mirror','vibe'}:self.assertFalse(normalized['deterministic_verified_success'])
                if system.endswith('supplier'):
                    record=run.infra.load(Path(normalized['record_path']))
                    self.assertEqual(record['verification']['verifier_version'],'2.1.0')
                    self.assertEqual(record['normalized_metrics']['version'],'0.2.0')
                self.assertTrue(all(e['status']=='complete' for e in run.infra.load(output/'wire/journal.json')))
                observations.append({'system':system,'requests':len(backend.requests),'task_status':normalized['task_status'],'deterministic_success':normalized['deterministic_verified_success'],'fixture_model':profile['model']})
        self.assertEqual(len(observations),13)
        path=os.environ.get('CORE_COMPARISON_OFFLINE_REPORT')
        if path:
            from local_llm_benchmark.calibration_run import once
            once(Path(path),{'live_model_generations':0,'metadata_operations':'stubbed; no Ollama access','installed_cli_execution':True,'observations':observations})


if __name__=='__main__':unittest.main()
