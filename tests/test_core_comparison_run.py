import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import core_comparison_run as run
from local_llm_benchmark import core_comparison_cells as cells
from local_llm_benchmark.calibration_run import once


class PlanningAndPolicyTests(unittest.TestCase):
    def test_exact_123_matrix_preserves23cases_and_rotates_models(self):
        _,matrix=run.matrix();self.assertEqual(len(matrix),123)
        self.assertEqual(len({c['case_id'] for c in matrix}),23)
        from collections import Counter
        self.assertEqual(sorted(Counter(c['model'] for c in matrix).values()),[41,41,41])
        self.assertEqual(len({c['system'] for c in matrix}),13)
        self.assertTrue(all(c['family']=='coding' for c in matrix if c['system'] in {'mirror','vibe'}))
        self.assertEqual([matrix[i]['model'] for i in [0,3,6]],
                         [p['model'] for p in run.infra.load(run.REGISTRY)['profiles']])
        old=run.infra.load(run.ROOT/'results/agentic-dry-runs/model-intake-v0.1/bolt-20261125T161516Z/comparison-matrix-v2.json')['cells']
        self.assertEqual({(c['model'],c['case_id'],c['system']) for c in matrix},
                         {(c['model'],c['case_id'],c['system']) for c in old})

    def test_task_failures_and_safe_deadlines_continue_but_shared_failures_stop(self):
        clean={'clean':True};watch={'cleanup_finished':True,'monitor_error':None,'returncode':0,'timed_out':False}
        self.assertEqual(run.decide({'status':'complete','deterministic_verified_success':False},watch,clean),'continue')
        self.assertEqual(run.decide({'status':'task_limit'},watch,clean),'continue')
        self.assertEqual(run.decide({'status':'interrupted'},{**watch,'timed_out':True,'returncode':-15},clean),'continue_with_trial_timeout')
        for changed in [{'cleanup_finished':False},{'monitor_error':'foreign load'},{'returncode':2},{'deadline_cleanup_error':'leaked child'}]:
            self.assertEqual(run.decide({'status':'complete'},{**watch,**changed},clean),'stop_shared_failure')
        self.assertEqual(run.decide({'status':'complete'},watch,{'clean':False}),'stop_shared_failure')
        self.assertEqual(run.decide({'status':'infrastructure_failure'},watch,clean),'stop_shared_failure')

    def test_owner_authorization_is_exact_and_not_implied_by_preparation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'authorization.json'
            once(p,{'schema_version':'core-comparison-owner-authorization-v1','study_plan_sha256':'right','execution_authorized':False,'owner_instruction':'prepare only'})
            with self.assertRaises(ValueError):run.authorization(p,'right')
            p.write_text(json.dumps({'schema_version':'core-comparison-owner-authorization-v1','study_plan_sha256':'wrong','execution_authorized':True,'owner_instruction':'offlinefixture'}))
            with self.assertRaises(ValueError):run.authorization(p,'right')

    def test_preparation_only_inspects_metadata_and_binds_sources_before_execution(self):
        metadata=run.infra.load(run.ROOT/'results/agentic-dry-runs/core-profile-live-qualification-v0.1/preparation-20261125T185820Z/metadata-before.json')
        class MetadataOnly:
            def version(self):return metadata['version']
            def list_models(self):return metadata['models']
            def list_running_models(self):return metadata['running']
            def show_model(self,model):return metadata['shows'][model]
            def __getattr__(self,name):raise AssertionError('Preparation must not call '+name)
        with tempfile.TemporaryDirectory(dir=run.ROOT/'results/agentic-studies') as d:
            directory=Path(d)/'study'
            with patch.object(run,'LocalClient',return_value=MetadataOnly()):result=run.prepare(directory)
            plan=run.verify(directory,result['plan_sha256'])
            self.assertFalse(plan['execution_authorized']);self.assertEqual(plan['maximum_active_safety_seconds'],123*3600)
            self.assertIsNone(plan['aggregate_token_cap']);self.assertEqual(len(plan['cells']),123)
            self.assertFalse((directory/'cells').exists());self.assertFalse((directory/'authorization.json').exists())
            review=run.infra.load(directory/'evaluation-index.json')['reviews']
            self.assertEqual(sum(r['kind']=='existing_text_rubric' for r in review),45);self.assertEqual(len(review),78)
            (directory/'evaluation-index.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'Frozen dependency changed'):run.verify(directory,result['plan_sha256'])

    def test_launch_and_cleanup_errors_are_frozen_as_stops_without_another_trial(self):
        for broken in ['launch','postflight','invalid_result']:
            with self.subTest(broken=broken),tempfile.TemporaryDirectory(dir=run.ROOT/'results') as d:
                root=Path(d);auth=root/'auth.json';once(auth,{'schema_version':'core-comparison-owner-authorization-v1','study_plan_sha256':'fixture','execution_authorized':True,'owner_instruction':'offline fixture only'})
                profile=run.infra.load(run.REGISTRY)['profiles'][0]
                cell={'cell_id':'cell-001','model':profile['model'],'condition':{'candidate':profile}}
                plan={'cells':[cell],'python':sys.executable,'resource_gate':{}}
                class Client:
                    def list_running_models(self):
                        if broken=='postflight':raise OSError('metadata unavailable')
                        return {'models':[]}
                calls=[]
                def bounded(argv,directory,**kw):
                    calls.append(argv);directory.mkdir()
                    if broken=='launch':raise OSError('launch failed')
                    (directory.parent/'result.json').write_text('invalid json' if broken=='invalid_result' else '{"status":"complete"}')
                    return {'cleanup_finished':True,'monitor_error':None,'timed_out':False,'returncode':0}
                with patch.object(run,'verify',return_value=plan):
                    result=run.execute(root,'fixture',auth,client=Client(),gate_runner=lambda *a,**k:{'passed':True},bounded=bounded)
                self.assertEqual(result['status'],'stopped');self.assertEqual(len(calls),1)
                self.assertEqual(run.existing_cells(root)['cell-001']['decision'],'stop_shared_failure')
                self.assertTrue((root/'executions/epoch-001/execution-frozen.json').exists())

    def test_epoch_continuation_never_repeats_started_cells_or_erases_failures(self):
        with tempfile.TemporaryDirectory(dir=run.ROOT/'results') as d:
            root=Path(d);auth=root/'auth.json';once(auth,{'schema_version':'core-comparison-owner-authorization-v1','study_plan_sha256':'fixture','execution_authorized':True,'owner_instruction':'offline fixture, no model'})
            profile=run.infra.load(run.REGISTRY)['profiles'][0]
            matrix=[{'cell_id':f'cell-{i:03d}','model':profile['model'],'case_id':'fixture','case_path':'fixture.json','family':'coding','system':'mini-coding','condition':{'candidate':profile}} for i in range(1,124)]
            plan={'cells':matrix,'python':sys.executable,'resource_gate':{'blocking_process_rules':[]}}
            class Client:
                def list_running_models(self):return {'models':[]}
            attempts=[]
            def bounded(argv,directory,**kw):
                cell=argv[argv.index('--cell')+1];attempts.append(cell);directory.mkdir()
                result={'cell_id':cell,'status':'complete','deterministic_verified_success':False if cell=='cell-001' else True}
                if cell!='cell-002':once(directory.parent/'result.json',result)
                return {'cleanup_finished':True,'timed_out':cell=='cell-002','monitor_error':'foreignload' if cell=='cell-003' else None,'returncode':0}
            with patch.object(run,'verify',return_value=plan),patch.object(run,'LocalClient',side_effect=AssertionError('No runtime access')):
                first=run.execute(root,'fixture',auth,client=Client(),gate_runner=lambda *a,**k:{'passed':True},bounded=bounded)
                self.assertEqual(first['status'],'stopped');self.assertEqual(attempts,['cell-001','cell-002','cell-003'])
                original=run.infra.sha(root/'cells/cell-001/cell-frozen.json')
                with self.assertRaises(ValueError):run.execute(root,'fixture',auth,client=Client())
                second=run.execute(root,'fixture',auth,resume=True,client=Client(),gate_runner=lambda *a,**k:{'passed':True},bounded=bounded)
                self.assertEqual(second['status'],'generation_complete_pending_semantic_review')
                self.assertEqual(len(attempts),123);self.assertEqual(len(set(attempts)),123)
                self.assertEqual(run.infra.sha(root/'cells/cell-001/cell-frozen.json'),original)
                self.assertFalse(run.existing_cells(root)['cell-001']['result']['deterministic_verified_success'])
                timeout=run.existing_cells(root)['cell-002']
                self.assertEqual(timeout['trial_outcome'],'timeout');self.assertFalse(timeout['effective_task_success'])
                self.assertTrue(timeout['result']['partial_usage_unknown'])
                self.assertEqual(run.report(root,'fixture')['completed_cells'],123)


class CandidateSandboxTests(unittest.TestCase):
    def test_three_reference_artifacts_pass_unchanged_verifiers_inside_sandbox(self):
        from . import test_coding as originals
        from local_llm_benchmark.coding import verify_candidate_artifact
        entries=[('tasks/coding/dev/pagination-cycle-guard/case-whole-file-v1.2.json',originals.REFERENCE_FILE_RESPONSE),
                 ('tasks/coding/dev/async-cache-coalescing/case.json',originals.REFERENCE_ASYNC_CACHE_RESPONSE),
                 ('tasks/coding/dev/php-payment-result-migration/case.json',originals.REFERENCE_PHP_PAYMENT_RESPONSE)]
        for case,response in entries:
            with self.subTest(case=case),tempfile.TemporaryDirectory(dir=run.ROOT/'results') as d:
                with cells.coding_containment(Path(d)/'sandbox',case):result=verify_candidate_artifact(run.ROOT,Path(case),response)
                self.assertTrue(result['verified_success'],result)

    def test_public_test_process_cannot_read_hidden_or_private_files_or_open_network(self):
        from local_llm_benchmark import coding
        case='tasks/coding/dev/pagination-cycle-guard/case-whole-file-v1.2.json'
        with tempfile.TemporaryDirectory(dir=run.ROOT/'results') as d:
            directory=Path(d);workspace=directory/'workspace';workspace.mkdir();(workspace/'src').mkdir()
            with cells.coding_containment(directory/'sandbox',case):
                snippets=["from pathlib import Path;Path('allowed.txt').write_text('x')",
                    *[f"import os; os.listdir({p!r})" for p in ("/Library", "/usr", "/opt", "/Users", "/Volumes", "/private/tmp")],
                    'from pathlib import Path;Path('+repr(str(directory/'sandbox/hidden_tests_v1_2.py'))+").read_text()",
                    'from pathlib import Path;Path('+repr(str(run.ROOT/'SESSION_HANDOFF.md'))+").read_text()",
                    "import socket;socket.create_connection(('1.1.1.1',443),.2)"]
                for code in snippets:
                    r=coding._run_process([sys.executable,'-c',code],cwd=workspace,timeout_seconds=5)
                    self.assertFalse(r['passed'],r)
                    self.assertTrue('Operation not permitted' in r['stderr'] or 'Permission denied' in r['stderr'],r)


if __name__=='__main__':unittest.main()
