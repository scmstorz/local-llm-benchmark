"""Private, prospective human comparison. HTML never receives the key or predictions."""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import random
import re
import secrets
import subprocess

from scripts import creativity_blind as blind
from scripts.creativity_audit import check, replay, verify_packet
from scripts.creativity_blind_resume import reason

judge = blind.judge
ROOT = judge.BASE / "human-01"
PROMPT = blind.PROMPTS["choice"]
RULES = """Sechs reguläre Originalantworten, je eine pro Aufgabe. Die frühere Leseprobe,
die 30 Fälle der Blindprüfung, in den Berichten benannte Beispiele und Antworten
mit möglichen Modellnamen sind ausgeschlossen. Zufällig ziehen, bis sechs
verschiedene Profile vertreten sind. Die Auswahl benutzt keine Noten.
Drei neue Kontexte für die freie Entscheidung mit unveränderter W-Frage und CLI.
Jede Antwort steht einmal im ersten, mittleren und letzten Drittel. Der Mensch
sieht eine gesondert gemischte Folge ohne Identitäten oder Prüferurteile.
Die erste gültige Antwort je Paket zählt. Bei nicht wörtlichem Zitat oder
technischem Abbruch gibt es höchstens drei Wiederholungen mit identischer Eingabe.
Vor der manuellen Bewertung werden alle drei Pakete festgeschrieben.
Vergleich nach Fall. Codex stimmt für weiter oder neu bei mindestens zwei
entsprechenden Urteilen, sonst offen. Bereits bekannte oder beiderseits bzw.
einseitig unentschiedene Fälle separat ausweisen. Bei klaren Urteilen die Zahl
der Übereinstimmungen und als Vergleich die Entscheidungen immer weiter und
immer neu zeigen. Bei geteilter und einstimmiger Wahl die Fälle benennen.
Sechs Fälle erlauben keine Modellrangliste oder Schätzung für die ganze Suite."""


def select(index, tasks, excluded, seed):
    rng = random.Random(seed)
    pools = [[code for code, row in sorted(index.items())
              if row["case"] == key and code not in excluded] for key in tasks]
    for _ in range(1000):
        chosen = [rng.choice(pool) for pool in pools]
        if len({index[c]["model"] for c in chosen}) == len(tasks):
            break
    else:
        raise ValueError("Not enough distinct profiles")
    rng.shuffle(chosen)
    base = chosen.copy()
    rng.shuffle(base)
    waves = []
    for i in range(3):
        pairs = [base[j:j+2] for j in (0, 2, 4)]
        for pair in pairs:
            rng.shuffle(pair)
        waves.append(sum(pairs[i:] + pairs[:i], []))
    return chosen, waves


def design(seed):
    rows, tasks, _, evidence = replay(blind.ORIGINAL)
    index = {x["id"]: x for x in rows if x["status"] == "ok"}
    cases = judge.read(blind.ORIGINAL / "plan.json")["cases"]
    audit = judge.read(blind.ORIGINAL / "review/audit.json")
    excluded = set(audit["sample"].values())
    excluded.update(x["id"] for x in judge.read(blind.ROOT / "ratings.json"))
    for directory in (blind.ROOT, judge.BASE / "audit-20261230"):
        for note in directory.glob("*.md"):
            excluded.update(re.findall(r"\bc\d{3}\b", note.read_text()))
    names = re.compile(r"\b(qwen\w*|nemotron\w*|gemma\w*|flint|ornith|mistral\w*|ministral|"
                       r"muse.gl[i]mmer|inkling|ripple|ollama|cascade|codex|gpt[- ]?\d+)\b", re.I)
    excluded.update(c for c, row in index.items() if names.search(row["answer"]))
    selected, waves = select(index, tasks, excluded, seed)
    check(len(set(selected)) == len(tasks) == 6, "sample")
    items = [dict(title=tasks[index[c]["case"]]["title"], **list(blind.packet(
        cases, index, dict(arm="choice", codes=[c])).values())[0]) for c in selected]
    batches = [blind.packet(cases, index, dict(arm="choice", codes=wave)) for wave in waves]
    plan = dict(version="human-01", seed=seed, original=evidence["audit_sha256"], rules=RULES,
                excluded=sorted(excluded), ids=selected, waves=waves, prompt=PROMPT, cli=judge.CLI,
                payload=judge.digest(items), packets=[judge.digest(b) for b in batches])
    return plan, items, batches


def load():
    saved = judge.read(ROOT / "plan.json")
    plan, items, batches = design(saved["plan"]["seed"])
    check(saved["sha"] == judge.digest(saved["plan"]) == judge.digest(plan), "sealed design")
    return saved, items, batches


def prepare():
    ROOT.mkdir(parents=True, exist_ok=True)
    plan, _, _ = design(secrets.token_hex(24))
    sha = judge.digest(plan)
    blind.once(ROOT / "plan.json", dict(at=blind.utc_now(), plan=plan, sha=sha))
    print(sha)


def validate_retry(folder, batch):
    logs = sorted(folder.glob("call-*"))
    check(len(logs) < 4, "attempt limit")
    for path in logs:
        entry = judge.read(path / "input.json")
        prompt = PROMPT + "\n\n" + json.dumps(batch, ensure_ascii=False)
        check(entry == dict(cli=judge.CLI, prompt=prompt, binding=judge.digest([judge.CLI, prompt])),
              "attempt did not match frozen input")
        try:
            reason(path, "choice", batch)
        except ValueError as exc:
            if str(exc) != "Untraceable quote":
                raise
            from scripts.creativity_audit import event_votes
            old = event_votes(path)
            blind.validate(batch, "choice", {k: dict(v, quote=batch[k]["answer"]) for k,v in old.items()})
    return len(logs)


def judge_rounds(sha, start=False):
    saved, items, batches = load()
    check(saved["sha"] == sha, "plan hash")
    votes, threads, calls = [], set(), 0
    for i, batch in enumerate(batches):
        folder = ROOT / f"set-{i:02}"
        while start and not (folder / "result.json").exists():
            number = validate_retry(folder, batch)
            print(f"Packet {i+1}/3, attempt {number+1}", flush=True)
            try:
                judge.assess(folder, PROMPT, batch, lambda v: blind.validate(batch, "choice", v))
            except (subprocess.TimeoutExpired, RuntimeError, ValueError):
                if not list(folder.glob("call-*")):
                    raise
                validate_retry(folder, batch)
        result, paths = verify_packet(folder, judge.CLI, PROMPT, batch)
        blind.validate(batch, "choice", result)
        ids = [e["thread_id"] for e in map(json.loads, (paths[-1] / "events.jsonl").read_text().splitlines())
               if e["type"] == "thread.started"]
        check(len(ids) == 1 and ids[0] not in threads, "judge context")
        threads.update(ids)
        calls += len(paths)
        votes.append(result)
    binding = judge.digest([sha, votes])
    frozen = ROOT / "frozen.json"
    if start and not frozen.exists():
        blind.once(frozen, dict(at=blind.utc_now(), sha=sha, binding=binding, votes=votes))
    record = judge.read(frozen)
    check((record["binding"], record["sha"], record["votes"]) == (binding, sha, votes), "sealed votes")
    print("verified", len(threads), "contexts", sum(map(len, votes)), "votes", calls, "calls")
    return saved["plan"], items, votes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "rate", "verify"])
    parser.add_argument("sha", nargs="?")
    args = parser.parse_args()
    os.umask(0o077)
    if args.command == "prepare":
        prepare()
    elif args.command == "rate":
        with (ROOT / "lock").open("a") as guard:
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
            judge_rounds(args.sha, True)
    else:
        judge_rounds(args.sha)


if __name__ == "__main__":
    main()
