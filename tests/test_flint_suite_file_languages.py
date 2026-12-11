"""No inference: existing FILE contract languages and final22-position binding."""
import copy
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import flint_suite_file_languages as t
from local_llm_benchmark.core_profile import ProfileBinding
from local_llm_benchmark.core_model_profiles import condition
from tests.test_core_profile import FixtureBackend
from tests import test_flint_suite_transport as fixtures
from tests import test_flint_suite_xml_transport as xml_fixtures

run=t.run


class FileLanguageTests(unittest.TestCase):
    def fixture(self,output,extension='mjs'):
        rows=fixtures.FlintProtocolTests().fixture(output)
        path=output/'wire/request-0001.upstream.json';q=run.read(path)
        q['messages'][0]['content']=q['messages'][0]['content'].replace('relative/path.py','relative/path.'+extension)
        run.save(path,q);rows[0]['detail']=rows[0]['detail'].replace('src/code.py','src/code.'+extension)
        return rows

    def test_existing_three_languages_match_without_rewriting_requests(self):
        for extension in ('py','mjs','php'):
            with self.subTest(extension=extension),tempfile.TemporaryDirectory() as d:
                p=Path(d);rows=self.fixture(p,extension)
                before={x:run.infra.sha(x) for x in p.rglob('*') if x.is_file()}
                e=t.classify_file(p,'direct-coding',rows)
                self.assertEqual(e['contract_example'],f'<<<FILE path="relative/path.{extension}">>>')
                self.assertFalse(e['strict_transport_success']);self.assertIsNone(e['partial_token_usage'])
                self.assertEqual(before,{x:run.infra.sha(x) for x in p.rglob('*') if x.is_file()})
                if extension!='py':self.assertIsNone(t.file_policy.classify(p,'direct-coding',rows))

    def test_unrelated_contract_tools_and_errors_remain_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rows=self.fixture(p,'txt')
            self.assertIsNone(t.classify_file(p,'direct-coding',rows))
            rows=self.fixture(p)
            self.assertIsNone(t.classify_file(p,'mini-coding',rows))
            changed=copy.deepcopy(rows);changed[0]['error']='BrokenPipeError'
            self.assertIsNone(t.classify_file(p,'direct-coding',changed))
            path=p/'wire/request-0001.upstream.json';q=run.read(path);q['tools']=[{'type':'function'}];run.save(path,q)
            self.assertIsNone(t.classify_file(p,'direct-coding',rows))

    def test_actual_javascript_failure_is_diagnosed_without_rescoring(self):
        p=run.BASE/'study-20261209T055521Z/cells/f064'
        if not (p/'cell-frozen.json').exists():self.skipTest('Private evidence unavailable')
        before=run.infra.sha(p/'cell-frozen.json');rows=run.read(p/'wire/journal.json')
        self.assertIsNone(t.file_policy.classify(p,'direct-coding',rows))
        self.assertEqual(t.classify_file(p,'direct-coding',rows)['contract_example'],t.EXAMPLES[1])
        self.assertEqual(run.read(p/'result.json')['status'],'infrastructure_failure')
        self.assertEqual(run.infra.sha(p/'cell-frozen.json'),before)
        self.assertFalse((p/'local-output-protocol-failure.json').exists())

    def test_composition_restores_classifier_and_scopes_original_executor_guard(self):
        original=run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway,t.file_policy.classify
        def guarded_original(*args):
            self.assertEqual(run.MODULE,t.file_policy.LEGACY_MODULE)
            return {'verified':True}
        with patch.object(t.file_policy,'_verify',guarded_original):
            with self.assertRaises(RuntimeError):
                with t.configured():
                    self.assertIs(t.file_policy.classify,t.classify_file)
                    self.assertTrue(t.file_policy.verify_original(Path('/fixture'),'digest')['verified'])
                    self.assertEqual(run.MODULE,t.MODULE)
                    raise RuntimeError('fixture')
        self.assertEqual((run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway,t.file_policy.classify),original)

    def test_mini_xml_exception_is_still_inherited(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);rows=xml_fixtures.MiniXMLTests().fixture(p)
            gateway=object.__new__(t.previous.XMLAwareGateway);gateway.directory=p/'wire';gateway.requests=rows
            token=t.previous._SYSTEM.set('mini-coding')
            try:
                with t.configured(),patch.object(t.file_policy.DeadlineAwareGateway,'__exit__',return_value=None):
                    with self.assertRaises(t.previous.MiniXMLProtocolFailure):gateway.__exit__(None,None,None)
            finally:t.previous._SYSTEM.reset(token)
            self.assertTrue((p/'local-mini-xml-protocol-failure.json').exists())

    def test_real_worker_handles_js_and_php_file_failure_under_inherited_gateway(self):
        for extension in ('mjs','php'):
            with self.subTest(extension=extension),tempfile.TemporaryDirectory(dir=run.ROOT/'results') as d:
                p=Path(d);run.once(p/'profiles.json',run.read(run.runtime.REGISTRY))
                c=condition(run.runtime.PROFILE,num_ctx=262144,num_predict=262143,seed=314159,registry_path=p/'profiles.json')
                cell={'cell_id':'f069','model':run.runtime.MODEL,'system':'direct-coding','family':'coding','case_id':'fixture',
                      'case_path':'tasks/coding/dev/pagination-cycle-guard/case-whole-file-v1.2.json','condition':c,'maximum_model_requests':1}
                plan={'mode':'suite','cells':[cell],'tokenizer':{},'resource_gate':{},'emergency_controller_steps':20}
                output=p/'cells/f069';output.mkdir(parents=True);run.once(output/'resource-gate.json',{'passed':True})
                state={}
                def backend(output,deadline,profile,tokenizer,maximum):
                    fb=FixtureBackend(ProfileBinding(c,registry_path=p/'profiles.json'));fb.generations=1;fb.render=lambda r:{};fb.count=lambda _:10
                    return fb
                class Gateway(t.previous.XMLAwareGateway):
                    def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);state['gateway']=self
                def dispatch(cell,output,**kwargs):
                    state['gateway'].requests=self.fixture(output,extension)
                    raise t.file_policy.RunnerError('Ollama stream ended without a final done=true event')
                with t.configured(),patch.object(run,'verify',return_value=plan),patch.object(run,'authorization',return_value={}),\
                     patch.object(run.runtime,'SuiteBackend',backend),patch.object(run,'DeadlineAwareGateway',Gateway),\
                     patch.object(run.old,'check_cli_identity'),patch.object(run,'dispatch',dispatch),\
                     patch.dict('os.environ',{'LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC':str(time.monotonic()+30)}):
                    code=run.worker(p,'fixture','f069')
                r=run.read(output/'result.json');self.assertEqual(code,0)
                self.assertEqual(r['status'],'task_limit');self.assertEqual(r['error']['type'],'FileProtocolFailure')
                self.assertFalse(r['deterministic_verified_success']);self.assertIsNone(r['usage'][-1])
                self.assertEqual(run.read(output/'local-output-protocol-failure.json')['policy'],t.POLICY)

    def test_plan_preserves_sixty_four_and_admits_twenty_two(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);run.once(p/'plan.json',{});run.once(p/t.previous.AMENDMENT,{})
            run.once(p/t.previous.AUTHORIZATION,{});run.once(p/'current-status.json',{'status':'stopped'})
            plan={'cells':[{'cell_id':f'f{n:03d}'} for n in range(1,87)]}
            for n in range(1,65):
                cell=p/'cells'/f'f{n:03d}';cell.mkdir(parents=True)
                run.once(cell/'completion.json',{'result':{'status':'complete' if n<64 else 'infrastructure_failure','system':'direct-coding'},'postflight_clean':True})
                if n==64:run.once(cell/'wire/journal.json',self.fixture(cell))
                run.once(cell/'cell-frozen.json',{'artifacts_sha256':{str(x.relative_to(cell)):run.infra.sha(x) for x in cell.rglob('*') if x.is_file()}})
            for epoch in ('epoch-001','epoch-002','epoch-003'):
                path=p/'executions'/epoch;path.mkdir(parents=True);run.once(path/'execution-frozen.json',{'artifacts_sha256':{}})
            before={x:run.infra.sha(x) for x in (p/'cells').rglob('*') if x.is_file()}
            with patch.object(t.previous,'verify',return_value=plan):
                prepared=t.prepare(p);digest=prepared['amendment_sha256']
                self.assertEqual(prepared['unstarted_positions'],22);self.assertEqual(prepared['first_position'],'f065')
                self.assertIs(t.verify(p,digest),plan)
                with t.configured():self.assertIs(run.verify(p,digest),plan)
                self.assertEqual(before,{x:run.infra.sha(x) for x in (p/'cells').rglob('*') if x.is_file()})
                self.assertFalse((p/'cells/f065').exists())
                with patch.object(t.previous,'authorization',return_value={}):
                    self.assertEqual(t.authorization(p,digest)['continuation_policy'],t.POLICY)
                (p/'cells/f064/completion.json').write_text('{}')
                with self.assertRaises(ValueError):t.verify(p,digest)


if __name__=='__main__':unittest.main()
