import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import core_comparison_run as base
from local_llm_benchmark import core_comparison_transport as transport
from local_llm_benchmark.calibration_run import once


class DeadlinePolicyTests(unittest.TestCase):
    def fixture(self, directory):
        kernel=directory/'kernel/mirror-fixture'
        (kernel/'provider-wire').mkdir(parents=True)
        (directory/'wire').mkdir(exist_ok=True)
        once(kernel/'run.json',{'execution':{'timed_out':False,'launch_error':None,
             'returncode':0,'process_cleanup':{'passed':True}}})
        once(kernel/'verification.json',{'verified_success':True})
        inner={'sequence':1,'started_at':'2026-11-28T10:00:00Z',
               'finished_at':'2026-11-28T10:10:00.2Z','status':'transport_error','error':'BrokenPipeError'}
        once(kernel/'provider-wire/journal.json',[inner])
        for path in [kernel/'provider-wire/request-0001.json',directory/'wire/request-0001.json']:
            path.write_text('{"model":"fixture","stream":true}')
        (directory/'wire/request-0001.upstream.ndjson').write_text(json.dumps({'model':'fixture','message':{'thinking':'Synthetic reasoning'},'done':False})+'\n')
        return [{'sequence':1,'path':'/v1/chat/completions','status':'failed',
                 'error':'BrokenPipeError','profile_audit':{'fixture':True},'context_admission':{'input_tokens':10}}]

    def test_complete_signature_is_a_failed_local_limit_with_separate_code_success(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);requests=self.fixture(p)
            evidence=transport.classify(p,'mirror',requests)
            self.assertEqual(evidence['failure_domain'],'cell_local_harness_deadline')
            self.assertFalse(evidence['strict_transport_success']);self.assertTrue(evidence['artifact_verifier_success'])
            self.assertEqual(evidence['partial_token_usage'],'unknown')
            self.assertAlmostEqual(evidence['matched_requests'][0]['elapsed_seconds'],600.2)

    def test_other_systems_and_unknown_or_missing_evidence_keep_global_stop(self):
        for mutation in ['vibe','pi-coding','wrong_error','unknown_extra_failure','no_admission',
                         'early','late','provider_mismatch','different_payload','native_error','native_done','no_reasoning','bad_json','cleanup_failed']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as d:
                p=Path(d);requests=self.fixture(p);system='mirror';kernel=p/'kernel/mirror-fixture'
                if mutation in ['vibe','pi-coding']:system=mutation
                elif mutation=='wrong_error':requests[0]['error']='ValueError'
                elif mutation=='unknown_extra_failure':requests.append({'sequence':2,'status':'failed','error':'TimeoutError'})
                elif mutation=='no_admission':requests[0].pop('context_admission')
                elif mutation in ['early','late','provider_mismatch']:
                    j=base.infra.load(kernel/'provider-wire/journal.json')
                    if mutation=='early':j[0]['finished_at']='2026-11-28T10:00:10Z'
                    elif mutation=='late':j[0]['finished_at']='2026-11-28T10:20:00Z'
                    else:j[0]['error']='ConnectionResetError'
                    (kernel/'provider-wire/journal.json').write_text(json.dumps(j))
                elif mutation=='different_payload':(p/'wire/request-0001.json').write_text('{}')
                elif mutation=='cleanup_failed':
                    x=base.infra.load(kernel/'run.json');x['execution']['process_cleanup']['passed']=False;(kernel/'run.json').write_text(json.dumps(x))
                else:
                    event={'model':'fixture','message':{'thinking':'Synthetic'},'done':False}
                    if mutation=='native_error':event['error']='backend failure'
                    elif mutation=='native_done':event['done']=True
                    elif mutation=='no_reasoning':event['message']={'content':'Synthetic'}
                    (p/'wire/request-0001.upstream.ndjson').write_text('bad json' if mutation=='bad_json' else json.dumps(event)+'\n')
                self.assertIsNone(transport.classify(p,system,requests))

    def test_gateway_raises_existing_task_limit_and_preserves_raw_journal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);requests=self.fixture(p);before=copy.deepcopy(requests)
            gateway=object.__new__(transport.DeadlineAwareGateway);gateway.directory=p/'wire';gateway.requests=requests
            token=transport._SYSTEM.set('mirror')
            try:
                with patch.object(transport.CoreProfileGateway,'__exit__',return_value=None):
                    with self.assertRaises(transport.MirrorRequestDeadline):gateway.__exit__(None,None,None)
            finally:transport._SYSTEM.reset(token)
            self.assertIsInstance(transport.MirrorRequestDeadline(),base.CellLimit)
            self.assertEqual(requests,before)
            self.assertEqual(base.infra.load(p/'local-harness-deadline.json')['strict_transport_success'],False)
            watch={'cleanup_finished':True,'monitor_error':None,'returncode':0}
            self.assertEqual(base.decide({'status':'task_limit'},watch,{'clean':True}),'continue')
            self.assertEqual(base.decide({'status':'task_limit'},watch,{'clean':False}),'stop_shared_failure')

    def test_gateway_does_not_mask_a_different_exception(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);requests=self.fixture(p)
            gateway=object.__new__(transport.DeadlineAwareGateway);gateway.directory=p/'wire';gateway.requests=requests
            with patch.object(transport.CoreProfileGateway,'__exit__',return_value=None),patch.object(transport,'classify',side_effect=AssertionError('Must preserve original exception')):
                gateway.__exit__(RuntimeError,RuntimeError('fixture'),None)
            self.assertFalse((p/'local-harness-deadline.json').exists())

    def test_composition_restores_all_frozen_module_references(self):
        original=base.MODULE,base.verify,base.worker,base.CoreProfileGateway
        with self.assertRaisesRegex(RuntimeError,'fixture'):
            with transport.composed():
                self.assertEqual(base.MODULE,transport.MODULE)
                self.assertIs(base.CoreProfileGateway,transport.DeadlineAwareGateway)
                raise RuntimeError('fixture')
        self.assertEqual((base.MODULE,base.verify,base.worker,base.CoreProfileGateway),original)

    def test_original_failure_is_diagnosed_without_rescoring_or_changing_its_files(self):
        p=base.ROOT/'results/agentic-studies/profiled-core-comparison-v0.1/preparation-20261126T173838Z/cells/cell-055'
        if not (p/'cell-frozen.json').exists():self.skipTest('Private diagnostic replay unavailable')
        before=base.infra.sha(p/'cell-frozen.json');requests=base.infra.load(p/'wire/journal.json')
        evidence=transport.classify(p,'mirror',requests)
        self.assertEqual([x['sequence'] for x in evidence['matched_requests']],[3,4])
        self.assertTrue(evidence['artifact_verifier_success'])
        self.assertEqual(base.infra.load(p/'result.json')['status'],'infrastructure_failure')
        self.assertEqual(base.infra.sha(p/'cell-frozen.json'),before)
        self.assertFalse((p/'local-harness-deadline.json').exists())

    def test_whole_worker_records_task_limit_and_exits_zero_without_live_backend(self):
        from tests.test_core_profile import FixtureBackend
        from local_llm_benchmark.core_model_profiles import condition
        profile=base.infra.load(base.REGISTRY)['profiles'][0]
        with tempfile.TemporaryDirectory(dir=base.ROOT/'results') as d:
            p=Path(d);once(p/'profiles.json',base.infra.load(base.REGISTRY))
            cell=next(c for c in base.matrix()[1] if c['system']=='mirror' and c['model']==profile['model'])
            cell={**cell,'cell_id':'cell-056','condition':condition(profile['profile_id'],num_ctx=131072,num_predict=131071,seed=42,registry_path=p/'profiles.json')}
            plan={'cells':[cell],'tokenizers':{profile['model']:{}},'resource_gate':{},'emergency_controller_steps':20}
            once(p/transport.AMENDMENT,{'unstarted_cells':['cell-056']})
            auth=p/'auth.json';once(auth,{'schema_version':'core-comparison-owner-authorization-v1','study_plan_sha256':'fixture','execution_authorized':True,'owner_instruction':'Offline fixture only'})
            output=p/'cells/cell-056';output.mkdir(parents=True);once(output/'resource-gate.json',{'passed':True})
            state={}
            class Gateway(transport.DeadlineAwareGateway):
                def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);state['gateway']=self
            def backend(output,deadline,profile,tokenizer,maximum):
                from local_llm_benchmark.core_profile import ProfileBinding
                value=FixtureBackend(ProfileBinding(cell['condition'],registry_path=p/'profiles.json'))
                value.generations=1;value.render=lambda r:{};value.count=lambda p:10
                return value
            def dispatch(cell,output,**kwargs):
                state['gateway'].requests=self.fixture(output)
                return {'verified_success':True}
            with patch.object(transport,'verify',return_value=plan),patch.object(base,'StudyBackend',backend),patch.object(base,'check_cli_identity'),patch.object(base,'dispatch',dispatch),patch.object(transport,'DeadlineAwareGateway',Gateway),patch.dict('os.environ',{'LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC':str(time.monotonic()+30)}):
                with transport.composed():code=transport.worker(p,'fixture','cell-056',auth)
            self.assertEqual(code,0)
            result=base.infra.load(output/'result.json')
            self.assertEqual(result['status'],'task_limit');self.assertEqual(result['error']['type'],'MirrorRequestDeadline')
            self.assertFalse(result['deterministic_verified_success'])
            self.assertTrue(result['kernel_result']['verified_success'])
            self.assertTrue(base.infra.load(output/'local-harness-deadline.json')['artifact_verifier_success'])

    def test_amendment_preserves_scope_and_detects_source_and_prior_evidence_drift(self):
        with tempfile.TemporaryDirectory(dir=base.ROOT/'results/agentic-studies') as d:
            p=Path(d);once(p/'plan.json',{})
            for n in range(1,56):
                c=p/'cells'/f'cell-{n:03d}';c.mkdir(parents=True)
                once(c/'completion.json',{'result':{'status':'complete'}})
                once(c/'cell-frozen.json',{'artifacts_sha256':{'completion.json':base.infra.sha(c/'completion.json')}})
            for epoch in ['epoch-001','epoch-002']:
                c=p/'executions'/epoch;c.mkdir(parents=True);once(c/'execution-frozen.json',{'artifacts_sha256':{}})
            native=p/'native-fixture';native.write_text('Synthetic native identity')
            diagnosis=p/'diagnosis.json';once(diagnosis,{'native_request_timeout_seconds':600,'native_agent_version':'mirror-agent 0.1.8','source_sha256':{str(native):base.infra.sha(native)}})
            plan={'cells':[{'cell_id':f'cell-{n:03d}'} for n in range(1,124)]}
            with patch.object(transport,'_legacy_verify',return_value=plan):
                prepared=transport.prepare(p,diagnosis)
                self.assertEqual(prepared['cells'],68);self.assertEqual(prepared['first_cell'],'cell-056')
                self.assertIs(transport.verify(p,prepared['amendment_sha256']),plan)
                self.assertFalse((p/'cells/cell-056').exists())
                with self.assertRaises(ValueError):transport.verify(p,'wrong-hash')
                with self.assertRaisesRegex(ValueError,'Never repeat'):transport.worker(p,prepared['amendment_sha256'],'cell-055',p/'auth')
                native.write_text('Changed identity')
                with self.assertRaisesRegex(ValueError,'dependency changed'):transport.verify(p,prepared['amendment_sha256'])
                native.write_text('Synthetic native identity')
                (p/'cells/cell-055/cell-frozen.json').write_text('{}')
                with self.assertRaisesRegex(ValueError,'Prior cell freeze changed'):transport.verify(p,prepared['amendment_sha256'])


if __name__=='__main__':unittest.main()
