"""Creativity pilot. One immutable native Ollama request per planned cell."""
from __future__ import annotations

import argparse
from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import time
from urllib.request import Request

from . import creativity_judge as judge
from .calibration_run import LocalClient, ROOT, UPSTREAM, once, save
from .external_cli_native import NativeResponse
from .mistral_profile import normalize_events
from .ollama_resource_gate import gate
from .runner import sha256_file, utc_now
from .workflow_watchdog import run_bounded

STUDY = judge.BASE / "study-01"
REGISTRY = ROOT / "models/creativity-v0.1.json"
SEEDS = (42, 314159, 271828)
MODULE = "local_llm_benchmark.creativity_suite"
read = judge.read


def inventory():
    models = read(REGISTRY)
    cases = read(judge.TASKS / "cases.json")
    checks = [
        len(models) == len({p["name"] for p in models}) == len({p["digest"] for p in models}) == 13,
        len(cases["tasks"]) == 6,
        all(re.fullmatch("[0-9a-f]{64}", m["digest"]) and
            m["num_ctx"] == (262144 if m["name"].startswith("flint-") else 131072) and
            "temperature" in m["sampling"] for m in models),
        all(len(t["checks"]) == 3 and len(set(t["baselines"])) >= 4
            and t["axis"] and t["prompt"] and t["words"] > 0 for t in cases["tasks"].values()),
    ]
    if not all(checks):
        raise ValueError("Invalid input set")
    return {p["name"]: p for p in models}, cases


def matrix(models, tasks):
    rows = []
    rng = random.Random(261244378)
    order = list(models)
    rng.shuffle(order)
    for model in order:
        for seed in SEEDS:
            keys = list(tasks)
            rng.shuffle(keys)
            for key in keys:
                rows.append(dict(id=f"c{len(rows)+1:03d}", model=model, case=key, seed=seed))
    return rows


def sources():
    files = [REGISTRY, judge.TASKS / "cases.json", judge.TASKS / "controls.json",
             judge.TASKS / "transfer-control.json", judge.TASKS / "README.md"]
    files += [Path(__file__).with_name(k + ".py") for k in (
        "creativity_suite", "creativity_judge", "creativity_analysis", "ollama_resource_gate",
        "workflow_watchdog", "calibration_run", "external_cli_native", "mistral_profile",
        "ollama", "qwen_core_calibration_recovery", "ripple_qualification")]
    return {str(p.relative_to(ROOT)): sha256_file(p) for p in files}


def verify_tag(client, version, model):
    if client.version()["version"] != version or not any(
            x["name"] == model["name"] and x["digest"] == model["digest"]
            for x in client.list_models()["models"]):
        raise ValueError("Changed Ollama version or model " + model["name"])


def deployment(client, version, model):
    verify_tag(client, version, model)
    show = client.show_model(model["name"])
    contexts = [v for k, v in show["model_info"].items() if k.endswith(".context_length")]
    if (not contexts or max(contexts) < model["num_ctx"]
            or any(show.get(k) != model[k] for k in ("renderer", "parser"))
            or "completion" not in show["capabilities"]):
        raise ValueError("Deployment mismatch " + model["name"])
    think = model["think"]
    options = show.get("thinking", {}).get("values")
    if think is not None and ("thinking" not in show["capabilities"]
            or (options is not None and think not in options)
            or (options is None and think is not True)):
        raise ValueError("Thinking control mismatch")
    return dict(max_context=max(contexts), thinking_options=options,
                template=judge.digest(show.get("template")), parameters=judge.digest(show.get("parameters")))


def prepare(directory, client):
    models, cases = inventory()
    scores = judge.calibration(judge.BASE / "calibration-01")
    transfer = judge.transfer(judge.BASE / "transfer-01")
    if min(transfer.values()) < 2:
        raise ValueError("Check positive transfer control")
    scores["transfer"] = transfer
    version = client.version()["version"]
    plan = dict(schema="creative-pilot-v0.1", at=utc_now(), runtime=version, models=models,
                deployments={k: deployment(client, version, m) for k, m in models.items()},
                cases=cases, trials=matrix(models, cases["tasks"]), sources=sources(),
                calibration=scores, reviewer=judge.CLI, seconds=3600, retries=0)
    directory.mkdir(parents=True, exist_ok=False)
    once(directory / "plan.json", plan)
    return dict(cells=len(plan["trials"]), sha256=sha256_file(directory / "plan.json"))


def verified(directory, sha, *, check_source=True):
    path = directory / "plan.json"
    if sha256_file(path) != sha:
        raise ValueError("Plan mismatch")
    plan = read(path)
    if check_source and plan["sources"] != sources():
        raise ValueError("Study sources changed")
    if plan["trials"] != matrix(plan["models"], plan["cases"]["tasks"]):
        raise ValueError("Matrix mismatch")
    return plan


def request(plan, trial, *, last):
    model = plan["models"][trial["model"]]
    data = plan["cases"]
    system = data["system"]
    if model["prefix"]:
        system = model["prefix"] + "\n\n" + system
    payload = dict(model=model["name"], messages=[
        dict(role="system", content=system),
        dict(role="user", content=judge.user(data["tasks"][trial["case"]]))],
        options={**model["sampling"], "seed": trial["seed"], "num_ctx": model["num_ctx"],
                 "num_predict": model["num_ctx"]}, stream=True, truncate=False, shift=False,
        keep_alive=0 if last else "45s")
    if model["think"] is not None:
        payload["think"] = model["think"]
    return payload


def receive(payload, events, tagged):
    representation = "native"
    if tagged:
        events, audit = normalize_events(list(events), "tagged_mistral_thinking")
        representation = audit["representation"]
    parser = NativeResponse(payload, 1)
    for event in events:
        parser.feed(event)
    parser.finish()
    text = parser.message["content"]
    status = parser.finish_reason
    if status == "stop" and parser.usage["total_tokens"] >= payload["options"]["num_ctx"]:
        status = "context_full"
    if status == "stop" and not text.strip():
        status = "empty"
    if re.search(r"<(?:/?think(?:ing)?|\|channel\|>analysis|\|analysis\|)|\[/?THINK\]", text, re.I):
        status, text = "channel_leak", ""
    return dict(status="ok" if status == "stop" else status, text=text, usage=parser.usage,
                framing=representation, thinking_chars=parser.thinking_characters)


def worker(directory, sha, code):
    if not os.environ.get("LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"):
        raise ValueError("Missing process watchdog")
    plan = verified(directory, sha)
    index = int(code[1:]) - 1
    trial = plan["trials"][index]
    cell = directory / "trials" / code
    if (trial["id"] != code or read(cell / "started.json")["plan"] != sha
            or (cell / "outcome.json").exists()):
        raise ValueError("Invalid attempt")
    following = plan["trials"][index+1:index+2]
    payload = request(plan, trial, last=not following or following[0]["model"] != trial["model"])
    once(cell / "request.json", payload)
    req = Request(UPSTREAM + "/api/chat", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json", "Accept": "application/x-ndjson"})
    with LocalClient(plan["seconds"]).opener.open(req, timeout=plan["seconds"]) as response:
        result = receive(payload, (json.loads(line) for line in response if line.strip()),
                         bool(plan["models"][trial["model"]]["prefix"]))
    result["mechanical"] = judge.mechanics(plan["cases"]["tasks"][trial["case"]], result["text"])
    save(cell / "response.json", result)


def outcome(directory, trial, sha):
    cell = directory / "trials" / trial["id"]
    if not cell.exists():
        return {"status": "pending"}
    if not (cell / "outcome.json").exists():
        return {"status": "in_progress"}
    receipt = read(cell / "outcome.json")
    if receipt["plan"] != sha or receipt["trial"] != trial:
        raise ValueError("Mismatched cell")
    for filename, hash_value in receipt["files"].items():
        if sha256_file(cell / filename) != hash_value:
            raise ValueError("Changed evidence in " + trial["id"])
    if receipt["status"] == "ok" and not {"request.json", "response.json"} <= receipt["files"].keys():
        raise ValueError("Missing evidence")
    return receipt


def seal(cell, sha, trial, status, reason, seconds):
    files = {f: sha256_file(cell / f) for f in
             ("started.json", "request.json", "response.json", "resident.json", "watchdog/watchdog.json")
             if (cell / f).is_file()}
    receipt = dict(plan=sha, trial=trial, at=utc_now(), status=status, reason=reason,
                   elapsed_seconds=round(seconds, 3) if seconds is not None else None, files=files)
    once(cell / "outcome.json", receipt)
    return receipt


def measure(directory, plan, sha, trial, client):
    cell = directory / "trials" / trial["id"]
    model = plan["models"][trial["model"]]
    cell.mkdir(parents=True, exist_ok=False)
    once(cell / "started.json", dict(plan=sha, trial=trial, at=utc_now()))
    start = time.time()
    observed = set()

    def monitor():
        if time.time() - start >= plan["seconds"]:
            raise TimeoutError("deadline_including_sleep")
        gate(client, model)
        if not observed:
            for entry in client.list_running_models()["models"]:
                if entry["digest"] == model["digest"] and entry.get("context_length"):
                    if entry["context_length"] != model["num_ctx"]:
                        raise RuntimeError("resident_context_mismatch")
                    observed.add(entry["context_length"])
                    once(cell / "resident.json", dict(at=utc_now(), digest=model["digest"],
                                                      num_ctx=entry["context_length"]))

    try:
        w = run_bounded([sys.executable, "-B", "-m", MODULE, "_worker", sha, trial["id"]],
                        cell / "watchdog", seconds=plan["seconds"], monitor=monitor)
        elapsed = max(w["elapsed_seconds"], time.time() - start)
        if w["timed_out"] or elapsed >= plan["seconds"]:
            status, reason = "timeout", "deadline_including_sleep"
        elif not w["cleanup_finished"]:
            status, reason = "failed", "worker_cleanup_unverified"
        elif w["monitor_error"]:
            status, reason = "safety_stop", w["monitor_error"]["message"]
        elif w["returncode"]:
            status, reason = "failed", "see watchdog/worker.stderr"
        else:
            status = read(cell / "response.json")["status"]
            reason = status
    except BaseException as exc:
        seal(cell, sha, trial, "interrupted", str(exc), time.time() - start)
        raise
    return seal(cell, sha, trial, status, reason, elapsed)


def snapshot(directory):
    sha = sha256_file(directory / "plan.json")
    plan = verified(directory, sha, check_source=False)
    counts = Counter(outcome(directory, t, sha)["status"] for t in plan["trials"])
    with (directory / "run.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            running = False
        except BlockingIOError:
            running = True
    return dict(running=running, counts=dict(counts), total=len(plan["trials"]),
                pause=(directory / "PAUSE").exists(),
                last=read(directory / "status.json") if (directory / "status.json").exists() else None)


def run(directory, sha, client, *, resume=False):
    with (directory / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = verified(directory, sha)
        pause = directory / "PAUSE"
        if resume:
            pause.unlink(missing_ok=True)
        started = directory / "activated.json"
        if started.exists():
            if read(started)["sha"] != sha or not resume:
                raise ValueError("Check existing run before resuming")
        else:
            once(started, dict(sha=sha, at=utc_now()))
        active = None
        finished = 0

        def log(state, reason):
            event = dict(at=utc_now(), state=state, reason=reason, trial=active, finished=finished)
            save(directory / "status.json", event)
            with (directory / "events.jsonl").open("a") as out:
                out.write(json.dumps(event, ensure_ascii=False) + "\n")
            print(json.dumps(event), flush=True)

        def wait(allowed, warmup=0):
            quiet = None
            previous = None
            while not pause.exists():
                try:
                    gate(client, allowed)
                except RuntimeError as err:
                    quiet = None
                    reason = str(err)
                    if reason.startswith("resident_context_mismatch"):
                        raise
                    if previous != reason:
                        log("waiting", reason)
                    previous = reason
                    time.sleep(10)
                else:
                    if quiet is None:
                        quiet = time.monotonic()
                    if time.monotonic() - quiet >= warmup:
                        return True
                    time.sleep(5)
            log("paused", "owner_pause")
            return False

        previous = None
        try:
            for trial in plan["trials"]:
                active = trial["id"]
                state = outcome(directory, trial, sha)["status"]
                if state == "in_progress":
                    raise RuntimeError("Unsealed attempt requires investigation " + active)
                if state != "pending":
                    finished += 1
                    continue
                model = plan["models"][trial["model"]]
                if previous != trial["model"]:
                    log("admission", "new_model")
                    if not wait(None, 30):
                        return
                    if deployment(client, plan["runtime"], model) != plan["deployments"][trial["model"]]:
                        raise ValueError("Model metadata changed")
                else:
                    verify_tag(client, plan["runtime"], model)
                if not wait(model if previous == trial["model"] else None):
                    return
                verified(directory, sha)
                if pause.exists():
                    log("paused", "owner_pause")
                    return
                log("generating", trial["model"])
                receipt = measure(directory, plan, sha, trial, client)
                finished += 1
                state = receipt["status"]
                log("sealed", dict(status=state, reason=receipt["reason"]))
                if state == "failed":
                    raise RuntimeError("Inspect worker before resuming " + active)
                previous = trial["model"] if state not in ("timeout", "safety_stop") else None
                if previous is None:
                    # No retries. Let Ollama expire our bounded keep-alive before readmission.
                    log("cooldown", state)
                    if not wait(None, 30):
                        return
            active = None
            if wait(None):
                log("complete", "all_attempts_sealed")
        except BaseException as exc:
            log("stopped", f"{type(exc).__name__} {exc}")
            raise


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("prepare", "status", "pause", "start", "resume", "_worker"):
        cmd = sub.add_parser(name)
        if name in ("start", "resume", "_worker"):
            cmd.add_argument("sha")
        if name in ("start", "resume"):
            cmd.add_argument("--review", action="store_true")
        if name == "_worker":
            cmd.add_argument("code")
    args = parser.parse_args()
    if args.action == "prepare":
        print(prepare(STUDY, LocalClient(25)))
    elif args.action == "pause":
        (STUDY / "PAUSE").touch()
        print("Pause after current trial")
    elif args.action == "status":
        print(json.dumps(snapshot(STUDY), indent=2))
    elif args.action == "_worker":
        worker(STUDY, args.sha, args.code)
    else:
        run(STUDY, args.sha, LocalClient(15), resume=args.action == "resume")
        if (args.review and read(STUDY / "status.json")["state"] == "complete"
                and not (STUDY / "PAUSE").exists()):
            subprocess.run([sys.executable, "-B", "-m", "local_llm_benchmark.creativity_analysis"],
                           cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
