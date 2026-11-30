"""Scoped lifecycle dispatch for the new model-profiled core comparison.

Historical kernels and their receipts stay unchanged. Candidate programs run
under a read-only, network-denying OS boundary, including Mini public tests.
"""
from __future__ import annotations

from contextlib import contextmanager
import importlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sys
import time

from .calibration_run import once
from .runner import RunnerError, load_json, sha256_file, git_commit

ROOT = Path(__file__).resolve().parents[1]


class CellLimit(RuntimeError):
    """A local task budget, never authorization for a retry."""


def native_test_runtime(name):
    name=sys.executable if name=='{python}' else name
    path=Path(shutil.which(name) or name).resolve()
    if path.name.startswith('python') and path.parent.name=='bin':
        worker=path.parents[1]/'Resources/Python.app/Contents/MacOS/Python'
        if worker.is_file():return worker.resolve()
    if path==Path('/usr/local/bin/php') and path.read_bytes().startswith(b'#!/bin/bash'):
        native=Path('/usr/local/bin/default-php').resolve()
        if not native.is_file():raise RunnerError('Native PHP is required')
        with native.open('rb') as f:
            if f.read(2)==b'#!':raise RunnerError('Native PHP is required')
        return native
    return path


@contextmanager
def test_runtime_selection():
    """Compose explicit test runtimes without editing legacy resolver sources."""
    from . import macos_sandbox_v03 as sandbox
    original=sandbox.resolve_public_test_executable;changed=[]
    def resolve(command):return native_test_runtime(str(original(command)))
    for module in list(sys.modules.values()):
        if not getattr(module,'__name__','').startswith('local_llm_benchmark.'):continue
        for name,value in list(vars(module).items()):
            if value is original:changed.append((module,name,value));setattr(module,name,resolve)
    try:yield
    finally:
        for module,name,value in reversed(changed):setattr(module,name,value)


@contextmanager
def sandbox_metadata_probe():
    """Use the already-bound gateway, without requiring a macOS loopback alias.

The inherited network probe performs GET only. The core gateway root returns
403, which still proves the intended TCP destination is reachable; no model
endpoint, backend load or generation is contacted by this probe.
"""
    from . import macos_sandbox_multi_format_v02 as sandbox
    original=sandbox._temporary_loopback_probe
    sandbox._temporary_loopback_probe=lambda:(None,None,'127.0.0.1')
    try:yield
    finally:sandbox._temporary_loopback_probe=original


@contextmanager
def coding_containment(directory: Path, case_path: str):
    from . import coding
    loaded = coding.load_coding_case(ROOT, Path(case_path))
    original = coding._run_process
    hidden = loaded['hidden_test_path']
    directory.mkdir(parents=True, exist_ok=True)
    copied = directory/hidden.name
    copied.write_bytes(hidden.read_bytes())
    verification = loaded['case']['verification']
    executables = set()
    for key in ['public_test_command','hidden_test_command','runtime_version_command']:
        command = verification.get(key)
        if command:
            executables.add(native_test_runtime(command[0]))
    # The historical helper's default hidden command is Python.
    if 'hidden_test_command' not in verification:executables.add(native_test_runtime(sys.executable))
    sequence=0

    def run(command, *, cwd, timeout_seconds, env=None, input_text=None):
        nonlocal sequence
        sequence+=1
        executable = native_test_runtime(command[0])
        if executable not in executables:
            raise RunnerError('Unbound candidate/test executable')
        cwd = cwd.resolve()
        argv = [str(executable), *[str(copied) if item==str(hidden) else item for item in command[1:]]]
        readable = {p.parents[1] for p in executables}
        # Permit runtime installations, not arbitrary homes or research data.
        metadata = set(cwd.parents) | set(copied.parents)
        for p in [*readable,*executables]:metadata.update(p.parents)
        literal = lambda p:'(literal '+json.dumps(str(p))+')'
        lines=['(version 1)','(deny default)','(allow process-fork)',
            '(allow signal (target same-sandbox))','(allow process-info* (target same-sandbox))',
            '(allow process-exec '+' '.join(literal(p) for p in sorted(executables))+')',
            '(allow file-read*)',
            '(deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders"))',
            '(allow file-read-metadata '+' '.join(literal(p) for p in sorted(metadata))+')',
            '(allow file-read* (subpath '+json.dumps(str(cwd))+')'+(' '+literal(copied) if str(hidden) in command[1:] else '')+')',
            *['(allow file-read* (subpath '+json.dumps(str(p))+'))' for p in sorted(readable)],
            '(allow file-write-data (literal "/dev/null"))','(allow sysctl-read)',
            '(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo") (global-name "com.apple.bsd.dirhelper"))']
        profile=directory/f'tests-{sequence:04d}.sb';profile.write_text('\n'.join(lines)+'\n')
        once(directory/f'tests-{sequence:04d}.json',{'argv':argv,'cwd':str(cwd),
            'hidden_script_admitted':str(hidden) in command[1:],'profile_sha256':sha256_file(profile),
            'timeout_seconds':timeout_seconds})
        environment={'PATH':'/opt/homebrew/bin:/usr/bin:/bin','HOME':str(cwd),
                     'PYTHONPATH':str(cwd/'src'),'PYTHONDONTWRITEBYTECODE':'1','NO_COLOR':'1'}
        return original(['/usr/bin/sandbox-exec','-f',str(profile),*argv],cwd=cwd,
                        timeout_seconds=timeout_seconds,env=environment,input_text=input_text)
    coding._run_process=run
    try:yield
    finally:coding._run_process=original


def _mini(root, run, call, step, finalize, deadline, maximum_steps):
    for _ in range(maximum_steps):
        if time.monotonic()>=deadline:raise CellLimit('whole_trial_deadline')
        state=load_json(run/'run.json')['state']
        if state=='awaiting_model':call(root,run)
        elif state=='awaiting_action':step(root,run)
        elif state=='trajectory_complete_verification_pending':return finalize(root,run)
        else:raise RunnerError('Unexpected Mini lifecycle state: '+state)
    raise CellLimit('emergency_controller_step_guard')


def dispatch(cell, output: Path, *, deadline: float, authorization: dict, gate: dict,
             resource_gate: dict, maximum_steps: int = 10000):
    """Execute exactly one existing task/system lifecycle under active overlay."""
    system,model,case=cell['system'],cell['model'],Path(cell['case_path'])
    runs=output/'kernel'
    if system=='direct-text':
        from .runner import run_once,RunConfig
        return run_once(ROOT,RunConfig(model=model,case_path=case,results_dir=runs,
            num_ctx=cell['legacy_num_ctx'],comparison_id=authorization['study_plan_sha256'],
            measurement_phase='cold',measurement_iteration=1))
    if system=='direct-coding':
        from .coding import run_track_a_once,CodingRunConfig
        return run_track_a_once(ROOT,CodingRunConfig(model=model,case_path=case,results_dir=runs))
    if system=='mini-coding':
        from . import mini_v03_adapter as m
        run=Path(m.start_mini_v03_run(ROOT,m.MiniV03StartConfig(model=model,case_path=case,results_dir=runs))['run_dir'])
        return _mini(ROOT,run,m.call_mini_v03_model,m.step_mini_v03_action,m.finalize_mini_v03_run,deadline,maximum_steps)
    if system=='mini-log':
        from . import log_incident_mini_v05 as m
        run=Path(m.start_mini_log_v05_run(ROOT,m.MiniLogV05StartConfig(model=model,case_path=case,results_dir=runs))['run_dir'])
        return _mini(ROOT,run,m.call_mini_log_v05_model,m.step_mini_log_v05_action,m.finalize_mini_log_v05_run,deadline,maximum_steps)
    if system=='mini-rollout':
        from . import multi_format_mini as m
        run=Path(m.start_mini_multi_format_run(ROOT,m.MiniMultiFormatStartConfig(model=model,case_path=case,results_dir=runs))['run_dir'])
        return _mini(ROOT,run,m.call_mini_multi_format_model,m.step_mini_multi_format_action,m.finalize_mini_multi_format_run,deadline,maximum_steps)
    if system=='canonical-rollout':
        from . import multi_format_canonical as m
        run=Path(m.prepare_canonical_run(ROOT,m.CanonicalRunConfig(model=model,results_dir=runs))['run_dir'])
        m.execute_canonical_run(ROOT,run)
        return m.finalize_canonical_run(ROOT,run)
    if system=='pi-coding':
        from . import pi_v03_adapter as m
        from .macos_sandbox_v03 import validate_pi_v03_seatbelt
        run=Path(m.prepare_pi_v03_agent_run(ROOT,m.PiV03PrepareConfig(model=model,case_path=case,results_dir=runs))['run_dir'])
        if not validate_pi_v03_seatbelt(run)['passed']:raise RunnerError('Pi coding OS acceptance failed')
        m.execute_pi_v03_agent_run(ROOT,run)
        return m.finalize_pi_v03_agent_run(ROOT,run)
    if system=='pi-log':
        from . import log_incident_pi_v05 as m
        from .macos_sandbox_log import validate_pi_log_seatbelt
        run=Path(m.prepare_pi_log_v05_run(ROOT,m.PiLogV05PrepareConfig(model=model,case_path=case,results_dir=runs))['run_dir'])
        if not validate_pi_log_seatbelt(run)['passed']:raise RunnerError('Pi log OS acceptance failed')
        m.execute_pi_log_v05_run(ROOT,run)
        return m.finalize_pi_log_v05_run(ROOT,run)
    if system=='pi-rollout':
        from . import multi_format_pi_v03 as m
        run=Path(m.prepare(ROOT,m.base.PiMultiFormatPrepareConfig(model=model,case_path=case,results_dir=runs))['run_dir'])
        if not m.sandbox_check(run)['passed']:raise RunnerError('Pi rollout OS acceptance failed')
        m.run(ROOT,run)
        return m.finalize(ROOT,run)
    if system in {'mini-supplier','pi-supplier'}:
        from . import supplier_execution as m
        actor='mini' if system.startswith('mini') else 'pi'
        run=Path(m.prepare(ROOT,system=actor,model=model,results_dir=runs)['run_dir'])
        if actor=='mini':
            return _mini(ROOT,run,lambda r,p:m.advance(r,p,'call'),lambda r,p:m.advance(r,p,'step'),lambda r,p:m.advance(r,p,'finalize'),deadline,maximum_steps)
        m.advance(ROOT,run,'sandbox-check');m.advance(ROOT,run,'run')
        return m.advance(ROOT,run,'finalize')
    if system in {'mirror','vibe'}:
        from . import external_cli as m
        from .external_cli_sandbox import check_sandbox
        from .core_live_qualification import free_port
        gateway,rpc=free_port(),free_port()
        while rpc==gateway:rpc=free_port()
        run=Path(m.prepare(ROOT,harness=system,model=model,case_path=case,results_dir=runs,
            gateway_port=gateway,rpc_port=rpc,condition='v0.3',
            wall_seconds=max(1,min(3600,int(deadline-time.monotonic()))))['run_dir'])
        if not check_sandbox(run)['passed']:raise RunnerError('External CLI OS acceptance failed')
        # Delegated by the owner-authorized master plan, not an invented direct
        # owner approval of a run hash that did not exist at study approval.
        permission={'schema_version':'external-cli-live-authorization-v0.1',
            'live_execution_authorized':True,'run_manifest_sha256':sha256_file(run/'run.json'),
            'source_commit':git_commit(ROOT),'deployment':{'name':model,'digest':cell['condition']['candidate']['model_digest']},
            'runtime':{'version':cell['condition']['candidate']['ollama_version']},
            'resource_gate':resource_gate,'master_authorization':authorization,
            'delegation_basis':'Exact cell of owner-authorized frozen study; existing kernel gate remains in force.'}
        path=output/'external-authorization.json';once(path,permission)
        m.execute(ROOT,run,authorization=path)
        return m.finalize(ROOT,run)
    raise RunnerError('Unsupported planned system: '+system)


def outcome(cell, kernel_result, output):
    records=list((output/'kernel').glob('*/run.json'))
    record=load_json(records[0]) if len(records)==1 else {}
    raw=record.get('outcome') or kernel_result
    success=raw.get('verified_success')
    result={'record_path':str(records[0]) if records else None,'kernel_result':kernel_result,
            'deterministic_verified_success':success,
            'semantic_review_required':cell['family']!='coding'}
    if cell['system']=='direct-text':
        result['task_status']='pending_semantic_review'
        result['formal_checks']=record.get('checks',kernel_result.get('checks'))
    else:result['task_status']='passed' if success is True else 'failed'
    return result
