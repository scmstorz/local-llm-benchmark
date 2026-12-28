"""OpenCode 1.19 coding adapter. The caller owns the model and trial deadline."""
from __future__ import annotations

import json
import secrets
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tempfile
import threading
import time

from . import opencode_config as config
from . import opencode_sandbox as boundary
from . import repository_tools as repo
from .calibration_run import once
from .coding import load_coding_case, verify_coding_workspace
from .core_comparison_cells import coding_containment
from .core_profile_gateway import CoreProfileGateway
from .core_comparison_run import StudyBackend
from .external_cli import _files, _terminate_tree
from .opencode_sandbox import ROOT
from .opencode_tools import POLICY, TOOLS, ToolSession, check_call, refusal
from .pi_v03_adapter import _public_test_command
from .runner import load_json, RunnerError, sha256_file, utc_now

PACK = ROOT / "tasks/coding/track-b/repository-cases-v0.2.json"
CONTROL = Path("tasks/coding/dev/pagination-cycle-guard/case-whole-file-v1.2.json")


def require(ok, reason):
    if not ok:
        raise RunnerError(reason)


def definition(case):
    entries = {row["case_path"]: row for row in load_json(PACK)["task_subset"]}
    require(case == CONTROL or str(case) in entries, "Unknown OpenCode case")
    loaded = load_coding_case(ROOT, case)
    if case != CONTROL:
        item = entries[str(case)]
        require(item["case_id"] == loaded["case"]["case_id"] and
                all(sha256_file(ROOT / path) == digest for path, digest in item["sha256"].items()),
                "Repository task drift")
    return loaded


def policy(loaded):
    visible = sorted(loaded["case"]["candidate_context"]["files"])
    contract = loaded["artifact_contract"]
    writable = [p for p in visible if p not in loaded["protected_paths"] and any(
        PurePosixPath(p).match(pattern) for pattern in contract["allowed_path_globs"])]
    require(writable and set(visible) == set(loaded["baseline_inventory"]), "Incomplete task policy")
    return visible, writable, _public_test_command(loaded)


def prompt(loaded, visible, writable, command):
    return (loaded["task_path"].read_text().strip() + "\n\nWork in the supplied directory. "
            "Use read to inspect files, then edit or write the existing files directly. "
            "Return a short account of changes and tests.\nReadable files\n" + "\n".join(visible)
            + "\nWritable files\n" + "\n".join(writable)
            + "\nExact public-test command for bash\n" + command + repo.HELP)


class Gateway(CoreProfileGateway):
    """Record failed and concurrent HTTP attempts too, including pre-admission rejects."""
    def __init__(self, binding, *, backend, admission, directory, **kwargs):
        self.tools = ToolSession(backend, admission, directory)
        super().__init__(binding, backend=self.tools, admission=self.tools, directory=directory, **kwargs)
        # server_close must join in-flight handlers before evidence is frozen.
        # The outer trial watchdog still owns the absolute deadline.
        self.server.daemon_threads = False
        self.http = []
        self.key = secrets.token_hex(24)

        class Handler(self.server.RequestHandlerClass):
            def do_POST(inner):
                if (inner.path != "/v1/chat/completions" or
                        inner.headers.get("Authorization") != "Bearer " + self.key):
                    inner.reply(403, {"error": "Unbound OpenCode client"})
                    return
                if self.tools.stopped.is_set():
                    inner.reply(400, {"error": self.tools.stop["code"]})
                    return
                super().do_POST()

            def do_GET(inner):
                inner.reply(403, {"error": "No discovery"})

            def send_response(inner, code, message=None):
                self.http.append({"method": inner.command, "path": inner.path, "code": code})
                super().send_response(code, message)

        self.server.RequestHandlerClass = Handler

    def save(self):
        # A broken upstream stream is terminal. Do not let the CLI spend the
        # remaining hour silently resubmitting a partial assistant message.
        if self.requests and self.requests[-1]["status"] == "failed":
            last = self.requests[-1]
            self.tools.halt("provider_failure", sequence=last["sequence"],
                            error=last.get("error"), detail=last.get("detail"))
            if self.tools.stop["code"] == "tool_loop":
                last.update(status="stopped_before_generation", stop=self.tools.stop)
        super().save()


Backend = StudyBackend


def audit(output, requests, http, model, process):
    raw = (output / "stdout.jsonl").read_text().splitlines()
    events = [json.loads(line) for line in raw if line.strip()]
    require(events and len({e["sessionID"] for e in events}) == 1, "Missing or mixed session")
    require(all(e["type"] in {"step_start", "tool_use", "text", "reasoning", "step_finish"}
                for e in events), "OpenCode error or unrecognized event")
    calls = [e["part"] for e in events if e["type"] == "tool_use"]
    finishes = [e["part"] for e in events if e["type"] == "step_finish"]
    require(len(requests) == len(finishes) == sum(e["type"] == "step_start" for e in events)
            and requests, "Missing or additional model call")
    require(http == [{"method": "POST", "path": "/v1/chat/completions", "code": 200}] * len(requests),
            "Unaccounted HTTP request")
    observed = {}
    denials = {row["call_id"]: row for row in map(load_json, (output / "wire").glob("denial-*.json"))}
    raw_caps = []
    for i, (entry, finish) in enumerate(zip(requests, finishes), 1):
        require(entry["status"] == "complete" and entry["generation_complete"]
                and entry["sequence"] == i, "Incomplete provider call")
        prefix = output / "wire" / f"request-{i:04d}"
        client = load_json(prefix.with_suffix(".json"))
        native = load_json(prefix.with_suffix(".upstream.json"))
        raw_caps.append(client.get("max_tokens"))
        require(native["model"] == client["model"] == model
                and {t["function"]["name"] for t in client["tools"]} == TOOLS,
                "Unexpected tools or model")
        require("customize-opencode" not in str(client["messages"][0]),
                "Unexpected skill in system instructions")
        reason = "tool-calls" if i < len(requests) else "stop"
        require(finish["reason"] == reason == entry["backend_finish_reason"].replace("_", "-"),
                "No normal OpenCode termination")
        require(finish["tokens"]["total"] == entry["usage"]["total_tokens"], "Token accounting drift")
        history = [m for m in client["messages"] if m["role"] == "tool"]
        require({m["tool_call_id"] for m in history} == set(observed) and len(history) == len(observed),
                "Tool results not preserved across calls")
        if denials:
            results = {m["tool_call_id"]: m for m in native["messages"] if m["role"] == "tool"}
            inputs = {c["id"]: c["function"] for m in native["messages"] for c in m.get("tool_calls", [])}
            for key in observed.keys() & denials.keys():
                denial = denials[key]
                require(results[key]["content"] == denial["feedback"]
                        and inputs[key]["arguments"] == denial["arguments"]
                        and inputs[key]["name"] == denial["tool"], "Tool feedback lost before inference")
        requested = []
        for line in prefix.with_suffix(".upstream.ndjson").read_text().splitlines():
            for tool in json.loads(line).get("message", {}).get("tool_calls", []):
                requested.append(tool["function"]["name"])
        # Native call IDs are assigned during translation, not necessarily by Ollama.
        sent = []
        for line in prefix.with_suffix(".response").read_text().splitlines():
            if line.startswith("data: ") and line != "data: [DONE]":
                delta = json.loads(line[6:])["choices"][0]["delta"]
                sent.extend(delta.get("tool_calls", []))
        require([c["function"]["name"] for c in sent] == requested,
                "Call translation mismatch")
        for call in sent:
            require(call["id"] not in observed, "Repeated tool call ID")
            if call["id"] in denials:
                require(json.loads(call["function"]["arguments"]) == refusal(denials[call["id"]]),
                        "Unexpected denial marker or refused arguments exposed")
            observed[call["id"]] = call["function"]["name"]
    failures = {c["callID"] for c in calls if c["state"]["status"] == "error"}
    require(denials.keys() <= failures, "Missing native denial event")
    require(len(observed) == len(calls) and len(set(c["callID"] for c in calls)) == len(calls)
            and observed == {c["callID"]: c["tool"] for c in calls}
            and all(c["state"]["status"] in {"completed", "error"} for c in calls),
            "Missing native tool event or result")
    require(events[-1]["type"] == "step_finish", "Missing terminal event")
    return {"event_count": len(events), "model_steps": len(requests),
            "agent_terminated": True, "tool_calls": len(calls),
            "tool_errors": sum(c["state"]["status"] == "error" for c in calls),
            "usage": {key: sum(r["usage"][key] for r in requests)
                      for key in ("prompt_tokens", "completion_tokens", "total_tokens")},
            "client_max_tokens": raw_caps, "runtime_success": process["exit"] == 0
            and process["cleanup"]["passed"] and not process["timeout"]}


def launch(run, output, argv, deadline, stopped):
    started = time.monotonic()
    with (output / "stdout.jsonl").open("xb") as out, (output / "stderr.log").open("xb") as err:
        proc = subprocess.Popen(boundary.sandbox(run, argv), cwd=run / "workspace",
                                env=boundary.environment(run), stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        # Bun calls fstat on both descriptors. Only the controller should have
        # access to the underlying output files, so drain anonymous pipes.
        readers = [threading.Thread(target=shutil.copyfileobj, args=(pipe, sink))
                   for pipe, sink in ((proc.stdout, out), (proc.stderr, err))]
        for reader in readers:
            reader.start()
        timeout = False
        try:
            while proc.poll() is None and not stopped.is_set():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    timeout = True
                    break
                stopped.wait(min(0.1, remaining))
        finally:
            cleanup = _terminate_tree(proc)
            for reader in readers:
                reader.join(timeout=5)
                require(not reader.is_alive(), "CLI pipes still in use")
            proc.stdout.close()
            proc.stderr.close()
    return {"exit": proc.returncode, "timeout": timeout, "cleanup": cleanup,
            "elapsed_seconds": time.monotonic() - started}


def execute(output, case, gateway, *, offline=False, full=False, timeout_probe=False):
    """One fresh CLI. Only the controller can see source fixtures and hidden tests."""
    loaded = definition(case)
    visible, writable, command = policy(loaded)
    model = gateway.binding.profile["model"]
    port = gateway.server.server_port
    started = time.monotonic()
    once(output / "starting.json", {"case": str(case), "offline": offline, "at": utc_now()})
    with tempfile.TemporaryDirectory(prefix="opencode-bench-", dir="/private/tmp") as tmp:
        run = Path(tmp)
        ws = run / "workspace"
        # A development checkout can contain ignored bytecode. Only copy
        # manifested inputs and verify them before the harness gets access.
        ws.mkdir()
        for path in visible:
            src = loaded["fixture_root"] / path
            require(src.resolve() == src and src.is_file(), "Invalid fixture input")
            (ws / path).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(src, ws / path)
            require(sha256_file(ws / path) == loaded["baseline_inventory"][path]["sha256"],
                    "Fixture changed during preparation")
        env = boundary.environment(run)
        once(output / "inspection.json", repo.install(ws, visible))
        settings = config.configuration(run, model, gateway.admission.context_tokens, port,
                                        visible, writable, command, query_prefix=repo.prefix(command))
        settings["provider"][config.PROVIDER]["options"]["apiKey"] = gateway.key
        once(run / "opencode.json", settings)
        (run / "sandbox.sb").write_text(boundary.profile(run, visible, writable, port))
        argv = config.invocation(run, model, prompt(loaded, visible, writable, command))
        once(output / "invocation.json", {"argv": argv, "environment": env, "port": port})
        try:
            with gateway:
                config.inspect(run, full=full)
                checks = boundary.check_boundary(run, visible, writable, loaded["hidden_test_path"], port)
                once(output / "boundary.json", checks)
                require(all(c["passed"] for c in checks.values()), "OS boundary check failed")
                require(not gateway.http and not gateway.requests, "Unexpected startup traffic")
                gateway.backend.set_task(ws, visible, writable, command)
                deadline = time.monotonic() + 2.5 if timeout_probe else gateway.deadline
                result = launch(run, output, argv, deadline, gateway.tools.stopped)
                once(output / "process.json", result)
                require(result["cleanup"]["passed"], "CLI cleanup failed")
        finally:
            for path in run.iterdir():
                if path.is_file() and path.name != "opencode.json":
                    shutil.copyfile(path, output / path.name)
            once(output / "http.json", gateway.http)
        inventory = _files(ws)
        require(set(inventory) == set(visible) and all(
            (ws / p).stat().st_nlink == 1 and (p in writable or inventory[p] ==
            loaded["baseline_inventory"][p]["sha256"]) for p in inventory), "Workspace integrity failure")
        shutil.copytree(ws, output / "workspace")
        require(_files(output / "workspace") == inventory, "Workspace changed during copy")

    execution = {"process": result, "agent_terminated": False, "runtime_success": False,
                 "tool_policy": POLICY, "stop": gateway.tools.stop,
                 "denied_calls": len(gateway.tools.rejected),
                 "backend_generations": gateway.backend.generations, "offline": offline,
                 "elapsed_seconds": time.monotonic() - started}
    try:
        if not gateway.tools.stop:
            execution.update(audit(output, gateway.requests, gateway.http, model, result))
    except (ValueError, KeyError, TypeError, RunnerError) as exc:
        execution["audit_error"] = str(exc)
    once(output / "execution.json", execution)
    once(output / "frozen.json", _files(output))
    return execution


def finalize(output):
    """Hidden acceptance is a separate, one-time step after process and wire freeze."""
    frozen = load_json(output / "frozen.json")
    require(_files(output) == {**frozen, "frozen.json": sha256_file(output / "frozen.json")},
            "Evidence changed or already finalized")
    case = Path(load_json(output / "starting.json")["case"])
    definition(case)
    execution = load_json(output / "execution.json")
    copy = output / "verification-workspace"
    shutil.copytree(output / "workspace", copy)
    require(_files(copy) == _files(output / "workspace"), "Verification copy mismatch")
    with coding_containment(output / "candidate-tests", str(case)):
        test = verify_coding_workspace(ROOT, case, copy)
    result = {"runtime_success": execution["runtime_success"],
              "agent_terminated": execution["agent_terminated"],
              "verifier_success": test["verified_success"],
              "verified_success": not execution["offline"] and execution["runtime_success"]
              and execution["agent_terminated"] and test["verified_success"], "tests": test}
    once(output / "verification.json", result)
    return result
