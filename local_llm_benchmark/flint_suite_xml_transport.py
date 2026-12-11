"""Prospective continuation after the captured no-tools Mini/XML output failure.

Original kernels, prior policies, artifacts and scores are unchanged. Only the
exact new XML error under the admitted Mini JSON-action contract is local.
"""
from contextlib import contextmanager
import argparse
import hashlib
import json
from pathlib import Path

from . import flint_suite_transport as previous
from .core_comparison_transport import _SYSTEM
from .runner import RunnerError

run=previous.run
MODULE='local_llm_benchmark.flint_suite_xml_transport'
POLICY='flint-mini-no-tools-xml-protocol-failure-v1'
AMENDMENT='mini-xml-continuation-v0.1.json'
AUTHORIZATION='mini-xml-continuation-authorization-v0.1.json'
ERROR='incomplete GLM tool call: XML syntax error on line 1: element <tool_call> closed by </arg_value>'
MINI_SYSTEMS={'mini-coding','mini-log','mini-rollout','mini-supplier'}


def classify(directory,system,requests):
    if system not in MINI_SYSTEMS or not requests:return None
    try:
        if [r.get('sequence') for r in requests]!=list(range(1,len(requests)+1)):return None
        if any(r.get('status')!='complete' or not r.get('generation_complete') for r in requests[:-1]):return None
        entry=requests[-1];sequence=entry['sequence'];wire=directory/'wire';stem=f'request-{sequence:04d}'
        if (entry.get('path')!='/api/chat' or entry.get('status')!='failed' or entry.get('error')!='ValueError'
                or entry.get('detail')!=ERROR):return None
        request=run.read(wire/(stem+'.upstream.json'));client=run.read(wire/(stem+'.json'))
        bound=run.read(wire/'binding.json');profile=bound['candidate'];limits=bound['limits']
        metadata=run.read(wire/'deployment.json');fmt=request.get('format')
        if (profile['model']!=run.runtime.MODEL or profile['parser']!='flint' or profile['think'] is not True
                or request.get('model')!=profile['model'] or request.get('tools') or client.get('tools')
                or request.get('stream') is not True or request.get('think') is not True
                or request.get('truncate') is not False or request.get('shift') is not False
                or limits['num_ctx']!=262144 or request['options']['num_ctx']!=limits['num_ctx']
                or request['options']['seed']!=limits['seed']
                or any(request['options'].get(k)!=v for k,v in profile['sampling'].items())
                or metadata['runtime']['version']!=profile['ollama_version']
                or metadata['tag']['name']!=profile['model'] or metadata['tag']['digest']!=profile['model_digest']
                or metadata['show']['parser']!='flint'
                or entry['profile_audit']['profile_binding_sha256']!=run.binding_sha256(bound)):
            return None
        if (not isinstance(fmt,dict) or not isinstance(fmt.get('oneOf'),list) or not fmt['oneOf']
                or '"action"' not in json.dumps(fmt) or fmt!=client.get('format')):return None
        admission=entry['context_admission'];tokens=admission['input_tokens'];prompt=admission['rendered_prompt']
        if (type(tokens) is not int or tokens<1 or admission['context_tokens']!=limits['num_ctx']
                or admission['rendered_prompt_sha256']!=hashlib.sha256(prompt.encode()).hexdigest()
                or admission['truncate'] is not False or admission['shift'] is not False
                or admission['available_output_tokens']!=limits['num_ctx']-tokens
                or request['options']['num_predict']!=admission['effective_output_ceiling']
                or request['options']['num_predict']!=min(limits['num_predict'],limits['num_ctx']-tokens)):
            return None
        resident=run.read(directory/f'resident-before-{sequence:04d}.json')['models']
        if (len(resident)!=1 or resident[0]['name']!=profile['model'] or resident[0]['digest']!=profile['model_digest']
                or resident[0]['context_length']!=limits['num_ctx']):return None
        events=[json.loads(line) for line in (wire/(stem+'.upstream.ndjson')).read_text().splitlines()]
        calls=0
        for event in events:
            message=event.get('message',{})
            if (event.get('model')!=profile['model'] or event.get('done') is not False or event.get('error')
                    or message.get('role')!='assistant'):return None
            native_calls=message.get('tool_calls',[])
            if not isinstance(native_calls,list):return None
            for call in native_calls:
                if not isinstance(call.get('function',{}).get('name'),str):return None
            calls+=len(native_calls)
        if not events or not calls:return None
        prefix=[]
        for r in requests[:-1]:
            usage=r['usage']
            if (any(type(usage.get(k)) is not int or usage[k]<0 for k in ('prompt_tokens','completion_tokens','total_tokens'))
                    or usage['total_tokens']!=usage['prompt_tokens']+usage['completion_tokens']):return None
            prefix.append({'sequence':r['sequence'],'usage':usage})
        return {'policy':POLICY,'failure_domain':'cell_local_model_output_protocol','failed_request':sequence,
                'native_parser_error':ERROR,'strict_transport_success':False,'automatic_retry':False,
                'partial_failed_request_token_usage':None,'completed_request_usage':prefix,
                'unexpected_native_tool_calls_observed':calls,'partial_native_events':len(events),
                'schema_sha256':run.binding_sha256(fmt),
                'request_sha256':run.infra.sha(wire/(stem+'.upstream.json')),
                'partial_stream_sha256':run.infra.sha(wire/(stem+'.upstream.ndjson')),
                'interpretation':'Mini requested one JSON action and supplied no native tools. Native tool calls and malformed XML are an output/protocol failure. No response repair, inferred completion, code-quality score or execution of native calls is authorized. Existing kernel/verifier results remain separate.'}
    except (OSError,ValueError,TypeError,KeyError,AttributeError):return None


class MiniXMLProtocolFailure(previous.CellLimit):
    pass


class XMLAwareGateway(previous.ProtocolAwareGateway):
    def __exit__(self,*exc):
        result=super().__exit__(*exc)
        if exc[0] is not None and (exc[0] is not RunnerError or str(exc[1])!='Ollama stream ended without a final done=true event'):
            return result
        evidence=classify(self.directory.parent,_SYSTEM.get(),self.requests)
        if evidence is not None:
            run.once(self.directory.parent/'local-mini-xml-protocol-failure.json',evidence)
            raise MiniXMLProtocolFailure('Known Mini JSON-action/native-XML failure; terminal failed configuration attempt, incomplete request token usage unknown') from exc[1]
        return result


def verify(directory,digest):
    if run.infra.sha(directory/AMENDMENT)!=digest:raise ValueError('Mini/XML amendment changed')
    a=run.read(directory/AMENDMENT)
    if (a['schema_version']!='flint-mini-xml-continuation-v1' or a['policy']!=POLICY or a['executor_module']!=MODULE
            or a['unstarted_cells']!=[f'f{n:03d}' for n in range(61,87)]
            or a['automatic_retries'] is not False or a['model_profile_changes'] is not None):
        raise ValueError('Unexpected Mini/XML continuation scope')
    plan=previous.verify(directory,a['previous_amendment_sha256'])
    run.verify_hashes(Path('/'),a['source_sha256'])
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
            or receipt.get('owner_instruction')!='ok, mach weiter'):raise ValueError('Mini/XML authorization changed')
    return {**prior,'continuation_amendment_sha256':digest,'continuation_policy':POLICY,
            'previous_continuation_policy':previous.POLICY,'continuation_owner_instruction':receipt['owner_instruction']}


@contextmanager
def configured():
    original=run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway
    run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway=MODULE,verify,authorization,XMLAwareGateway
    try:yield
    finally:run.MODULE,run.verify,run.authorization,run.DeadlineAwareGateway=original


def prepare(directory):
    old_digest=run.infra.sha(directory/previous.AMENDMENT);plan=previous.verify(directory,old_digest)
    records=run.old.existing_cells(directory)
    if set(records)!={f'f{n:03d}' for n in range(1,61)}:raise ValueError('Expected60 preserved started positions')
    last=records['f060']
    if (run.read(directory/'current-status.json')['status']!='stopped' or not last['postflight_clean']
            or last['result']['status']!='infrastructure_failure'
            or last['result']['system']!='mini-coding'):raise ValueError('Expected clean Mini/XML stop')
    proof=classify(directory/'cells/f060','mini-coding',run.read(directory/'cells/f060/wire/journal.json'))
    if proof is None:raise ValueError('Captured Mini/XML failure did not match')
    epochs={}
    for epoch in (directory/'executions').iterdir():
        path=epoch/'execution-frozen.json';run.verify_hashes(directory,run.read(path)['artifacts_sha256'])
        epochs[epoch.name]=run.infra.sha(path)
    if set(epochs)!={'epoch-001','epoch-002'}:raise ValueError('Unexpected prior epochs')
    selected=[c['cell_id'] for c in plan['cells'] if c['cell_id'] not in records]
    paths=[Path(__file__).resolve(),run.ROOT/'tests/test_flint_suite_xml_transport.py',
           run.ROOT/'docs/flint-mini-xml-continuation-v0.1.md',directory/previous.AMENDMENT,directory/previous.AUTHORIZATION]
    a={'schema_version':'flint-mini-xml-continuation-v1','prepared_at':run.utc_now(),
       'executor_module':MODULE,'policy':POLICY,'previous_amendment_sha256':old_digest,
       'original_plan_sha256':run.infra.sha(directory/'plan.json'),'unstarted_cells':selected,
       'trial_seconds':3600,'context_tokens_per_request':262144,'aggregate_token_cap':None,'automatic_retries':False,
       'model_profile_changes':None,'prompt_changes':None,'harness_changes':None,'evaluation_criteria_unchanged':True,
       'known_failure_diagnosis':proof,'prior_failures_preserved':True,
       'prior_cell_freezes':{c:run.infra.sha(directory/'cells'/c/'cell-frozen.json') for c in sorted(records)},
       'prior_epoch_freezes':epochs,'source_sha256':{str(p):run.infra.sha(p) for p in paths},
       'owner_instruction':'ok, mach weiter','authorization_basis':'Owner authorized diagnosis and continuation of26 open positions. Generated hash is an implementation receipt, not a claim of separate owner review.',
       'interpretation':'Exact no-tools Mini action-schema/XML mismatch becomes a failed task_limit position with a protocol receipt. Prefix usage remains known, incomplete request usage unknown, verifier results preserved. Original f060 stays an infrastructure failure; no retry or rescore. Prior FILE policy still applies; unknown faults and all resource/cleanup failures stop.'}
    run.once(directory/AMENDMENT,a);digest=run.infra.sha(directory/AMENDMENT)
    run.once(directory/AUTHORIZATION,{'execution_authorized':True,'amendment_sha256':digest,
             'unstarted_cells':selected,'owner_instruction':'ok, mach weiter'})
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
