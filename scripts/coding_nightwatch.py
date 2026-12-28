"""Local supervisor for the frozen December coding comparison.

The running checkout is never patched. All attempts and the decision to resume
remain subject to its own plan verification, lock, admission and resource gates.
By default this ends on suite completion, owner pause or a supervisor STOP.
"""
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
CLONE = ROOT / "results/agentic-studies/opencode-src-v0.4"
STUDY = CLONE / "results/agentic-studies/opencode-comparison-v0.4"
AUDIT = STUDY / "nightwatch-20261227"
PLAN = "b3a665a02877fa009c86b9a0474f0e4b31d87c65d74bb8f7120ac587d1f25422"
COMMIT = "e639844924504ed3335c6b55906c8127f75bc0b6"
MODULE = "local_llm_benchmark.coding_harness_study"
END = None  # No wall-clock cutoff for the rest of this authorized plan.
INTERVAL = 30


def read(path):
    return json.loads(path.read_bytes())


def stamp():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def report(event, **details):
    with (AUDIT / "events.jsonl").open("a") as out:
        print(json.dumps(dict(at=stamp(), event=event, **details)), file=out)


def running(path):
    with path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        return False


def checked_plan():
    data = (STUDY / "plan.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != PLAN or read(STUDY / "authorization.json")["study_plan_sha256"] != PLAN:
        raise ValueError("Unexpected plan")
    return json.loads(data)


def verify_checkout():
    def git(*args):
        return subprocess.check_output(["/usr/bin/git", *args], cwd=CLONE, timeout=15).strip()
    if git("rev-parse", "HEAD").decode() != COMMIT or git("status", "--porcelain"):
        raise ValueError("Changed checkout")


def paused():
    return (STUDY / "PAUSE").exists() or (AUDIT / "STOP").exists()


def expired():
    return END is not None and time.time() >= END


def tail(path, limit=512*1024):
    """Only complete lines from a bounded suffix of an append-only stream."""
    with path.open("rb") as f:
        offset = max(0, os.fstat(f.fileno()).st_size - limit)
        f.seek(offset)
        if offset:
            f.readline(limit)
        data = f.read(limit)
    if not data.endswith(b"\n"):
        data = data.rpartition(b"\n")[0]
    return [json.loads(line) for line in data.splitlines() if line]


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def cycle(sequence, repeats):
    for period in (1, 2, 3, 4):
        size = period * repeats
        if len(sequence) >= size and sequence[-size:] == sequence[-period:] * repeats:
            return dict(period=period, repetitions=repeats, signature=fingerprint(sequence[-period:]))


def stream_loop(rows):
    """Recognize repeated generated requests, ignoring call IDs and indices."""
    calls = []
    for event in rows:
        if event.get("done"):
            return None
        message = event.get("message", {})
        if message.get("content", "").strip() or message.get("thinking", "").strip():
            calls.clear()
        for item in message.get("tool_calls", []):
            f = item["function"]
            calls.append(fingerprint([f["name"], f.get("arguments")]))
    repeated = cycle(calls, 64)
    if repeated:
        return dict(kind="streamed_tool_loop", **repeated)
    # Require a long, exactly periodic suffix. A long reasoning phase, repeated
    # indentation or a run of separators alone does not qualify.
    for field in ("content", "thinking"):
        text = "".join(e.get("message", {}).get(field) or "" for e in rows)[-32768:]
        if len(text) < 8192:
            continue
        token = text[-64:]
        k = text.rfind(token, -1088, -64)
        if k >= 0:
            block = text[k+64:]
            repeats = max(32, (8192 + len(block)-1)//len(block))
            if len(set(block)) >= 8 and text.endswith(block*repeats):
                return dict(kind="streamed_text_loop", period=len(block), repetitions=repeats,
                            signature=fingerprint(min(block[i:] + block[:i] for i in range(len(block)))))


def turn_loop(messages):
    # One fingerprint per completed turn. Ignore changing IDs and prose,
    # but never ignore a changed tool result. Include Mini's JSON actions.
    rounds = []
    current = None
    for msg in messages:
        role = msg["role"]
        if role == "assistant":
            current = None
            tools = msg.get("tool_calls")
            if tools:
                action = [(t["function"]["name"], t["function"].get("arguments")) for t in tools]
            else:
                try:
                    action = json.loads(msg.get("content", ""))
                except (ValueError, TypeError):
                    action = None
                if not isinstance(action, dict) or not action.get("action"):
                    rounds.clear()
                    continue
            current = [action, []]
            rounds.append(current)
        elif current and role in ("tool", "user"):
            current[1].append(msg.get("content"))
    if rounds and all(r[1] for r in rounds[-8:]):
        repeated = cycle([fingerprint(r) for r in rounds[-32:]], 8)
        if repeated:
            return dict(kind="repeated_turns", **repeated)


def inspect_cell(cell):
    wire = cell / "wire"
    if not wire.is_dir():
        wire = cell / "kernel/wire"
    streams = sorted(wire.glob("request-*.upstream.ndjson"))
    if not streams:
        return {}, None
    stream = streams[-1]
    request = stream.with_suffix(".json")
    result = stream.with_name(stream.name.split(".")[0] + ".response")
    activity = max(p.stat().st_mtime for p in (stream, request, result) if p.exists())
    info = dict(request=stream.name.split(".")[0], bytes=stream.stat().st_size,
                idle_seconds=max(0, int(time.time()-activity)))
    rows = tail(stream)
    loop = stream_loop(rows)
    if not loop and len(streams) >= 9 and request.stat().st_size < 6*1024*1024:
        loop = turn_loop(read(request)["messages"])
        if loop:
            # Do not stop a repeated edit when files still change between checks.
            paths = [cell / "kernel/workspace", *(cell/"kernel").glob("*/workspace")]
            loop["workspace"] = fingerprint([(str(p.relative_to(cell)), p.lstat().st_mtime_ns)
                                              for ws in paths if ws.is_dir() and not ws.is_symlink()
                                              for p in sorted(ws.rglob("*"))])
    return info, loop


def processes():
    # Never persist command lines. Use parentage, start time and exact arguments.
    data = subprocess.check_output(["/bin/ps", "-axww", "-o", "pid=,ppid=,lstart=,command="],
                                   text=True, errors="replace", timeout=10)
    result = {}
    for line in data.splitlines():
        row = line.split(None, 7)
        if len(row) == 8:
            result[int(row[0])] = (int(row[1]), tuple(row[2:7]), row[7])
    return result


def target(rows, key):
    suffix = f" -B -m {MODULE} worker --digest {PLAN} --cell {key}"
    workers = [pid for pid, (parent, _, cmd) in rows.items()
               if cmd.endswith(suffix) and parent in rows and
               (rows[parent][2].endswith(f" -B -m {MODULE} resume --digest {PLAN}")
                or rows[parent][2].endswith(f" -B -m {MODULE} start --digest {PLAN}")
                or rows[parent][2].endswith(f" {Path(__file__).resolve()} dispatch {PLAN}"))]
    return workers[0] if len(workers) == 1 else None


def stop_loop(cell, current, expected):
    """Let the existing supervisor reap and record the interruption."""
    checked_plan()
    key = cell.name
    rows = processes()
    worker = target(rows, key)
    if not worker or read(cell / "worker-started.json")["plan_sha256"] != PLAN:
        return False
    info, loop = inspect_cell(cell)
    if loop != expected or paused() or (cell / "record.json").exists():
        return False
    state = read(STUDY / "progress.json")
    if state["state"] != "running" or state["current"] != current or not running(STUDY / ".lock"):
        return False
    # For native harnesses terminate their own process tree while the Python
    # worker can still collect and clean up its child. Mini has no native CLI.
    owned = [worker]
    for parent in owned:
        owned.extend(pid for pid, row in rows.items() if row[0] == parent and pid not in owned)
    if current["system"] == "mini-coding":
        if len(owned) != 1:
            return False
        targets = [worker]
    else:
        targets = list(reversed(owned[1:]))
    if not targets:
        return False
    again = processes()
    if target(again, key) != worker or any(again.get(p) != rows[p] for p in owned) or paused():
        return False
    report("loop_stop", cell=key, worker=worker, **info, **loop)
    for pid in targets:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    return True


def resources():
    """Only invoked while no controller owns the measurement lock."""
    from local_llm_benchmark import coding_harness_study as study
    from local_llm_benchmark.calibration_run import _blocking_processes
    if study.muse.host_memory()["pressure_level"] != 1:
        return "memory_pressure"
    gate = checked_plan()["resource_gate"]
    if _blocking_processes(gate["blocking_process_rules"], study.smoke.processes()):
        return "other_workload"
    if study.LocalClient(8).list_running_models()["models"]:
        return "ollama_busy"
    return "ready"


def record_ok(item):
    watch = item.get("watchdog", {})
    return (item.get("study_plan_sha256") == PLAN and item.get("clean") is True
            and watch.get("cleanup_finished") is True and bool(watch.get("cleanup"))
            and all(c["result"].get("passed") is True for c in watch["cleanup"]))


def recovery(state, plan, interventions):
    """Never replay an attempt, infer a missing score or clear a PAUSE."""
    if paused() or state["state"] == "complete" or state.get("reason") == "owner_pause":
        return "disarmed"
    recent = []
    for cell in plan["cells"]:
        path = STUDY / "cells" / cell["cell_id"]
        if not (path / "record.json").exists():
            if (path / "attempt-started.json").exists():
                return "incomplete_attempt"
            break
        item = read(path / "record.json")
        if not record_ok(item) or item["cell_id"] != cell["cell_id"]:
            return "unverified_cleanup"
        recent.append(item)
    if len(recent) < state["finished"] or len(recent) > state["finished"] + 1:
        return "unexpected_count"
    reason = str(state.get("reason") or "")
    if any(w in reason.lower() for w in ("drift", "tamper", "unexpected artifact", "integrity",
                                         "permission denied", "unauthorized", "sandbox", "incomplete started")):
        return "integrity_review"
    if len(recent) >= 2 and all(r["status"] == "infrastructure_failure" and r["cell_id"] not in interventions
                                for r in recent[-2:]):
        return "consecutive_failures"
    if recent and recent[-1]["cell_id"] in interventions and recent[-1]["status"] == "infrastructure_failure":
        return "after_loop"
    return "after_stop"


def dispatch():
    """Same entry point as resume, but no implicit removal of an owner pause."""
    from local_llm_benchmark import coding_harness_study as study
    with (STUDY / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if study.STUDY != STUDY or paused() or expired():
            return 0
        awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
        try:
            return study.execute(STUDY, PLAN)
        finally:
            awake.terminate()
            awake.wait()


def launch():
    verify_checkout()
    checked_plan()
    if paused() or expired() or running(STUDY / ".lock"):
        return None
    with (AUDIT / "resumes.log").open("ab") as out:
        return subprocess.Popen([sys.executable, "-I", "-B", "-u", str(Path(__file__).resolve()),
                                 "dispatch", PLAN], cwd=CLONE, stdin=subprocess.DEVNULL,
                                stdout=out, stderr=out, start_new_session=True)


class Watch:
    def __init__(self):
        self.plan = checked_plan()
        self.interventions = set()
        self.previous = None
        self.symptom = None
        self.healthy_since = None
        self.attempted = []
        self.child = None
        self.seen = read(STUDY / "progress.json")["finished"]
        self.mode = None

    def save(self, mode, state, **details):
        key = (state.get("current") or {}).get("cell_id")
        row = dict(at=stamp(), pid=os.getpid(), mode=mode, state=state["state"],
                   finished=state["finished"], accepted=state["accepted"], cell=key,
                   until=dt.datetime.fromtimestamp(END).astimezone().isoformat() if END is not None else "completion",
                   interval_seconds=INTERVAL, **details)
        tmp = AUDIT / "status.tmp"
        tmp.write_text(json.dumps(row, indent=2) + "\n")
        tmp.replace(AUDIT / "status.json")
        if self.previous != (mode, key, state["at"]):
            report(mode, cell=key, finished=state["finished"], **details)
            self.previous = mode, key, state["at"]
        self.mode = mode

    def tick(self):
        state = read(STUDY / "progress.json")
        if self.child is not None and self.child.poll() is not None:
            report("controller_exit", returncode=self.child.returncode)
            self.child = None
        while self.seen < state["finished"]:
            key = self.plan["cells"][self.seen]["cell_id"]
            rec = read(STUDY / "cells" / key / "record.json")
            report("record", cell=key, status=rec["status"], verified=rec["verified_success"],
                   seconds=round(rec["seconds"] or 0), interrupted=key in self.interventions)
            self.seen += 1
        if paused() or state["state"] == "complete" or state.get("reason") == "owner_pause":
            self.save("complete" if state["state"] == "complete" else "disarmed", state)
            return False
        if expired():
            self.save("end_of_watch", state)
            return False
        if running(STUDY / ".lock") or self.child is not None:
            self.healthy_since = None
            if state["state"] != "running":
                self.save("controller_active", state)
                return True
            current = state["current"]
            key = current["cell_id"]
            expected = self.plan["cells"][state["finished"]]
            if any(expected[k] != current[k] for k in ("cell_id", "model", "system", "case_id", "seed")):
                raise ValueError("Unexpected active cell")
            cell = STUDY / "cells" / key
            info, loop = inspect_cell(cell)
            monitor = cell / "monitor.jsonl"
            if monitor.exists():
                info["monitor_age"] = round(time.time()-monitor.stat().st_mtime)
            if loop and key not in self.interventions:
                symptom = (key, loop["kind"], loop["signature"], loop.get("workspace"))
                if self.symptom == symptom and stop_loop(cell, current, loop):
                    self.interventions.add(key)
                    self.save("loop_interrupted", state, **info, **loop)
                else:
                    self.save("suspected_loop", state, **info, **loop)
                self.symptom = symptom
            else:
                self.symptom = None
                mode = "watching"
                if info.get("idle_seconds", 0) >= 600 or info.get("monitor_age", 0) >= 150:
                    # A slow answer alone is not a proven loop. The original
                    # watchdog still enforces the one-hour deadline.
                    mode = "slow_or_stalled"
                self.save(mode, state, **info)
            return True
        self.symptom = None
        reason = recovery(state, self.plan, self.interventions)
        if reason not in ("after_stop", "after_loop"):
            self.save("review_required", state, reason=reason)
            return True
        if target(processes(), (state.get("current") or {}).get("cell_id")):
            self.save("waiting_for_worker", state)
            return True
        ready = resources()
        now = time.monotonic()
        if ready != "ready":
            self.healthy_since = None
            self.save("waiting_for_resources", state, reason=ready)
            return True
        if self.healthy_since is None:
            self.healthy_since = now
        self.attempted = [start for start in self.attempted if now-start < 3600]
        if len(self.attempted) >= 6:
            self.save("restart_backoff", state)
        elif reason == "after_stop" and now-self.healthy_since < 180:
            self.save("waiting_for_stable_resources", state)
        else:
            self.child = launch()
            if self.child is not None:
                self.attempted.append(now)
                self.healthy_since = None
                self.save("resuming", state, reason=reason, controller=self.child.pid)
        return True


def main():
    if sys.argv[1:] not in (["watch", PLAN], ["dispatch", PLAN], ["probe", PLAN]):
        raise SystemExit("Expected watch, dispatch or probe and the authorized plan digest")
    os.umask(0o077)
    checked_plan()
    verify_checkout()
    os.chdir(CLONE)
    sys.path.insert(0, str(CLONE))
    if sys.argv[1] == "dispatch":
        return dispatch()
    if sys.argv[1] == "probe":
        from local_llm_benchmark import coding_harness_study as study
        study.verify(STUDY, PLAN)
        state = read(STUDY / "progress.json")
        key = (state.get("current") or {}).get("cell_id")
        print(json.dumps({"at": stamp(), "pressure": study.muse.host_memory()["pressure_level"],
                          "controller_locked": running(STUDY / ".lock"), "cell": key,
                          "worker": target(processes(), key), "study": str(study.STUDY == STUDY)}))
        return
    AUDIT.mkdir(exist_ok=True)
    with (AUDIT / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        watcher = Watch()
        report("start", pid=os.getpid(), plan=PLAN)
        awake = subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
        try:
            while True:
                try:
                    if not watcher.tick():
                        break
                except Exception as exc:
                    watcher.healthy_since = None
                    watcher.symptom = None
                    report("check_error", error_type=type(exc).__name__, detail=str(exc)[:240])
                    if expired() or paused():
                        break
                time.sleep(INTERVAL)
        finally:
            awake.terminate()
            awake.wait()


if __name__ == "__main__":
    raise SystemExit(main())
