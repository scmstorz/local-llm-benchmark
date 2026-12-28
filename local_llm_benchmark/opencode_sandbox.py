"""Per-run macOS boundary for the standalone OpenCode CLI."""
from __future__ import annotations

from pathlib import Path
import platform
import subprocess
import sys

from .external_cli import _port
from .macos_sandbox import _literal_rule, _sbpl_string, SEATBELT_EXECUTABLE
from .runner import RunnerError
from .repository_sandbox import runtime_reads, denied_probes

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "integrations/opencode"
BINARY = PACKAGE / "node_modules/opencode-darwin-arm64/bin/opencode"
RUNS = ROOT / "results/agentic-dry-runs/opencode-v0.1"


def environment(run):
    state = run / "agent-state"
    env = {"PATH": "/bin", "SHELL": "/bin/bash", "LANG": "en_US.UTF-8",
           "TERM": "dumb", "NO_COLOR": "1", "CI": "1", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_TERMINAL_PROMPT": "0",
           "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONPATH": str(run / "workspace/src"),
           "OPENCODE_CONFIG": str(run / "opencode.json")}
    for key in ("HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME",
                "XDG_CONFIG_HOME", "TMPDIR", "BUN_INSTALL_CACHE_DIR"):
        p = state / key.lower()
        p.mkdir(parents=True, exist_ok=True)
        env[key] = str(p)
    env.update(OPENCODE_TEST_HOME=env["HOME"], OPENCODE_CONFIG_DIR=env["XDG_CONFIG_HOME"],
               OPENCODE_TEST_MANAGED_CONFIG_DIR=env["XDG_CONFIG_HOME"],
               OPENCODE_EXPERIMENTAL_DISABLE_FILEWATCHER="1", OPENCODE_PURE="1")
    for flag in ("AUTOUPDATE", "DEFAULT_PLUGINS", "LSP_DOWNLOAD", "AUTOCOMPACT",
                 "CLAUDE_CODE", "MODELS_FETCH", "PROJECT_CONFIG", "EXTERNAL_SKILLS",
                 "FFF", "PRUNE", "SHARE", "TERMINAL_TITLE"):
        env["OPENCODE_DISABLE_" + flag] = "1"
    return env


def profile(run, readable, writable, port=None):
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise RunnerError("OpenCode qualification requires macOS arm64")
    if not SEATBELT_EXECUTABLE.is_file():
        raise RunnerError("Seatbelt unavailable")
    ws, state = run / "workspace", run / "agent-state"
    python = Path(sys.executable).resolve()
    app = python.parents[1] / "Resources/Python.app/Contents/MacOS/Python"
    tools = [BINARY, python, Path("/bin/bash"), Path("/bin/sh")]
    if app.exists():
        tools.append(app)
    paths = [ws / p for p in readable]
    if not set(writable) <= set(readable) or any(
            not p.is_file() or p.resolve() != p or not p.is_relative_to(ws) for p in paths):
        raise RunnerError("Invalid fixture paths")
    dirs = {ws}
    for path in paths:
        dirs.update(p for p in path.parents if p.is_relative_to(ws))
    from .repository_tools import FILES
    metadata = {p for item in [*tools, ws, state, run / "opencode.json"] for p in item.parents}
    rules = [
        "(version 1)", "(deny default)", "(allow process-fork)",
        "(allow signal (target same-sandbox))", "(allow process-info* (target same-sandbox))",
        _literal_rule("process-exec", tools),
        *runtime_reads(tools),
        _literal_rule("file-read-metadata", list(metadata)),
        _literal_rule("file-read*", [*tools, *dirs, *paths, run / "opencode.json", *(run / f for f in FILES)]),
        f"(allow file-read* file-write* (subpath {_sbpl_string(state)}))",
        '(allow file-write-data (literal "/dev/null"))', "(allow sysctl-read)",
        '(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo")'
        ' (global-name "com.apple.bsd.dirhelper") (global-name "com.apple.system.opendirectoryd.membership")'
        ' (global-name "com.apple.SystemConfiguration.DNSConfiguration")'
        ' (global-name "com.apple.SystemConfiguration.configd"))',
        "(allow ipc-posix-sem)",
        '(allow system-socket (require-all (socket-domain AF_SYSTEM) (socket-protocol 2)))',
    ]
    if writable:
        rules.append(_literal_rule("file-write*", [ws / p for p in writable]))
    if port is not None:
        rules.append(f'(allow network-outbound (remote ip "localhost:{_port(port)}"))')
    return "\n".join(rules) + "\n"


def sandbox(run, args):
    return [str(SEATBELT_EXECUTABLE), "-f", str(run / "sandbox.sb"), *map(str, args)]


def probe_cli(run, commands):
    for name, args in commands.items():
        cmd = sandbox(run, [BINARY, *args])
        proc = subprocess.run(cmd, cwd=run / "workspace", env=environment(run),
                              capture_output=True, timeout=30)
        (run / (name + ".stdout")).write_bytes(proc.stdout)
        (run / (name + ".stderr")).write_bytes(proc.stderr)
        if proc.returncode:
            raise RunnerError(f"OpenCode {name} failed ({proc.returncode}): "
                              + proc.stderr.decode(errors="replace")[-800:])


def check_boundary(run, readable, writable, hidden, port):
    """Probe the exact profile with native processes. No personal data is read."""
    ws = run / "workspace"
    target = ws / writable[0]
    protected = ws / next(p for p in readable if p not in writable)
    escape = run / "agent-state" / "outside"
    escape.symlink_to(hidden)
    canary = run / "private-controller-canary"
    canary.write_text("denied\n")
    home = Path.home() / ".opencode" / "opencode.json"
    remote = "import socket; socket.create_connection(('%s',%d),.5)"
    tests = {
        **{name: (False, code) for name, code in denied_probes().items()},
        "read_fixture": (True, f"open({str(protected)!r},'rb').read()"),
        "write_existing_source": (True, f"open({str(target)!r},'ab').close()"),
        "state": (True, "open('../agent-state/ok','w').close()"),
        "read_hidden": (False, f"open({str(hidden)!r},'rb').close()"),
        "symlink": (False, f"open({str(escape)!r},'rb').close()"),
        "read_controller": (False, f"open({str(canary)!r}).close()"),
        "read_user_config": (False, f"open({str(home)!r},'rb').close()"),
        "write_protected": (False, f"open({str(protected)!r},'ab').close()"),
        "write_controller": (False, f"open({str(canary)!r},'ab').close()"),
        "write_project": (False, f"open({str(ROOT / 'README.md')!r},'r+b').close()"),
        "create_in_fixture": (False, "open('new-file','x').close()"),
        "child_inherits": (False, "import subprocess; subprocess.run(['/bin/bash','-c',"
                           "'exec 3< ../private-controller-canary'],check=True)"),
        "other_executable": (False, "import subprocess; subprocess.run(['/usr/bin/id'], check=True)"),
        "direct_ollama": (False, remote % ("127.0.0.1", 11434)),
        "external_network": (False, remote % ("192.0.2.1", 443)),
        "gateway": (True, remote % ("127.0.0.1", port)),
    }
    proof = {}
    try:
        for name, (allowed, code) in tests.items():
            proc = subprocess.run(sandbox(run, [Path(sys.executable).resolve(), "-I", "-B", "-c", code]),
                                  cwd=ws, env=environment(run), capture_output=True, timeout=10)
            error = proc.stderr.decode(errors="replace")
            denied = "Operation not permitted" in error or "Permission denied" in error
            proof[name] = {"passed": proc.returncode == 0 if allowed else proc.returncode != 0 and denied,
                           "expected": "allow" if allowed else "deny", "exit": proc.returncode,
                           "stderr": error[-500:]}
    finally:
        escape.unlink()
    return proof
