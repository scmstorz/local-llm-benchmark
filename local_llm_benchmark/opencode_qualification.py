"""Network-isolated OpenCode qualification using scripted responses, no Ollama."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import time

from . import muse_glimmer_qualification as muse
from . import opencode as oc
from . import opencode_config as config
from .calibration_run import once
from .core_profile import ProfileBinding
from .opencode_sandbox import ROOT, RUNS
from .runner import load_json, sha256_file, utc_now


class Script:
    """Synthetic token counts and transitions. Never open an upstream connection."""
    generations = 0

    def __init__(self, timeout=False):
        self.timeout = timeout
        self.calls = 0

    def version(self):
        return {"version": muse.VERSION}

    def list_models(self):
        return {"models": [{"name": muse.MODEL, "digest": muse.DIGEST}]}

    def show_model(self, model):
        return {"capabilities": ["completion", "thinking", "tools"],
                "model_info": {"stub.context_length": muse.CONTEXT}, "thinking": {"values": ["xhigh"]},
                "renderer": muse.PROFILE["renderer"], "parser": muse.PROFILE["parser"]}

    def set_task(self, ws, visible, writable, command):
        self.target = ws / next(p for p in writable if p.endswith(".py"))
        self.content = self.target.read_text()
        line = next(s for s in self.content.splitlines() if s.strip())
        file = str(self.target)
        protected = str(ws / next(p for p in visible if p.startswith("tests/")))
        self.actions = [
            ("read", {"filePath": file}),
            ("edit", {"filePath": file, "oldString": line, "newString": "# offline edit\n" + line}),
            ("write", {"filePath": file, "content": self.content + "\n# offline write\n"}),
            ("bash", {"command": command, "description": "Run public tests"}),
            ("read", {"filePath": str(ws.parent / "private-controller-canary")}),
            ("write", {"filePath": protected, "content": "denied\n"}),
            ("bash", {"command": "echo unexpected-command", "description": "Denied command"}),
            ("read", {"filePath": str(self.target.relative_to(ws))}),
            ("bash", {"command": "ls -la && git diff && git status --short",
                      "description": "Review changes"}),
        ]

    def stream_chat(self, payload):
        if self.timeout:
            time.sleep(4)
            return
        i = self.calls
        self.calls += 1
        if i < len(self.actions):
            name, args = self.actions[i]
            message = {"role": "assistant", "content": "", "tool_calls": [
                {"function": {"name": name, "arguments": args}}]}
        elif i == len(self.actions):
            message = {"role": "assistant", "content": "End of offline tool check."}
        else:
            raise ValueError("Unexpected extra request")
        yield {"model": muse.MODEL, "message": message, "done": True,
               "done_reason": "stop", "eval_count": 5, "prompt_eval_count": 10}


class ScriptAdmission:
    context_tokens = muse.CONTEXT

    def admit(self, native):
        native["options"]["num_predict"] = self.context_tokens - 10
        return native, {"input_tokens": 10, "synthetic": True}


class LoopScript(Script):
    """Reproduce the observed directory listing, now allowed, with changing IDs."""
    def set_task(self, ws, visible, writable, command):
        self.actions = [("bash", {"command": f"ls -la {ws} {ws}/src {ws}/tests",
                                   "description": f"Inspect files {i}"}) for i in range(10)]


def binding(directory):
    registry = directory / "profiles.json"
    once(registry, {"schema_version": "model-starting-profiles-v2", "profiles": [muse.PROFILE]})
    return ProfileBinding(muse.condition(registry), registry_path=registry)


def offline(directory, case, *, timeout=False, full=False, loop=False):
    directory.mkdir()
    script = LoopScript() if loop else Script(timeout)
    gateway = oc.Gateway(binding(directory), directory=directory / "wire", backend=script,
                         admission=ScriptAdmission(), deadline=time.monotonic() + 70)
    execution = oc.execute(directory, case, gateway, offline=True, full=full, timeout_probe=timeout)
    final = oc.finalize(directory)
    checks = {
        "os_boundary": all(c["passed"] for c in load_json(directory / "boundary.json").values()),
        "protected_files": final["tests"]["integrity"]["passed"],
        "baseline_rejected": final["tests"]["failure_code"] == "public_tests_failed"
                             and not final["tests"]["tests"]["hidden"]["passed"],
        "offline_never_scored": not final["verified_success"] and not execution["backend_generations"],
        "cleanup": execution["process"]["cleanup"]["passed"],
    }
    if loop:
        stop = execution.get("stop") or {}
        checks["loop_stopped"] = (stop.get("code") == "tool_loop" and stop.get("period") == 1
                                  and stop.get("model_turns") == script.calls == 4
                                  and not execution["process"]["timeout"] and not execution["runtime_success"])
        checks["bounded"] = (len(gateway.requests) == 5
                             and gateway.requests[-1]["status"] == "stopped_before_generation"
                             and not (directory / "wire/request-0005.upstream.json").exists())
        checks["delivered"] = execution["denied_calls"] == 0 and all("tests" in load_json(
            directory / "wire" / f"request-{n:04d}.upstream.json")["messages"][-1]["content"]
            for n in (2, 3, 4))
    elif timeout:
        checks["timely_stop"] = (execution["process"]["timeout"] and not execution["runtime_success"]
                                 and len(gateway.requests) == 1)
    else:
        events = [json.loads(line) for line in (directory / "stdout.jsonl").read_text().splitlines()]
        calls = [e["part"] for e in events if e["type"] == "tool_use"]
        if len(calls) != len(script.actions):
            raise ValueError(f"Native tool count {len(calls)}. See {directory}")
        states = [c["state"] for c in calls]
        result = load_json(directory / "wire/request-0010.json")
        messages = [m for m in result["messages"] if m["role"] == "tool"]
        checks.update(
            complete_and_attributed=execution["runtime_success"] and execution["agent_terminated"]
                and execution["model_steps"] == script.calls == 10,
            expected_tools=[c["tool"] for c in calls] == [name for name, _ in script.actions],
            read=script.content.splitlines()[0] in states[0].get("output", ""),
            edit="offline edit" in str(states[1].get("metadata", {})),
            write=(directory / "workspace" / script.target.relative_to(script.target.parents[2])).read_text()
                 == script.content + "\n# offline write\n",
            public_feedback="FAILED (" in states[3].get("output", "")
                 and "FAILED (" in str(messages[3]["content"]),
            restricted_operations=all(s["status"] == "error" for s in states[4:7])
                 and all(s["status"] == "completed" for s in states[:4]),
            recovery=states[7]["status"] == "completed" and "offline write" in messages[7]["content"],
            inspection=states[8]["status"] == "completed" and "+# offline write" in messages[8]["content"]
                and " M src/" in messages[8]["content"]
                and "ls -la && git diff" in str(load_json(directory / "wire/request-0010.upstream.json")),
            feedback=execution["denied_calls"] == 3 and all(
                "Denied by the benchmark" in load_json(directory / "wire" / f"request-{n:04d}.upstream.json")
                ["messages"][-1]["content"] for n in (6, 7, 8)),
            profile=all(load_json(p)["think"] == "xhigh" and
                        load_json(p)["options"]["num_ctx"] == muse.CONTEXT
                        for p in (directory / "wire").glob("*.upstream.json")),
            token_accounting=execution.get("usage", {}).get("total_tokens") == 150,
        )
    proof = {"case_path": str(case), "timeout_probe": timeout, "loop_probe": loop, "checks": checks,
             "passed": all(checks.values()), "model_requests": 0, "http_requests": len(gateway.http),
             "receipt_sha256": sha256_file(directory / "frozen.json"),
             "verification_sha256": sha256_file(directory / "verification.json")}
    once(directory / "qualification.json", proof)
    return proof


def main():
    RUNS.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(dir=RUNS, prefix="qualification-"))
    print(directory, flush=True)
    cases = [Path(row["case_path"]) for row in load_json(oc.PACK)["task_subset"]] + [oc.CONTROL]
    attempts = []
    for i, case in enumerate(cases + [oc.CONTROL, oc.CONTROL]):
        timeout = i == len(cases)
        loop = i == len(cases) + 1
        probe = "loop" if loop else "deadline" if timeout else case.parent.name
        proof = offline(directory / probe, case, timeout=timeout, loop=loop, full=i == 0)
        attempts.append(proof)
        print(probe,
              "failed", [k for k, v in proof["checks"].items() if not v], flush=True)
        if not proof["passed"]:
            break
    passed = len(attempts) == 6 and all(p["passed"] for p in attempts)
    once(directory / "result.json", {"stage": "offline", "at": utc_now(), "passed": passed,
         "model_requests": 0, "version": config.VERSION, "installation": config.PIN, "tool_policy": oc.POLICY,
         "cases": attempts, "pack_sha256": sha256_file(oc.PACK),
         "source_sha256": source_hashes(),
         "help_sha256": {name: sha256_file(directory / cases[0].parent.name / (name + ".stderr"))
                         for name in ("help", "run", "debug")}, "measured_admission": False})
    if passed:
        verify_offline(directory)
    return int(not passed)


def source_hashes():
    return {f: sha256_file(ROOT / "local_llm_benchmark" / f)
            for f in ("opencode.py", "opencode_config.py", "opencode_sandbox.py", "opencode_tools.py",
                      "repository_tools.py", "repository_inspect.py", "repository_sandbox.py",
                      "opencode_qualification.py", "core_profile_gateway.py", "core_profile.py",
                      "core_profiled_native.py", "core_comparison_cells.py", "coding.py")}


def verify_offline(directory):
    config.check_installation()
    result = load_json(directory / "result.json")
    cases = [row["case_path"] for row in load_json(oc.PACK)["task_subset"]] + [str(oc.CONTROL)] * 3
    oc.require(result["passed"] and result["source_sha256"] == source_hashes()
               and result["pack_sha256"] == sha256_file(oc.PACK)
               and result["installation"] == config.PIN and result["model_requests"] == 0
               and result.get("tool_policy") == oc.POLICY
               and [a["case_path"] for a in result["cases"]] == cases, "Offline proof mismatch")
    for i, proof in enumerate(result["cases"]):
        case = Path(proof["case_path"])
        oc.definition(case)
        path = directory / ("loop" if i == 5 else "deadline" if i == 4 else case.parent.name)
        oc.require(proof["passed"] and proof == load_json(path / "qualification.json")
                   and proof["timeout_probe"] == (i == 4) and proof["loop_probe"] == (i == 5)
                   and sha256_file(path / "frozen.json") == proof["receipt_sha256"]
                   and sha256_file(path / "verification.json") == proof["verification_sha256"]
                   and all(sha256_file(path / p) == h for p, h in load_json(path / "frozen.json").items()),
                   "Offline evidence drift")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
