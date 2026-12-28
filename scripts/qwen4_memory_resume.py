"""Resume a verified Qwen 4 study after three minutes of normal memory pressure.

Only isolated memory stops qualify automatically. An owner pause disarms supervision.
Use --directory DIR --plan-sha256 HASH --from-epoch epoch-NNN.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import time

from local_llm_benchmark import external_cli, qwen4_suite
from scripts import ripple_memory_resume


SETTLE_SECONDS = 3.0
POLL_SECONDS = 0.1


def recheck_remaining(result, group, record):
    """Observe the original survivor PIDs even after their parent has exited.

    Send no further signals. Conservatively treat a reused, still live PID as
    unresolved. Track any visible children and detached groups during the wait.
    """
    survivors = result.get('remaining_owned_processes')
    if result.get('passed') is not False or not survivors:
        return result
    if not all(type(pid) is int and pid > 0 for pid in survivors):
        raise ValueError('Invalid survivor PID evidence')
    tracked = {group, *survivors}
    started = time.monotonic()
    empty = 0
    record('initial', original=result, group=group)
    while True:
        snapshot = external_cli._process_snapshot()
        if os.getpid() not in snapshot:
            raise RuntimeError('Incomplete process snapshot during cleanup')
        while True:
            related = {pid for pid, row in snapshot.items()
                       if row['parent'] in tracked or row['group'] in tracked}
            if related <= tracked:
                break
            tracked.update(related)
        live = sorted(pid for pid in tracked if pid in snapshot and 'Z' not in snapshot[pid]['state'])
        elapsed = time.monotonic() - started
        empty = 0 if live else empty + 1
        record('sample', elapsed_seconds=elapsed, live=live, consecutive_empty=empty)
        if elapsed > SETTLE_SECONDS:
            return result
        if empty == 2:
            return dict(result, passed=True, remaining_owned_processes=[],
                        initially_remaining=sorted(survivors), recheck_seconds=elapsed,
                        consecutive_empty=empty)
        time.sleep(POLL_SECONDS)


@contextmanager
def cleanup_scope():
    """Apply the bounded check only to this supervisor's parent watchdog."""
    infra = qwen4_suite.controller.infra
    original = infra._terminate_tree

    def terminate(process):
        result = original(process)
        if result.get('passed') is True:
            return result
        # Use the controller's own launch arguments, never a worker PID file.
        args = process.args
        study = Path(args[args.index('--directory') + 1]).resolve()
        cell = args[args.index('--cell') + 1]
        if study.parent != qwen4_suite.BASE or not (cell.startswith('q') and cell[1:].isdigit()):
            raise ValueError('Unexpected Qwen worker location')
        path = study / 'cells' / cell / 'watchdog' / 'cleanup-recheck.jsonl'

        def record(event, **details):
            with path.open('a') as log:
                log.write(json.dumps(dict(at=qwen4_suite.utc_now(), event=event, **details)) + '\n')

        try:
            checked = recheck_remaining(result, process.pid, record)
        except Exception as exc:
            record('error', error=type(exc).__name__, detail=str(exc))
            raise
        record('finished', passed=checked['passed'])
        return checked

    try:
        infra._terminate_tree = terminate
        yield
    finally:
        infra._terminate_tree = original


def reviewed_cleanup(expected_hash):
    """A manual restart after review of one sealed, ambiguous cleanup.

    Do not amend the original result or classify it as an automatic memory stop.
    """
    def check(directory, frozen, reason, cells):
        failure = dict(type='RuntimeError', message='Owned worker descendants remain')
        if (qwen4_suite.sha(frozen) != expected_hash or not cells
                or reason.get('code') != 'infrastructure_failure'
                or reason.get('evidence') != failure or reason.get('explanation') != failure['message']):
            return False
        last = cells[-1]
        if (last.get('launch_error') != failure or last.get('watchdog') is not None
                or last.get('stop_reason') != reason or last['decision'] != 'stop_shared_failure'
                or last['result']['status'] != 'interrupted' or last['postflight_clean'] is not True):
            return False
        cell = directory / 'cells' / last['cell_id']
        files = qwen4_suite.read(frozen)['artifacts_sha256']
        if any(str((cell / path).relative_to(directory)) not in files
               for path in ('watchdog/watchdog.json', 'postflight.json')):
            return False
        watch = qwen4_suite.read(cell / 'watchdog/watchdog.json')
        post = qwen4_suite.read(cell / 'postflight.json')
        error = watch.get('monitor_error') or {}
        if (watch.get('cleanup_finished') is not True or watch.get('timed_out') is not False
                or watch.get('final_cleanup_error') or watch.get('deadline_cleanup_error')
                or not watch.get('cleanup') or watch['cleanup'][-1]['reason'] != 'final'
                or not all(c['result']['passed'] is True and c['result']['remaining_owned_processes'] == []
                           for c in watch['cleanup'])
                or error.get('type') != 'ValueError'
                or not error.get('message', '').startswith('memory_pressure_during_trial:')
                or json.loads(error['message'].split(':', 1)[1])['pressure_level'] not in (2, 4)
                or post['clean'] is not True or post['after']['models'] != []):
            return False
        group = watch['owned_process_group']
        table = external_cli._process_snapshot()
        if os.getpid() not in table or any(pid == group or row['group'] == group
                                           for pid, row in table.items()):
            return False
        # A detached Vibe process may no longer be in the original group.
        markers = (str(cell), str(qwen4_suite.ROOT / 'integrations/vibe'), '/bin/vibe ')
        return not any(marker in process['command'] for process in qwen4_suite.technical.processes()
                       for marker in markers)

    return check


def main():
    with cleanup_scope():
        return ripple_memory_resume.main(suite=qwen4_suite, description=__doc__,
                                         review_factory=reviewed_cleanup)


if __name__ == '__main__':
    raise SystemExit(main())
