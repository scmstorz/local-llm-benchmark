"""One prospective two-call Flint probe for Mini's native thinking history."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import secrets
import sys

from . import flint_qualification as q
from .mini_reasoning_history import assistant_from_events, stamp
from .ollama import OllamaClient

MODULE = "local_llm_benchmark.flint_mini_history_qualification"
SCHEMA = "flint-mini-history-qualification-v1"


def prepare(directory: Path, prior: Path):
    directory, prior = directory.resolve(), prior.resolve()
    if not directory.is_relative_to(q.ROOT/'results/agentic-studies/flint-mini-history-v0.1') or (directory/'plan.json').exists():
        raise ValueError("Fresh Mini history preparation required")
    auth = q.read(directory/'owner-scope.json')
    if (auth.get('technical_preparation_and_short_probes_authorized') is not True
            or auth.get('large_comparison_authorized') is not False
            or auth.get('mini_reasoning_history_change_authorized') is not True):
        raise ValueError("Explicit Mini history change/probe authorization required")
    frozen = q.read(prior/'execution-frozen.json')
    for rel, digest in frozen['artifacts_sha256'].items():
        if q.sha(prior/rel) != digest:raise ValueError("Prior evidence changed")
    if q.read(prior/'progress.json')['status'] != 'complete':
        raise ValueError("Completed prior technical probes required")
    old = q.read(prior/'plan.json')
    client = q.LocalClient(15)
    metadata = {'runtime': client.version(), 'models':client.list_models(),
                'running':client.list_running_models(), 'show':client.show_model(q.MODEL)}
    for name in ['profiles.json','tokenizer-binding.json']:
        q.once(directory/name,q.read(prior/name))
    q.once(directory/'metadata-before.json',metadata)
    c = q.condition(directory/'profiles.json')
    tag = next(t for t in metadata['models']['models'] if t['name']==q.MODEL)
    q.validate_deployment(c,registry=directory/'profiles.json',runtime=metadata['runtime'],tag=tag,show=metadata['show'])
    sources = {Path(p) for p in old['source_sha256']}
    sources.update((q.ROOT/'local_llm_benchmark').glob('*.py'))
    sources.update((q.ROOT/'tests').glob('test_*history*.py'))
    sources.update(directory/name for name in ['owner-scope.json','profiles.json','tokenizer-binding.json','metadata-before.json'])
    sources.add(prior/'execution-frozen.json')
    plan = {'schema_version':SCHEMA,'prepared_at':q.utc_now(),'owner_scope':'Implement opt-in Mini native thinking history and qualify only its two-call Flint read/finish cycle; no full comparison.',
            'history_policy':stamp(),'trial_seconds':3600,'maximum_model_requests':2,
            'aggregate_token_cap':None,'automatic_retries':False,
            'failure_policy':'Stop at first failed boundary, no retry or parameter fallback.',
            'trials':[{'trial_id':'h01','kind':'mini_json','model':q.MODEL,'condition':c,
                       'maximum_model_requests':2,'nonce':'QUAL-'+secrets.token_hex(12)}],
            'tokenizer':old['tokenizer'],'identities':{},'resource_gate':old['resource_gate'],
            'memory_policy':old['memory_policy'],'sleep_policy':old['sleep_policy'],
            'python':sys.executable,'python_version':sys.version,
            'prior_preparation':str(prior),'prior_execution_freeze_sha256':q.sha(prior/'execution-frozen.json'),
            'same_model_sampler_context':True,'new_condition':'Mini preserves exact returned thinking separately from action JSON. No backend reconstruction; raw prior results retained.',
            'source_sha256':{str(p):q.sha(p) for p in sorted(sources)},
            'limitations':'One small read/finish cycle; offline actual Coding/Log/Document caller tests supplement it. Not full-suite performance or quality. Nonempty first-response thinking required to qualify the live replay.'}
    q.once(directory/'plan.json',plan)
    return {'directory':str(directory),'plan_sha256':q.sha(directory/'plan.json'),'trials':1,'maximum_model_requests':2}


def verify(directory, digest):
    if q.sha(directory/'plan.json') != digest:raise ValueError('Mini history plan changed')
    p = q.read(directory/'plan.json')
    if (p['schema_version'] != SCHEMA or p['python_version'] != sys.version
            or p['trial_seconds'] != 3600 or p['maximum_model_requests'] != 2
            or p['automatic_retries'] is not False or p['aggregate_token_cap'] is not None
            or p['history_policy'] != stamp() or len(p['trials']) != 1):
        raise ValueError('Mini history qualification scope changed')
    t = p['trials'][0]
    if (t['kind'] != 'mini_json' or t['model'] != q.MODEL or t['maximum_model_requests'] != 2
            or t['condition']['limits']['num_ctx'] != 131072):
        raise ValueError('Mini history trial changed')
    for name, expected in p['source_sha256'].items():
        if q.sha(Path(name)) != expected:raise ValueError('Mini history bound source changed: '+name)
    return p


def mini_probe(directory, model, nonce, origin):
    """Existing Mini schema/action engine/prompt, with explicit thinking history."""
    workspace=directory/'mini-workspace';workspace.mkdir()
    path=workspace/'probe.txt';path.write_text(nonce+'\n');before=q.sha(path)
    messages=[{'role':'system','content':'Return exactly one JSON action from the supplied schema. Read only the requested file, then finish with its exact value as summary. No prose or Markdown.'},
              {'role':'user','content':'Read probe.txt with read_file. After receiving its content, use finish with summary equal to the file value, without surrounding whitespace. Do not write files or run tests.'}]
    record={'deployment':{'requested_model':model,'options':{'think':False,'keep_alive':'5m','temperature':0.0,'seed':42,'num_ctx':8192,'num_predict_per_turn':1600}}}
    loaded={'case':{'candidate_context':{'files':['probe.txt']}},'artifact_contract':{'allowed_path_globs':[]},
            'protocol':{'budgets':{'maximum_file_reads':1,'maximum_file_writes':0,'maximum_public_test_runs':0}}}
    metrics={'tool_calls':0,'file_reads':0,'file_writes':0,'public_test_runs':0,'active_wall_time_seconds':0}
    schema=q.read(q.mini.SCHEMA);client=OllamaClient(origin,timeout_seconds=3600)
    first_thinking='';actions=[];replayed=False
    for turn in range(2):
        payload=q.mini._request_payload(record,messages,schema)
        if turn:replayed=bool(first_thinking and payload['messages'][-2].get('thinking')==first_thinking)
        events=list(client.stream_chat(payload));assistant=assistant_from_events(events)
        content=assistant['content']
        q.once(directory/f'mini-turn-{turn+1}.json',{'request':payload,'events':events,'visible_response':content,'history_policy':stamp()})
        parsed=q.mini.parse_mini_agent_action(content)
        if parsed['status']!='valid':raise ValueError('Mini action parser rejected response; no repair/retry')
        action=parsed['value']
        if turn==0 and action!={'action':'read_file','path':'probe.txt'}:raise ValueError('Expected exactly one Mini read')
        if turn==1 and (action.get('action')!='finish' or action.get('summary')!=nonce):raise ValueError('Expected exact Mini finish')
        observation=q.mini.execute_mini_agent_action(q.ROOT,loaded,workspace,action,metrics)
        if not observation.get('ok') or events[-1].get('done_reason')!='stop':raise ValueError('Incomplete Mini action/generation')
        actions.append(action)
        if turn==0:first_thinking=assistant.get('thinking','')
        messages.extend([assistant,{'role':'user','content':json.dumps({'tool_observation':observation},ensure_ascii=False,separators=(',',':'))}])
    checks={'exact_read_then_finish':len(actions)==2,'one_real_file_read':metrics['file_reads']==1,
            'workspace_unchanged':q.sha(path)==before and sorted(p.name for p in workspace.iterdir())==['probe.txt'],
            'no_writes_or_tests':metrics['file_writes']==0 and metrics['public_test_runs']==0,
            'nonempty_first_response_thinking':bool(first_thinking),'exact_thinking_replay_in_second_client_request':replayed}
    return {'qualified':all(checks.values()),'checks':checks,'actions':actions,'mini_history_policy':stamp(),
            'replayed_thinking_characters':len(first_thinking),'qualification_scope':'New Mini native thinking history; two-call read/finish only.'}


@contextmanager
def configured():
    original = q.verify, q.MODULE, q.mini.mini_probe
    q.verify, q.MODULE, q.mini.mini_probe = verify, MODULE, mini_probe
    try:yield
    finally:q.verify, q.MODULE, q.mini.mini_probe = original


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','worker','execute'])
    parser.add_argument('--directory',type=Path,required=True);parser.add_argument('--prior',type=Path)
    parser.add_argument('--plan-sha256');parser.add_argument('--trial')
    a=parser.parse_args(argv)
    if a.command=='prepare':result=prepare(a.directory,a.prior)
    else:
        with configured():
            if a.command=='worker':return q.worker(a.directory,a.plan_sha256,a.trial)
            result=q.execute(a.directory,a.plan_sha256)
    print(json.dumps(result,indent=2))
    return 0 if result.get('status','complete')=='complete' else 1


if __name__=='__main__':raise SystemExit(main())
