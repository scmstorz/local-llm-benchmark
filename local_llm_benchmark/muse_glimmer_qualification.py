"""Five sequential Muse Glimmer 1.5 DFlash2 probes with frozen inputs and no task generation.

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
from .core_profile import ProfileBinding as CoreBinding
from .qwen4_qualification import configured_tools as native_tools
from .core_profile_gateway import CoreProfileGateway
from .mini_reasoning_history import stamp
from .qwen_core_calibration_recovery import processes, registered_services
from .ripple_qualification import PROMPT, cli_identity, host_memory, mini_probe, read, sha
from .runner import utc_now
from .workflow_context import ArtifactTokenizer, ContextAdmission

ROOT = base.ROOT
MODEL = "muse-glimmer-1.5:latest"
DIGEST = "48d59e0e5f2db7772de3d77408f35ee67da3ee92d29a181ff4fed31e64c1e156"
VERSION = "0.40.25"
MODULE = "local_llm_benchmark.muse_glimmer_qualification"
CONTEXT = 131072
PROBES = ROOT / "results/agentic-studies/muse-glimmer-1.5-qualification-v0.1"
REFERENCE = "qwen3.8:27b-mlx"
PROFILE = {
    "profile_id": "muse-glimmer-1-5-mlx-nvfp4-xhigh-ollama04025-v1",
    "model": MODEL, "model_digest": DIGEST, "ollama_version": VERSION,
    "status": "owner_selected_subject_to_technical_admission",
    "think": "xhigh", "reasoning_control": "native_xhigh", "history_policy": "preserve_supplied",
    "renderer": "glimmer-1.5", "parser": "glimmer", "maximum_context_tokens": 1048576,
    "sampling": {"temperature": 1.0, "top_p": .95, "top_k": 64},
}
SCHEMA = "muse-glimmer-1.5-technical-qualification-v2"
TRIALS = [("parity", 1), ("mini_json", 2), ("pi", 4), ("mirror", 4), ("vibe", 4)]
CHANNEL_HINT = ('This is a JSON-only interface. Never send messages to "commentary" or give progress updates. '
                'Send exactly one visible message to "user" containing only the required JSON action.')
MINI_SYSTEMS = {"mini-coding": 6, "mini-log": 6, "mini-rollout": 2, "mini-supplier": 2}


def mini_interfaces():
    yield "mini-coding", PROMPT, mini.SCHEMA
    for system, name in (("mini-log", "mini-log-v0.5"), ("mini-rollout", "mini-multi-format-v0.1"),
                         ("mini-supplier", "mini-multi-format-v0.2")):
        config = read(ROOT / "tasks/agentic/track-b" / (name + ".json"))
        yield system, ROOT / config["system_prompt_path"], ROOT / config["action_schema_path"]


def channel_policy():
    return {"system_suffix": CHANNEL_HINT, "positions_by_system": dict(MINI_SYSTEMS),
            "response_repair": False,
            "interfaces": {system: {"prompt_sha256": sha(prompt), "schema_sha256": sha(schema)}
                           for system, prompt, schema in mini_interfaces()}}


class ProfileBinding(CoreBinding):
    """Disambiguate the visible recipient before rendering. Never rewrite a model response."""

    def prepare(self, payload, *, api):
        request, audit = super().prepare(payload, api=api)
        if api == "native" and request["model"] == MODEL and isinstance(request.get("format"), dict):
            for system, prompt, schema in mini_interfaces():
                if request["format"] != read(schema):
                    continue
                first = next(iter(request["messages"]), {})
                if (first.get("role") != "system" or first.get("content") != prompt.read_text().strip()
                        or request.get("tools")):
                    raise ValueError("Unexpected Mini system prompt or native tools")
                first["content"] += "\n\n" + CHANNEL_HINT
                audit["muse_mini_channel"] = system
                break
        return request, audit


def condition(registry, *, context=CONTEXT, output=CONTEXT-1, seed=42):
    value = profiles.condition(PROFILE["profile_id"], num_ctx=context, num_predict=output,
                               seed=seed, registry_path=registry)
    if (profiles.binding_sha256(value["candidate"]) != profiles.binding_sha256(PROFILE)
            or len(read(registry)["profiles"]) != 1 or context != CONTEXT or seed not in (42, 314159)
            or output not in (1, CONTEXT-1)):
        raise ValueError("Muse Glimmer 1.5 comparison controls changed")
    return value


def validate_deployment(value, *, registry, runtime, tag, show):
    proof = profiles.validate_deployment(value, registry_path=registry, runtime=runtime, tag=tag, show=show)
    info = show["model_info"]
    params = {name: float(number) for name, number in
              (s.split() for s in show["parameters"].splitlines() if s.strip())}
    if (info.get("muse_glimmer.context_length") != PROFILE["maximum_context_tokens"]
            or info.get("general.architecture") != "muse_glimmer"
            or show["details"].get("format") != "safetensors"
            or show["details"].get("runner") != "mlx" or show["details"].get("quantization_level") != "nvfp4"
            or params != PROFILE["sampling"] or proof["requested_think"] != "xhigh"):
        raise ValueError("Muse Glimmer 1.5 deployment or sampling mismatch")
    return proof


def tokenizer_files():
    models = Path.home() / ".ollama/models"
    manifest = models / "manifests/registry.ollama.ai/library" / MODEL.replace(":", "/")
    obj = read(manifest)

    def blob(ref):
        path = models / "blobs" / ref["digest"].replace(":", "-")
        if "sha256:" + sha(path) != ref["digest"]:
            raise ValueError("Ollama blob hash differs")
        return path

    config = blob(obj["config"])
    tok, = [l for l in obj["layers"] if l.get("name") == "tokenizer.json"]
    upstream, = [l for l in obj["layers"] if l["mediaType"] == "application/vnd.docker.distribution.manifest.v2+json"]
    if (upstream["digest"] != "sha256:" + DIGEST
            or tok["digest"] != "sha256:c9dbee66967b58f31a7c27f723c3760da3526ccd0427578e8905b0abb0031c4d"
            or read(config).get("draft", {}).get("architecture") != "DFlash2DraftModel"):
        raise ValueError("Unexpected Muse Glimmer 1.5 manifest or draft model")
    selected = read(blob(upstream))
    if selected["config"] != obj["config"] or tok not in selected["layers"]:
        raise ValueError("Selected MLX manifest and local tokenizer disagree")
    return manifest, config, blob(tok)


def prepare(directory: Path):
    directory = directory.resolve()
    if not directory.is_relative_to(PROBES) or (directory / "plan.json").exists():
        raise ValueError("A fresh Muse Glimmer 1.5 preparation is required")
    auth = read(directory / "owner-scope.json")
    if (auth.get("technical_preparation_and_short_probes_authorized") is not True
            or auth.get("model_digest") != DIGEST or auth.get("think") != "xhigh"
            or auth.get("mini_channel_policy") != channel_policy()):
        raise ValueError("Muse Glimmer 1.5 technical scope changed")
    client = LocalClient(15)
    metadata = {"runtime": client.version(), "models": client.list_models(),
                "running": client.list_running_models(), "show": client.show_model(MODEL)}
    tag = next(m for m in metadata["models"]["models"] if m["name"] == MODEL)
    once(directory / "profiles.json", {"schema_version": "model-starting-profiles-v2", "profiles": [PROFILE]})
    once(directory / "metadata-before.json", metadata)
    manifest, config, tokenizer = tokenizer_files()
    original = read(ROOT / "results/agentic-studies/profiled-core-comparison-v0.1/preparation-20261126T173838Z/plan.json")
    runtime = original["tokenizers"][REFERENCE]["runtime"]
    token = {"kind": "artifact_json", "manifest": str(manifest), "manifest_sha256": sha(manifest),
             "path": str(tokenizer), "sha256": sha(tokenizer), "runtime": runtime}
    # Validate that the exact tokenizer loads offline, without loading weights.
    sys.path.insert(0, runtime)
    try:
        counter = ArtifactTokenizer(tokenizer, token["sha256"])
    finally:
        sys.path.pop(0)
    once(directory / "tokenizer-binding.json", {**token, "offline_smoke_count": counter("Muse Glimmer 1.5 tokenization probe.")})
    identities = {h: cli_identity(h) for h in ("mirror", "vibe", "pi")}
    once(directory / "cli-identities.json", identities)
    trials = []
    for kind, maximum in TRIALS:
        c = condition(directory / "profiles.json", output=1 if kind == "parity" else CONTEXT-1)
        validate_deployment(c, registry=directory / "profiles.json", runtime=metadata["runtime"], tag=tag, show=metadata["show"])
        trials.append({"trial_id": f"g{len(trials)+1:02d}", "kind": kind, "model": MODEL, "condition": c,
                       "maximum_model_requests": maximum, "nonce": None if kind == "parity" else "QUAL-"+secrets.token_hex(12)})
    gate = read(ROOT / "results/agentic-studies/comprehensive-comparison-v0.1/preparation-20261130/study-v0.1/plan.json")["resource_gate"]
    sources = set((ROOT / "local_llm_benchmark").glob("*.py"))
    sources.update((ROOT / "tests").glob("test_muse_glimmer*.py"))
    sources.update([PROMPT, mini.SCHEMA, manifest, config, tokenizer, directory / "owner-scope.json",
                    directory / "profiles.json", directory / "metadata-before.json", directory / "tokenizer-binding.json", directory / "cli-identities.json"])
    sources.update(path for path in Path(runtime).rglob("*") if path.is_file() and "__pycache__" not in path.parts)
    plan = {"schema_version": SCHEMA, "prepared_at": utc_now(),
            "runtime": metadata["runtime"], "mini_history_policy": stamp(), "executor_module": MODULE,
            "mini_channel_policy": channel_policy(),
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
    if sha(directory / "plan.json") != digest:raise ValueError("Muse Glimmer 1.5 plan changed")
    plan = read(directory / "plan.json")
    if (plan["schema_version"] != SCHEMA or plan["python_version"] != sys.version
            or plan["trial_seconds"] != 3600 or plan["maximum_model_requests"] != 15
            or [(t["kind"], t["maximum_model_requests"]) for t in plan["trials"]] != TRIALS):
        raise ValueError("Muse Glimmer 1.5 qualification scope changed")
    for name, expected in plan["source_sha256"].items():
        if sha(Path(name)) != expected:raise ValueError("Muse Glimmer 1.5 source changed: "+name)
    if (plan["runtime"].get("version") != VERSION or plan["aggregate_token_cap"] is not None or plan["mini_history_policy"] != stamp()
            or plan["mini_channel_policy"] != channel_policy()
            or plan["executor_module"] != MODULE or plan["automatic_retries"] is not False):
        raise ValueError("Muse Glimmer 1.5 runtime or history policy changed")
    for i, t in enumerate(plan["trials"], 1):
        expected = condition(directory / "profiles.json", output=1 if i == 1 else CONTEXT-1)
        if (t["trial_id"] != f"g{i:02d}" or t["model"] != MODEL or t["condition"] != expected
                or expected["candidate"]["ollama_version"] != plan["runtime"]["version"]):
            raise ValueError("Muse Glimmer 1.5 probe binding changed")
    return plan


def worker(directory: Path, digest: str, trial_id: str):
    plan = verify(directory, digest)
    trial = next(t for t in plan["trials"] if t["trial_id"] == trial_id)
    if trial["kind"] in ("pi", "mirror", "vibe") and cli_identity(trial["kind"]) != plan["identities"][trial["kind"]]:
        raise ValueError("Muse Glimmer 1.5 CLI identity changed")
    output = directory / "trials" / trial_id
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    binding = ProfileBinding(trial["condition"], registry_path=directory / "profiles.json")
    backend = base.Backend(output, deadline, binding.profile, plan["tokenizer"], trial["maximum_model_requests"])
    gateway = CoreProfileGateway(binding, directory=output / "wire", backend=backend,
                            admission=ContextAdmission(backend.render, backend.count, context_tokens=CONTEXT), deadline=deadline)
    result = {"trial_id": trial_id, "kind": trial["kind"], "model": MODEL, "reasoning_control": "native_xhigh", "qualified": False}
    try:
        with gateway, native_tools():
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
    client = LocalClient(15)
    progress = {"status":"running", "plan_sha256":digest, "trials":[], "benchmark_task_generations":0}
    once(directory / "execution-started.json", {"at":utc_now(), "scope":"authorized technical Muse Glimmer 1.5 probes only", "plan_sha256":digest,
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
        parser.error("Private Muse Glimmer 1.5 qualification required")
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
