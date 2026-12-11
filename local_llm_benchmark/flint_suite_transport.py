"""Continue only unstarted Flint positions after a diagnosed local protocol error.

No prompt/model/backend repair, retry or recovered artifact. Only the exact
observed no-tools FILE/tool-call failure becomes a terminal failed position.
All unknown failures retain the frozen controller's shared-stop policy.
"""
from contextlib import contextmanager
import argparse
import hashlib
import json
from pathlib import Path
import re

from . import flint_suite as run
from .core_comparison_cells import CellLimit
from .core_comparison_transport import DeadlineAwareGateway, _SYSTEM
from .runner import RunnerError

MODULE='local_llm_benchmark.flint_suite_transport'
POLICY='flint-no-tools-file-protocol-failure-v1'
AMENDMENT='protocol-continuation-v0.2.json'
AUTHORIZATION='protocol-continuation-authorization-v0.2.json'
LEGACY_MODULE='local_llm_benchmark.flint_suite'
_verify=run.verify
_authorization=run.authorization


def verify_original(directory,digest):
    # The old plan binds its original executor name. Only its verification is
    # scoped to that name; live worker dispatch must use the new wrapper.
    module=run.MODULE
    run.MODULE=LEGACY_MODULE
    try:return _verify(directory,digest)
    finally:run.MODULE=module


def classify(directory, system, requests):
    """Require matching deployment, exact admission, native error and partial stream.

This establishes a local output/protocol failure. It does not establish that
literal angle-bracket file markers alone trigger the server parser.
"""
    if system!='direct-coding' or len(requests)!=1:return None
    try:
        entry=requests[0]
        if (entry.get('sequence')!=1 or entry.get('path')!='/api/chat' or entry.get('status')!='failed'
                or entry.get('error')!='ValueError'):return None
        detail=entry.get('detail','')
        match=re.fullmatch(r'incomplete GLM tool call: tool "FILE path=\\"([^"\\\r\n]+)\\".*END FILE.*" is not declared',detail,re.S)
        if not match:return None
        wire=directory/'wire'
        request=run.read(wire/'request-0001.upstream.json')
        bound=run.read(wire/'binding.json');profile=bound['candidate']
        deployment=run.read(wire/'deployment.json')
        if (profile['model']!=run.runtime.MODEL or profile['parser']!='flint' or profile['think'] is not True
                or request.get('model')!=profile['model'] or request.get('tools')
                or request.get('think') is not True or request.get('stream') is not True
                or request.get('truncate') is not False or request.get('shift') is not False
                or request['options']['num_ctx']!=run.runtime.CONTEXT
                or deployment['tag']['digest']!=profile['model_digest']
                or deployment['runtime']['version']!=profile['ollama_version']
                or deployment['show']['parser']!='flint'):return None
        if (entry['profile_audit']['profile_binding_sha256']!=run.binding_sha256(bound)
                or bound['limits']['num_ctx']!=run.runtime.CONTEXT):return None
        system_prompt='\n'.join(m['content'] for m in request['messages'] if m.get('role')=='system')
        if '<<<FILE path="relative/path.py">>>' not in system_prompt or '<<<END FILE>>>' not in system_prompt:return None
        admission=entry['context_admission']
        prompt=admission['rendered_prompt']
        tokens=admission['input_tokens']
        if (admission['context_tokens']!=run.runtime.CONTEXT or type(tokens) is not int or tokens<1
                or admission['rendered_prompt_sha256']!=hashlib.sha256(prompt.encode()).hexdigest()
                or admission['truncate'] is not False or admission['shift'] is not False
                or request['options']['num_predict']!=admission['effective_output_ceiling']
                or admission['available_output_tokens']!=run.runtime.CONTEXT-tokens
                or request['options']['num_predict']!=min(bound['limits']['num_predict'],run.runtime.CONTEXT-tokens)):
            return None
        path=wire/'request-0001.upstream.ndjson'
        events=[json.loads(line) for line in path.read_text().splitlines()]
        if (not events or any(e.get('error') or e.get('done') is not False or e.get('model')!=profile['model']
                              or e.get('message',{}).get('role')!='assistant' for e in events)
                or not any(e.get('message',{}).get('thinking') for e in events)):
            return None
        return {'policy':POLICY,'failure_domain':'cell_local_model_output_protocol',
                'strict_transport_success':False,'deterministic_verified_success':False,
                'complete_candidate_available':False,'partial_token_usage':None,'automatic_retry':False,
                'native_parser_error':detail,'observed_file_path':match.group(1),
                'partial_native_events':len(events),'requests_sha256':run.infra.sha(wire/'request-0001.upstream.json'),
                'partial_stream_sha256':run.infra.sha(path),
                'interpretation':'Output entered an undeclared FILE-like tool call although no tools were supplied. No code correctness conclusion and no proof that literal FILE markers alone trigger parsing.'}
    except (OSError,ValueError,TypeError,KeyError):return None


class FileProtocolFailure(CellLimit):
    pass


class ProtocolAwareGateway(DeadlineAwareGateway):
    def __exit__(self,*exc):
        result=super().__exit__(*exc)
        # Preserve unrelated caller failures even if an old error is present.
        if exc[0] is not RunnerError or str(exc[1])!='Ollama stream ended without a final done=true event':return result
        evidence=classify(self.directory.parent,_SYSTEM.get(),self.requests)
        if evidence is not None:
            run.once(self.directory.parent/'local-output-protocol-failure.json',evidence)
            raise FileProtocolFailure('Known Flint no-tools FILE/tool-call failure; failed configuration attempt, no usable candidate, token usage unknown') from exc[1]
        return result


def verify(directory,digest):
    if run.infra.sha(directory/AMENDMENT)!=digest:raise ValueError('Continuation amendment changed')
    a=run.read(directory/AMENDMENT)
    if (a['schema_version']!='flint-protocol-continuation-v1' or a['policy']!=POLICY
            or a['executor_module']!=MODULE or a['unstarted_cells']!=[f'f{n:03d}' for n in range(17,87)]
            or a['automatic_retries'] is not False or a['model_profile_changes'] is not None):
        raise ValueError('Unexpected prospective continuation scope')
    plan=verify_original(directory,a['original_plan_sha256'])
    run.verify_hashes(Path('/'),a['source_sha256'])
    for cell,expected in a['prior_cell_freezes'].items():
        path=directory/'cells'/cell/'cell-frozen.json'
        if run.infra.sha(path)!=expected:raise ValueError('Prior cell evidence changed')
        run.verify_hashes(path.parent,run.read(path)['artifacts_sha256'])
    for epoch,expected in a['prior_epoch_freezes'].items():
        path=directory/'executions'/epoch/'execution-frozen.json'
        if run.infra.sha(path)!=expected:raise ValueError('Prior epoch evidence changed')
        run.verify_hashes(directory,run.read(path)['artifacts_sha256'])
    return plan


def authorization(directory,digest):
    a=run.read(directory/AMENDMENT)
    prior=_authorization(directory,a['original_plan_sha256'])
    receipt=run.read(directory/AUTHORIZATION)
    if (run.infra.sha(directory/AMENDMENT)!=digest or receipt.get('execution_authorized') is not True
            or receipt.get('amendment_sha256')!=digest or receipt.get('original_plan_sha256')!=a['original_plan_sha256']
            or receipt.get('unstarted_cells')!=a['unstarted_cells'] or receipt.get('owner_instruction')!='mach weiter'):
        raise ValueError('Continuation authorization changed')
    return {**prior,'continuation_amendment_sha256':digest,'continuation_policy':POLICY,
            'continuation_owner_instruction':receipt['owner_instruction']}


@contextmanager
def configured():
    original=run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway
    run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway=MODULE,verify,authorization,ProtocolAwareGateway
    try:yield
    finally:run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway=original


def prepare(directory):
    digest=run.infra.sha(directory/'plan.json');plan=verify_original(directory,digest)
    records=run.old.existing_cells(directory)
    if set(records)!={f'f{n:03d}' for n in range(1,17)}:raise ValueError('Expected exactly16 preserved started positions')
    if (run.read(directory/'current-status.json')['status']!='stopped'
            or records['f016']['result']['status']!='infrastructure_failure'
            or not records['f016']['postflight_clean']):raise ValueError('Expected clean diagnosed stop')
    proof=classify(directory/'cells/f016','direct-coding',run.read(directory/'cells/f016/wire/journal.json'))
    if proof is None:raise ValueError('Observed FILE/tool-call error not proven')
    epochs={}
    for epoch in (directory/'executions').iterdir():
        frozen=epoch/'execution-frozen.json'
        run.verify_hashes(directory,run.read(frozen)['artifacts_sha256'])
        epochs[epoch.name]=run.infra.sha(frozen)
    if set(epochs)!={'epoch-001'}:raise ValueError('Unexpected prior epochs')
    selected=[c['cell_id'] for c in plan['cells'] if c['cell_id'] not in records]
    paths=[Path(__file__).resolve(),run.ROOT/'tests/test_flint_suite_transport.py',
           run.ROOT/'docs/flint-protocol-continuation-v0.1.md']
    preflight=directory/'continuation-preflight-001/preflight-frozen.json'
    if preflight.exists():
        receipt=run.read(preflight)
        if receipt.get('model_attempt_started') is not False:raise ValueError('Preflight archive must not contain a started position')
        run.verify_hashes(preflight.parent,receipt['artifacts_sha256'])
        paths.extend([preflight,*[preflight.parent/name for name in receipt['artifacts_sha256']]])
    a={'schema_version':'flint-protocol-continuation-v1','prepared_at':run.utc_now(),
       'executor_module':MODULE,'policy':POLICY,'original_plan_sha256':digest,'unstarted_cells':selected,
       'trial_seconds':3600,'context_tokens_per_request':262144,'aggregate_token_cap':None,
       'model_profile_changes':None,'prompt_changes':None,'harness_changes':None,'automatic_retries':False,
       'known_failure_diagnosis':proof,'prior_failures_preserved':True,'evaluation_criteria_unchanged':True,
       'prior_cell_freezes':{c:run.infra.sha(directory/'cells'/c/'cell-frozen.json') for c in sorted(records)},
       'prior_epoch_freezes':epochs,'source_sha256':{str(p):run.infra.sha(p) for p in paths},
       'owner_instruction':'mach weiter','authorization_basis':'Owner authorized diagnosis and continuation of open positions; no claim of separate owner review of generated amendment hash.',
       'interpretation':'Only source-matched no-tools FILE/tool-call failures are terminal failed task_limit outcomes, with separate protocol receipts and unknown partial token usage. No recovered code, quality score, successful transport, retry or full raw completion is claimed. Unknown faults and all resource/cleanup failures still stop the entire controller.'}
    run.once(directory/AMENDMENT,a);amendment_digest=run.infra.sha(directory/AMENDMENT)
    run.once(directory/AUTHORIZATION,{'execution_authorized':True,'amendment_sha256':amendment_digest,
         'original_plan_sha256':digest,'unstarted_cells':selected,'owner_instruction':'mach weiter'})
    return {'directory':str(directory),'amendment_sha256':amendment_digest,'original_plan_sha256':digest,
            'unstarted_positions':len(selected),'first_position':selected[0]}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','execute','worker'])
    parser.add_argument('--directory',type=Path,required=True);parser.add_argument('--plan-sha256');parser.add_argument('--cell')
    parser.add_argument('--resume-unstarted',action='store_true')
    a=parser.parse_args(argv);d=a.directory.resolve()
    if a.command=='prepare':result=prepare(d)
    else:
        plan=verify(d,a.plan_sha256);authorization(d,a.plan_sha256)
        with configured():
            if a.command=='worker':
                amendment=run.read(d/AMENDMENT)
                if a.cell not in amendment['unstarted_cells'] or (d/'cells'/a.cell/'cell-frozen.json').exists():
                    raise ValueError('Never repeat a started/frozen position')
                return run.worker(d,a.plan_sha256,a.cell)
            if not a.resume_unstarted:raise ValueError('Explicit unstarted-only continuation required')
            result=run.execute(d,a.plan_sha256,resume=True)
    print(json.dumps(result,indent=2));return 1 if result.get('status')=='stopped' else 0


if __name__=='__main__':raise SystemExit(main())
