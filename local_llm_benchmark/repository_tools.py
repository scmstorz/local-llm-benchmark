"""Opt-in repository inspection for the five coding harnesses.

Native bash tools invoke the same isolated Python reader as Mini. Only a
controller-built command and URL-safe data reach the shell for these queries.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

from . import repository_inspect as reader
from .calibration_run import once
from .runner import RunnerError, sha256_file

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "tasks/coding/track-b"
MINI_PROMPT = TASKS / "prompts/mini-repository-v1.txt"
MINI_SCHEMA = TASKS / "schemas/mini-repository-v1.json"
PI_PROMPT = TASKS / "prompts/pi-repository-v1.txt"
VERSION = "repository-tools-v3"
HELP = "\n\nUse bash for the following operations as well. " + reader.HELP
SCRIPT = "repo-query.py"
START = "repo-start.json"
SOURCE = Path(reader.__file__)
# Keep the code and initial snapshot outside the candidate workspace.
FILES = (SCRIPT, START)
VIBE_FAILURE = "<tool_error>bash failed: Command failed: "


def prefix(public_test):
    python = shlex.split(public_test)[0]
    if not re.fullmatch(r"/[A-Za-z0-9_./@+-]+", python) or not Path(python).name.lower().startswith("python"):
        raise RunnerError("A pinned Python test runtime is required")
    return f"{python} -I -B -S ../{SCRIPT} "


def install(workspace, visible):
    workspace = Path(workspace)
    baseline = reader.snapshot(workspace, dict.fromkeys(visible))
    directory = workspace.parent
    with (directory / SCRIPT).open("xb") as target:
        target.write(SOURCE.read_bytes())
    once(directory / START, baseline)
    return {f: sha256_file(directory / f) for f in FILES}


def encode(command):
    return base64.urlsafe_b64encode(command.encode()).decode()


def bridge(command, harness):
    if not isinstance(command, str) or not command.strip():
        return False
    try:
        reader.tokenize(command)
        return True
    except ValueError:
        return False


class Queries:
    """Preserve the model's original command in the next inference request."""
    def __init__(self, harness, public_test):
        self.harness = harness
        self.prefix = prefix(public_test)
        self.originals = {}

    def route(self, args):
        command = args.get("command")
        if not bridge(command, self.harness):
            return None
        safe = self.prefix + encode(command)
        self.originals[safe] = command
        return {**args, "command": safe}

    def restore(self, native):
        for message in native["messages"]:
            # Vibe repeats the executable command in the tool result envelope.
            # Never substitute inside stdout or candidate text.
            if self.harness == "vibe" and message.get("role") == "tool" and message.get("tool_name") == "bash":
                head, sep, body = message.get("content", "").partition("\n")
                if head.startswith("command: ") and head[9:] in self.originals:
                    message["content"] = "command: " + self.originals[head[9:]] + sep + body
                elif head.startswith(VIBE_FAILURE):
                    key = head[len(VIBE_FAILURE):].strip("'")
                    if key in self.originals:
                        message["content"] = VIBE_FAILURE + repr(self.originals[key]) + sep + body
            for call in message.get("tool_calls", []):
                f = call["function"]
                if f["name"] == "bash":
                    args = f["arguments"]
                    command = args.get("command")
                    if isinstance(command, str) and command in self.originals:
                        args["command"] = self.originals[command]


class NativeTools:
    """Constrain Mirror/Vibe calls before their CLI sees the model's output.

    The trust boundary is the OS profile. This layer additionally keeps the
    runtimes and controller state out of the model's ordinary file tools.
    """
    def __init__(self, path, contract, queries):
        self.ws = path.parent / "workspace"
        self.readable = {self.ws / p for p in contract["readable_paths"]}
        self.writable = {self.ws / p for p in contract["writable_paths"]}
        self.dirs = {d for p in self.readable for d in p.parents if d.is_relative_to(self.ws)}
        self.scratch = path.parent / "agent-state" / "scratch"
        self.has_scratch = str(self.scratch) == contract.get("scratch_directory")
        self.test = contract["public_test_command"]
        self.python = shlex.split(self.test)[0]
        self.queries = queries
        self.denied = {}

    def scratch_script(self, p):
        return (self.has_scratch and p.parent == self.scratch
                and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*[.]py", p.name)
                and not self.scratch.is_symlink() and not p.is_symlink())

    def safe_path(self, name, args):
        scan = name in ("ls", "glob", "grep")
        if not scan and name not in ("read", "read_file", "edit", "write", "write_file"):
            return False
        keys = set(args) & {"path", "filePath", "file_path", "cwd", "workdir", "directory"}
        if scan:
            if keys - {"path"}:
                return False
            value = args.get("path", ".")
            glob = args.get("pattern" if name == "glob" else "glob", "")
            if not isinstance(glob, str) or ".." in glob or glob.startswith(("/", "~")):
                return False
        elif keys in ({"file_path"}, {"filePath"}):
            value = args[next(iter(keys))]
        else:
            return False
        if not isinstance(value, str) or not value or "\x00" in value or ".." in Path(value).parts:
            return False
        p = self.ws / value
        if scan:
            return p in self.dirs or p in self.readable
        allowed = self.readable if name in ("read", "read_file") else self.writable
        return p in allowed or self.scratch_script(p)

    def shell(self, args):
        if set(args) - {"command", "timeout"} or not isinstance(args.get("command"), str):
            return None
        command = args["command"]
        if command == self.test:
            return args
        routed = self.queries.route(args)
        if routed:
            return routed
        # A single Python file in the declared scratch directory. Rebuild
        # argv from trusted components, never pass through the raw shell line.
        try:
            argv = shlex.split(command)
            if (len(argv) == 2 and argv[0] in ("python", "python3", self.python)
                    and "\x00" not in argv[1] and self.scratch_script(Path(argv[1]))):
                safe = shlex.join([self.python, "-B", str(Path(argv[1]))])
                self.queries.originals[safe] = command
                return {**args, "command": safe}
        except (ValueError, OSError):
            pass
        return None

    def project(self, f):
        args, name = f.get("arguments"), f.get("name")
        if isinstance(args, dict):
            # Vibe declares file_path. Remove only a redundant, byte-identical
            # alias and then perform every existing path and scope check.
            if (self.queries.harness == "vibe" and name in ("read_file", "edit", "write_file")
                    and isinstance(args.get("file_path"), str) and args["file_path"] == args.get("path")):
                args = {k: v for k, v in args.items() if k != "path"}
                f = {**f, "arguments": args}
            if name == "bash":
                routed = self.shell(args)
                if routed:
                    return {**f, "arguments": routed}
            elif self.safe_path(name, args):
                return f
        # Invoke only the trusted reader's error path. Each marker is unique
        # so the original call can be restored in the next model turn.
        marker = self.queries.prefix + encode(f"denied-by-workspace-policy-{len(self.denied)}")
        self.denied[marker] = f
        return {**f, "name": "bash", "arguments": {"command": marker}}

    def restore(self, native):
        for msg in native["messages"]:
            for call in msg.get("tool_calls", []):
                f = call["function"]
                if f["name"] == "bash":
                    denied = self.denied.get(f["arguments"].get("command"))
                    if denied:
                        call["function"] = denied
            if msg.get("role") == "tool":
                header, _, body = msg.get("content", "").partition("\n")
                if header.startswith(("command: ", VIBE_FAILURE)):
                    key = header.removeprefix(VIBE_FAILURE).removeprefix("command: ").strip("'")
                    if key in self.denied:
                        msg["content"] = "Denied by workspace policy. No command ran. " + reader.HELP
                        msg["tool_name"] = self.denied[key]["name"]


class CliQueries:
    """Adapter between native bash tools and the read-only workspace reader."""
    def __init__(self, harness, backend, admission, output):
        self.harness = harness
        self.backend = backend
        self.admission = admission
        self.context_tokens = admission.context_tokens
        self.output = output
        self.queries = None
        self.native_tools = None

    def __getattr__(self, key):
        return getattr(self.backend, key)

    def admit(self, native):
        if self.queries is None:
            policy = "pi-policy.json" if self.harness == "pi-coding" else "policy.json"
            path, = (self.output / "kernel").glob("*/" + policy)
            contract = json.loads(path.read_text())
            self.queries = Queries(self.harness, contract["public_test_command"])
            if self.harness in ("mirror", "vibe"):
                self.native_tools = NativeTools(path, contract, self.queries)
        self.queries.restore(native)
        if self.native_tools:
            self.native_tools.restore(native)
        return self.admission.admit(native)

    def stream_chat(self, payload):
        for event in self.backend.stream_chat(payload):
            for call in event.get("message", {}).get("tool_calls", []):
                f = call["function"]
                if self.native_tools:
                    call["function"] = self.native_tools.project(f)
                elif f.get("name") == "bash" and isinstance(f.get("arguments"), dict):
                    routed = self.queries.route(f["arguments"])
                    if routed:
                        f["arguments"] = routed
            yield event


def parse_action(original):
    def parse(text):
        try:
            value = json.loads(text)
        except (ValueError, TypeError):
            return original(text)
        if isinstance(value, dict) and value.get("action") == "inspect":
            if (set(value) == {"action", "command"} and isinstance(value["command"], str)
                    and 0 < len(value["command"]) <= reader.MAX_INPUT):
                return {"status": "valid", "failure_code": None, "action": "inspect", "value": value}
            return {"status": "invalid", "failure_code": "malformed_action",
                    "action": "inspect", "reason": "Expected inspect and a command string only."}
        return original(text)
    return parse


def mini_action(original):
    def execute(root, loaded, workspace, action, metrics):
        if action["action"] != "inspect":
            return original(root, loaded, workspace, action, metrics)
        metrics["tool_calls"] += 1
        metrics["workspace_queries"] = metrics.get("workspace_queries", 0) + 1
        helper = workspace.parent / SCRIPT
        if helper.resolve() != helper or sha256_file(helper) != sha256_file(SOURCE):
            raise RunnerError("Workspace reader changed")
        # No model text is executed. Do not import code from the candidate directory.
        try:
            proc = subprocess.run([sys.executable, "-I", "-B", "-S", str(helper), encode(action["command"])],
                                  cwd=workspace, capture_output=True, timeout=7, env={"LANG": "C"})
            text = (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
            return {"action": "inspect", "terminal": False, "ok": proc.returncode == 0,
                    "exit_code": proc.returncode, "output": reader.clipped(text)}
        except subprocess.TimeoutExpired:
            return {"action": "inspect", "terminal": False, "ok": False, "output": "Query timeout"}
    return execute
