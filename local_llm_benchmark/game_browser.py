"""An offline, disposable Chromium for a static, untrusted game snapshot."""
from __future__ import annotations

import base64
from contextlib import contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import mimetypes
import os
from pathlib import Path
import secrets
import shutil
import signal
import stat
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
TASK = ROOT / "tasks/falling-blocks/v0.1"
CSP = ("default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; "
       "style-src 'self' 'unsafe-inline'; connect-src 'self' blob: data:; "
       "object-src 'none'; frame-src 'none'; base-uri 'none'; form-action 'none'; worker-src blob: 'self'")


def runtime():
    home = Path.home()
    for module in sorted((home/".npm/_npx").glob("*/node_modules/playwright")):
        manifest = module.parent/"playwright-core/browsers.json"
        if not manifest.is_file():
            continue
        for item in json.loads(manifest.read_text())["browsers"]:
            if item["name"] != "chromium-headless-shell":
                continue
            folder = home/"Library/Caches/ms-playwright"/("chromium_headless_shell-" + item["revision"])
            binary = next(folder.glob("*/chrome-headless-shell"), None)
            if binary and shutil.which("node"):
                return dict(module=str(module), browser=str(binary), node=shutil.which("node"),
                            version=json.loads((module/"package.json").read_text())["version"])
    raise RuntimeError("Matching local Playwright and Chromium required")


def snapshot(workspace):
    """Read only regular, single-link workspace files via non-following descriptors."""
    files = {}
    total = 0
    for root, dirs, names, fd in os.fwalk(workspace, follow_symlinks=False):
        for name in names:
            rel = (Path(root)/name).relative_to(workspace)
            if any(part.startswith(".") for part in rel.parts):
                continue
            if len(files) >= 1024:
                raise ValueError("Too many files")
            descriptor = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=fd)
            with os.fdopen(descriptor, "rb") as stream:
                info = os.fstat(descriptor)
                if info.st_nlink != 1 or not stat.S_ISREG(info.st_mode):
                    raise ValueError("Invalid asset")
                content = stream.read(32*1024**2-total+1)
            total += len(content)
            if total > 32*1024**2:
                raise ValueError("Site exceeds 32 MiB")
            files[str(rel)] = content
    return files


def fingerprints(files):
    return {name: hashlib.sha256(body).hexdigest() for name, body in sorted(files.items())}


def mime(name):
    return mimetypes.guess_type(name)[0] or "application/octet-stream"


def check(files, actions, engine, *, seconds=32):
    if "index.html" not in files:
        return {"error": "Missing index.html"}
    if not isinstance(actions, list) or len(actions) > 160:
        return {"error": "Expected a list of up to 160 actions"}
    data = {"actions": actions, "csp": CSP, "files": {
        k: dict(data=base64.b64encode(v).decode(), mime=mime(k)) for k, v in files.items()}}
    process = subprocess.Popen([engine["node"], str(TASK/"browser.cjs"), engine["module"], engine["browser"]],
          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
          cwd=TASK, env={k: os.environ[k] for k in ("PATH","HOME","TMPDIR","LANG") if k in os.environ},
          start_new_session=True)
    try:
        out, err = process.communicate(json.dumps(data).encode(), timeout=seconds)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=4)
        return {"error": "Browser test timeout"}
    if process.returncode:
        return {"error": err.decode(errors="replace")[-650:]}
    return json.loads(out)


@contextmanager
def bridge(run, engine, deadline):
    path = "/" + secrets.token_hex(18)
    evidence = run/"checks"
    evidence.mkdir()

    class Endpoint(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.connection.settimeout(4)
            if self.path != path or self.headers.get("Origin"):
                self.send_error(403)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 65536 or time.monotonic() >= deadline:
                    raise ValueError("Invalid request or expired time")
                actions = json.loads(self.rfile.read(length))
                files = snapshot(run/"workspace")
                result = check(files, actions, engine, seconds=max(.1, min(32, deadline-time.monotonic())))
                prefix = evidence / str(time.time_ns())
                prefix.with_suffix(".json").write_text(json.dumps(dict(actions=actions,
                    files=fingerprints(files), report={k:v for k,v in result.items() if k!="png"})))
                if "png" in result:
                    prefix.with_suffix(".png").write_bytes(base64.b64decode(result["png"]))
            except Exception as exc:
                result = {"error": str(exc)[:400]}
            raw = json.dumps(result).encode()
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    with HTTPServer(("127.0.0.1",0),Endpoint) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port, f"http://127.0.0.1:{server.server_port}{path}"
        finally:
            server.shutdown()
            thread.join()
