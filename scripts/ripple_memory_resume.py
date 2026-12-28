"""Opt in to continuing one stopped Ripple plan after stable normal memory.

Run with python3 -B -m scripts.ripple_memory_resume --directory DIR
--plan-sha256 HASH --from-epoch epoch-NNN. The process owns the wait and
the original controller in turn. A pause disarms it even between epochs.

Ripple remains the default. The Qwen 4 entry point supplies its own suite
throughout, including validation, resource checks and worker dispatch.
"""
import argparse
from contextlib import contextmanager, nullcontext
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from local_llm_benchmark import ripple_suite as suite


DEFAULT_SUITE = suite
NORMAL_SECONDS = 180
POLL_SECONDS = 5


class OwnerPause(Exception):
    pass


@contextmanager
def exclusive(path):
    with path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def memory_stop(reason, cells):
    """The controller's broad reason code alone is insufficient for a restart."""
    if not reason or reason.get('code') != 'memory_pressure':
        return False
    error = reason.get('evidence') or {}
    stage, _, raw = error.get('message', '').partition(':')
    if (error.get('type') != 'ValueError' or error.get('message') != reason.get('explanation')
            or stage not in ('memory_pressure_before_trial', 'memory_pressure_during_trial')
            or json.loads(raw)['pressure_level'] not in (2, 4)):
        return False
    if stage == 'memory_pressure_before_trial':
        return not cells or cells[-1]['decision'] != 'stop_shared_failure'
    if not cells:
        return False
    last = cells[-1]
    watch = last.get('watchdog') or {}
    return (last['decision'] == 'stop_shared_failure' and last['stop_reason'] == reason
            and last['result']['status'] in {'interrupted', 'complete', 'task_limit'}
            and last['postflight_clean'] is True and last['launch_error'] is None
            and watch.get('monitor_error') == error and watch.get('cleanup_finished') is True
            and watch.get('timed_out') is False and not watch.get('deadline_cleanup_error')
            and not watch.get('final_cleanup_error')
            and all(item['result']['passed'] is True for item in watch.get('cleanup', [])))


def inspect_stop(directory, digest, epoch, *, suite=DEFAULT_SUITE, initial_review=None):
    """Cross-check the live pointer with frozen evidence and the exact plan prefix."""
    with exclusive(directory / 'controller.lock'):
        plan = suite.verify(directory, digest)
        auth = suite.authorization(directory, digest)
        if suite.sha(directory.parent / 'owner-measured-profile-001.json') != auth['owner_receipt_sha256']:
            raise ValueError('Owner receipt changed')
        status = suite.read(directory / 'current-status.json')
        epochs = directory / 'executions'
        latest = epochs / f'epoch-{len(list(epochs.iterdir())):03d}'
        if (latest.name != epoch or status['epoch'] != epoch or status['status'] != 'stopped'
                or status['active'] is not None or status['remaining_attempts'] <= 0):
            raise ValueError('Expected the specified stopped epoch with unstarted positions')
        frozen = latest / 'execution-frozen.json'
        record = suite.read(frozen)
        suite.verify_hashes(directory, record['artifacts_sha256'])
        started = suite.read(latest / 'execution-started.json')
        progress = suite.read(latest / 'progress.json')
        reason = suite.read(latest / 'stop-reason.json')
        reason.pop('at')
        if (any(item['plan_sha256'] != digest for item in (record, started, progress))
                or started['authorization'] != auth
                or progress['status'] != 'stopped' or reason != progress['stop_reason']
                or reason != status['stop_reason']):
            raise ValueError('Inconsistent plan, authorization or stop evidence')
        manual = not memory_stop(reason, progress['cells'])
        if manual and (initial_review is None or not initial_review(
                directory, frozen, reason, progress['cells'])):
            raise ValueError('No verified isolated memory stop')
        prior = suite.core.existing_cells(directory)
        ids = [cell['cell_id'] for cell in plan['cells']]
        count = len(prior)
        offset = count - len(progress['cells'])
        if (offset < 0 or started['unstarted_cells'] != ids[offset:]
                or [row['cell_id'] for row in progress['cells']] != ids[offset:count]
                or set(prior) != set(ids[:count]) or count != status['finished_attempts']
                or len(ids) - count != status['remaining_attempts']
                or any(prior[row['cell_id']] != row for row in progress['cells'])):
            raise ValueError('Inconsistent started positions')
        return dict(previous_epoch=epoch, previous_epoch_sha256=suite.sha(frozen),
                    next_unstarted_cell=ids[count], finished_attempts=count,
                    remaining_attempts=len(ids) - count, stop_reason=reason,
                    start_basis='operator_review' if manual else 'isolated_memory_stop')


def preflight(*, suite=DEFAULT_SUITE):
    client = suite.LocalClient(15)
    if client.version() != suite.RUNTIME:
        raise ValueError('Ollama version changed')
    models = [item['name'] for item in client.list_running_models()['models']]
    services = [item['command'] for item in suite.technical.registered_services()]
    if models or services:
        raise ValueError(f'Foreign consumer or loaded model before continuation: {services}, {models}')


def wait_for_normal(check, log, *, suite=DEFAULT_SUITE):
    """Count sampled time only. Sleep or a missed interval invalidates the window."""
    start = previous = None
    while True:
        check()
        memory = suite.technical.host_memory()
        level = memory['pressure_level']
        if level not in (1, 2, 4):
            raise ValueError(f'Unknown memory pressure level {level}')
        now = time.monotonic(), time.time()
        gap = previous and any(not 0 <= t - p <= 2 * POLL_SECONDS for t, p in zip(now, previous))
        if level != 1 or gap:
            start = None
        if level == 1 and start is None:
            start = now[0]
        previous = now
        elapsed = now[0] - start if start is not None else 0
        log('sample', memory=memory, normal_seconds=int(elapsed), gap=bool(gap))
        if elapsed >= NORMAL_SECONDS:
            preflight(suite=suite)
            check()
            return
        time.sleep(POLL_SECONDS)


def execute_epoch(directory, digest, check, pause, *, suite=DEFAULT_SUITE):
    # A manual --resume-unstarted archives an existing pause. Detect even a
    # request archived in the startup race, and check again after admission.
    # During a worker the original controller still pauses at the cell boundary.
    controller = suite.controller
    with suite.configured():
        signals = controller.owner_pause_signals
        gate = controller.infra.run_resource_gate

        def guarded_gate(*args, **kwargs):
            try:
                check()
                result = gate(*args, **kwargs)
                check()
                return result
            except OwnerPause:
                pause['requested'] = True
                raise

        try:
            controller.owner_pause_signals = lambda: nullcontext(pause)
            controller.infra.run_resource_gate = guarded_gate
            check()
            return controller.execute(directory, digest, resume=True)
        finally:
            controller.infra.run_resource_gate = gate
            controller.owner_pause_signals = signals


def supervise(directory, digest, epoch, log, *, suite=DEFAULT_SUITE, initial_review=None):
    archive = directory / 'pause-requests'
    consumed = set(archive.glob('consumed-*.json'))
    with suite.controller.owner_pause_signals() as pause:
        def check():
            if (pause['requested'] or (directory / 'pause-after-cell.json').exists()
                    or set(archive.glob('consumed-*.json')) != consumed):
                raise OwnerPause

        while True:
            check()
            resume = inspect_stop(directory, digest, epoch, suite=suite, initial_review=initial_review)
            log('waiting_for_normal_memory', **resume)
            wait_for_normal(check, log, suite=suite)
            if inspect_stop(directory, digest, epoch, suite=suite, initial_review=initial_review) != resume:
                raise ValueError('Study changed during memory wait')
            # A reviewed start can never admit a subsequent infrastructure error.
            initial_review = None
            check()
            log('resuming', **resume)
            result = execute_epoch(directory, digest, check, pause, suite=suite)
            epoch = f'epoch-{int(epoch.removeprefix("epoch-")) + 1:03d}'
            log('epoch_finished', epoch=epoch, status=result['status'], stop_reason=result.get('stop_reason'))
            check()
            if (result['status'] != 'stopped' or not memory_stop(result.get('stop_reason'), result['cells'])
                    or not suite.read(directory / 'current-status.json')['remaining_attempts']):
                return result['status']


def main(*, suite=DEFAULT_SUITE, description=__doc__, review_factory=None):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument('--directory', type=Path, required=True)
    cli.add_argument('--plan-sha256', required=True)
    cli.add_argument('--from-epoch', required=True)
    if review_factory is not None:
        cli.add_argument('--reviewed-epoch-sha256',
                         help='Manually reviewed initial stop only. Never applied to later stops.')
    args = cli.parse_args()
    initial_review = (review_factory(args.reviewed_epoch_sha256)
                      if getattr(args, 'reviewed_epoch_sha256', None) else None)
    directory = args.directory.resolve()
    digest = args.plan_sha256
    if directory.parent != suite.BASE:
        cli.error(f'Private {suite.ALIAS} study required')
    pointer = suite.BASE / 'current-study.json'
    events = directory / 'memory-resume.jsonl'
    with exclusive(directory / 'memory-resume.lock'):
        prior = suite.read(pointer)
        if (prior['directory'] != str(directory) or prior['plan_sha256'] != digest
                or prior['authorization_sha256'] != suite.sha(directory / 'authorization.json')):
            raise ValueError(f'Plan or authorization differs from current {suite.ALIAS} study')
        pid = os.getpid()
        identity = subprocess.check_output(
            ['/bin/ps', '-p', str(pid), '-o', 'pid=,ppid=,pgid=,lstart=,command='], text=True).strip()

        def log(event, **details):
            row = dict(at=suite.utc_now(), event=event, pid=pid, plan_sha256=digest, **details)
            with events.open('a') as stream:
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')
            if event in ('waiting_for_normal_memory', 'resuming', 'disarmed'):
                current = suite.read(pointer)
                if current != prior and current.get('pid') != pid:
                    raise ValueError('Another controller has taken over the study')
                armed = event != 'disarmed'
                phase = details.get('status', 'running' if event == 'resuming' else event)
                suite.technical.save(pointer, dict(
                    prior, at=row['at'], pid=pid if armed else None, identity=identity, argv=sys.orig_argv,
                    phase=phase, active=dict(pid=pid, directory=str(directory)) if armed else None,
                    automatic_memory_resume=armed, normal_seconds_required=NORMAL_SECONDS,
                    latest_resume_record=str(events), last_event=row))

        try:
            status = supervise(directory, digest, args.from_epoch, log, suite=suite,
                               initial_review=initial_review)
        except (KeyboardInterrupt, OwnerPause):
            log('disarmed', status='paused', reason='owner_pause')
            return 0
        except Exception as exc:
            if suite.read(pointer).get('pid') == pid:
                log('disarmed', status='stopped', reason=type(exc).__name__, detail=str(exc))
            raise
        log('disarmed', status=status)
        return int(status == 'stopped')


if __name__ == '__main__':
    sys.exit(main())
