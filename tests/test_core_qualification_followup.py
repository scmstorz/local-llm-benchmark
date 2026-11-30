import json
import os
from pathlib import Path
import tempfile
import time
import unittest

from local_llm_benchmark import core_qualification_followup as f
from local_llm_benchmark.core_profile import ProfileBinding
from local_llm_benchmark.core_profile_gateway import CoreProfileGateway
from tests.test_core_profile import FixtureBackend,admission


class MiniStructuredQualificationTests(unittest.TestCase):
    def test_followup_preserves_failed_original_and_freezes_uniform_hint_condition(self):
        with tempfile.TemporaryDirectory(dir=f.base.ROOT/'results') as d:
            prior=Path(d)/'original';prior.mkdir();output=Path(d)/'followup'
            (prior/'profiles.json').write_bytes(f.base.REGISTRY.read_bytes())
            f.once(prior/'plan.json',{'source_sha256':{},'trials':[]})
            f.once(prior/'progress.json',{'status':'stopped','trials':[{'model_requests':19}]})
            artifacts={p.name:f.base.sha(p) for p in prior.iterdir()}
            f.once(prior/'execution-frozen.json',{'artifacts_sha256':artifacts})
            freeze=f.base.sha(prior/'execution-frozen.json')
            result=f.prepare(output,prior);plan=f.base.load(output/'plan.json')
            self.assertEqual(result['maximum_combined_generations'],37)
            self.assertEqual(sum(t['maximum_model_requests'] for t in plan['trials']),18)
            self.assertEqual([t['kind'] for t in plan['trials']],['mini_json']*3+['vibe']*3)
            self.assertEqual(f.base.sha(prior/'execution-frozen.json'),freeze)
            self.assertTrue(all(f.base.sha(prior/n)==h for n,h in artifacts.items()))

    def test_three_profiles_use_real_schema_parser_read_and_finish(self):
        for p in f.base.load(f.base.REGISTRY)['profiles']:
            with self.subTest(model=p['model']),tempfile.TemporaryDirectory(dir=f.base.ROOT/'results') as d:
                c=f.base.condition(p['profile_id'],num_ctx=f.base.CONTEXT,num_predict=f.base.CONTEXT-1,seed=42,registry_path=f.base.REGISTRY)
                b=ProfileBinding(c,registry_path=f.base.REGISTRY)
                nonce='QUAL-mini-fixture-12345'
                backend=FixtureBackend(b,[{'content':json.dumps({'action':'read_file','path':'probe.txt'})},{'content':json.dumps({'action':'finish','summary':nonce})}])
                with CoreProfileGateway(b,directory=Path(d)/'wire',backend=backend,admission=admission(b),deadline=time.monotonic()+30) as g:
                    result=f.mini_probe(Path(d),p['model'],nonce,g.origin)
                self.assertTrue(result['qualified']);self.assertEqual(len(backend.requests),2)
                self.assertEqual(backend.requests[0]['format'],f.base.load(f.SCHEMA))
                self.assertIn(nonce,backend.requests[1]['messages'][-1]['content'])
                self.assertTrue(all(x['think']==p['think'] for x in backend.requests))

    def test_outside_read_is_rejected_without_tool_execution_or_retry(self):
        with tempfile.TemporaryDirectory(dir=f.base.ROOT/'results') as d:
            p=f.base.load(f.base.REGISTRY)['profiles'][0]
            c=f.base.condition(p['profile_id'],num_ctx=f.base.CONTEXT,num_predict=f.base.CONTEXT-1,seed=42,registry_path=f.base.REGISTRY);b=ProfileBinding(c,registry_path=f.base.REGISTRY)
            backend=FixtureBackend(b,[{'content':json.dumps({'action':'read_file','path':'../private.txt'})}])
            with CoreProfileGateway(b,directory=Path(d)/'wire',backend=backend,admission=admission(b),deadline=time.monotonic()+30) as g:
                with self.assertRaisesRegex(ValueError,'in-scope'):f.mini_probe(Path(d),p['model'],'QUAL-secret',g.origin)
            self.assertEqual(len(backend.requests),1)


@unittest.skipUnless(os.environ.get('CORE_FOLLOWUP_CLI_OFFLINE')=='1',
                     'Opt in to real Vibe/Seatbelt with fixture responses only')
class VibeAbsoluteWorkspaceTests(unittest.TestCase):
    def test_all_three_profiles_read_absolute_file(self):
        identity=f.base.runtime_identity(f.base.ROOT,'vibe',condition='v0.3')
        for p in f.base.load(f.base.REGISTRY)['profiles']:
            with self.subTest(model=p['model']),tempfile.TemporaryDirectory(dir=f.base.ROOT/'results') as d:
                c=f.base.condition(p['profile_id'],num_ctx=f.base.CONTEXT,num_predict=f.base.CONTEXT-1,seed=42,registry_path=f.base.REGISTRY);b=ProfileBinding(c,registry_path=f.base.REGISTRY)
                nonce='QUAL-vibe-absolute-fixture';target=str(Path(d)/'cli/workspace/probe.txt')
                backend=FixtureBackend(b,[{'content':'','thinking':'Fixture absolute read reasoning','tool_calls':[{'id':'absolute-read','type':'function','function':{'name':'read_file','arguments':{'file_path':target}}}]},{'content':nonce}])
                with CoreProfileGateway(b,directory=Path(d)/'wire',backend=backend,admission=admission(b),deadline=time.monotonic()+60) as g:
                    with f.configured():result=f.base.cli_probe(Path(d),{'kind':'vibe','nonce':nonce},b,g,{'identities':{'vibe':identity}})
                self.assertTrue(result['qualified'],result);self.assertEqual(len(backend.requests),2)
                self.assertIn(target,backend.requests[0]['messages'][-1]['content'])


if __name__=='__main__':unittest.main()
