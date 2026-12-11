"""Additive six-profile binding and practical-text lifecycle.

Established preserve/native profiles delegate byte-for-byte to the existing
binding. Gemma's native history policy and Ornith's native replay encoding are
implemented here, without changing any historical runner or profile.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import struct
import time
import urllib.request

from .calibration_run import once
from .core_live_qualification import Backend, runner_identity
from .core_comparison_cells import CellLimit
from .core_model_profiles import validate_condition
from .core_profile import ProfileBinding, OVERLAY_ID
from .practical_calibration import materials


class SixProfileBinding(ProfileBinding):
    def prepare(self, payload, *, api):
        special = (self.profile["history_policy"] != "preserve_supplied"
                   or self.profile.get("reasoning_replay_encoding") == "content_think_tags")
        if api != "native" or not special:
            return super().prepare(payload, api=api)
        validate_condition(self.condition, self.profile["model"], registry_path=self.registry_path)
        # The base binding's immutable hashes still guard this separate path.
        from .core_model_profiles import binding_sha256
        if binding_sha256(self.condition) != self.sha256 or binding_sha256(self.profile) != self.profile_sha256:
            raise ValueError("Six-profile binding drift")
        allowed = {"model", "messages", "tools", "stream", "format", "options", "think", "keep_alive", "truncate", "shift"}
        if (not isinstance(payload, dict) or set(payload) - allowed
                or payload.get("model") != self.profile["model"] or not isinstance(payload.get("messages"), list)
                or type(payload.get("stream", True)) is not bool):
            raise ValueError("Invalid six-profile native request")
        options = payload.get("options", {})
        if not isinstance(options, dict) or set(options) - {"temperature", "top_p", "top_k", "min_p",
                "presence_penalty", "repeat_penalty", "seed", "num_ctx", "num_predict"}:
            raise ValueError("Unknown native options")
        request = copy.deepcopy(payload)
        messages = request["messages"]
        if any(not isinstance(m, dict) or m.get("images")
               or m.get("role") not in {"system", "user", "assistant", "tool"} for m in messages):
            raise ValueError("Only text/tool messages are admitted")
        last_user = max((i for i, m in enumerate(messages) if m["role"] == "user"), default=-1)
        audit = {"history_policy": self.profile["history_policy"],
                 "reasoning_replay_encoding": self.profile.get("reasoning_replay_encoding", "native_thinking"),
                 "reasoning_characters_supplied": 0, "reasoning_characters_preserved": 0, "reasoning_characters_dropped": 0}
        for i, message in enumerate(messages):
            reasoning = message.pop("thinking", "")
            if not isinstance(reasoning, str) or reasoning and message["role"] != "assistant":
                raise ValueError("Invalid native reasoning replay")
            if not reasoning:
                continue
            audit["reasoning_characters_supplied"] += len(reasoning)
            preserve = self.profile["history_policy"] == "preserve_supplied" or bool(message.get("tool_calls")) and i > last_user
            if not preserve:
                audit["reasoning_characters_dropped"] += len(reasoning)
                continue
            if audit["reasoning_replay_encoding"] == "content_think_tags":
                content = message.get("content", "")
                if not isinstance(content, str) or any(t in s for t in ("<think>", "</think>") for s in (reasoning, content)):
                    raise ValueError("Ambiguous native thinking delimiters")
                message["content"] = "<think>\n" + reasoning + "\n</think>\n\n" + content
            else:
                message["thinking"] = reasoning
            audit["reasoning_characters_preserved"] += len(reasoning)
        limits = self.condition["limits"]
        request.update(stream=True, think=self.profile["think"], keep_alive=limits["keep_alive"], truncate=False, shift=False,
                       options={**self.profile["sampling"], "seed": limits["seed"],
                                "num_ctx": limits["num_ctx"], "num_predict": limits["num_predict"]})
        return request, {"overlay_id": OVERLAY_ID, "profile_binding_sha256": self.sha256,
                         "control_policy": "controller_owned_exact_context_admission",
                         "original_controls": {k: v for k, v in payload.items() if k not in {"messages", "tools", "format"}},
                         "history": audit}


class SixProfileBackend(Backend):
    """Use the exact GGUF runner tokenizer without assuming BOS/EOS flags."""
    def stream_chat(self, payload):
        if self.generations >= self.maximum_requests:
            raise CellLimit("emergency_model_request_guard")
        yield from super().stream_chat(payload)

    def count(self, prompt):
        if self.local_count is not None:
            return self.local_count(prompt)
        current = runner_identity(self.tokenizer["model_blob"])
        if self.runner is None:
            self.runner = current
            once(self.directory / "tokenizer-runner.json", {**current,
                 "executable_sha256": hashlib.sha256(Path(current["executable"]).read_bytes()).hexdigest(),
                 "source_basis": "Pinned Ollama completionPromptForRequest tokenizes rendered prompt with add_special=true; exact live runner used. Usage parity is checked on every completed request.",
                 "gguf_metadata_prefix": self.tokenizer["metadata_prefix"]})
        if current != self.runner:
            raise ValueError("Tokenizer runner identity changed")
        payload = {"content": prompt, "add_special": True}
        request = urllib.request.Request(f"http://127.0.0.1:{current['port']}/tokenize",
                    json.dumps(payload).encode(), {"Content-Type": "application/json"})
        with self.opener.open(request, timeout=max(.001, self.deadline-time.monotonic())) as response:
            value = json.load(response)
        tokens = value.get("tokens")
        if not isinstance(tokens, list) or not tokens or any(type(t) is not int for t in tokens):
            raise ValueError("Missing exact runner token IDs")
        once(self.directory / f"token-count-{self.renders:04d}.json", {"runner": current, "add_special": True,
             "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "tokens": tokens, "token_count": len(tokens)})
        return len(tokens)


def gguf_metadata_prefix(path):
    """Read/hash bounded metadata only, never traverse weight tensors."""
    maximum = 128 * 1024 * 1024
    with Path(path).open("rb") as stream:
        def take(n):
            if n < 0 or stream.tell() + n > maximum:
                raise ValueError("GGUF metadata exceeds bounded reader")
            raw = stream.read(n)
            if len(raw) != n:
                raise ValueError("Truncated GGUF metadata")
            return raw
        def number(fmt):
            return struct.unpack("<" + fmt, take(struct.calcsize("<" + fmt)))[0]
        def string():
            return take(number("Q")).decode("utf-8")
        def value(kind, keep=False, depth=0):
            if depth > 2:
                raise ValueError("Unexpected nested GGUF metadata")
            if kind == 8:
                raw = take(number("Q"))
                return raw.decode("utf-8") if keep else None
            if kind == 9:
                element, count = number("I"), number("Q")
                if count > 2000000:
                    raise ValueError("GGUF array exceeds guard")
                for _ in range(count):
                    value(element, False, depth + 1)
                return None
            formats = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
            if kind not in formats:
                raise ValueError("Unknown GGUF metadata type")
            result = number(formats[kind])
            return result if keep else None
        if take(4) != b"GGUF" or number("I") not in {2, 3}:
            raise ValueError("Unknown GGUF header")
        tensors, count = number("Q"), number("Q")
        if count > 100000:
            raise ValueError("GGUF metadata key guard")
        selected = {}
        for _ in range(count):
            key, kind = string(), number("I")
            keep = key in {"general.architecture", "tokenizer.ggml.add_bos_token", "tokenizer.ggml.add_eos_token",
                           "tokenizer.ggml.bos_token_id", "tokenizer.ggml.eos_token_id"}
            parsed = value(kind, keep)
            if keep:
                selected[key] = parsed
        length = stream.tell()
        stream.seek(0)
        digest = hashlib.sha256(take(length)).hexdigest()
    return {"metadata_prefix_bytes": length, "metadata_prefix_sha256": digest,
            "metadata_keys": count, "tensor_count": tensors, "selected": selected,
            "weight_tensor_bytes_rehashed": False}


def practical_lifecycle(root, cell, output, client):
    """Exactly the existing candidate-visible source package, one native call."""
    data = materials(root, cell["case_path"])
    profile, limits = cell["condition"]["candidate"], cell["condition"]["limits"]
    request = {"model": profile["model"], "messages": data["messages"], "stream": True,
               "think": profile["think"], "keep_alive": limits["keep_alive"],
               "options": {**profile["sampling"], "seed": limits["seed"], "num_ctx": limits["num_ctx"], "num_predict": limits["num_predict"]}}
    output.mkdir(parents=True, exist_ok=False)
    once(output / "materials.json", {"case_id": data["case"]["case_id"], "artifact_hashes": data["artifact_hashes"],
         "calibration_only": True, "judge_only_delivered": False})
    once(output / "request.json", request)
    events = []
    with (output / "response.ndjson").open("x") as sink:
        for event in client.stream_chat(request):
            sink.write(json.dumps(event, ensure_ascii=False) + "\n")
            sink.flush()
            events.append(event)
    terminal = [event for event in events if event.get("done") is True]
    if len(terminal) != 1 or events[-1] is not terminal[0]:
        raise ValueError("No unique final native event")
    answer = "".join(e.get("message", {}).get("content", "") for e in events)
    (output / "answer.md").write_text(answer)
    (output / "thinking.txt").write_text("".join(e.get("message", {}).get("thinking", "") for e in events))
    result = {"record_path": str(output / "record.json"), "status": "complete", "case_id": data["case"]["case_id"],
              "task_status": "pending_semantic_review", "semantic_review_required": True,
              "deterministic_verified_success": None, "generation_complete": terminal[0].get("done_reason") == "stop",
              "word_count": len(answer.split()), "nonempty": bool(answer.strip()), "existing_scores_imported": False}
    once(output / "record.json", result)
    return result
