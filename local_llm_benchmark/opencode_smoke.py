"""One excluded Muse/OpenCode trial on the old pagination case, never a sweep."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from . import core_live_qualification as infra
from . import muse_glimmer_qualification as muse
from . import opencode as oc
from .calibration_run import LocalClient, once
from .comprehensive_qualification_monitor import StatusMonitor
from .opencode_qualification import binding, verify_offline
from .opencode_sandbox import ROOT, RUNS
from .qwen_core_calibration_recovery import processes, registered_services
from .runner import git_commit, load_json, sha256_file, utc_now
from .workflow_context import ContextAdmission

MODULE = "local_llm_benchmark.opencode_smoke"
MUSE_INPUTS = (ROOT / "results/agentic-studies/muse-glimmer-1.5-qualification-v0.1"
               / "probes-20261221T083048Z-channel/plan.json")
SMOKE = RUNS / "muse-pagination-repository-v5"


def memory():
    sample = muse.host_memory()
    oc.require(sample["pressure_level"] == 1, "Memory pressure: " + json.dumps(sample))
    return sample


def run_trial(output, plan, cell, argv):
    """Same gate, bounded child tree, memory monitoring and postflight for each attempt."""
    profile = cell["condition"]["candidate"]
    model = profile["model"]
    client = LocalClient(15)
    gate_plan = {"resource_gate": plan["resource_gate"], "runtime": {"version": profile["ollama_version"]},
                 "deployment": {"name": model, "digest": profile["model_digest"]}}
    oc.require(gate_plan["resource_gate"]["empty_state_observation_seconds"] == 30, "Resource gate drift")
    try:
        once(output / "memory-before.json", memory())
        gate = infra.run_resource_gate(gate_plan, client=client, process_reader=processes)
        once(output / "resource-gate.json", gate)
        memory()
    except Exception as exc:
        once(output / "admission-failure.json", {"time": utc_now(), "error": str(exc),
                                                "evidence": getattr(exc, "evidence", None)})
        raise
    monitor_status = StatusMonitor()
    started = time.time()

    def monitor():
        if time.time() - started >= 3600:
            raise TimeoutError("Sleep-inclusive safety deadline")
        oc.require(not registered_services(), "Foreign service registration")
        observed = monitor_status(client, model, plan["resource_gate"]["blocking_process_rules"])
        with (output / "monitor.jsonl").open("a") as sink:
            sink.write(json.dumps({"at": utc_now(), "activity": observed, "memory": memory()}) + "\n")

    once(output / "attempt-started.json", {"cell": cell, "at": utc_now()})
    try:
        with infra.tree_watchdog():
            watch = infra.workflow_watchdog.run_bounded(argv, output / "watchdog", seconds=3600, monitor=monitor)
    finally:
        post = LocalClient(120)
        before = post.list_running_models()["models"]
        if any(m["name"] == model and m["digest"] == profile["model_digest"] for m in before):
            post.unload_model(model)
        after = post.list_running_models()["models"]
        once(output / "postflight.json", {"before": before, "after": after, "clean": not after})
    return watch, not after


def opencode_worker(output, case, binding, backend, deadline):
    context = binding.condition["limits"]["num_ctx"]
    gateway = oc.Gateway(binding, directory=output / "wire", backend=backend, deadline=deadline,
                         admission=ContextAdmission(backend.render, backend.count, context_tokens=context))
    execution = oc.execute(output, case, gateway)
    result = oc.finalize(output)
    counts = execution.get("model_steps") == backend.generations == len(gateway.requests) > 0
    return {"at": utc_now(), "model_requests": backend.generations, "execution": execution,
            "attributed": counts, "verifier_success": result["verifier_success"],
            "qualified": bool(counts and execution["runtime_success"] and execution["agent_terminated"]
                              and execution.get("tool_calls", 0) > 0 and result["tests"]["integrity"]["passed"]),
            "verified_success": counts and result["verified_success"]}


def committed_inputs():
    paths = ["integrations/opencode/package.json", "integrations/opencode/package-lock.json",
             "local_llm_benchmark/core_profile_gateway.py", "tests/test_gateway_handoff.py",
             "tests/test_repository_challenges.py", "tests/test_repository_recovery.py",
             "local_llm_benchmark/opencode*.py", "local_llm_benchmark/repository_*.py",
             "tasks/coding/dev", "tasks/coding/track-b", "tests/test_repository_tools.py",
             "tests/test_opencode.py", "tests/test_opencode_tools.py", "tests/test_repository_cases.py"]
    status = subprocess.check_output(["git", "status", "--porcelain", "--", *paths], cwd=ROOT, text=True)
    oc.require(not status, "Uncommitted qualification inputs: " + status)
    return git_commit(ROOT)


def prepare(offline):
    proof = verify_offline(offline)
    commit = committed_inputs()
    prior = load_json(MUSE_INPUTS)
    token = prior["tokenizer"]
    manifest, _, path = muse.tokenizer_files()
    oc.require(sha256_file(path) == token["sha256"] and sha256_file(manifest) == token["manifest_sha256"]
               and str(path) == token["path"], "Tokenizer changed")
    SMOKE.mkdir(mode=0o700, exist_ok=True)
    if (SMOKE / "plan.json").exists():
        plan = load_json(SMOKE / "plan.json")
        oc.require(plan["commit"] == commit and plan["offline"] == str(offline), "Plan drift")
        return plan
    bound = binding(SMOKE)
    client = LocalClient(15)
    tag = next(t for t in client.list_models()["models"] if t["name"] == muse.MODEL)
    deployment = muse.validate_deployment(bound.condition, registry=SMOKE / "profiles.json",
                                         tag=tag, show=client.show_model(muse.MODEL), runtime=client.version())
    plan = {"code": "opencode-1.19.0-excluded-muse-v5", "tool_policy": oc.POLICY,
            "at": utc_now(), "commit": commit,
            "case": str(oc.CONTROL), "condition": bound.condition, "deployment": deployment,
            "offline": str(offline), "offline_sha256": sha256_file(offline / "result.json"),
            "source_sha256": proof["source_sha256"], "tokenizer": token, "seconds": 3600,
            "resource_gate": prior["resource_gate"], "aggregate_token_cap": None,
            "excluded": True, "attempts": 1, "retries": 0}
    once(SMOKE / "plan.json", plan)
    return plan


def worker(digest, output):
    plan = load_json(SMOKE / "plan.json")
    oc.require(sha256_file(SMOKE / "plan.json") == digest and plan["commit"] == committed_inputs()
               and load_json(output / "authorization.json")["plan_sha256"] == digest
               and load_json(output / "resource-gate.json")["passed"]
               and load_json(output / "attempt-started.json")["cell"] == plan
               and not (output / "starting.json").exists(), "Unauthorized or replayed smoke")
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    bound = muse.ProfileBinding(plan["condition"], registry_path=SMOKE / "profiles.json")
    backend = oc.Backend(output, deadline, bound.profile, plan["tokenizer"], 10000)
    result = opencode_worker(output, oc.CONTROL, bound, backend, deadline)
    once(output / "worker-result.json", result)


def run(offline):
    plan = prepare(offline)
    digest = sha256_file(SMOKE / "plan.json")
    print(SMOKE, digest, flush=True)
    oc.require(sha256_file(offline / "result.json") == plan["offline_sha256"], "Changed offline admission")
    oc.require(not (SMOKE / "started").exists(), "Attempt already started, never replay")
    output = SMOKE / ("admission-" + str(time.time_ns()))
    output.mkdir()
    once(output / "authorization.json", {"plan_sha256": digest, "at": utc_now(),
         "scope": "Excluded Muse/OpenCode qualification for the approved v0.5 comparison."})
    # One exclusive lock includes the gate. A preflight failure consumes no trial.
    with (SMOKE / "started").open("x") as lock:
        lock.write(output.name)
    try:
        watch, clean = run_trial(output, plan, plan, [sys.executable, "-B", "-m", MODULE,
                                  "worker", "--digest", digest, "--output", str(output)])
    except Exception:
        if not (output / "attempt-started.json").exists():
            (SMOKE / "started").rename(output / "unstarted")
        raise
    result = load_json(output / "worker-result.json") if (output / "worker-result.json").exists() else {}
    passed = bool(result.get("qualified") and clean and watch["cleanup_finished"] and watch["returncode"] == 0
                  and not watch["timed_out"] and not watch["monitor_error"])
    summary = {"at": utc_now(), "plan_sha256": digest, "qualified": passed, "clean": clean,
               "output": str(output), "excluded": True, "worker": result, "watchdog": watch}
    once(SMOKE / "result.json", summary)
    once(SMOKE / "freeze.json", oc._files(SMOKE))
    print(json.dumps(summary, indent=2))
    return int(not passed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["start", "worker"])
    parser.add_argument("--offline", type=Path)
    parser.add_argument("--digest")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.mode == "worker":
        worker(args.digest, args.output)
        return 0
    oc.require(args.offline and args.offline.resolve().parent == RUNS, "Specify a private offline proof")
    return run(args.offline.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
