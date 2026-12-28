"""Private local playtest. Five unrelated browser origins and a blind scoring sheet."""
from __future__ import annotations

import argparse
import base64
from contextlib import ExitStack, contextmanager
import fcntl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
from urllib.parse import unquote, urlsplit

from . import game_browser as game
from .calibration_run import once, save
from .falling_blocks import BASE, SLOTS, read
from .runner import sha256_file, utc_now

TASK = game.TASK
CRITERIA = read(TASK/"criteria.json")
KEYS = {q["key"] for q in CRITERIA}


def empty():
    return dict(votes={k:dict(scores={},note="",again=None,unplayable=False) for k in SLOTS},
                favorite="",overall="")


def validate(data, compared=()):
    if not isinstance(data,dict) or set(data)!={"votes","favorite","overall"} or (
        not isinstance(data["votes"],dict) or set(data["votes"])!=set(SLOTS)
        or data["favorite"] not in ("","tie","none",*SLOTS)
        or not isinstance(data["overall"],str) or len(data["overall"])>4000):
        raise ValueError("Invalid sheet")
    for key,vote in data["votes"].items():
        if not isinstance(vote,dict):
            raise ValueError("Invalid rating")
        allowed={"scores","note","again","unplayable"}
        if key in compared and "addressed" in vote:
            allowed.add("addressed")
            if vote["addressed"] not in ("yes","part","no","unclear"):
                raise ValueError("Invalid feedback response")
        if set(vote)!=allowed or (
            not isinstance(vote["scores"],dict) or not set(vote["scores"])<=KEYS
            or any(type(n) is not int or n not in range(4) for n in vote["scores"].values())
            or not isinstance(vote["note"],str) or len(vote["note"])>4000
            or vote["again"] not in (None,"yes","maybe","no") or type(vote["unplayable"]) is not bool):
            raise ValueError("Invalid rating")
    return data


def complete(data, missing=(), compared=()):
    validate(data,compared)
    if data["favorite"] in missing:
        return False
    if data["favorite"] and data["favorite"] in SLOTS and data["votes"][data["favorite"]]["unplayable"]:
        return False
    return bool(data["favorite"]) and all(k in missing or v["unplayable"] or
        (set(v["scores"])==KEYS and v["again"] is not None) for k,v in data["votes"].items())


def load_games(folder):
    plan=read(folder/"plan.json")
    if sha256_file(folder/"plan.json")!=read(folder/"ready.json")["plan_sha256"]:
        raise ValueError("Plan changed")
    if read(folder/"state.json")["phase"]!="finished":
        raise RuntimeError("Wait until all attempts finish")
    games={}
    for slot in SLOTS:
        name=plan["anonymous"][slot]
        run=folder/f"attempt-{1+plan['order'].index(name)}"
        result=read(run/"result.json")
        files=game.snapshot(run/"workspace") if (run/"workspace").is_dir() else {}
        if result["files"]!=game.fingerprints(files):
            raise RuntimeError("Original game changed")
        games[slot]=dict(name=name,run=run,files=files,result=result)
        if plan.get("schema")=="game-feedback-v0.1":
            job=plan["jobs"][name]
            initial=game.snapshot(folder/"initial"/slot)
            if job["slot"]!=slot or game.fingerprints(initial)!=job["initial"]:
                raise ValueError("First version changed")
            games[slot].update(initial=initial,feedback=job["feedback"])
    return games


def publish(folder):
    games=load_games(folder)
    review=folder/"review"
    review.mkdir(mode=0o700,exist_ok=True)
    engine=game.runtime()
    for slot,game_data in games.items():
        dest=review/slot
        dest.mkdir(exist_ok=True)
        for width,height in [(1360,860),(1152,720)]:
            out=dest/f"load-{width}.json"
            if out.exists():
                continue
            result=game.check(game_data["files"],[{"viewport":[width,height]},{"wait":480}],engine)
            if "png" in result:
                image=base64.b64decode(result.pop("png"))
                (dest/f"{width}.png").write_bytes(image)
            once(out, result)
        print(slot, "loaded" if (dest/"1360.png").exists() else "unavailable",flush=True)
    executable=folder/"Spieltest.command"
    import shlex
    command=shlex.join([sys.executable,"-B","-m","local_llm_benchmark.game_review","open",folder.name])
    text="#!/bin/sh\nset -e\ncd "+shlex.quote(str(game.ROOT))+"\nexec "+command+"\n"
    if not executable.exists():
        with executable.open("x") as f:
            f.write(text)
    executable.chmod(0o700)
    print(executable)


class Route(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def valid_host(self):
        return self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"

    def respond(self,raw,mime,*,policy=None):
        self.send_response(200)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cross-Origin-Opener-Policy","same-origin")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.send_header("X-Frame-Options","DENY")
        if policy:
            self.send_header("Content-Security-Policy",policy)
        self.end_headers()
        if self.command!="HEAD":
            self.wfile.write(raw)

    def json(self,data):
        self.respond(json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8")

    def do_HEAD(self):
        self.do_GET()


def game_handler(files):
    class Assets(Route):
        def do_GET(self):
            if not self.valid_host():
                return self.send_error(403)
            name=unquote(urlsplit(self.path).path[1:]) or "index.html"
            if name not in files:
                if name=="index.html":
                    return self.respond(b"Keine index.html abgegeben.","text/plain")
                return self.send_error(404)
            return self.respond(files[name],game.mime(name),policy=game.CSP)
    return Assets


def start(stack,handler,port=0):
    server=stack.enter_context(ThreadingHTTPServer(("127.0.0.1",port),handler))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    stack.callback(server.shutdown)
    return f"http://127.0.0.1:{server.server_port}"


@contextmanager
def serve(review,games,port=0):
    with ExitStack() as stack:
        missing=[k for k,g in games.items() if "index.html" not in g["files"]]
        urls={k:start(stack,game_handler(g["files"]))+"/" for k,g in games.items() if k not in missing}
        followup=all("initial" in g for g in games.values())
        before={k:start(stack,game_handler(g["initial"]))+"/" for k,g in games.items()
                if "index.html" in g.get("initial",{})}
        compared={k:games[k]["feedback"] for k in before if k in urls}
        token=secrets.token_urlsafe(24)
        lock=threading.Lock()
        draft=review/"Urteile.json"
        final=review/"Blindurteile.json"
        initial=read(final) if final.exists() else read(draft) if draft.exists() else dict(revision=0,sheet=empty())
        data=dict(revision=initial["revision"],sheet=validate(initial["sheet"],compared))
        identity={k:dict(model=g["name"],status=g["result"]["status"],
                         seconds=round(g["result"]["seconds"]),checks=g["result"]["browser_checks"])
                  for k,g in games.items()}
        if followup:
            for k,g in games.items():
                identity[k].update(mode=g["result"]["mode"],changed=g["result"]["changed"])

        class Sheet(Route):
            def do_GET(self):
                path=urlsplit(self.path).path
                landing=(path=="/" and self.headers.get("Sec-Fetch-Mode")=="navigate"
                         and self.headers.get("Sec-Fetch-Dest")=="document")
                if not self.valid_host() or (self.headers.get("Sec-Fetch-Site")=="cross-site" and not landing):
                    return self.send_error(403)
                if path=="/":
                    return self.respond((TASK/"playtest.html").read_bytes(),"text/html; charset=utf-8",
                        policy="default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
                if path=="/state":
                    with lock:
                        return self.json(dict(**data,urls=urls,missing=missing,token=token,criteria=CRITERIA,
                            followup=followup,before=before,previous=compared,
                            prompt=(TASK/"briefing.md").read_text().strip(),
                            revealed=identity if final.exists() else None))
                if path in {"/"+k+".png" for k in SLOTS}:
                    file=review/path[1]/"1360.png"
                    if file.exists():
                        return self.respond(file.read_bytes(),"image/png")
                if path=="/favicon.ico":
                    return self.respond(b"","image/x-icon")
                self.send_error(404)

            def do_POST(self):
                if (not self.valid_host() or self.headers.get("Origin")!=origin
                        or self.headers.get("X-Review")!=token or self.path not in ("/save","/reveal")):
                    return self.send_error(403)
                try:
                    n=int(self.headers.get("Content-Length","0"))
                    if not 0<n<180000:
                        raise ValueError("Size")
                    self.connection.settimeout(4)
                    body=json.loads(self.rfile.read(n))
                    sheet=validate(body["sheet"],compared)
                    if sheet["favorite"] in missing or any(sheet["votes"][k]!=empty()["votes"][k] for k in missing):
                        raise ValueError("No vote for an absent game")
                    with lock:
                        if final.exists() or body["revision"]!=data["revision"]:
                            return self.send_error(409)
                        reveal=self.path=="/reveal"
                        if reveal and not complete(sheet,missing,compared):
                            return self.send_error(422)
                        record=dict(sheet=sheet,missing=missing,revision=data["revision"]+1,at=utc_now())
                        save(draft,record)
                        if reveal:
                            once(final,record)
                            once(review/"Aufloesung.json",dict(**record,models=identity))
                        data.update(sheet=sheet,revision=record["revision"])
                        self.json(dict(revision=data["revision"],revealed=identity if reveal else None))
                except (ValueError,TypeError,KeyError):
                    self.send_error(400)
        origin=start(stack,Sheet,port)
        yield origin+"/"


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("publish","serve","open"))
    parser.add_argument("study")
    args=parser.parse_args()
    folder=BASE/args.study
    if not args.study.replace("-","").isalnum() or folder.resolve()!=folder:
        raise ValueError("Study name only")
    if args.action=="publish":
        return publish(folder)
    review=folder/"review"
    with (review/"server.lock").open("a") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_NB|fcntl.LOCK_EX)
        except BlockingIOError:
            address=read(review/"server.json")["url"]
            if args.action=="open":
                subprocess.run(["/usr/bin/open",address],check=True)
            print(address,flush=True)
            return
        with serve(review,load_games(folder)) as address:
            save(review/"server.json",dict(url=address,at=utc_now(),pid=os.getpid()))
            print("Spieltest unter "+address+" · Zum Beenden Ctrl+C drücken.",flush=True)
            if args.action=="open":
                subprocess.run(["/usr/bin/open",address],check=True)
            try:
                while True:
                    time.sleep(10)
            except KeyboardInterrupt:
                pass


if __name__=="__main__":
    main()
