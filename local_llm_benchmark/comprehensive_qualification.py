"""Owner-authorized, bounded Gemma/Lightning/Ornith interface qualification.

Three one-token context-parity probes and twelve read/return cycles. No core
task answers, quality scoring, automatic retry, or large comparison execution.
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
import sys
import time

from . import core_live_qualification as base
from . import core_qualification_followup as mini
from .calibration_run import LocalClient, once
from .comprehensive_comparison import CORE, MODELS, read
from .comprehensive_runtime import SixProfileBinding, SixProfileBackend, gguf_metadata_prefix
from .core_model_profiles import condition, validate_deployment
from .core_profile_gateway import CoreProfileGateway
from .runner import utc_now
from .workflow_context import ContextAdmission

ROOT = base.ROOT
MODULE = "local_llm_benchmark.comprehensive_qualification"
NEW_MODELS = (MODELS[1], MODELS[4], MODELS[5])
PROMPT = ROOT / "tasks/coding/track-b/prompts/mini-system-v0.3.txt"


def verify(directory, digest):
    if base.sha(directory / "plan.json") != digest:
        raise ValueError("Qualification plan changed")
    plan = read(directory / "plan.json")
    if (plan["schema_version"] != "comprehensive-qualification-v1" or plan["python_version"] != sys.version
            or plan["trial_seconds"] != 3600 or plan["maximum_model_requests"] != 45
            or len(plan["trials"]) != 15):
        raise ValueError("Qualification scope/runtime changed")
    expected = {(m, kind) for m in NEW_MODELS for kind in ("parity", "mini_json", "pi", "mirror", "vibe")}
    if {(t["model"], t["kind"]) for t in plan["trials"]} != expected:
        raise ValueError("Qualification model/interface matrix changed")
    for name, digest in plan["source_sha256"].items():
        if base.sha(name) != digest:
            raise ValueError("Qualification dependency changed: " + name)
    for binding in plan["tokenizers"].values():
        if binding["kind"] == "gguf_runner":
            prefix = binding["metadata_prefix"]
            with Path(binding["model_blob"]).open("rb") as stream:
                if hashlib.sha256(stream.read(prefix["metadata_prefix_bytes"])).hexdigest() != prefix["metadata_prefix_sha256"]:
                    raise ValueError("GGUF metadata changed")
    return plan


def tokenizer_bindings(profiles):
    previous = read(ROOT / CORE / "plan.json")["tokenizers"]
    result = copy.deepcopy(previous)
    runtime = next(b["runtime"] for b in previous.values() if b["kind"] == "artifact_json")
    for profile in profiles:
        if profile["model"] in result:
            continue
        name, tag = profile["model"].split(":")
        manifest = Path.home() / ".ollama/models/manifests/registry.ollama.ai/library" / name / tag
        data = read(manifest)
        common = {"manifest": str(manifest), "manifest_sha256": base.sha(manifest)}
        layer = next((x for x in data["layers"] if x.get("name") == "tokenizer.json"), None)
        if layer:
            path = Path.home() / ".ollama/models/blobs" / layer["digest"].replace(":", "-")
            digest = base.sha(path)
            if digest != layer["digest"].split(":")[1]:
                raise ValueError("Tokenizer artifact changed")
            result[profile["model"]] = {**common, "kind": "artifact_json", "path": str(path), "sha256": digest, "runtime": runtime}
        else:
            layer = next(x for x in data["layers"] if x["mediaType"] == "application/vnd.ollama.image.model")
            path = Path.home() / ".ollama/models/blobs" / layer["digest"].replace(":", "-")
            result[profile["model"]] = {**common, "kind": "gguf_runner", "model_blob": str(path),
                "model_blob_declared_digest": layer["digest"], "metadata_prefix": gguf_metadata_prefix(path),
                "note": "Metadata prefix and manifest pinned; weight tensors not rehashed. Live digest, runner identity and actual usage/tokenizer parity required."}
    return result


def prepare(directory, program, owner_authorization):
    directory = directory.resolve()
    if directory.exists() or not directory.is_relative_to(ROOT / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("A fresh private preparation directory is required")
    auth = read(owner_authorization)
    if auth.get("technical_integration_and_bounded_probes_authorized") is not True:
        raise ValueError("Owner technical authorization required")
    if base.sha(program / "profiles.json") != auth["profile_registry_sha256"]:
        raise ValueError("Owner selected profiles differ")
    frozen = read(program / "preparation-frozen.json")
    from .core_comparison_report import verify_hashes
    verify_hashes(program, frozen["artifacts_sha256"])
    for path, digest in frozen["inputs_sha256"].items():
        if base.sha(path) != digest:
            raise ValueError("Prior preparation input changed")
    profiles = read(program / "profiles.json")
    tokenizers = tokenizer_bindings(profiles["profiles"])
    client = LocalClient(15)
    metadata = {"version": client.version(), "models": client.list_models(), "running": client.list_running_models(),
                "shows": {p["model"]: client.show_model(p["model"]) for p in profiles["profiles"]}}
    directory.mkdir(parents=True)
    once(directory / "metadata-before.json", metadata)
    once(directory / "profiles.json", profiles)
    once(directory / "tokenizer-bindings.json", tokenizers)
    identities = read(ROOT / CORE / "cli-identities.json")
    # Re-read actual installed identities; no CLI inference is involved.
    actual = {h: base.runtime_identity(ROOT, h, condition="v0.3") for h in ("mirror", "vibe")}
    from .pi_v03_adapter import load_pi_v03_harness
    pi = load_pi_v03_harness(ROOT)
    actual["pi"] = {"binary": str(pi["binary"].resolve()), "version": pi["observed_version"], "node_version": pi["node_version"]}
    if actual != identities:
        raise ValueError("Installed CLI identity changed")
    once(directory / "cli-identities.json", actual)
    trials = []
    for kind in ("parity", "mini_json", "pi", "mirror", "vibe"):
        for model in NEW_MODELS:
            profile = next(p for p in profiles["profiles"] if p["model"] == model)
            value = condition(profile["profile_id"], num_ctx=131072, num_predict=1 if kind == "parity" else 131071,
                              seed=42, registry_path=directory / "profiles.json")
            tag = next(t for t in metadata["models"]["models"] if t["name"] == model)
            validate_deployment(value, tag=tag, runtime=metadata["version"], show=metadata["shows"][model],
                                registry_path=directory / "profiles.json")
            trials.append({"trial_id": f"t{len(trials)+1:02d}", "kind": kind, "model": model, "condition": value,
                           "maximum_model_requests": 1 if kind == "parity" else 2 if kind == "mini_json" else 4,
                           "nonce": None if kind == "parity" else "QUAL-" + secrets.token_hex(12)})
    sources = set((ROOT / "local_llm_benchmark").glob("*.py"))
    sources.update((ROOT / "tests").glob("test_comprehensive*.py"))
    sources.update([PROMPT, mini.SCHEMA, ROOT / "docs/comprehensive-qualification-v0.1.md", owner_authorization, program / "preparation-frozen.json", directory / "profiles.json",
                    directory / "metadata-before.json", directory / "tokenizer-bindings.json", directory / "cli-identities.json"])
    for tokenizer in tokenizers.values():
        sources.add(Path(tokenizer["manifest"]))
        if tokenizer["kind"] == "artifact_json":
            sources.add(Path(tokenizer["path"]))
    sources.update(Path(name) for name in read(ROOT / CORE / "plan.json")["source_sha256"])
    plan = {"schema_version": "comprehensive-qualification-v1", "prepared_at": utc_now(),
            "authorization": "Owner ja,mach confirms six starting profiles and technical integration/bounded probes. No large399-position execution.",
            "owner_authorization_sha256": base.sha(owner_authorization), "trials": trials,
            "maximum_model_requests": sum(t["maximum_model_requests"] for t in trials),
            "maximum_active_safety_seconds": len(trials) * 3600, "trial_seconds": 3600,
            "aggregate_token_cap": None, "automatic_retries": False,
            "tokenizers": tokenizers, "identities": actual,
            "resource_gate": read(ROOT / CORE / "plan.json")["resource_gate"],
            "python": sys.executable, "python_version": sys.version,
            "source_sha256": {str(p): base.sha(p) for p in sorted(sources)},
            "technical_output_exception": "Three one-token parity probes intentionally may end length, never quality-scored.",
            "probe": "Existing Mini system prompt/schema/parser/read+finish cycle; real read-only Pi/Mirror/Vibe native tools and fresh hidden file nonce. Explicit absolute Vibe file hint matches qualified prior condition. No task answers.",
            "failure_policy": "Stop at first failed boundary. Preserve all artifacts; no automatic retry, profile fallback or repeat of successful probes.",
            "limitations": "Tiny tool cycles and exact131072 residency/usage parity, not full-window memory stress, every production tool, compaction or task quality."}
    once(directory / "plan.json", plan)
    return {"directory": str(directory), "plan_sha256": base.sha(directory / "plan.json"),
            "trials": len(trials), "maximum_model_requests": plan["maximum_model_requests"]}


@contextmanager
def configured():
    old = base.MODULE, base.verify, base.ProfileBinding, base.Backend, base.configure_cli, mini._request_payload
    original_configure, original_payload = base.configure_cli, mini._request_payload
    def cli(run, harness, *args, **kwargs):
        invocation = original_configure(run, harness, *args, **kwargs)
        if harness == "vibe":
            invocation["argv"][-1] += f"\nWorking directory: {run/'workspace'}\nRead this exact absolute path: {run/'workspace/probe.txt'}\nUse native read_file. Do not search or use a shell."
            (run / "invocation.json").rename(run / "invocation.initial.json")
            once(run / "invocation.json", invocation)
        return invocation
    def payload(record, messages, schema):
        if not messages or messages[0]["role"] != "system":
            raise ValueError("Missing Mini system prompt")
        messages[0]["content"] = PROMPT.read_text().strip()
        return original_payload(record, messages, schema)
    base.MODULE, base.verify, base.ProfileBinding, base.Backend = MODULE, verify, SixProfileBinding, SixProfileBackend
    base.configure_cli, mini._request_payload = cli, payload
    try:
        yield
    finally:
        base.MODULE, base.verify, base.ProfileBinding, base.Backend, base.configure_cli, mini._request_payload = old


def worker(directory, digest, trial_id):
    with configured():
        plan = verify(directory, digest)
        trial = next(t for t in plan["trials"] if t["trial_id"] == trial_id)
        if trial["kind"] != "mini_json":
            return base.worker(directory, digest, trial_id)
        output = directory / "trials" / trial_id
        deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
        binding = SixProfileBinding(trial["condition"], registry_path=directory / "profiles.json")
        backend = SixProfileBackend(output, deadline, binding.profile, plan["tokenizers"][trial["model"]], 2)
        gateway = CoreProfileGateway(binding, directory=output / "wire", backend=backend,
                   admission=ContextAdmission(backend.render, backend.count, context_tokens=131072), deadline=deadline)
        result = {"trial_id": trial_id, "kind": "mini_json", "model": trial["model"], "think": binding.profile["think"]}
        try:
            with gateway:
                result.update(mini.mini_probe(output, trial["model"], trial["nonce"], gateway.origin))
            if len(gateway.requests) != 2 or any(r["status"] != "complete" for r in gateway.requests):
                raise ValueError("Incomplete Mini requests")
            result["status"] = "complete"
        except Exception as exc:
            result.update(status="technical_failure", qualified=False, error={"type": type(exc).__name__, "message": str(exc)})
        finally:
            result.update(model_requests=backend.generations, wire_requests=len(gateway.requests),
                          usage=[r.get("usage") for r in gateway.requests],
                          observed_thinking_characters=sum(r.get("observed_thinking_characters", 0) for r in gateway.requests))
            once(output / "result.json", result)
        return 0 if result["status"] == "complete" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "worker", "execute"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--program", type=Path)
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--trial")
    args = parser.parse_args(argv)
    if args.command == "prepare":
        result = prepare(args.directory, args.program, args.authorization)
    elif args.command == "worker":
        return worker(args.directory, args.plan_sha256, args.trial)
    else:
        with configured():
            result = base.execute(args.directory, args.plan_sha256)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status", "complete") == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
