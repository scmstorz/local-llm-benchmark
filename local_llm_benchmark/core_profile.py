"""Explicit profile overlay for a NEW core-suite condition, never a legacy default.

The controller owns thinking/sampling/output admission. Original client controls
are recorded, including caps imposed by a CLI. A real generation requires exact
render/tokenizer admission; the architecture maximum alone is insufficient.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import copy
import hashlib
from pathlib import Path
import time
from urllib.parse import urlsplit

from .core_model_profiles import binding_sha256, validate_condition
from .core_profiled_native import native_request

REGISTRY = Path(__file__).resolve().parents[1] / "models/core-comparison-profiles-v0.1.json"
OVERLAY_ID = "core-model-profile-overlay-v0.1"
_ACTIVE = ContextVar("core_profile_overlay", default=None)


class ProfileBinding:
    def __init__(self, condition: dict, *, registry_path: Path = REGISTRY):
        self.registry_path = Path(registry_path)
        self.condition = copy.deepcopy(condition)
        self.profile = validate_condition(condition, condition["candidate"]["model"],
                                          registry_path=self.registry_path)
        self.sha256 = binding_sha256(condition)
        self.profile_sha256 = binding_sha256(self.profile)
        root = Path(__file__).resolve().parents[1]
        sources = [*sorted((root/"local_llm_benchmark").glob("*.py")), self.registry_path]
        self.sources = {str(p.relative_to(root)) if p.is_relative_to(root) else str(p):
                        hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}

    def validate_sources(self):
        root = Path(__file__).resolve().parents[1]
        for relative, expected in self.sources.items():
            if hashlib.sha256((root/relative).read_bytes()).hexdigest() != expected:
                raise ValueError("Core profile implementation or registry drift")

    def prepare(self, payload: dict, *, api: str) -> tuple[dict, dict]:
        if (binding_sha256(self.condition) != self.sha256
                or binding_sha256(self.profile) != self.profile_sha256
                or validate_condition(self.condition, self.profile["model"], registry_path=self.registry_path) != self.profile):
            raise ValueError("Core model profile drift")
        if not isinstance(payload, dict) or payload.get("model") != self.profile["model"]:
            raise ValueError("Unbound model in core profile request")
        original = copy.deepcopy(payload)
        limits = self.condition["limits"]
        if api == "openai":
            normalized = copy.deepcopy(payload)
            # These are explicitly controller-owned in THIS new condition. Do
            # not change the strict legacy translator's conflict/cap policy.
            for key in (*self.profile["sampling"], "seed", "reasoning_effort",
                        "max_tokens", "max_completion_tokens"):
                normalized.pop(key, None)
            # Reject unknown sampling rather than silently hiding it.
            normalized.update(self.profile["sampling"], seed=limits["seed"])
            # Pi 0.84.4 advertises non-strict function schemas explicitly. The
            # native API has no equivalent strict flag; false adds no promise.
            # Refuse true rather than silently weakening schema enforcement.
            for tool in normalized.get("tools", []):
                function = tool.get("function", {})
                if "strict" in function:
                    if function["strict"] is not False:
                        raise ValueError("Strict OpenAI function schemas are not qualified")
                    del function["strict"]
            request, history = native_request(normalized, self.condition,
                                               registry_path=self.registry_path)
        elif api == "native":
            allowed = {"model", "messages", "tools", "stream", "format", "options",
                       "think", "keep_alive", "truncate", "shift"}
            if set(payload) - allowed or not isinstance(payload.get("messages"), list):
                raise ValueError("Unknown native core request fields")
            if type(payload.get("stream", True)) is not bool:
                raise ValueError("Invalid stream flag")
            for message in payload["messages"]:
                if (not isinstance(message, dict) or message.get("images")
                        or message.get("role") not in {"system", "user", "assistant", "tool"}):
                    raise ValueError("Only text/tool messages are admitted")
            options = payload.get("options", {})
            allowed_options = {*self.profile["sampling"], "temperature", "top_p", "top_k",
                               "min_p", "presence_penalty", "repeat_penalty", "seed",
                               "num_ctx", "num_predict"}
            if not isinstance(options, dict) or set(options) - allowed_options:
                raise ValueError("Unknown native options")
            request = copy.deepcopy(payload)
            # All three current core candidates preserve supplied native history.
            # Do not fabricate reasoning that the harness did not retain.
            if self.profile["history_policy"] != "preserve_supplied":
                raise ValueError("Native history policy needs a separate implementation")
            history = {"history_policy": "preserve_supplied",
                       "reasoning_characters_supplied": sum(len(m.get("thinking", ""))
                                                            for m in request["messages"])}
        else:
            raise ValueError("Unknown client API")
        request.update(stream=True, think=self.profile["think"], keep_alive=limits["keep_alive"],
                       truncate=False, shift=False,
                       options={**self.profile["sampling"], "seed": limits["seed"],
                                "num_ctx": limits["num_ctx"], "num_predict": limits["num_predict"]})
        audit = {"overlay_id": OVERLAY_ID, "profile_binding_sha256": self.sha256,
                 "control_policy": "controller_owned_exact_context_admission",
                 "original_controls": {k: v for k, v in original.items()
                                       if k not in {"messages", "tools", "format"}},
                 "history": history}
        return request, audit


class ProfileSession:
    """One trial's immutable profile/deadline, explicitly supplied by controller.

    Creating/activating this object makes no network calls. A gateway must own
    the selected origin. Reuse the SAME deadline for every lifecycle action.
    """
    def __init__(self, binding: ProfileBinding, *, origin: str, deadline: float):
        parsed = urlsplit(origin)
        if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.path
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or parsed.port is None or not 1024 <= parsed.port <= 65535 or parsed.port == 11434):
            raise ValueError("An explicit non-Ollama loopback gateway is required")
        if type(deadline) not in {int, float} or not 0 < deadline-time.monotonic() <= 3600:
            raise ValueError("One shared future trial deadline of at most 60 minutes is required")
        self.binding, self.origin, self.deadline = binding, origin, deadline
        self.port = parsed.port

    def stamp(self) -> dict:
        return {"overlay_id": OVERLAY_ID, "profile_binding_sha256": self.binding.sha256,
                "condition": copy.deepcopy(self.binding.condition), "gateway_origin": self.origin,
                "source_sha256": dict(self.binding.sources),
                "aggregate_token_limit": None, "maximum_trial_seconds": 3600,
                "deadline_monotonic": self.deadline,
                "native_thinking_control": "gateway; CLI reasoning enums are not authoritative"}


def active() -> ProfileSession | None:
    return _ACTIVE.get()


@contextmanager
def activate(session: ProfileSession):
    if active() is not None:
        raise ValueError("Nested core profile sessions are unsupported")
    token = _ACTIVE.set(session)
    try:
        from .core_profile_adapters import configured
        with configured(session):
            yield session
    finally:
        _ACTIVE.reset(token)


def route_host(host: str) -> str:
    session = active()
    if session is None:
        return host
    normalized = host.rstrip("/")
    if normalized not in {"http://127.0.0.1:11434", "http://localhost:11434", session.origin}:
        raise ValueError("Core profile session cannot use another backend")
    return session.origin


def network_destination() -> str:
    session = active()
    return f"localhost:{session.port}" if session else "localhost:11434"


def network_origin() -> str:
    return "http://127.0.0.1:" + network_destination().split(":")[-1]


def protocol_overlay(protocol: dict) -> dict:
    session = active()
    if session is None:
        return protocol
    result = copy.deepcopy(protocol)
    profile, limits = session.binding.profile, session.binding.condition["limits"]
    inference = result["inference_defaults"]
    inference.update(temperature=profile["sampling"]["temperature"], seed=limits["seed"],
                     think=profile["think"], keep_alive=limits["keep_alive"], num_ctx=limits["num_ctx"])
    for key in ("num_predict", "num_predict_per_turn"):
        if key in inference:
            inference[key] = limits["num_predict"]
    for key in ("request_timeout_seconds", "timeout_seconds"):
        if key in inference:
            inference[key] = 3600
    if "normal_capability_limits" in result:
        result["normal_capability_limits"].update(maximum_active_wall_time_seconds=3600,
                                                provider_request_timeout_seconds=3600)
    result["condition_overlay"] = session.stamp()
    return result


def record_overlay(value):
    session = active()
    if session is None or not isinstance(value, dict) or "run_id" not in value:
        return value
    stamp = session.stamp()
    old = value.get("condition_overlay")
    if old is not None and old != stamp:
        raise ValueError("Cannot rebind an existing run to another profile session")
    return {**value, "condition_overlay": stamp}


def external_protocol_overlay(protocol: dict) -> dict:
    session = active()
    if session is None:
        return protocol
    result = copy.deepcopy(protocol)
    limits = session.binding.condition["limits"]
    result.update(normal_wall_time_seconds=3600, provider_timeout_seconds=3600)
    # The outer gateway owns native controls; avoid stacking the old off bridge.
    result.pop("provider_profile", None)
    for spec in result["harnesses"].values():
        spec.update(context_window=limits["num_ctx"], max_tokens_per_request=limits["num_predict"],
                    temperature=session.binding.profile["sampling"]["temperature"])
    result["condition_overlay"] = session.stamp()
    return result
