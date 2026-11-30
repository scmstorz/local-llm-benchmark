import json
from pathlib import Path
import tempfile
import time
import unittest

from local_llm_benchmark import core_qualification_original_prompt as p
from local_llm_benchmark.core_profile import ProfileBinding
from local_llm_benchmark.core_profile_gateway import CoreProfileGateway
from tests.test_core_profile import FixtureBackend,admission


class OriginalPromptTests(unittest.TestCase):
    def test_existing_mini_system_prompt_reaches_backend_for_all_profiles(self):
        for profile in p.base.load(p.base.REGISTRY)['profiles']:
            with self.subTest(model=profile['model']),tempfile.TemporaryDirectory(dir=p.base.ROOT/'results') as d:
                c=p.base.condition(profile['profile_id'],num_ctx=p.base.CONTEXT,num_predict=p.base.CONTEXT-1,seed=42,registry_path=p.base.REGISTRY);b=ProfileBinding(c,registry_path=p.base.REGISTRY)
                nonce='QUAL-original-prompt-test'
                backend=FixtureBackend(b,[{'content':json.dumps({'action':'read_file','path':'probe.txt'})},{'content':json.dumps({'action':'finish','summary':nonce})}])
                with CoreProfileGateway(b,directory=Path(d)/'wire',backend=backend,admission=admission(b),deadline=time.monotonic()+30) as gateway:
                    with p.configured():result=p.previous.mini_probe(Path(d),profile['model'],nonce,gateway.origin)
                self.assertTrue(result['qualified'])
                self.assertEqual(backend.requests[0]['messages'][0]['content'],p.PROMPT.read_text().strip())
                self.assertEqual(backend.requests[1]['messages'][0]['content'],p.PROMPT.read_text().strip())
                self.assertEqual(backend.requests[0]['format'],p.base.load(p.previous.SCHEMA))

    def test_composition_restores_previous_callers(self):
        module,request,configure=p.base.MODULE,p.previous._request_payload,p.base.configure_cli
        with self.assertRaisesRegex(RuntimeError,'stop'):
            with p.configured():
                self.assertEqual(p.base.MODULE,p.MODULE)
                raise RuntimeError('stop')
        self.assertEqual(p.base.MODULE,module);self.assertIs(p.previous._request_payload,request);self.assertIs(p.base.configure_cli,configure)


if __name__=='__main__':unittest.main()
