"""No inference: Mini/XML signature, real worker composition and60-position guard."""
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import flint_suite_xml_transport as t
from local_llm_benchmark.core_profile import ProfileBinding
from local_llm_benchmark.core_model_profiles import condition
from tests.test_core_profile import FixtureBackend
from tests.test_flint_suite_transport import FlintProtocolTests

run=t.run


class MiniXMLTests(unittest.TestCase):
    def fixture(self,output):
        rows=FlintProtocolTests().fixture(output);entry=copy.deepcopy(rows[0]);entry.update(sequence=2,detail=t.ERROR)
        wire=output/'wire';bound=run.read(wire/'binding.json');profile=bound['candidate']
        request=run.read(wire/'request-0001.upstream.json')
        schema={'oneOf':[{'type':'object','properties':{'action':{'const':'finish'}},'required':['action']}]}
        request.update(format=schema)
        request['options'].update(profile['sampling'],seed=42)
        run.save(wire/'request-0002.upstream.json',request)
        run.save(wire/'request-0002.json',{'model':run.runtime.MODEL,'format':schema,'stream':True,'messages':request['messages']})
        events=[{'model':run.runtime.MODEL,'message':{'role':'assistant','thinking':'Fixture partial thought'},'done':False},
                {'model':run.runtime.MODEL,'message':{'role':'assistant','tool_calls':[{'function':{'name':'read_file','arguments':{'':'placeholder'}}}]},'done':False}]
        (wire/'request-0002.upstream.ndjson').write_text(''.join(json.dumps(e)+'\n' for e in events))
        run.save(output/'resident-before-0002.json',{'models':[{'name':profile['model'],'digest':profile['model_digest'],'context_length':262144}]})
        prefix={'sequence':1,'path':'/api/chat','status':'complete','generation_complete':True,
                'usage':{'prompt_tokens':10,'completion_tokens':5,'total_tokens':15}}
        return [prefix,entry]

    def test_matched_failure_preserves_prefix_usage_without_inferred_partial_tokens(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rows=self.fixture(p);e=t.classify(p,'mini-coding',rows)
            self.assertEqual(e['failure_domain'],'cell_local_model_output_protocol')
            self.assertEqual(e['failed_request'],2)
            self.assertIsNone(e['partial_failed_request_token_usage'])
            self.assertEqual(e['completed_request_usage'],[{'sequence':1,'usage':rows[0]['usage']}])
            self.assertFalse(e['strict_transport_success'])
            self.assertEqual(e['unexpected_native_tool_calls_observed'],1)
            self.assertFalse((p/'local-mini-xml-protocol-failure.json').exists())
            for system in ['pi-coding','mirror','direct-coding']:
                self.assertIsNone(t.classify(p,system,rows))

    def test_unknown_error_prior_failure_format_tools_context_and_normal_done_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rows=self.fixture(p)
            for key,value in [('detail',t.ERROR.replace('</arg_value>','</arg_key>')),('error','BrokenPipeError'),('path','/v1/chat/completions')]:
                changed=copy.deepcopy(rows);changed[-1][key]=value
                self.assertIsNone(t.classify(p,'mini-coding',changed),key)
            changed=copy.deepcopy(rows);changed[0]['status']='failed'
            self.assertIsNone(t.classify(p,'mini-coding',changed))
            changed=copy.deepcopy(rows);changed[-1]['context_admission']['input_tokens']=11
            self.assertIsNone(t.classify(p,'mini-coding',changed))
            for key,value in [('format',{}),('tools',[{'type':'function'}]),('think',False)]:
                path=p/'wire/request-0002.upstream.json';original=run.read(path);run.save(path,{**original,key:value})
                self.assertIsNone(t.classify(p,'mini-coding',rows),key);run.save(path,original)
            path=p/'wire/request-0002.upstream.ndjson';events=[json.loads(line) for line in path.read_text().splitlines()]
            events[-1]['done']=True;path.write_text(''.join(json.dumps(e)+'\n' for e in events))
            self.assertIsNone(t.classify(p,'mini-coding',rows))

    def test_unrelated_caller_failure_is_preserved(self):
        gateway=object.__new__(t.XMLAwareGateway)
        with patch.object(t.previous.ProtocolAwareGateway,'__exit__',return_value=None),patch.object(t,'classify',side_effect=AssertionError('Must not mask caller error')):
            gateway.__exit__(RuntimeError,RuntimeError('unrelated'),None)

    def test_old_file_policy_remains_inherited(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rows=FlintProtocolTests().fixture(p)
            gateway=object.__new__(t.XMLAwareGateway);gateway.directory=p/'wire';gateway.requests=rows
            token=t._SYSTEM.set('direct-coding')
            try:
                with patch.object(t.previous.DeadlineAwareGateway,'__exit__',return_value=None):
                    with self.assertRaises(t.previous.FileProtocolFailure):
                        gateway.__exit__(t.RunnerError,t.RunnerError('Ollama stream ended without a final done=true event'),None)
            finally:t._SYSTEM.reset(token)
            self.assertTrue((p/'local-output-protocol-failure.json').exists())
            self.assertFalse((p/'local-mini-xml-protocol-failure.json').exists())

    def test_worker_handles_finalized_mini_and_propagating_stream_failure(self):
        for propagate in (False,True):
            with self.subTest(propagating=propagate),tempfile.TemporaryDirectory(dir=run.ROOT/'results') as d:
                p=Path(d);run.once(p/'profiles.json',run.read(run.runtime.REGISTRY))
                c=condition(run.runtime.PROFILE,num_ctx=262144,num_predict=262143,seed=42,registry_path=p/'profiles.json')
                cell={'cell_id':'f065','model':run.runtime.MODEL,'system':'mini-coding','family':'coding','case_id':'fixture',
                      'case_path':'tasks/coding/dev/pagination-cycle-guard/case-whole-file-v1.2.json','condition':c,'maximum_model_requests':10000}
                plan={'mode':'suite','cells':[cell],'tokenizer':{},'resource_gate':{},'emergency_controller_steps':20}
                output=p/'cells/f065';output.mkdir(parents=True);run.once(output/'resource-gate.json',{'passed':True})
                state={}
                def backend(output,deadline,profile,tokenizer,maximum):
                    fb=FixtureBackend(ProfileBinding(c,registry_path=p/'profiles.json'));fb.generations=2
                    fb.render=lambda r:{};fb.count=lambda _:10
                    return fb
                class Gateway(t.XMLAwareGateway):
                    def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);state['gateway']=self
                def dispatch(cell,output,**kwargs):
                    state['gateway'].requests=self.fixture(output)
                    if propagate:raise t.RunnerError('Ollama stream ended without a final done=true event')
                    return {'failure_type':'provider_stream_incomplete','verified_success':False}
                with patch.object(run,'verify',return_value=plan),patch.object(run,'authorization',return_value={}),\
                     patch.object(run.runtime,'SuiteBackend',backend),patch.object(run,'DeadlineAwareGateway',Gateway),\
                     patch.object(run.old,'check_cli_identity'),patch.object(run,'dispatch',dispatch),\
                     patch.object(run,'outcome',side_effect=lambda c,k,o:{'kernel_result':k}),\
                     patch.dict('os.environ',{'LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC':str(time.monotonic()+30)}):
                    code=run.worker(p,'fixture','f065')
                r=run.read(output/'result.json');self.assertEqual(code,0)
                self.assertEqual(r['status'],'task_limit');self.assertEqual(r['error']['type'],'MiniXMLProtocolFailure')
                self.assertFalse(r['deterministic_verified_success']);self.assertIsNone(r['usage'][-1])
                self.assertEqual(r['usage'][0]['total_tokens'],15)
                self.assertTrue((output/'local-mini-xml-protocol-failure.json').exists())
                watch={'cleanup_finished':True,'monitor_error':None,'timed_out':False,'returncode':0}
                self.assertEqual(run.old.decide(r,watch,{'clean':True}),'continue')
                self.assertEqual(run.old.decide(r,watch,{'clean':False}),'stop_shared_failure')

    def test_actual_diagnostic_keeps_sixtieth_position_frozen(self):
        p=run.BASE/'study-20261209T055521Z/cells/f060'
        if not (p/'cell-frozen.json').exists():self.skipTest('Private evidence unavailable')
        before=run.infra.sha(p/'cell-frozen.json');e=t.classify(p,'mini-coding',run.read(p/'wire/journal.json'))
        self.assertEqual(e['unexpected_native_tool_calls_observed'],934)
        self.assertEqual(e['failed_request'],7)
        self.assertEqual(len(e['completed_request_usage']),6)
        self.assertEqual(run.read(p/'result.json')['status'],'infrastructure_failure')
        self.assertEqual(run.infra.sha(p/'cell-frozen.json'),before)
        self.assertFalse((p/'local-mini-xml-protocol-failure.json').exists())

    def test_new_guard_chain_scopes_original_name_and_restores_worker_executor(self):
        original=run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway
        def guarded_original(*args):
            self.assertEqual(run.MODULE,t.previous.LEGACY_MODULE)
            return {'verified':True}
        with patch.object(t.previous,'_verify',guarded_original),t.configured():
            self.assertTrue(t.previous.verify_original(Path('/fixture'),'digest')['verified'])
            self.assertEqual(run.MODULE,t.MODULE)
        self.assertEqual((run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway),original)

    def test_amendment_admits_only_twenty_six_and_freezes_all_sixty(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run.once(p/'plan.json',{});run.once(p/t.previous.AMENDMENT,{})
            run.once(p/t.previous.AUTHORIZATION,{});run.once(p/'current-status.json',{'status':'stopped'})
            plan={'cells':[{'cell_id':f'f{n:03d}'} for n in range(1,87)]}
            for n in range(1,61):
                cell=p/'cells'/f'f{n:03d}';cell.mkdir(parents=True)
                run.once(cell/'completion.json',{'result':{'status':'complete' if n<60 else 'infrastructure_failure','system':'mini-coding'},'postflight_clean':True})
                if n==60:run.once(cell/'wire/journal.json',self.fixture(cell))
                run.once(cell/'cell-frozen.json',{'artifacts_sha256':{str(x.relative_to(cell)):run.infra.sha(x) for x in cell.rglob('*') if x.is_file()}})
            for epoch in ('epoch-001','epoch-002'):
                path=p/'executions'/epoch;path.mkdir(parents=True);run.once(path/'execution-frozen.json',{'artifacts_sha256':{}})
            before={x:run.infra.sha(x) for x in (p/'cells').rglob('*') if x.is_file()}
            with patch.object(t.previous,'verify',return_value=plan):
                prepared=t.prepare(p);digest=prepared['amendment_sha256']
                self.assertEqual(prepared['unstarted_positions'],26);self.assertEqual(prepared['first_position'],'f061')
                self.assertIs(t.verify(p,digest),plan)
                with t.configured():self.assertIs(run.verify(p,digest),plan)
                self.assertEqual(before,{x:run.infra.sha(x) for x in (p/'cells').rglob('*') if x.is_file()})
                self.assertFalse((p/'cells/f061').exists())
                with patch.object(t.previous,'authorization',return_value={}):
                    self.assertEqual(t.authorization(p,digest)['continuation_policy'],t.POLICY)
                    receipt=run.read(p/t.AUTHORIZATION);receipt['unstarted_cells']=['f060'];run.save(p/t.AUTHORIZATION,receipt)
                    with self.assertRaises(ValueError):t.authorization(p,digest)
                (p/'cells/f060/completion.json').write_text('{}')
                with self.assertRaises(ValueError):t.verify(p,digest)


if __name__=='__main__':unittest.main()
