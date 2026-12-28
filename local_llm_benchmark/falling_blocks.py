"""Five independent Vibe builds of an original falling-block browser game."""
from __future__ import annotations

import argparse
from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request

from . import core_live_qualification as core
from . import external_cli as cli
from . import game_browser as game
from . import workflow_watchdog
from .calibration_run import LocalClient, once, save
from .core_profile import ProfileBinding
from .core_profile_gateway import CoreProfileGateway
from .external_cli_sandbox import build_profile, sandbox_command
from .ollama_resource_gate import gate
from .ripple_profile import RippleBinding
from .runner import sha256_file, utc_now
from .workflow_context import ContextAdmission

ROOT, TASK = game.ROOT, game.TASK
STUDIES = ROOT/"results/agentic-studies"
BASE = STUDIES/"falling-blocks-v0.1"
MODULE = "local_llm_benchmark.falling_blocks"
REPORTS = ["comprehensive-comparison-with-ripple", "muse-glimmer-1.5-vs-qwen"]
HISTORY = [
    "profiled-core-comparison-v0.1/preparation-20261126T173838Z",
    "flint-suite-v0.1/study-20261209T055521Z",
    "ripple-comparison-v0.1/study-20261213T130233Z",
    "muse-glimmer-1.5-comparison-v0.1/study-20261221T083048Z-channel",
]
SLOTS = "ABCDE"


def read(path):
    return json.loads(path.read_text())


def ranking():
    matrix = {}
    for report in REPORTS:
        for row in read(ROOT/"reports"/(report+"-v0.1.json"))["by_system"]:
            if row["family"] != "coding":
                continue
            scores = matrix.setdefault(row["model"], {})
            value = row["fully_accepted"]
            if row["planned"] != 6 or scores.setdefault(row["system"], value) != value:
                raise ValueError("Inconsistent historical observations")
    if len(matrix) != 12 or any(set(row) != {"direct-coding","mini-coding","pi-coding","mirror","vibe"}
                                for row in matrix.values()):
        raise ValueError("Expected complete historical coding data")
    totals = sum((Counter(row) for row in matrix.values()), Counter())
    ranked = sorted(matrix, key=lambda k: -sum(matrix[k].values()))
    if sum(matrix[ranked[4]].values()) <= sum(matrix[ranked[5]].values()) or totals.most_common(1)[0][0] != "vibe":
        raise ValueError("Revisit cohort and harness before study")
    return dict(matrix=matrix, totals=dict(totals), cohort=ranked[:5])


def profiles(names):
    result = {}
    for history in HISTORY:
        path = STUDIES/history/"plan.json"
        plan = read(path)
        for c in plan["cells"]:
            key = c["model"]
            if c["system"]!="vibe" or key not in names or c["condition"]["limits"]["seed"]!=42:
                continue
            tok = plan["tokenizer"] if "tokenizer" in plan else plan["tokenizers"][c.get("alias",key)]
            item = dict(condition=c["condition"], tokenizer=tok, history=history, history_sha256=sha256_file(path))
            if result.setdefault(key,item) != item:
                raise ValueError("Ambiguous historical profile")
    if set(result)!=set(names):
        raise ValueError("Incomplete cohort")
    return result


def binding_for(directory, spec):
    cond = spec["condition"]
    ripple = cond["candidate"].get("reasoning_control")=="model_managed_no_switch"
    cls = RippleBinding if ripple else ProfileBinding
    return cls(cond, registry_path=directory/spec["registry"])


def deployment(client, spec, version):
    c = spec["condition"]
    profile = c["candidate"]
    runtime = client.version()
    name = profile["model"]
    tag = next(t for t in client.list_models()["models"] if t["name"]==name)
    show = client.show_model(name)
    sizes = [v for k,v in show["model_info"].items() if k.endswith(".context_length") and type(v) is int]
    if (runtime["version"] != version or tag["digest"] != profile["model_digest"]
            or any(show.get(k)!=profile.get(k) for k in ("renderer","parser"))
            or not {"completion","tools","thinking"} <= set(show["capabilities"])
            or not sizes or max(sizes)<c["limits"]["num_ctx"]):
        raise RuntimeError("Deployment mismatch: "+name)
    if "think" in profile and show.get("thinking") and profile["think"] not in show["thinking"]["values"]:
        raise RuntimeError("Unsupported thinking profile: "+name)
    return dict(runtime=runtime, tag=tag, show=show)


def sources():
    files = [Path(__file__), Path(game.__file__), TASK/"briefing.md", TASK/"environment.md",
             TASK/"browser.cjs", TASK/"check.py", *(ROOT/"reports"/(s+"-v0.1.json") for s in REPORTS)]
    files += [Path(__file__).with_name(k+".py") for k in ("external_cli","external_cli_sandbox",
              "core_profile_gateway","core_profile","ripple_profile","core_profiled_native",
              "workflow_context","external_cli_native","core_live_qualification","workflow_watchdog",
              "ollama_resource_gate")]
    return {str(p.relative_to(ROOT)):sha256_file(p) for p in files}


class Backend(core.Backend):
    def stream_chat(self, payload):
        if self.generations >= self.maximum_requests:
            raise RuntimeError("Emergency request limit")
        self.generations += 1
        check_resident(self, self.profile, payload["options"]["num_ctx"])
        req = urllib.request.Request("http://127.0.0.1:11434/api/chat",json.dumps(payload).encode(),
                                    {"Content-Type":"application/json"})
        with self.opener.open(req, timeout=max(.01,self.deadline-time.monotonic())) as response:
            for line in response:
                if line.strip():
                    event = json.loads(line)
                    if event.get("error"):
                        raise ValueError(event["error"])
                    yield event


def check_resident(client, profile, context):
    resident = client.list_running_models()["models"]
    if len(resident)!=1 or resident[0]["name"]!=profile["model"] or resident[0]["digest"]!=profile["model_digest"] or resident[0].get("context_length")!=context:
        raise RuntimeError("Bound model or context not resident")


class Gateway(CoreProfileGateway):
    """Reuse the frozen translators, check the installed deployment on the new runtime."""
    def __init__(self, *args, metadata, **kwargs):
        super().__init__(*args, **kwargs)
        self.metadata = metadata

    def __enter__(self):
        self.binding.validate_sources()
        self.directory.mkdir()
        self.thread.start()
        return self


def configure(run, binding, gateway, engine, browser_port, url, runtime, task):
    state = run/"agent-state"
    state.mkdir()
    work = run/"workspace"
    work.mkdir()
    port = gateway.server.server_port
    argv,env = cli._configure(ROOT,run,"vibe",binding.profile["model"],port,0,{"harnesses":{"vibe":{}}})
    cfg = Path(env["VIBE_HOME"])/"config.toml"
    cfg.write_text(cfg.read_text().replace("api_timeout = 300.0","api_timeout = 3600.0")
                   .replace("max_context_length = 16384",f'max_context_length = {binding.condition["limits"]["num_ctx"]}')
                   .replace("temperature = 0.0",f'temperature = {binding.profile["sampling"]["temperature"]}'))
    tools = state/"bin"
    tools.mkdir()
    helper = tools/"game-check"
    helper.write_text("#!"+argv[0]+" -I\n"+(TASK/"check.py").read_text())
    helper.chmod(0o700)
    env.update(PATH=f'{tools}:{Path(engine["node"]).parent}:'+env["PATH"], CHECK_URL=url,
               PYTHONPATH="", SHELL="/bin/bash", PWD=str(work))
    paths = ["/bin/bash","/bin/sh","/bin/ls","/bin/cat","/bin/mkdir","/bin/mv","/bin/cp","/bin/pwd",
             "/bin/date","/bin/rm","/bin/echo","/usr/bin/env","/usr/bin/grep","/usr/bin/sed","/usr/bin/head",
             "/usr/bin/tail","/usr/bin/wc","/usr/bin/find","/usr/bin/stat","/usr/bin/uname","/usr/bin/which",
             "/usr/bin/awk","/usr/bin/sort","/usr/bin/tr","/usr/bin/printf","/usr/bin/touch","/usr/bin/cut",
             "/usr/bin/uniq","/usr/bin/dirname","/usr/bin/basename","/usr/bin/file","/bin/chmod",
             engine["node"],runtime["python_binary"],str(helper)]
    allowed = sorted({str(Path(x).resolve()) for x in paths if Path(x).is_file()})
    invocation = dict(harness="vibe",runtime=runtime,gateway_port=port,allowed_processes=allowed)
    sb = build_profile(ROOT,run,invocation,{"readable_paths":["index.html"],"writable_paths":["index.html"]})
    sb += f'(allow file-read* file-write* (subpath {json.dumps(str(work))}))\n'
    sb += f'(allow network-outbound (remote ip "localhost:{browser_port}"))\n'
    sb += f'(allow file-read* (subpath {json.dumps(str(Path(engine["node"]).parents[1]))}))\n'
    if "(allow file-write* )" in sb or "(allow file-read* )" in sb:
        raise ValueError("Unrestricted sandbox rule")
    (run/"sandbox.sb").write_text(sb)
    return env, argv+[task+f"\nArbeitsordner für absolute Dateipfade: {work}\n"], invocation


def execute_cli(run, binding, gateway, plan, prompt, offline=False):
    with game.bridge(run,plan["browser"],gateway.deadline) as (port,url):
        env,argv,inv = configure(run,binding,gateway,plan["browser"],port,url,plan["runtime"],prompt)
        if offline:
            # Exercise the actual sandbox, helper, keyboard and renderer before any inference.
            check = """set -eu
test ! -r ../sandbox.sb
test ! -r ../../plan.json
test ! -r "$HOME/../../../../plan.json"
if echo 123 > ../forbidden 2>/dev/null; then exit 13; fi
echo '<!doctype html><button>Probe</button><script>window.onkeydown=()=>document.body.textContent="MATCHED"</script>' > index.html
node --check /dev/null || node -e "console.log(2+2)"
game-check '[{"key":"Space"}]'
"""
            result = subprocess.run(sandbox_command(run,inv,["/bin/bash","-c",check]),cwd=run/"workspace",
                                    env=env,capture_output=True,timeout=50)
            (run/"smoke.out").write_bytes(result.stdout)
            (run/"smoke.err").write_bytes(result.stderr)
            if result.returncode or b"MATCHED" not in result.stdout or (run/"forbidden").exists():
                raise RuntimeError("Sandbox or browser test failed")
        with (run/"out.jsonl").open("xb") as out,(run/"err.txt").open("xb") as err:
            proc=subprocess.Popen(sandbox_command(run,inv,argv),env=env,cwd=run/"workspace",
                                  stdin=subprocess.DEVNULL, stdout=out,stderr=err)
            return proc.wait()


class Synthetic:
    def __init__(self, path):
        self.path = path

    def stream_chat(self, payload):
        # Real tools, scripted messages and no model inference.
        index=sum(m["role"]=="tool" for m in payload["messages"])
        calls=[("read_file",dict(file_path=str(self.path/"index.html"))),
               ("write_file",dict(file_path=str(self.path/"probe.js"),content="console.log('TOOL_OK')")),
               ("bash",dict(command="node probe.js && game-check"))]
        msg = {"role":"assistant","content":"" if index<len(calls) else "PROBE_OK"}
        if index<len(calls):
            name,arguments=calls[index]
            msg["tool_calls"] = [{"function":{"name":name,"arguments":arguments}}]
        yield dict(model=payload["model"],message=msg,done=True,done_reason="stop",
                   prompt_eval_count=10,eval_count=5)


class FakeAdmission:
    def __init__(self, ctx):
        self.context_tokens=ctx

    def admit(self, payload):
        return payload, {"input_tokens":10}


def smoke(directory, plan, spec, metadata):
    run=directory/"preflight"
    run.mkdir()
    binding=binding_for(directory,spec)
    with Gateway(binding,directory=run/"wire",backend=Synthetic(run/"workspace"),metadata=metadata,
                 admission=FakeAdmission(binding.condition["limits"]["num_ctx"]),
                 deadline=time.monotonic()+120) as gateway:
        rc=execute_cli(run,binding,gateway,plan,"Read index.html using read_file. Then report PROBE_OK.",True)
    if rc or len(gateway.requests)!=4 or not all(q["status"]=="complete" for q in gateway.requests):
        raise ValueError("Vibe offline tool probe failed")
    second=read(run/"wire/request-0002.upstream.json")
    if not any(m["role"]=="tool" and "MATCHED" in m["content"] for m in second["messages"]):
        raise ValueError("Vibe did not read the probe")
    last=read(run/"wire/request-0004.upstream.json")["messages"][-1]
    if not (run/"workspace/probe.js").is_file() or "TOOL_OK" not in last["content"] or "Screenshot" not in last["content"]:
        raise ValueError("Vibe did not execute tools")
    return dict(vibe=True,browser=True,keyboard=True,read_file=True,write_file=True,bash=True,model_generations=0)

def prepare(directory):
    client=LocalClient(20)
    selection=ranking()
    entries=profiles(selection["cohort"])
    runtime=cli.runtime_identity(ROOT,"vibe",condition="v0.3")
    version=client.version()["version"]
    engine=game.runtime()
    directory.mkdir(mode=0o700,parents=True,exist_ok=False)
    prompt=(TASK/"briefing.md").read_text()+"\n"+(TASK/"environment.md").read_text()
    order=list(entries)
    secrets.SystemRandom().shuffle(order)
    playing=list(SLOTS)
    secrets.SystemRandom().shuffle(playing)
    plan=dict(schema="falling-blocks-v0.1",created=utc_now(),selection=selection,entries=entries,
              ollama=version,browser=engine,runtime=runtime,prompt=prompt,seconds=3600,
              order=order,anonymous=dict(zip(playing,order)),sources=sources())
    for i,(name,entry) in enumerate(entries.items()):
        c=entry["condition"]
        entry["registry"]=f"registry-{i}.json"
        schema="ripple-starting-profile-v1" if name.startswith("ripple") else "model-starting-profiles-v2"
        once(directory/entry["registry"],dict(schema_version=schema,profiles=[c["candidate"]]))
        binding=binding_for(directory,entry)
        metadata=deployment(client,entry,version)
        once(directory/f"metadata-{i}.json",metadata)
        tok=entry["tokenizer"]
        sys.path.insert(0,tok["runtime"])
        core.ArtifactTokenizer(Path(tok["path"]),tok["sha256"])
        sample={"model":name,"messages":[{"role":"user","content":"Test"}],"stream":True}
        native,_=binding.prepare(sample,api="openai")
        if native["options"]["num_ctx"] != (262144 if name.startswith("flint") else 131072):
            raise ValueError("Wrong context")
        if native.get("think")!=binding.profile.get("think"):
            raise ValueError("Wrong reasoning")
    once(directory/"plan.json",plan)
    proof=smoke(directory,plan,next(iter(entries.values())),read(directory/"metadata-0.json"))
    proof.update(plan_sha256=sha256_file(directory/"plan.json"),at=utc_now())
    once(directory/"ready.json",proof)
    return proof


def verified(directory):
    proof=read(directory/"ready.json")
    plan=read(directory/"plan.json")
    if sha256_file(directory/"plan.json")!=proof["plan_sha256"] or plan["sources"]!=sources():
        raise ValueError("Frozen experiment changed")
    if plan["seconds"]!=3600 or game.runtime()!=plan["browser"]:
        raise RuntimeError("Browser or time settings changed")
    return plan


def worker(directory, index):
    deadline=float(os.environ["LOCAL_LLM_WORKFLOW_DEADLINE_MONOTONIC"])
    plan=verified(directory)
    name=plan["order"][index]
    entry=plan["entries"][name]
    binding=binding_for(directory,entry)
    ctx=binding.condition["limits"]["num_ctx"]
    run=directory/f"attempt-{index+1}"
    if not (run/"start.json").exists() or (run/"wire").exists():
        raise ValueError("Attempt not reserved or consumed")
    backend=Backend(run,deadline,binding.profile,entry["tokenizer"],10000)
    metadata=deployment(backend,entry,plan["ollama"])
    if backend.list_running_models()["models"]:
        raise RuntimeError("Busy before load")
    backend._request_json("POST","/api/chat",{"model":name,"messages":[],"stream":False,
                          "keep_alive":"5m","options":{"num_ctx":ctx}})
    check_resident(backend,binding.profile,ctx)
    once(run/"residency.json",backend.list_running_models())
    admission=ContextAdmission(backend.render,backend.count,context_tokens=ctx)
    with Gateway(binding,directory=run/"wire",backend=backend,metadata=metadata,admission=admission,
                 deadline=deadline) as gateway:
        rc=execute_cli(run,binding,gateway,plan,plan["prompt"])
    once(run/"cli.json",dict(returncode=rc,requests=len(gateway.requests),at=utc_now(),
         all_complete=bool(gateway.requests) and all(x.get("status")=="complete" for x in gateway.requests)))
    if rc!=0:
        raise RuntimeError("Vibe failed")


def monitor_for(run, entry):
    client=LocalClient(6)
    profile=entry["condition"]["candidate"]
    allowed=dict(name=profile["model"],digest=profile["model_digest"],num_ctx=entry["condition"]["limits"]["num_ctx"])
    start=time.time()
    lost=None
    def monitor():
        nonlocal lost
        if time.time()-start>=3600:
            raise TimeoutError("Wall clock limit including sleep")
        try:
            gate(client,allowed)
            lost=None
        except (OSError,TimeoutError) as exc:
            if lost is None:
                lost=time.monotonic()
            with (run/"monitor.jsonl").open("a") as out:
                out.write(json.dumps(dict(at=utc_now(),reason=str(exc)))+"\n")
            if time.monotonic()-lost>60:
                raise
    return monitor


def finish_model(profile):
    client=LocalClient(45)
    models=client.list_running_models()["models"]
    for row in models:
        if row["name"]==profile["model"] and row["digest"]==profile["model_digest"]:
            client.unload_model(row["name"])
    for _ in range(25):
        if not client.list_running_models()["models"]:
            return
        time.sleep(1)
    raise RuntimeError("Unexpected Ollama residency after attempt")


def mark(directory, phase, **extra):
    record=dict(at=utc_now(),phase=phase,**extra)
    save(directory/"state.json",record)
    with (directory/"events.jsonl").open("a") as out:
        out.write(json.dumps(record)+"\n")
    print(json.dumps(record),flush=True)


def execute(directory):
    plan=verified(directory)
    client=LocalClient(15)
    if cli.runtime_identity(ROOT,"vibe",condition="v0.3")!=plan["runtime"]:
        raise RuntimeError("Vibe changed")
    for i,name in enumerate(plan["order"]):
        run=directory/f"attempt-{i+1}"
        if (run/"result.json").exists():
            if game.fingerprints(game.snapshot(run/"workspace"))!=read(run/"result.json")["files"]:
                raise RuntimeError("Finished workspace changed")
            continue
        if run.exists():
            raise RuntimeError("Interrupted attempt requires inspection")
        if (directory/"PAUSE").exists():
            mark(directory,"paused",reason="owner_requested_boundary",completed=i)
            return
        verified(directory)
        entry=plan["entries"][name]
        profile=entry["condition"]["candidate"]
        gate(client)
        deployment(client,entry,plan["ollama"])
        run.mkdir()
        once(run/"start.json",dict(at=utc_now(),index=i,model=name,plan_sha256=sha256_file(directory/"plan.json")))
        mark(directory,"active",position=i+1,completed=i)
        try:
            with core.tree_watchdog():
                watch=workflow_watchdog.run_bounded([sys.executable,"-B","-m",MODULE,"worker",directory.name,str(i)],
                         run/"watchdog",seconds=plan["seconds"],monitor=monitor_for(run,entry))
        finally:
            finish_model(profile)
        files=game.snapshot(run/"workspace") if (run/"workspace").is_dir() else {}
        cli_info=read(run/"cli.json") if (run/"cli.json").exists() else {}
        status=("limit" if watch["timed_out"] else "guard" if watch["monitor_error"] else
                "technical" if not watch["cleanup_finished"] or watch["returncode"] or not cli_info.get("all_complete")
                else "delivered" if "index.html" in files else "missing")
        result=dict(status=status,finished=utc_now(),seconds=watch["elapsed_seconds"],files=game.fingerprints(files),
                    browser_checks=len(list((run/"checks").glob("*.json"))),cli=cli_info,stop_reason=watch["monitor_error"])
        once(run/"result.json",result)
        mark(directory,"boundary",position=i+1,completed=i+1,status=status,seconds=round(result["seconds"],1))
        if status in {"guard","technical"}:
            mark(directory,"paused",reason=watch["monitor_error"] or "inspect technical result",completed=i+1)
            return
    mark(directory,"finished",completed=5)


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prepare","start","worker","status"))
    parser.add_argument("study")
    parser.add_argument("index",type=int,nargs="?")
    args=parser.parse_args()
    directory=core.ROOT/"results/agentic-studies/falling-blocks-v0.1"/args.study
    if not args.study.replace("-","").isalnum() or directory.resolve()!=directory:
        raise ValueError("Invalid study name")
    if args.action=="prepare":
        print(prepare(directory))
    elif args.action=="worker":
        worker(directory,args.index)
    elif args.action=="status":
        print(read(directory/"state.json") if (directory/"state.json").exists() else "Not started")
    else:
        with (directory/"run.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            awake=subprocess.Popen(["/usr/bin/caffeinate","-i","-w",str(os.getpid())])
            try:
                execute(directory)
            except Exception as exc:
                mark(directory,"paused",reason=f"{type(exc).__name__}: {exc}")
                raise
            finally:
                awake.terminate()
                awake.wait(timeout=5)


if __name__=="__main__":
    main()
