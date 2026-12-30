"""Resume the locked v0.2 plan after a verified outage with no received verdicts."""
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
import subprocess
import sys
import threading
import time

from scripts import creativity_v02 as study


def remaining_delay(folder, job, batch, now):
    paths = sorted(folder.glob("call-*"), key=lambda p:int(p.name[5:]))
    no_answer = network = invalid = 0
    delay = 0
    for p in paths:
        kind = study.retry_reason(p, job, batch)
        if kind in ("format", "quote"):
            invalid += 1
            delay = 0
            continue
        events = [json.loads(line) for line in (p / "events.jsonl").read_text().splitlines()]
        if any(e.get("item",{}).get("type") == "agent_message" for e in events):
            network += 1
            delay = 15
        else:
            no_answer += 1
            delay = 300 if no_answer % 5 == 0 else min(no_answer * 15, 60)
    if invalid > 3 or network > 4 or no_answer >= 20:
        raise ValueError(f"Limit at {folder.name}: {invalid=} {network=} {no_answer=}")
    if not paths:
        return 0
    last = paths[-1]
    evidence = last / "rejected.json"
    ended = (evidence if evidence.exists() else last / "events.jsonl").stat().st_mtime
    return max(0, min(delay, ended + delay - now))


def resume(sha):
    plan, batches, _, _, _ = study.load(sha)
    stop, lock = threading.Event(), threading.Lock()
    total = len(batches)
    complete = 0
    open_jobs = []
    for i, job in enumerate(plan["jobs"]):
        folder = study.set_path(i)
        if (folder/"result.json").exists():
            study.checked(folder,job,batches[i])
            complete += 1
        else:
            open_jobs.append(i)
    print("Previously accepted", complete, flush=True)

    def update(state):
        study.save(study.ROOT / "status.json",
                   dict(at=study.utc_now(),state=state,complete=complete,total=total))

    def worker(i):
        nonlocal complete
        if stop.is_set():
            return
        job, batch = plan["jobs"][i], batches[i]
        folder = study.set_path(i)
        try:
            while not (folder/"result.json").exists():
                if stop.is_set() or (study.ROOT/"PAUSE").exists():
                    return
                delay = remaining_delay(folder,job,batch,time.time())
                if stop.wait(delay) or (study.ROOT/"PAUSE").exists():
                    return
                n = len(list(folder.glob("call-*"))) + 1
                arm = job["arm"]
                try:
                    study.judge.assess(folder,study.PROMPTS[arm],batch,
                                       lambda votes: study.validate(batch,arm,votes))
                except (ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
                    last = folder / f"call-{n}"
                    if not (last / "events.jsonl").exists() or (folder/"result.json").exists():
                        raise
                    if isinstance(exc, subprocess.TimeoutExpired):
                        study.once(last/"timeout.json",dict(at=study.utc_now(),seconds=exc.timeout))
                    kind = study.retry_reason(last,job,batch)
                    study.once(last/"rejected.json",dict(at=study.utc_now(),reason=kind,kind=type(exc).__name__))
                    print(study.utc_now(),i,n,kind,flush=True)
            study.checked(folder, job, batch)
            with lock:
                complete += 1
                update("running")
                print(study.utc_now(),complete,"/",total,flush=True)
        except Exception as exc:
            stop.set()
            study.once(study.ROOT/f"stop-{time.time_ns()}.json",
                       dict(at=study.utc_now(),packet=i,error=type(exc).__name__,detail=str(exc)[:280]))
            raise

    update("running")
    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(worker, open_jobs))
        if complete == total:
            study.evaluate(sha, True)
        else:
            update("paused")
    except Exception:
        update("stopped")
        raise


if __name__ == "__main__":
    os.umask(0o077)
    with (study.ROOT/"lock").open("a") as guard:
        fcntl.flock(guard,fcntl.LOCK_EX | fcntl.LOCK_NB)
        resume(sys.argv[1])
