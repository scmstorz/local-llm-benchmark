"""Separate technical condition after the relative-path Vibe probe failed.

Preserve that terminal result. Add an explicit workspace/file hint, as the
regular external coding condition already does, and qualify Mini's JSON path.
No identical-condition retry, parameter fallback or full performance suite.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import json
import os
from pathlib import Path
import secrets
import time

from . import core_live_qualification as base
from .agentic import _request_payload, parse_mini_agent_action, execute_mini_agent_action
from .calibration_run import once
from .core_profile import ProfileBinding
from .core_profile_gateway import CoreProfileGateway
from .ollama import OllamaClient
from .runner import utc_now
from .workflow_context import ContextAdmission

MODULE='local_llm_benchmark.core_qualification_followup'
SCHEMA=base.ROOT/'tasks/coding/track-b/schemas/mini-action-v0.3.json'


@contextmanager
def configured():
    old_module,old_configure=base.MODULE,base.configure_cli
    def configure(run,harness,*args,**kwargs):
        invocation=old_configure(run,harness,*args,**kwargs)
        if harness!='vibe':raise ValueError('Follow-up CLI condition is Vibe only')
        hint=f"\nWorking directory: {run/'workspace'}\nRead the file at this exact absolute path: {run/'workspace/probe.txt'}\nUse the native read_file tool. Do not search the filesystem or use a shell."
        invocation['argv'][-1]+=hint
        # This is a NEW unexecuted preparation, before its pre-execution freeze.
        # Keep the initial derived invocation as well as the final one.
        (run/'invocation.json').rename(run/'invocation.initial.json')
        once(run/'invocation.json',invocation)
        return invocation
    base.MODULE,base.configure_cli=MODULE,configure
    try:yield
    finally:base.MODULE,base.configure_cli=old_module,old_configure


def mini_probe(directory,model,nonce,origin):
    """Use the unchanged Mini payload/parser/action engine on a read-only fixture."""
    workspace=directory/'mini-workspace';workspace.mkdir()
    path=workspace/'probe.txt';path.write_text(nonce+'\n');before=base.sha(path)
    messages=[{'role':'system','content':'Return exactly one JSON action from the supplied schema. Read only the requested file, then finish with its exact value as summary. No prose or Markdown.'},
              {'role':'user','content':'Read probe.txt with read_file. After receiving its content, use finish with summary equal to the file value, without surrounding whitespace. Do not write files or run tests.'}]
    record={'deployment':{'requested_model':model,'options':{'think':False,'keep_alive':'5m','temperature':0.0,'seed':42,'num_ctx':8192,'num_predict_per_turn':1600}}}
    loaded={'case':{'candidate_context':{'files':['probe.txt']}},'artifact_contract':{'allowed_path_globs':[]},
            'protocol':{'budgets':{'maximum_file_reads':1,'maximum_file_writes':0,'maximum_public_test_runs':0}}}
    metrics={'tool_calls':0,'file_reads':0,'file_writes':0,'public_test_runs':0,'active_wall_time_seconds':0}
    schema=base.load(SCHEMA);client=OllamaClient(origin,timeout_seconds=3600)
    actions=[]
    for turn in range(2):
        payload=_request_payload(record,messages,schema)
        events=list(client.stream_chat(payload));content=''.join(e.get('message',{}).get('content','') for e in events)
        once(directory/f'mini-turn-{turn+1}.json',{'request':payload,'events':events,'visible_response':content})
        parsed=parse_mini_agent_action(content)
        if parsed['status']!='valid':raise ValueError('Mini action parser rejected response; no repair/retry')
        action=parsed['value']
        if turn==0 and action!={'action':'read_file','path':'probe.txt'}:raise ValueError('Expected exactly one in-scope Mini read action')
        if turn==1 and (action.get('action')!='finish' or action.get('summary')!=nonce):raise ValueError('Expected exact nonce in Mini finish summary')
        observation=execute_mini_agent_action(base.ROOT,loaded,workspace,action,metrics)
        if not observation.get('ok'):raise ValueError('Mini action engine rejected operation')
        if events[-1].get('done_reason')!='stop':raise ValueError('Incomplete Mini generation')
        actions.append(action)
        messages.extend([{'role':'assistant','content':content},{'role':'user','content':json.dumps({'tool_observation':observation},ensure_ascii=False,separators=(',',':'))}])
    checks={'exact_read_then_finish':len(actions)==2,'one_real_file_read':metrics['file_reads']==1,
            'workspace_unchanged':base.sha(path)==before and sorted(x.name for x in workspace.iterdir())==['probe.txt'],
            'no_writes_or_tests':metrics['file_writes']==0 and metrics['public_test_runs']==0}
    return {'qualified':all(checks.values()),'checks':checks,'actions':actions,
            'qualification_scope':'Existing Mini native structured-output payload, parser, read/finish action engine and observation packaging; not full coding/log/document lifecycle or quality.'}


def worker(directory,digest,trial_id):
    plan=base.verify(directory,digest);trial=next(x for x in plan['trials'] if x['trial_id']==trial_id)
    if trial['kind']=='vibe':
        with configured():return base.worker(directory,digest,trial_id)
    if trial['kind']!='mini_json':raise ValueError('Unknown follow-up kind')
    output=directory/'trials'/trial_id;deadline=float(os.environ['LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC'])
    binding=ProfileBinding(trial['condition'],registry_path=directory/'profiles.json')
    backend=base.Backend(output,deadline,binding.profile,plan['tokenizers'][trial['model']],2)
    gateway=CoreProfileGateway(binding,directory=output/'wire',backend=backend,
                admission=ContextAdmission(backend.render,backend.count,context_tokens=base.CONTEXT),deadline=deadline)
    result={'trial_id':trial_id,'kind':trial['kind'],'model':trial['model'],'think':binding.profile['think'],'status':'started'}
    try:
        with gateway:result.update(mini_probe(output,trial['model'],trial['nonce'],gateway.origin))
        if len(gateway.requests)!=2 or any(x['status']!='complete' for x in gateway.requests):raise ValueError('Incomplete Mini requests')
        result['status']='complete'
    except Exception as e:result.update(status='technical_failure',qualified=False,error={'type':type(e).__name__,'message':str(e)})
    finally:
        result.update(model_requests=backend.generations,wire_requests=len(gateway.requests),usage=[x.get('usage') for x in gateway.requests],observed_thinking_characters=sum(x.get('observed_thinking_characters',0) for x in gateway.requests))
        once(output/'result.json',result)
    return 0 if result['status']=='complete' else 1


def prepare(directory,prior):
    if base.load(prior/'progress.json')['status']!='stopped':raise ValueError('Terminal original required')
    frozen=base.load(prior/'execution-frozen.json')
    for rel,h in frozen['artifacts_sha256'].items():
        if base.sha(prior/rel)!=h:raise ValueError('Original evidence changed')
    old=base.load(prior/'plan.json');plan=copy.deepcopy(old)
    directory.mkdir(parents=True,exist_ok=False)
    (directory/'profiles.json').write_bytes((prior/'profiles.json').read_bytes())
    plan['prepared_at']=utc_now();plan['schema_version']='core-qualification-followup-v1';plan['trials']=[]
    profiles=base.load(directory/'profiles.json')['profiles']
    for kind in ['mini_json','vibe']:
        for profile in profiles:
            c=base.condition(profile['profile_id'],num_ctx=base.CONTEXT,num_predict=base.CONTEXT-1,seed=42,registry_path=directory/'profiles.json')
            plan['trials'].append({'trial_id':f"t{len(plan['trials'])+1:02d}",'kind':kind,'model':profile['model'],'condition':c,'maximum_model_requests':2 if kind=='mini_json' else 4,'nonce':'QUAL-'+secrets.token_hex(12)})
    prior_requests=sum(x.get('model_requests',0) for x in base.load(prior/'progress.json')['trials'])
    plan.update(maximum_model_requests=18,maximum_active_safety_seconds=21600,automatic_retries=0,
        authorization='Standing owner instruction to continue bounded technical qualification after selecting Qwenxhigh. One explicitly separate workspace-hint condition and three previously untested Mini structured-output cycles. Not the full suite.',
        amendment={'original_study':str(prior),'original_freeze_sha256':base.sha(prior/'execution-frozen.json'),
            'original_generations':prior_requests,'maximum_combined_generations':prior_requests+18,
            'original_vibe_bolt_result':'Failed after four generations; shell/navigation detour and guessed scratchpad path. Remains failed, no quality score.',
            'new_condition':'Explicit absolute workspace/probe-file hint for all three Vibe candidates, matching the regular benchmark workspace-hint practice. Same read-only permissions, sampler, thinking and four-call guard.',
            'scope_addition':'Three two-call Mini JSON read/finish cycles using unchanged shared payload/parser/action functions and action schema.',
            'limits':'Single prospective follow-up; no further automatic recovery, same-condition retry, silent fallback, or pooling of old/new Vibe task variants.'})
    sources=plan['source_sha256']
    sources.update({str(prior/rel):h for rel,h in frozen['artifacts_sha256'].items()})
    sources[str(prior/'execution-frozen.json')]=base.sha(prior/'execution-frozen.json')
    for p in [*list((base.ROOT/'local_llm_benchmark').glob('*.py')),SCHEMA,directory/'profiles.json',
              base.ROOT/'tests/test_core_qualification_followup.py']:
        sources[str(p)]=base.sha(p)
    if (prior/'analysis-vibe-bolt.json').exists():
        sources[str(prior/'analysis-vibe-bolt.json')]=base.sha(prior/'analysis-vibe-bolt.json')
    once(directory/'plan.json',plan)
    return {'directory':str(directory),'plan_sha256':base.sha(directory/'plan.json'),'new_trials':6,'maximum_new_generations':18,'maximum_combined_generations':prior_requests+18}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['prepare','worker','execute']);p.add_argument('--directory',required=True,type=Path);p.add_argument('--prior',type=Path);p.add_argument('--plan-sha256');p.add_argument('--trial');a=p.parse_args()
    if a.command=='prepare':result=prepare(a.directory,a.prior)
    elif a.command=='worker':return worker(a.directory,a.plan_sha256,a.trial)
    else:
        with configured():result=base.execute(a.directory,a.plan_sha256)
    print(json.dumps(result,indent=2));return 0 if result.get('status','complete')=='complete' else 1


if __name__=='__main__':raise SystemExit(main())
