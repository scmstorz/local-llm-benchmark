"""Small, prospectively frozen medium/xhigh calibration; never the full core sweep.

Two one-token context probes precede six real task attempts. One independent
worker watchdog owns every attempt. No retries, aggregate token ceiling, or
automatic choice of a winning profile. Existing kernels/evidence are unchanged.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from .calibration_run import LocalClient, activity, once, save
from .core_model_profiles import condition, validate_deployment
from .core_profile import REGISTRY, ProfileBinding, ProfileSession, activate
from .core_profile_gateway import CoreProfileGateway
from .log_incident_smokes import run_resource_gate
from .runner import utc_now
from .workflow_context import ArtifactTokenizer, ContextAdmission
from .workflow_watchdog import run_bounded

ROOT = Path(__file__).resolve().parents[1]
MODEL = "qwen3.8:27b-mlx"
CASES = {
    "knowledge": "tasks/general-knowledge/dev/medical-screening-bayes/case.json",
    "coding": "tasks/coding/dev/async-cache-coalescing/case.json",
    "tools": "tasks/agentic/log-incident-analysis/checkout-pool-regression/case-v0.5.json",
}
ORDER = [("qualification", "medium"), ("qualification", "xhigh"),
         ("knowledge", "medium"), ("knowledge", "xhigh"),
         ("coding", "xhigh"), ("coding", "medium"),
         ("tools", "medium"), ("tools", "xhigh")]


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare(directory: Path, resource_gate: dict, *, extra_source_files=()) -> dict:
    directory = directory.resolve()
    if not directory.is_relative_to(ROOT/"results/agentic-dry-runs"):
        raise ValueError("A private preparation directory is required")
    metadata = load(directory/"metadata-before.json")
    tokenizer = load(directory/"tokenizer-binding.json")
    registry = load(REGISTRY)
    base = next(p for p in registry["profiles"] if p["model"] == MODEL)
    profiles = []
    for think in ("medium", "xhigh"):
        p = copy.deepcopy(base)
        p.update(profile_id=f"qwen38-{think}-core-calibration-v1", think=think,
                 status="owner_authorized_comparison_candidate_not_selected_winner")
        profiles.append(p)
    registry.update(registry_id="qwen-core-reasoning-calibration-v0.1", profiles=profiles)
    once(directory/"profiles.json", registry)
    trials = []
    for i, (kind, think) in enumerate(ORDER, 1):
        c = condition(f"qwen38-{think}-core-calibration-v1", num_ctx=131072,
                      num_predict=1 if kind == "qualification" else 131071, seed=42,
                      registry_path=directory/"profiles.json")
        tag = next(x for x in metadata["models"]["models"] if x["name"] == MODEL)
        validate_deployment(c, tag=tag, runtime=metadata["version"], show=metadata["show"],
                            registry_path=directory/"profiles.json")
        trials.append({"trial_id": f"t{i:02d}", "kind": kind, "think": think,
                       "condition": c, "case_path": CASES.get(kind),
                       "maximum_model_requests": 16 if kind == "tools" else 1})
    files = set((ROOT/"local_llm_benchmark").glob("*.py"))
    files.update(Path(p) for p in extra_source_files)
    files.update([REGISTRY, directory/"profiles.json", directory/"metadata-before.json",
                  directory/"tokenizer-binding.json", Path(tokenizer["model_manifest_path"]),
                  Path(tokenizer["tokenizer_path"])])
    for relative in CASES.values():
        files.update(p for p in (ROOT/relative).parent.rglob("*") if p.is_file())
    files.update(p for p in (ROOT/"tasks/general-knowledge").glob("*.md"))
    files.update((ROOT/"tasks/general-knowledge/prompt").glob("*.txt"))
    files.update((ROOT/"tasks/agentic/track-b").glob("*log*v0.5*.json"))
    for relative in ["tasks/agentic/track-b/prompts/mini-log-system-v0.5.txt",
                     "tasks/agentic/track-b/schemas/mini-log-action-v0.2.json",
                     "tasks/agentic/log-incident-analysis/report-schema-v2.json",
                     "tasks/agentic/log-incident-analysis/evaluation-contract-v0.5.json",
                     "tasks/agentic/log-incident-analysis/response-normalization-v0.5.json",
                     "capabilities/inventories/mini-log-v0.5.json",
                     "capabilities/isolation-profiles/mini-log-v0.5.json"]:
        files.add(ROOT/relative)
    runtime = Path(tokenizer["tokenizer_runtime"])
    files.update(p for p in runtime.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    node = Path(shutil.which("node")).resolve()
    files.add(node)
    plan = {"schema_version": "qwen-core-reasoning-calibration-v1", "prepared_at": utc_now(),
            "trials": trials, "trial_seconds": 3600, "maximum_trials": 8,
            "maximum_model_requests": 38, "aggregate_token_cap": None,
            "qualification_output_tokens": 1, "main_trial_output": "actual remaining context",
            "maximum_active_safety_seconds": 28800, "automatic_retries": 0,
            "tokenizer": tokenizer, "resource_gate": resource_gate, "node": str(node),
            "python": sys.executable, "python_version": sys.version,
            "source_sha256": {str(p): sha(p) for p in sorted(files)},
            "evaluation": "Frozen task rubrics/verifiers; knowledge and log free-text audit after generation. No combined cross-task score; quality first, timing secondary, inconclusive trials cannot select a winner.",
            "limitations": "One seed per task/mode; development calibration, not an independent test or universal optimum. Small prompts check configured context and observed residency, not full-window memory stress.",
            "authorization_basis": "Owner accepted medium/xhigh comparison on representative tasks and instructed mach weiter; context131072 and60min separately approved. This scope excludes the full123-cell study and Bolt/Inkling generations."}
    once(directory/"plan.json", plan)
    return {"directory": str(directory), "plan_sha256": sha(directory/"plan.json"),
            "trials": 8, "main_task_attempts": 6, "maximum_model_requests": 38}


def verify(directory, digest):
    if sha(directory/"plan.json") != digest:
        raise ValueError("Plan hash changed")
    plan = load(directory/"plan.json")
    if (plan["python_version"] != sys.version or plan["trial_seconds"] != 3600
            or [(t["kind"], t["think"]) for t in plan["trials"]] != ORDER):
        raise ValueError("Frozen runtime/order/budget changed")
    for name, expected in plan["source_sha256"].items():
        if sha(name) != expected:
            raise ValueError("Frozen dependency changed: "+name)
    return plan


class NativeBackend(LocalClient):
    def __init__(self, directory, deadline, context):
        super().__init__(timeout_seconds=max(.001, deadline-time.monotonic()))
        self.directory, self.deadline, self.context = directory, deadline, context
        self.renders = 0

    def render(self, payload):
        self.renders += 1
        prefix = self.directory/f"render-{self.renders:04d}"
        once(prefix.with_suffix(".request.json"), payload)
        result = self._request_json("POST", "/api/chat", payload)
        once(prefix.with_suffix(".response.json"), result)
        return result

    def stream_chat(self, payload):
        import urllib.request
        observed = self.list_running_models()
        once(self.directory/f"resident-before-{self.renders:04d}.json", observed)
        models = observed.get("models", [])
        if (len(models) != 1 or models[0]["name"] != MODEL
                or models[0].get("context_length") != self.context):
            raise ValueError("Actual model/context residency not qualified")
        request = urllib.request.Request("http://127.0.0.1:11434/api/chat",
            json.dumps(payload).encode(), {"Content-Type": "application/json"})
        with self.opener.open(request, timeout=max(.001, self.deadline-time.monotonic())) as response:
            for line in response:
                event = json.loads(line)
                if event.get("error"):
                    raise ValueError(event["error"])
                yield event


@contextmanager
def coding_containment(directory: Path, node: str):
    """Keep candidate tests read-only and offline; preserve verifier semantics."""
    from . import coding
    original = coding._run_process
    hidden = ROOT/"tasks/coding/dev/async-cache-coalescing/verifier/hidden_tests.mjs"
    target = directory/"hidden_tests.mjs"
    target.write_bytes(hidden.read_bytes())

    def run(command, *, cwd, timeout_seconds, env=None, input_text=None):
        cwd = cwd.resolve()
        executable = Path(shutil.which(command[0]) or command[0]).resolve()
        if str(executable) != node:
            raise ValueError("Only the bound Node verifier is admitted")
        argv = [str(executable), *[str(target) if item == str(hidden) else item for item in command[1:]]]
        def quoted(path): return json.dumps(str(path))
        ancestors = set(cwd.parents) | set(target.parents)
        profile = '\n'.join([
            '(version 1)', '(deny default)', '(allow process-fork)',
            '(allow signal (target same-sandbox))', '(allow process-info* (target same-sandbox))',
            f'(allow process-exec (literal {quoted(executable)}))', '(allow file-read*)',
            '(deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders"))',
            f'(allow file-read* (subpath {quoted(cwd)}) (literal {quoted(target)}))',
            '(allow file-read-metadata '+ ' '.join('(literal '+quoted(p)+')' for p in sorted(ancestors))+')',
            '(allow file-write-data (literal "/dev/null"))', '(allow sysctl-read)',
            '(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo"))',
            '(allow mach-lookup (global-name "com.apple.bsd.dirhelper"))',
        ])
        (directory/"verifier.sb").write_text(profile+'\n')
        return original(["/usr/bin/sandbox-exec", "-f", str(directory/"verifier.sb"), *argv], cwd=cwd,
                        timeout_seconds=timeout_seconds, input_text=input_text,
                        env={"PATH": "/opt/homebrew/bin:/usr/bin:/bin", "HOME": str(cwd), "NO_COLOR": "1"})
    coding._run_process = run
    try:
        yield
    finally:
        coding._run_process = original


def worker(directory, digest, trial_id):
    plan = verify(directory, digest)
    trial = next(t for t in plan["trials"] if t["trial_id"] == trial_id)
    output = directory/"trials"/trial_id
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    sys.path.insert(0, plan["tokenizer"]["tokenizer_runtime"])
    count = ArtifactTokenizer(Path(plan["tokenizer"]["tokenizer_path"]), plan["tokenizer"]["tokenizer_sha256"])
    backend = NativeBackend(output, deadline, 131072)
    binding = ProfileBinding(trial["condition"], registry_path=directory/"profiles.json")
    admission = ContextAdmission(backend.render, count, context_tokens=131072)
    gateway = CoreProfileGateway(binding, directory=output/"wire", backend=backend, admission=admission, deadline=deadline)
    result = {"trial_id": trial_id, "kind": trial["kind"], "think": trial["think"], "status": "started"}
    once(output/"worker-started.json", result)
    try:
        with gateway:
            with activate(ProfileSession(binding, origin=gateway.origin, deadline=deadline)):
                if trial["kind"] == "qualification":
                    from .ollama import OllamaClient
                    events = list(OllamaClient("http://127.0.0.1:11434").stream_chat({"model": MODEL,
                        "messages": [{"role": "user", "content": "Reply briefly: context parity probe."}], "stream": True}))
                    if not events or not events[-1].get("done"):
                        raise ValueError("Qualification did not reach native completion")
                    result["qualified"] = True
                elif trial["kind"] == "knowledge":
                    from . import runner
                    result["kernel"] = runner.run_once(ROOT, runner.RunConfig(model=MODEL,
                        case_path=Path(trial["case_path"]), results_dir=output/"kernel", num_ctx=8192))
                elif trial["kind"] == "coding":
                    from . import coding
                    with coding_containment(output, plan["node"]):
                        result["kernel"] = coding.run_track_a_once(ROOT, coding.CodingRunConfig(
                            model=MODEL, case_path=Path(trial["case_path"]), results_dir=output/"kernel"))
                else:
                    from . import log_incident_mini_v05 as mini
                    run = Path(mini.start_mini_log_v05_run(ROOT, mini.MiniLogV05StartConfig(model=MODEL,
                        case_path=Path(trial["case_path"]), results_dir=output/"kernel"))["run_dir"])
                    for _ in range(trial["maximum_model_requests"]):
                        record = load(run/"run.json")
                        if record["state"] != "awaiting_model": break
                        mini.call_mini_log_v05_model(ROOT, run)
                        if load(run/"run.json")["state"] == "awaiting_action":
                            mini.step_mini_log_v05_action(ROOT, run)
                    if load(run/"run.json")["state"] == "trajectory_complete_verification_pending":
                        result["kernel"] = mini.finalize_mini_log_v05_run(ROOT, run)
                    else:
                        result.update(status="inconclusive", reason="model_request_guard_or_runtime_failure", run_dir=str(run))
        if (not gateway.requests or len(gateway.requests) > trial["maximum_model_requests"]
                or any(r["status"] != "complete" for r in gateway.requests)):
            raise ValueError("Incomplete or out-of-plan backend generation")
        if result["status"] == "started": result["status"] = "complete"
    except Exception as exc:
        result.update(status="infrastructure_failure", error={"type": type(exc).__name__, "message": str(exc)})
    finally:
        result["model_requests"] = len(gateway.requests)
        result["usage"] = [r.get("usage") for r in gateway.requests]
        once(output/"result.json", result)
    return 0 if result["status"] == "complete" else 1


def execute(directory, digest):
    plan = verify(directory, digest)
    client = LocalClient(timeout_seconds=15)
    progress = {"plan_sha256": digest, "trials": [], "status": "running"}
    once(directory/"execution-started.json", {"at": utc_now(), "plan_sha256": digest,
         "owner_instruction": "ok... / mach weiter", "scope": "Only this bounded Qwen medium/xhigh calibration"})
    awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    try:
        for trial in plan["trials"]:
            verify(directory, digest)
            output = directory/"trials"/trial["trial_id"]
            output.mkdir(parents=True, exist_ok=False)
            p = trial["condition"]["candidate"]
            gate = run_resource_gate({"resource_gate": plan["resource_gate"],
                "runtime": {"version": p["ollama_version"]}, "deployment": {"name": MODEL, "digest": p["model_digest"]}}, client=client)
            once(output/"resource-gate.json", gate)
            def monitor():
                observed = activity(client, MODEL, plan["resource_gate"]["blocking_process_rules"])
                with (output/"resource-monitor.jsonl").open("a") as sink:
                    sink.write(json.dumps(observed)+'\n')
            watch = None
            try:
                watch = run_bounded([plan["python"], "-B", "-m", "local_llm_benchmark.qwen_core_calibration",
                    "worker", "--directory", str(directory), "--plan-sha256", digest, "--trial", trial["trial_id"]],
                    output/"watchdog", seconds=3600, monitor=monitor)
            finally:
                before = client.list_running_models()
                for model in before.get("models", []):
                    if model["name"] == MODEL and model["digest"] == p["model_digest"]:
                        client.unload_model(MODEL)
                after = client.list_running_models()
                once(output/"postflight.json", {"before": before, "after": after, "clean": not after.get("models")})
            result = load(output/"result.json") if (output/"result.json").is_file() else {"status": "interrupted_inconclusive"}
            result.update(watchdog_passed=watch["cleanup_finished"] and not watch["timed_out"]
                          and watch["monitor_error"] is None, backend_empty=not after.get("models"))
            progress["trials"].append(result)
            save(directory/"progress.json", progress)
            if (not result["watchdog_passed"] or not result["backend_empty"]
                    or result["status"] == "infrastructure_failure"
                    or trial["kind"] == "qualification" and result.get("qualified") is not True):
                raise ValueError("Calibration stopped at a failed technical boundary; no automatic retry")
        progress["status"] = "complete_pending_quality_review"
    except Exception as exc:
        progress.update(status="stopped", error={"type": type(exc).__name__, "message": str(exc)})
    finally:
        awake.terminate()
        awake.wait(timeout=5)
        save(directory/"progress.json", progress)
        once(directory/"execution-frozen.json", {"at": utc_now(), "plan_sha256": digest,
            "artifacts_sha256": {str(p.relative_to(directory)): sha(p) for p in sorted(directory.rglob("*"))
                                  if p.is_file() and p.name != "execution-frozen.json"}})
    return progress


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["worker", "execute"])
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--trial")
    args = parser.parse_args()
    if args.command == "worker": return worker(args.directory, args.plan_sha256, args.trial)
    result = execute(args.directory, args.plan_sha256)
    print(json.dumps(result))
    return 0 if result["status"] == "complete_pending_quality_review" else 1


if __name__ == "__main__":
    raise SystemExit(main())
