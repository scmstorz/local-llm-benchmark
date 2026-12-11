"""Prospective Flint 256K capacity probes, not a long-document quality benchmark."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import random
import re
import secrets
import subprocess
import sys
import time
import urllib.request

from . import flint_qualification as q
from . import flint_mini_history_qualification as history
from .workflow_context import ArtifactTokenizer, ContextAdmission

MODULE = "local_llm_benchmark.flint_context_qualification"
SCHEMA = "flint-context-qualification-v1"
CONTEXT = 262144
MINIMUM_OUTPUT_ROOM = 32768
STAGES = [("parity", 1), ("recall_32k", 1), ("recall_128k", 1),
          ("recall_224k", 1), ("mini_json", 2)]
_HOST_MEMORY = q.host_memory


def memory():
    value = _HOST_MEMORY()
    text = subprocess.check_output(['/usr/bin/vm_stat'], text=True, timeout=5)
    page_size = int(re.search(r'page size of (\d+) bytes', text).group(1))
    pages = {name.strip(): int(number) for name, number in re.findall(r'^([^:\n]+):\s+(\d+)\.', text, re.M)}
    raw = subprocess.check_output(['ps','-axo','pid=,ppid=,rss=,comm='], text=True, timeout=5)
    runners = []
    for line in raw.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4 and ('mlx' in parts[3].lower() or 'llama-server' in parts[3].lower()):
            runners.append({'pid':int(parts[0]), 'parent_pid':int(parts[1]),
                            'rss_bytes':int(parts[2])*1024, 'executable':parts[3]})
    value.update(page_size_bytes=page_size, free_pages_bytes=pages.get('Pages free',0)*page_size,
                 compressor_physical_bytes=pages.get('Pages occupied by compressor',0)*page_size,
                 runner_rss_snapshots=runners)
    return value


def render_text(messages):
    """Pinned Flint bare text rendering, cross-checked against the live renderer."""
    if [m['role'] for m in messages] != ['system','user'] or any('<' in m['content'] or '\x00' in m['content'] for m in messages):
        raise ValueError('Only role-delimiter-free plain text fixtures are supported')
    # Ollama 0.40.17 routes.go sets Think=true when the request omits think
    # and model.Thinking() is nil. Flint then appends this opening marker.
    return '<|system|>'+messages[0]['content']+'<|user|>'+messages[1]['content']+'<|assistant|><think>'


def fixture(target_tokens, count, *, seed, values):
    """Diverse synthetic notes; three target facts near 5%, 50%, 95% of the input."""
    if not 4096 <= target_tokens <= CONTEXT-MINIMUM_OUTPUT_ROOM or set(values) != {'anfang','mitte','ende'}:
        raise ValueError('Explicit fixture size and three truth values required')
    rng = random.Random(seed)
    notes = []
    for index in range(target_tokens//30+128):
        notes.append(f"Notiz {index+1:06d}: Standort {rng.choice(['Bremen','Ulm','Erfurt','Kiel','Bonn','Mainz'])}; "
                     f"Vorgang {rng.getrandbits(48):012x}; Bestand {rng.randrange(10,9000)} Einheiten; "
                     f"Prüfung am {rng.randrange(1,29):02d}.{rng.randrange(1,13):02d}.2026. "
                     f"Kategorie {rng.choice(['Wartung','Lieferung','Archiv','Schulung','Planung'])}. "
                     f"Die interne Notiz betrifft {rng.randrange(2,90)} offene Vorgänge und enthält keinen gesuchten Prüfwert.\n")
    system = ('Dies ist eine technische Kontextprüfung mit fiktiven Unterlagen. '
              'Lies die Unterlagen und übernimm ausschließlich die drei expliziten PRUEFEINTRAG-Werte. '
              'Gib genau ein JSON-Objekt mit den Schlüsseln anfang, mitte und ende aus. '
              'Hintergrundnotizen sind keine Prüfeinträge. Erfinde keine Werte.')
    question = '\nAUFTRAG: Welche Werte stehen in PRUEFEINTRAG ANFANG, MITTE und ENDE? Antworte nur mit dem JSON-Objekt.\n'

    def build(n):
        positions = [(n//20,'anfang'), (n//2,'mitte'), (19*n//20,'ende')]
        chunks, offsets, length = ['FIKTIVE UNTERLAGEN\n'], {}, len('FIKTIVE UNTERLAGEN\n')
        for index in range(n+1):
            for position, key in positions:
                if index == position:
                    block = f'PRUEFEINTRAG {key.upper()}: Der gesuchte Prüfwert lautet {values[key]}.\n'
                    offsets[key] = length
                    chunks.append(block); length += len(block)
            if index < n:chunks.append(notes[index]); length += len(notes[index])
        messages = [{'role':'system','content':system}, {'role':'user','content':''.join(chunks)+question}]
        return messages, offsets

    low, high = 1, len(notes)
    while low < high:
        mid = (low+high+1)//2
        if count(render_text(build(mid)[0])) <= target_tokens:low = mid
        else:high = mid-1
    messages, offsets = build(low); rendered = render_text(messages); actual = count(rendered)
    if not target_tokens-512 <= actual <= target_tokens or CONTEXT-actual < MINIMUM_OUTPUT_ROOM:
        raise ValueError('Fixture target or reserved answer capacity not met')
    prefix = '<|system|>'+system+'<|user|>'
    fractions = {key: count(prefix+messages[1]['content'][:offset])/actual for key, offset in offsets.items()}
    if not (0 < fractions['anfang'] < .1 and .4 < fractions['mitte'] < .6 and .9 < fractions['ende'] < 1):
        raise ValueError('Fixture facts are not distributed across the input')
    return {'messages':messages, 'expected_answer':values, 'target_input_tokens':target_tokens,
            'offline_input_tokens':actual, 'available_output_tokens':CONTEXT-actual,
            'fact_position_fractions':fractions, 'background_note_count':low,
            'rendered_prompt_sha256':hashlib.sha256(rendered.encode()).hexdigest()}


def prepare(directory: Path, prior: Path, continuation: Path | None = None):
    directory, prior = directory.resolve(), prior.resolve()
    if not directory.is_relative_to(q.ROOT/'results/agentic-studies/flint-context-v0.1') or (directory/'plan.json').exists():
        raise ValueError('Fresh Flint context preparation required')
    auth = q.read(directory/'owner-scope.json')
    if auth.get('context_262144_and_longer_inputs_authorized') is not True or auth.get('large_comparison_authorized') is not False:
        raise ValueError('Technical context-only owner authorization required')
    old = q.read(prior/'plan.json'); frozen = q.read(prior/'execution-frozen.json')
    for name, digest in frozen['artifacts_sha256'].items():
        if q.sha(prior/name) != digest:raise ValueError('Previous evidence drift')
    if q.read(prior/'progress.json')['status'] != 'complete':raise ValueError('Completed Mini history qualification required')
    for name in ['profiles.json','tokenizer-binding.json']:q.once(directory/name,q.read(prior/name))
    client=q.LocalClient(15)
    metadata={'runtime':client.version(),'models':client.list_models(),'running':client.list_running_models(),'show':client.show_model(q.MODEL)}
    q.once(directory/'metadata-before.json',metadata)
    token=old['tokenizer'];sys.path.insert(0,token['runtime']);counter=ArtifactTokenizer(Path(token['path']),token['sha256'])
    continuation_plan = None
    if continuation is not None:
        continuation = continuation.resolve()
        cf = q.read(continuation/'execution-frozen.json')
        for name, digest in cf['artifacts_sha256'].items():
            if q.sha(continuation/name) != digest:raise ValueError('Stopped context evidence drift')
        previous = q.read(continuation/'plan.json')
        observed = q.read(continuation/'progress.json')
        c02 = q.read(continuation/'trials/c02/result.json')
        if (observed['status'] != 'stopped' or [t['trial_id'] for t in observed['trials']] != ['c01','c02']
                or not c02['checks']['exact_three_fact_answer'] or not c02['checks']['complete_generation']
                or c02['input_tokens'] != 32737 or c02['checks']['offline_live_renderer_match'] is not False):
            raise ValueError('Only the diagnosed renderer-calibration stop admits this continuation')
        for trial in previous['trials'][2:]:
            if (continuation/'trials'/trial['trial_id']).exists():raise ValueError('Never repeat a started context probe')
        data = q.read(continuation/previous['trials'][1]['fixture'])
        rendered = q.read(continuation/'trials/c02/render-0001.response.json')['_debug_info']['rendered_template']
        if rendered != render_text(data['messages']) or counter(rendered) != c02['input_tokens']:
            raise ValueError('Corrected renderer does not match preserved live evidence')
        continuation_plan = {'prior_preparation':str(continuation), 'prior_execution_freeze_sha256':q.sha(continuation/'execution-frozen.json'),
                             'excluded_started_trials':['c01','c02'], 'admitted_unstarted_trials':['c03','c04','c05'],
                             'reason':'Correct offline prompt calibration for the observed Ollama-default <think> marker; backend/native token parity and 32K recall had passed.',
                             'previous_attempts_preserved':True, 'same_condition_retry':False}
    trials=[]
    selected = STAGES if continuation is None else STAGES[2:]
    for kind, maximum in selected:
        c=q.condition(directory/'profiles.json',context=CONTEXT,output=1 if kind=='parity' else CONTEXT-1)
        tag=next(t for t in metadata['models']['models'] if t['name']==q.MODEL)
        q.validate_deployment(c,registry=directory/'profiles.json',runtime=metadata['runtime'],tag=tag,show=metadata['show'])
        trial={'trial_id':f'c{len(trials)+1+(0 if continuation is None else 2):02d}','kind':kind,'model':q.MODEL,'condition':c,'maximum_model_requests':maximum,'nonce':None}
        if kind.startswith('recall_'):
            target={'recall_32k':32768,'recall_128k':131072,'recall_224k':229376}[kind]
            if continuation is None:
                data=fixture(target,counter,seed=4096+target,values={k:'WERT-'+secrets.token_hex(8) for k in ['anfang','mitte','ende']})
            else:
                old_trial=next(t for t in previous['trials'] if t['kind']==kind)
                data=copy.deepcopy(q.read(continuation/old_trial['fixture']))
                original_count=data['offline_input_tokens']; rendered=render_text(data['messages']);actual=counter(rendered)
                if actual!=original_count+1:raise ValueError('Unexpected fixture calibration change')
                data.update(offline_input_tokens=actual,available_output_tokens=CONTEXT-actual,
                            rendered_prompt_sha256=hashlib.sha256(rendered.encode()).hexdigest(),
                            fact_position_fractions={k:v*original_count/actual for k,v in data['fact_position_fractions'].items()})
            name=kind+'-fixture.json';q.once(directory/name,data);trial.update(fixture=name,target_input_tokens=target)
        elif kind=='mini_json':
            trial['nonce']=('QUAL-'+secrets.token_hex(12) if continuation is None
                            else next(t['nonce'] for t in previous['trials'] if t['kind']==kind))
        trials.append(trial)
    sources={Path(p) for p in old['source_sha256']};sources.update((q.ROOT/'local_llm_benchmark').glob('*.py'))
    sources.update((q.ROOT/'tests').glob('test_flint_context*.py'));sources.update(p for p in directory.iterdir() if p.is_file())
    sources.add(prior/'execution-frozen.json')
    if continuation is not None:sources.add(continuation/'execution-frozen.json')
    plan={'schema_version':SCHEMA,'prepared_at':q.utc_now(),'owner_scope':'262144 context with graduated long-input resource/recall probes and the existing corrected Mini read/finish probe. No performance suite.',
          'trial_seconds':3600,'maximum_model_requests':sum(n for _,n in selected),'aggregate_token_cap':None,'automatic_retries':False,
          'failure_policy':'Stop at first failed boundary, no fallback, silent changes or automatic retry.',
          'trials':trials,'tokenizer':token,'identities':{},'resource_gate':old['resource_gate'],'history_policy':history.stamp(),
          'memory_policy':old['memory_policy'],'sleep_policy':old['sleep_policy'],'minimum_output_room_for_long_inputs':MINIMUM_OUTPUT_ROOM,
          'memory_measurements':'Global pressure/swap/free pages/compressor, process RSS snapshots, Ollama reported loaded bytes; sampling every five seconds, not isolated physical allocation.',
          'runtime_constant_overlay':{'flint_qualification.CONTEXT':CONTEXT,'core_live_qualification.CONTEXT':CONTEXT},
          'effective_thinking':'Client omits think; pinned Ollama defaults it to true, and actual renderer appends <think>. No model-managed omission claim.',
          'continuation':continuation_plan,
          'prior_preparation':str(prior),'prior_execution_freeze_sha256':q.sha(prior/'execution-frozen.json'),
          'python':sys.executable,'python_version':sys.version,'source_sha256':{str(p):q.sha(p) for p in sorted(sources)},
          'limitations':'Synthetic three-fact retrieval only, one seed each, not document comprehension, general long-context quality, full-window occupancy or all CLI harnesses at the new context.'}
    q.once(directory/'plan.json',plan)
    return {'directory':str(directory),'plan_sha256':q.sha(directory/'plan.json'),'trials':len(trials),'maximum_model_requests':sum(n for _,n in selected)}


def verify(directory, digest):
    if q.sha(directory/'plan.json') != digest:raise ValueError('Flint context plan changed')
    p=q.read(directory/'plan.json')
    stages=STAGES[2:] if p.get('continuation') else STAGES
    if (p['schema_version']!=SCHEMA or p['python_version']!=sys.version or p['trial_seconds']!=3600
            or p['maximum_model_requests']!=sum(n for _,n in stages) or p['automatic_retries'] is not False or p['aggregate_token_cap'] is not None
            or [(t['kind'],t['maximum_model_requests']) for t in p['trials']]!=stages or p['history_policy']!=history.stamp()):
        raise ValueError('Flint context scope changed')
    for t in p['trials']:
        if t['model']!=q.MODEL or t['condition']['limits']['num_ctx']!=CONTEXT:raise ValueError('Context/model drift')
    for name, digest in p['source_sha256'].items():
        if q.sha(Path(name))!=digest:raise ValueError('Flint context source changed: '+name)
    return p


def worker(directory, digest, trial_id):
    plan=verify(directory,digest);trial=next(t for t in plan['trials'] if t['trial_id']==trial_id)
    if trial['kind'] in {'parity','mini_json'}:return q.worker(directory,digest,trial_id)
    import os
    output=directory/'trials'/trial_id;deadline=float(os.environ['LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC'])
    binding=q.FlintBinding(trial['condition'],registry_path=directory/'profiles.json')
    backend=q.base.Backend(output,deadline,binding.profile,plan['tokenizer'],1)
    gateway=q.FlintGateway(binding,directory=output/'wire',backend=backend,
                           admission=ContextAdmission(backend.render,backend.count,context_tokens=CONTEXT),deadline=deadline)
    data=q.read(directory/trial['fixture']);result={'trial_id':trial_id,'kind':trial['kind'],'model':q.MODEL,'qualified':False}
    try:
        with gateway:
            schema={'type':'object','properties':{k:{'type':'string'} for k in ['anfang','mitte','ende']},'required':['anfang','mitte','ende'],'additionalProperties':False}
            payload={'model':q.MODEL,'messages':data['messages'],'format':schema,'stream':False}
            request=urllib.request.Request(gateway.origin+'/api/chat',json.dumps(payload).encode(),{'Content-Type':'application/json'})
            with backend.opener.open(request,timeout=max(.001,deadline-time.monotonic())) as response:reply=json.load(response)
            visible=reply.get('message',{}).get('content','');answer=json.loads(visible)
            audit=gateway.requests[0]['context_admission']
            checks={'exact_three_fact_answer':answer==data['expected_answer'],
                    'complete_generation':reply.get('done') is True and reply.get('done_reason')=='stop',
                    'offline_live_renderer_match':audit['rendered_prompt_sha256']==data['rendered_prompt_sha256'],
                    'exact_tokenizer_parity':reply.get('prompt_eval_count')==data['offline_input_tokens'],
                    'reserved_output_room':audit['available_output_tokens']>=MINIMUM_OUTPUT_ROOM}
            result.update(qualified=all(checks.values()),checks=checks,input_tokens=reply.get('prompt_eval_count'),
                          target_input_tokens=data['target_input_tokens'],available_output_tokens=audit['available_output_tokens'],
                          completion_tokens=reply.get('eval_count'),load_duration_ns=reply.get('load_duration'),
                          prompt_eval_duration_ns=reply.get('prompt_eval_duration'),eval_duration_ns=reply.get('eval_duration'),
                          answer=answer,expected_answer=data['expected_answer'],fact_position_fractions=data['fact_position_fractions'])
        if not result['qualified']:raise ValueError('Long-context technical checks failed')
        result['status']='complete'
    except Exception as exc:result.update(status='technical_failure',qualified=False,error={'type':type(exc).__name__,'message':str(exc)})
    finally:
        result.update(model_requests=backend.generations,wire_requests=len(gateway.requests),usage=[r.get('usage') for r in gateway.requests])
        q.once(output/'result.json',result)
    return 0 if result['qualified'] else 1


@contextmanager
def configured():
    original=q.verify,q.MODULE,q.CONTEXT,q.base.CONTEXT,q.host_memory,q.mini.mini_probe
    q.verify,q.MODULE,q.CONTEXT,q.base.CONTEXT,q.host_memory,q.mini.mini_probe=verify,MODULE,CONTEXT,CONTEXT,memory,history.mini_probe
    try:yield
    finally:q.verify,q.MODULE,q.CONTEXT,q.base.CONTEXT,q.host_memory,q.mini.mini_probe=original


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','worker','execute'])
    parser.add_argument('--directory',type=Path,required=True);parser.add_argument('--prior',type=Path)
    parser.add_argument('--continuation',type=Path)
    parser.add_argument('--plan-sha256');parser.add_argument('--trial');a=parser.parse_args(argv)
    if a.command=='prepare':result=prepare(a.directory,a.prior,a.continuation)
    else:
        with configured():
            if a.command=='worker':return worker(a.directory,a.plan_sha256,a.trial)
            result=q.execute(a.directory,a.plan_sha256)
    print(json.dumps(result,indent=2));return 0 if result.get('status','complete')=='complete' else 1


if __name__=='__main__':raise SystemExit(main())
