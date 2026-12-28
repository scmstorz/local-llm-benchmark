"""Cascade 3 uses boolean Thinking and its own sampling for every interface."""
import time
from local_llm_benchmark import external_cli
from local_llm_benchmark.ollama import OllamaClient
from tests.test_mistral_suite_lifecycles import MistralFixtureBackend
from tests.test_core_profile import FixtureBackend
from tests.test_ripple_suite_lifecycles import replies
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import cascade_qualification as tech
from local_llm_benchmark import cascade_suite as suite


class CascadeFixture(MistralFixtureBackend):
    show_model = FixtureBackend.show_model

    def render(self, request):
        return {'model':suite.MODEL, '_debug_info':{'rendered_template':'fixture'}}

    def count(self, prompt):
        return 10

    @property
    def generations(self):
        return len(self.requests)


class CascadeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.registry = self.root / "profiles.json"
        self.profile = copy.deepcopy(tech.PROFILE)
        self.write_profile()

    def write_profile(self):
        self.registry.write_text(json.dumps({"schema_version": "model-starting-profiles-v2",
                                              "profiles": [self.profile]}))

    def test_native_and_translated_controls(self):
        for seed in (42, 314159):
            binding = tech.ProfileBinding(tech.condition(self.registry, seed=seed), registry_path=self.registry)
            for api in ("native", "openai"):
                msg = {"model": "robit/nemotron-labs-cascade-3-30b-a3b:q8_0", "messages": [{"role": "user", "content": "Hallo"}]}
                if api == "native":
                    msg.update(think=False, options={"temperature": 0, "top_k": 20, "seed": 1})
                else:
                    msg.update(temperature=0, reasoning_effort="low", max_tokens=50)
                result, _ = binding.prepare(msg, api=api)
                self.assertEqual(result["think"], True)
                self.assertEqual(result["options"], dict(temperature=1, top_p=.95,
                                                         seed=seed, num_ctx=131072, num_predict=131071))
                self.assertIs(result["truncate"], False)
                self.assertIs(result["shift"], False)

    def test_deployment(self):
        show = {"capabilities": ["completion", "tools", "thinking"],
                "parameters": 'num_ctx 1048576\nstop "</s>"\nstop "<|im_end|>"\ntemperature 1\ntop_p 0.95',
                "model_info": {"general.architecture":"nemotron_h_moe","nemotron_h_moe.context_length":1048576},
                "details":{"runner":"llamacpp","format":"gguf","quantization_level":"Q8_0"},
                "renderer":"nemotron-3-nano","parser":"nemotron-3-nano",
                "thinking":{"values":[False,True],"default":True}}

        def verify(**update):
            return tech.validate_deployment(tech.condition(self.registry), registry=self.registry,
                 runtime={"version": "0.40.25"}, tag={"name": tech.MODEL, "digest": tech.DIGEST},
                 show={**show, **update})

        self.assertEqual(verify()["requested_think"], True)
        for altered in ({"renderer": "glimmer"}, {"details": {**show["details"], "runner": "mlx"}},
                        {"parameters": show["parameters"].replace("0.95", "0.9")}, {"thinking": {"values": ["high"]}}):
            with self.assertRaises(ValueError):
                verify(**altered)

    def test_changed_profile_and_capacity_refused(self):
        for key, value in (("think", "high"), ("model_digest", "1"*64), ("model", "other:30b")):
            self.profile = {**tech.PROFILE, key: value}
            self.write_profile()
            with self.assertRaises(ValueError):
                tech.condition(self.registry)
        self.profile = tech.PROFILE
        self.write_profile()
        for changed in ({"seed": 0}, {"output": 32768}, {"context": 1048576}):
            with self.assertRaises(ValueError):
                tech.condition(self.registry, **changed)

    def test_controller_restoration_and_no_self_authorization(self):
        prior = suite.controller.MODULE, suite.controller.verify, suite.controller.runtime
        with suite.configured():
            self.assertEqual(suite.controller.MODULE, suite.MODULE)
            with self.assertRaises(RuntimeError):
                with suite.configured():
                    pass
        self.assertEqual(prior, (suite.controller.MODULE, suite.controller.verify, suite.controller.runtime))
        tech.once(self.root / "plan.json", {})
        tech.once(self.root / "authorization.json", {"execution_authorized": True})
        with self.assertRaises(ValueError):
            suite.authorization(self.root, tech.sha(self.root / "plan.json"))

    @unittest.skipUnless((suite.HISTORICAL / "study-v0.1/coverage-and-reuse.json").is_file()
                         and suite.SECOND_REPORT.is_file(), "Local archives required")
    def test_matching_both_archived_qwens(self):
        rows = tech.read(suite.HISTORICAL / "study-v0.1/coverage-and-reuse.json")["positions"]
        cases = tech.read(suite.HISTORICAL / "program-v1/catalog.json")["cases"]
        cells = suite.suite_cells(rows, cases, self.registry)
        suite.check_archives(cells)
        self.assertEqual(len({c["cell_id"] for c in cells}), 86)
        second = tech.read(suite.SECOND_REPORT)
        row = next(r for r in second["by_case"] if r["model"] == suite.SECOND_MODEL)
        row["seed_results"][0]["seed"] = -1
        invalid = self.root / "altered.json"
        tech.once(invalid, second)
        with patch.object(suite, "SECOND_REPORT", invalid), self.assertRaises(ValueError):
            suite.check_archives(cells)
        baseline = next(r for r in rows if r["model"] == tech.REFERENCE)
        baseline["condition"]["candidate"]["sampling"]["top_k"] = 64
        with self.assertRaises(ValueError):
            suite.suite_cells(rows, cases, self.registry)


    @unittest.skipUnless(os.environ.get("CASCADE_OFFLINE_REGISTRY"), "Installed CLI fixtures required")
    def test_worker_lifecycles(self):
        registry = Path(os.environ["CASCADE_OFFLINE_REGISTRY"])
        report = Path(os.environ["CASCADE_OFFLINE_REPORT"])
        cases = suite.read(suite.HISTORICAL/'program-v1/catalog.json')['cases']
        rows = suite.read(suite.HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions']
        matrix = suite.suite_cells(rows, cases, registry)
        selected = [next(c for c in matrix if c['system']==system and
                         (c['family']!='coding' or 'async-cache' in c['case_id'])) for system in sorted(suite.core.SYSTEMS)]
        selected += [next(c for c in matrix if c['case_id']==case['case_id'])
                     for case in cases if case['family']=='practical_text']
        identities = {h:suite.cli_identity(h) for h in ('pi','mirror','vibe')}
        original = OllamaClient.stream_chat
        observations = []

        def guarded(client,payload):
            if client.host.rstrip('/').endswith(':11434'):
                raise AssertionError('Real Ollama generation forbidden')
            yield from original(client,payload)

        def metadata(client,method,path,payload=None):
            if path == '/api/version': return backend.version()
            if path == '/api/tags': return backend.list_models()
            if path == '/api/show': return backend.show_model(payload['model'])
            if path == '/api/ps': return {'models':[]}
            if path == '/api/generate' and payload.get('keep_alive') == 0: return {'done':True}
            raise AssertionError('Unexpected endpoint '+path)

        def external_gate(root,path,invocation,permission):
            a = suite.read(permission)
            self.assertEqual(a['run_manifest_sha256'],suite.sha(path/'run.json'))
            self.assertEqual(a['master_authorization']['study_plan_sha256'],'offline-only')
            return {'passed':True,'fixture_admission':True}

        with tempfile.TemporaryDirectory(dir=suite.ROOT/'results') as name:
            d = Path(name)
            (d/'profiles.json').write_bytes(registry.read_bytes())
            plan = {'cells':selected,'tokenizers':{suite.ALIAS:{}},'identities':identities,
                    'emergency_controller_steps':20,'resource_gate':{'empty_state_observation_seconds':30,
                    'blocking_process_rules':[{'pattern':'fixture','rule_id':'fixture'}]}}
            for cell in selected:
                system = cell['system']
                output = d/'cells'/cell['cell_id']
                output.mkdir(parents=True)
                suite.once(output/'resource-gate.json', {'passed':True})
                binding = suite.ProfileBinding(cell['condition'],registry_path=registry)
                backend = CascadeFixture(binding,copy.deepcopy(replies(cell)))
                backend.output = output
                with (self.subTest(system=system,case=cell['case_id']),
                      patch.object(suite,'verify',return_value=plan),
                      patch.object(suite,'authorization',return_value={'study_plan_sha256':'offline-only'}),
                      patch.object(suite,'SixProfileBackend',return_value=backend),
                      patch.object(OllamaClient,'_request_json',metadata),
                      patch.object(OllamaClient,'stream_chat',guarded),
                      patch.object(external_cli,'_live_gate',external_gate),
                      patch.dict(os.environ, {'LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC':str(time.monotonic()+90)})):
                    code = suite.worker(d,'offline-only',cell['cell_id'])
                    result = suite.read(output/'result.json')
                    self.assertEqual(code,0,result)
                    self.assertEqual(result['status'],'complete')
                    self.assertTrue(backend.requests)
                    for request in backend.requests:
                        self.assertIs(request['think'], True)
                        self.assertFalse(request['truncate'] or request['shift'])
                        for k, v in suite.PROFILE['sampling'].items():
                            self.assertEqual(request['options'][k], v)
                        self.assertEqual(request['options']['num_ctx'],131072)
                        self.assertEqual(request['options']['temperature'],binding.profile['sampling']['temperature'])
                        self.assertEqual(request['options']['seed'],cell['seed'])
                    if system == 'mini-coding':
                        m = [m for m in backend.requests[1]['messages'] if m['role']=='assistant'][-1]
                        self.assertEqual(m['thinking'],'Synthetic reasoning')
                    if system in {'direct-coding','mini-coding'}:
                        self.assertTrue(result['deterministic_verified_success'])
                    if system in {'pi-coding','mirror','vibe'}:
                        self.assertFalse(result['deterministic_verified_success'])
                    observations.append(dict(alias=suite.ALIAS,system=system,case_id=cell['case_id'],
                                             fixture_requests=backend.generations,task_status=result['task_status']))
        self.assertEqual(len(observations),15)
        suite.once(report,dict(real_model_generations=0,installed_cli_execution=True,
                real_ollama_generation_guard='forbidden',observations=observations,profile_sha256=suite.sha(registry)))
        suite.offline_admission(report, cases, registry)
