"""Scoped composition of frozen kernels with the NEW core profile condition.

This follows the existing supplier/transfer adapters' scoped composition pattern.
One controller trial owns the process: never run two compositions in one process.
Legacy source files and their byte-bound qualification evidence stay unchanged.
"""
from __future__ import annotations

from contextlib import contextmanager
import copy
import functools
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib
from pathlib import Path
import sys
import threading
import time

_LOCK = threading.Lock()
MODULES = (
    "runner", "coding", "agentic", "mini_v03_adapter", "pi_v03_adapter", "pi_v03_config",
    "log_incident_mini_v05", "log_incident_pi_v05", "multi_format_mini", "multi_format_mini_v02",
    "multi_format_pi", "multi_format_pi_v03", "multi_format_pi_v04", "multi_format_canonical",
    "supplier_execution", "external_cli", "external_cli_provider", "macos_sandbox",
    "macos_sandbox_v03", "macos_sandbox_log", "macos_sandbox_multi_format",
    "macos_sandbox_multi_format_v02", "ollama",
)
LOADERS = {
    "mini_v03_adapter": "load_mini_v03_harness", "pi_v03_adapter": "load_pi_v03_harness",
    "log_incident_mini_v05": "load_mini_log_v05_harness", "log_incident_pi_v05": "load_pi_log_v05_harness",
    "multi_format_mini": "load_mini_multi_format_harness",
    "multi_format_mini_v02": "load_mini_multi_format_v02_harness",
    "multi_format_pi": "load_pi_multi_format_harness",
    "multi_format_pi_v04": "load_pi_multi_format_v04_harness",
}


@contextmanager
def configured(session):
    from .core_profile import protocol_overlay, record_overlay, route_host, external_protocol_overlay
    if not _LOCK.acquire(blocking=False):
        raise ValueError("One core profile controller trial per process is required")
    changed = []

    def replace(module, name, value):
        changed.append((module, name, getattr(module, name)))
        setattr(module, name, value)

    def replace_references(original, replacement):
        # Import aliases in the frozen kernels must refer to the composed
        # dependency too. New imports during the trial see the patched owner.
        for module in list(sys.modules.values()):
            if module is None or not getattr(module, "__name__", "").startswith("local_llm_benchmark."):
                continue
            for name, value in list(vars(module).items()):
                if value is original:
                    replace(module, name, replacement)

    try:
        modules = {name: importlib.import_module("local_llm_benchmark."+name) for name in MODULES}
        base_client = modules["ollama"].OllamaClient

        class ProfiledClient(base_client):
            def __init__(self, host, timeout_seconds=600):
                super().__init__(route_host(host), timeout_seconds=max(0.001, session.deadline-time.monotonic()))

            def _control_client(self):
                # Resource observation/unload are controller operations. They
                # must observe the actual backend rather than cached metadata.
                return base_client("http://127.0.0.1:11434", timeout_seconds=min(30,
                    max(0.001, session.deadline-time.monotonic())))

            def list_running_models(self):
                return self._control_client().list_running_models()

            def unload_model(self, model):
                if model != session.binding.profile["model"]:
                    raise ValueError("Profile postflight can unload only its bound model")
                return self._control_client().unload_model(model)

            def preload_model(self, model, keep_alive):
                raise ValueError("Model warm-up needs a separately declared profile probe")

        replace_references(base_client, ProfiledClient)
        validate_host = modules["agentic"].validate_local_ollama_host
        replace_references(validate_host, lambda value: route_host(validate_host(value)))
        write_json = modules["runner"].write_json
        replace_references(write_json, lambda path, value: write_json(path, record_overlay(value)))

        def wrap_loader(original, key="protocol"):
            @functools.wraps(original)
            def load(*args, **kwargs):
                loaded = original(*args, **kwargs)
                return {**loaded, key: protocol_overlay(loaded[key])}
            return load

        for name, loader in LOADERS.items():
            replace_references(getattr(modules[name], loader), wrap_loader(getattr(modules[name], loader)))
        original = modules["multi_format_canonical"].load_canonical_condition
        replace_references(original, wrap_loader(original, "condition"))

        # Every prepared Pi sandbox permits ONLY the outer profile gateway.
        def wrap_sandbox(original):
            @functools.wraps(original)
            def build(*args, **kwargs):
                profile, metadata = original(*args, **kwargs)
                old = '(allow network-outbound (remote ip "localhost:11434"))'
                if profile.count(old) != 1 or metadata["network_allowlist"] != ["localhost:11434"]:
                    raise ValueError("Frozen sandbox network rule changed")
                profile = profile.replace(old, f'(allow network-outbound (remote ip "localhost:{session.port}"))')
                return profile, {**metadata, "network_allowlist": [f"localhost:{session.port}"]}
            return build

        for name, function in (
            ("macos_sandbox", "build_pi_seatbelt_profile"),
            ("macos_sandbox_v03", "build_pi_v03_seatbelt_profile"),
            ("macos_sandbox_log", "build_pi_log_seatbelt_profile"),
            ("macos_sandbox_multi_format", "build_pi_multi_format_seatbelt_profile"),
            ("macos_sandbox_multi_format_v02", "build_pi_multi_format_v02_seatbelt_profile"),
        ):
            original = getattr(modules[name], function)
            replace_references(original, wrap_sandbox(original))

        # Adapt the existing no-inference network probes, preserving all of
        # their file/process/hidden-data checks. Never probe a real Ollama URL.
        run_probe = modules["macos_sandbox"].run_seatbelt_command
        def profile_probe(profile, argv, *args, **kwargs):
            argv = [a.replace(":11434/", f":{session.port}/") if isinstance(a, str) else a for a in argv]
            return run_probe(profile, argv, *args, **kwargs)
        replace_references(run_probe, profile_probe)
        for name in ("macos_sandbox_log", "macos_sandbox_multi_format"):
            replace(modules[name], "_temporary_loopback_probe", lambda: (None, None))

        def private_probe():
            class Handler(BaseHTTPRequestHandler):
                def log_message(self, *args):
                    pass
                def do_GET(self):
                    self.send_response(200)
                    self.end_headers()
            server = ThreadingHTTPServer(("127.0.0.2", session.port), Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            return server, thread, "127.0.0.2"
        replace(modules["macos_sandbox_multi_format_v02"], "_temporary_loopback_probe", private_probe)

        external = modules["external_cli"]
        load_json = external.load_json
        protocols = {str(path) for path in external.PROTOCOLS.values()}
        def external_load(path):
            value = load_json(path)
            if any(str(path).endswith(p) for p in protocols):
                if value.get("protocol_id") != "coding-external-cli-v0.3":
                    raise ValueError("Core profiles require the v0.3 external coding contract")
                value = external_protocol_overlay(value)
            return value
        replace(external, "load_json", external_load)
        configure_cli = external._configure
        def configure_external(*args, **kwargs):
            argv, environment = configure_cli(*args, **kwargs)
            if environment.get("VIBE_HOME"):
                path = Path(environment["VIBE_HOME"])/"config.toml"
                if path.is_file():
                    text = path.read_text()
                    text = text.replace("temperature = 0.0\n", f'temperature = {session.binding.profile["sampling"]["temperature"]}\n')
                    text = text.replace("max_context_length = 16384\n", f'max_context_length = {session.binding.condition["limits"]["num_ctx"]}\n')
                    text = text.replace("api_timeout = 300.0\n", "api_timeout = 3600.0\n")
                    path.write_text(text)
            return argv, environment
        replace(external, "_configure", configure_external)

        live_gate = external._live_gate
        def profile_live_gate(*args, **kwargs):
            # The frozen external gate imports its client at call time. Scope
            # that metadata-only control operation to the real local backend;
            # its exact authorization/clean-tree/30-second checks stay intact.
            current_client = modules["ollama"].OllamaClient
            modules["ollama"].OllamaClient = base_client
            try:
                return live_gate(*args, **kwargs)
            finally:
                modules["ollama"].OllamaClient = current_client
        replace(external, "_live_gate", profile_live_gate)

        journal = modules["external_cli_provider"].ProviderJournal
        class ProfiledJournal(journal):
            def __init__(self, *args, **kwargs):
                if kwargs.get("profile") is not None:
                    raise ValueError("Do not stack historical and core profile translators")
                super().__init__(*args, **kwargs)
                if self.upstream is not None:
                    self.upstream = session.origin
                    self.timeout = max(0.001, session.deadline-time.monotonic())
        replace_references(journal, ProfiledJournal)
        yield
    finally:
        for module, name, value in reversed(changed):
            setattr(module, name, value)
        _LOCK.release()
