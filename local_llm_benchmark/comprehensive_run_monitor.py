"""Large-controller composition with the explicitly qualified status policy."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path

from . import comprehensive_run as run
from . import comprehensive_qualification as q
from .comprehensive_qualification_paths import verify_accepted
from .comprehensive_qualification_monitor import StatusMonitor, POLICY
from .calibration_run import once
from .runner import utc_now

MODULE = "local_llm_benchmark.comprehensive_run_monitor"


@contextmanager
def configured():
    previous = run.MODULE, run.activity
    run.MODULE, run.activity = MODULE, StatusMonitor()
    try:
        yield
    finally:
        run.MODULE, run.activity = previous


def prepare(directory, program, qualification):
    previous = q.verify
    q.verify = verify_accepted
    try:
        result = run.prepare(directory, program, qualification)
    finally:
        q.verify = previous
    # Preserve the helper's unexecuted draft; the final review plan explicitly
    # binds the new policy and wrapper before any owner execution decision.
    plan = run.read(directory / "plan.json")
    (directory / "plan.json").rename(directory / "plan.pre-monitor-draft.json")
    plan.update(prepared_at=utc_now(), metadata_monitor_policy=POLICY,
                monitor_amendment="New status-only transport outage tolerance. OS/service/foreign-model blockers remain fatal; whole-trial limit unchanged. Historical117 raw attempts unchanged; none had this status-timeout signature. Timing epochs/policy strata disclosed.",
                executor_module=MODULE)
    for path in [Path(__file__).resolve(), directory / "plan.pre-monitor-draft.json"]:
        plan["source_sha256"][str(path)] = run.infra.sha(path)
    once(directory / "plan.json", plan)
    return {**result, "plan_sha256": run.infra.sha(directory / "plan.json"), "executor_module": MODULE,
            "metadata_monitor_policy": POLICY, "execution_authorized": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "execute", "worker"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--program", type=Path)
    parser.add_argument("--qualification", type=Path)
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--cell")
    parser.add_argument("--resume-unstarted", action="store_true")
    args = parser.parse_args(argv)
    directory = args.directory.resolve()
    if args.command == "prepare":
        result = prepare(directory, args.program, args.qualification)
    else:
        plan = run.verify(directory, args.plan_sha256)
        if plan.get("metadata_monitor_policy") != POLICY or plan.get("executor_module") != MODULE:
            raise ValueError("Wrong reviewed status-monitor policy")
        with configured():
            if args.command == "worker":
                return run.worker(directory, args.plan_sha256, args.cell, args.authorization)
            result = run.execute(directory, args.plan_sha256, args.authorization, resume=args.resume_unstarted)
    print(json.dumps(result, indent=2))
    return 1 if result.get("status") == "stopped" else 0


if __name__ == "__main__":
    raise SystemExit(main())
