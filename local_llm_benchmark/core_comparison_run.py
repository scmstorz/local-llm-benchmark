"""Prepare and execute a frozen 123-cell model-profiled core comparison.

Preparation never generates, loads or unloads a model. Execution requires a
separate owner authorization bound to the exact plan. Every started cell is
attempted once. Later explicit continuations admit only unstarted cells.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import subprocess
import sys

from . import core_live_qualification as infra
from . import core_suite
from .calibration_run import LocalClient, activity, once, save
from .core_model_profiles import condition, validate_deployment
from .core_profile import ProfileBinding, ProfileSession, activate
from .core_profile_gateway import CoreProfileGateway
from .core_comparison_cells import dispatch, outcome, coding_containment, CellLimit, test_runtime_selection, native_test_runtime, sandbox_metadata_probe
from .runner import utc_now, git_commit
from .workflow_context import ContextAdmission, ContextExhausted

ROOT=infra.ROOT
MODULE='local_llm_benchmark.core_comparison_run'
REGISTRY=infra.REGISTRY
CONTEXT=131072
EMERGENCY_REQUESTS=10000
SYSTEMS={'direct-text','direct-coding','mini-coding','pi-coding','mini-log','pi-log',
         'canonical-rollout','mini-rollout','pi-rollout','mini-supplier','pi-supplier','mirror','vibe'}


def matrix(root=ROOT):
    loaded=core_suite.load_catalog(root);profiles=infra.load(root/'models/core-comparison-profiles-v0.2.json')['profiles']
    cells=[];block=0
    for case in loaded['suite']['cases']:
        systems=case['systems']+(['mirror','vibe'] if case['family']=='coding' else [])
        if infra.sha(root/case['case_path'])!=case['case_sha256']:raise ValueError('Case differs from frozen suite')
        for system in systems:
            if system not in SYSTEMS:raise ValueError('Unsupported system')
            order=profiles[block%3:]+profiles[:block%3];block+=1
            for profile in order:
                cells.append({'cell_id':f'cell-{len(cells)+1:03d}','block':block,
                    'case_id':case['case_id'],'case_path':case['case_path'],'case_sha256':case['case_sha256'],
                    'family':case['family'],'system':system,'legacy_num_ctx':case.get('num_ctx',8192),
                    'model':profile['model'],'profile_id':profile['profile_id'],
                    'maximum_model_requests':1 if system in {'direct-text','direct-coding','canonical-rollout'} else EMERGENCY_REQUESTS})
    if len(cells)!=123 or len({r['case_id'] for r in cells})!=23:raise ValueError('Unexpected suite scope')
    return loaded,cells


def prepare(directory: Path):
    directory=directory.resolve()
    if not directory.is_relative_to(ROOT/'results/agentic-studies') or directory.exists():
        raise ValueError('A new private results/agentic-studies directory is required')
    loaded,cells=matrix();registry=infra.load(REGISTRY)
    # Captured identities/oracles were qualified separately; inspect metadata only.
    proof=ROOT/'results/agentic-dry-runs/core-profile-live-qualification-v0.1'
    old=infra.load(proof/'preparation-20261125T185820Z/plan.json')
    receipt=ROOT/'reports/core-profile-live-qualification-v0.2.json'
    accepted=infra.load(receipt)
    if len(accepted['latest_interface_matrix'])!=12 or not all(x['transport_and_tools'] for x in accepted['latest_interface_matrix']):
        raise ValueError('Missing observed basic interface coverage')
    client=LocalClient(15)
    metadata={'version':client.version(),'models':client.list_models(),'running':client.list_running_models(),
              'shows':{p['model']:client.show_model(p['model']) for p in registry['profiles']}}
    directory.mkdir(parents=True)
    once(directory/'metadata-before.json',metadata);once(directory/'profiles.json',registry)
    for cell in cells:
        cell['condition']=condition(cell['profile_id'],num_ctx=CONTEXT,num_predict=CONTEXT-1,seed=42,registry_path=directory/'profiles.json')
        tag=next(x for x in metadata['models']['models'] if x['name']==cell['model'])
        validate_deployment(cell['condition'],tag=tag,runtime=metadata['version'],show=metadata['shows'][cell['model']],registry_path=directory/'profiles.json')
    for cell in cells:
        if cell['system']=='direct-text':
            from .runner import load_case
            load_case(ROOT,Path(cell['case_path']))
    review=[]
    for cell in cells:
        if cell['family']=='coding':continue
        case=infra.load(ROOT/cell['case_path'])
        review.append({'cell_id':cell['cell_id'],'case_id':cell['case_id'],
            'case_path':cell['case_path'],'system':cell['system'],
            'evaluation':case['evaluation'],
            'kind':'existing_text_rubric' if cell['system']=='direct-text' else 'supplemental_source_review',
            'answer':'pending_generation','source_binding':'All case references frozen in plan source_sha256'})
    once(directory/'evaluation-index.json',{'not_a_blinded_candidate_bundle':True,'reviews':review})
    fingerprints=core_suite._fingerprints(ROOT,loaded)
    sources={str(ROOT/r['path']):r['sha256'] for r in fingerprints}
    sources.update({str(p):infra.sha(p) for p in [REGISTRY,receipt,directory/'metadata-before.json',directory/'profiles.json',directory/'evaluation-index.json',
        ROOT/'tasks/coding/track-b/external-cli-v0.3.json'] if p.exists()})
    from .external_cli import PROTOCOLS,runtime_identity
    sources[str(ROOT/PROTOCOLS['v0.3'])]=infra.sha(ROOT/PROTOCOLS['v0.3'])
    identities={h:runtime_identity(ROOT,h,condition='v0.3') for h in ['mirror','vibe']}
    # Bind installed CLI identities and helper paths without starting candidates.
    from .pi_v03_adapter import load_pi_v03_harness
    pi=load_pi_v03_harness(ROOT);identities['pi']={'binary':str(pi['binary'].resolve()),'version':pi['observed_version'],'node_version':pi['node_version']}
    once(directory/'cli-identities.json',identities);sources[str(directory/'cli-identities.json')]=infra.sha(directory/'cli-identities.json')
    for p in [*list((ROOT/'local_llm_benchmark').glob('*.py')),ROOT/'integrations/pi/package-lock.json',Path(pi['binary']).resolve()]:sources[str(p)]=infra.sha(p)
    for actor in ['mirror','vibe']:
        for rel in [f'integrations/{actor}/pyproject.toml',f'integrations/{actor}/uv.lock',f'integrations/{actor}/capture.py']:
            p=ROOT/rel
            if p.exists():sources[str(p)]=infra.sha(p)
    runtimes={name:str(native_test_runtime(name)) for name in ['{python}','node','php']}
    for p in runtimes.values():sources[p]=infra.sha(p)
    # The legacy PHP entry point is a Valet shell wrapper. Bind both the
    # wrapper bytes and its selected native target, without executing it.
    import shutil
    for name in ['{python}','node','php']:
        selected=Path(shutil.which(sys.executable if name=='{python}' else name)).resolve()
        sources[str(selected)]=infra.sha(selected)
    for p in [ROOT/'docs/core-profile-comparison-v0.1.md',
              ROOT/'tests/test_core_comparison_run.py',ROOT/'tests/test_core_comparison_lifecycles.py']:
        sources[str(p)]=infra.sha(p)
    for b in old['tokenizers'].values():
        p=Path(b['manifest']);sources[str(p)]=infra.sha(p)
        if b['kind']=='artifact_json':
            sources[b['path']]=infra.sha(b['path'])
            for p in Path(b['runtime']).rglob('*'):
                if p.is_file() and '__pycache__' not in p.parts:sources[str(p)]=infra.sha(p)
    plan={'schema_version':'core-comparison-profiled-study-v1','prepared_at':utc_now(),'prepared_from_commit':git_commit(ROOT),
        'status_at_preparation':'prepared_execution_not_authorized','execution_authorized':False,
        'scope':'23 existing cases, 41 task/system cells per model, 3 selected models, 123 cells total',
        'profiles':registry['profiles'],'cells':cells,'trial_seconds':3600,'context_tokens_per_request':CONTEXT,
        'maximum_active_safety_seconds':123*3600,'aggregate_token_cap':None,'automatic_retries':0,
        'seed':42,'repeats_per_cell':1,'normal_request_cap':None,'emergency_request_ceiling':EMERGENCY_REQUESTS,
        'emergency_controller_steps':EMERGENCY_REQUESTS*2,
        'maximum_generation_requests':sum(c['maximum_model_requests'] for c in cells),
        'resource_gate':old['resource_gate'],'tokenizers':old['tokenizers'],'identities':identities,'candidate_test_runtimes':runtimes,
        'source_sha256':sources,'python':sys.executable,'python_version':sys.version,
        'basic_interface_receipt':str(receipt.relative_to(ROOT)),
        'admission_limits':'Read-only interface evidence does not prove every production tool, compaction or full-context memory stability. Bolt/Vibe exact-output failure remains failed; transport passed.',
        'execution_policy':{'task_failures':'Record score/failure and continue next independent cell after verified cleanup. Includes malformed actions, wrong reports/code, no valid finish and local budget exhaustion.',
            'shared_failures':'Stop on source/model/runtime drift, unsafe cleanup, foreign load, invalid context/tokenizer accounting, failed OS acceptance or unexpected controller errors.',
            'timeout':'Trial failure; continue only after owned-tree cleanup, successful unload and empty backend postflight. Unknown partial usage remains unknown.',
            'continuation':'Explicitly authorized fresh execution epoch, only cells without an existing directory. Never repeat a started or terminal cell; preserve all preceding epoch/cell freezes.'},
        'timing':'Whole worker includes setup/render/load/tools/verification. Outer30s idle gate and subsequent unload are separate. External CLI retains its inner30s gate; record it separately, not as model time.',
        'evaluation':{'deterministic':'Existing frozen verifier/contracts; runtime/termination/strict transport and task success reported separately.',
            'text':'45direct text answers need current interactive Codex assessment using existing per-case rubrics/schemas. No paid judge API, no automatic quality scores from formal checks.',
            'agentic_prose':'33log/document reports need supplementary source-bound free-text review under existing contracts; no new writing-workflow checker.',
            'ranking':'Quality first, latency/reliability shown separately by task family; no pooled universal score. One seed is exploratory, not variance estimation.',
            'masking':'Prepare source/response review index; individual judgments must be frozen before revealing candidate mappings. Operator knows profile set/order; no independent fully blinded claim.'},
        'authorization_basis':'Owner ja,mach requests preparation and offline validation. Exact executable plan and safety budget are to be reviewed jointly BEFORE large model execution.'}
    once(directory/'plan.json',plan)
    return {'directory':str(directory),'plan_sha256':infra.sha(directory/'plan.json'),'cells':123,'tasks':23,'models':3,'maximum_active_hours':123,'model_generations_in_preparation':0}


def verify(directory,digest):
    if infra.sha(directory/'plan.json')!=digest:raise ValueError('Frozen plan changed')
    p=infra.load(directory/'plan.json')
    if p['python_version']!=sys.version or p['trial_seconds']!=3600 or len(p['cells'])!=123:raise ValueError('Frozen study/runtime changed')
    for name,h in p['source_sha256'].items():
        if infra.sha(name)!=h:raise ValueError('Frozen dependency changed: '+name)
    for name,expected in p['candidate_test_runtimes'].items():
        if str(native_test_runtime(name))!=expected:raise ValueError('Selected native test runtime changed: '+name)
    b=next(x for x in p['tokenizers'].values() if x['kind']=='gguf_runner');prefix=b['metadata_prefix']
    import hashlib
    with Path(b['model_blob']).open('rb') as f:
        if hashlib.sha256(f.read(prefix['metadata_prefix_bytes'])).hexdigest()!=prefix['metadata_prefix_sha256']:raise ValueError('GGUF metadata changed')
    return p


def authorization(path,digest):
    a=infra.load(path)
    if a.get('schema_version')!='core-comparison-owner-authorization-v1' or a.get('study_plan_sha256')!=digest or a.get('execution_authorized') is not True or not a.get('owner_instruction'):
        raise ValueError('Exact separate owner execution authorization required')
    return a


def check_cli_identity(plan,cell):
    system=cell['system']
    if system in {'mirror','vibe'}:
        from .external_cli import runtime_identity
        observed=runtime_identity(ROOT,system,condition='v0.3')
        if observed!=plan['identities'][system]:raise ValueError('Installed CLI differs from prepared study: '+system)
    elif system.startswith('pi-'):
        from .pi_v03_adapter import load_pi_v03_harness
        pi=load_pi_v03_harness(ROOT)
        observed={'binary':str(pi['binary'].resolve()),'version':pi['observed_version'],'node_version':pi['node_version']}
        if observed!=plan['identities']['pi']:raise ValueError('Installed Pi differs from prepared study')


class StudyBackend(infra.Backend):
    def stream_chat(self,payload):
        if self.generations>=self.maximum_requests:raise CellLimit('emergency_model_request_guard')
        yield from super().stream_chat(payload)


def worker(directory,digest,cell_id,auth_path):
    plan=verify(directory,digest);a=authorization(auth_path,digest);cell=next(c for c in plan['cells'] if c['cell_id']==cell_id)
    output=directory/'cells'/cell_id;deadline=float(os.environ['LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC'])
    binding=ProfileBinding(cell['condition'],registry_path=directory/'profiles.json')
    backend=StudyBackend(output,deadline,binding.profile,plan['tokenizers'][cell['model']],cell['maximum_model_requests'])
    gateway=CoreProfileGateway(binding,directory=output/'wire',backend=backend,
        admission=ContextAdmission(backend.render,backend.count,context_tokens=CONTEXT),deadline=deadline)
    result={'cell_id':cell_id,'model':cell['model'],'case_id':cell['case_id'],'system':cell['system'],'status':'started'}
    try:
        check_cli_identity(plan,cell)
        coding=cell['family']=='coding'
        with gateway,activate(ProfileSession(binding,origin=gateway.origin,deadline=deadline)),test_runtime_selection(),sandbox_metadata_probe():
            with coding_containment(output/'candidate-tests',cell['case_path']) if coding else nullcontext():
                kernel=dispatch(cell,output,deadline=deadline,authorization=a,gate=infra.load(output/'resource-gate.json'),resource_gate=plan['resource_gate'],maximum_steps=plan['emergency_controller_steps'])
                result.update(outcome(cell,kernel,output),status='complete')
        failed=[r for r in gateway.requests if r['status']!='complete']
        if failed:
            if all(r.get('error') in {'ContextExhausted','CellLimit'} for r in failed):raise CellLimit('context_or_emergency_limit')
            raise RuntimeError('Gateway request failed: '+str(failed))
        if any(not r.get('generation_complete',False) for r in gateway.requests):
            result.update(status='task_limit',task_status='failed',deterministic_verified_success=False,limit='remaining_context_output_exhausted')
        if not gateway.requests:raise RuntimeError('Cell completed without a model request')
    except (CellLimit,ContextExhausted) as e:
        result.update(status='task_limit',task_status='failed',deterministic_verified_success=False,error={'type':type(e).__name__,'message':str(e)})
    except Exception as e:
        result.update(status='infrastructure_failure',error={'type':type(e).__name__,'message':str(e)})
    finally:
        result['model_requests']=backend.generations;result['usage']=[r.get('usage') for r in gateway.requests]
        once(output/'result.json',result)
    return 2 if result['status']=='infrastructure_failure' else 0


def decide(result,watch,post):
    """Safety and shared invariants stop a study; task outcomes do not."""
    if not post.get('clean') or not watch.get('cleanup_finished') or watch.get('monitor_error') is not None:
        return 'stop_shared_failure'
    if watch.get('deadline_cleanup_error') or watch.get('final_cleanup_error'):return 'stop_shared_failure'
    if watch.get('timed_out'):return 'continue_with_trial_timeout'
    if result.get('status') not in {'complete','task_limit'} or watch.get('returncode')!=0:return 'stop_shared_failure'
    return 'continue'


def existing_cells(directory):
    output={}
    for cell in (directory/'cells').glob('*'):
        if not cell.is_dir():continue
        frozen=cell/'cell-frozen.json'
        if not frozen.exists():raise ValueError('Unclosed started cell; preserve and investigate, never rerun: '+cell.name)
        d=infra.load(frozen)
        for name,h in d['artifacts_sha256'].items():
            if infra.sha(cell/name)!=h:raise ValueError('Prior cell evidence changed')
        output[cell.name]=infra.load(cell/'completion.json')
    return output


def execute(directory,digest,auth_path,*,resume=False,client=None,gate_runner=None,bounded=None):
    plan=verify(directory,digest);a=authorization(auth_path,digest)
    prior=existing_cells(directory)
    if prior and not resume:raise ValueError('Explicit continuation required for existing study')
    epochs=directory/'executions';epochs.mkdir(exist_ok=True)
    for path in epochs.iterdir():
        if path.is_dir() and not (path/'execution-frozen.json').exists():raise ValueError('Unclosed prior execution epoch')
        if path.is_dir():
            f=infra.load(path/'execution-frozen.json')
            for rel,h in f['artifacts_sha256'].items():
                if infra.sha(directory/rel)!=h:raise ValueError('Prior execution evidence changed')
    selected=[c for c in plan['cells'] if c['cell_id'] not in prior]
    if not selected:raise ValueError('No unstarted cells remain')
    epoch=epochs/f'epoch-{len(list(epochs.iterdir()))+1:03d}';epoch.mkdir()
    once(epoch/'execution-started.json',{'at':utc_now(),'plan_sha256':digest,'authorization':a,'authorization_sha256':infra.sha(auth_path),'admitted_unstarted_cells':[c['cell_id'] for c in selected],'previous_cell_count':len(prior),'continuation':resume})
    progress={'plan_sha256':digest,'status':'running','cells':[]};client=client or LocalClient(15)
    gate_runner=gate_runner or infra.run_resource_gate
    awake=None
    try:
        awake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
        for cell in selected:
            verify(directory,digest);output=directory/'cells'/cell['cell_id'];output.mkdir(parents=True,exist_ok=False)
            profile=cell['condition']['candidate']
            try:
                gate=gate_runner({'resource_gate':plan['resource_gate'],'runtime':{'version':profile['ollama_version']},'deployment':{'name':cell['model'],'digest':profile['model_digest']}},client=client,process_reader=infra.processes)
                once(output/'resource-gate.json',gate)
            except Exception as e:
                # No model attempt admitted. Keep admission failure separate;
                # the empty cell directory is removed, not a started trial.
                output.rmdir();once(epoch/'admission-failure.json',{'cell_id':cell['cell_id'],'error':str(e),'at':utc_now()});raise
            def monitor():
                if any(p.get('elapsed')=='service_registration' for p in infra.processes()):raise RuntimeError('Consumer service restarted')
                value=activity(client,cell['model'],plan['resource_gate']['blocking_process_rules'])
                with (output/'resource-monitor.jsonl').open('a') as f:f.write(json.dumps(value)+'\n')
            watch=None;launch_error=None;cleanup_error=None;before={};after={}
            try:
                with infra.tree_watchdog():
                    launch=bounded or infra.workflow_watchdog.run_bounded
                    watch=launch([plan['python'],'-B','-m',MODULE,'worker','--directory',str(directory),'--plan-sha256',digest,'--cell',cell['cell_id'],'--authorization',str(auth_path)],output/'watchdog',seconds=3600,monitor=monitor)
            except (Exception,KeyboardInterrupt) as e:
                launch_error={'type':type(e).__name__,'message':str(e)}
            finally:
                try:
                    before=client.list_running_models()
                    for m in before.get('models',[]):
                        if m['name']==cell['model'] and m['digest']==profile['model_digest']:client.unload_model(m['name'])
                    after=client.list_running_models()
                except (Exception,KeyboardInterrupt) as e:cleanup_error={'type':type(e).__name__,'message':str(e)}
                post={'before':before,'after':after,'clean':cleanup_error is None and after.get('models')==[],'error':cleanup_error};once(output/'postflight.json',post)
            try:
                result=infra.load(output/'result.json') if (output/'result.json').exists() else {'cell_id':cell['cell_id'],'status':'interrupted','usage':None,'partial_usage_unknown':True}
            except Exception as e:
                result={'cell_id':cell['cell_id'],'status':'infrastructure_failure','error':{'type':type(e).__name__,'message':str(e)}}
            decision='stop_shared_failure' if launch_error else decide(result,watch or {},post)
            completion={'cell_id':cell['cell_id'],'decision':decision,'result':result,'watchdog':watch,'postflight_clean':post['clean'],'completed_at':utc_now()}
            if launch_error:completion['launch_error']=launch_error
            completion['effective_task_success']=result.get('deterministic_verified_success') if decision=='continue' else False
            if watch and watch.get('timed_out'):
                completion.update(trial_outcome='timeout',partial_usage_unknown=True)
            once(output/'completion.json',completion)
            once(output/'cell-frozen.json',{'at':utc_now(),'plan_sha256':digest,'artifacts_sha256':{str(p.relative_to(output)):infra.sha(p) for p in sorted(output.rglob('*')) if p.is_file()}})
            progress['cells'].append(completion);save(epoch/'progress.json',progress)
            if decision=='stop_shared_failure':raise RuntimeError('Stopped at shared execution/safety boundary')
        progress['status']='generation_complete_pending_semantic_review'
    except (Exception,KeyboardInterrupt) as e:
        progress.update(status='stopped',error={'type':type(e).__name__,'message':str(e)})
    finally:
        if awake is not None:
            try:awake.terminate();awake.wait(timeout=5)
            except (OSError,subprocess.TimeoutExpired):pass
        save(epoch/'progress.json',progress)
        owned=[directory/'cells'/r['cell_id'] for r in progress['cells']]
        paths=[p for d in [epoch,*owned] for p in d.rglob('*') if p.is_file()]
        once(epoch/'execution-frozen.json',{'at':utc_now(),'plan_sha256':digest,'artifacts_sha256':{str(p.relative_to(directory)):infra.sha(p) for p in sorted(paths)}})
        save(directory/'current-status.json',{'at':utc_now(),'epoch':epoch.name,'status':progress['status'],'finished_cells':len(prior)+len(progress['cells']),'remaining_cells':123-len(prior)-len(progress['cells']),'error':progress.get('error')})
    return progress


def report(directory,digest):
    plan=verify(directory,digest);records=existing_cells(directory)
    rows=[]
    for cell in plan['cells']:
        row={k:cell[k] for k in ['cell_id','model','case_id','family','system']};done=records.get(cell['cell_id'])
        row.update(status='not_started' if done is None else done['result']['status'],completion=done)
        row['case_path']=cell['case_path']
        if done:
            row['effective_task_success']=done.get('effective_task_success')
            record=done['result'].get('record_path')
            if record:
                row['answer_artifacts']=[str(p) for p in sorted(Path(record).parent.iterdir()) if p.is_file() and ('response' in p.name or 'report' in p.name)]
        if done and cell['family']!='coding':row['semantic_review']='pending_under_existing_case_contract'
        rows.append(row)
    return {'plan_sha256':digest,'rows':rows,'completed_cells':len(records),'pending_cells':123-len(records),'quality_scores_not_inferred_from_formal_checks':True,'all_families_ranked_separately':True}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['prepare','execute','worker','report']);p.add_argument('--directory',type=Path,required=True);p.add_argument('--plan-sha256');p.add_argument('--authorization',type=Path);p.add_argument('--cell');p.add_argument('--resume-unstarted',action='store_true');a=p.parse_args()
    if a.command=='prepare':result=prepare(a.directory)
    elif a.command=='worker':return worker(a.directory,a.plan_sha256,a.cell,a.authorization)
    elif a.command=='execute':result=execute(a.directory,a.plan_sha256,a.authorization,resume=a.resume_unstarted)
    else:result=report(a.directory,a.plan_sha256)
    print(json.dumps(result,indent=2));return 1 if result.get('status')=='stopped' else 0


if __name__=='__main__':raise SystemExit(main())
