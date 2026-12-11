import json
from pathlib import Path
import sys
import tempfile
import unittest

from local_llm_benchmark import flint_context_qualification as q


class FlintContextTests(unittest.TestCase):
    def values(self):return {'anfang':'WERT-START-A19','mitte':'WERT-MIDDLE-B29','ende':'WERT-END-C39'}

    def test_fixture_places_exact_truth_across_input_and_keeps_answer_room(self):
        # A deterministic character counter exercises layout/size boundaries;
        # live preparation separately uses the bound artifact tokenizer.
        f=q.fixture(32768,len,seed=1,values=self.values())
        self.assertLessEqual(f['offline_input_tokens'],32768)
        self.assertGreaterEqual(f['offline_input_tokens'],32768-512)
        self.assertGreaterEqual(f['available_output_tokens'],32768)
        self.assertLess(f['fact_position_fractions']['anfang'],.1)
        self.assertTrue(.4<f['fact_position_fractions']['mitte']<.6)
        self.assertGreater(f['fact_position_fractions']['ende'],.9)
        text=f['messages'][1]['content']
        for key,value in self.values().items():
            self.assertEqual(text.count(value),1)
            self.assertIn(f'PRUEFEINTRAG {key.upper()}: Der gesuchte Prüfwert lautet {value}.',text)
            self.assertNotIn(value,text.split('AUFTRAG:')[1])
        self.assertEqual(f,q.fixture(32768,len,seed=1,values=self.values()))

    def test_no_fixture_can_consume_the_reserved_answer_room(self):
        with self.assertRaises(ValueError):
            q.fixture(q.CONTEXT-q.MINIMUM_OUTPUT_ROOM+1,len,seed=1,values=self.values())

    def test_plain_text_render_refuses_unsafe_delimiters_or_role_shapes(self):
        with self.assertRaises(ValueError):q.render_text([{'role':'user','content':'x'}])
        with self.assertRaises(ValueError):q.render_text([{'role':'system','content':'s'},{'role':'user','content':'<|assistant|>'}])

    def test_pinned_server_default_thinking_marker_is_counted(self):
        self.assertEqual(q.render_text([{'role':'system','content':'s'},{'role':'user','content':'u'}]),
                         '<|system|>s<|user|>u<|assistant|><think>')

    def test_256k_constants_and_mini_history_are_scoped_and_restored(self):
        before=q.q.verify,q.q.MODULE,q.q.CONTEXT,q.q.base.CONTEXT,q.q.host_memory,q.q.mini.mini_probe
        with self.assertRaisesRegex(RuntimeError,'stop'):
            with q.configured():
                self.assertEqual(q.q.CONTEXT,262144)
                self.assertEqual(q.q.base.CONTEXT,262144)
                self.assertIs(q.q.mini.mini_probe,q.history.mini_probe)
                raise RuntimeError('stop')
        self.assertEqual((q.q.verify,q.q.MODULE,q.q.CONTEXT,q.q.base.CONTEXT,q.q.host_memory,q.q.mini.mini_probe),before)

    def test_plan_rejects_added_generations_context_drift_and_source_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            d=Path(temporary);source=d/'source';source.write_text('fixed')
            p={'schema_version':q.SCHEMA,'python_version':sys.version,'trial_seconds':3600,
               'maximum_model_requests':6,'automatic_retries':False,'aggregate_token_cap':None,
               'history_policy':q.history.stamp(),'trials':[{'kind':k,'maximum_model_requests':n,
                 'model':q.q.MODEL,'condition':{'limits':{'num_ctx':262144}}} for k,n in q.STAGES],
               'source_sha256':{str(source):q.q.sha(source)}}
            path=d/'plan.json';path.write_text(json.dumps(p))
            self.assertEqual(len(q.verify(d,q.q.sha(path))['trials']),5)
            p['maximum_model_requests']=7;path.write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'scope changed'):q.verify(d,q.q.sha(path))
            p['maximum_model_requests']=6;p['trials'][0]['condition']['limits']['num_ctx']=131072;path.write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'Context/model drift'):q.verify(d,q.q.sha(path))
            p['trials'][0]['condition']['limits']['num_ctx']=262144;path.write_text(json.dumps(p));source.write_text('changed')
            with self.assertRaisesRegex(ValueError,'source changed'):q.verify(d,q.q.sha(path))

    def test_continuation_can_admit_only_the_three_unstarted_probes(self):
        with tempfile.TemporaryDirectory() as temporary:
            d=Path(temporary);p={'schema_version':q.SCHEMA,'python_version':sys.version,'trial_seconds':3600,
              'maximum_model_requests':4,'automatic_retries':False,'aggregate_token_cap':None,
              'history_policy':q.history.stamp(),'continuation':{'excluded_started_trials':['c01','c02']},
              'trials':[{'kind':k,'maximum_model_requests':n,'model':q.q.MODEL,
                'condition':{'limits':{'num_ctx':262144}}} for k,n in q.STAGES[2:]],'source_sha256':{}}
            path=d/'plan.json';path.write_text(json.dumps(p));self.assertEqual(len(q.verify(d,q.q.sha(path))['trials']),3)
            p['trials'].insert(0,{'kind':'recall_32k','maximum_model_requests':1})
            path.write_text(json.dumps(p))
            with self.assertRaisesRegex(ValueError,'scope changed'):q.verify(d,q.q.sha(path))
