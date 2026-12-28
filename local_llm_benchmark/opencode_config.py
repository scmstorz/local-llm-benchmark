"""Settings shared by native OpenCode tool probes and bounded coding runs."""
from __future__ import annotations

import json

from .external_cli import _port
from .opencode_sandbox import BINARY, PACKAGE, probe_cli
from .runner import RunnerError, sha256_file

VERSION = "1.19.0"
PROVIDER = "benchmark"
PIN = {
    "package-lock.json": "23c3ad2448ab816a76a7186318a393c56ca294d47f368132b38c8c9dc77d74b7",
    "node_modules/opencode-darwin-arm64/bin/opencode":
        "476151a6c8b56e084d223d71a9312479e3b95547f8d8649b3489577059f9c5b4",
}
INFO = {"version": ["--version"], "help": ["--help"], "run": ["run", "--help"],
        "debug": ["debug", "--help"]}


def check_installation():
    for path, digest in PIN.items():
        p = PACKAGE / path
        if p.resolve() != p or not p.is_file() or sha256_file(p) != digest:
            raise RunnerError(f"OpenCode installation does not match pin: {path}")
    for package in ["opencode-ai", "opencode-darwin-arm64"]:
        version = json.loads((PACKAGE / "node_modules" / package / "package.json").read_text())
        if version["version"] != VERSION or version["name"] != package:
            raise RunnerError("OpenCode version mismatch")


def configuration(run, model, context, port, readable, writable, command, *, query_prefix=None):
    def allow(paths):
        # Outside a Git repository, 1.19.0 evaluates from the root (no leading slash).
        return {"*": "deny", **{str(run / "workspace" / p).lstrip("/"): "allow" for p in paths}}

    bash = {"*": "deny", command: "allow"}
    if query_prefix:
        bash[query_prefix + "*"] = "allow"
    return {
        "enabled_providers": [PROVIDER],
        "provider": {PROVIDER: {
            "npm": "@ai-sdk/openai-compatible", "name": "Local benchmark",
            "options": {"baseURL": f"http://127.0.0.1:{_port(port)}/v1", "apiKey": "loopback-only",
                        "timeout": 3600000},
            "models": {model: {"name": model, "tool_call": True,
                               "limit": {"context": context, "output": context - 1}}},
        }},
        "model": f"{PROVIDER}/{model}", "small_model": f"{PROVIDER}/{model}",
        "share": "disabled", "autoupdate": False, "snapshot": False,
        "lsp": False, "formatter": False, "plugin": [], "mcp": {},
        "compaction": {"auto": False, "prune": False},
        "agent": {key: {"disable": True} for key in
                  ("plan", "explore", "general", "title", "summary", "compaction")},
        "permission": {"*": "deny", "read": allow(readable), "edit": allow(writable),
                       "bash": bash},
    }


def invocation(run, model, prompt):
    return [str(BINARY), "run", "--pure", "--format", "json", "--title", "Coding benchmark",
            "--agent", "build", "--model", f"{PROVIDER}/{model}", prompt]


def validate_resolved(expected, observed, skills):
    import copy

    clean = copy.deepcopy(expected)
    clean["provider"][PROVIDER]["options"]["apiKey"] = "***"
    for key, value in clean.items():
        if key == "agent":
            if (set(observed.get(key, {})) != set(value)
                    or any(v.get("disable") is not True or v.get("permission") or v.get("options")
                           for v in observed[key].values())):
                raise RunnerError("Unexpected internal agent settings")
        elif observed.get(key) != value:
            raise RunnerError(f"Resolved OpenCode configuration changed: {key}")
    if observed.get("command") or observed.get("mode") or observed.get("instructions"):
        raise RunnerError("Unexpected environment instructions")
    # This built-in entry appears in the debug catalogue, but the skill tool is
    # denied. The wire checker verifies it is not in the agent's prompt.
    if any(item.get("name") != "customize-opencode" for item in skills):
        raise RunnerError("Unexpected skills in isolated configuration")


def inspect(run, *, full):
    check_installation()
    if full:
        probe_cli(run, INFO)
        if (run / "version.stdout").read_text().strip() != VERSION:
            raise RunnerError("Incorrect CLI version")
        for key in ("run", "debug", "help"):
            if not (run / (key + ".stderr")).read_bytes():
                raise RunnerError("Missing CLI help")
    probe_cli(run, {"config": ["debug", "config", "--pure"], "skills": ["debug", "skill", "--pure"]})
    validate_resolved(*(json.loads((run / f).read_text()) for f in
                        ["opencode.json", "config.stdout", "skills.stdout"]))
