"""Bounded, owner-selected Mistral technical qualification; no benchmark tasks.

Each model has five immutable probes and at most fifteen model requests.
A first failed boundary stops that model. No automatic retry or fallback.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import sys
import time
from . import core_live_qualification as base
from . import core_qualification_followup as mini
from .calibration_run import LocalClient,once,save
from .comprehensive_qualification_monitor import StatusMonitor
from .qwen_core_calibration_recovery import processes,registered_services
from .mistral_profile import CONDITION,OLLAMA_VERSIONS,MistralBinding,MistralGateway,MistralSession,condition,validate_deployment,normalize_events
from .comprehensive_runtime import SixProfileBackend
from .flint_qualification import cli_identity
from .runner import utc_now
from .workflow_context import ContextAdmission
from .ollama import OllamaClient
from .mini_reasoning_history import assistant_from_events
ROOT=base.ROOT
MODULE='local_llm_benchmark.mistral_qualification'
BASE=ROOT/'results/agentic-studies/mistral-comparison-v0.1'
REGISTRY=ROOT/'models/mistral-technical-profiles-v0.1.json'
CONTEXT=131072
PROMPT=ROOT/'tasks/coding/track-b/prompts/mini-system-v0.3.txt'
KINDS=[('parity',1),('mini_json',2),('pi',4),('mirror',4),('vibe',4)]

class OwnerPause(RuntimeError):
    pass

@contextmanager
def owner_pause_signals():
    previous={s:signal.getsignal(s) for s in [signal.SIGTERM,signal.SIGINT]}
    requested=False
    def pause(signum,frame):
        nonlocal requested
        if not requested:
            requested=True
            raise OwnerPause('owner_requested_pause_signal:'+str(signum))
    for s in previous:signal.signal(s,pause)
    try:yield
    finally:
        for s,handler in previous.items():signal.signal(s,handler)

def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def host_memory():
    value=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.memorystatus_vm_pressure_level'],text=True,timeout=5).strip()
    swap=subprocess.check_output(['/usr/sbin/sysctl','vm.swapusage'],text=True,timeout=5).strip()
    return {'pressure_level':int(value),'swap_usage':swap}


class MistralBackend(SixProfileBackend):
    def stream_chat(self,payload):
        index=self.generations+1;events=[]
        path=self.directory/f'raw-native-{index:04d}.ndjson'
        with path.open('x') as out:
            for event in super().stream_chat(payload):
                out.write(json.dumps(event,ensure_ascii=False)+'\n');out.flush();events.append(event)
        normalized,audit=normalize_events(events,self.profile['reasoning_control'])
        once(self.directory/f'framing-audit-{index:04d}.json',{**audit,'raw_stream':path.name,'raw_stream_sha256':sha(path)})
        yield from normalized


def prepare(directory:Path,*,alias:str,intake:Path,ollama_version:str='0.40.17'):
    directory=directory.resolve();intake=intake.resolve()
    if directory.exists() or not directory.is_relative_to(BASE):raise ValueError('Fresh private Mistral qualification directory required')
    selected=read(intake/'owner-profile-selection.json')
    if selected.get('owner_answer')!='Ja, diese Startprofile' or selected.get('context')!=CONTEXT:
        raise ValueError('Owner-selected technical starting profiles required')
    profiles=read(REGISTRY);p=next(x for x in profiles['profiles'] if x['alias']==alias)
    client=LocalClient(15);metadata={'runtime':client.version(),'models':client.list_models(),'running':client.list_running_models(),'show':client.show_model(p['model'])}
    if ollama_version not in OLLAMA_VERSIONS or metadata['runtime'].get('version')!=ollama_version:
        raise ValueError('Explicit pinned Ollama version differs from installed runtime')
    p['ollama_version']=ollama_version
    p['profile_id']=p['profile_id'].replace('ollama04017','ollama'+ollama_version.replace('.',''))
    tag=next(t for t in metadata['models']['models'] if t['name']==p['model'])
    directory.mkdir(parents=True)
    once(directory/'profiles.json',{'schema_version':profiles['schema_version'],'profiles':[p]})
    once(directory/'metadata-before.json',metadata)
    tokenizer=next(t for t in read(intake/'tokenizer-intake.json')['models'] if t['model']==p['model'])
    once(directory/'tokenizer-binding.json',tokenizer)
    trials=[]
    for kind,n in KINDS:
        c=condition(directory/'profiles.json',context=CONTEXT,output=1 if kind=='parity' else CONTEXT-1,seed=42)
        validate_deployment(c,registry=directory/'profiles.json',runtime=metadata['runtime'],tag=tag,show=metadata['show'])
        trials.append({'trial_id':f't{len(trials)+1:02d}','kind':kind,'model':p['model'],'condition':c,'maximum_model_requests':n,'nonce':None if kind=='parity' else 'QUAL-'+secrets.token_hex(12)})
    prior=ROOT/'results/agentic-studies/ripple-qualification-v0.1/renewed-20261209T051836Z/plan.json'
    priorplan=read(prior);identities={h:cli_identity(h) for h in ['pi','mirror','vibe']}
    sources=set((ROOT/'local_llm_benchmark').glob('*.py'))|set((ROOT/'tests').glob('test_mistral*.py'))
    sources.update([REGISTRY,PROMPT,mini.SCHEMA,ROOT/'docs/mistral-technical-qualification-v0.1.md',prior,Path(tokenizer['manifest']),intake/'owner-profile-selection.json',intake/'owner-scope.json',directory/'profiles.json',directory/'metadata-before.json',directory/'tokenizer-binding.json'])
    source_defaults=ROOT/'results/agentic-dry-runs/offline-writing-workflow-v0.1/live-preparation-20261125T063844Z/upstream-source/api/types.go';sources.add(source_defaults)
    plan={'schema_version':'mistral-technical-qualification-v5','binding_condition_id':CONDITION,'runtime':metadata['runtime'],'prepared_at':utc_now(),'model':p['model'],'alias':alias,
      'owner_scope':'Both models requested; owner approved these technical starting profiles. No large172-position execution authorization.',
      'trial_seconds':3600,'maximum_model_requests':15,'aggregate_token_cap':None,'automatic_retries':False,'trials':trials,
      'resource_gate':priorplan['resource_gate'],'tokenizer':tokenizer,'identities':identities,
      'memory_policy':'Normal macOS memory pressure before/during each trial; fail closed. No consumer stops or unrelated model unloads.',
      'sleep_policy':'Owned caffeinate and independent sleep-inclusive whole-trial deadline.',
      'python':sys.executable,'python_version':sys.version,'source_sha256':{str(p):sha(p) for p in sorted(sources)},
      'framing_condition':'Raw native events saved in real time; one bounded response buffered for exact outer [THINK] split before client event replay. No generated/reconstructed thoughts.',
      'json_condition':'Both profiles forward the exact native JSON schema. Exact publisher reasoning prompt and original Mini prompt/action validator retained. Ministral must produce nonempty actual thinking and replay it in the second request. Native JSON policy from v0.3, explicit runtime binding v0.4; previous failures retained, no response repair.',
      'native_json_basis':f'Explicitly pinned Ollama v{ollama_version} llm/llama_server.go forwards response_format on the native Jinja chat path and has reasoning-aware schema support. Actual model reasoning preservation must be demonstrated by these probes, not inferred from source.',
      'empty_reasoning_policy':'v0.5: Small instruct omits only whitespace-only client reasoning placeholders with exact character accounting. Substantive thinking remains rejected. Ministral supplied reasoning remains exactly preserved.',
      'technical_output_exception':'One parity token intentionally may end length; never a quality judgment.',
      'failure_policy':'Stop at first failed boundary; preserve raw outcome; no retry or parameter fallback.',
      'limitations':'Small nonce probes; not full-window memory stress, text quality, arbitrary tools, complete-suite or vision qualification.'}
    once(directory/'plan.json',plan)
    return {'directory':str(directory),'plan_sha256':sha(directory/'plan.json'),'model':p['model'],'trials':5,'maximum_model_requests':15}


def verify(directory:Path,digest:str):
    if sha(directory/'plan.json')!=digest:raise ValueError('Mistral plan changed')
    p=read(directory/'plan.json')
    if (p['schema_version']!='mistral-technical-qualification-v5' or p.get('binding_condition_id')!=CONDITION
        or p.get('runtime',{}).get('version') not in OLLAMA_VERSIONS or p['python_version']!=sys.version
        or p['trial_seconds']!=3600 or p['maximum_model_requests']!=15 or p['aggregate_token_cap'] is not None
        or p['automatic_retries'] is not False or [(t['kind'],t['maximum_model_requests']) for t in p['trials']]!=KINDS):
        raise ValueError('Mistral qualification scope changed')
    for name,digest in p['source_sha256'].items():
        if sha(name)!=digest:raise ValueError('Mistral source changed: '+name)
    token=p['tokenizer'];prefix=token['metadata_prefix']
    with Path(token['model_blob']).open('rb') as handle:
        if hashlib.sha256(handle.read(prefix['metadata_prefix_bytes'])).hexdigest()!=prefix['metadata_prefix_sha256']:raise ValueError('Mistral GGUF metadata changed')
    if Path(token['model_blob']).stat().st_size!=token['model_bytes']:raise ValueError('Mistral GGUF size changed')
    return p


@contextmanager
def configured_tools():
    old_session,old_configure,old_payload=base.ProfileSession,base.configure_cli,mini._request_payload
    def cli(run,harness,binding,gateway,identities):
        original=base.external_protocol_overlay
        def overlay(protocol):
            value=copy.deepcopy(protocol);value.update(normal_wall_time_seconds=3600,provider_timeout_seconds=3600);value.pop('provider_profile',None)
            limits=binding.condition['limits']
            for spec in value['harnesses'].values():spec.update(context_window=limits['num_ctx'],max_tokens_per_request=limits['num_predict'],temperature=binding.profile['sampling']['temperature'])
            value['condition_overlay']=MistralSession(binding,origin=gateway.origin,deadline=gateway.deadline).stamp();return value
        base.external_protocol_overlay=overlay
        try:invocation=old_configure(run,harness,binding,gateway,identities)
        finally:base.external_protocol_overlay=original
        revised=False
        if harness=='pi' and binding.profile['reasoning_control']=='tagged_mistral_thinking':
            models=run/'agent-state/home/models.json';data=read(models)
            data['providers']['ollama']['models'][0]['reasoning']=True;save(models,data)
            argv=invocation['argv'];argv[argv.index('--thinking')+1]='high';revised=True
        if harness=='vibe':
            invocation['argv'][-1]+=f"\nWorking directory: {run/'workspace'}\nRead this exact absolute path: {run/'workspace/probe.txt'}\nUse native read_file. Do not search or use a shell."
            revised=True
        if revised:
            (run/'invocation.json').rename(run/'invocation.initial.json');once(run/'invocation.json',invocation)
        return invocation
    def payload(record,messages,schema):
        messages=copy.deepcopy(messages)
        if not messages or messages[0]['role']!='system':raise ValueError('Mini prompt missing')
        messages[0]['content']=PROMPT.read_text().strip();return old_payload(record,messages,schema)
    base.ProfileSession,base.configure_cli,mini._request_payload=MistralSession,cli,payload
    try:yield
    finally:base.ProfileSession,base.configure_cli,mini._request_payload=old_session,old_configure,old_payload


def mini_probe(output,model,nonce,origin,*,require_thinking):
    workspace=output/'mini-workspace';workspace.mkdir();path=workspace/'probe.txt';path.write_text(nonce+'\n');before=sha(path)
    messages=[{'role':'system','content':PROMPT.read_text().strip()},
              {'role':'user','content':'Read probe.txt with read_file. After receiving its content, use finish with summary equal to the file value, without surrounding whitespace. Do not write files or run tests.'}]
    record={'deployment':{'requested_model':model,'options':{'think':False,'keep_alive':'5m','temperature':0.0,'seed':42,'num_ctx':8192,'num_predict_per_turn':1600}}}
    loaded={'case':{'candidate_context':{'files':['probe.txt']}},'artifact_contract':{'allowed_path_globs':[]},'protocol':{'budgets':{'maximum_file_reads':1,'maximum_file_writes':0,'maximum_public_test_runs':0}}}
    metrics={'tool_calls':0,'file_reads':0,'file_writes':0,'public_test_runs':0,'active_wall_time_seconds':0};schema=read(mini.SCHEMA);client=OllamaClient(origin,timeout_seconds=3600)
    first_thinking='';actions=[];replayed=False
    for turn in range(2):
        payload=mini._request_payload(record,messages,schema)
        if turn:replayed=bool(first_thinking and payload['messages'][-2].get('thinking')==first_thinking)
        events=list(client.stream_chat(payload));assistant=assistant_from_events(events);parsed=mini.parse_mini_agent_action(assistant['content'])
        once(output/f'mini-turn-{turn+1}.json',{'request':payload,'events':events,'visible_response':assistant['content']})
        if parsed['status']!='valid':raise ValueError('Mini action parser rejected response; no repair/retry')
        action=parsed['value']
        if turn==0 and action!={'action':'read_file','path':'probe.txt'}:raise ValueError('Expected exactly one Mini read')
        if turn==1 and (action.get('action')!='finish' or action.get('summary')!=nonce):raise ValueError('Expected exact Mini finish')
        observation=mini.execute_mini_agent_action(ROOT,loaded,workspace,action,metrics)
        if not observation.get('ok') or events[-1].get('done_reason')!='stop':raise ValueError('Incomplete Mini action/generation')
        actions.append(action)
        if turn==0:first_thinking=assistant.get('thinking','')
        messages.extend([assistant,{'role':'user','content':json.dumps({'tool_observation':observation},ensure_ascii=False,separators=(',',':'))}])
    checks={'exact_read_then_finish':len(actions)==2,'one_real_file_read':metrics['file_reads']==1,'workspace_unchanged':sha(path)==before and sorted(p.name for p in workspace.iterdir())==['probe.txt'],'no_writes_or_tests':metrics['file_writes']==0 and metrics['public_test_runs']==0}
    if require_thinking:checks.update(nonempty_first_response_thinking=bool(first_thinking),exact_thinking_replay_in_second_client_request=replayed)
    return {'qualified':all(checks.values()),'checks':checks,'actions':actions,'replayed_thinking_characters':len(first_thinking),'thinking_required':require_thinking}

def worker(directory: Path, digest: str, trial_id: str):
    plan = verify(directory, digest)
    MODEL = plan["model"]
    trial = next(t for t in plan["trials"] if t["trial_id"] == trial_id)
    output = directory / "trials" / trial_id
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    binding = MistralBinding(trial["condition"], registry_path=directory / "profiles.json")
    backend = MistralBackend(output, deadline, binding.profile, plan["tokenizer"], trial["maximum_model_requests"])
    gateway = MistralGateway(binding, directory=output / "wire", backend=backend,
                            admission=ContextAdmission(backend.render, backend.count, context_tokens=CONTEXT), deadline=deadline)
    result = {"trial_id": trial_id, "kind": trial["kind"], "model": MODEL, "reasoning_control": binding.profile["reasoning_control"], "qualified": False}
    try:
        with gateway, configured_tools():
            if trial["kind"] == "parity":
                import urllib.request
                request = urllib.request.Request(gateway.origin+"/api/chat", json.dumps({"model": MODEL,
                    "messages": [{"role": "user", "content": "Reply briefly: token parity probe."}], "stream": False}).encode(), {"Content-Type":"application/json"})
                with backend.opener.open(request, timeout=max(.001, deadline-time.monotonic())) as response:reply=json.load(response)
                result.update(qualified=reply.get("done") is True and reply.get("eval_count") == 1,
                              checks={"one_intentionally_limited_output_token": reply.get("eval_count") == 1})
            elif trial["kind"] == "mini_json":
                result.update(mini_probe(output, MODEL, trial["nonce"], gateway.origin, require_thinking=binding.profile["reasoning_control"]=="tagged_mistral_thinking"))
            else:
                result.update(base.cli_probe(output, trial, binding, gateway, plan))
        if not result["qualified"]:raise ValueError("Technical acceptance conditions failed")
        result["status"] = "complete"
    except Exception as exc:
        result.update(status="technical_failure", qualified=False, error={"type":type(exc).__name__,"message":str(exc)})
    finally:
        result.update(model_requests=backend.generations, wire_requests=len(gateway.requests),
                      usage=[r.get("usage") for r in gateway.requests],
                      observed_thinking_characters=sum(r.get("observed_thinking_characters",0) for r in gateway.requests))
        once(output / "result.json", result)
    return 0 if result["qualified"] else 1


def execute(directory: Path, digest: str):
    with owner_pause_signals():
        return _execute(directory,digest)

def _execute(directory: Path, digest: str):
    plan = verify(directory, digest)
    MODEL = plan["model"]
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True):
        raise ValueError("Commit the reviewed technical integration before live probes")
    client = LocalClient(15)
    progress = {"status":"running", "plan_sha256":digest, "trials":[], "benchmark_task_generations":0}
    once(directory / "execution-started.json", {"at":utc_now(), "scope":"authorized technical Mistral probes only", "plan_sha256":digest,
        "source_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()})
    awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    try:
        for trial in plan["trials"]:
            verify(directory, digest)
            if (directory/'pause-after-trial.json').exists():
                raise OwnerPause('owner_requested_pause_between_technical_trials')
            progress["active_trial"] = {"trial_id":trial["trial_id"],"kind":trial["kind"],"stage":"resource_gate"}
            output = directory / "trials" / trial["trial_id"]
            output.mkdir(parents=True, exist_ok=False)
            once(output / "trial-starting.json", {"at":utc_now(), "kind":trial["kind"]})
            try:
                gate = base.run_resource_gate({"resource_gate":plan["resource_gate"],"runtime":plan["runtime"],
                        "deployment":{"name":MODEL,"digest":trial["condition"]["candidate"]["model_digest"]}}, client=client, process_reader=processes)
            except Exception as exc:
                once(output / "resource-gate-failure.json", {"type":type(exc).__name__,"message":str(exc),"evidence":getattr(exc,"evidence",None)})
                raise
            once(output / "resource-gate.json", gate)
            memory = host_memory(); once(output / "memory-before.json", memory)
            if memory["pressure_level"] != 1:raise ValueError("memory_pressure_before_trial:"+json.dumps(memory))
            clock_start, wall_start = time.monotonic(), time.time()
            monitor_status = StatusMonitor()
            def monitor():
                elapsed = max(time.monotonic()-clock_start, time.time()-wall_start)
                if elapsed >= 3600:raise TimeoutError("sleep_inclusive_whole_trial_deadline")
                if registered_services():raise ValueError("registered_foreign_consumer_service")
                mem = host_memory()
                if mem["pressure_level"] != 1:raise ValueError("memory_pressure_during_trial:"+json.dumps(mem))
                observed = monitor_status(client, MODEL, plan["resource_gate"]["blocking_process_rules"])
                with (output / "resource-monitor.jsonl").open("a") as handle:
                    handle.write(json.dumps({"at":utc_now(),"elapsed_seconds":elapsed,"memory":mem,"activity":observed})+"\n")
            watch = None
            progress["active_trial"]["stage"] = "bounded_worker"
            try:
                with base.tree_watchdog():
                    watch = base.workflow_watchdog.run_bounded([plan["python"],"-B","-m",MODULE,"worker",
                        "--directory",str(directory),"--plan-sha256",digest,"--trial",trial["trial_id"]],
                        output / "watchdog", seconds=3600, monitor=monitor)
            finally:
                progress["active_trial"]["stage"] = "cleanup_and_postflight"
                cleanup_client = LocalClient(120)
                before = cleanup_client.list_running_models()
                for model in before.get("models", []):
                    if model["name"] == MODEL and model["digest"] == trial["condition"]["candidate"]["model_digest"]:
                        cleanup_client.unload_model(MODEL)
                after = cleanup_client.list_running_models()
                once(output / "postflight.json", {"before":before,"after":after,"clean":not after.get("models")})
            result = read(output / "result.json") if (output / "result.json").exists() else {"trial_id":trial["trial_id"],"qualified":False,"status":"interrupted_inconclusive"}
            result.update(backend_empty=not after.get("models"),watchdog_passed=bool(watch and watch["cleanup_finished"] and not watch["timed_out"] and watch["monitor_error"] is None))
            progress["trials"].append(result)
            save(directory / "progress.json", progress)
            if not result["qualified"] or not result["backend_empty"] or not result["watchdog_passed"]:
                raise ValueError("first_failed_technical_boundary; no retry")
        progress.pop("active_trial",None)
        progress["status"] = "complete"
    except Exception as exc:
        progress.update(status="stopped", stopped_at=utc_now(), error={"type":type(exc).__name__,"message":str(exc)})
    finally:
        awake.terminate(); awake.wait(timeout=5)
        save(directory / "progress.json", progress)
        once(directory/'stop-reason.json',{'at':utc_now(),'status':progress['status'],
            'code':'technical_qualification_complete' if progress['status']=='complete' else
                   'owner_requested_pause' if (progress.get('error') or {}).get('type')=='OwnerPause' else
                   'technical_or_resource_boundary_failed',
            'underlying_error':progress.get('error'),'active_trial':progress.get('active_trial'),
            'completed_trials':len(progress['trials']),'automatic_retry':False})
        once(directory / "execution-frozen.json", {"at":utc_now(),"plan_sha256":digest,
            "artifacts_sha256":{str(p.relative_to(directory)):sha(p) for p in sorted(directory.rglob('*')) if p.is_file() and p.name!='execution-frozen.json'}})
    return progress


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','worker','execute']);parser.add_argument('--directory',type=Path,required=True);parser.add_argument('--intake',type=Path);parser.add_argument('--alias',choices=['small32','ministral_reasoning']);parser.add_argument('--plan-sha256');parser.add_argument('--trial');parser.add_argument('--ollama-version',choices=sorted(OLLAMA_VERSIONS),default='0.40.17');a=parser.parse_args(argv)
    if a.command=='prepare':value=prepare(a.directory,alias=a.alias,intake=a.intake,ollama_version=a.ollama_version)
    elif a.command=='worker':return worker(a.directory,a.plan_sha256,a.trial)
    else:value=execute(a.directory,a.plan_sha256)
    print(json.dumps(value,indent=2));return 0 if value.get('status','complete')=='complete' else 1
if __name__=='__main__':raise SystemExit(main())
