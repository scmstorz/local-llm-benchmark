"""Supervise the sealed follow-up. Stop on any unrecognised failure."""
from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import time

from scripts import creativity_blind as study
from scripts.creativity_audit import event_votes


def reason(path, arm, batch):
    events = [json.loads(line) for line in (path / "events.jsonl").read_text().splitlines()]
    for event in events:
        if not event["type"].startswith("item."):
            continue
        item = event["item"]
        if item["type"] == "error" and item["message"].startswith(
                "Falling back from WebSockets to HTTPS transport."):
            continue
        if item["type"] not in {"reasoning", "agent_message"}:
            raise ValueError("Unexpected action")
    errors = [e.get("message", "") for e in events if e["type"] == "error"]
    transport = ("Reconnecting", "workspace routing discovery", "stream disconnected",
                 "request timed out", "Connection failed")
    if errors and all(m.startswith(transport) for m in errors):
        return "transport"
    votes = event_votes(path)
    try:
        study.validate(batch, arm, votes)
    except ValueError as exc:
        if str(exc) != "Untraceable quote":
            raise
        if not all(v["quote"].casefold() in batch[k]["answer"].casefold() for k, v in votes.items()):
            raise
        study.validate(batch, arm, {k: dict(v, quote=batch[k]["answer"]) for k, v in votes.items()})
        return "capitalization"
    raise ValueError("Unsealed valid output requires investigation")


def inspect(sha):
    plan, cases, index = study.check_plan(sha)
    for i, job in enumerate(plan["schedule"]):
        folder = study.ROOT / f"set-{i:02}"
        if (folder / "result.json").exists():
            continue
        batch = study.packet(cases, index, job)
        logs = sorted(folder.glob("call-*"))
        if not logs:
            return
        causes = []
        for path in logs:
            previous = study.judge.read(path / "input.json")
            if previous["binding"] != job["binding"] or study.judge.digest(
                    [previous["cli"], previous["prompt"]]) != job["binding"]:
                raise ValueError("Changed inputs")
            causes.append(reason(path, job["arm"], batch))
        if causes.count("transport") > 4 or causes.count("capitalization") >= 4:
            raise ValueError("Restart limit")
        log = folder / f"restart-{len(logs)}.json"
        if not log.exists():
            study.once(log, dict(at=study.utc_now(), causes=causes))
        print("Verified", i+1, causes, flush=True)
        if causes[-1] == "transport" and causes.count("transport") >= 2:
            time.sleep(30)
        return


def main():
    os.umask(0o077)
    sha, = sys.argv[1:]
    with (study.ROOT / "lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for restart in range(10):
            inspect(sha)
            try:
                study.execute(sha, start=True)
                return
            except (subprocess.TimeoutExpired, RuntimeError, ValueError) as exc:
                if isinstance(exc, ValueError) and str(exc) not in {
                    "Judge transport error", "Untraceable quote"
                }:
                    raise
                if isinstance(exc, RuntimeError) and not str(exc).startswith("Judge failed"):
                    raise
                print("Interrupted", type(exc).__name__, flush=True)
        raise RuntimeError("Review repeated network problems")


if __name__ == "__main__":
    main()
