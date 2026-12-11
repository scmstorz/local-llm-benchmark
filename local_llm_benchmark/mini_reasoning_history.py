"""Opt-in native thinking history for new Mini runs; legacy kernels stay intact."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import hashlib
import importlib
import json
from pathlib import Path
import threading

from .agentic import _verified_relative_artifact
from .runner import sha256_file

POLICY_ID = "mini-native-thinking-history-v0.1"
_LOCK = threading.Lock()
MODULES = ("agentic", "mini_v03_adapter", "log_incident_mini",
           "log_incident_mini_v05", "multi_format_mini")


def stamp():
    return {"policy_id": POLICY_ID, "encoding": "native_thinking",
            "implementation_sha256": sha256_file(Path(__file__)),
            "source": "actual_model_response_only"}


def assistant_from_events(events):
    """Keep exact model text and thinking separate; never parse thoughts as actions."""
    content, thinking, finished = [], [], False
    for event in events:
        if not isinstance(event, dict) or finished or event.get("error"):
            raise ValueError("Invalid, failed or trailing Mini stream event")
        done = event.get("done", False)
        if type(done) is not bool:
            raise ValueError("Invalid stream completion flag")
        message = event.get("message")
        if message is None:
            message = {}
        if not isinstance(message, dict) or message.get("role", "assistant") != "assistant" or message.get("tool_calls"):
            raise ValueError("Mini requires assistant text with JSON actions")
        for key, parts in (("content", content), ("thinking", thinking)):
            value = message.get(key)
            if value is not None:
                if not isinstance(value, str):
                    raise ValueError("Mini content/thinking must be text")
                parts.append(value)
        finished = done
    if not finished:
        raise ValueError("Mini stream is incomplete")
    result = {"role": "assistant", "content": "".join(content)}
    if thinking and "".join(thinking):
        result["thinking"] = "".join(thinking)
    return result


def _pending(original, writer):
    def write_pending(run_dir, record, messages, loaded):
        policy = stamp()
        turns = record["turns"]
        if not turns:
            if (Path(run_dir) / "run.json").exists() and record.get("mini_history_policy") != policy:
                raise ValueError("Cannot adopt an existing Mini run into a new history policy")
            record["mini_history_policy"] = policy
            return original(run_dir, record, messages, loaded)
        if record.get("mini_history_policy") != policy:
            raise ValueError("Mini history policy missing or changed; no legacy-run adoption")
        last = turns[-1]
        stream = _verified_relative_artifact(Path(run_dir), last["stream"],
                                            last["stream_sha256"], "Mini history source stream")
        response = _verified_relative_artifact(Path(run_dir), last["response"],
                                              last["response_sha256"], "Mini history response")
        assistant = assistant_from_events(json.loads(line) for line in stream.read_text().splitlines())
        expected = response.read_text().rstrip("\n")
        if (len(messages) < 2 or messages[-2] != {"role": "assistant", "content": expected}
                or messages[-1].get("role") != "user" or assistant["content"].rstrip("\n") != expected
                or sum(m.get("role") == "assistant" for m in messages) != len(turns)):
            raise ValueError("Mini response/history correlation failed")
        updated = copy.deepcopy(messages)
        # Existing kernels normalize the visible JSON response's trailing LF.
        # Preserve that action text, adding only exact returned thinking.
        if "thinking" in assistant:
            updated[-2]["thinking"] = assistant["thinking"]
        last["history_replay"] = {"policy_id": POLICY_ID,
                                  "source_stream_sha256": last["stream_sha256"],
                                  "thinking_characters": len(assistant.get("thinking", "")),
                                  "thinking_sha256": hashlib.sha256(assistant.get("thinking", "").encode()).hexdigest()}
        path = _verified_relative_artifact(Path(run_dir), record["artifacts"]["messages"],
                                          record["artifacts"]["messages_sha256"], "Mini messages")
        writer(path, updated)
        record["artifacts"]["messages_sha256"] = sha256_file(path)
        return original(run_dir, record, updated, loaded)
    return write_pending


def _checked_loader(original):
    def load(*args, **kwargs):
        resolved, record = original(*args, **kwargs)
        if record.get("mini_history_policy") != stamp():
            raise ValueError("Mini history policy missing or changed; no legacy-run adoption")
        return resolved, record
    return load


@contextmanager
def configured():
    """Explicit new-run composition; use for the entire start/call/step lifecycle."""
    if not _LOCK.acquire(blocking=False):
        raise ValueError("One Mini history composition per process; no nesting")
    changed = []
    try:
        # Load import aliases before replacing their owners, so aliases are
        # wrapped once rather than composing a wrapper with another wrapper.
        modules = [importlib.import_module("local_llm_benchmark." + name) for name in MODULES]
        for module in modules:
            original = module._write_pending_request
            changed.append((module, "_write_pending_request", original))
            module._write_pending_request = _pending(original, module.write_json)
            loader = "_load_mini_run" if module.__name__.endswith(".agentic") else "_load_run"
            original = getattr(module, loader)
            changed.append((module, loader, original))
            setattr(module, loader, _checked_loader(original))
        yield
    finally:
        for module, name, original in reversed(changed):
            setattr(module, name, original)
        _LOCK.release()
