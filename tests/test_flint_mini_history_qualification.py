import json
from pathlib import Path
import sys
import tempfile
import unittest

from local_llm_benchmark import flint_mini_history_qualification as q


class FlintMiniHistoryQualificationTests(unittest.TestCase):
    def test_scope_is_one_two_call_trial_and_bound_sources_cannot_change(self):
        with tempfile.TemporaryDirectory() as temporary:
            d=Path(temporary);source=d/'source';source.write_text('fixed')
            p={'schema_version':q.SCHEMA,'python_version':sys.version,'trial_seconds':3600,
               'maximum_model_requests':2,'automatic_retries':False,'aggregate_token_cap':None,
               'history_policy':q.stamp(),'trials':[{'kind':'mini_json','model':q.q.MODEL,
                   'maximum_model_requests':2,'condition':{'limits':{'num_ctx':131072}}}],
               'source_sha256':{str(source):q.q.sha(source)}}
            path=d/'plan.json';path.write_text(json.dumps(p))
            self.assertEqual(q.verify(d,q.q.sha(path))['maximum_model_requests'],2)
            p['trials'].append(p['trials'][0]);path.write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'scope changed'):q.verify(d,q.q.sha(path))
            p['trials'].pop();path.write_text(json.dumps(p));source.write_text('changed')
            with self.assertRaisesRegex(ValueError,'source changed'):q.verify(d,q.q.sha(path))

    def test_composition_restores_previous_qualification_after_error(self):
        before=q.q.verify,q.q.MODULE,q.q.mini.mini_probe
        with self.assertRaisesRegex(RuntimeError,'stop'):
            with q.configured():
                self.assertIs(q.q.verify,q.verify)
                self.assertEqual(q.q.MODULE,q.MODULE)
                self.assertIs(q.q.mini.mini_probe,q.mini_probe)
                raise RuntimeError('stop')
        self.assertEqual((q.q.verify,q.q.MODULE,q.q.mini.mini_probe),before)
