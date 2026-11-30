"""Prospective, narrow handling of Mirror's native 600-second request limit.

Compose the frozen core controller without editing its source or old evidence.
Known local harness deadlines remain failed trials. Unknown transport faults,
identity/resource drift and cleanup failures keep the original global stop.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
import argparse
import json
from pathlib import Path
import sys

from . import core_comparison_run as base
from .calibration_run import once
from .core_comparison_cells import CellLimit
from .core_profile_gateway import CoreProfileGateway
from .runner import utc_now

MODULE = 'local_llm_benchmark.core_comparison_transport'
POLICY = 'mirror-rpc-600s-local-deadline-v1'
AMENDMENT = 'transport-amendment-v0.2.json'
_SYSTEM = ContextVar('transport_cell_system', default=None)
_legacy_verify = base.verify
_legacy_worker = base.worker


def classify(directory, system, requests):
    """Recognize only the observed, source-supported deadline signature.

Timing alone is insufficient: both journals, exact request bytes, successful
context admission and a still-incomplete valid native reasoning stream agree.
No mutation, retry, model generation or inferred partial token usage occurs.
"""
    failed = [r for r in requests if r.get('status') != 'complete']
    if system != 'mirror' or not failed:
        return None
    try:
        runs = list((directory/'kernel').glob('*/run.json'))
        if len(runs) != 1:
            return None
        kernel = runs[0].parent
        execution = base.infra.load(runs[0])['execution']
        if (execution.get('timed_out') or execution.get('launch_error')
                or execution.get('returncode') not in (0, 1)
                or not execution.get('process_cleanup', {}).get('passed')):
            return None
        provider = base.infra.load(kernel/'provider-wire/journal.json')
        if len(provider) != len(requests):
            return None
        if {r['sequence'] for r in failed} != {r['sequence'] for r in provider if r['status'] != 'complete'}:
            return None
        matches = []
        for outer in failed:
            sequence = outer['sequence']
            inner = next(r for r in provider if r['sequence'] == sequence)
            if (outer.get('error') != 'BrokenPipeError' or outer.get('path') != '/v1/chat/completions'
                    or inner.get('status') != 'transport_error' or inner.get('error') != 'BrokenPipeError'
                    or not outer.get('context_admission') or not outer.get('profile_audit')):
                return None
            elapsed = (datetime.fromisoformat(inner['finished_at'].replace('Z', '+00:00'))
                       - datetime.fromisoformat(inner['started_at'].replace('Z', '+00:00'))).total_seconds()
            if not 590 <= elapsed <= 630:
                return None
            stem = f'request-{sequence:04d}'
            if base.infra.sha(directory/'wire'/f'{stem}.json') != base.infra.sha(kernel/'provider-wire'/f'{stem}.json'):
                return None
            events = [json.loads(line) for line in (directory/'wire'/f'{stem}.upstream.ndjson').read_text().splitlines()]
            if (not events or any(e.get('error') or e.get('done') for e in events)
                    or not any(e.get('message', {}).get('thinking') for e in events)):
                return None
            matches.append({'sequence': sequence, 'elapsed_seconds': elapsed,
                            'native_event_count': len(events), 'partial_tokens': None})
        verification = base.infra.load(kernel/'verification.json')
        return {'policy': POLICY, 'failure_domain': 'cell_local_harness_deadline',
                'native_request_seconds': 600, 'matched_requests': matches,
                'strict_transport_success': False,
                'artifact_verifier_success': verification.get('verified_success'),
                'partial_token_usage': 'unknown', 'automatic_retry': False}
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        # Missing or contradictory evidence never relaxes the old stop policy.
        return None


class MirrorRequestDeadline(CellLimit):
    pass


class DeadlineAwareGateway(CoreProfileGateway):
    def __exit__(self, *exc):
        result = super().__exit__(*exc)
        if exc[0] is None:
            evidence = classify(self.directory.parent, _SYSTEM.get(), self.requests)
            if evidence is not None:
                once(self.directory.parent/'local-harness-deadline.json', evidence)
                raise MirrorRequestDeadline('Mirror native600s request deadline; strict transport failed; artifact checks preserved separately')
        return result


def verify(directory, digest):
    path = directory/AMENDMENT
    if base.infra.sha(path) != digest:
        raise ValueError('Transport amendment changed')
    amendment = base.infra.load(path)
    if (amendment['schema_version'] != 'core-transport-amendment-v2'
            or amendment['policy'] != POLICY or amendment['native_request_seconds'] != 600
            or amendment['unstarted_cells'] != [f'cell-{n:03d}' for n in range(56, 124)]):
        raise ValueError('Unexpected amendment policy or scope')
    plan = _legacy_verify(directory, amendment['original_plan_sha256'])
    for name, expected in amendment['source_sha256'].items():
        if base.infra.sha(name) != expected:
            raise ValueError('Amendment dependency changed: '+name)
    for cell, expected in amendment['prior_cell_freezes'].items():
        if base.infra.sha(directory/'cells'/cell/'cell-frozen.json') != expected:
            raise ValueError('Prior cell freeze changed')
    for epoch, expected in amendment['prior_epoch_freezes'].items():
        if base.infra.sha(directory/'executions'/epoch/'execution-frozen.json') != expected:
            raise ValueError('Prior epoch freeze changed')
    return plan


def worker(directory, digest, cell_id, authorization):
    amendment = base.infra.load(directory/AMENDMENT)
    if cell_id not in amendment['unstarted_cells']:
        raise ValueError('Never repeat a previously started cell')
    plan = verify(directory, digest)
    cell = next(c for c in plan['cells'] if c['cell_id'] == cell_id)
    token = _SYSTEM.set(cell['system'])
    try:
        return _legacy_worker(directory, digest, cell_id, authorization)
    finally:
        _SYSTEM.reset(token)


@contextmanager
def composed():
    original = base.MODULE, base.verify, base.worker, base.CoreProfileGateway
    base.MODULE, base.verify, base.worker, base.CoreProfileGateway = MODULE, verify, worker, DeadlineAwareGateway
    try:
        yield
    finally:
        base.MODULE, base.verify, base.worker, base.CoreProfileGateway = original


def prepare(directory, diagnosis):
    directory = directory.resolve()
    if not directory.is_relative_to(base.ROOT/'results/agentic-studies'):
        raise ValueError('Private existing study required')
    original_digest = base.infra.sha(directory/'plan.json')
    plan = _legacy_verify(directory, original_digest)
    records = base.existing_cells(directory)
    if set(records) != {f'cell-{n:03d}' for n in range(1, 56)}:
        raise ValueError('Amendment admits only the68 never-started cells')
    epochs = {}
    for epoch in (directory/'executions').iterdir():
        frozen = epoch/'execution-frozen.json'
        receipt = base.infra.load(frozen)
        if not all(base.infra.sha(directory/n) == h for n, h in receipt['artifacts_sha256'].items()):
            raise ValueError('Prior execution evidence changed')
        epochs[epoch.name] = base.infra.sha(frozen)
    if set(epochs) != {'epoch-001', 'epoch-002'}:
        raise ValueError('Unexpected prior executions')
    proof = base.infra.load(diagnosis)
    if proof['native_request_timeout_seconds'] != 600 or proof['native_agent_version'] != 'mirror-agent 0.1.8':
        raise ValueError('Native deadline evidence required')
    root = base.ROOT
    paths = [Path(__file__).resolve(), root/'tests/test_core_comparison_transport.py',
             root/'docs/core-transport-amendment-v0.2.md', diagnosis]
    sources = {str(p): base.infra.sha(p) for p in paths}
    for name, expected in proof['source_sha256'].items():
        if base.infra.sha(name) != expected:
            raise ValueError('Diagnostic source changed')
        sources[name] = expected
    selected = [c for c in plan['cells'] if c['cell_id'] not in records]
    amendment = {'schema_version': 'core-transport-amendment-v2', 'prepared_at': utc_now(),
                 'original_plan_sha256': original_digest, 'policy': POLICY,
                 'native_request_seconds': 600, 'native_harness_changed': False,
                 'unstarted_cells': [c['cell_id'] for c in selected],
                 'maximum_remaining_active_safety_seconds': len(selected)*3600,
                 'trial_seconds': 3600, 'context_tokens_per_request': 131072,
                 'aggregate_token_cap': None, 'model_profile_changes': None,
                 'automatic_retries': False, 'strict_transport_failures_preserved': True,
                 'prior_cell_freezes': {c: base.infra.sha(directory/'cells'/c/'cell-frozen.json') for c in sorted(records)},
                 'prior_epoch_freezes': epochs, 'source_sha256': sources,
                 'policy_description': 'Only matching Mirror600s client disconnects become failed task_limit trials. Both journals, byte-identical payloads, context admission, incomplete valid reasoning stream and native cleanup must agree. Unknown transport failures and all existing identity/resource/OS/cleanup failures still stop. Preserve artifact correctness separately from failed strict transport.',
                 'interpretation': 'This changes the prospective stop policy, not Mirror600s behavior. Label future cells with amendment ID. Original cells034 and055 remain unchanged; do not repeat or rescore them.',
                 'authorization_basis': 'Owner ja,mach das explicitly authorized diagnosis and continuation of68 remaining cells. Exact amendment bytes are an implementation receipt, not a claim of separate owner approval of a hash.'}
    once(directory/AMENDMENT, amendment)
    return {'amendment_path': str(directory/AMENDMENT), 'amendment_sha256': base.infra.sha(directory/AMENDMENT),
            'original_plan_sha256': original_digest, 'cells': len(selected),
            'first_cell': selected[0]['cell_id'], 'maximum_active_safety_hours_not_forecast': len(selected)}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'prepare-amendment':
        parser = argparse.ArgumentParser()
        parser.add_argument('command')
        parser.add_argument('--directory', required=True, type=Path)
        parser.add_argument('--diagnosis', required=True, type=Path)
        args = parser.parse_args()
        print(json.dumps(prepare(args.directory, args.diagnosis.resolve()), indent=2))
        return 0
    with composed():
        return base.main()


if __name__ == '__main__':
    raise SystemExit(main())
