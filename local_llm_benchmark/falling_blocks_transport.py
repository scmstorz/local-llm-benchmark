"""Transport amendment for the private falling-blocks study, leaving its pinned sources intact.

Vibe can send a new turn after receiving the stream terminator but before
the previous turn's journal is flushed. Wait for the lock, within budget.
Only the recorded HTTP 409 with a complete Vibe session admits a continuation.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
import threading
import time

from . import falling_blocks as f

MODULE = "local_llm_benchmark.falling_blocks_transport"
MARKER = "Fortsetzen."
ARCHIVE = "before-409"
VIBE_SESSIONS = Path("agent-state") / "home" / ".vibe" / "logs" / "session"
DEFAULT_CONFIGURE = f.configure
DEFAULT_EXECUTE = f.execute


class Serial:
    def __init__(self, deadline):
        self.lock = threading.Lock()
        self.deadline = deadline

    def acquire(self, blocking=False):
        return self.lock.acquire(timeout=max(0, min(5, self.deadline-time.monotonic())))

    def release(self):
        self.lock.release()


class QueuedGateway(f.Gateway):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.inflight = Serial(self.deadline)


def restore(payload, previous):
    """Remove only Vibe's required CLI prompt. Reuse the exact serialized prefix."""
    old, new = previous["messages"], payload["messages"]
    n = len(old)
    if {k:v for k,v in payload.items() if k != "messages"} != {k:v for k,v in previous.items() if k != "messages"}:
        raise ValueError("Request settings changed")
    if len(new) < n+3 or new[n+2]["role"] != "user" or new[n+2]["content"] != MARKER:
        raise ValueError("Invalid resume boundary")
    for a,b in zip(old[1:],new[1:n]):
        # Vibe serializes an empty assistant turn as either null or "" on resume.
        if (a != b and (a["role"] != "assistant" or (a.get("content") or "") != ""
                        or (b.get("content") or "") != "" or dict(a,content="") != dict(b,content=""))):
            raise ValueError("Resumed Vibe history changed")
    answer, tool = new[n:n+2]
    if (answer["role"] != "assistant" or tool["role"] != "tool" or
            [item["id"] for item in answer["tool_calls"]] != [tool["tool_call_id"]]):
        raise ValueError("Incomplete last tool response")
    return dict(payload, messages=old+[answer,tool]+new[n+3:])


class ContinueBinding:
    def __init__(self, original, previous):
        self.original = original
        self.previous = previous

    def __getattr__(self, key):
        return getattr(self.original, key)

    def prepare(self, payload, *, api):
        return self.original.prepare(restore(payload,self.previous), api=api)


def resume_configure(run,binding,gateway,*args):
    env, argv, invocation = DEFAULT_CONFIGURE(run,binding,gateway,*args)
    old = run.parent/ARCHIVE
    for target in ("workspace", "agent-state/tmp", VIBE_SESSIONS):
        shutil.copytree(old/target,run/target,dirs_exist_ok=True,symlinks=True)
    session = f.read(old/"agent-state/export/session/meta.json")["session_id"]
    previous = f.read(old/"wire/request-0031.json")
    gateway.binding = ContinueBinding(gateway.binding, previous)
    if argv[-2] != "-p":
        raise RuntimeError("Unexpected CLI")
    return env, argv[:-2]+["--resume",session,"-p",MARKER], invocation


def validate_409(old):
    before = f.read(old/"result.json")
    err = (old/"err.txt").read_text()
    journal = f.read(old/"wire/journal.json")
    if not (before["status"]=="technical" and before["cli"]["all_complete"] and
            len(journal)==before["cli"]["requests"]==31 and all(t["status"]=="complete" for t in journal)
            and "409 Conflict" in err and "Concurrent model requests are unsupported" in err
            and '"message_count":71' in err and 0 < before["seconds"] < 3600
            and f.game.fingerprints(f.game.snapshot(old/"workspace"))==before["files"]):
        raise ValueError("Not the recorded interruption")
    return before


def amendment(directory):
    path = directory/"transport-amendment.json"
    code = f.sha256_file(Path(__file__))
    plan = f.sha256_file(directory/"plan.json")
    if not path.exists():
        first = directory/"attempt-1"
        before = validate_409(first)
        f.once(path, dict(at=f.utc_now(),plan_sha256=plan,transport_sha256=code,
               previous_sha256=f.sha256_file(first/"result.json"),first_seconds=before["seconds"],
               remaining_seconds=3600-before["seconds"],archive=ARCHIVE,
               change="Queue follow-up requests for up to 5s inside deadline during journal flush.",
               recovery="Resume Vibe session without sending continuation marker to the model. "
                        "Same workspace, profile, prompt and total active time limit. No second attempt."))
    receipt = f.read(path)
    if receipt["plan_sha256"]!=plan or receipt["transport_sha256"]!=code:
        raise ValueError("Transport or plan changed")
    return receipt


def resume_one(directory,plan,receipt):
    run, old = directory/"attempt-1", directory/ARCHIVE
    entry = plan["entries"][plan["order"][0]]
    client = f.LocalClient(15)
    f.gate(client)
    f.deployment(client,entry,plan["ollama"])
    if f.cli.runtime_identity(f.ROOT,"vibe",condition="v0.3")!=plan["runtime"]:
        raise RuntimeError("Vibe changed")
    before = validate_409(run)
    if f.sha256_file(run/"result.json")!=receipt["previous_sha256"] or old.exists():
        raise ValueError("Unexpected archive")
    start = f.read(run/"start.json")
    remaining = plan["seconds"] - before["seconds"]
    run.rename(old)
    run.mkdir()
    f.once(run/"start.json",dict(start,at=f.utc_now(),continued_from=ARCHIVE,remaining=remaining))
    f.mark(directory,"active",position=1,completed=0,resumed=True,remaining=remaining)
    monitor = f.monitor_for(run,entry)
    end = time.time()+remaining
    def guard():
        if time.time() >= end:
            raise TimeoutError("Remaining wall time exhausted")
        monitor()
    try:
        with f.core.tree_watchdog():
            watch=f.workflow_watchdog.run_bounded([sys.executable,"-B","-m",MODULE,"worker",directory.name,"0"],
                      run/"watchdog",seconds=remaining,monitor=guard)
    finally:
        f.finish_model(entry["condition"]["candidate"])
    files = f.game.snapshot(run/"workspace") if (run/"workspace").is_dir() else {}
    cli = f.read(run/"cli.json") if (run/"cli.json").exists() else {}
    status = ("limit" if watch["timed_out"] else "guard" if watch["monitor_error"] else
              "technical" if not watch["cleanup_finished"] or watch["returncode"] or not cli.get("all_complete")
              else "delivered" if "index.html" in files else "missing")
    seconds = before["seconds"]+watch["elapsed_seconds"]
    f.once(run/"result.json",dict(status=status,finished=f.utc_now(),seconds=seconds,files=f.game.fingerprints(files),
          browser_checks=before["browser_checks"]+len(list((run/"checks").glob("*.json"))),
          cli=cli,stop_reason=watch["monitor_error"],earlier_segment=ARCHIVE,first_seconds=before["seconds"],
          total_requests=before["cli"]["requests"]+cli.get("requests",0)))
    f.mark(directory,"boundary",position=1,completed=1,status=status,seconds=round(seconds,1))
    if status in {"guard","technical"}:
        f.mark(directory,"paused",reason=watch["monitor_error"] or "inspect technical result",completed=1)
        return False
    return True


def run_series(directory):
    plan = f.verified(directory)
    receipt = amendment(directory)
    if not (directory/ARCHIVE).exists():
        if (directory/"PAUSE").exists():
            return f.mark(directory,"paused",reason="owner_requested_boundary",completed=0)
        if not resume_one(directory,plan,receipt):
            return
    DEFAULT_EXECUTE(directory)


def main():
    # Keep entry point, lock, time guard and all original workers, with this study's transport.
    f.MODULE = MODULE
    f.Gateway = QueuedGateway
    f.execute = run_series
    if len(sys.argv)>2 and sys.argv[1]=="worker":
        directory=f.BASE/sys.argv[2]
        if directory.parent != f.BASE or not sys.argv[2].replace("-","").isalnum():
            raise ValueError("Invalid study name")
        receipt=amendment(directory)
        if sys.argv[3]=="0":
            old=directory/ARCHIVE
            validate_409(old)
            if f.sha256_file(old/"result.json")!=receipt["previous_sha256"]:
                raise ValueError("Archived segment changed")
            f.configure=resume_configure
    f.main()


if __name__=="__main__":
    main()
