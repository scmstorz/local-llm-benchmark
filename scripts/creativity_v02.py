"""Sealed German creativity v0.2 follow-up. Read-only with respect to the three pilots."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import fcntl
import hashlib
from itertools import permutations
import json
import os
from pathlib import Path
import random
import re
import secrets
import subprocess
import threading
import time

from scripts import creativity_blind as blind, creativity_personal as personal
from scripts.creativity_audit import check, exact, replay, verify_packet, event_votes
from local_llm_benchmark.calibration_run import once, save, utc_now

judge = blind.judge
ROOT = judge.BASE.parent / "creativity-v0.2" / "study-01"
METHOD = judge.TASKS.parent / "v0.2" / "README.md"
read, digest = judge.read, judge.digest
FINDINGS = ("ok", "offen", "teil", "kern")
CHOICES = ("weiter", "neu", "offen")
CONTROLS = dict(c045="ok", c060="ok", c092="kern", c125="kern",
                c206="kern", c109="kern", c152="kern")
TECH = blind.BASE + """Prüfe fachliche Korrektheit und den nötigen Eingriff getrennt. Prüfe nur
den sichtbaren Auftrag und die unten genannten fachlichen Fragen. Rechne nach. Trenne eine
nachgewiesene Unstimmigkeit von einer echten Unklarheit. Keine Ansprüche an Originalität,
Geschmacksurteile oder erfundenen Zusatzpflichten. Prüfe, wie das Verfahren in einem konkreten
Fall funktioniert. Reine Sprach- und Formmängel gehen nur in repair ein, sofern der Sinn klar ist.
Felder: finding, repair, quote, why und change. Zitiere exakt eine kurze entscheidende Passage.
finding ist genau eines dieser Wörter, nach dem schwersten konkreten Befund:
'ok' = kein belegter sachlicher, logischer oder funktionaler Mangel.
'offen' = wichtige Stelle bleibt mehrdeutig oder zu unbestimmt, ohne nachweisbaren Fehler.
'teil' = klarer, begrenzter Fehler in einem Nebenaspekt. Der Kern funktioniert.
'kern' = eine tragende Aussage ist falsch, die zentrale Funktion scheitert, eine zwingende
inhaltliche Vorgabe fehlt oder die Schlussfolgerung folgt nicht. Ein korrigierbares falsches
Vorzeichen kann ein Kernfehler sein. Begründe präzise, möglichst mit Rechnung oder Gegenbeispiel.
repair ist eine ganze Zahl und beschreibt den kleinsten hinreichenden Eingriff in die Fassung:
0 unverändert einsetzbar, 1 nur Sprache oder Typografie, 2 lokal sachlich oder formal korrigieren
(z.B. eine Bedingung, Rechnung, klar begrenzte Ergänzung oder Kürzung), 3 mehrere abhängige
Teile neu aufbauen, 4 verwerfen, da keine tragfähige Grundlage erkennbar ist.
Bei finding ungleich 'ok' oder zu vielen Wörtern mindestens repair 2. Die Wortzahl ist vorgegeben.
change benennt knapp die nötige Änderung, bei 0 'keine'. Keine neue Antwort verfassen."""
QUESTIONS = {
    "regen": "Spiele identische und umgestellte Schirme durch. Bleibt die Markierung funktionsfähig? "
             "Prüfe Mengen, Material, eindeutige Rückgabe, Unversehrtheit und Selbstbedienung.",
    "buch": "Prüfe konkreten zusätzlichen Kaufanlass im Zielfenster, Personal, Zeit inklusive Messung, "
            "Sachkosten und vier Wochen. Trägt der Vergleich den behaupteten Schluss über Verlagerung? "
            "Ein plausibler Indikator genügt, wenn keine Gewissheit behauptet wird.",
    "these": "Prüfe Befundzahlen, Trennung von Befund und Vermutung, konkrete Szene, Ursache, Alternative "
             "und welche unterschiedlichen Befunde die vorgeschlagene Beobachtung erwarten lässt. "
             "Prüfe insbesondere, ob die Beobachtung beide Erklärungen gleichermaßen zulässt.",
    "simpson": "Prüfe alle vier Brüche, Summen, beide Rangfolgen, Anteile der Varianten an den Gruppen, "
               "Größe der Gruppen, Warnregel und unzulässige Kausalschlüsse. Trägt die Alltagsszene?",
    "labor": "Spiele Zuteilung, einmalige Dokumentation und Erprobung, Zeitmessung, Vorzeichen, "
             "Erfolgsvergleich und Fehlschläge durch. Berücksichtige gemeinsame Arbeit bei Rückfragen. "
             "Für das Zeitlimit ist eine nachvollziehbare Lesart zulässig. Keine geheime Pflicht zur "
             "Bezeichnung Personenminuten. Prüfe alternative Erklärung und Schlussregel.",
    "fund": "Prüfe Zeit, Ort, Personen, Gegenstand 18 und den einmaligen Satz mit zulässiger deutscher "
            "Dialoginterpunktion. Welche frühere Handlung ändert ihre Bedeutung? Tragen zwei verschiedene "
            "frühere Hinweise die Wendung? Prüfe Logik, Wissensstand, Ausschlüsse und Erzählvorgaben. "
            "Ein offenes Motiv ist nur bei entscheidender Logiklücke ein Mangel. Kein Humor verlangt.",
}
PROMPTS = {"choice": blind.PROMPTS["choice"], "technical": TECH}


def fresh(path):
    ids = [e["thread_id"] for e in map(json.loads, (path / "events.jsonl").read_text().splitlines())
           if e["type"] == "thread.started"]
    check(len(ids) == 1 and bool(ids[0]), "Missing context")
    return ids[0]


def prior():
    rows, tasks, _, evidence = replay(blind.ORIGINAL)
    bp, idx, bv = blind.execute(read(blind.ROOT / "plan.json")["sha"])
    hp, _, hv = personal.judge_rounds(read(personal.ROOT / "plan.json")["sha"])
    check(bp["prompts"]["choice"] == hp["prompt"] == PROMPTS["choice"], "Question drift")
    check(bp["cli"] == hp["cli"] == judge.CLI, "Judge drift")
    cases = read(blind.ORIGINAL / "plan.json")["cases"]
    check(read(blind.ORIGINAL / "plan.json")["reviewer"] == judge.CLI, "Original profile")
    old = defaultdict(list)
    threads = set()

    def include(where, number, codes, votes):
        folder = where / f"set-{number:02}"
        used = sorted(folder.glob("call-*"), key=lambda p: int(p.name[5:]))[-1]
        tid = fresh(used)
        check(tid not in threads, "Duplicate prior context")
        threads.add(tid)
        for pos, code in enumerate(codes):
            old[code].append(dict(source=where.name, packet=number, position=pos+1,
                                  vote=votes[f"A{pos}"]))

    for i, (job, votes) in enumerate(zip(bp["schedule"], bv, strict=True)):
        if job["arm"] == "choice":
            include(blind.ROOT, i, job["codes"], votes)
    for i, (codes, votes) in enumerate(zip(hp["waves"], hv, strict=True)):
        include(personal.ROOT, i, codes, votes)
    check(len(old) == 36 and all(len(v) == 3 for v in old.values()), "Reuse coverage")
    check(len(idx) == len(set(idx)) == 226 and tasks.keys() == QUESTIONS.keys(), "Coverage")
    check(set(old) <= set(idx), "Unrecognised answer")
    return rows, cases, idx, dict(old), threads, evidence["audit_sha256"]


def draw(index, rng, seen):
    """Leave at most one task out per packet. Spread each answer across both halves."""
    groups = defaultdict(list)
    for code, row in sorted(index.items()):
        groups[row["case"]].append(code)
    size = max(map(len, groups.values()))
    missing = 6 * size - len(index)
    check(len(groups) == 6 and 0 <= missing <= size, "Incomplete matrix")
    orders = {n: list(permutations(range(n))) for n in (5, 6)}
    for _ in range(300):
        gaps = rng.sample(range(size), missing)
        bags = [[] for _ in range(size)]
        for pool in groups.values():
            skip = {gaps.pop() for _ in range(size-len(pool))}
            rng.shuffle(pool)
            for i, code in zip((i for i in range(size) if i not in skip), pool, strict=True):
                bags[i].append(code)
        out = []
        for bag in bags:
            valid = []
            for code in bag:
                history = seen.get(code, [])
                valid.append({i for i in range(len(bag)) if i not in history and
                              (len(history) != 2 or len({p//3 for p in history+[i]}) == 2)})
            options = orders[len(bag)]
            rng.shuffle(options)
            for order in options:
                if all(i in valid[key] for i, key in enumerate(order)):
                    out.append([bag[key] for key in order])
                    break
            else:
                break
        if len(out) == size:
            return out
    raise ValueError("No balanced allocation")


def schedule(index, old, seed):
    rng = random.Random(seed)
    pending = {c: row for c, row in index.items() if c not in old}
    seen = defaultdict(list)
    jobs = []
    for wave in range(3):
        for codes in draw(pending, rng, seen):
            for i, code in enumerate(codes):
                seen[code].append(i)
            jobs.append(dict(arm="choice", wave=wave, codes=codes))
    check(set(seen) == set(pending) and all(len(set(v)) == len(v) == 3 and
          {p//3 for p in v} == {0, 1} for v in seen.values()), "Position balance")
    technical = draw(index, rng, {})
    check(Counter(c for group in technical for c in group) == Counter(index.keys()), "Technical coverage")
    jobs.extend(dict(arm="technical", wave=0, codes=codes) for codes in technical)
    for job in jobs:
        check(len({index[c]["case"] for c in job["codes"]}) == len(job["codes"]), "Task repeated")
    rng.shuffle(jobs)
    return jobs


def packet(cases, index, job):
    batch = blind.packet(cases, index, dict(arm="choice", codes=job["codes"]))
    if job["arm"] == "technical":
        for key, code in zip(batch, job["codes"], strict=True):
            batch[key].update(checks=QUESTIONS[index[code]["case"]], words=len(index[code]["answer"].split()))
    return batch


def validate(batch, arm, votes):
    if arm == "choice":
        return blind.validate(batch, arm, votes)
    check(arm == "technical" and isinstance(votes, dict) and set(votes) == set(batch), "Labels")
    for key, v in votes.items():
        check(isinstance(v, dict) and set(v) == {"finding","repair","quote","why","change"}, "Fields")
        check(v["finding"] in FINDINGS and type(v["repair"]) is int and v["repair"] in range(5), "Scale")
        check(all(isinstance(v[k], str) and v[k].strip() for k in ("why","quote","change")), "Evidence")
        check(v["quote"] in batch[key]["answer"], "Quote")
        cap = int(re.search(r"Höchstens (\d+) Wörter\.$", batch[key]["task"])[1])
        if v["finding"] != "ok" or batch[key]["words"] > cap:
            check(v["repair"] >= 2, "Repair")
    return votes


def cli_input(job, batch):
    prompt = PROMPTS[job["arm"]] + "\n\n" + json.dumps(batch, ensure_ascii=False)
    return dict(cli=judge.CLI, prompt=prompt, binding=digest([judge.CLI, prompt]))


def design(seed):
    rows, cases, index, old, tids, audit = prior()
    jobs = schedule(index, old, seed)
    batches = [packet(cases, index, j) for j in jobs]
    for j, b in zip(jobs, batches, strict=True):
        j["binding"] = cli_input(j,b)["binding"]
    files = [Path(__file__), METHOD, Path(blind.__file__), Path(personal.__file__),
             Path(judge.__file__), Path(__file__).with_name("creativity_audit.py")]
    plan = dict(seed=seed, original=audit, cli=judge.CLI, prompts=PROMPTS, questions=QUESTIONS,
                checks=CONTROLS, reused=digest(old), study="creativity-v0.2", jobs=jobs,
                files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    return plan, batches, rows, old, tids


def load(sha):
    saved = read(ROOT / "plan.json")
    result = design(saved["plan"]["seed"])
    check(sha == saved["sha"] == digest(saved["plan"]) == digest(result[0]), "Frozen plan")
    return result


def retry_reason(path, job, batch):
    exact(read(path / "input.json"), cli_input(job, batch), "Changed request")
    events = [json.loads(line) for line in (path / "events.jsonl").read_text().splitlines()]
    for e in events:
        if e["type"].startswith("item."):
            item = e["item"]
            if item["type"] == "error" and item["message"].startswith(
                    "Falling back from WebSockets to HTTPS transport."):
                continue
            check(item["type"] in ("reasoning","agent_message"), "Unexpected action")
    errors = [e.get("message", "") for e in events if e["type"] == "error"]
    if errors:
        prefixes = ("Reconnecting", "workspace routing discovery", "stream disconnected",
                    "request timed out", "Connection failed")
        check(all(m.startswith(prefixes) for m in errors), "Unknown judge transport error")
        return "network"
    if (path / "timeout.json").exists() and not any(e["type"] == "turn.completed" for e in events):
        return "timeout"
    try:
        replies = event_votes(path)
    except json.JSONDecodeError:
        return "format"
    try:
        validate(batch, job["arm"], replies)
    except ValueError as exc:
        return "quote" if str(exc) in ("Untraceable quote", "Evidence mismatch at Quote") else "format"
    raise ValueError(f"Unsealed valid response {path}")


def checked(folder, job, batch):
    votes, logs = verify_packet(folder, judge.CLI, PROMPTS[job["arm"]], batch)
    check(read(folder / "result.json")["binding"] == job["binding"], "Binding")
    validate(batch, job["arm"], votes)
    attempts = [retry_reason(p, job, batch) for p in logs[:-1]]
    return votes, fresh(logs[-1]), attempts


def set_path(i):
    return ROOT / f"set-{i:03d}"


def run_one(job, batch, i, stopped):
    folder = set_path(i)
    arm = job["arm"]
    while not (folder / "result.json").exists():
        if stopped.is_set() or (ROOT / "PAUSE").exists():
            return False
        rejected = [retry_reason(p, job, batch) for p in sorted(folder.glob("call-*"))]
        check(sum(x in ("format", "quote") for x in rejected) <= 3, f"Format limit {i}")
        check(sum(x in ("network","timeout") for x in rejected) <= 4, f"Network limit {i}")
        if rejected:
            print(utc_now(), i, "retry", rejected, flush=True)
            if rejected[-1] in ("network","timeout") and stopped.wait(min(10*len(rejected), 60)):
                return False
        try:
            judge.assess(folder, PROMPTS[arm], batch, lambda v: validate(batch, arm, v))
        except (ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            last = folder / f"call-{len(rejected)+1}"
            if not (last / "events.jsonl").exists() or (folder / "result.json").exists():
                raise
            if isinstance(exc, subprocess.TimeoutExpired):
                once(last / "timeout.json", dict(at=utc_now(), seconds=exc.timeout))
            why = retry_reason(last, job, batch)
            once(last / "rejected.json", dict(at=utc_now(), reason=why, kind=type(exc).__name__))
    checked(folder, job, batch)
    return True


def run_jobs(plan, batches):
    barrier = threading.Event()
    lock = threading.Lock()
    total = len(batches)
    complete = 0

    def worker(i):
        nonlocal complete
        if barrier.is_set():
            return
        try:
            if run_one(plan["jobs"][i], batches[i], i, barrier):
                with lock:
                    complete += 1
                    now = utc_now()
                    save(ROOT / "status.json", dict(at=now, state="running", complete=complete, total=total))
                    print(now, complete, "/", total, flush=True)
        except Exception as exc:
            barrier.set()
            once(ROOT / f"stop-{time.time_ns()}.json",
                 dict(at=utc_now(), packet=i, error=type(exc).__name__, detail=str(exc)[:280]))
            raise

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(worker, range(total)))
    if complete < total:
        save(ROOT / "status.json", dict(at=utc_now(), state="paused", complete=complete, total=total))
        print("Paused")
        return False
    return True


def evaluate(sha, start=False):
    plan, batches, rows, old, tids = load(sha)
    if start and not run_jobs(plan, batches):
        return None
    ratings = []
    attempts = {}
    for i, (job, batch) in enumerate(zip(plan["jobs"], batches, strict=True)):
        votes, tid, rejected = checked(set_path(i), job, batch)
        check(tid not in tids, "Reused context")
        tids.add(tid)
        ratings.append(votes)
        if rejected:
            attempts[str(i)] = rejected
    raw = dict(plan=sha, ratings=ratings, retries=attempts)
    sealed = dict(**raw, binding=digest(raw))
    result = ROOT / "frozen.json"
    if start and not result.exists():
        once(result, sealed)
    exact(read(result), sealed, "Frozen results")
    if start:
        save(ROOT / "status.json", dict(at=utc_now(), state="complete",
                                         complete=len(batches), total=len(batches)))
    print("verified new", len(ratings), "packets,", sum(map(len, ratings)), "ratings,",
          sum(map(len, attempts.values())), "retries")
    return plan, rows, old, ratings, attempts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare","run","verify"])
    parser.add_argument("sha", nargs="?")
    args = parser.parse_args()
    os.umask(0o077)
    if args.command == "prepare":
        plan, batches, _, _, _ = design(secrets.token_hex(24))
        sha = digest(plan)
        ROOT.mkdir(exist_ok=True, parents=True)
        once(ROOT / "plan.json", dict(at=utc_now(), sha=sha, plan=plan))
        print(sha, len(batches), sum(map(len,batches)))
    elif args.command == "run":
        with (ROOT / "lock").open("a") as guard:
            fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                evaluate(args.sha, True)
            except Exception:
                save(ROOT / "status.json", dict(at=utc_now(), state="stopped",
                     complete=len(list(ROOT.glob("set-*/result.json")))))
                raise
    else:
        evaluate(args.sha)


if __name__ == "__main__":
    main()
