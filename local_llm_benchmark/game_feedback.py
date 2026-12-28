"""Follow-up to falling-blocks-v0.1. Independent Vibe sessions, fixed human feedback."""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

from . import falling_blocks as fb
from . import falling_blocks_transport as transport
from . import game_review as review
from .calibration_run import LocalClient, once
from .runner import sha256_file, utc_now
from .ripple_qualification import host_memory

MODULE = "local_llm_benchmark.game_feedback"
SCHEMA = "game-feedback-v0.1"
LIMIT = 1800
MARKER = "VIBE_SESSION_RESUME_6c7218"
READ = fb.read


def folder(name):
    if not name or not name.replace("-", "").isalnum() or (fb.BASE/name).resolve() != fb.BASE/name:
        raise ValueError("Invalid study name")
    return fb.BASE/name


def prompt(vote, available):
    original = (fb.TASK/"briefing.md").read_text().strip()
    env = (fb.TASK/"environment.md").read_text()
    tools = env[env.index("Liefere dort"):]
    parts = ["Ursprünglicher Auftrag", original]
    if available:
        parts.append("Überarbeite dein vorhandenes Spiel anhand der persönlichen Rückmeldung. "
                     "Deine bisherige Fassung liegt im Arbeitsordner. Der Auftraggeber spielt die neue Version selbst.")
        parts += ["Rückmeldung des Spielers", vote["note"]]
        if vote["unplayable"]:
            parts.append("Als nicht spielbar markiert.")
        if vote["scores"]:
            scores = [f'{c["title"]} {vote["scores"][c["key"]]}/3' for c in review.CRITERIA]
            parts.append("Vergebene Noten von 0 bis 3\n" + "\n".join(scores))
        if vote["again"]:
            again = {"no":"Nein","maybe":"Vielleicht","yes":"Ja"}[vote["again"]]
            parts.append("Noch eine Runde? " + again)
    else:
        if vote != review.empty()["votes"]["A"]:
            raise ValueError("A missing baseline must not carry a vote")
        parts.append("Für den früheren Versuch liegt keine Spieldatei vor. "
                     "Erstelle jetzt eine erste spielbare Fassung im leeren Arbeitsordner.")
    parts.append("Du hast höchstens 30 Minuten einschließlich aller Tests. " + tools)
    return "\n\n".join(parts)


def source_hashes():
    result = fb.sources()
    for path in (Path(__file__),Path(transport.__file__),fb.TASK/"criteria.json"):
        result[str(path.relative_to(fb.ROOT))] = sha256_file(path)
    return result


def write_assets(root, files):
    root.mkdir(parents=True,exist_ok=True)
    for name, body in files.items():
        dest = root/name
        if not dest.resolve().is_relative_to(root.resolve()) or any(x.startswith(".") for x in Path(name).parts):
            raise ValueError("Unexpected game asset")
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open("xb") as out:
            out.write(body)
    if fb.game.snapshot(root) != files:
        raise ValueError("Game copy mismatch")


def baseline(source):
    original = fb.verified(source)
    games = review.load_games(source)
    record = READ(source/"review/Aufloesung.json")
    blind = READ(source/"review/Blindurteile.json")
    if ({k:v for k,v in record.items() if k!="models"}!=blind or
            not review.complete(blind["sheet"],blind["missing"]) or
            set(blind["missing"])!={s for s,g in games.items() if "index.html" not in g["files"]}):
        raise ValueError("Inconsistent original human review")
    for slot,g in games.items():
        if g["name"]!=record["models"][slot]["model"]:
            raise ValueError("Original model identity changed")
    return original, games, blind


def prepare(directory, source):
    original,games,blind = baseline(source)
    client = LocalClient(20)
    fb.gate(client)
    if fb.cli.runtime_identity(fb.ROOT,"vibe",condition="v0.3")!=original["runtime"]:
        raise RuntimeError("Vibe changed")
    directory.mkdir(mode=0o700,parents=True,exist_ok=False)
    repairs, absent, jobs = [], [], {}
    for slot,game in games.items():
        name = game["name"]
        available = "index.html" in game["files"]
        vote = blind["sheet"]["votes"][slot]
        write_assets(directory/"initial"/slot,game["files"])
        jobs[name] = dict(slot=slot, mode="revision" if available else "first_delivery",
                          initial=fb.game.fingerprints(game["files"]),feedback=vote if available else None,
                          prompt=prompt(vote,available))
        (repairs if available else absent).append(name)
    secrets.SystemRandom().shuffle(repairs)
    plan = {key:original[key] for key in ("anonymous","entries","browser","runtime","ollama","selection")}
    plan.update(schema=SCHEMA,created=utc_now(),seconds=LIMIT,source=source.name,order=repairs+absent,
                jobs=jobs,source_hashes=source_hashes(),previous={file:sha256_file(source/file)
                for file in ("plan.json","review/Blindurteile.json","review/Aufloesung.json")})
    first = plan["order"][0]
    for name,entry in plan["entries"].items():
        reg = entry["registry"]
        shutil.copyfile(source/reg,directory/reg)
        binding = fb.binding_for(directory,entry)
        metadata = fb.deployment(client,entry,plan["ollama"])
        once(directory/("metadata-"+jobs[name]["slot"]+".json"),metadata)
        tok = entry["tokenizer"]
        sys.path.insert(0,tok["runtime"])
        fb.core.ArtifactTokenizer(Path(tok["path"]),tok["sha256"])
        data,_ = binding.prepare(dict(model=name,stream=True,messages=[dict(role="user",content=jobs[name]["prompt"])]),api="openai")
        if data["options"]["num_ctx"] != entry["condition"]["limits"]["num_ctx"] or data.get("think")!=binding.profile.get("think"):
            raise ValueError("Profile mismatch")
    once(directory/"plan.json",plan)
    proof = fb.smoke(directory,plan,plan["entries"][first],READ(directory/("metadata-"+jobs[first]["slot"]+".json")))
    proof.update(plan_sha256=sha256_file(directory/"plan.json"),at=utc_now(),revisions=len(repairs),first_deliveries=len(absent))
    once(directory/"ready.json",proof)
    verify(directory)
    return proof


def verify(directory):
    plan = READ(directory/"plan.json")
    if (sha256_file(directory/"plan.json")!=READ(directory/"ready.json")["plan_sha256"]
            or plan["schema"]!=SCHEMA or plan["seconds"]!=LIMIT or source_hashes()!=plan["source_hashes"]
            or fb.game.runtime()!=plan["browser"]):
        raise RuntimeError("Feedback study changed")
    src = folder(plan["source"])
    if any(sha256_file(src/file)!=digest for file,digest in plan["previous"].items()):
        raise RuntimeError("Original decisions changed")
    original = READ(src/"plan.json")
    if (any(original[k]!=plan[k] for k in ("entries","anonymous","ollama","runtime","browser"))
            or sorted(plan["order"])!=sorted(plan["entries"])):
        raise ValueError("Original cohort changed")
    for name,job in plan["jobs"].items():
        reg=plan["entries"][name]["registry"]
        if (sha256_file(directory/reg)!=sha256_file(src/reg) or plan["anonymous"][job["slot"]]!=name or
                fb.game.fingerprints(fb.game.snapshot(directory/"initial"/job["slot"]))!=job["initial"]):
            raise ValueError("Starting copy or profile changed")
    return plan


def strip_marker(payload):
    messages=[]
    for msg in payload["messages"]:
        if msg["role"]=="user" and isinstance(msg.get("content"),str):
            if msg["content"]==MARKER:
                continue
            content=msg["content"].replace("\n\n### user\n"+MARKER,"")
            content=content.replace("<previous_user_message>\n"+MARKER+"\n</previous_user_message>","")
            msg=dict(msg,content=content)
        messages.append(msg)
    return dict(payload,messages=messages)


def match_open(request, previous):
    clean=strip_marker(request)
    if (len(clean["messages"])+1!=len(request["messages"]) or
            len(clean["messages"])!=len(previous["messages"]) or
            dict(clean,messages=[])!=dict(previous,messages=[])):
        raise ValueError("Not the same pending call")
    for a,b in zip(previous["messages"][1:],clean["messages"][1:]):
        if a!=b and not (a["role"]=="assistant" and not a.get("content") and not b.get("content")
                          and dict(a,content="")==dict(b,content="")):
            raise ValueError("Conversation does not match pending call")
    return previous


class ResumeBinding(transport.ContinueBinding):
    def prepare(self,payload,*,api):
        if self.previous is not None:
            payload = match_open(payload,self.previous)
            self.previous = None
        else:
            payload = strip_marker(payload)
        return self.original.prepare(payload,api=api)


class ResumeAdmission(fb.ContextAdmission):
    def admit(self,request):
        native,details = super().admit(request)
        if self.pending is not None:
            if READ(self.pending)!=native:
                raise RuntimeError("Sampler or model input changed")
            self.pending = None
        return native,details


def invoke(run, binding, gateway, plan, job, prior):
    with fb.game.bridge(run,plan["browser"],gateway.deadline) as (port,url):
        env,argv,inv = fb.configure(run,binding,gateway,plan["browser"],port,url,plan["runtime"],job["prompt"])
        initial=fb.game.snapshot(prior/"workspace" if prior else run.parent/"initial"/job["slot"])
        write_assets(run/"workspace",initial)
        once(run/"input.json",dict(files=fb.game.fingerprints(initial),mode=job["mode"],at=utc_now()))
        if prior:
            log = transport.VIBE_SESSIONS
            session = READ(next((prior/log).glob("session_*/meta.json")))["session_id"]
            for sub in (log,"agent-state/tmp"):
                shutil.copytree(prior/sub,run/sub,dirs_exist_ok=True,symlinks=True)
            argv=argv[:-2]+["--resume",session,"-p",MARKER]
            last = sorted((prior/"wire").glob("request-????.json"))[-1]
            gateway.binding=ResumeBinding(binding,READ(last))
            gateway.admission.pending=last.with_suffix(".upstream.json")
        with (run/"out.jsonl").open("xb") as out,(run/"err.txt").open("xb") as err:
            return subprocess.call(fb.sandbox_command(run,inv,argv),env=env,cwd=run/"workspace",
                                   stdin=subprocess.DEVNULL,stdout=out,stderr=err)


def worker(directory,index):
    deadline = float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    plan = verify(directory)
    name = plan["order"][index]
    entry,job=plan["entries"][name],plan["jobs"][name]
    run=directory/f"attempt-{index+1}"
    start=READ(run/"start.json")
    if (run/"wire").exists() or start["model"]!=name:
        raise RuntimeError("Attempt already used")
    prior = directory/start["archive"] if start.get("archive") else None
    binding=fb.binding_for(directory,entry)
    ctx=entry["condition"]["limits"]["num_ctx"]
    backend=fb.Backend(run,deadline,binding.profile,entry["tokenizer"],10000)
    metadata=fb.deployment(backend,entry,plan["ollama"])
    if backend.list_running_models()["models"]:
        raise RuntimeError("Busy before load")
    backend._request_json("POST","/api/chat",dict(model=name,messages=[],stream=False,keep_alive="5m",options=dict(num_ctx=ctx)))
    fb.check_resident(backend,binding.profile,ctx)
    once(run/"residency.json",backend.list_running_models())
    admission=ResumeAdmission(backend.render,backend.count,context_tokens=ctx)
    admission.pending=None
    with transport.QueuedGateway(binding,directory=run/"wire",backend=backend,metadata=metadata,
                                 admission=admission,deadline=deadline) as gateway:
        rc=invoke(run,binding,gateway,plan,job,prior)
    once(run/"cli.json",dict(returncode=rc,requests=len(gateway.requests),at=utc_now(),
         all_complete=bool(gateway.requests) and all(t.get("status")=="complete" for t in gateway.requests)))
    if rc!=0:
        raise RuntimeError("Vibe failed")


def can_resume(run,result):
    if (result["status"]!="guard" or not result["stop_reason"]
        or "memory_pressure" not in result["stop_reason"]["message"] or result["seconds"]>=LIMIT
        or not (run/"input.json").exists()):
        return False
    calls=sorted((run/"wire").glob("request-????.json"))
    if not calls or not calls[-1].with_suffix(".upstream.json").exists():
        return False
    stream=calls[-1].with_suffix(".upstream.ndjson")
    if not stream.exists() or len(list((run/transport.VIBE_SESSIONS).glob("session_*/meta.json")))!=1:
        return False
    with stream.open("rb") as lines:
        return not any(b'"done": true' in line for line in lines)


def wall_watch(run,entry,budget):
    monitor=fb.monitor_for(run,entry)
    end=time.time()+budget
    next_record=0
    def check():
        nonlocal next_record
        if time.time()>=end:
            raise TimeoutError("Wall time including sleep exhausted")
        if time.monotonic()>=next_record:
            with (run/"memory.jsonl").open("a") as out:
                out.write(json.dumps(dict(at=utc_now(),**host_memory()))+"\n")
            next_record=time.monotonic()+20
        monitor()
    return check


def run_job(directory,plan,index,run,prior=None):
    name=plan["order"][index]
    entry,job=plan["entries"][name],plan["jobs"][name]
    before=READ(run/"result.json") if prior else {}
    budget=LIMIT-before.get("seconds",0)
    if prior:
        if prior.exists() or not can_resume(run,before):
            raise RuntimeError("Not a pending request")
        run.rename(prior)
    run.mkdir()
    once(run/"start.json",dict(at=utc_now(),model=name,remaining=budget,
          archive=prior.name if prior else None,plan_sha256=sha256_file(directory/"plan.json")))
    fb.mark(directory,"active",position=index+1,mode=job["mode"],continued=bool(prior),remaining=budget)
    try:
        try:
            with fb.core.tree_watchdog():
                watch=fb.workflow_watchdog.run_bounded([sys.executable,"-B","-m",MODULE,"worker",directory.name,str(index)],
                      run/"watchdog",seconds=budget,monitor=wall_watch(run,entry,budget))
        except RuntimeError as err:
            watch=READ(run/"watchdog/watchdog.json")
            if not (watch["monitor_error"] and watch["cleanup_finished"] and watch["cleanup"][-1]["result"]["passed"]):
                raise
            once(run/"cleanup-warning.json",dict(detail=str(err),at=utc_now()))
    finally:
        fb.finish_model(entry["condition"]["candidate"])
    if not watch["cleanup_finished"]:
        raise RuntimeError("Cleanup incomplete, inspect watchdog")
    if not (run/"input.json").exists() and not (run/"workspace").exists():
        write_assets(run/"workspace",fb.game.snapshot(prior/"workspace" if prior else directory/"initial"/job["slot"]))
    files=fb.game.fingerprints(fb.game.snapshot(run/"workspace"))
    cli=READ(run/"cli.json") if (run/"cli.json").exists() else {}
    status=("limit" if watch["timed_out"] else "guard" if watch["monitor_error"] else
            "technical" if watch["returncode"] or not cli.get("all_complete") else
            "missing" if "index.html" not in files else "unchanged" if files==job["initial"] else "delivered")
    reason=watch["monitor_error"]
    if status=="technical":
        reason=dict(type="CLI",message=(run/"err.txt").read_text()[-500:] if (run/"err.txt").is_file()
                    else (run/"watchdog/worker.stderr").read_text()[-500:])
    result=dict(files=files,seconds=before.get("seconds",0)+watch["elapsed_seconds"],finished=utc_now(),
                mode=job["mode"],status=status,cli=cli,changed=files!=job["initial"],stop_reason=reason,
                archive=prior.name if prior else None,first_seconds=before.get("seconds",0),
                requests=before.get("requests",0)+len(list((run/"wire").glob("*.upstream.json"))),
                browser_checks=before.get("browser_checks",0)+len(list((run/"checks").glob("*.json"))))
    once(run/"result.json",result)
    fb.mark(directory,"boundary",position=index+1,status=status,seconds=round(result["seconds"],1),changed=result["changed"],
            reason=reason if status=="guard" else None)
    return result


def cooldown(directory,client):
    fb.mark(directory,"cooldown",reason="memory_pressure",stable_seconds=180)
    for i in range(13):
        if (directory/"PAUSE").exists():
            return False
        with (directory/"memory-recovery.jsonl").open("a") as out:
            out.write(json.dumps(dict(at=utc_now(),**host_memory()))+"\n")
        fb.gate(client)
        if i<12:
            time.sleep(15)
    return True


def execute(directory):
    plan=verify(directory)
    client=LocalClient(15)
    if fb.cli.runtime_identity(fb.ROOT,"vibe",condition="v0.3")!=plan["runtime"]:
        raise RuntimeError("Vibe changed")
    for recover in (False,True):
        for i,name in enumerate(plan["order"]):
            run=directory/f"attempt-{i+1}"
            prior=directory/f"guard-{i+1}"
            if run.exists():
                result=READ(run/"result.json")
                if result["files"]!=fb.game.fingerprints(fb.game.snapshot(run/"workspace")):
                    raise RuntimeError("Workspace changed")
                if not recover or prior.exists() or not can_resume(run,result):
                    continue
            elif recover:
                raise RuntimeError("Missing attempt")
            if (directory/"PAUSE").exists():
                return fb.mark(directory,"paused",reason="owner_requested_boundary")
            verify(directory)
            fb.gate(client)
            fb.deployment(client,plan["entries"][name],plan["ollama"])
            result=run_job(directory,plan,i,run,prior if recover else None)
            if result["status"]=="technical":
                return fb.mark(directory,"paused",reason="inspect technical result",position=i+1)
            if result["status"]=="guard":
                if "memory_pressure" not in result["stop_reason"]["message"] or not cooldown(directory,client):
                    return fb.mark(directory,"paused",reason=result["stop_reason"],position=i+1)
    fb.mark(directory,"finished",completed=len(plan["order"]))


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prepare","start","worker","status"))
    parser.add_argument("study")
    parser.add_argument("argument",nargs="?")
    args=parser.parse_args()
    directory=folder(args.study)
    if args.action=="prepare":
        print(prepare(directory,folder(args.argument)))
    elif args.action=="worker":
        worker(directory,int(args.argument))
    elif args.action=="status":
        print(READ(directory/"state.json") if (directory/"state.json").exists() else "Not started")
    else:
        with (directory/"run.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            awake=subprocess.Popen(["/usr/bin/caffeinate","-i","-w",str(os.getpid())])
            try:
                execute(directory)
            except Exception as exc:
                fb.mark(directory,"paused",reason=f"{type(exc).__name__}: {exc}")
                raise
            finally:
                awake.terminate()
                awake.wait(timeout=5)


if __name__=="__main__":
    main()
