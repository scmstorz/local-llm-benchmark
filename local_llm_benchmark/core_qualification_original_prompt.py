"""Prepared rest probes using the original Mini system prompt; no auto-start.

The two earlier terminal conditions remain frozen. This preparation is for
owner feedback after the second failed boundary, not an automatic recovery.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
from pathlib import Path
import secrets

from . import core_qualification_followup as previous

base=previous.base
MODULE='local_llm_benchmark.core_qualification_original_prompt'
PROMPT=base.ROOT/'tasks/coding/track-b/prompts/mini-system-v0.3.txt'


@contextmanager
def configured():
    with previous.configured():
        module,request=base.MODULE,previous._request_payload
        def payload(record,messages,schema):
            if not messages or messages[0]['role']!='system':raise ValueError('Missing Mini system prompt')
            messages[0]['content']=PROMPT.read_text().strip()
            return request(record,messages,schema)
        base.MODULE,previous._request_payload=MODULE,payload
        try:yield
        finally:base.MODULE,previous._request_payload=module,request


def prepare(directory,prior):
    if base.load(prior/'progress.json')['status']!='stopped':raise ValueError('Terminal previous study required')
    old=base.load(prior/'plan.json');frozen=base.load(prior/'execution-frozen.json')
    for rel,h in frozen['artifacts_sha256'].items():
        if base.sha(prior/rel)!=h:raise ValueError('Previous evidence changed')
    directory.mkdir(parents=True,exist_ok=False)
    (directory/'profiles.json').write_bytes((prior/'profiles.json').read_bytes())
    plan=copy.deepcopy(old);plan['prepared_at']=base.utc_now();plan['schema_version']='core-qualification-original-mini-prompt-v1'
    plan['trials']=[]
    for t in old['trials']:
        if t['kind']=='mini_json' and t['model'].startswith('nemotron-'):continue
        row=copy.deepcopy(t);row['trial_id']=f"t{len(plan['trials'])+1:02d}";row['nonce']='QUAL-'+secrets.token_hex(12);plan['trials'].append(row)
    completed=sum(r.get('model_requests',0) for r in base.load(prior/'progress.json')['trials'])
    total=old['amendment']['original_generations']+completed
    plan.update(maximum_model_requests=16,maximum_active_safety_seconds=18000,
        authorization='Prepared only for owner feedback after the declared terminal follow-up failure. No execution instruction inferred by preparation.',
        amendment={'previous_study':str(prior),'previous_freeze_sha256':base.sha(prior/'execution-frozen.json'),
            'previous_total_generations':total,'maximum_combined_generations':total+16,
            'mini_change':'Use the exact unchanged original Mini v0.3 system prompt, including explicit JSON action examples; replace only the underspecified technical-probe system prompt. Same schema/parser/action engine and profile.',
            'reuse':'Bolt original two-call Mini cycle already passed; no unnecessary Bolt Mini repeat. Qwen Mini and three Vibe absolute-hint cells were not attempted in the terminal follow-up.',
            'limitation':'Technical task variants are separate; no pooled performance or claim that Inkling lacks JSON/tool capability.',
            'execution_status':'NOT STARTED; await owner feedback before another model round.'})
    sources=plan['source_sha256'];sources.update({str(prior/rel):h for rel,h in frozen['artifacts_sha256'].items()})
    for p in [*list((base.ROOT/'local_llm_benchmark').glob('*.py')),PROMPT,directory/'profiles.json',prior/'execution-frozen.json',base.ROOT/'tests/test_core_qualification_original_prompt.py']:
        sources[str(p)]=base.sha(p)
    previous.once(directory/'plan.json',plan)
    return {'directory':str(directory),'plan_sha256':base.sha(directory/'plan.json'),'new_trials':5,'maximum_new_generations':16,'maximum_combined_generations':total+16,'status':'prepared_not_started_awaiting_owner_feedback'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['prepare','worker','execute']);p.add_argument('--directory',type=Path,required=True);p.add_argument('--prior',type=Path);p.add_argument('--plan-sha256');p.add_argument('--trial');a=p.parse_args()
    if a.command=='prepare':result=prepare(a.directory,a.prior)
    else:
        with configured():
            if a.command=='execute':result=base.execute(a.directory,a.plan_sha256)
            else:
                trial=next(t for t in base.load(a.directory/'plan.json')['trials'] if t['trial_id']==a.trial)
                return base.worker(a.directory,a.plan_sha256,a.trial) if trial['kind']=='vibe' else previous.worker(a.directory,a.plan_sha256,a.trial)
    print(previous.json.dumps(result,indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
