"""Prospective Flint qualification and full-suite extension; historical runs stay frozen.

Every started position is terminal. Continuations admit only unstarted positions.
Owner pause requests are checked between positions; SIGTERM safely cancels an
active owned worker. Both paths record a reason and preserve raw evidence.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import fcntl
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.request

from . import core_comparison_run as old
from . import core_live_qualification as infra
from . import flint_qualification as fixtures
from . import flint_suite_runtime as runtime
from .calibration_run import LocalClient, once, save
from .comprehensive_comparison import ROOT, read
from .comprehensive_qualification_monitor import StatusMonitor, POLICY
from .comprehensive_runtime import practical_lifecycle
from .comprehensive_study import evaluation_index
from .comprehensive_study_executor import owner_pause_signals, preserve_unstarted_admissions
from .core_comparison_cells import (CellLimit, dispatch, outcome, coding_containment,
                                    test_runtime_selection, sandbox_metadata_probe, native_test_runtime)
from .core_comparison_report import verify_hashes
from .core_comparison_transport import DeadlineAwareGateway, _SYSTEM
from .core_model_profiles import condition, binding_sha256, validate_deployment, validate_condition
from .core_profile import ProfileBinding
from .core_profile_gateway import CoreProfileGateway
from .flint_mini_history_qualification import mini_probe
from .mini_reasoning_history import stamp
from .ollama import OllamaClient
from .qwen_core_calibration_recovery import registered_services
from .runner import utc_now
from .workflow_context import ContextAdmission, ContextExhausted

MODULE = 'local_llm_benchmark.flint_suite'
BASE = ROOT/'results/agentic-studies/flint-suite-v0.1'
HISTORICAL = ROOT/'results/agentic-studies/comprehensive-comparison-v0.1/preparation-20261130'
SCHEMA = 'flint-prospective-suite-v1'
KINDS = [('parity',1),('mini_json',2),('pi',4),('mirror',4),('vibe',4)]


def suite_cells(rows, cases, registry):
    """Use exactly the historical reference's coverage, with fresh identities."""
    selected = sorted((r for r in rows if r['model']=='qwen3.8:27b-mlx'), key=lambda r:r['position_id'])
    keys = {(r['case_id'],r['system'],r['seed']) for r in selected}
    if len(selected)!=86 or len(keys)!=86 or {r['seed'] for r in selected}!={42,314159}:
        raise ValueError('Historical reference must have86 distinct positions and two seeds')
    catalog = {c['case_id']:c for c in cases}
    if len(catalog)!=25 or {r['case_id'] for r in selected}!=set(catalog):
        raise ValueError('All25 cases required')
    expected = {(c['case_id'],s,seed) for c in cases for s in c['systems'] for seed in (42,314159)}
    if keys!=expected:raise ValueError('Case/system coverage differs from catalog')
    cells=[]
    for r in selected:
        c=condition(runtime.PROFILE,num_ctx=runtime.CONTEXT,num_predict=runtime.CONTEXT-1,seed=r['seed'],registry_path=registry)
        cells.append({k:r[k] for k in ('repetition','seed','block','case_id','case_path','case_sha256','family','system','comparison_block')})
        cells[-1].update(cell_id=f'f{len(cells):03d}',model=runtime.MODEL,profile_id=runtime.PROFILE,
                        condition=c,condition_sha256=binding_sha256(c),whole_trial_seconds=3600,
                        maximum_model_requests=1 if r['system'].startswith('direct-') else 10000,
                        legacy_num_ctx=catalog[r['case_id']].get('num_ctx',8192))
    return cells


def prepare(directory, *, qualification=None):
    directory=directory.resolve()
    if directory.exists() or not directory.is_relative_to(BASE):raise ValueError('Fresh private directory required')
    client=LocalClient(15)
    metadata={'runtime':client.version(),'models':client.list_models(),'running':client.list_running_models(),
              'show':client.show_model(runtime.MODEL)}
    tag=next(m for m in metadata['models']['models'] if m['name']==runtime.MODEL)
    prior=ROOT/'results/agentic-studies/flint-context-v0.1/calibrated-unstarted-20261208T204439Z'
    previous=read(prior/'plan.json')
    verify_hashes(prior,read(prior/'execution-frozen.json')['artifacts_sha256'])
    for key in ('manifest','path'):
        expected=previous['tokenizer']['manifest_sha256' if key=='manifest' else 'sha256']
        if infra.sha(previous['tokenizer'][key])!=expected:raise ValueError('Tokenizer artifact changed')
    directory.mkdir(parents=True)
    once(directory/'profiles.json',read(runtime.REGISTRY))
    once(directory/'metadata-before.json',metadata)
    identities={h:fixtures.cli_identity(h) for h in ('pi','mirror','vibe')}
    registry=directory/'profiles.json'
    mode='suite' if qualification else 'qualification'
    if qualification:
        qualification=qualification.resolve()
        qplan=verify(qualification,infra.sha(qualification/'plan.json'))
        frozen=read(qualification/'executions/epoch-001/execution-frozen.json')
        verify_hashes(qualification,frozen['artifacts_sha256'])
        qrows=old.existing_cells(qualification)
        if (qplan['mode']!='qualification' or len(qrows)!=5
                or not all(c['decision']=='continue' and c['result'].get('qualified') for c in qrows.values())
                or read(qualification/'current-status.json')['status']!='complete'):
            raise ValueError('All five exact-profile qualifications must pass first')
        cases=read(HISTORICAL/'program-v1/catalog.json')['cases']
        rows=read(HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions']
        cells=suite_cells(rows,cases,registry)
        criteria,evaluation_sources=evaluation_index(ROOT,cases)
        evaluation={'schema_version':'flint-suite-evaluation-v1','cases':criteria,
                    'source_sha256':evaluation_sources,'minimums_and_rubrics':'Existing primary case criteria unchanged; no universal pooled score.',
                    'auth_evidence_amendment':'Historical checkout counterevidence amendment remains a separate diagnostic, not a substituted primary score.',
                    'semantic_review':'After generation: masked text review, separate source audit and readability; label model/harness/cell, censor infra failures, never invent a quality score.',
                    'historical_comparison':'Descriptive comparison only:262144 context and opt-in Mini thinking history differ from the historical131072 cohort. No same-condition model-causal claim.',
                    'known_development_material':True,'historical_scores_unchanged':True}
    else:
        cells=[]
        for kind,maximum in KINDS:
            c=condition(runtime.PROFILE,num_ctx=runtime.CONTEXT,num_predict=1 if kind=='parity' else runtime.CONTEXT-1,seed=42,registry_path=registry)
            cells.append({'cell_id':f'q{len(cells)+1:02d}','trial_id':f'q{len(cells)+1:02d}','kind':kind,
                          'model':runtime.MODEL,'system':kind,'condition':c,'maximum_model_requests':maximum,
                          'nonce':None if kind=='parity' else 'QUAL-'+secrets.token_hex(12)})
        evaluation={'schema_version':'flint-interface-acceptance-v1','acceptance':'Exact token parity, real Mini thinking replay, native CLI read/finish, unchanged nonce file, owned cleanup. Stop at first failed boundary.',
                    'quality_scores':False,'source_sha256':{}}
    for cell in cells:
        validate_deployment(cell['condition'],registry_path=registry,runtime=metadata['runtime'],tag=tag,show=metadata['show'])
    once(directory/'evaluation.json',evaluation)
    sources=set((ROOT/'local_llm_benchmark').glob('*.py'))
    sources.update((ROOT/'tests').glob('test_flint*.py'))
    sources.update([ROOT/'docs/flint-suite-v0.1.md',ROOT/'docs/comprehensive-evaluation-v0.1.md'])
    sources.update([runtime.REGISTRY,Path(previous['tokenizer']['manifest']),Path(previous['tokenizer']['path']),
                    fixtures.PROMPT, fixtures.mini.SCHEMA, prior/'execution-frozen.json',
                    directory/'profiles.json',directory/'metadata-before.json',directory/'evaluation.json'])
    sources.update(Path(previous['tokenizer']['runtime']).rglob('*.so'))
    sources.update(p for p in Path(previous['tokenizer']['runtime']).rglob('*.py') if '__pycache__' not in p.parts)
    if qualification:
        sources.update([qualification/'plan.json',qualification/'current-status.json',qualification/'executions/epoch-001/execution-frozen.json',
                        HISTORICAL/'program-v1/catalog.json',HISTORICAL/'study-v0.1/coverage-and-reuse.json'])
        # Bind every original fixture/input, including non-evaluation candidate material.
        prepared=read(HISTORICAL/'program-v1/preparation-frozen.json')
        verify_hashes(HISTORICAL/'program-v1',prepared['artifacts_sha256'])
        for path,digest in prepared['inputs_sha256'].items():
            if infra.sha(path)!=digest:raise ValueError('Original fixture changed: '+path)
            sources.add(Path(path))
        sources.update(Path(p) for p in evaluation['source_sha256'])
    plan={'schema_version':SCHEMA,'prepared_at':utc_now(),'mode':mode,'executor_module':MODULE,
          'cells':cells,'context_tokens_per_request':runtime.CONTEXT,'trial_seconds':3600,
          'automatic_retries':False,'aggregate_token_cap':None,'normal_request_cap':None,
          'emergency_controller_steps':20000,'mini_history_policy':stamp(),
          'python':sys.executable,'python_version':sys.version,'identities':identities,
          'tokenizer':previous['tokenizer'],'resource_gate':previous['resource_gate'],'metadata_monitor_policy':POLICY,
          'candidate_test_runtimes':read(HISTORICAL/'study-v0.1/plan.json')['candidate_test_runtimes'],
          'qualification_directory':str(qualification) if qualification else None,
          'owner_instruction':'dann lass mit flint mal tests laufen',
          'owner_scope':'Flint only. Existing25-case/43-system coverage, two repetitions:86 fresh attempts. Short interface preflight first. No additional reference or Ripple runs.',
          'profile_basis':'Explicit Thinking true matches observed pinned Ollama default; publisher sampling T1/top_p.95/top_k20. Context262144 follows completed capacity investigation and owner request.',
          'safety':'Fresh exclusive30s admission per position, memory pressure1 throughout, bounded60s status transport tolerance, owned unload, sleep-inclusive3600s deadline. Pause/stop reasons retained. Never retry a started position.',
          'maximum_active_safety_seconds':3600*len(cells),'evaluation_sha256':infra.sha(directory/'evaluation.json'),
          'source_sha256':{str(p.resolve()):infra.sha(p) for p in sorted(sources)}}
    once(directory/'plan.json',plan)
    digest=infra.sha(directory/'plan.json')
    once(directory/'authorization.json',{'schema_version':'flint-suite-owner-scope-v1','execution_authorized':True,
         'study_plan_sha256':digest,'evaluation_sha256':plan['evaluation_sha256'],
         'owner_instruction':plan['owner_instruction'],'scope':plan['owner_scope'],
         'basis':'User explicitly requested executing Flint tests; executable scope derived from the previously completed suite and stated before launch. No claim that owner reviewed this generated plan hash.'})
    return {'directory':str(directory),'plan_sha256':digest,'mode':mode,'positions':len(cells)}


def verify(directory,digest):
    if infra.sha(directory/'plan.json')!=digest:raise ValueError('Plan changed')
    p=read(directory/'plan.json')
    if (p['schema_version']!=SCHEMA or p['executor_module']!=MODULE or p['python_version']!=sys.version
            or p['context_tokens_per_request']!=runtime.CONTEXT or p['trial_seconds']!=3600
            or p['aggregate_token_cap'] is not None or p['automatic_retries'] is not False
            or p['mini_history_policy']!=stamp() or p['metadata_monitor_policy']!=POLICY):
        raise ValueError('Frozen runtime/policy changed')
    verify_hashes(Path('/'),p['source_sha256'])
    if infra.sha(directory/'evaluation.json')!=p['evaluation_sha256']:raise ValueError('Evaluation changed')
    if p['mode']=='qualification':
        if [(c['kind'],c['maximum_model_requests']) for c in p['cells']]!=KINDS:raise ValueError('Qualification scope changed')
    elif p['mode']=='suite':
        cases=read(HISTORICAL/'program-v1/catalog.json')['cases']
        expected=suite_cells(read(HISTORICAL/'study-v0.1/coverage-and-reuse.json')['positions'],cases,directory/'profiles.json')
        if p['cells']!=expected:raise ValueError('Suite coverage changed')
    else:raise ValueError('Unknown mode')
    for c in p['cells']:
        validate_condition(c['condition'],runtime.MODEL,registry_path=directory/'profiles.json')
        if c['condition']['limits']['num_ctx']!=runtime.CONTEXT:raise ValueError('Context changed')
    for name,value in p['candidate_test_runtimes'].items():
        if str(native_test_runtime(name))!=value:raise ValueError('Test runtime changed')
    return p


def authorization(directory,digest):
    a=read(directory/'authorization.json')
    if (a.get('schema_version')!='flint-suite-owner-scope-v1' or a.get('execution_authorized') is not True
            or a.get('study_plan_sha256')!=digest or a.get('evaluation_sha256')!=infra.sha(directory/'evaluation.json')
            or not a.get('owner_instruction')):raise ValueError('Execution scope not authorized')
    # External harnesses validate these existing field names.
    return a


def worker(directory,digest,cell_id):
    plan=verify(directory,digest);auth=authorization(directory,digest)
    cell=next(c for c in plan['cells'] if c['cell_id']==cell_id)
    output=directory/'cells'/cell_id
    deadline=float(os.environ['LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC'])
    binding=ProfileBinding(cell['condition'],registry_path=directory/'profiles.json')
    with runtime.context_binding():
        backend=runtime.SuiteBackend(output,deadline,binding.profile,plan['tokenizer'],cell['maximum_model_requests'])
        gateway_class=CoreProfileGateway if plan['mode']=='qualification' else DeadlineAwareGateway
        gateway=gateway_class(binding,directory=output/'wire',backend=backend,
                    admission=ContextAdmission(backend.render,backend.count,context_tokens=runtime.CONTEXT),deadline=deadline)
        result={k:cell[k] for k in ('cell_id','model','system')}
        result.update(status='started',case_id=cell.get('case_id'),think=True)
        token=_SYSTEM.set(cell['system'])
        try:
            if plan['mode']=='qualification':
                with gateway,runtime.qualification_tools():
                    if cell['kind']=='parity':
                        request=urllib.request.Request(gateway.origin+'/api/chat',json.dumps({'model':runtime.MODEL,
                            'messages':[{'role':'user','content':'Reply briefly: token parity probe.'}],'stream':False}).encode(),{'Content-Type':'application/json'})
                        with backend.opener.open(request,timeout=max(.001,deadline-time.monotonic())) as response:reply=json.load(response)
                        result.update(qualified=reply.get('done') is True and reply.get('eval_count')==1)
                    elif cell['kind']=='mini_json':
                        result.update(mini_probe(output,runtime.MODEL,cell['nonce'],gateway.origin))
                    else:
                        if fixtures.cli_identity(cell['kind'])!=plan['identities'][cell['kind']]:raise ValueError('CLI runtime changed')
                        result.update(infra.cli_probe(output,cell,binding,gateway,plan))
                if not result.get('qualified'):raise ValueError('Interface acceptance failed; no retry')
                result.update(status='complete')
            else:
                old.check_cli_identity(plan,cell)
                with gateway,runtime.lifecycle(binding,gateway),test_runtime_selection(),sandbox_metadata_probe():
                    if cell['system']=='direct-practical':
                        result.update(practical_lifecycle(ROOT,cell,output/'practical',OllamaClient(gateway.origin,3600)),status='complete')
                    else:
                        with coding_containment(output/'candidate-tests',cell['case_path']) if cell['family']=='coding' else nullcontext():
                            kernel=dispatch(cell,output,deadline=deadline,authorization=auth,
                                            gate=read(output/'resource-gate.json'),resource_gate=plan['resource_gate'],
                                            maximum_steps=plan['emergency_controller_steps'])
                            result.update(outcome(cell,kernel,output),status='complete')
            failed=[r for r in gateway.requests if r['status']!='complete']
            if failed:
                if all(r.get('error') in {'ContextExhausted','CellLimit'} for r in failed):raise CellLimit('context_or_emergency_limit')
                raise RuntimeError('Gateway request failed')
            if plan['mode']=='suite' and any(not r.get('generation_complete',False) for r in gateway.requests):
                result.update(status='task_limit',task_status='failed',deterministic_verified_success=False)
            if not gateway.requests:raise RuntimeError('No admitted model request')
        except (CellLimit,ContextExhausted) as exc:
            result.update(status='task_limit',task_status='failed',deterministic_verified_success=False,error={'type':type(exc).__name__,'message':str(exc)})
        except Exception as exc:
            result.update(status='infrastructure_failure',error={'type':type(exc).__name__,'message':str(exc)})
        finally:
            _SYSTEM.reset(token)
            result.update(model_requests=backend.generations,usage=[r.get('usage') for r in gateway.requests],
                          observed_thinking_characters=sum(r.get('observed_thinking_characters',0) for r in gateway.requests))
            once(output/'result.json',result)
    return 2 if result['status']=='infrastructure_failure' else 0


def stop_reason(*,error=None,watch=None,result=None,post=None,owner=False):
    if owner:return {'code':'owner_pause','explanation':'Vom Nutzer angeforderte Pause.'}
    if post is not None and not post.get('clean'):return {'code':'cleanup_failed','explanation':'Eigener Worker oder Modell konnte nicht sauber beendet werden.','evidence':post}
    observed=(watch or {}).get('monitor_error') or error or (result or {}).get('error')
    message=(observed or {}).get('message','')
    code=('memory_pressure' if 'memory_pressure' in message else
          'foreign_consumer' if any(s in message.lower() for s in ('consumer','foreign','blocking','blocked','service','loaded model')) else
          'status_unavailable' if 'status unavailable' in message else
          'safety_deadline' if 'deadline' in message else 'infrastructure_failure')
    return {'code':code,'explanation':message or 'Technische Ausführungsgrenze; Rohdaten prüfen.','evidence':observed}


def execute(directory,digest,*,resume=False):
    plan=verify(directory,digest);auth=authorization(directory,digest)
    if subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True):raise ValueError('Commit integration before live execution')
    with (directory/'controller.lock').open('a') as lock,owner_pause_signals() as pause:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prior=old.existing_cells(directory)
        if set(prior)-{c['cell_id'] for c in plan['cells']}:raise ValueError('Unplanned existing position')
        if prior and not resume:raise ValueError('Explicit unstarted-only continuation required')
        epochs=directory/'executions';epochs.mkdir(exist_ok=True)
        for epoch in epochs.iterdir():verify_hashes(directory,read(epoch/'execution-frozen.json')['artifacts_sha256'])
        selected=[c for c in plan['cells'] if c['cell_id'] not in prior]
        if not selected:raise ValueError('No unstarted positions')
        if resume and (directory/'pause-after-cell.json').exists():
            archive=directory/'pause-requests';archive.mkdir(exist_ok=True)
            (directory/'pause-after-cell.json').rename(archive/('consumed-'+secrets.token_hex(4)+'.json'))
        epoch=epochs/f'epoch-{len(list(epochs.iterdir()))+1:03d}';epoch.mkdir()
        progress={'status':'running','plan_sha256':digest,'cells':[]}
        once(epoch/'execution-started.json',{'at':utc_now(),'plan_sha256':digest,'authorization':auth,
             'unstarted_cells':[c['cell_id'] for c in selected],'controller_pid':os.getpid()})
        client=LocalClient(15);awake=None
        def snapshot(active=None):
            save(directory/'current-status.json',{'at':utc_now(),'status':progress['status'],'epoch':epoch.name,
                 'finished_attempts':len(prior)+len(progress['cells']),'remaining_attempts':len(selected)-len(progress['cells']),
                 'active':active,'stop_reason':progress.get('stop_reason')})
        try:
            awake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
            for cell in selected:
                if (directory/'pause-after-cell.json').exists():
                    progress.update(status='paused',stop_reason=stop_reason(owner=True));break
                verify(directory,digest);authorization(directory,digest)
                snapshot({'cell_id':cell['cell_id'],'case_id':cell.get('case_id'),'system':cell['system'],'stage':'resource_gate'})
                profile=cell['condition']['candidate']
                # Gate before creating an attempt folder: an admission stop cannot consume a position.
                gate=infra.run_resource_gate({'resource_gate':plan['resource_gate'],'runtime':{'version':profile['ollama_version']},
                       'deployment':{'name':runtime.MODEL,'digest':profile['model_digest']}},client=client,process_reader=infra.processes)
                memory=fixtures.host_memory()
                if memory['pressure_level']!=1:raise ValueError('memory_pressure_before_trial:'+json.dumps(memory))
                output=directory/'cells'/cell['cell_id'];output.mkdir(parents=True,exist_ok=False)
                once(output/'resource-gate.json',gate)
                wall_start,clock_start=time.time(),time.monotonic();monitor_status=StatusMonitor()
                def monitor():
                    elapsed=max(time.monotonic()-clock_start,time.time()-wall_start)
                    if elapsed>=3600:raise TimeoutError('sleep_inclusive_whole_trial_deadline')
                    if registered_services():raise ValueError('registered_foreign_consumer_service')
                    mem=fixtures.host_memory()
                    if mem['pressure_level']!=1:raise ValueError('memory_pressure_during_trial:'+json.dumps(mem))
                    value=monitor_status(client,runtime.MODEL,plan['resource_gate']['blocking_process_rules'])
                    with (output/'resource-monitor.jsonl').open('a') as stream:
                        stream.write(json.dumps({'at':utc_now(),'elapsed_seconds':elapsed,'memory':mem,'activity':value})+'\n')
                watch=None;launch_error=None
                snapshot({'cell_id':cell['cell_id'],'case_id':cell.get('case_id'),'system':cell['system'],'stage':'bounded_worker'})
                try:
                    with infra.tree_watchdog():
                        watch=infra.workflow_watchdog.run_bounded([plan['python'],'-B','-m',MODULE,'worker','--directory',str(directory),
                             '--plan-sha256',digest,'--cell',cell['cell_id']],output/'watchdog',seconds=3600,monitor=monitor)
                except (Exception,KeyboardInterrupt) as exc:launch_error={'type':type(exc).__name__,'message':str(exc)}
                finally:
                    post={'clean':False}
                    try:
                        cleanup=LocalClient(120);before=cleanup.list_running_models()
                        for model in before.get('models',[]):
                            if model['name']==runtime.MODEL and model['digest']==profile['model_digest']:cleanup.unload_model(runtime.MODEL)
                        after=cleanup.list_running_models()
                        post={'before':before,'after':after,'clean':after.get('models')==[]}
                    except Exception as exc:post['error']={'type':type(exc).__name__,'message':str(exc)}
                    once(output/'postflight.json',post)
                result=read(output/'result.json') if (output/'result.json').exists() else {'status':'interrupted','partial_usage_unknown':True}
                decision='stop_shared_failure' if launch_error else old.decide(result,watch or {},post)
                if plan['mode']=='qualification' and not result.get('qualified'):decision='stop_shared_failure'
                completion={'cell_id':cell['cell_id'],'decision':decision,'result':result,'watchdog':watch,
                            'postflight_clean':post['clean'],'launch_error':launch_error,'completed_at':utc_now()}
                if decision=='stop_shared_failure':
                    completion['stop_reason']=stop_reason(error=launch_error,watch=watch,result=result,post=post,owner=pause['requested'])
                once(output/'completion.json',completion)
                once(output/'cell-frozen.json',{'at':utc_now(),'plan_sha256':digest,
                     'artifacts_sha256':{str(p.relative_to(output)):infra.sha(p) for p in sorted(output.rglob('*')) if p.is_file()}})
                progress['cells'].append(completion);save(epoch/'progress.json',progress);snapshot()
                if decision=='stop_shared_failure':
                    progress.update(status='paused' if pause['requested'] else 'stopped',stop_reason=completion['stop_reason']);break
            else:progress['status']='complete' if plan['mode']=='qualification' else 'generation_complete_pending_semantic_review'
        except (Exception,KeyboardInterrupt) as exc:
            progress.update(status='paused' if pause['requested'] else 'stopped',
                            stop_reason=stop_reason(error={'type':type(exc).__name__,'message':str(exc),'evidence':getattr(exc,'evidence',None)},owner=pause['requested']))
        finally:
            if awake is not None:awake.terminate();awake.wait(timeout=5)
            preserve_unstarted_admissions(directory,set(prior))
            save(epoch/'progress.json',progress);snapshot()
            if progress.get('stop_reason'):once(epoch/'stop-reason.json',{'at':utc_now(),**progress['stop_reason']})
            paths=[p for folder in [epoch,*[directory/'cells'/c['cell_id'] for c in progress['cells']]] for p in folder.rglob('*') if p.is_file()]
            once(epoch/'execution-frozen.json',{'at':utc_now(),'plan_sha256':digest,
                 'artifacts_sha256':{str(p.relative_to(directory)):infra.sha(p) for p in sorted(paths)}})
        return progress


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','execute','worker','status'])
    parser.add_argument('--directory',required=True,type=Path)
    parser.add_argument('--qualification',type=Path)
    parser.add_argument('--plan-sha256');parser.add_argument('--cell');parser.add_argument('--resume-unstarted',action='store_true')
    a=parser.parse_args(argv);directory=a.directory.resolve()
    if a.command=='prepare':result=prepare(directory,qualification=a.qualification)
    elif a.command=='worker':return worker(directory,a.plan_sha256,a.cell)
    elif a.command=='status':result=read(directory/'current-status.json')
    else:result=execute(directory,a.plan_sha256,resume=a.resume_unstarted)
    print(json.dumps(result,indent=2));return 1 if result.get('status')=='stopped' else 0


if __name__=='__main__':raise SystemExit(main())
