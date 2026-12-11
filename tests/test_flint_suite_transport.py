"""No inference: exact protocol signature, genuine gateway/worker and freeze guards."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import flint_suite_transport as t
from local_llm_benchmark.core_profile import ProfileBinding
from local_llm_benchmark.core_model_profiles import condition
from tests.test_core_profile import FixtureBackend

run=t.run


class FlintProtocolTests(unittest.TestCase):
    def fixture(self,output):
        wire=output/'wire';wire.mkdir(exist_ok=True)
        c=condition(run.runtime.PROFILE,num_ctx=262144,num_predict=262143,seed=42,registry_path=run.runtime.REGISTRY)
        b=ProfileBinding(c,registry_path=run.runtime.REGISTRY)
        prompt='Fixture rendered prompt'
        request={'model':run.runtime.MODEL,'stream':True,'think':True,'truncate':False,'shift':False,
                 'messages':[{'role':'system','content':'<<<FILE path="relative/path.py">>>\n<<<END FILE>>>'}],
                 'options':{'num_ctx':262144,'num_predict':262134}}
        run.save(wire/'request-0001.upstream.json',request);run.save(wire/'binding.json',c)
        fb=FixtureBackend(b)
        run.save(wire/'deployment.json',{'runtime':fb.version(),'tag':fb.list_models()['models'][0],
                                        'show':fb.show_model(run.runtime.MODEL)})
        run.save(wire/'request-0001.upstream.ndjson',{})
        (wire/'request-0001.upstream.ndjson').write_text(json.dumps({'model':run.runtime.MODEL,'message':{'role':'assistant','thinking':'Fixture partial reasoning'},'done':False})+'\n')
        detail='incomplete GLM tool call: tool '+json.dumps('FILE path="src/code.py">>\ncode\n>>>END FILE>>')+' is not declared'
        return [{'sequence':1,'path':'/api/chat','status':'failed','error':'ValueError','detail':detail,
                 'profile_audit':{'profile_binding_sha256':b.sha256},'context_admission':{
                     'input_tokens':10,'context_tokens':262144,'available_output_tokens':262134,
                     'effective_output_ceiling':262134,'truncate':False,'shift':False,
                     'rendered_prompt':prompt,'rendered_prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest()}}]

    def test_exact_failure_is_failed_without_recovering_code_or_tokens(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rows=self.fixture(p);e=t.classify(p,'direct-coding',rows)
            self.assertEqual(e['failure_domain'],'cell_local_model_output_protocol')
            self.assertFalse(e['strict_transport_success'])
            self.assertFalse(e['deterministic_verified_success'])
            self.assertFalse(e['complete_candidate_available'])
            self.assertIsNone(e['partial_token_usage'])
            self.assertFalse((p/'local-output-protocol-failure.json').exists())
            self.assertIsNone(t.classify(p,'mini-coding',rows))
            self.assertIsNone(t.classify(p,'mirror',rows))

    def test_unknown_errors_tools_drift_bad_admission_and_final_done_never_match(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rows=self.fixture(p)
            for key,value in [('detail','incomplete GLM tool call: empty function name'),('error','BrokenPipeError'),
                              ('path','/v1/chat/completions'),('status','complete')]:
                changed=copy.deepcopy(rows);changed[0][key]=value
                self.assertIsNone(t.classify(p,'direct-coding',changed),key)
            changed=copy.deepcopy(rows);changed[0]['context_admission']['input_tokens']=11
            self.assertIsNone(t.classify(p,'direct-coding',changed))
            for name,key,value in [('request-0001.upstream.json','tools',[{'type':'function'}]),
                                   ('request-0001.upstream.json','think',False)]:
                path=p/'wire'/name;original=run.read(path);changed={**original,key:value};run.save(path,changed)
                self.assertIsNone(t.classify(p,'direct-coding',rows),key);run.save(path,original)
            path=p/'wire/request-0001.upstream.ndjson'
            path.write_text(json.dumps({'model':run.runtime.MODEL,'message':{'role':'assistant','thinking':'fixture'},'done':True})+'\n')
            self.assertIsNone(t.classify(p,'direct-coding',rows))

    def test_unrelated_caller_exception_is_preserved(self):
        gateway=object.__new__(t.ProtocolAwareGateway)
        with patch.object(t.DeadlineAwareGateway,'__exit__',return_value=None),patch.object(t,'classify',side_effect=AssertionError('Do not classify')):
            gateway.__exit__(RuntimeError,RuntimeError('unrelated'),None)

    def test_real_gateway_and_worker_record_terminal_failure_without_model(self):
        from local_llm_benchmark import core_comparison_cells
        from local_llm_benchmark.ollama import OllamaClient
        with tempfile.TemporaryDirectory(dir=run.ROOT/'results') as d:
            p=Path(d);run.once(p/'profiles.json',run.read(run.runtime.REGISTRY))
            c=condition(run.runtime.PROFILE,num_ctx=262144,num_predict=262143,seed=42,registry_path=p/'profiles.json')
            cell={'cell_id':'f017','model':run.runtime.MODEL,'system':'direct-coding','family':'coding','case_id':'fixture',
                  'case_path':'tasks/coding/dev/pagination-cycle-guard/case-whole-file-v1.2.json',
                  'condition':c,'maximum_model_requests':1}
            plan={'mode':'suite','cells':[cell],'tokenizer':{},'resource_gate':{},'emergency_controller_steps':20}
            output=p/'cells/f017';output.mkdir(parents=True);run.once(output/'resource-gate.json',{'passed':True})
            state={}
            def backend(output,deadline,profile,tokenizer,maximum):
                b=ProfileBinding(c,registry_path=p/'profiles.json');fb=FixtureBackend(b)
                fb.generations=1;fb.render=lambda r:{};fb.count=lambda s:10
                return fb
            class Gateway(t.ProtocolAwareGateway):
                def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);state['gateway']=self
            def dispatch(cell,output,**kwargs):
                state['gateway'].requests=self.fixture(output)
                raise t.RunnerError('Ollama stream ended without a final done=true event')
            with patch.object(run,'verify',return_value=plan),patch.object(run,'authorization',return_value={}),\
                 patch.object(run.runtime,'SuiteBackend',backend),patch.object(run,'DeadlineAwareGateway',Gateway),\
                 patch.object(run.old,'check_cli_identity'),patch.object(run,'dispatch',dispatch),\
                 patch.dict('os.environ',{'LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC':str(time.monotonic()+30)}):
                code=run.worker(p,'fixture','f017')
            r=run.read(output/'result.json')
            self.assertEqual(code,0)
            self.assertEqual(r['status'],'task_limit')
            self.assertEqual(r['error']['type'],'FileProtocolFailure')
            self.assertFalse(r['deterministic_verified_success'])
            self.assertTrue((output/'local-output-protocol-failure.json').is_file())
            watch={'cleanup_finished':True,'monitor_error':None,'timed_out':False,'returncode':0}
            self.assertEqual(run.old.decide(r,watch,{'clean':True}),'continue')
            self.assertEqual(run.old.decide(r,watch,{'clean':False}),'stop_shared_failure')
            self.assertEqual(run.old.decide(r,{**watch,'monitor_error':{'type':'MemoryError'}},{'clean':True}),'stop_shared_failure')

    def test_actual_failure_diagnosis_keeps_original_frozen_evidence(self):
        p=run.BASE/'study-20261209T055521Z/cells/f016'
        if not (p/'cell-frozen.json').exists():self.skipTest('Private evidence unavailable')
        before=run.infra.sha(p/'cell-frozen.json')
        e=t.classify(p,'direct-coding',run.read(p/'wire/journal.json'))
        self.assertEqual(e['observed_file_path'],'src/paged_sync/sync.py')
        self.assertEqual(run.read(p/'result.json')['status'],'infrastructure_failure')
        self.assertEqual(run.infra.sha(p/'cell-frozen.json'),before)
        self.assertFalse((p/'local-output-protocol-failure.json').exists())

    def test_scoped_composition_restores_on_error(self):
        original=run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway
        with self.assertRaises(RuntimeError):
            with t.configured():
                self.assertEqual(run.MODULE,t.MODULE);self.assertIs(run.verify,t.verify)
                raise RuntimeError('fixture')
        self.assertEqual((run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway),original)

    def test_old_executor_guard_passes_while_new_worker_dispatch_stays_bound(self):
        def guarded_original(*args):
            self.assertEqual(run.MODULE,t.LEGACY_MODULE)
            return {'original_plan_verified':True}
        with patch.object(t,'_verify',guarded_original),t.configured():
            self.assertTrue(t.verify_original(Path('/fixture'),'digest')['original_plan_verified'])
            self.assertEqual(run.MODULE,t.MODULE)
        with patch.object(t,'_verify',side_effect=RuntimeError('guard')),t.configured():
            with self.assertRaises(RuntimeError):t.verify_original(Path('/fixture'),'digest')
            self.assertEqual(run.MODULE,t.MODULE)

    def test_amendment_freezes_prior_evidence_and_admits_only_seventy_unstarted(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run.once(p/'plan.json',{});run.once(p/'current-status.json',{'status':'stopped'})
            plan={'cells':[{'cell_id':f'f{n:03d}'} for n in range(1,87)]}
            for n in range(1,17):
                cell=p/'cells'/f'f{n:03d}';cell.mkdir(parents=True)
                run.once(cell/'completion.json',{'result':{'status':'complete' if n<16 else 'infrastructure_failure'},'postflight_clean':True})
                if n==16:run.once(cell/'wire/journal.json',self.fixture(cell))
                run.once(cell/'cell-frozen.json',{'artifacts_sha256':{str(x.relative_to(cell)):run.infra.sha(x) for x in cell.rglob('*') if x.is_file()}})
            epoch=p/'executions/epoch-001';epoch.mkdir(parents=True)
            run.once(epoch/'execution-frozen.json',{'artifacts_sha256':{'cells/f001/completion.json':run.infra.sha(p/'cells/f001/completion.json')}})
            before={x:run.infra.sha(x) for x in (p/'cells').rglob('*') if x.is_file()}
            with patch.object(t,'_verify',return_value=plan):
                prepared=t.prepare(p);digest=prepared['amendment_sha256']
                self.assertEqual(prepared['unstarted_positions'],70)
                self.assertEqual(prepared['first_position'],'f017')
                self.assertIs(t.verify(p,digest),plan)
                with t.configured():
                    self.assertIs(run.verify(p,digest),plan)
                    self.assertEqual(run.MODULE,t.MODULE)
                self.assertFalse((p/'cells/f017').exists())
                self.assertEqual(before,{x:run.infra.sha(x) for x in (p/'cells').rglob('*') if x.is_file()})
                with patch.object(t,'_authorization',return_value={'study_plan_sha256':'original'}):
                    a=t.authorization(p,digest)
                    self.assertEqual(a['continuation_amendment_sha256'],digest)
                    receipt=run.read(p/t.AUTHORIZATION);receipt['unstarted_cells']=['f016'];run.save(p/t.AUTHORIZATION,receipt)
                    with self.assertRaises(ValueError):t.authorization(p,digest)
                (p/'cells/f016/completion.json').write_text('{}')
                with self.assertRaises(ValueError):t.verify(p,digest)


if __name__=='__main__':unittest.main()
