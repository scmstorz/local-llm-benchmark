"""Frozen coverage and controller safety; no real inference."""
from pathlib import Path
import signal
import tempfile
import time
import unittest
from unittest.mock import patch

from local_llm_benchmark import flint_suite as suite
from local_llm_benchmark import flint_suite_runtime as runtime
from local_llm_benchmark.calibration_run import once
from local_llm_benchmark.core_profile import ProfileBinding


class FlintSuiteTests(unittest.TestCase):
    def test_exact_coverage_fresh_conditions_and_no_reuse(self):
        cases=suite.read(suite.HISTORICAL/'program-v1/catalog.json')['cases']
        rows=suite.read(suite.HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions']
        cells=suite.suite_cells(rows,cases,runtime.REGISTRY)
        self.assertEqual(len(cells),86)
        self.assertEqual(len({(c['case_id'],c['system']) for c in cells}),43)
        self.assertEqual({c['seed'] for c in cells},{42,314159})
        self.assertEqual({c['model'] for c in cells},{runtime.MODEL})
        for c in cells:
            b=ProfileBinding(c['condition'],registry_path=runtime.REGISTRY)
            self.assertIs(b.profile['think'],True)
            self.assertEqual(b.condition['limits']['num_ctx'],262144)
            self.assertNotIn('historical_sources',c)
            self.assertNotIn('generation_status',c)
        with self.assertRaises(ValueError):suite.suite_cells(rows[:-86],cases,runtime.REGISTRY)

    def test_scope_and_history_restored_after_exception(self):
        from local_llm_benchmark import core_live_qualification as base
        from local_llm_benchmark import agentic
        original_context=base.CONTEXT;original_writer=agentic._write_pending_request
        class Gateway:
            origin='http://127.0.0.1:18789';deadline=time.monotonic()+90
        c=suite.condition(runtime.PROFILE,num_ctx=262144,num_predict=262143,seed=42,registry_path=runtime.REGISTRY)
        with self.assertRaisesRegex(RuntimeError,'fixture'):
            with runtime.lifecycle(ProfileBinding(c,registry_path=runtime.REGISTRY),Gateway()):
                self.assertEqual(base.CONTEXT,262144)
                self.assertIsNot(agentic._write_pending_request,original_writer)
                raise RuntimeError('fixture')
        self.assertEqual(base.CONTEXT,original_context)
        self.assertIs(agentic._write_pending_request,original_writer)

    def test_stop_reasons_retain_observed_cause(self):
        for message,code in [('memory_pressure_during_trial:2','memory_pressure'),
                             ('registered_foreign_consumer_service','foreign_consumer'),
                             ('Ollama status unavailable for60s','status_unavailable')]:
            reason=suite.stop_reason(watch={'monitor_error':{'type':'ValueError','message':message}})
            self.assertEqual(reason['code'],code)
            self.assertEqual(reason['evidence']['message'],message)
        self.assertEqual(suite.stop_reason(owner=True)['code'],'owner_pause')

    def fixture_controller(self,directory,*,stop_after_first=False,mode='suite',pressure=1,interrupt_first=False):
        c=suite.condition(runtime.PROFILE,num_ctx=262144,num_predict=262143,seed=42,registry_path=runtime.REGISTRY)
        cells=[{'cell_id':f'f{i:03d}','case_id':'fixture','system':'direct-text','model':runtime.MODEL,'condition':c} for i in range(1,4)]
        plan={'cells':cells,'python':'fixture-python','mode':mode,'resource_gate':{'blocking_process_rules':[]}}
        client=unittest.mock.Mock()
        client.list_running_models.return_value={'models':[]}
        launched=[]
        def bounded(argv,output,**kwargs):
            output.mkdir();cell=output.parent
            kwargs['monitor']()
            launched.append(cell.name)
            if interrupt_first and len(launched)==1:
                signal.raise_signal(signal.SIGTERM)
            once(cell/'result.json',{'status':'complete','qualified':mode!='qualification'})
            if stop_after_first and len(launched)==1:once(directory/'pause-after-cell.json',{'owner_requested':True})
            return {'cleanup_finished':True,'monitor_error':None,'timed_out':False,'returncode':0}
        from contextlib import ExitStack, nullcontext
        with ExitStack() as stack:
            for name,value in [('verify',lambda *a:plan),('authorization',lambda *a:{}),
                               ('LocalClient',lambda *a:client),('registered_services',lambda:[])]:
                stack.enter_context(patch.object(suite,name,value))
            stack.enter_context(patch.object(suite.subprocess,'check_output',return_value=''))
            stack.enter_context(patch.object(suite.subprocess,'Popen',return_value=unittest.mock.Mock()))
            stack.enter_context(patch.object(suite.fixtures,'host_memory',return_value={'pressure_level':pressure}))
            stack.enter_context(patch.object(suite.infra,'run_resource_gate',return_value={'passed':True}))
            stack.enter_context(patch.object(suite.infra,'tree_watchdog',nullcontext))
            stack.enter_context(patch.object(suite.infra.workflow_watchdog,'run_bounded',bounded))
            stack.enter_context(patch.object(suite,'StatusMonitor',return_value=lambda *a:{}))
            yield launched

    def test_boundary_pause_resume_only_unstarted_and_freeze_tamper(self):
        from contextlib import contextmanager
        with tempfile.TemporaryDirectory() as d:
            directory=Path(d)
            with contextmanager(self.fixture_controller)(directory,stop_after_first=True) as calls:
                first=suite.execute(directory,'fixture')
                self.assertEqual(first['status'],'paused')
                self.assertEqual(calls,['f001'])
                self.assertEqual(suite.read(directory/'current-status.json')['remaining_attempts'],2)
                self.assertEqual(suite.read(directory/'executions/epoch-001/stop-reason.json')['code'],'owner_pause')
                second=suite.execute(directory,'fixture',resume=True)
                self.assertEqual(second['status'],'generation_complete_pending_semantic_review')
                self.assertEqual(calls,['f001','f002','f003'])
                self.assertEqual(suite.read(directory/'current-status.json')['finished_attempts'],3)
                self.assertEqual(len(suite.old.existing_cells(directory)),3)
                (directory/'cells/f001/result.json').write_text('{}')
                with self.assertRaises(ValueError):suite.execute(directory,'fixture',resume=True)

    def test_memory_admission_stop_consumes_no_position(self):
        from contextlib import contextmanager
        with tempfile.TemporaryDirectory() as d:
            directory=Path(d)
            with contextmanager(self.fixture_controller)(directory,pressure=2) as calls:
                result=suite.execute(directory,'fixture')
            self.assertEqual(result['status'],'stopped')
            self.assertEqual(result['stop_reason']['code'],'memory_pressure')
            self.assertEqual(calls,[])
            self.assertEqual(suite.old.existing_cells(directory),{})

    def test_owner_interrupt_freezes_started_cell_and_never_repeats_it(self):
        from contextlib import contextmanager
        with tempfile.TemporaryDirectory() as d:
            directory=Path(d)
            with contextmanager(self.fixture_controller)(directory,interrupt_first=True) as calls:
                result=suite.execute(directory,'fixture')
                self.assertEqual(result['status'],'paused')
                self.assertEqual(result['stop_reason']['code'],'owner_pause')
                first=suite.old.existing_cells(directory)['f001']
                self.assertEqual(first['result']['status'],'interrupted')
                self.assertTrue(first['postflight_clean'])
                suite.execute(directory,'fixture',resume=True)
                self.assertEqual(calls,['f001','f002','f003'])

    def test_failed_qualification_stops_without_retry(self):
        from contextlib import contextmanager
        with tempfile.TemporaryDirectory() as d:
            directory=Path(d)
            with contextmanager(self.fixture_controller)(directory,mode='qualification') as calls:
                result=suite.execute(directory,'fixture')
            self.assertEqual(result['status'],'stopped')
            self.assertEqual(calls,['f001'])


if __name__=='__main__':unittest.main()
