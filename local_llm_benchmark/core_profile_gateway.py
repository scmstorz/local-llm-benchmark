"""Run-bound native/OpenAI gateway for core-model-profile-overlay-v0.1.

All requests, including tool continuations and CLI compactions, use the same
binding. Backend/render/tokenizer admission is injected explicitly. This module
does not authorize a benchmark, start Ollama, select a tokenizer, or stop users.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time

from .core_profile import ProfileBinding
from .external_cli_native import NativeResponse
from .core_model_profiles import validate_deployment


class CoreProfileGateway(AbstractContextManager):
    def __init__(self, binding: ProfileBinding, *, directory: Path, backend, admission,
                 deadline: float, port: int = 0):
        if admission.context_tokens != binding.condition["limits"]["num_ctx"]:
            raise ValueError("Exact context admission must match the frozen binding")
        if type(deadline) not in {int, float} or not 0 < deadline-time.monotonic() <= 3600:
            raise ValueError("A shared deadline of at most 60 minutes is required")
        self.binding, self.directory, self.backend = binding, Path(directory), backend
        self.admission, self.deadline = admission, deadline
        self.requests, self.lock, self.inflight = [], threading.Lock(), threading.Lock()
        self._entry = threading.Lock()
        self._finishing = threading.Event()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def setup(self):
                super().setup()
                self.connection.settimeout(5)

            def reply(self, status, value):
                body = json.dumps(value).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                values = {"/api/version": owner.metadata["runtime"],
                          "/api/tags": {"models": [owner.metadata["tag"]]},
                          "/v1/models": {"object": "list", "data": [
                              {"id": owner.binding.profile["model"], "object": "model"}]}}
                self.reply(200, values[self.path]) if self.path in values else self.reply(403, {"error": "Unbound endpoint"})

            def do_POST(self):
                if not owner._claim():
                    self.reply(409, {"error": "Concurrent model requests are unsupported"})
                    return
                entry, prefix, started_response = None, None, False
                try:
                    if time.monotonic() >= owner.deadline:
                        raise TimeoutError("Trial deadline expired")
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 8*1024*1024:
                        raise ValueError("Invalid request length")
                    raw = self.rfile.read(length)
                    payload = json.loads(raw)
                    if not isinstance(payload, dict) or payload.get("model") != owner.binding.profile["model"]:
                        raise ValueError("Unbound model")
                    if self.path == "/api/show":
                        owner._finishing.set()
                        self.reply(200, owner.metadata["show"])
                        return
                    if self.path not in {"/api/chat", "/v1/chat/completions"}:
                        raise ValueError("Unbound endpoint; preload/unload are controller operations")
                    sequence = len(owner.requests)+1
                    prefix = owner.directory/f"request-{sequence:04d}"
                    entry = {"sequence": sequence, "path": self.path, "status": "started"}
                    owner.requests.append(entry)
                    prefix.with_suffix(".json").write_bytes(raw)
                    api = "native" if self.path == "/api/chat" else "openai"
                    request, audit = owner.binding.prepare(payload, api=api)
                    request, context = owner.admission.admit(request)
                    entry.update(profile_audit=audit, context_admission=context)
                    prefix.with_suffix(".upstream.json").write_text(json.dumps(request, ensure_ascii=False)+"\n")
                    stream = payload.get("stream", False)
                    self.send_response(200)
                    self.send_header("Content-Type", ("application/x-ndjson" if api == "native" else "text/event-stream")
                                     if stream else "application/json")
                    self.end_headers()
                    started_response = True
                    converter = NativeResponse(payload, sequence)
                    native_message = {"role": "assistant", "content": "", "thinking": ""}
                    last = None
                    with prefix.with_suffix(".upstream.ndjson").open("w") as native_sink, prefix.with_suffix(".response").open("wb") as client_sink:
                        def emit(data):
                            if data:
                                client_sink.write(data)
                                self.wfile.write(data)
                                self.wfile.flush()
                        for event in owner.backend.stream_chat(request):
                            if time.monotonic() >= owner.deadline:
                                raise TimeoutError("Trial deadline expired during generation")
                            native_sink.write(json.dumps(event, ensure_ascii=False)+"\n")
                            # Validate completion BEFORE exposing a successful
                            # terminal event to the harness.
                            if event.get("done"):
                                owner.validate_usage(event, request, context)
                            converted = converter.feed(event)
                            message = event.get("message", {})
                            for key in ("content", "thinking"):
                                native_message[key] += message.get(key, "")
                            if message.get("tool_calls"):
                                native_message.setdefault("tool_calls", []).extend(message["tool_calls"])
                            if stream and not event.get("done"):
                                emit((json.dumps(event, ensure_ascii=False)+"\n").encode() if api == "native" else converted)
                            last = event
                        finished = converter.finish()
                        owner._finishing.set()
                        # Only expose completion after the entire native stream
                        # has terminated without trailing events or errors.
                        if stream:
                            emit((json.dumps(last, ensure_ascii=False)+"\n").encode() if api == "native" else converted)
                            if api == "openai":
                                emit(finished)
                        elif not stream:
                            if api == "openai":
                                emit(finished)
                            else:
                                emit(json.dumps({**last, "message": native_message}, ensure_ascii=False).encode())
                    entry.update(status="complete", usage=converter.usage,
                                 observed_thinking_characters=converter.thinking_characters,
                                 backend_finish_reason=converter.finish_reason,
                                 generation_complete=last.get("done_reason") != "length")
                except Exception as exc:
                    if entry is not None:
                        entry.update(status="failed", error=type(exc).__name__, detail=str(exc))
                    if started_response:
                        self.close_connection = True
                    else:
                        try:
                            self.reply(502, {"error": str(exc)})
                        except OSError:
                            pass
                finally:
                    try:
                        owner.save()
                    finally:
                        owner.inflight.release()

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.server.daemon_threads = True
        self.origin = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def _claim(self):
        """One short handoff after validated generation, never queue active inference."""
        if not self._entry.acquire(blocking=False):
            return False
        try:
            if not self.inflight.acquire(blocking=False):
                # The CLI may see the terminator while the previous thread is
                # still flushing its evidence. Only one successor can wait.
                remaining = min(2.0, self.deadline - time.monotonic())
                if not self._finishing.is_set() or remaining <= 0:
                    return False
                if not self.inflight.acquire(timeout=remaining):
                    return False
            self._finishing.clear()
            return True
        finally:
            self._entry.release()

    @staticmethod
    def validate_usage(event, request, context):
        prompt, output = event.get("prompt_eval_count"), event.get("eval_count")
        if (type(prompt) is not int or type(output) is not int or prompt < 1 or output < 0
                or prompt != context["input_tokens"]
                or output > request["options"]["num_predict"]
                or prompt+output > request["options"]["num_ctx"]):
            raise ValueError("Missing usage, tokenizer parity failure, or context/output overflow")

    def save(self):
        with self.lock:
            (self.directory/"journal.json").write_text(json.dumps(self.requests, indent=2)+"\n")

    def __enter__(self):
        # Callers use captured/stub metadata offline. A real backend here is an
        # explicit caller decision requiring the separately frozen probe plan.
        try:
            self.binding.validate_sources()
            self.directory.mkdir(parents=True, exist_ok=False)
            runtime = self.backend.version()
            tags = self.backend.list_models()
            tag = next((m for m in tags["models"] if m.get("name") == self.binding.profile["model"]), {})
            show = self.backend.show_model(self.binding.profile["model"])
            self.metadata = {"runtime": runtime, "tag": tag, "show": show}
            proof = validate_deployment(self.binding.condition, **self.metadata,
                                        registry_path=self.binding.registry_path)
            (self.directory/"deployment.json").write_text(json.dumps(self.metadata, indent=2)+"\n")
            (self.directory/"binding.json").write_text(json.dumps(self.binding.condition, indent=2)+"\n")
            (self.directory/"admission.json").write_text(json.dumps(proof, indent=2)+"\n")
            self.thread.start()
            return self
        except Exception:
            self.server.server_close()
            raise

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.save()
