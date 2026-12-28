"""Five sequential Cascade 3 GGUF probes with frozen inputs and no task generation.

Uses the same technical boundaries, bounded execution and cleanup as the
Ripple round. Keep historical controller files byte-identical.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

from . import core_live_qualification as base
from . import core_qualification_followup as mini
from . import core_model_profiles as profiles
from .calibration_run import LocalClient, once, save
from .comprehensive_qualification_monitor import StatusMonitor
from .comprehensive_study_executor import owner_pause_signals
from .core_profile import ProfileBinding
from .qwen4_qualification import configured_tools
from .comprehensive_runtime import SixProfileBackend, gguf_metadata_prefix
from .core_profile_gateway import CoreProfileGateway
from .mini_reasoning_history import stamp
from .qwen_core_calibration_recovery import processes, registered_services
from .ripple_qualification import PROMPT, cli_identity, host_memory, mini_probe, read, sha
from .runner import utc_now
from .workflow_context import ContextAdmission

ROOT = base.ROOT
MODEL = "robit/nemotron-labs-cascade-3-30b-a3b:q8_0"
DIGEST = "ab9bc5828a249d63a47169b906d5c8ba84cb71b253265394259916ff0c3506de"
VERSION = "0.40.25"
MODULE = "local_llm_benchmark.cascade_qualification"
CONTEXT = 131072
PROBES = ROOT / "results/agentic-studies/cascade-3-qualification-v0.1"
REFERENCE = "qwen3.8:27b-mlx"
PROFILE = {
    "profile_id": "cascade-3-30b-a3b-q8-0-thinking-ollama04025-v1",
    "model": MODEL, "model_digest": DIGEST, "ollama_version": VERSION,
    "status": "owner_selected_subject_to_technical_admission",
    "think": True, "reasoning_control": "native_boolean_true", "history_policy": "preserve_supplied",
    "renderer": "nemotron-3-nano", "parser": "nemotron-3-nano", "maximum_context_tokens": 1048576,
    "sampling": {"temperature": 1.0, "top_p": .95},
}
SCHEMA = "cascade-3-technical-qualification-v1"
TRIALS = [("parity", 1), ("mini_json", 2), ("pi", 4), ("mirror", 4), ("vibe", 4)]


def condition(registry, *, context=CONTEXT, output=CONTEXT-1, seed=42):
    value = profiles.condition(PROFILE["profile_id"], num_ctx=context, num_predict=output,
                               seed=seed, registry_path=registry)
    if (profiles.binding_sha256(value["candidate"]) != profiles.binding_sha256(PROFILE)
            or len(read(registry)["profiles"]) != 1 or context != CONTEXT or seed not in (42, 314159)
            or output not in (1, CONTEXT-1)):
        raise ValueError("Cascade 3 comparison controls changed")
    return value


def validate_deployment(value, *, registry, runtime, tag, show):
    proof = profiles.validate_deployment(value, registry_path=registry, runtime=runtime, tag=tag, show=show)
    info = show["model_info"]
    params = [line.split(maxsplit=1) for line in show["parameters"].splitlines() if line.strip()]
    options = {k:float(v) for k,v in params if k != "stop"}
    if (info.get("nemotron_h_moe.context_length") != PROFILE["maximum_context_tokens"]
            or info.get("general.architecture") != "nemotron_h_moe"
            or show["details"].get("runner") != "llamacpp"
            or show["details"].get("format") != "gguf"
            or show["details"].get("quantization_level") != "Q8_0"
            or options != {**PROFILE["sampling"],"num_ctx":PROFILE["maximum_context_tokens"]}
            or [json.loads(v) for k,v in params if k == "stop"] != ["</s>", "<|im_end|>"]
            or proof["requested_think"] is not True or show["thinking"]["default"] is not True):
        raise ValueError("Cascade 3 deployment or sampling mismatch")
    return proof


def tokenizer_files():
    """Bind the registry manifest and the exact GGUF metadata read by the running tokenizer."""
    models = Path.home() / ".ollama/models"
    manifest = models / "manifests/registry.ollama.ai" / MODEL.replace(":", "/")
    obj = read(manifest)
    upstream = models / "blobs" / ("sha256-" + DIGEST)
    if sha(upstream) != DIGEST:
        raise ValueError("Cascade 3 upstream manifest changed")
    remote = read(upstream)
    if (obj["layers"][-1]["digest"] != "sha256:"+DIGEST or remote["config"] != obj["config"]
            or remote["layers"] != obj["layers"][:-1]):
        raise ValueError("Unexpected Cascade 3 manifest")
    files = [manifest, upstream]
    for entry in [obj["config"], *remote["layers"]]:
        path = models / "blobs" / entry["digest"].replace(":", "-")
        if path.stat().st_size != entry["size"]:
            raise ValueError("GGUF or metadata size mismatch")
        if entry["mediaType"] == "application/vnd.ollama.image.model":
            blob, declared = path, entry["digest"]
        else:
            if "sha256:"+sha(path) != entry["digest"]:
                raise ValueError("Ollama metadata hash mismatch")
            files.append(path)
    prefix = gguf_metadata_prefix(blob)
    if (declared != "sha256:3acf218492a7f8c967ad49c2fbbe7379f707f52cb397deb1c25ee6261bea2bf9"
            or prefix["metadata_prefix_sha256"] != "d43650a93a0692abb583dff62ccbe54089a9dce3705d74f05d285af6cf4d968f"):
        raise ValueError("Cascade 3 GGUF metadata drift")
    return files, {"kind":"gguf_runner","manifest":str(manifest),"manifest_sha256":sha(manifest),
        "model_blob":str(blob),"model_blob_declared_digest":declared,"model_bytes":blob.stat().st_size,
        "metadata_prefix":prefix}


def verify_tokenizer(token):
    import hashlib
    prefix = token["metadata_prefix"]
    blob = Path(token["model_blob"])
    with blob.open("rb") as stream:
        digest = hashlib.sha256(stream.read(prefix["metadata_prefix_bytes"])).hexdigest()
    if blob.stat().st_size != token["model_bytes"] or digest != prefix["metadata_prefix_sha256"]:
        raise ValueError("Cascade 3 GGUF changed")


def prepare(directory: Path):
    directory = directory.resolve()
    if not directory.is_relative_to(PROBES) or (directory / "plan.json").exists():
        raise ValueError("A fresh Cascade 3 preparation is required")
    auth = read(directory / "owner-scope.json")
    if (auth.get("technical_preparation_and_short_probes_authorized") is not True
            or auth.get("model_digest") != DIGEST or auth.get("think") is not True
            or auth.get("model") != MODEL or auth.get("sampling") != PROFILE["sampling"]
            or auth.get("context_tokens_per_request") != CONTEXT or auth.get("trial_seconds") != 3600):
        raise ValueError("Cascade 3 technical scope changed")
    client = LocalClient(15)
    metadata = {"runtime": client.version(), "models": client.list_models(),
                "running": client.list_running_models(), "show": client.show_model(MODEL)}
    tag = next(m for m in metadata["models"]["models"] if m["name"] == MODEL)
    once(directory / "profiles.json", {"schema_version": "model-starting-profiles-v2", "profiles": [PROFILE]})
    once(directory / "metadata-before.json", metadata)
    files, token = tokenizer_files()
    once(directory / "tokenizer-binding.json", token)
    identities = {h: cli_identity(h) for h in ("mirror", "vibe", "pi")}
    once(directory / "cli-identities.json", identities)
    trials = []
    for kind, maximum in TRIALS:
        c = condition(directory / "profiles.json", output=1 if kind == "parity" else CONTEXT-1)
        validate_deployment(c, registry=directory / "profiles.json", runtime=metadata["runtime"], tag=tag, show=metadata["show"])
        trials.append({"trial_id": f"c{len(trials)+1:02d}", "kind": kind, "model": MODEL, "condition": c,
                       "maximum_model_requests": maximum, "nonce": None if kind == "parity" else "QUAL-"+secrets.token_hex(12)})
    gate = read(ROOT / "results/agentic-studies/comprehensive-comparison-v0.1/preparation-20261130/study-v0.1/plan.json")["resource_gate"]
    sources = set((ROOT / "local_llm_benchmark").glob("*.py"))
    sources.update((ROOT / "tests").glob("test_cascade*.py"))
    sources.update([PROMPT, mini.SCHEMA, *files, directory / "owner-scope.json",
                    directory / "profiles.json", directory / "metadata-before.json", directory / "tokenizer-binding.json", directory / "cli-identities.json"])
    sources.add(ROOT / "docs/cascade-3-suite-v0.1.md")
    plan = {"schema_version": SCHEMA, "prepared_at": utc_now(),
            "runtime": metadata["runtime"], "mini_history_policy": stamp(), "executor_module": MODULE,
            "owner_scope": "Technical probes only. Performance measurements require separate admission.",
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
    if sha(directory / "plan.json") != digest:raise ValueError("Cascade 3 plan changed")
    plan = read(directory / "plan.json")
    if (plan["schema_version"] != SCHEMA or plan["python_version"] != sys.version
            or plan["trial_seconds"] != 3600 or plan["maximum_model_requests"] != 15
            or [(t["kind"], t["maximum_model_requests"]) for t in plan["trials"]] != TRIALS):
        raise ValueError("Cascade 3 qualification scope changed")
    for name, expected in plan["source_sha256"].items():
        if sha(Path(name)) != expected:raise ValueError("Cascade 3 source changed: "+name)
    if plan["schema_version"] == SCHEMA:
        if (plan["runtime"].get("version") != VERSION or plan["mini_history_policy"] != stamp()
                or plan["executor_module"] != MODULE or plan["automatic_retries"] is not False):
            raise ValueError("Cascade 3 runtime or history policy changed")
        for i, t in enumerate(plan["trials"], 1):
            expected = condition(directory / "profiles.json", output=1 if i == 1 else CONTEXT-1)
            if (t["trial_id"] != f"c{i:02d}" or t["model"] != MODEL or t["condition"] != expected
                    or expected["candidate"]["ollama_version"] != plan["runtime"]["version"]):
                raise ValueError("Cascade 3 probe binding changed")
    verify_tokenizer(plan["tokenizer"])
    return plan


def worker(directory: Path, digest: str, trial_id: str):
    plan = verify(directory, digest)
    trial = next(t for t in plan["trials"] if t["trial_id"] == trial_id)
    if trial["kind"] in ("pi", "mirror", "vibe") and cli_identity(trial["kind"]) != plan["identities"][trial["kind"]]:
        raise ValueError("Cascade 3 CLI identity changed")
    output = directory / "trials" / trial_id
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    binding = ProfileBinding(trial["condition"], registry_path=directory / "profiles.json")
    backend = SixProfileBackend(output, deadline, binding.profile, plan["tokenizer"], trial["maximum_model_requests"])
    gateway = CoreProfileGateway(binding, directory=output / "wire", backend=backend,
                            admission=ContextAdmission(backend.render, backend.count, context_tokens=CONTEXT), deadline=deadline)
    result = {"trial_id": trial_id, "kind": trial["kind"], "model": MODEL, "reasoning_control": "native_boolean_true", "qualified": False}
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
    if plan["schema_version"] != SCHEMA:
        raise ValueError("Historical Cascade 3 probes are read-only")
    client = LocalClient(15)
    progress = {"status":"running", "plan_sha256":digest, "trials":[], "benchmark_task_generations":0}
    once(directory / "execution-started.json", {"at":utc_now(), "scope":"authorized technical Cascade 3 probes only", "plan_sha256":digest,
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "worker", "execute", "verify"])
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--trial")
    a = parser.parse_args()
    directory = a.directory.resolve()
    if not directory.is_relative_to(PROBES):
        parser.error("Private Cascade 3 qualification required")
    if a.command == "prepare":
        value = prepare(directory)
    elif a.command == "worker":
        return worker(directory, a.plan_sha256, a.trial)
    elif a.command == "verify":
        value = {"trials": len(verify(directory, a.plan_sha256)["trials"])}
    else:
        progress = execute(directory, a.plan_sha256)
        value = {"status": progress["status"], "trials": len(progress["trials"]), "error": progress.get("error")}
    print(json.dumps(value, indent=2))
    return 0 if value.get("status", "complete") == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
