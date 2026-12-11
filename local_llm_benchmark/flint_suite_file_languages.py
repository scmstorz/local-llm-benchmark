"""Final22 positions: recognize the same FILE failure for Python, JS and PHP.

Only the example filename guard changes. Raw evidence and all native requests
stay untouched. Prior XML handling and every safety stop remain inherited.
"""
from contextlib import contextmanager
import argparse
import hashlib
import json
from pathlib import Path
import re

from . import flint_suite_xml_transport as previous

run=previous.run
file_policy=previous.previous
MODULE='local_llm_benchmark.flint_suite_file_languages'
POLICY='flint-no-tools-file-contract-languages-v1'
AMENDMENT='file-languages-continuation-v0.1.json'
AUTHORIZATION='file-languages-continuation-authorization-v0.1.json'
EXAMPLES=tuple(f'<<<FILE path="relative/path.{ext}">>>' for ext in ('py','mjs','php'))


def classify_file(directory,system,requests):
    # Same evidence requirements as the frozen FILE policy; the known contract's
    # example extension may be any of the three languages in this suite.
    if system!='direct-coding' or len(requests)!=1:return None
    try:
        entry=requests[0]
        if (entry.get('sequence')!=1 or entry.get('path')!='/api/chat' or entry.get('status')!='failed'
                or entry.get('error')!='ValueError'):return None
        detail=entry.get('detail','')
        match=re.fullmatch(r'incomplete GLM tool call: tool "FILE path=\\"([^"\\\r\n]+)\\".*END FILE.*" is not declared',detail,re.S)
        if not match:return None
        wire=directory/'wire';request=run.read(wire/'request-0001.upstream.json')
        bound=run.read(wire/'binding.json');profile=bound['candidate'];deployment=run.read(wire/'deployment.json')
        if (profile['model']!=run.runtime.MODEL or profile['parser']!='flint' or profile['think'] is not True
                or request.get('model')!=profile['model'] or request.get('tools')
                or request.get('think') is not True or request.get('stream') is not True
                or request.get('truncate') is not False or request.get('shift') is not False
                or request['options']['num_ctx']!=run.runtime.CONTEXT
                or deployment['tag']['digest']!=profile['model_digest']
                or deployment['runtime']['version']!=profile['ollama_version'] or deployment['show']['parser']!='flint'):
            return None
        if (entry['profile_audit']['profile_binding_sha256']!=run.binding_sha256(bound)
                or bound['limits']['num_ctx']!=run.runtime.CONTEXT):return None
        system_prompt='\n'.join(m['content'] for m in request['messages'] if m.get('role')=='system')
        examples=[example for example in EXAMPLES if example in system_prompt]
        if len(examples)!=1 or '<<<END FILE>>>' not in system_prompt:return None
        admission=entry['context_admission'];prompt=admission['rendered_prompt'];tokens=admission['input_tokens']
        if (admission['context_tokens']!=run.runtime.CONTEXT or type(tokens) is not int or tokens<1
                or admission['rendered_prompt_sha256']!=hashlib.sha256(prompt.encode()).hexdigest()
                or admission['truncate'] is not False or admission['shift'] is not False
                or request['options']['num_predict']!=admission['effective_output_ceiling']
                or admission['available_output_tokens']!=run.runtime.CONTEXT-tokens
                or request['options']['num_predict']!=min(bound['limits']['num_predict'],run.runtime.CONTEXT-tokens)):
            return None
        path=wire/'request-0001.upstream.ndjson';events=[json.loads(line) for line in path.read_text().splitlines()]
        if (not events or any(e.get('error') or e.get('done') is not False or e.get('model')!=profile['model']
                              or e.get('message',{}).get('role')!='assistant' for e in events)
                or not any(e.get('message',{}).get('thinking') for e in events)):return None
        return {'policy':POLICY,'failure_domain':'cell_local_model_output_protocol','contract_example':examples[0],
                'strict_transport_success':False,'deterministic_verified_success':False,'complete_candidate_available':False,
                'partial_token_usage':None,'automatic_retry':False,'native_parser_error':detail,'observed_file_path':match.group(1),
                'partial_native_events':len(events),'requests_sha256':run.infra.sha(wire/'request-0001.upstream.json'),
                'partial_stream_sha256':run.infra.sha(path),
                'interpretation':'Same no-tools undeclared FILE-like tool call under the unchanged whole-file contract. Example filename language is recorded, not rewritten. No code correctness, literal-marker parser bug, recovered completion or partial token usage is inferred.'}
    except (OSError,ValueError,TypeError,KeyError):return None


def verify(directory,digest):
    if run.infra.sha(directory/AMENDMENT)!=digest:raise ValueError('FILE language amendment changed')
    a=run.read(directory/AMENDMENT)
    if (a['schema_version']!='flint-file-languages-continuation-v1' or a['policy']!=POLICY or a['executor_module']!=MODULE
            or a['unstarted_cells']!=[f'f{n:03d}' for n in range(65,87)]
            or a['automatic_retries'] is not False or a['model_profile_changes'] is not None):
        raise ValueError('Unexpected FILE language continuation scope')
    plan=previous.verify(directory,a['previous_amendment_sha256']);run.verify_hashes(Path('/'),a['source_sha256'])
    for cell,expected in a['prior_cell_freezes'].items():
        path=directory/'cells'/cell/'cell-frozen.json'
        if run.infra.sha(path)!=expected:raise ValueError('Prior position freeze changed')
        run.verify_hashes(path.parent,run.read(path)['artifacts_sha256'])
    for epoch,expected in a['prior_epoch_freezes'].items():
        path=directory/'executions'/epoch/'execution-frozen.json'
        if run.infra.sha(path)!=expected:raise ValueError('Prior epoch freeze changed')
        run.verify_hashes(directory,run.read(path)['artifacts_sha256'])
    return plan


def authorization(directory,digest):
    a=run.read(directory/AMENDMENT);prior=previous.authorization(directory,a['previous_amendment_sha256'])
    receipt=run.read(directory/AUTHORIZATION)
    if (run.infra.sha(directory/AMENDMENT)!=digest or receipt.get('execution_authorized') is not True
            or receipt.get('amendment_sha256')!=digest or receipt.get('unstarted_cells')!=a['unstarted_cells']
            or receipt.get('owner_instruction')!='ach weiter'):raise ValueError('FILE language continuation authorization changed')
    return {**prior,'continuation_amendment_sha256':digest,'continuation_policy':POLICY,
            'previous_continuation_policy':previous.POLICY,'continuation_owner_instruction':receipt['owner_instruction']}


@contextmanager
def configured():
    with previous.configured():
        original=run.MODULE,run.verify,run.authorization,file_policy.classify
        run.MODULE,run.verify,run.authorization,file_policy.classify=MODULE,verify,authorization,classify_file
        try:yield
        finally:run.MODULE,run.verify,run.authorization,file_policy.classify=original


def prepare(directory):
    old_digest=run.infra.sha(directory/previous.AMENDMENT);plan=previous.verify(directory,old_digest)
    records=run.old.existing_cells(directory)
    if set(records)!={f'f{n:03d}' for n in range(1,65)}:raise ValueError('Expected64 preserved started positions')
    last=records['f064']
    if (run.read(directory/'current-status.json')['status']!='stopped' or not last['postflight_clean']
            or last['result']['status']!='infrastructure_failure' or last['result']['system']!='direct-coding'):
        raise ValueError('Expected clean FILE language-guard stop')
    proof=classify_file(directory/'cells/f064','direct-coding',run.read(directory/'cells/f064/wire/journal.json'))
    if proof is None or proof['contract_example']!=EXAMPLES[1]:raise ValueError('Observed JavaScript FILE failure not proven')
    epochs={}
    for epoch in (directory/'executions').iterdir():
        path=epoch/'execution-frozen.json';run.verify_hashes(directory,run.read(path)['artifacts_sha256'])
        epochs[epoch.name]=run.infra.sha(path)
    if set(epochs)!={'epoch-001','epoch-002','epoch-003'}:raise ValueError('Unexpected prior epochs')
    selected=[c['cell_id'] for c in plan['cells'] if c['cell_id'] not in records]
    paths=[Path(__file__).resolve(),run.ROOT/'tests/test_flint_suite_file_languages.py',
           run.ROOT/'docs/flint-file-languages-continuation-v0.1.md',directory/previous.AMENDMENT,directory/previous.AUTHORIZATION]
    a={'schema_version':'flint-file-languages-continuation-v1','prepared_at':run.utc_now(),'executor_module':MODULE,
       'policy':POLICY,'previous_amendment_sha256':old_digest,'original_plan_sha256':run.infra.sha(directory/'plan.json'),
       'unstarted_cells':selected,'trial_seconds':3600,'context_tokens_per_request':262144,'aggregate_token_cap':None,
       'automatic_retries':False,'model_profile_changes':None,'prompt_changes':None,'harness_changes':None,
       'evaluation_criteria_unchanged':True,'known_failure_diagnosis':proof,'prior_failures_preserved':True,
       'prior_cell_freezes':{c:run.infra.sha(directory/'cells'/c/'cell-frozen.json') for c in sorted(records)},
       'prior_epoch_freezes':epochs,'source_sha256':{str(p):run.infra.sha(p) for p in paths},'owner_instruction':'ach weiter',
       'authorization_basis':'Owner instructed continuation, following the original26-position instruction and status report at64. Exact wording ach weiter is understood as mach weiter. No claim of separate owner review of generated hash.',
       'interpretation':'Correct only the FILE contract example guard for existing Python/JavaScript/PHP cases. Same raw error and native admission requirements; same terminal failed FileProtocolFailure. Existing Mini/XML policy retained. Unknown faults and all resource/cleanup failures still stop. No completed or failed position is repeated.'}
    run.once(directory/AMENDMENT,a);digest=run.infra.sha(directory/AMENDMENT)
    run.once(directory/AUTHORIZATION,{'execution_authorized':True,'amendment_sha256':digest,'unstarted_cells':selected,
                                     'owner_instruction':'ach weiter'})
    return {'directory':str(directory),'amendment_sha256':digest,'unstarted_positions':len(selected),
            'first_position':selected[0],'original_plan_sha256':a['original_plan_sha256']}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','execute','worker'])
    parser.add_argument('--directory',type=Path,required=True);parser.add_argument('--plan-sha256');parser.add_argument('--cell')
    parser.add_argument('--resume-unstarted',action='store_true');a=parser.parse_args(argv);d=a.directory.resolve()
    if a.command=='prepare':result=prepare(d)
    else:
        verify(d,a.plan_sha256);authorization(d,a.plan_sha256)
        with configured():
            if a.command=='worker':
                if a.cell not in run.read(d/AMENDMENT)['unstarted_cells'] or (d/'cells'/a.cell/'cell-frozen.json').exists():
                    raise ValueError('Never repeat a started/frozen position')
                return run.worker(d,a.plan_sha256,a.cell)
            if not a.resume_unstarted:raise ValueError('Explicit unstarted-only continuation required')
            result=run.execute(d,a.plan_sha256,resume=True)
    print(json.dumps(result,indent=2));return 1 if result.get('status')=='stopped' else 0


if __name__=='__main__':raise SystemExit(main())
