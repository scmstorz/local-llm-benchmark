"""Artifact-bound token counting and real read-only CLI technical probes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import core_live_qualification as q
from local_llm_benchmark.core_model_profiles import condition
from local_llm_benchmark.core_profile import ProfileBinding
from local_llm_benchmark.core_profile_gateway import CoreProfileGateway
from tests.test_core_profile import FixtureBackend, admission


class QualificationTests(unittest.TestCase):
    def test_selected_registry_does_not_replace_historical_medium(self):
        old=q.load(q.ROOT/'models/core-comparison-profiles-v0.1.json')['profiles'][-1]
        new=q.load(q.REGISTRY)['profiles'][-1]
        self.assertEqual(old['think'],'medium');self.assertEqual(new['think'],'xhigh')
        self.assertEqual(old['sampling'],new['sampling'])
        self.assertEqual(old['model_digest'],new['model_digest'])

    def test_tokenizer_runner_requires_exact_blob_and_unambiguous_pid(self):
        snap={41:{'state':'S','start':'start41','parent':7},42:{'state':'S','start':'start42','parent':7}}
        text='41 /runtime/llama-server --model /blob/exact --port 19001\n42 /runtime/llama-server --model /blob/other --port 19002\n43 unrelated-process unbalanced-quote-"\n'
        r=q.runner_identity('/blob/exact',snapshot=snap,commands=text)
        self.assertEqual((r['pid'],r['start'],r['port']),(41,'start41',19001))
        with self.assertRaises(ValueError):q.runner_identity('/blob/exac',snapshot=snap,commands=text)
        with self.assertRaises(ValueError):q.runner_identity('/blob/exact',snapshot=snap,commands=text.replace('/blob/other','/blob/exact'))
        with self.assertRaises(ValueError):q.runner_identity('/blob/exact',snapshot=snap,commands=text.replace('19001','11434'))

    def test_request_guard_prevents_additional_backend_inference(self):
        b=q.Backend(Path('/unused'),time.monotonic()+60,{}, {'kind':'gguf_runner'},0)
        with patch.object(b,'list_running_models',side_effect=AssertionError('No backend call permitted')):
            with self.assertRaisesRegex(ValueError,'request guard'):list(b.stream_chat({}))

    def test_changed_runner_rejected_before_tokenizer_request(self):
        with tempfile.TemporaryDirectory() as d:
            b=q.Backend(Path(d),time.monotonic()+60,{}, {'kind':'gguf_runner','model_blob':'/blob/exact'},1)
            b.runner={'pid':41,'start':'before','port':19001}
            with patch.object(q,'runner_identity',return_value={'pid':41,'start':'after','port':19001}):
                with patch.object(b.opener,'open',side_effect=AssertionError('No tokenize request permitted')):
                    with self.assertRaisesRegex(ValueError,'identity changed'):b.count('hello')

    def test_parent_watchdog_cleans_detached_child(self):
        # The child starts its own process group, just as a real CLI does. A
        # worker-group-only watchdog would leak it when the worker is killed.
        with tempfile.TemporaryDirectory(dir=q.ROOT/'results') as d:
            directory=Path(d);pidfile=directory/'child.pid'
            script="import subprocess,time,pathlib,sys; p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'],start_new_session=True);pathlib.Path(sys.argv[1]).write_text(str(p.pid));time.sleep(60)"
            with q.tree_watchdog():
                result=q.workflow_watchdog.run_bounded([sys.executable,'-B','-c',script,str(pidfile)],directory/'watchdog',seconds=1)
            self.assertTrue(result['timed_out']);self.assertTrue(result['cleanup_finished'])
            child=int(pidfile.read_text());row=q._process_snapshot().get(child)
            self.assertTrue(row is None or 'Z' in row['state'],row)


@unittest.skipUnless(os.environ.get('CORE_LIVE_CLI_OFFLINE_QUALIFICATION')=='1',
                     'Opt in to installed CLI/Seatbelt checks with fixture responses; zero inference')
class RealReadOnlyCLITests(unittest.TestCase):
    def test_nine_model_harness_read_cycles(self):
        identities={h:q.runtime_identity(q.ROOT,h,condition='v0.3') for h in ['mirror','vibe']}
        from local_llm_benchmark.pi_v03_adapter import load_pi_v03_harness
        identities['pi']={'binary':str(load_pi_v03_harness(q.ROOT)['binary'])}
        observations=[]
        for profile in q.load(q.REGISTRY)['profiles']:
            for harness in ['pi','mirror','vibe']:
                with self.subTest(model=profile['model'],harness=harness),tempfile.TemporaryDirectory(dir=q.ROOT/'results') as d:
                    c=condition(profile['profile_id'],num_ctx=q.CONTEXT,num_predict=q.CONTEXT-1,seed=42,registry_path=q.REGISTRY)
                    b=ProfileBinding(c,registry_path=q.REGISTRY)
                    nonce='QUAL-test-read-only-123456'
                    tool='read_file' if harness=='vibe' else 'read'
                    arg='path' if harness=='pi' else 'file_path'
                    backend=FixtureBackend(b,[{'content':'','thinking':'Probe fixture reasoning','tool_calls':[{'id':'read-probe','type':'function','function':{'name':tool,'arguments':{arg:'probe.txt'}}}]},{'content':nonce}])
                    with CoreProfileGateway(b,directory=Path(d)/'wire',backend=backend,admission=admission(b),deadline=time.monotonic()+60) as gateway:
                        result=q.cli_probe(Path(d),{'kind':harness,'nonce':nonce},b,gateway,{'identities':identities})
                    self.assertTrue(result['qualified'],result)
                    self.assertEqual(len(backend.requests),2)
                    self.assertTrue(all(x['think']==profile['think'] for x in backend.requests))
                    observations.append({'model':profile['model'],'harness':harness,'checks':result['checks'],'requests':2})
        report=os.environ.get('CORE_LIVE_OFFLINE_REPORT')
        self.assertEqual(len(observations),9)
        if report:q.once(Path(report),{'live_generations':0,'observations':observations})


if __name__=='__main__':unittest.main()
