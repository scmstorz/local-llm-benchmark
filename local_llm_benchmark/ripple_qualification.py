"""One-model, read-only Ripple technical probes; no benchmark-task generation.

Separate immutable trials: token parity, Mini, Pi, Mirror, Vibe. Exactly fifteen
generation requests at most, stop at the first failure, never automatic retry.
The performance-profile decision and the 86-position comparison are separate.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

from . import core_live_qualification as base
from . import core_qualification_followup as mini
from .calibration_run import LocalClient, once, save
from .comprehensive_qualification_monitor import StatusMonitor
from .qwen_core_calibration_recovery import processes, registered_services
from .ripple_profile import (OLLAMA_VERSIONS, RippleBinding, RippleGateway, RippleSession,
                             condition, validate_deployment)
from .flint_qualification import cli_identity
from .flint_mini_history_qualification import mini_probe as history_probe
from .mini_reasoning_history import stamp
from .comprehensive_study_executor import owner_pause_signals
from .runner import utc_now
from .workflow_context import ArtifactTokenizer, ContextAdmission

ROOT = base.ROOT
MODEL = "ripple-preview:65b"
MODULE = "local_llm_benchmark.ripple_qualification"
CONTEXT = 131072
PROMPT = ROOT / "tasks/coding/track-b/prompts/mini-system-v0.3.txt"


def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def host_memory():
    value = subprocess.check_output(["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"], text=True, timeout=5).strip()
    swap = subprocess.check_output(["/usr/sbin/sysctl", "vm.swapusage"], text=True, timeout=5).strip()
    return {"pressure_level": int(value), "swap_usage": swap}


def prepare(directory: Path, *, ollama_version="0.40.17"):
    directory = directory.resolve()
    if not directory.is_relative_to(ROOT / "results/agentic-studies/ripple-qualification-v0.1") or (directory / "plan.json").exists():
        raise ValueError("A fresh Ripple preparation is required")
    auth = read(directory / "owner-scope.json")
    if auth.get("technical_preparation_and_short_probes_authorized") is not True or auth.get("large_comparison_authorized") is not False:
        raise ValueError("Technical-only owner authorization required")
    client = LocalClient(15)
    metadata = {"runtime": client.version(), "models": client.list_models(),
                "running": client.list_running_models(), "show": client.show_model(MODEL)}
    tag = next(m for m in metadata["models"]["models"] if m["name"] == MODEL)
    if ollama_version not in OLLAMA_VERSIONS or metadata["runtime"].get("version") != ollama_version:
        raise ValueError("Selected Ripple runtime differs from installed Ollama")
    if tag["digest"] != auth.get("model_digest", tag["digest"]):
        raise ValueError("Selected Ripple weights changed")
    p = {"profile_id": f"ripple65b-model-managed-ollama{ollama_version.replace('.', '')}-technical-defaults-v1", "model": MODEL,
         "model_digest": tag["digest"], "ollama_version": ollama_version,
         "reasoning_control": "model_managed_no_switch", "history_policy": "preserve_supplied",
         "renderer": "ripple", "parser": "ripple", "maximum_context_tokens": 1048576,
         "sampling": {"temperature": .8, "top_p": .9, "top_k": 40, "min_p": 0.,
                      "repeat_penalty": 1., "presence_penalty": 0.},
         "status": "technical_starting_defaults_not_owner_selected_performance_profile",
         "sampling_basis": "Explicit sampling of the previously qualified Ripple profile on Ollama 0.40.17.",
         "reasoning_basis": "Omit native think control and preserve any reasoning actually emitted by the model."}
    once(directory / "profiles.json", {"schema_version": "ripple-starting-profile-v1", "profiles": [p]})
    once(directory / "metadata-before.json", metadata)
    manifest = Path.home() / ".ollama/models/manifests/registry.ollama.ai/library/ripple-preview/65b"
    m = read(manifest)
    tokenizer_layer = next(x for x in m["layers"] if x.get("name") == "tokenizer.json")
    tokenizer = Path.home() / ".ollama/models/blobs" / tokenizer_layer["digest"].replace(":", "-")
    if sha(tokenizer) != tokenizer_layer["digest"].split(":")[1]:raise ValueError("Tokenizer hash differs")
    original = read(ROOT / "results/agentic-studies/profiled-core-comparison-v0.1/preparation-20261126T173838Z/plan.json")
    runtime = next(b["runtime"] for b in original["tokenizers"].values() if b["kind"] == "artifact_json")
    token = {"kind": "artifact_json", "manifest": str(manifest), "manifest_sha256": sha(manifest),
             "path": str(tokenizer), "sha256": sha(tokenizer), "runtime": runtime}
    # Validate that the exact tokenizer loads offline, without loading weights.
    sys.path.insert(0, runtime)
    counter = ArtifactTokenizer(tokenizer, token["sha256"])
    once(directory / "tokenizer-binding.json", {**token, "offline_smoke_count": counter("Ripple tokenization probe.")})
    identities = {h: cli_identity(h) for h in ("mirror", "vibe", "pi")}
    once(directory / "cli-identities.json", identities)
    trials = []
    for kind, maximum in [("parity", 1), ("mini_json", 2), ("pi", 4), ("mirror", 4), ("vibe", 4)]:
        c = condition(directory / "profiles.json", output=1 if kind == "parity" else CONTEXT-1)
        validate_deployment(c, registry=directory / "profiles.json", runtime=metadata["runtime"], tag=tag, show=metadata["show"])
        trials.append({"trial_id": f"r{len(trials)+1:02d}", "kind": kind, "model": MODEL, "condition": c,
                       "maximum_model_requests": maximum, "nonce": None if kind == "parity" else "QUAL-"+secrets.token_hex(12)})
    gate = read(ROOT / "results/agentic-studies/comprehensive-comparison-v0.1/preparation-20261130/study-v0.1/plan.json")["resource_gate"]
    sources = set((ROOT / "local_llm_benchmark").glob("*.py"))
    sources.update((ROOT / "tests").glob("test_ripple*.py"))
    sources.update([PROMPT, mini.SCHEMA, manifest, tokenizer, directory / "owner-scope.json",
                    directory / "profiles.json", directory / "metadata-before.json", directory / "tokenizer-binding.json", directory / "cli-identities.json"])
    sources.update(path for path in (directory / "upstream-source").rglob("*") if path.is_file())
    sources.update(path for path in Path(runtime).rglob("*") if path.is_file() and "__pycache__" not in path.parts)
    plan = {"schema_version": "ripple-technical-qualification-v2", "prepared_at": utc_now(),
            "runtime": metadata["runtime"], "mini_history_policy": stamp(), "executor_module": MODULE,
            "owner_scope": "Ripple first: technical preparation and bounded probes; no performance profile or full86-position comparison selected.",
            "trial_seconds": 3600, "maximum_model_requests": 15, "aggregate_token_cap": None,
            "automatic_retries": False, "failure_policy": "Stop after first failed boundary, preserve all results, no fallback or repeated trial.",
            "technical_output_exception": "Parity probe intentionally generates exactly one token and may end length; never scored for quality.",
            "trials": trials, "tokenizer": token, "identities": identities, "resource_gate": gate,
            "status_monitor_policy": "existing bounded60-second status transport tolerance; OS/service blockers remain fatal",
            "memory_policy": "Before and throughout each trial require macOS memory pressure level1; record swap baseline without treating historical swap as current pressure.",
            "sleep_policy": "Owned caffeinate plus independent parent timer and max(wall,monotonic) elapsed check after wake.",
            "python": sys.executable, "python_version": sys.version,
            "source_sha256": {str(path): sha(path) for path in sorted(sources)},
            "limitations": "Tiny nonce cycles and exact configured context/token usage; not full-window memory stress, text quality, arbitrary tools, compaction or full-suite qualification."}
    once(directory / "plan.json", plan)
    return {"directory": str(directory), "plan_sha256": sha(directory / "plan.json"), "trials": 5, "maximum_model_requests": 15}


def verify(directory: Path, digest: str):
    if sha(directory / "plan.json") != digest:raise ValueError("Ripple plan changed")
    plan = read(directory / "plan.json")
    if (plan["schema_version"] not in ("ripple-technical-qualification-v1","ripple-technical-qualification-v2") or plan["python_version"] != sys.version
            or plan["trial_seconds"] != 3600 or plan["maximum_model_requests"] != 15
            or [(t["kind"], t["maximum_model_requests"]) for t in plan["trials"]] != [("parity",1),("mini_json",2),("pi",4),("mirror",4),("vibe",4)]):
        raise ValueError("Ripple qualification scope changed")
    for name, expected in plan["source_sha256"].items():
        if sha(Path(name)) != expected:raise ValueError("Ripple source changed: "+name)
    if plan["schema_version"] == "ripple-technical-qualification-v2":
        if (plan["runtime"].get("version") not in OLLAMA_VERSIONS or plan["mini_history_policy"] != stamp()
                or plan["executor_module"] != MODULE or plan["automatic_retries"] is not False):
            raise ValueError("Ripple runtime or history policy changed")
        for i, t in enumerate(plan["trials"], 1):
            expected = condition(directory / "profiles.json", output=1 if i == 1 else CONTEXT-1)
            if (t["trial_id"] != f"r{i:02d}" or t["model"] != MODEL or t["condition"] != expected
                    or expected["candidate"]["ollama_version"] != plan["runtime"]["version"]):
                raise ValueError("Ripple probe binding changed")
    return plan


def mini_probe(*args):
    """Same read/finish as the previous successful Ripple qualification."""
    result = history_probe(*args)
    checks = result["checks"]
    emitted = checks.pop("nonempty_first_response_thinking")
    replayed = checks.pop("exact_thinking_replay_in_second_client_request")
    checks["exact_reasoning_replay_when_model_emits_reasoning"] = not emitted or replayed
    result["first_response_thinking_present"] = emitted
    result["qualified"] = all(checks.values())
    result["qualification_scope"] = "Read/finish with exact replay of any model-emitted reasoning."
    return result


@contextmanager
def configured_tools():
    old_session, old_configure, old_payload = base.ProfileSession, base.configure_cli, mini._request_payload
    def cli(run, harness, *args, **kwargs):
        binding, gateway = args[:2]
        original_overlay = base.external_protocol_overlay
        def overlay(protocol):
            value = copy.deepcopy(protocol)
            value.update(normal_wall_time_seconds=3600, provider_timeout_seconds=3600)
            value.pop("provider_profile", None)
            limits = binding.condition["limits"]
            for spec in value["harnesses"].values():
                spec.update(context_window=limits["num_ctx"], max_tokens_per_request=limits["num_predict"],
                            temperature=binding.profile["sampling"]["temperature"])
            value["condition_overlay"] = RippleSession(binding, origin=gateway.origin, deadline=gateway.deadline).stamp()
            return value
        base.external_protocol_overlay = overlay
        try:invocation = old_configure(run, harness, *args, **kwargs)
        finally:base.external_protocol_overlay = original_overlay
        if harness == "vibe":
            invocation["argv"][-1] += f"\nWorking directory: {run/'workspace'}\nRead this exact absolute path: {run/'workspace/probe.txt'}\nUse native read_file. Do not search or use a shell."
            (run / "invocation.json").rename(run / "invocation.initial.json")
            once(run / "invocation.json", invocation)
        return invocation
    def payload(record, messages, schema):
        messages = copy.deepcopy(messages)
        if not messages or messages[0]["role"] != "system":raise ValueError("Mini prompt missing")
        messages[0]["content"] = PROMPT.read_text().strip()
        return old_payload(record, messages, schema)
    base.ProfileSession, base.configure_cli, mini._request_payload = RippleSession, cli, payload
    try:yield
    finally:base.ProfileSession, base.configure_cli, mini._request_payload = old_session, old_configure, old_payload


def worker(directory: Path, digest: str, trial_id: str):
    plan = verify(directory, digest)
    trial = next(t for t in plan["trials"] if t["trial_id"] == trial_id)
    if trial["kind"] in ("pi", "mirror", "vibe") and cli_identity(trial["kind"]) != plan["identities"][trial["kind"]]:
        raise ValueError("Ripple CLI identity changed")
    output = directory / "trials" / trial_id
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    binding = RippleBinding(trial["condition"], registry_path=directory / "profiles.json")
    backend = base.Backend(output, deadline, binding.profile, plan["tokenizer"], trial["maximum_model_requests"])
    gateway = RippleGateway(binding, directory=output / "wire", backend=backend,
                            admission=ContextAdmission(backend.render, backend.count, context_tokens=CONTEXT), deadline=deadline)
    result = {"trial_id": trial_id, "kind": trial["kind"], "model": MODEL, "reasoning_control": "model_managed_no_switch", "qualified": False}
    try:
        with gateway, configured_tools():
            if trial["kind"] == "parity":
                import urllib.request
                request = urllib.request.Request(gateway.origin+"/api/chat", json.dumps({"model": MODEL,
                    "messages": [{"role": "user", "content": "Reply briefly: token parity probe."}], "stream": False}).encode(), {"Content-Type":"application/json"})
                with backend.opener.open(request, timeout=max(.001, deadline-time.monotonic())) as response:reply=json.load(response)
                result.update(qualified=reply.get("done") is True and reply.get("eval_count") == 1,
                              checks={"one_intentionally_limited_output_token": reply.get("eval_count") == 1})
            elif trial["kind"] == "mini_json":
                result.update(mini_probe(output, MODEL, trial["nonce"], gateway.origin))
            else:
                result.update(base.cli_probe(output, trial, binding, gateway, plan))
        if not result["qualified"]:raise ValueError("Technical acceptance conditions failed")
        result["status"] = "complete"
    except Exception as exc:
        result.update(status="technical_failure", qualified=False, error={"type":type(exc).__name__,"message":str(exc)})
    finally:
        result.update(model_requests=backend.generations, wire_requests=len(gateway.requests),
                      usage=[r.get("usage") for r in gateway.requests],
                      observed_thinking_characters=sum(r.get("observed_thinking_characters",0) for r in gateway.requests))
        once(output / "result.json", result)
    return 0 if result["qualified"] else 1


def execute(directory: Path, digest: str):
    with owner_pause_signals():
        return _execute(directory, digest)


def _execute(directory: Path, digest: str):
    plan = verify(directory, digest)
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True):
        raise ValueError("Commit the reviewed technical integration before live probes")
    if plan["schema_version"] != "ripple-technical-qualification-v2":
        raise ValueError("Historical Ripple probes are read-only")
    client = LocalClient(15)
    progress = {"status":"running", "plan_sha256":digest, "trials":[], "benchmark_task_generations":0}
    once(directory / "execution-started.json", {"at":utc_now(), "scope":"authorized technical Ripple probes only", "plan_sha256":digest,
        "source_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()})
    awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    try:
        for trial in plan["trials"]:
            verify(directory, digest)
            if (directory / "pause-after-trial.json").exists():
                raise KeyboardInterrupt("owner_requested_pause_between_technical_trials")
            progress["active_trial"] = {"trial_id":trial["trial_id"],"kind":trial["kind"],"stage":"resource_gate"}
            save(directory / "progress.json", progress)
            output = directory / "trials" / trial["trial_id"]
            output.mkdir(parents=True, exist_ok=False)
            once(output / "trial-starting.json", {"at":utc_now(), "kind":trial["kind"]})
            try:
                gate = base.run_resource_gate({"resource_gate":plan["resource_gate"],"runtime":plan["runtime"],
                        "deployment":{"name":MODEL,"digest":trial["condition"]["candidate"]["model_digest"]}}, client=client, process_reader=processes)
            except Exception as exc:
                once(output / "resource-gate-failure.json", {"type":type(exc).__name__,"message":str(exc),"evidence":getattr(exc,"evidence",None)})
                raise
            once(output / "resource-gate.json", gate)
            memory = host_memory(); once(output / "memory-before.json", memory)
            if memory["pressure_level"] != 1:raise ValueError("memory_pressure_before_trial:"+json.dumps(memory))
            clock_start, wall_start = time.monotonic(), time.time()
            monitor_status = StatusMonitor()
            def monitor():
                elapsed = max(time.monotonic()-clock_start, time.time()-wall_start)
                if elapsed >= 3600:raise TimeoutError("sleep_inclusive_whole_trial_deadline")
                if registered_services():raise ValueError("registered_foreign_consumer_service")
                mem = host_memory()
                if mem["pressure_level"] != 1:raise ValueError("memory_pressure_during_trial:"+json.dumps(mem))
                observed = monitor_status(client, MODEL, plan["resource_gate"]["blocking_process_rules"])
                with (output / "resource-monitor.jsonl").open("a") as handle:
                    handle.write(json.dumps({"at":utc_now(),"elapsed_seconds":elapsed,"memory":mem,"activity":observed})+"\n")
            watch = None
            progress["active_trial"]["stage"] = "bounded_worker"
            save(directory / "progress.json", progress)
            try:
                with base.tree_watchdog():
                    watch = base.workflow_watchdog.run_bounded([plan["python"],"-B","-m",MODULE,"worker",
                        "--directory",str(directory),"--plan-sha256",digest,"--trial",trial["trial_id"]],
                        output / "watchdog", seconds=3600, monitor=monitor)
            finally:
                progress["active_trial"]["stage"] = "cleanup_and_postflight"
                cleanup_client = LocalClient(120)
                before = cleanup_client.list_running_models()
                for model in before.get("models", []):
                    if model["name"] == MODEL and model["digest"] == trial["condition"]["candidate"]["model_digest"]:
                        cleanup_client.unload_model(MODEL)
                after = cleanup_client.list_running_models()
                once(output / "postflight.json", {"before":before,"after":after,"clean":not after.get("models")})
            result = read(output / "result.json") if (output / "result.json").exists() else {"trial_id":trial["trial_id"],"qualified":False,"status":"interrupted_inconclusive"}
            result.update(backend_empty=not after.get("models"),watchdog_passed=bool(watch and watch["cleanup_finished"] and not watch["timed_out"] and watch["monitor_error"] is None))
            progress["trials"].append(result)
            save(directory / "progress.json", progress)
            if not result["qualified"] or not result["backend_empty"] or not result["watchdog_passed"]:
                cause = (watch or {}).get("monitor_error") or result.get("error") or {
                    "status":result["status"], "backend_empty":result["backend_empty"],
                    "watchdog_passed":result["watchdog_passed"], "checks":result.get("checks")}
                raise ValueError("first_failed_technical_boundary: " + json.dumps(cause))
            progress.pop("active_trial", None)
        progress["status"] = "complete"
    except KeyboardInterrupt as exc:
        progress.update(status="stopped", stopped_at=utc_now(), error={"type":"OwnerPause","message":str(exc)})
    except Exception as exc:
        progress.update(status="stopped", stopped_at=utc_now(), error={"type":type(exc).__name__,"message":str(exc)})
    finally:
        awake.terminate(); awake.wait(timeout=5)
        save(directory / "progress.json", progress)
        once(directory / "stop-reason.json", {"status":progress["status"], "at":utc_now(),
            "underlying_error":progress.get("error"), "active_trial":progress.get("active_trial"),
            "completed_trials":len(progress["trials"]), "automatic_retry":False})
        once(directory / "execution-frozen.json", {"at":utc_now(),"plan_sha256":digest,
            "artifacts_sha256":{str(p.relative_to(directory)):sha(p) for p in sorted(directory.rglob('*')) if p.is_file() and p.name!='execution-frozen.json'}})
    return progress


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare","worker","execute"])
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--trial")
    parser.add_argument("--ollama-version", choices=OLLAMA_VERSIONS, default="0.40.17")
    args = parser.parse_args(argv)
    if args.command == "prepare":value=prepare(args.directory, ollama_version=args.ollama_version)
    elif args.command == "worker":return worker(args.directory,args.plan_sha256,args.trial)
    else:value=execute(args.directory,args.plan_sha256)
    print(json.dumps(value,indent=2))
    return 0 if value.get("status","complete") == "complete" else 1


if __name__ == "__main__":raise SystemExit(main())
