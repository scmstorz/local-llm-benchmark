"""Prospective repository cases, isolated from the historical coding protocols."""
from __future__ import annotations

import argparse
from contextlib import contextmanager, ExitStack, nullcontext
import fcntl
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time
from unittest.mock import patch

from . import core_model_profiles as profiles
from . import external_cli, mini_v03_adapter as mini, pi_v03_adapter as pi
from . import flint_suite_runtime as flint, mini_reasoning_history as history
from . import muse_glimmer_qualification as muse, opencode as oc, opencode_smoke as smoke
from . import repository_tools as repo
from .calibration_run import LocalClient, once, save
from .core_comparison_cells import (CellLimit, coding_containment, dispatch, outcome, native_test_runtime,
                                    test_runtime_selection, sandbox_metadata_probe)
from .core_comparison_transport import DeadlineAwareGateway, _SYSTEM
from .core_profile import ProfileBinding, ProfileSession, activate
from .flint_qualification import cli_identity
from .opencode import ROOT, require
from .runner import git_commit, load_json, sha256_file, utc_now
from .workflow_context import ContextAdmission, ContextExhausted

MODULE = "local_llm_benchmark.coding_harness_study"
STUDY = ROOT / "results/agentic-studies/opencode-comparison-v0.5"
MODELS = (muse.MODEL, "inkling-2-mini:26b-a5b-nvfp4", muse.REFERENCE, flint.MODEL)
SYSTEMS = ("opencode", "mini-coding", "pi-coding", "mirror", "vibe")
SEEDS = (42, 314159)
GUARD = 10000


def registry():
    prior = load_json(ROOT / "models/core-comparison-profiles-v0.2.json")["profiles"]
    prior += load_json(flint.REGISTRY)["profiles"]
    current = [muse.PROFILE]
    for model in MODELS[1:]:
        p, = [p for p in prior if p["model"] == model]
        current.append({**p, "ollama_version": muse.VERSION,
                        "profile_id": p["profile_id"] + "-repository-04025"})
    require([p["think"] for p in current] == ["xhigh", "max", "xhigh", True], "Thinking drift")
    return {"schema_version": "model-starting-profiles-v2", "profiles": current}


def cases():
    rows = load_json(oc.PACK)["task_subset"]
    require(len(rows) == len({r["case_id"] for r in rows}) == 3, "Case count drift")
    for row in rows:
        oc.policy(oc.definition(Path(row["case_path"])))
    return [{k: row[k] for k in ("case_id", "case_path")} for row in rows]


@contextmanager
def repository_cases():
    """Only replace the current worker's task selection after normal kernel validation."""
    selected = cases()
    with ExitStack() as stack:
        for module, name in [(mini, "load_mini_v03_harness"), (pi, "load_pi_v03_harness")]:
            def adapted(*args, original=getattr(module, name), is_mini=module is mini, **kwargs):
                loaded = original(*args, **kwargs)
                prompt = repo.MINI_PROMPT if is_mini else repo.PI_PROMPT
                updated = {**loaded, "system_prompt": prompt.read_text().strip(), "system_prompt_path": prompt,
                           "protocol": {**loaded["protocol"], "task_subset": selected,
                                        "repository_tools": repo.VERSION}}
                if is_mini:
                    updated.update(action_schema_path=repo.MINI_SCHEMA, action_schema=load_json(repo.MINI_SCHEMA))
                return updated
            stack.enter_context(patch.object(module, name, adapted))
        stack.enter_context(patch.object(mini, "parse_mini_agent_action", repo.parse_action(mini.parse_mini_agent_action)))
        stack.enter_context(patch.object(mini, "execute_mini_agent_action", repo.mini_action(mini.execute_mini_agent_action)))
        interfaces = muse.mini_interfaces

        def extended_interfaces():
            yield "mini-coding", repo.MINI_PROMPT, repo.MINI_SCHEMA
            yield from interfaces()

        stack.enter_context(patch.object(muse, "mini_interfaces", extended_interfaces))
        pi_command = pi._public_test_command

        def direct_runtime(loaded):
            executable, *argv = shlex.split(pi_command(loaded))
            return shlex.join([str(native_test_runtime(executable)), *argv])

        stack.enter_context(patch.object(pi, "_public_test_command", direct_runtime))
        loader = external_cli.load_json

        def external(path):
            result = loader(path)
            if str(path).endswith(str(external_cli.PROTOCOLS["v0.3"])):
                return {**result, "task_paths": [c["case_path"] for c in selected], "repository_tools": repo.VERSION}
            return result
        stack.enter_context(patch.object(external_cli, "load_json", external))
        yield


def matrix(path):
    identity = registry()
    require(load_json(path) == identity, "Registry mismatch")
    tasks = cases()
    rows = []
    for r in range(6):
        seed = SEEDS[r // 3]
        for j in range(5):
            for k in range(4):
                model_idx = (j + k + r) % 4
                p = identity["profiles"][model_idx]
                system = SYSTEMS[(model_idx + j + r) % 5]
                ctx = flint.CONTEXT if p["model"] == flint.MODEL else muse.CONTEXT
                setting = profiles.condition(p["profile_id"], num_ctx=ctx, num_predict=ctx-1,
                                             seed=seed, registry_path=path)
                rows.append(dict(tasks[r % 3], family="coding", system=system, model=p["model"],
                                 condition=setting, seed=seed, whole_trial_seconds=3600,
                                 cell_id=f"c{len(rows)+1:03d}"))
    require(len({(r["model"], r["system"], r["case_id"], r["seed"]) for r in rows}) == 120,
            "Incomplete comparison")
    return rows


def binding(cell, directory):
    kind = muse.ProfileBinding if cell["model"] == muse.MODEL else ProfileBinding
    return kind(cell["condition"], registry_path=directory / "profiles.json")


class MiniProtocolError(ValueError):
    """Mini uses JSON actions. A native tool stream cannot be executed here."""


class MiniActions:
    def __init__(self, backend, output):
        self.backend = backend
        self.output = output

    def __getattr__(self, name):
        return getattr(self.backend, name)

    def stream_chat(self, payload):
        require(not payload.get("tools") and payload.get("format") == load_json(repo.MINI_SCHEMA),
                "Unexpected repository Mini tool schema")
        try:
            for event in self.backend.stream_chat(payload):
                if event.get("message", {}).get("tool_calls"):
                    once(self.output / "mini-protocol.json", {"reason": "unexpected_native_tool",
                         "request": self.generations, "first_invalid_event": event})
                    raise MiniProtocolError("unexpected_native_tool")
                yield event
        except ValueError as exc:
            if not str(exc).startswith("incomplete GLM tool call:"):
                raise
            once(self.output / "mini-protocol.json", {"reason": "incomplete_glm_tool",
                 "request": self.generations, "detail": str(exc)})
            raise MiniProtocolError("incomplete_glm_tool") from exc


def legacy_worker(output, cell, bound, backend, deadline, auth, gate, resource_gate):
    admission = ContextAdmission(backend.render, backend.count, context_tokens=cell["condition"]["limits"]["num_ctx"])
    if cell["system"] in ("pi-coding", "mirror", "vibe"):
        backend = admission = repo.CliQueries(cell["system"], backend, admission, output)
    elif cell["system"] == "mini-coding":
        backend = MiniActions(backend, output)
    gateway = DeadlineAwareGateway(bound, directory=output / "wire", backend=backend,
                                  admission=admission, deadline=deadline)
    token = _SYSTEM.set(cell["system"])
    session = ProfileSession(bound, origin=gateway.origin, deadline=deadline)
    try:
        with (gateway, activate(session), history.configured(), test_runtime_selection(),
              sandbox_metadata_probe(), repository_cases(),
              coding_containment(output / "candidate-tests", cell["case_path"])):
            kernel = dispatch(cell, output, deadline=deadline, authorization=auth, gate=gate,
                              resource_gate=resource_gate, maximum_steps=GUARD)
            result = outcome(cell, kernel, output)
    finally:
        _SYSTEM.reset(token)
    require(gateway.requests, "No model call")
    failed = [r for r in gateway.requests if r["status"] != "complete"]
    if (cell["system"] == "mini-coding" and failed == [gateway.requests[-1]]
            and failed[0].get("error") == "MiniProtocolError"):
        evidence = load_json(output / "mini-protocol.json")
        require(evidence["request"] == len(gateway.requests) == backend.generations
                and not result["deterministic_verified_success"], "Inconsistent Mini protocol failure")
        return {**result, "model_requests": backend.generations, "status": "protocol_failure",
                "error": evidence["reason"], "verified_success": False,
                "usage": [r.get("usage") for r in gateway.requests]}
    if failed and not all(r.get("error") in {"ContextExhausted", "CellLimit"} for r in failed):
        raise RuntimeError("Gateway error, inspect wire journal")
    limited = any(not r.get("generation_complete") for r in gateway.requests)
    return {**result, "model_requests": backend.generations, "status": "task_limit" if limited else "complete",
            "usage": [r.get("usage") for r in gateway.requests],
            "verified_success": result["deterministic_verified_success"] is True and not limited}


def tokenizers(source, smoke_plan):
    prior = source / "results/agentic-studies"
    core = load_json(prior / "profiled-core-comparison-v0.1/preparation-20261126T173838Z/plan.json")
    large = load_json(prior / "flint-context-v0.1/calibrated-unstarted-20261208T204439Z/plan.json")
    return {muse.MODEL: smoke_plan["tokenizer"], flint.MODEL: large["tokenizer"],
            **{name: core["tokenizers"][name] for name in MODELS[1:3]}}


def check_tokenizer(token):
    require(token["kind"] == "artifact_json" and Path(token["runtime"]).is_dir()
            and sha256_file(Path(token["manifest"])) == token["manifest_sha256"]
            and sha256_file(Path(token["path"])) == token["sha256"], "Tokenizer drift")


def receipt(source):
    trial = source / smoke.SMOKE.relative_to(ROOT)
    plan = load_json(trial / "plan.json")
    proof = load_json(trial / "result.json")
    require(oc._files(trial) == {**load_json(trial / "freeze.json"),
                                 "freeze.json": sha256_file(trial / "freeze.json")}
            and proof["qualified"] and proof["clean"] and proof["excluded"]
            and proof["worker"]["verified_success"] and proof["plan_sha256"] == sha256_file(trial / "plan.json")
            and plan.get("tool_policy") == oc.POLICY and plan["case"] == str(oc.CONTROL)
            and plan["condition"]["candidate"] == muse.PROFILE,
            "Missing clean, verified, excluded trial")
    directory = Path(plan["offline"])
    smoke.verify_offline(directory)
    require(sha256_file(directory / "result.json") == plan["offline_sha256"], "Offline proof drift")
    return plan, {"result_sha256": sha256_file(trial / "result.json"), "plan_sha256": proof["plan_sha256"],
                  "offline_sha256": plan["offline_sha256"], "commit": plan["commit"]}


def revision():
    require(not subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT), "Dirty study checkout")
    return git_commit(ROOT)


def prepare(source, directory):
    commit = revision()
    trial, qualification = receipt(source)
    artifacts = tokenizers(source, trial)
    for artifact in artifacts.values():
        check_tokenizer(artifact)
    installed = {h: cli_identity(h) for h in ("pi", "mirror", "vibe")}
    installed["opencode"] = oc.config.PIN
    offline = load_json(directory / "preflight.json")
    checked = {(r["case"], r["system"]) for r in offline["checks"]
               if r["unchanged_fixture_rejected"] and r["real_generations"] == 0 and r.get("workspace_query")}
    require(offline["commit"] == commit and offline["passed"] and offline["cases"] == cases()
            and checked == {(c["case_id"], h) for c in cases() for h in SYSTEMS[1:]},
            "Missing installed harness preflight")
    cells = matrix(directory / "profiles.json")
    client = LocalClient(30)
    tags = {t["name"]: t for t in client.list_models()["models"]}
    runtime = client.version()
    deployments = {}
    for model in MODELS:
        value = next(c["condition"] for c in cells if c["model"] == model)
        meta = dict(tag=tags[model], show=client.show_model(model), runtime=runtime)
        registry_path = directory / "profiles.json"
        deployments[model] = (muse.validate_deployment(value, registry=registry_path, **meta)
                              if model == muse.MODEL else
                              profiles.validate_deployment(value, registry_path=registry_path, **meta))
    plan = dict(schema="coding-repository-study-v5", repository_tools=repo.VERSION, at=utc_now(), commit=commit,
                qualification=qualification, preflight_sha256=sha256_file(directory / "preflight.json"),
                pack_sha256=sha256_file(oc.PACK), registry_sha256=sha256_file(directory / "profiles.json"),
                installed=installed, opencode_tool_policy=oc.POLICY,
                deployments=deployments, tokenizers=artifacts, cells=cells,
                resource_gate=trial["resource_gate"], retries=0, aggregate_token_cap=None,
                emergency_steps=GUARD, primary="verified_success", pause_after_current=True)
    once(directory / "plan.json", plan)
    return sha256_file(directory / "plan.json")


def verify(directory, digest):
    require(digest == sha256_file(directory / "plan.json"), "Plan changed")
    plan = load_json(directory / "plan.json")
    require(plan["schema"] == "coding-repository-study-v5" and plan["opencode_tool_policy"] == oc.POLICY
            and plan["commit"] == revision() and plan["repository_tools"] == repo.VERSION
            and plan["pack_sha256"] == sha256_file(oc.PACK)
            and plan["preflight_sha256"] == sha256_file(directory / "preflight.json")
            and plan["registry_sha256"] == sha256_file(directory / "profiles.json")
            and plan["cells"] == matrix(directory / "profiles.json"), "Frozen inputs changed")
    auth = load_json(directory / "authorization.json")
    require(auth["study_plan_sha256"] == digest and auth["attempts"] == 120
            and auth["qualified_trial"] == plan["qualification"]["result_sha256"], "Authorization changed")
    return plan, auth


def worker(cell_id, digest):
    plan, auth = verify(STUDY, digest)
    cell, = [c for c in plan["cells"] if c["cell_id"] == cell_id]
    output = STUDY / "cells" / cell_id
    gate = load_json(output / "resource-gate.json")
    require(gate["passed"] and load_json(output / "attempt-started.json")["cell"] == cell
            and load_json(output / "authorization.json") == auth, "Unauthorized cell")
    once(output / "worker-started.json", {"time": utc_now(), "plan_sha256": digest})
    progress_path = STUDY / "progress.json"
    state = load_json(progress_path)
    require(state["current"]["cell_id"] == cell_id, "Unexpected active position")
    save(progress_path, {**state, "state": "running", "at": utc_now()})
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    bound = binding(cell, STUDY)
    token = plan["tokenizers"][cell["model"]]
    check_tokenizer(token)
    system = cell["system"]
    harness = system.removesuffix("-coding")
    if harness in ("pi", "mirror", "vibe"):
        require(cli_identity(harness) == plan["installed"][harness], "Changed CLI")
    if system == "opencode":
        oc.config.check_installation()
        require(oc.config.PIN == plan["installed"]["opencode"]
                and oc.POLICY == plan["opencode_tool_policy"], "OpenCode drift")
    with flint.context_binding() if cell["model"] == flint.MODEL else nullcontext():
        location = output / "kernel" if system == "opencode" else output
        location.mkdir(exist_ok=True)
        cls = oc.Backend if system == "opencode" else oc.StudyBackend
        backend = cls(location, deadline, bound.profile, token, GUARD)
        try:
            if system == "opencode":
                result = smoke.opencode_worker(location, Path(cell["case_path"]), bound, backend, deadline)
                require(backend.generations > 0, "No generation")
                execution = result["execution"]
                stop = execution.get("stop")
                if stop:
                    result["status"] = "tool_loop" if stop["code"] == "tool_loop" else "infrastructure_failure"
                    result["error"] = stop
                else:
                    result["status"] = "complete" if execution["runtime_success"] else "harness_failure"
            else:
                result = legacy_worker(output, cell, bound, backend, deadline, auth, gate, plan["resource_gate"])
        except (CellLimit, ContextExhausted) as exc:
            result = {"status": "task_limit", "verified_success": False, "error": str(exc)}
        except Exception as exc:
            once(output / "worker-result.json", {"status": "infrastructure_failure", "verified_success": False,
                 "error": f"{type(exc).__name__}: {exc}", "model_requests": backend.generations})
            raise
        once(output / "worker-result.json", {**result, "model_requests": backend.generations, "at": utc_now()})


def classify(watch, clean, result):
    if not clean or not watch.get("cleanup_finished") or watch.get("monitor_error"):
        return "safety_stop", True
    if watch["timed_out"]:
        return "timeout", False
    if watch["returncode"] or result.get("status") not in {
            "complete", "task_limit", "harness_failure", "tool_loop", "protocol_failure"}:
        return "infrastructure_failure", True
    return result["status"], False


def record(output, cell, digest, watch, clean):
    path = output / "worker-result.json"
    result = load_json(path) if path.is_file() else {}
    status, pause = classify(watch, clean, result)
    value = {"at": utc_now(), "cell_id": cell["cell_id"], "model": cell["model"], "system": cell["system"],
             "case_id": cell["case_id"], "seed": cell["seed"], "study_plan_sha256": digest,
             "status": status, "verified_success": status == "complete" and result.get("verified_success") is True,
             "model_requests": result.get("model_requests"), "seconds": watch.get("elapsed_seconds"),
             "watchdog": watch, "clean": clean, "pause": pause, "error": result.get("error")}
    once(output / "record.json", value)
    return value


def progress(directory, state, done, cell=None, reason=None):
    value = {"at": utc_now(), "state": state, "total": 120, "finished": len(done),
             "accepted": sum(r["verified_success"] for r in done),
             "current": {k: cell[k] for k in ("cell_id", "model", "system", "case_id", "seed")} if cell else None,
             "reason": reason}
    save(directory / "progress.json", value)
    if state == "paused":
        once(directory / f"stop-{time.time_ns()}.json", value)
    print(json.dumps(value, ensure_ascii=False), flush=True)


def execute(directory, digest):
    plan, auth = verify(directory, digest)
    done = []
    for c in plan["cells"]:
        key = c["cell_id"]
        output = directory / "cells" / key
        if (output / "record.json").exists():
            stored = load_json(output / "record.json")
            require(stored["cell_id"] == key and stored["study_plan_sha256"] == digest,
                    "Unrelated record")
            done.append(stored)
            continue
        if (directory / "PAUSE").exists():
            progress(directory, "paused", done, reason="owner_pause")
            return 0
        if output.exists():
            if (output / "attempt-started.json").exists():
                progress(directory, "paused", done, c, "Incomplete started attempt, inspect before continuing")
                return 2
            output.rename(directory / f"unstarted-{key}-{time.time_ns()}")
        output.mkdir(parents=True)
        once(output / "authorization.json", auth)
        progress(directory, "admitting", done, c)
        argv = [sys.executable, "-B", "-m", MODULE, "worker", "--digest", digest, "--cell", key]
        try:
            watch, clean = smoke.run_trial(output, plan, c, argv)
        except Exception as exc:
            progress(directory, "paused", done, c, f"{type(exc).__name__}: {exc}")
            return 2
        item = record(output, c, digest, watch, clean)
        done.append(item)
        if item["pause"]:
            progress(directory, "paused", done, c, item["watchdog"].get("monitor_error")
                     or item["error"] or item["status"])
            return 2
    save(directory / "results.json", {"study_plan_sha256": digest, "records": done})
    progress(directory, "complete", done)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "start", "resume", "worker", "pause", "status"])
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--cell")
    parser.add_argument("--digest")
    args = parser.parse_args()
    if args.mode == "worker":
        worker(args.cell, args.digest)
        return 0
    if args.mode == "pause":
        (STUDY / "PAUSE").touch()
        return 0
    if args.mode == "status":
        report = load_json(STUDY / "progress.json")
        current = report.get("current")
        if current and report["state"] in {"admitting", "running"}:
            path = STUDY / "cells" / current["cell_id"]
            if (path / "attempt-started.json").exists():
                log = path / "monitor.jsonl"
                if log.exists():
                    report["last_monitor"] = log.read_text().splitlines()[-1:]
        print(json.dumps(report, indent=2))
        return 0
    with (STUDY / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.mode == "prepare":
            print(prepare(args.source_root.resolve(), STUDY))
            return 0
        require(args.digest and args.digest == sha256_file(STUDY / "plan.json"), "Specify frozen plan digest")
        if args.mode == "start":
            proof = load_json(STUDY / "plan.json")["qualification"]
            once(STUDY / "authorization.json", {"at": utc_now(), "study_plan_sha256": args.digest,
                 "attempts": 120, "qualified_trial": proof["result_sha256"],
                 "scope": "Explicit start of the supplied repository comparison digest."})
        elif (STUDY / "PAUSE").exists():
            (STUDY / "PAUSE").rename(STUDY / f"resumed-{time.time_ns()}")
        awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
        try:
            return execute(STUDY, args.digest)
        finally:
            awake.terminate()
            awake.wait()


if __name__ == "__main__":
    raise SystemExit(main())
