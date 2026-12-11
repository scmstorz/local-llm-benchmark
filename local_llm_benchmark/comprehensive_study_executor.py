"""Reviewed executor composition: bounded monitor and safe owner pause at admission.

Historical controllers are untouched. A gate-only interruption is preserved
outside the model-attempt ledger, allowing later admission of that unstarted
position. Any worker/kernel/wire evidence prevents this cleanup path.
"""
import argparse
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import secrets
import signal

from . import comprehensive_run as run
from . import comprehensive_run_monitor as monitored
from .calibration_run import LocalClient, once
from .runner import sha256_file, utc_now

MODULE = "local_llm_benchmark.comprehensive_study_executor"


class OwnerPauseDuringAdmission(RuntimeError):
    pass


@contextmanager
def configured():
    with monitored.configured():
        original_module, original_gate = run.MODULE, run.infra.run_resource_gate
        def gate(*args, **kwargs):
            try:
                return original_gate(*args, **kwargs)
            except KeyboardInterrupt as exc:
                # The existing controller removes its still-empty cell directory
                # on Exception; make an owner interruption take that safe branch.
                raise OwnerPauseDuringAdmission("Owner requested pause before a model attempt was admitted") from exc
        run.MODULE, run.infra.run_resource_gate = MODULE, gate
        try:
            yield
        finally:
            run.MODULE, run.infra.run_resource_gate = original_module, original_gate


@contextmanager
def owner_pause_signals():
    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGINT, signal.SIGTERM)}
    state = {"requested": False}
    def pause(signum, frame):
        if not state["requested"]:
            state["requested"] = True
            raise KeyboardInterrupt("Owner requested safe pause")
        # A second signal must not interrupt the cleanup triggered by the first.
    for sig in previous:
        signal.signal(sig, pause)
    try:
        yield state
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def preserve_unstarted_admissions(directory, existing_before):
    cells = directory / "cells"
    if not cells.exists():
        return []
    preserved = []
    # Only folders first created by this invocation can be handled here.
    for cell in sorted(cells.iterdir()):
        if not cell.is_dir() or cell.name in existing_before or (cell / "cell-frozen.json").exists():
            continue
        entries = list(cell.iterdir())
        if any(not p.is_file() or p.name != "resource-gate.json" for p in entries):
            continue
        relative = cell.relative_to(directory).as_posix() + "/"
        for path in (directory / "executions").glob("epoch-*/execution-frozen.json"):
            if any(name.startswith(relative) for name in run.read(path)["artifacts_sha256"]):
                raise ValueError("Admission evidence is already frozen; never relocate it")
        archive = directory / "unstarted-admissions" / (cell.name + "-" + secrets.token_hex(4))
        archive.parent.mkdir(parents=True, exist_ok=True)
        cell.rename(archive)
        receipt = {"at": utc_now(), "original_path": relative.rstrip("/"), "position": cell.name,
                   "model_attempt_started": False, "worker_started": False,
                   "basis": "No watchdog directory or worker/kernel/wire evidence; only empty admission folder or resource-gate.json. Worker launch always creates watchdog directory first.",
                   "original_artifacts_sha256": {p.name: sha256_file(p) for p in archive.iterdir() if p.is_file()}}
        once(archive / "admission-only.json", receipt)
        preserved.append(receipt)
    return preserved


def pause_postflight(directory, plan, existing_before):
    # A worker launch creates its watchdog directory before Popen. No such
    # directory means no owned worker/model may be assumed during admission.
    new = [c for c in plan["cells"] if c["cell_id"] not in existing_before
           and (directory / "cells" / c["cell_id"]).is_dir()]
    owned = new[-1] if new and (directory / "cells" / new[-1]["cell_id"] / "watchdog").is_dir() else None
    if owned:
        post = directory / "cells" / owned["cell_id"] / "postflight.json"
        try:
            if post.exists() and run.read(post).get("clean") is True:
                owned = None
        except (OSError, ValueError):
            # A signal may have interrupted a postflight write; preserve it and
            # still attempt cleanup of this last, source-bound worker's model.
            pass
    receipt = {"at": utc_now(), "owner_pause": True, "last_worker_position": owned["cell_id"] if owned else None}
    try:
        client = LocalClient(15)
        before = client.list_running_models()
        unloaded = []
        if owned:
            profile = owned["condition"]["candidate"]
            for model in before.get("models", []):
                if model["name"] == profile["model"] and model["digest"] == profile["model_digest"]:
                    client.unload_model(model["name"])
                    unloaded.append(model["name"])
        after = client.list_running_models()
        receipt.update(before=before, after=after, unloaded_owned_models=unloaded, clean=after.get("models") == [])
    except Exception as exc:
        receipt.update(clean=False, error={"type": type(exc).__name__, "message": str(exc)})
    folder = directory / "pause-cleanups"
    folder.mkdir(exist_ok=True)
    once(folder / ("pause-" + secrets.token_hex(4) + ".json"), receipt)
    return receipt


def execute(directory, digest, auth_path, *, resume=False):
    plan = run.verify(directory, digest)
    if plan.get("executor_module") != MODULE or plan.get("metadata_monitor_policy") != monitored.POLICY:
        raise ValueError("Wrong reviewed executor or monitor policy")
    with (directory / "executor.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = {p.name for p in (directory / "cells").iterdir()} if (directory / "cells").exists() else set()
        with configured(), owner_pause_signals() as pause:
            try:
                return run.execute(directory, digest, auth_path, resume=resume)
            except KeyboardInterrupt:
                return {"status": "stopped", "error": {"type": "KeyboardInterrupt", "message": "Owner requested pause before execution/closeout completed"}}
            finally:
                if pause["requested"]:
                    pause_postflight(directory, plan, before)
                preserve_unstarted_admissions(directory, before)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("execute", "worker"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--authorization", required=True, type=Path)
    parser.add_argument("--cell")
    parser.add_argument("--resume-unstarted", action="store_true")
    args = parser.parse_args(argv)
    directory = args.directory.resolve()
    if args.command == "worker":
        plan = run.verify(directory, args.plan_sha256)
        if plan.get("executor_module") != MODULE:
            raise ValueError("Wrong reviewed worker")
        with configured():
            return run.worker(directory, args.plan_sha256, args.cell, args.authorization)
    result = execute(directory, args.plan_sha256, args.authorization, resume=args.resume_unstarted)
    print(json.dumps(result, indent=2))
    return 1 if result.get("status") == "stopped" else 0


if __name__ == "__main__":
    raise SystemExit(main())
