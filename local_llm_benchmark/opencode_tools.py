"""Per-attempt OpenCode tool boundary, feedback and bounded repetition checks."""
from __future__ import annotations

from collections import deque
import hashlib
import json
from pathlib import Path
import threading

from .calibration_run import once
from . import repository_tools as repo
from .runner import RunnerError, sha256_file, utc_now


TOOLS = {"read", "write", "edit", "bash"}
POLICY = "opencode-repository-tools-v5"
# Measured in completed model turns, not individual parallel tool calls.
CYCLES = ((1, 4), (2, 3), (3, 3), (4, 3))
DENIAL_LIMIT = 8


def check_call(call, ws, visible, writable, command):
    f = call["function"]
    args, tool = f["arguments"], f["name"]
    if tool not in TOOLS or not isinstance(args, dict):
        raise RunnerError("Unsupported tool")
    if tool == "bash":
        if ((args.get("command") != command and not repo.bridge(args.get("command"), "opencode"))
                or args.get("workdir", str(ws)) not in (".", str(ws))
                or set(args) - {"command", "workdir", "description", "timeout"}):
            raise RunnerError("Expected workspace query or public test command")
        return
    target = ws / args["filePath"]
    allowed = visible if tool == "read" else writable
    if (not target.is_relative_to(ws) or str(target.relative_to(ws)) not in allowed
            or target.resolve() != target or not target.is_file()):
        raise RunnerError("Tool path outside task contract")


def feedback(tool, command):
    if tool == "bash":
        return ("Denied by the benchmark. No command ran. " + repo.reader.HELP +
                "\nExact public-test command in the workspace root:\n" + command)
    scope = "Readable" if tool == "read" else "Writable"
    return (f"Denied by the benchmark. No file operation ran. Use a relative filePath exactly as listed "
            f"under {scope} files in the task. Do not invent a workspace prefix.")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def refusal(row):
    # Omit all required tool arguments. Distinct denials must not appear
    # identical to the CLI, while genuine repetitions keep the same marker.
    return {"benchmarkDenial": digest([row["tool"], row["arguments"]])}


class Repetition:
    """Compare complete tool batches, preserving changing results and workspace progress."""
    def __init__(self):
        self.recent = deque(maxlen=max(width * count for width, count in CYCLES))
        self.denied = 0

    def observe(self, calls, state):
        if not calls:
            self.recent.clear()
            self.denied = 0
            return None
        self.denied = self.denied + 1 if all(c["denied"] for c in calls) else 0
        # Ignore call IDs, explanations and time allowances. Preserve all file contents,
        # arguments affecting the action, tool results and the resulting workspace.
        batch = [(c["tool"], {k: v for k, v in c["args"].items() if k not in ("description", "timeout")},
                  c["denied"], c["result"]) for c in calls]
        self.recent.append(digest([batch, state]))
        recent = list(self.recent)
        for width, count in CYCLES:
            length = width * count
            if len(recent) >= length and recent[-length:] == recent[-width:] * count:
                return {"reason": "repeated_tool_cycle", "period": width, "repetitions": count,
                        "turns": length, "fingerprints": recent[-length:]}
        if self.denied >= DENIAL_LIMIT:
            return {"reason": "consecutive_denied_turns", "turns": self.denied}
        return None


class ToolSession:
    """Decorate only OpenCode's backend and context admission, including offline fixtures.

    Never send refused arguments to a capable tool. The pinned CLI rejects the marker
    during schema validation, retains the call ID and returns a tool error. Before
    rendering the next model prompt, restore that call and the actual policy reason.
    """
    def __init__(self, backend, admission, directory):
        self.backend = backend
        self.admission = admission
        self.context_tokens = admission.context_tokens
        self.directory = Path(directory)
        self.task = None
        self.turn = 0
        self.rejected = {}
        self.seen = set()
        self.pending = []
        self.repetition = Repetition()
        self.stop = None
        self.stopped = threading.Event()

    def __getattr__(self, name):
        return getattr(self.backend, name)

    def set_task(self, ws, visible, writable, command):
        self.task = ws, visible, writable, command
        self.queries = repo.Queries("opencode", command) if (ws.parent / repo.SCRIPT).is_file() else None
        if hasattr(self.backend, "set_task"):
            self.backend.set_task(*self.task)

    def halt(self, code, **detail):
        if self.stop is None:
            self.stop = {"policy": POLICY, "at": utc_now(), "code": code,
                         "model_turns": self.turn, **detail}
            once(self.directory / "stop.json", self.stop)
            self.stopped.set()

    def admit(self, native):
        if self.stop:
            raise RunnerError(self.stop["code"])
        if self.task is None:
            raise RunnerError("OpenCode request before workspace admission")
        tools = {t["function"]["name"]: t["function"]["parameters"] for t in native.get("tools", [])}
        if set(tools) != TOOLS or not all(schema.get("required") for schema in tools.values()):
            raise RunnerError("Unqualified OpenCode tools or empty input schema")
        if self.queries:
            self.queries.restore(native)
        calls, replies = {}, {}
        for msg in native["messages"]:
            for call in msg.get("tool_calls", []):
                calls[call["id"]] = call["function"]
            if msg["role"] == "tool":
                replies[msg["tool_call_id"]] = msg
        if calls.keys() != self.seen or replies.keys() != self.seen:
            raise RunnerError("OpenCode dropped or added tool history")
        for key, rejection in self.rejected.items():
            f, reply = calls[key], replies[key]
            if (f["name"] != rejection["tool"] or f["arguments"] != refusal(rejection) or
                    "invalid arguments" not in reply["content"]):
                raise RunnerError("Missing or unexpected native tool denial")
            f["arguments"] = rejection["arguments"]
            reply["content"] = rejection["feedback"]
        if self.turn:
            batch = [{"tool": calls[k]["name"], "args": calls[k]["arguments"],
                      "denied": k in self.rejected, "result": replies[k]["content"]}
                     for k in self.pending]
            ws, _, writable, _ = self.task
            state = {p: sha256_file(ws / p) for p in writable}
            reason = self.repetition.observe(batch, state)
            if reason:
                self.halt("tool_loop", **reason, last_call_ids=self.pending,
                          last_tools=[c["tool"] for c in batch])
                raise RunnerError("OpenCode tool loop: " + reason["reason"])
        # The model always sees the corrected tool history, including during counting.
        return self.admission.admit(native)

    def stream_chat(self, payload):
        if self.stop or not self.task:
            raise RunnerError("OpenCode tool session unavailable")
        self.turn += 1
        self.pending = []
        for event in self.backend.stream_chat(payload):
            message = event.get("message", {})
            calls = message.get("tool_calls", [])
            safe = []
            for call in calls:
                f = call["function"]
                key = call.get("id") or f"native-{self.turn}-{len(self.pending)}"
                if not isinstance(key, str) or key in self.seen:
                    raise RunnerError("Missing or duplicate OpenCode tool ID")
                if f.get("name") not in TOOLS or not isinstance(f.get("arguments"), dict):
                    raise RunnerError("Malformed OpenCode tool envelope")
                self.seen.add(key)
                self.pending.append(key)
                try:
                    check_call(call, *self.task)
                except (KeyError, TypeError, ValueError, RunnerError) as exc:
                    row = {"policy": POLICY, "turn": self.turn, "call_id": key,
                           "tool": f["name"], "arguments": f["arguments"], "reason": str(exc),
                           "feedback": feedback(f["name"], self.task[-1])}
                    self.rejected[key] = row
                    once(self.directory / f"denial-{self.turn:04d}-{len(self.pending):03d}.json",
                         {**row, "original_event": event})
                    safe.append({**call, "function": {**f, "arguments": refusal(row)}})
                else:
                    if f["name"] == "bash" and f["arguments"]["command"] != self.task[-1]:
                        args = self.queries.route(f["arguments"]) if self.queries else None
                        if not args:
                            raise RunnerError("Workspace query helper missing")
                        call = {**call, "function": {**f, "arguments": args}}
                    safe.append(call)
            yield {**event, "message": {**message, "tool_calls": safe}} if calls else event
