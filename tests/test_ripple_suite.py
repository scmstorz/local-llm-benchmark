"""Ripple suite admission, coverage and pause tests without Ollama."""
from contextlib import ExitStack, nullcontext
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from local_llm_benchmark import ripple_suite as suite
from local_llm_benchmark import mistral_suite as shared


class RippleSuiteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.registry = self.root/'profiles.json'
        self.profile = dict(model=suite.MODEL, model_digest='a'*64, profile_id='fixture',
                            ollama_version='0.40.22', reasoning_control='model_managed_no_switch',
                            history_policy='preserve_supplied', renderer='ripple', parser='ripple',
                            maximum_context_tokens=1048576, sampling={'temperature':0.8})
        suite.once(self.registry, dict(schema_version='ripple-starting-profile-v1', profiles=[self.profile]))
        self.cases = []
        for fam, n in suite.FAMILIES.items():
            groups = {
                'coding': [['direct-coding','mini-coding','pi-coding','mirror','vibe']]*3,
                'log_investigation': [['mini-log','pi-log']]*3,
                'multi_format_documents': [['mini-rollout','pi-rollout','canonical-rollout'],
                                           ['pi-supplier','mini-supplier']],
                'practical_text': [['direct-practical']]*2
            }.get(fam, [['direct-text']]*(n//2))
            for group in groups:
                self.cases.append(dict(case_id=str(len(self.cases)), family=fam, systems=group,
                                       case_path='fixture', case_sha256='fixture', comparison_block='test'))
        self.rows = []
        for rep, seed in enumerate((42,314159),1):
            for case in self.cases:
                for system in case['systems']:
                    self.rows.append(dict(**case, position_id=f'p{len(self.rows):03d}', model='qwen3.8:27b-mlx',
                                          system=system, seed=seed, repetition=rep, block=1))
        self.cells = suite.suite_cells(self.rows,self.cases,self.registry)

    def test_exact_matrix_and_sampler(self):
        self.assertEqual(len(self.cells),86)
        self.assertEqual([c['seed'] for c in self.cells],[42]*43+[314159]*43)
        self.assertEqual(self.cells[-1]['cell_id'],'r086')
        for c in self.cells:
            self.assertEqual(c['condition']['candidate'],self.profile)
            self.assertEqual(c['condition']['limits']['num_ctx'],131072)
            self.assertEqual(c['condition']['limits']['seed'],c['seed'])
            self.assertEqual(c['maximum_model_requests'],1 if c['system'].startswith('direct-') else 10000)
        with self.assertRaises(ValueError):
            suite.suite_cells(self.rows[:-1]+[self.rows[0]], self.cases, self.registry)

    def test_offline_profile_and_missing_lifecycle(self):
        seen = set()
        observations = []
        for cell in self.cells[:43]:
            if cell['system'] not in seen or cell['family']=='practical_text':
                observations.append(dict(alias=suite.ALIAS, system=cell['system'],
                                         case_id=cell['case_id'],fixture_requests=1))
                seen.add(cell['system'])
        data = dict(real_model_generations=0,installed_cli_execution=True,real_ollama_generation_guard='forbidden',
                    observations=observations,profile_sha256=suite.sha(self.registry))
        path=self.root/'report.json'
        suite.once(path,data)
        suite.offline_admission(path,self.cases,self.registry)
        for override in [dict(observations=observations[:-1]),dict(profile_sha256='changed'),dict(real_model_generations=1)]:
            path.write_text(json.dumps({**data,**override}))
            with self.assertRaises(ValueError):
                suite.offline_admission(path,self.cases,self.registry)

    def test_approval_is_specific_to_the_plan_and_review(self):
        plan = dict(profiles_sha256={'ripple':'test'},evaluation_sha256='test',technical_admission_sha256='test')
        suite.once(self.root/'plan.json',plan)
        digest = suite.sha(self.root/'plan.json')
        (self.root/'PLAN.md').write_text('measured plan')
        auth = dict(**plan,schema_version='ripple-suite-owner-authorization-v1',execution_authorized=True,
                    study_plan_sha256=digest, review_sha256=suite.sha(self.root/'PLAN.md'),
                    performance_profiles_accepted=True,benchmark_task_contracts_unchanged=True,owner_instruction='fixture')
        path = self.root/'authorization.json'
        suite.once(path,auth)
        self.assertEqual(suite.authorization(self.root,digest),auth)
        for k in ('performance_profiles_accepted','execution_authorized','study_plan_sha256','review_sha256','profiles_sha256'):
            path.write_text(json.dumps({**auth,k:False}))
            with self.assertRaises(ValueError):
                suite.authorization(self.root,digest)

    def test_controller_restores_shared_module_on_failure(self):
        original = vars(shared).copy()
        with self.assertRaises(RuntimeError):
            with suite.configured():
                self.assertIs(shared.MistralBinding,suite.RippleBinding)
                self.assertIs(shared.qualification.MistralBackend,suite.core.StudyBackend)
                self.assertEqual(shared.MODULE,suite.MODULE)
                raise RuntimeError('test')
        for key in ('MODULE','verify','authorization','MistralBinding','runtime','qualification'):
            self.assertIs(getattr(shared,key),original[key])

    def simulate(self, pressure):
        stack = ExitStack()
        self.addCleanup(stack.close)
        client = Mock()
        client.list_running_models.return_value={'models':[]}
        calls = []
        def bounded(argv, output, **kwargs):
            self.assertIn(suite.MODULE,argv)
            output.mkdir()
            kwargs['monitor']()
            calls.append(output.parent.name)
            suite.once(output.parent/'result.json',dict(status='complete'))
            if len(calls)==1:
                suite.once(self.root/'pause-after-cell.json',dict(owner_requested=True))
            return dict(cleanup_finished=True,monitor_error=None,timed_out=False,returncode=0)
        plan = dict(cells=self.cells[:3],python='fixture',mode='suite',resource_gate={'blocking_process_rules':[]})
        for obj, attr, mock in [
                (suite,'verify',lambda *a: plan), (suite,'authorization',lambda *a: {}),
                (shared,'LocalClient',lambda *a:client),(shared,'registered_services',lambda:[]),
                (shared,'StatusMonitor',lambda:lambda *a:{}),
                (shared.subprocess,'check_output',lambda *a,**kw:''),(shared.subprocess,'Popen',Mock()),
                (suite.technical,'host_memory',lambda:dict(pressure_level=pressure)),
                (shared.infra,'run_resource_gate',lambda *a,**kw:dict(passed=True)),
                (shared.infra,'tree_watchdog',nullcontext),(shared.infra.workflow_watchdog,'run_bounded',bounded)]:
            stack.enter_context(patch.object(obj,attr,mock))
        return calls

    def test_boundary_pause_preserves_started_positions(self):
        calls = self.simulate(1)
        self.assertEqual(suite.execute(self.root,'fixture')['status'],'paused')
        self.assertEqual(calls,['r001'])
        self.assertEqual(suite.read(self.root/'executions/epoch-001/stop-reason.json')['code'],'owner_pause')
        self.assertEqual(suite.execute(self.root,'fixture',resume=True)['status'],'generation_complete_pending_semantic_review')
        self.assertEqual(calls,['r001','r002','r003'])

    def test_pressure_gate_does_not_consume_a_position(self):
        calls = self.simulate(2)
        self.assertEqual(suite.execute(self.root,'fixture')['stop_reason']['code'],'memory_pressure')
        self.assertEqual(calls,[])
        self.assertEqual(suite.core.existing_cells(self.root),{})
