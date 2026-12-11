"""Additive binding for Flint's publisher-default reasoning.

No historical profile or gateway behavior is changed. Flint uses its publisher
default without a forced reasoning prefill. Explicit
client controls are audited and overridden by this declared technical condition;
this does not claim that Flint lacks an optional boolean thinking control.
Supplied reasoning/tool correlations are preserved.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
import re

from .core_model_profiles import SAMPLING_KEYS, binding_sha256
from .core_profile_gateway import CoreProfileGateway
from .external_cli_native import _keys, _text

ROOT = Path(__file__).resolve().parents[1]
CONDITION = "flint-publisher-default-profile-v0.1"


def profile(registry: Path) -> dict:
    value = json.loads(registry.read_text())
    if value.get("schema_version") != "flint-starting-profile-v1" or len(value.get("profiles", [])) != 1:
        raise ValueError("Exactly one explicit Flint profile is required")
    p = value["profiles"][0]
    if (p.get("model") != "flint-1.1:40b-a2b-nvfp4"
            or not isinstance(p.get("profile_id"), str) or not p["profile_id"]
            or not re.fullmatch(r"[a-f0-9]{64}", p.get("model_digest", ""))
            or p.get("ollama_version") != "0.40.17"
            or p.get("reasoning_control") != "model_default_no_prefill"
            or "think" in p or p.get("history_policy") != "preserve_supplied"
            or p.get("renderer") != "flint" or p.get("parser") != "flint"):
        raise ValueError("Flint identity/reasoning policy is incomplete or changed")
    if type(p.get("maximum_context_tokens")) is not int or not 1024 <= p["maximum_context_tokens"] <= 262144:
        raise ValueError("Unqualified Flint context maximum")
    sampling = p.get("sampling")
    if not isinstance(sampling, dict) or not sampling or set(sampling) - SAMPLING_KEYS:
        raise ValueError("Unknown Flint sampling fields")
    for key, v in sampling.items():
        if type(v) not in (int, float) or not math.isfinite(v):
            raise ValueError("Invalid sampler number")
        if key == "top_k":
            valid = type(v) is int and 0 <= v <= 100000
        elif key in {"top_p", "min_p"}:
            valid = 0 <= v <= 1
        elif key == "presence_penalty":
            valid = -2 <= v <= 2
        else:
            valid = 0 <= v <= 10
        if not valid:
            raise ValueError("Sampler outside supported range")
    return copy.deepcopy(p)


def condition(registry: Path, *, context: int = 131072, output: int = 131071, seed: int = 42) -> dict:
    value = {"profile_id": CONDITION, "candidate": profile(registry),
             "limits": {"num_ctx": context, "num_predict": output, "seed": seed, "keep_alive": "5m"}}
    validate_condition(value, registry)
    return value


def validate_condition(value: dict, registry: Path) -> dict:
    if not isinstance(value, dict) or set(value) != {"profile_id", "candidate", "limits"} or value["profile_id"] != CONDITION:
        raise ValueError("Unknown Flint condition")
    p = profile(registry)
    if json.dumps(value["candidate"], sort_keys=True) != json.dumps(p, sort_keys=True):
        raise ValueError("Flint profile changed")
    limits = value["limits"]
    if not isinstance(limits, dict) or set(limits) != {"num_ctx", "num_predict", "seed", "keep_alive"}:
        raise ValueError("Explicit capacity/seed/residency required")
    if (type(limits["num_ctx"]) is not int or not 1024 <= limits["num_ctx"] <= p["maximum_context_tokens"]
            or type(limits["num_predict"]) is not int or not 1 <= limits["num_predict"] < limits["num_ctx"]
            or type(limits["seed"]) is not int or not 0 <= limits["seed"] < 2**32
            or limits["keep_alive"] != "5m"):
        raise ValueError("Invalid Flint limits")
    return p


def validate_deployment(value: dict, *, registry: Path, runtime: dict, tag: dict, show: dict) -> dict:
    p = validate_condition(value, registry)
    if (runtime.get("version") != p["ollama_version"] or tag.get("name") != p["model"]
            or tag.get("digest") != p["model_digest"]
            or show.get("renderer") != "flint" or show.get("parser") != "flint"
            or not {"completion", "tools", "thinking"}.issubset(show.get("capabilities", []))
            or show.get("thinking") is not None):
        raise ValueError("Flint deployment or model-managed reasoning identity drift")
    maximum = show.get("model_info", {}).get("flint.context_length")
    if type(maximum) is not int or value["limits"]["num_ctx"] > maximum:
        raise ValueError("Flint context exceeds advertised architecture capacity")
    return {"profile_binding_sha256": binding_sha256(value),
            "reasoning_control": "model_default_no_prefill", "upstream_think_parameter": "omitted",
            "requested_context": value["limits"]["num_ctx"], "architecture_context_maximum": maximum,
            "observed_runtime_context": None, "no_full_window_stress_claim": True}


def _messages(sources: list, *, native: bool) -> tuple[list, dict]:
    messages, calls, resolved, pending_native = [], {}, set(), []
    audit = {"history_policy": "preserve_supplied", "reasoning_characters_supplied": 0,
             "reasoning_characters_preserved": 0, "reasoning_characters_dropped": 0}
    for source in sources:
        _keys(source, {"role", "content", "thinking", "tool_name", "tool_calls", "tool_call_id"} if native
              else {"role", "content", "name", "tool_calls", "tool_call_id", "reasoning_content"})
        role = source.get("role")
        if role not in {"system", "user", "assistant", "tool"}:
            raise ValueError("Only text/tool messages are qualified")
        m = {"role": role, "content": _text(source.get("content"))}
        reasoning = _text(source.get("thinking" if native else "reasoning_content"))
        if reasoning:
            if role != "assistant":
                raise ValueError("Reasoning outside assistant history")
            if m["content"].lstrip().startswith("<think>"):
                raise ValueError("Ambiguous duplicate reasoning encoding")
            m["thinking"] = reasoning
            audit["reasoning_characters_supplied"] += len(reasoning)
            audit["reasoning_characters_preserved"] += len(reasoning)
        if source.get("tool_calls"):
            if role != "assistant" or not isinstance(source["tool_calls"], list):
                raise ValueError("Invalid tool calls")
            m["tool_calls"] = []
            for call in source["tool_calls"]:
                _keys(call, {"id", "index", "type", "function"})
                f = call.get("function")
                _keys(f, {"name", "arguments", "index"} if native else {"name", "arguments"})
                if not isinstance(f.get("name"), str) or not f["name"]:
                    raise ValueError("Missing tool name")
                args = f.get("arguments")
                if isinstance(args, str):
                    args = json.loads(args)
                if not isinstance(args, dict):
                    raise ValueError("Tool arguments must be an object")
                item = {"type": "function", "function": {"name": f["name"], "arguments": args}}
                call_id = call.get("id")
                if call_id is not None:
                    if not isinstance(call_id, str) or not call_id or call_id in calls:
                        raise ValueError("Invalid or duplicated tool correlation")
                    calls[call_id] = f["name"]
                    item["id"] = call_id
                elif not native:
                    raise ValueError("OpenAI tool call lacks correlation id")
                else:
                    pending_native.append(f["name"])
                m["tool_calls"].append(item)
        if role == "tool":
            call_id = source.get("tool_call_id")
            name = source.get("tool_name" if native else "name")
            if call_id is not None:
                if call_id not in calls or call_id in resolved or name not in (None, calls[call_id]):
                    raise ValueError("Unmatched or repeated tool result")
                resolved.add(call_id)
                m.update(tool_name=calls[call_id], tool_call_id=call_id)
            elif native and isinstance(name, str) and name:
                # Native Ollama uses tool_name without OpenAI correlation IDs.
                if name not in pending_native:
                    raise ValueError("Unmatched native tool result")
                pending_native.remove(name)
                m["tool_name"] = name
            else:
                raise ValueError("Unmatched tool result")
        elif source.get("tool_name") or source.get("name") or source.get("tool_call_id"):
            raise ValueError("Named non-tool message")
        messages.append(m)
    return messages, audit


class FlintBinding:
    def __init__(self, value: dict, *, registry_path: Path):
        self.registry_path = Path(registry_path)
        self.condition = copy.deepcopy(value)
        self.profile = validate_condition(value, self.registry_path)
        self.sha256 = binding_sha256(value)
        self.profile_sha256 = binding_sha256(self.profile)
        paths = [*sorted((ROOT / "local_llm_benchmark").glob("*.py")), self.registry_path]
        self.sources = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

    def validate_sources(self):
        if any(hashlib.sha256(Path(p).read_bytes()).hexdigest() != h for p, h in self.sources.items()):
            raise ValueError("Flint binding source drift")

    def prepare(self, payload: dict, *, api: str) -> tuple[dict, dict]:
        if (binding_sha256(self.condition) != self.sha256 or binding_sha256(self.profile) != self.profile_sha256
                or validate_condition(self.condition, self.registry_path) != self.profile):
            raise ValueError("Flint binding drift")
        native = api == "native"
        if api not in {"native", "openai"} or not isinstance(payload, dict) or payload.get("model") != self.profile["model"]:
            raise ValueError("Unbound model/API")
        _keys(payload, {"model", "messages", "tools", "stream", "format", "options", "think", "keep_alive", "truncate", "shift"} if native
              else {"model", "messages", "tools", "stream", "stream_options", "seed", "max_tokens", "max_completion_tokens", "reasoning_effort", "tool_choice", "store", *SAMPLING_KEYS})
        if type(payload.get("stream", False)) is not bool or not isinstance(payload.get("messages"), list):
            raise ValueError("Invalid stream/messages")
        if not native and (payload.get("stream_options", {}) not in ({}, {"include_usage": True})
                           or payload.get("tool_choice", "auto") != "auto" or payload.get("store", False) is not False):
            raise ValueError("Unsupported OpenAI request promise")
        if native:
            options = payload.get("options", {})
            if not isinstance(options, dict) or set(options) - {*SAMPLING_KEYS, "seed", "num_ctx", "num_predict"}:
                raise ValueError("Unknown native generation controls")
        messages, history = _messages(payload["messages"], native=native)
        limits = self.condition["limits"]
        request = {"model": self.profile["model"], "messages": messages, "stream": True,
                   "keep_alive": limits["keep_alive"], "truncate": False, "shift": False,
                   "options": {**self.profile["sampling"], "seed": limits["seed"],
                               "num_ctx": limits["num_ctx"], "num_predict": limits["num_predict"]}}
        if native and "format" in payload:
            request["format"] = copy.deepcopy(payload["format"])
        if "tools" in payload:
            if not isinstance(payload["tools"], list):
                raise ValueError("Tools must be an array")
            tools = copy.deepcopy(payload["tools"])
            for tool in tools:
                _keys(tool, {"type", "function"})
                if tool.get("type") != "function":
                    raise ValueError("Only function tools are qualified")
                f = tool.get("function")
                _keys(f, {"name", "description", "parameters", "strict"})
                if not isinstance(f.get("name"), str) or not f["name"] or not isinstance(f.get("parameters"), dict):
                    raise ValueError("Function name/schema required")
                if "strict" in f:
                    if f["strict"] is not False:
                        raise ValueError("Strict tool promises are unqualified")
                    del f["strict"]
            request["tools"] = tools
        return request, {"overlay_id": CONDITION, "profile_binding_sha256": self.sha256,
                         "control_policy": "controller_owned_sampling_exact_context_model_managed_reasoning",
                         "reasoning_control": "model_default_no_prefill", "upstream_think_parameter": "omitted",
                         "original_controls": {k: copy.deepcopy(v) for k, v in payload.items() if k not in {"messages", "tools", "format"}},
                         "history": history}


class FlintGateway(CoreProfileGateway):
    def __enter__(self):
        # Reuse the qualified handler, wire audit and usage checks. Only the
        # new condition's deployment validator replaces the legacy one.
        try:
            self.binding.validate_sources()
            self.directory.mkdir(parents=True, exist_ok=False)
            runtime = self.backend.version()
            tag = next((t for t in self.backend.list_models()["models"] if t.get("name") == self.binding.profile["model"]), {})
            show = self.backend.show_model(self.binding.profile["model"])
            self.metadata = {"runtime": runtime, "tag": tag, "show": show}
            proof = validate_deployment(self.binding.condition, registry=self.binding.registry_path, **self.metadata)
            for name, value in [("deployment", self.metadata), ("binding", self.binding.condition), ("admission", proof)]:
                (self.directory / (name + ".json")).write_text(json.dumps(value, indent=2) + "\n")
            self.thread.start()
            return self
        except Exception:
            self.server.server_close()
            raise


from .core_profile import ProfileSession


class FlintSession(ProfileSession):
    def stamp(self):
        value = super().stamp()
        value.update(overlay_id=CONDITION, reasoning_control="model_default_no_prefill",
                     native_thinking_control="publisher default; model chooses reasoning; no upstream think parameter")
        return value
