"""Separate controller for the missing six-model positions, never old retries.

Preparation requires frozen successful qualification. Large execution requires
the subsequently reviewed exact plan. Existing 123-cell controllers are intact.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

from . import core_comparison_run as old
from . import core_live_qualification as infra
from .calibration_run import LocalClient, activity, once, save
from .comprehensive_comparison import ROOT, CORE, read
from .comprehensive_runtime import SixProfileBinding, SixProfileBackend, practical_lifecycle
from .core_comparison_cells import (CellLimit, dispatch, outcome, coding_containment,
                                    test_runtime_selection, sandbox_metadata_probe, native_test_runtime)
from .core_comparison_report import verify_hashes, verify_generation
from .core_comparison_transport import DeadlineAwareGateway, _SYSTEM
from .core_profile import ProfileSession, activate
from .ollama import OllamaClient
from .runner import utc_now
from .workflow_context import ContextAdmission, ContextExhausted

MODULE = "local_llm_benchmark.comprehensive_run"


def pending_cells(rows):
    if len(rows) != 516 or len({r["position_id"] for r in rows}) != 516:
        raise ValueError("Expected516 unique planned positions")
    pending = [r for r in rows if r["generation_status"] == "new_attempt_needed"]
    if len(pending) != 399 or sum(bool(r.get("replacement_requires_explicit_launch_plan")) for r in pending) != 6:
        raise ValueError("Reuse/censor scope differs from reviewed516-position preparation")
    return pending


def authorization(path, digest):
    value = read(path)
    if (value.get("schema_version") != "comprehensive-owner-execution-v1"
            or value.get("study_plan_sha256") != digest or value.get("execution_authorized") is not True
            or value.get("external_censor_replacements_authorized") is not True or not value.get("owner_instruction")):
        raise ValueError("The exact large plan and six explicit new replacement attempts require owner authorization")
    return value


def verify_evaluation(directory, digest, auth):
    path = directory / "evaluation-protocol-frozen.json"
    if not path.is_file() or infra.sha(path) != auth.get("evaluation_protocol_sha256"):
        raise ValueError("Exact evaluation protocol must be bound to the reviewed execution authorization")
    protocol = read(path)
    if (protocol.get("schema_version") != "comprehensive-evaluation-freeze-v1"
            or protocol.get("study_plan_sha256") != digest or not protocol.get("source_sha256")):
        raise ValueError("Incomplete common-cohort evaluation protocol")
    for name, expected in protocol["source_sha256"].items():
        if infra.sha(name) != expected:
            raise ValueError("Evaluation dependency changed")
    return protocol


def prepare(directory, program, qualification):
    directory = directory.resolve()
    if directory.exists() or not directory.is_relative_to(ROOT / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("A fresh private large-plan directory is required")
    receipt = read(qualification / "execution-frozen.json")
    verify_hashes(qualification, receipt["artifacts_sha256"])
    progress = read(qualification / "progress.json")
    if (progress["status"] != "complete" or len(progress["trials"]) != 15
            or not all(t.get("qualified") and t.get("backend_empty") and t.get("watchdog_passed") for t in progress["trials"])):
        raise ValueError("All fifteen bounded interface trials must be qualified first")
    from .comprehensive_qualification import verify as verify_qualification
    qplan = verify_qualification(qualification, receipt["plan_sha256"])
    frozen = read(program / "preparation-frozen.json")
    verify_hashes(program, frozen["artifacts_sha256"])
    for path, digest in frozen["inputs_sha256"].items():
        if infra.sha(path) != digest:
            raise ValueError("Program preparation input changed")
    verify_generation(ROOT / CORE)
    rows = read(program / "matrix.json")["positions"]
    selected = pending_cells(rows)
    cases = {c["case_id"]: c for c in read(program / "catalog.json")["cases"]}
    cells = [{**r, "cell_id": r["position_id"], "legacy_num_ctx": cases[r["case_id"]].get("num_ctx", 8192)} for r in selected]
    directory.mkdir(parents=True)
    once(directory / "profiles.json", read(program / "profiles.json"))
    once(directory / "coverage-and-reuse.json", {"positions": rows})
    sources = dict(qplan["source_sha256"])
    for path in [program / "matrix.json", program / "preparation-frozen.json", qualification / "execution-frozen.json",
                 qualification / "progress.json", directory / "profiles.json", directory / "coverage-and-reuse.json"]:
        sources[str(path)] = infra.sha(path)
    plan = {"schema_version": "comprehensive-execution-plan-v1", "prepared_at": utc_now(), "execution_authorized": False,
            "scope": "399 new independently identified attempts within516-position six-model program;117 raw attempts reused with failures preserved.",
            "cells": cells, "planned_positions": 516, "reused_raw_attempts": 117,
            "replacement_positions": [c["cell_id"] for c in cells if c.get("replacement_requires_explicit_launch_plan")],
            "trial_seconds": 3600, "aggregate_token_cap": None, "context_tokens_per_request": 131072,
            "automatic_retries": False, "normal_request_cap": None, "emergency_controller_steps": 20000,
            "maximum_generation_requests": sum(c["maximum_model_requests"] for c in cells),
            "maximum_active_safety_seconds": len(cells) * 3600, "python": sys.executable, "python_version": sys.version,
            "source_sha256": sources, "tokenizers": qplan["tokenizers"], "identities": qplan["identities"],
            "resource_gate": qplan["resource_gate"], "candidate_test_runtimes": read(ROOT / CORE / "plan.json")["candidate_test_runtimes"],
            "evaluation": "Pending common-cohort protocol freeze before execution. Existing case-specific rubrics, separate grounding/readability and failure accounting; old scores unchanged; no universal pooled rank.",
            "execution_blockers": ["Owner review of this exact executable plan", "Frozen common-cohort evaluation protocol", "Fresh exclusive resource preflight"],
            "native_mirror_request_seconds": 600, "original_censored_attempts_unchanged": True}
    once(directory / "plan.json", plan)
    return {"directory": str(directory), "plan_sha256": infra.sha(directory / "plan.json"), "cells": len(cells),
            "execution_authorized": False, "maximum_generation_requests": plan["maximum_generation_requests"]}


def verify(directory, digest):
    if infra.sha(directory / "plan.json") != digest:
        raise ValueError("Large comparison plan changed")
    plan = read(directory / "plan.json")
    if plan["schema_version"] != "comprehensive-execution-plan-v1" or plan["python_version"] != sys.version or len(plan["cells"]) != 399:
        raise ValueError("Large comparison scope/runtime changed")
    for name, expected in plan["source_sha256"].items():
        if infra.sha(name) != expected:
            raise ValueError("Frozen dependency changed: " + name)
    for name, expected in plan["candidate_test_runtimes"].items():
        if str(native_test_runtime(name)) != expected:
            raise ValueError("Selected test runtime changed")
    for binding in plan["tokenizers"].values():
        if binding["kind"] == "gguf_runner":
            import hashlib
            prefix = binding["metadata_prefix"]
            with Path(binding["model_blob"]).open("rb") as stream:
                if hashlib.sha256(stream.read(prefix["metadata_prefix_bytes"])).hexdigest() != prefix["metadata_prefix_sha256"]:
                    raise ValueError("GGUF tokenizer metadata changed")
    return plan


def worker(directory, digest, cell_id, auth_path):
    plan = verify(directory, digest)
    auth = authorization(auth_path, digest)
    verify_evaluation(directory, digest, auth)
    cell = next(c for c in plan["cells"] if c["cell_id"] == cell_id)
    output = directory / "cells" / cell_id
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    binding = SixProfileBinding(cell["condition"], registry_path=directory / "profiles.json")
    backend = SixProfileBackend(output, deadline, binding.profile, plan["tokenizers"][cell["model"]], cell["maximum_model_requests"])
    gateway = DeadlineAwareGateway(binding, directory=output / "wire", backend=backend,
               admission=ContextAdmission(backend.render, backend.count, context_tokens=131072), deadline=deadline)
    result = {"cell_id": cell_id, "model": cell["model"], "case_id": cell["case_id"], "system": cell["system"], "status": "started"}
    token = _SYSTEM.set(cell["system"])
    try:
        old.check_cli_identity(plan, cell)
        with gateway, activate(ProfileSession(binding, origin=gateway.origin, deadline=deadline)), test_runtime_selection(), sandbox_metadata_probe():
            if cell["system"] == "direct-practical":
                result.update(practical_lifecycle(ROOT, cell, output / "practical", OllamaClient(gateway.origin, 3600)), status="complete")
            else:
                with coding_containment(output / "candidate-tests", cell["case_path"]) if cell["family"] == "coding" else nullcontext():
                    kernel = dispatch(cell, output, deadline=deadline, authorization=auth,
                                      gate=read(output / "resource-gate.json"), resource_gate=plan["resource_gate"],
                                      maximum_steps=plan["emergency_controller_steps"])
                    result.update(outcome(cell, kernel, output), status="complete")
        failed = [r for r in gateway.requests if r["status"] != "complete"]
        if failed:
            if all(r.get("error") in {"ContextExhausted", "CellLimit"} for r in failed):
                raise CellLimit("context_or_emergency_limit")
            raise RuntimeError("Gateway request failed")
        if any(not r.get("generation_complete", False) for r in gateway.requests):
            result.update(status="task_limit", task_status="failed", deterministic_verified_success=False)
        if not gateway.requests:
            raise RuntimeError("No admitted model request")
    except (CellLimit, ContextExhausted) as exc:
        result.update(status="task_limit", task_status="failed", deterministic_verified_success=False,
                      error={"type": type(exc).__name__, "message": str(exc)})
    except Exception as exc:
        result.update(status="infrastructure_failure", error={"type": type(exc).__name__, "message": str(exc)})
    finally:
        _SYSTEM.reset(token)
        result.update(model_requests=backend.generations, usage=[r.get("usage") for r in gateway.requests])
        once(output / "result.json", result)
    return 2 if result["status"] == "infrastructure_failure" else 0


def execute(directory, digest, auth_path, *, resume=False):
    plan = verify(directory, digest)
    auth = authorization(auth_path, digest)
    verify_evaluation(directory, digest, auth)
    # Exclude concurrent launch/resume without deleting previous lock receipts.
    with (directory / "controller.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return _execute(directory, digest, auth_path, auth, plan, resume)


def _execute(directory, digest, auth_path, auth, plan, resume):
    prior = old.existing_cells(directory)
    if set(prior) - {c["cell_id"] for c in plan["cells"]}:
        raise ValueError("Unplanned existing cell; preserve and investigate")
    if prior and not resume:
        raise ValueError("Explicit continuation required; never repeat a started cell")
    epochs = directory / "executions"
    epochs.mkdir(exist_ok=True)
    for epoch in epochs.iterdir():
        if not (epoch / "execution-frozen.json").exists():
            raise ValueError("Unclosed prior epoch")
        verify_hashes(directory, read(epoch / "execution-frozen.json")["artifacts_sha256"])
    selected = [c for c in plan["cells"] if c["cell_id"] not in prior]
    if not selected:
        raise ValueError("No unstarted attempts")
    epoch = epochs / f"epoch-{len(list(epochs.iterdir()))+1:03d}"
    epoch.mkdir()
    once(epoch / "execution-started.json", {"at": utc_now(), "plan_sha256": digest, "authorization": auth,
         "authorization_sha256": infra.sha(auth_path), "admitted_unstarted_cells": [c["cell_id"] for c in selected],
         "evaluation_protocol_sha256": infra.sha(directory / "evaluation-protocol-frozen.json")})
    client, awake = LocalClient(15), None
    progress = {"status": "running", "plan_sha256": digest, "cells": []}
    try:
        awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
        for cell in selected:
            verify(directory, digest)
            verify_evaluation(directory, digest, auth)
            output = directory / "cells" / cell["cell_id"]
            output.mkdir(parents=True, exist_ok=False)
            profile = cell["condition"]["candidate"]
            try:
                gate = infra.run_resource_gate({"resource_gate": plan["resource_gate"], "runtime": {"version": profile["ollama_version"]},
                    "deployment": {"name": cell["model"], "digest": profile["model_digest"]}}, client=client, process_reader=infra.processes)
                once(output / "resource-gate.json", gate)
            except Exception as exc:
                output.rmdir()
                once(epoch / "admission-failure.json", {"cell_id": cell["cell_id"], "error": str(exc), "at": utc_now()})
                raise
            def monitor():
                if any(p.get("elapsed") == "service_registration" for p in infra.processes()):
                    raise RuntimeError("Consumer service restarted")
                value = activity(client, cell["model"], plan["resource_gate"]["blocking_process_rules"])
                with (output / "resource-monitor.jsonl").open("a") as stream:
                    stream.write(json.dumps(value) + "\n")
            watch, launch_error, cleanup_error, before, after = None, None, None, {}, {}
            try:
                with infra.tree_watchdog():
                    watch = infra.workflow_watchdog.run_bounded([plan["python"], "-B", "-m", MODULE, "worker", "--directory", str(directory),
                        "--plan-sha256", digest, "--cell", cell["cell_id"], "--authorization", str(auth_path)],
                        output / "watchdog", seconds=3600, monitor=monitor)
            except (Exception, KeyboardInterrupt) as exc:
                launch_error = {"type": type(exc).__name__, "message": str(exc)}
            finally:
                try:
                    before = client.list_running_models()
                    for model in before.get("models", []):
                        if model["name"] == cell["model"] and model["digest"] == profile["model_digest"]:
                            client.unload_model(model["name"])
                    after = client.list_running_models()
                except (Exception, KeyboardInterrupt) as exc:
                    cleanup_error = {"type": type(exc).__name__, "message": str(exc)}
                post = {"before": before, "after": after, "clean": cleanup_error is None and after.get("models") == [], "error": cleanup_error}
                once(output / "postflight.json", post)
            try:
                result = read(output / "result.json") if (output / "result.json").exists() else {"status": "interrupted", "usage": None, "partial_usage_unknown": True}
            except (OSError, ValueError) as exc:
                result = {"status": "infrastructure_failure", "error": {"type": type(exc).__name__, "message": str(exc)}, "partial_usage_unknown": True}
            decision = "stop_shared_failure" if launch_error else old.decide(result, watch or {}, post)
            completion = {"cell_id": cell["cell_id"], "decision": decision, "result": result, "watchdog": watch,
                          "postflight_clean": post["clean"], "launch_error": launch_error, "completed_at": utc_now()}
            once(output / "completion.json", completion)
            once(output / "cell-frozen.json", {"at": utc_now(), "plan_sha256": digest,
                 "artifacts_sha256": {str(p.relative_to(output)): infra.sha(p) for p in sorted(output.rglob("*")) if p.is_file()}})
            progress["cells"].append(completion)
            save(epoch / "progress.json", progress)
            if decision == "stop_shared_failure":
                raise RuntimeError("Stopped at shared execution/safety boundary")
        progress["status"] = "generation_complete_pending_semantic_review"
    except (Exception, KeyboardInterrupt) as exc:
        progress.update(status="stopped", error={"type": type(exc).__name__, "message": str(exc)})
    finally:
        if awake is not None:
            awake.terminate()
            awake.wait(timeout=5)
        save(epoch / "progress.json", progress)
        owned = [directory / "cells" / r["cell_id"] for r in progress["cells"]]
        paths = [p for folder in [epoch, *owned] for p in folder.rglob("*") if p.is_file()]
        once(epoch / "execution-frozen.json", {"at": utc_now(), "plan_sha256": digest,
             "artifacts_sha256": {str(p.relative_to(directory)): infra.sha(p) for p in sorted(paths)}})
        save(directory / "current-status.json", {"at": utc_now(), "status": progress["status"], "epoch": epoch.name,
             "finished_new_attempts": len(prior) + len(progress["cells"]), "remaining_new_attempts": 399 - len(prior) - len(progress["cells"]),
             "reused_raw_attempts": 117, "error": progress.get("error")})
    return progress


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "worker", "execute"))
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--program", type=Path)
    parser.add_argument("--qualification", type=Path)
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--cell")
    parser.add_argument("--resume-unstarted", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "prepare":
        result = prepare(args.directory, args.program, args.qualification)
    elif args.command == "worker":
        return worker(args.directory, args.plan_sha256, args.cell, args.authorization)
    else:
        result = execute(args.directory, args.plan_sha256, args.authorization, resume=args.resume_unstarted)
    print(json.dumps(result, indent=2))
    return 1 if result.get("status") == "stopped" else 0


if __name__ == "__main__":
    raise SystemExit(main())
