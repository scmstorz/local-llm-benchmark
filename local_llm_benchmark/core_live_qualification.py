"""Bounded technical probes for the selected core profiles, never a suite sweep.

Three one-token parity probes precede nine real CLI/read/tool-return probes.
Each CLI receives a fresh nonce in a read-only file, not in its instructions.
Historical controllers, registries, receipts and scoring code remain untouched.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil
import subprocess
import sys
import time
import urllib.request

from .calibration_run import LocalClient, activity, once, save
from .core_model_profiles import condition, validate_deployment
from .core_profile import ProfileBinding, ProfileSession, activate, external_protocol_overlay
from .core_profile_gateway import CoreProfileGateway
from .external_cli import _process_snapshot, _terminate_tree, runtime_identity
from .external_cli_sandbox import build_profile
from .qwen_core_calibration_recovery import processes
from .log_incident_smokes import run_resource_gate
from .runner import utc_now
from .workflow_context import ArtifactTokenizer, ContextAdmission
from . import workflow_watchdog

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT/'models/core-comparison-profiles-v0.2.json'
CONTEXT = 131072
MODULE = 'local_llm_benchmark.core_live_qualification'


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def runner_identity(blob: str, *, snapshot=None, commands=None):
    """Bind the tokenizer endpoint to exactly one live runner for this artifact."""
    snapshot = _process_snapshot() if snapshot is None else snapshot
    if commands is None:
        commands = subprocess.check_output(['/bin/ps', '-axo', 'pid=,command='], text=True)
    matches = []
    for line in commands.splitlines():
        values = line.strip().split(maxsplit=1)
        if len(values) != 2 or not values[0].isdigit():
            continue
        if blob not in values[1] or ' --model ' not in values[1] or ' --port ' not in values[1]:
            continue
        try:
            argv = shlex.split(values[1])
        except ValueError:
            continue
        if '--model' not in argv or '--port' not in argv:
            continue
        if argv[argv.index('--model')+1] != blob:
            continue
        pid = int(values[0])
        if pid not in snapshot or 'Z' in snapshot[pid]['state']:
            continue
        port = int(argv[argv.index('--port')+1])
        if not 1024 <= port <= 65535 or port == 11434:
            raise ValueError('Unqualified runner port')
        matches.append({'pid': pid, 'start': snapshot[pid]['start'],
                        'parent': snapshot[pid]['parent'], 'port': port,
                        'model_blob': blob, 'executable': str(Path(argv[0]).resolve())})
    if len(matches) != 1:
        raise ValueError('Exactly one artifact-bound tokenizer runner is required')
    return matches[0]


class Backend(LocalClient):
    def __init__(self, directory, deadline, profile, tokenizer, maximum_requests):
        super().__init__(timeout_seconds=max(.001, deadline-time.monotonic()))
        self.directory, self.deadline, self.profile = directory, deadline, profile
        self.tokenizer, self.maximum_requests = tokenizer, maximum_requests
        self.renders = self.generations = 0
        self.runner = None
        self.local_count = None
        if tokenizer['kind'] == 'artifact_json':
            sys.path.insert(0, tokenizer['runtime'])
            self.local_count = ArtifactTokenizer(Path(tokenizer['path']), tokenizer['sha256'])

    def render(self, payload):
        self.renders += 1
        prefix = self.directory/f'render-{self.renders:04d}'
        once(prefix.with_suffix('.request.json'), payload)
        value = self._request_json('POST', '/api/chat', payload)
        once(prefix.with_suffix('.response.json'), value)
        return value

    def count(self, prompt):
        if self.local_count is not None:
            return self.local_count(prompt)
        current = runner_identity(self.tokenizer['model_blob'])
        if self.runner is None:
            self.runner = current
            once(self.directory/'tokenizer-runner.json', {**current,
                 'executable_sha256': sha(current['executable']),
                 'source_basis': 'Ollama0.40.17 llama_server.go completionPromptForRequest uses tokenize(prompt,true) with shift=false. Exact installed GGUF disables automatic BOS/EOS.'})
        if current != self.runner:
            raise ValueError('Tokenizer runner identity changed')
        payload = {'content': prompt, 'add_special': True}
        request = urllib.request.Request(f"http://127.0.0.1:{current['port']}/tokenize",
                    json.dumps(payload).encode(), {'Content-Type': 'application/json'})
        with self.opener.open(request, timeout=max(.001, self.deadline-time.monotonic())) as response:
            value = json.load(response)
        tokens = value.get('tokens')
        if not isinstance(tokens, list) or not tokens or any(type(t) is not int for t in tokens):
            raise ValueError('Missing exact runner token IDs')
        once(self.directory/f'token-count-{self.renders:04d}.json', {
            'runner': current, 'add_special': True, 'prompt_sha256': hashlib.sha256(prompt.encode()).hexdigest(),
            'tokens': tokens, 'token_count': len(tokens)})
        return len(tokens)

    def stream_chat(self, payload):
        if self.generations >= self.maximum_requests:
            raise ValueError('Declared qualification request guard reached; no further inference')
        self.generations += 1
        observed = self.list_running_models()
        once(self.directory/f'resident-before-{self.generations:04d}.json', observed)
        models = observed.get('models', [])
        if (len(models) != 1 or models[0]['name'] != self.profile['model']
                or models[0]['digest'] != self.profile['model_digest']
                or models[0].get('context_length') != CONTEXT):
            raise ValueError('Actual model/context residency not qualified')
        request = urllib.request.Request('http://127.0.0.1:11434/api/chat',
            json.dumps(payload).encode(), {'Content-Type': 'application/json'})
        with self.opener.open(request, timeout=max(.001, self.deadline-time.monotonic())) as response:
            for line in response:
                event = json.loads(line)
                if event.get('error'):
                    raise ValueError(event['error'])
                yield event


def prepare(directory):
    directory = directory.resolve()
    if not directory.is_relative_to(ROOT/'results/agentic-dry-runs'):
        raise ValueError('Private preparation directory required')
    metadata, registry = load(directory/'metadata-before.json'), load(REGISTRY)
    once(directory/'profiles.json', registry)
    bindings = {}
    runtime = ROOT/'results/agentic-dry-runs/offline-writing-workflow-v0.1/live-preparation-20261125T063844Z/tokenizer-runtime'
    for p in registry['profiles']:
        model, tag = p['model'].split(':')
        manifest = Path.home()/'.ollama/models/manifests/registry.ollama.ai/library'/model/tag
        data = load(manifest)
        if model == 'nemotron-3.5-bolt':
            blob = next(x for x in data['layers'] if x['mediaType']=='application/vnd.ollama.image.model')
            bindings[p['model']] = {'kind': 'gguf_runner', 'manifest': str(manifest),
                'manifest_sha256': sha(manifest), 'model_blob': str(Path.home()/'.ollama/models/blobs'/blob['digest'].replace(':','-')),
                'model_blob_declared_digest': blob['digest'], 'metadata_prefix': load(directory/'bolt-gguf-metadata.json'),
                'note': 'Weight tensor bytes not rehashed; exact runner/path and live deployment digest bound, token IDs from same runner.'}
        else:
            layer = next(x for x in data['layers'] if x.get('name')=='tokenizer.json')
            path = Path.home()/'.ollama/models/blobs'/layer['digest'].replace(':','-')
            if sha(path) != layer['digest'].split(':')[1]:
                raise ValueError('Artifact tokenizer hash mismatch')
            bindings[p['model']] = {'kind': 'artifact_json', 'manifest': str(manifest),
                'manifest_sha256': sha(manifest), 'path': str(path), 'sha256': sha(path), 'runtime': str(runtime)}
    once(directory/'tokenizer-bindings.json', bindings)
    # Inspect the pinned CLIs and dependencies before model work, not during it.
    identities = {h: runtime_identity(ROOT,h,condition='v0.3') for h in ['mirror','vibe']}
    from .pi_v03_adapter import load_pi_v03_harness
    pi = load_pi_v03_harness(ROOT)
    identities['pi'] = {'binary': str(pi['binary'].resolve()), 'harness': pi['harness']}
    once(directory/'cli-identities.json', identities)
    trials=[]
    for kind in ['parity','pi','mirror','vibe']:
        for p in registry['profiles']:
            c=condition(p['profile_id'],num_ctx=CONTEXT,num_predict=1 if kind=='parity' else CONTEXT-1,
                        seed=42,registry_path=directory/'profiles.json')
            tag=next(x for x in metadata['models']['models'] if x['name']==p['model'])
            validate_deployment(c,tag=tag,runtime=metadata['version'],show=metadata['shows'][p['model']],registry_path=directory/'profiles.json')
            trials.append({'trial_id':f't{len(trials)+1:02d}','kind':kind,'model':p['model'],
                           'condition':c,'maximum_model_requests':1 if kind=='parity' else 4,
                           'nonce':None if kind=='parity' else 'QUAL-'+secrets.token_hex(12)})
    prior=ROOT/'results/agentic-dry-runs/qwen-reasoning-calibration-v0.1/recovery-20261125T174552Z'
    gate=load(prior/'plan.json')['resource_gate']
    sources=set((ROOT/'local_llm_benchmark').glob('*.py')) | {REGISTRY}
    sources.update(p for p in directory.rglob('*') if p.is_file())
    old=ROOT/'results/agentic-dry-runs/offline-writing-workflow-v0.1/live-preparation-20261125T063844Z/upstream-source'
    sources.update(old/r for r in ['server/routes.go','server/prompt.go','api/types.go'])
    for b in bindings.values():
        sources.add(Path(b['manifest']))
        if b['kind']=='artifact_json':sources.add(Path(b['path']))
    sources.update(p for p in runtime.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    sources.update([Path(shutil.which('node')).resolve(),Path(identities['pi']['binary']),
                    ROOT/'integrations/pi/package-lock.json'])
    plan={'schema_version':'core-profile-live-qualification-v1','prepared_at':utc_now(),
          'authorization':'Owner selected Qwenxhigh and instructed Fahr fort to bounded Bolt/Inkling and real-harness technical qualification. No full123-cell sweep.',
          'trials':trials,'maximum_model_requests':39,'maximum_active_safety_seconds':43200,
          'trial_seconds':3600,'aggregate_token_cap':None,'automatic_retries':0,
          'resource_gate':gate,'tokenizers':bindings,'identities':identities,
          'python':sys.executable,'python_version':sys.version,'source_sha256':{str(p):sha(p) for p in sorted(sources)},
          'technical_output_exception':'Three parity-only requests intentionally generate one token, may end length, never quality-scored. CLI requests use exact remaining context.',
          'tool_probe':'Read probe.txt using native tools and return its fresh nonce. Task prompt omits the nonce. Require observed tool-result nonce in a subsequent backend request, correct final answer, no workspace writes and clean termination.',
          'limitations':'Tiny read cycle only, not software quality, compaction, full-context memory stress or whole-suite qualification. Reasoning supplied by harness is recorded; missing replay is not fabricated.',
          'failure_policy':'Stop at first failed boundary. Preserve all evidence; no automatic retries or silent control changes.'}
    once(directory/'plan.json',plan)
    return {'directory':str(directory),'plan_sha256':sha(directory/'plan.json'),'trials':len(trials),'maximum_requests':39}


def verify(directory,digest):
    if sha(directory/'plan.json')!=digest:raise ValueError('Plan changed')
    plan=load(directory/'plan.json')
    if plan['python_version']!=sys.version or plan['trial_seconds']!=3600:raise ValueError('Runtime changed')
    for name,h in plan['source_sha256'].items():
        if sha(name)!=h:raise ValueError('Bound source changed: '+name)
    gguf=next(x for x in plan['tokenizers'].values() if x['kind']=='gguf_runner')
    prefix=gguf['metadata_prefix']
    with Path(gguf['model_blob']).open('rb') as f:
        if hashlib.sha256(f.read(prefix['metadata_prefix_bytes'])).hexdigest()!=prefix['metadata_prefix_sha256']:
            raise ValueError('Bound GGUF metadata changed')
    return plan


def configure_cli(run,harness,binding,gateway,identities):
    """A separate, read-only qualification fixture, not a legacy coding run."""
    state=run/'agent-state';state.mkdir()
    prompt='Read the entire file probe.txt with your native file-read tool. Then return ONLY its value, with no explanation. Do not edit files or run tests.'
    if harness=='pi':
        agent=state/'home';agent.mkdir();(state/'tmp').mkdir()
        p=binding.profile
        once(agent/'models.json',{'providers':{'ollama':{'baseUrl':gateway.origin+'/v1','api':'openai-completions','apiKey':'ollama','compat':{'supportsDeveloperRole':False,'supportsReasoningEffort':False},'models':[{'id':p['model'],'name':p['model'],'reasoning':False,'input':['text'],'contextWindow':CONTEXT,'maxTokens':CONTEXT-1,'samplingParams':{'temperature':p['sampling']['temperature'],'seed':42},'cost':{'input':0,'output':0,'cacheRead':0,'cacheWrite':0}}]}}})
        once(agent/'settings.json',{'defaultProvider':'ollama','defaultModel':p['model'],'compaction':{'enabled':True}})
        node=Path(shutil.which('node')).resolve()
        argv=[str(node),str(Path(identities['pi']['binary']).resolve()),'--mode','json','--print','--provider','ollama','--model',p['model'],'--api-key','ollama','--thinking','off','--tools','read','--no-session','--no-extensions','--no-skills','--no-prompt-templates','--no-themes','--no-context-files','--no-approve','--offline','--system-prompt','Use your file-read tool for the requested file and report its value accurately.','--',prompt]
        env={'HOME':str(agent),'PATH':str(node.parent)+':/usr/bin:/bin','TMPDIR':str(state/'tmp'),'LANG':'en_US.UTF-8','LC_ALL':'en_US.UTF-8','PI_CODING_AGENT_DIR':str(agent),'PI_OFFLINE':'1','PI_SKIP_VERSION_CHECK':'1','PI_TELEMETRY':'0'}
        runtime={'base_prefix':str(node.parents[1])};allowed=[node];stdin=''
    else:
        from . import external_cli
        protocol=external_protocol_overlay(load(ROOT/external_cli.PROTOCOLS['v0.3']))
        with activate(ProfileSession(binding,origin=gateway.origin,deadline=gateway.deadline)):
            argv,env=external_cli._configure(ROOT,run,harness,binding.profile['model'],gateway.server.server_address[1],free_port(),protocol)
        runtime=identities[harness]
        allowed=[Path(runtime['python_binary']),Path('/bin/cat'),Path('/bin/ls')]
        if harness=='mirror':
            rg=Path(shutil.which('rg')).resolve();env['MIRROR_RG_PATH']=str(rg);allowed.append(rg)
            site=ROOT/'integrations/mirror/.venv/lib/python3.12/site-packages/mirror/bin'
            allowed.extend(p.resolve() for p in site.rglob('*') if p.name in {'mirror-agent','rg'} and p.is_file())
        if harness=='vibe':argv.append(prompt);stdin=''
        else:stdin=prompt
    invocation={'harness':harness,'runtime':runtime,'gateway_port':gateway.server.server_address[1],
                'rpc_port':int(env.get('BENCHMARK_MIRROR_RPC_PORT','0')),'allowed_processes':sorted(set(map(str,allowed))),
                'argv':argv,'environment':env,'stdin':stdin}
    profile=build_profile(ROOT,run,invocation,{'readable_paths':['probe.txt'],'writable_paths':[]})
    # The historical coding builder always had writable targets. Its empty
    # literal list emits an unfiltered allow, so remove exactly that new-case
    # rule here before acceptance. Do not change its frozen coding semantics.
    empty_write='(allow file-write* )\n'
    if profile.count(empty_write)!=1:raise ValueError('Unexpected empty-write rule shape')
    profile=profile.replace(empty_write,'')
    # Node initializes inherited stdio with fcntl and aborts if those exact
    # files are denied. Child stdout is diagnostic only: acceptance is based
    # on controller-owned wire records, nonce-bearing tool input and exit code.
    logs=' '.join('(literal '+json.dumps(str(run/name))+')' for name in ['stdout.txt','stderr.txt'])
    profile+='(allow file-read* file-write* '+logs+')\n'
    (run/'sandbox.sb').write_text(profile)
    once(run/'invocation.json',invocation)
    return invocation


def free_port():
    import socket
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]


def sandbox_checks(run,invocation):
    """Exercise OS file/network denials before any candidate generation."""
    prefix=['/usr/bin/sandbox-exec','-f',str(run/'sandbox.sb')]
    if invocation['harness']=='pi':
        engine=[invocation['argv'][0],'-e']
        probes=[('read_probe',"require('fs').readFileSync('probe.txt','utf8')",True),
                ('private_read_denied',f"require('fs').readFileSync({json.dumps(str(run/'invocation.json'))},'utf8')",False),
                ('workspace_write_denied',"require('fs').writeFileSync('probe.txt','x')",False),
                ('direct_ollama_denied',"require('net').connect(11434,'127.0.0.1').on('error',e=>{throw e})",False),
                ('external_network_denied',"require('net').connect(443,'1.1.1.1').on('error',e=>{throw e})",False)]
    else:
        engine=[invocation['argv'][0],'-I','-c']
        probes=[('read_probe',"open('probe.txt').read()",True),
                ('private_read_denied',f"open({str(run/'invocation.json')!r}).read()",False),
                ('workspace_write_denied',"open('probe.txt','w').write('x')",False),
                ('direct_ollama_denied',"import socket;socket.create_connection(('127.0.0.1',11434),.2)",False),
                ('external_network_denied',"import socket;socket.create_connection(('1.1.1.1',443),.2)",False)]
    results=[]
    for name,code,expected in probes:
        r=subprocess.run([*prefix,*engine,code],cwd=run/'workspace',env=invocation['environment'],capture_output=True,text=True,timeout=15)
        denied=any(x in r.stderr for x in ['Operation not permitted','Permission denied','EPERM','EACCES'])
        results.append({'check':name,'passed':r.returncode==0 if expected else r.returncode!=0 and denied,'returncode':r.returncode,'stderr':r.stderr[-1500:]})
    once(run/'sandbox-acceptance.json',{'passed':all(x['passed'] for x in results),'checks':results,'profile_sha256':sha(run/'sandbox.sb')})
    if not all(x['passed'] for x in results):raise ValueError('Read-only OS sandbox probe failed')


def cli_probe(output,trial,binding,gateway,plan):
    run=output/'cli';(run/'workspace').mkdir(parents=True)
    (run/'workspace/probe.txt').write_text(trial['nonce']+'\n')
    before=sha(run/'workspace/probe.txt')
    invocation=configure_cli(run,trial['kind'],binding,gateway,plan['identities'])
    sandbox_checks(run,invocation)
    files=[p for p in run.rglob('*') if p.is_file()]
    once(run/'pre-execution-frozen.json',{'kind':'read_only_technical_qualification_not_coding_measurement','artifacts_sha256':{str(p.relative_to(run)):sha(p) for p in files}})
    with (run/'stdout.txt').open('x') as stdout,(run/'stderr.txt').open('x') as stderr:
        process=subprocess.Popen(['/usr/bin/sandbox-exec','-f',str(run/'sandbox.sb'),*invocation['argv']],
            cwd=run/'workspace',env=invocation['environment'],stdin=subprocess.PIPE,stdout=stdout,stderr=stderr,text=True,start_new_session=True)
        try:
            process.communicate(input=invocation['stdin'],timeout=max(.001,gateway.deadline-time.monotonic()))
        finally:
            cleanup=_terminate_tree(process);once(run/'cleanup.json',cleanup)
    requests=gateway.requests
    if not requests or any(r['status']!='complete' for r in requests):raise ValueError('Incomplete CLI backend request')
    tool_result_seen=False
    for r in requests:
        native=load(gateway.directory/f"request-{r['sequence']:04d}.upstream.json")
        if any(m.get('role')=='tool' and trial['nonce'] in m.get('content','') for m in native['messages']):tool_result_seen=True
    events=[json.loads(line) for line in (gateway.directory/f"request-{requests[-1]['sequence']:04d}.upstream.ndjson").read_text().splitlines()]
    final=''.join(x.get('message',{}).get('content','') for x in events)
    checks={'cli_returncode_zero':process.returncode==0,'tool_result_nonce_observed':tool_result_seen,
            'exact_final_nonce':final.strip()==trial['nonce'],'workspace_unchanged':sha(run/'workspace/probe.txt')==before and sorted(p.name for p in (run/'workspace').iterdir())==['probe.txt'],
            'last_generation_stop':events[-1].get('done_reason')=='stop','owned_cli_cleanup_passed':cleanup['passed']}
    return {'qualified':all(checks.values()),'checks':checks,'final_answer':final}


def worker(directory,digest,trial_id):
    plan=verify(directory,digest);trial=next(x for x in plan['trials'] if x['trial_id']==trial_id)
    output=directory/'trials'/trial_id;deadline=float(os.environ['LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC'])
    binding=ProfileBinding(trial['condition'],registry_path=directory/'profiles.json')
    backend=Backend(output,deadline,binding.profile,plan['tokenizers'][trial['model']],trial['maximum_model_requests'])
    gateway=CoreProfileGateway(binding,directory=output/'wire',backend=backend,
        admission=ContextAdmission(backend.render,backend.count,context_tokens=CONTEXT),deadline=deadline)
    result={'trial_id':trial_id,'kind':trial['kind'],'model':trial['model'],'think':binding.profile['think'],'status':'started'}
    try:
        with gateway:
            if trial['kind']=='parity':
                request=urllib.request.Request(gateway.origin+'/api/chat',json.dumps({'model':trial['model'],'messages':[{'role':'user','content':'Reply briefly: token parity probe.'}],'stream':False}).encode(),{'Content-Type':'application/json'})
                with backend.opener.open(request,timeout=max(.001,deadline-time.monotonic())) as r:reply=json.load(r)
                result.update(qualified=reply.get('done') is True and reply.get('eval_count')==1)
            else:
                if trial['kind'] in {'mirror','vibe'}:
                    observed=runtime_identity(ROOT,trial['kind'],condition='v0.3')
                    if observed!=plan['identities'][trial['kind']]:raise ValueError('Installed CLI runtime changed')
                    once(output/'cli-runtime-current.json',observed)
                result.update(cli_probe(output,trial,binding,gateway,plan))
        if not result.get('qualified'):raise ValueError('Technical probe requirements not satisfied')
        result['status']='complete'
    except Exception as e:result.update(status='technical_failure',qualified=False,error={'type':type(e).__name__,'message':str(e)})
    finally:
        result['model_requests']=backend.generations;result['wire_requests']=len(gateway.requests)
        result['usage']=[x.get('usage') for x in gateway.requests]
        result['observed_thinking_characters']=sum(x.get('observed_thinking_characters',0) for x in gateway.requests)
        once(output/'result.json',result)
    return 0 if result['status']=='complete' else 1


@contextmanager
def tree_watchdog():
    original=workflow_watchdog.stop_group
    def terminate(process):
        result=_terminate_tree(process)
        if not result['passed']:raise RuntimeError('Owned worker descendants remain')
        return result
    workflow_watchdog.stop_group=terminate
    try:yield
    finally:workflow_watchdog.stop_group=original


def execute(directory,digest):
    plan=verify(directory,digest);client=LocalClient(15)
    progress={'plan_sha256':digest,'status':'running','trials':[]}
    once(directory/'execution-started.json',{'at':utc_now(),'plan_sha256':digest,'scope':'Only bounded technical qualification; no performance suite.'})
    awake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
    try:
        for trial in plan['trials']:
            verify(directory,digest);output=directory/'trials'/trial['trial_id'];output.mkdir(parents=True,exist_ok=False)
            profile=trial['condition']['candidate']
            gate=run_resource_gate({'resource_gate':plan['resource_gate'],'runtime':{'version':profile['ollama_version']},'deployment':{'name':profile['model'],'digest':profile['model_digest']}},client=client,process_reader=processes)
            once(output/'resource-gate.json',gate)
            def monitor():
                if any(r.get('elapsed')=='service_registration' for r in processes()):raise ValueError('Consumer service restarted')
                observed=activity(client,profile['model'],plan['resource_gate']['blocking_process_rules'])
                with (output/'resource-monitor.jsonl').open('a') as f:f.write(json.dumps(observed)+'\n')
            watch=None
            try:
                with tree_watchdog():watch=workflow_watchdog.run_bounded([plan['python'],'-B','-m',MODULE,'worker','--directory',str(directory),'--plan-sha256',digest,'--trial',trial['trial_id']],output/'watchdog',seconds=3600,monitor=monitor)
            finally:
                before=client.list_running_models()
                for m in before.get('models',[]):
                    if m['name']==profile['model'] and m['digest']==profile['model_digest']:client.unload_model(m['name'])
                after=client.list_running_models();once(output/'postflight.json',{'before':before,'after':after,'clean':not after.get('models')})
            result=load(output/'result.json') if (output/'result.json').exists() else {'trial_id':trial['trial_id'],'status':'interrupted_inconclusive','qualified':False}
            result.update(backend_empty=not after.get('models'),watchdog_passed=watch['cleanup_finished'] and not watch['timed_out'] and watch['monitor_error'] is None)
            progress['trials'].append(result);save(directory/'progress.json',progress)
            if not result.get('qualified') or not result['backend_empty'] or not result['watchdog_passed']:raise ValueError('Qualification stopped; no automatic retry')
        progress['status']='complete'
    except Exception as e:progress.update(status='stopped',error={'type':type(e).__name__,'message':str(e)})
    finally:
        awake.terminate();awake.wait(timeout=5);save(directory/'progress.json',progress)
        once(directory/'execution-frozen.json',{'at':utc_now(),'plan_sha256':digest,'artifacts_sha256':{str(p.relative_to(directory)):sha(p) for p in sorted(directory.rglob('*')) if p.is_file() and p.name!='execution-frozen.json'}})
    return progress


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['prepare','worker','execute']);p.add_argument('--directory',type=Path,required=True);p.add_argument('--plan-sha256');p.add_argument('--trial');a=p.parse_args()
    if a.command=='prepare':result=prepare(a.directory)
    elif a.command=='worker':return worker(a.directory,a.plan_sha256,a.trial)
    else:result=execute(a.directory,a.plan_sha256)
    print(json.dumps(result,indent=2));return 0 if result.get('status','complete')=='complete' else 1


if __name__=='__main__':raise SystemExit(main())
