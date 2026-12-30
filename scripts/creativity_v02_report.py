"""Join the frozen results of Creativity v0.2 and emit private reports. Offline only."""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
import io
import json
import os

from scripts import creativity_v02 as study

ROOT = study.ROOT
TASK = dict(regen="Regenschirme", buch="Buchhandlung", these="Blogthese",
            simpson="Simpson-Paradoxon", labor="Experiment", fund="Fundbüro")
NAMES = {
    "flint-1.1:40b-a2b-nvfp4":"Flint 1.1",
    "gemma4:31b-mlx":"Gemma 4",
    "hf.co/mistralai/Ministral-3-14B-Reasoning-2512-GGUF:Q8_0":"Ministral 3 Reasoning",
    "inkling-2-mini:26b-a5b-nvfp4":"Inkling 2 Mini",
    "mistral-small3.2:24b-instruct-2506-q8_0":"Mistral Small 3.2",
    "muse-glimmer-1.5:latest":"Muse Glimmer 1.5",
    "nemotron-3.5-bolt:74b-a9b":"Nemotron 3.5 Bolt",
    "nemotron-3.5-lightning:30b-mlx":"Nemotron 3.5 Lightning",
    "ornith-1.5:35b":"Ornith 1.5",
    "qwen3.8:27b-mlx":"Qwen 3.8",
    "qwen4:35b-a3b-dflash2-nvfp4":"Qwen 4",
    "ripple-preview:65b":"Ripple",
    "robit/nemotron-labs-cascade-3-30b-a3b:q8_0":"Nemotron Cascade 3"
}


def majority(ballots):
    if len(ballots) != 3 or any(v not in study.CHOICES for v in ballots):
        raise ValueError("Three independent choice votes required")
    tally = Counter(ballots)
    return next((k for k in ("weiter","neu") if tally[k] >= 2), "offen")


def join(plan, rows, prior, ratings):
    choices = {code:list(votes) for code, votes in prior.items()}
    tech = {}
    for packet, (job, votes) in enumerate(zip(plan["jobs"], ratings, strict=True)):
        for pos, code in enumerate(job["codes"]):
            result = dict(source="v0.2", packet=packet, position=pos+1,
                          wave=job["wave"], vote=votes[f"A{pos}"])
            if job["arm"] == "technical":
                study.check(code not in tech, "Duplicate technical review")
                tech[code] = result
            else:
                study.check(code not in prior, "Repeated prior choice")
                choices.setdefault(code, []).append(result)
    ids = {x["id"] for x in rows if x["status"] == "ok"}
    study.check(set(tech) == set(choices) == ids, "Complete cases")
    out = []
    for x in rows:
        rec = {k:x[k] for k in ("id","case","seed","model","status","seconds")}
        out.append(rec)
        if x["status"] != "ok":
            continue
        code = x["id"]
        ballots = sorted(choices[code], key=lambda z:z.get("wave",0))
        votes = [v["vote"]["choice"] for v in ballots]
        prof = tech[code]["vote"]
        n = x["novelty"]["score"]
        for v in [*ballots,tech[code]]:
            study.check(v["vote"]["quote"] in x["answer"], "Quote lost in join")
        rec.update(choice=majority(votes), unanimous=len(set(votes)) == 1,
                   source=ballots[0]["source"], ballots=ballots, novelty=n,
                   originality=x["novelty"], family=x["family"], technical=tech[code],
                   finding=prof["finding"], repair=prof["repair"], words=len(x["answer"].split()),
                   previous_q=x["quality"]["score"], previous_joint=x["both"])
    return out


def describe(rows):
    ok = [x for x in rows if x["status"] == "ok"]
    kept = [x for x in ok if x["choice"] == "weiter"]
    def counts(group, key, categories):
        c = Counter(x[key] for x in group)
        return {str(k):c[k] for k in categories}

    return dict(planned=len(rows), evaluated=len(ok), failures=dict(Counter(
                    x["status"] for x in rows if x["status"] != "ok")),
                decisions=counts(ok,"choice",study.CHOICES),
                unanimous=sum(x["unanimous"] for x in ok),
                votes=dict(Counter(v["vote"]["choice"] for x in ok for v in x["ballots"])),
                novelty=counts(ok,"novelty",range(4)), original=sum(x["novelty"] >= 2 for x in ok),
                findings=counts(ok,"finding",study.FINDINGS), repair=counts(ok,"repair",range(5)),
                minor=sum(x["repair"] <= 1 for x in ok), local=sum(x["repair"] <= 2 for x in ok),
                kept_findings=counts(kept,"finding",study.FINDINGS),
                kept_repair=counts(kept,"repair",range(5)),
                kept_original=sum(x["novelty"] >= 2 for x in kept),
                kept_minor=sum(x["repair"] <= 1 for x in kept),
                prior_joint=sum(x["previous_joint"] for x in ok),
                kept_prior_joint=sum(x["previous_joint"] for x in kept),
                kept_core_ids=[x["id"] for x in kept if x["finding"] == "kern"])


def summary(rows):
    ok = [x for x in rows if x["status"] == "ok"]
    groups = {}
    for key in ("case","model","source","choice","repair","finding","novelty"):
        members = defaultdict(list)
        for x in rows if key in ("model","case") else ok:
            members[x[key]].append(x)
        groups[key] = {str(k):describe(v) for k,v in sorted(members.items())}
    controls = {x["id"]:dict(expected=study.CONTROLS[x["id"]],observed=x["finding"])
                for x in ok if x["id"] in study.CONTROLS}
    full = describe(rows)
    study.check(len(ok) == 226 and len(rows) == 234 and sum(full["votes"].values()) == 678,
                "Evidence count")
    study.check(full["original"] == 17 and full["prior_joint"] == 4, "Pilot changed")
    study.check(set(controls) == set(study.CONTROLS), "Missing control")
    study.check(len(groups["model"]) == 13 and all(d["planned"] == 18 for d in groups["model"].values()),
                "Model coverage")
    return dict(full=full, groups=groups, controls=controls)


def overview(rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter=";", lineterminator="\n")
    writer.writerow(["ID","Auftrag","Profil","Seed","Status","W","Stimmen 1–3","Einstimmig",
                     "N","K","R","Fachliche Begründung","Eingriff","Herkunft W"])
    for x in rows:
        line = [x["id"], TASK[x["case"]], x["model"],x["seed"],x["status"]]
        if x["status"] == "ok":
            notes = x["technical"]["vote"]
            line.extend([x["choice"],"/".join(v["vote"]["choice"] for v in x["ballots"]),
                         "ja" if x["unanimous"] else "nein", x["novelty"],x["finding"],
                         x["repair"],notes["why"],notes["change"],x["source"]])
        else:
            line.extend([""]*9)
        writer.writerow(["'"+s if isinstance(s,str) and s.lstrip().startswith(("=","+","-","@"))
                         else s for s in line])
    return output.getvalue()


def keep(path, contents):
    if path.exists():
        study.check(path.read_text(encoding="utf-8") == contents, path)
    else:
        with path.open("x", encoding="utf-8") as file:
            file.write(contents)


def as_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2)+"\n"


def compare_repair(entries):
    """Descriptive check against the pre-existing R <= 2 rule, W as reference only."""
    counts = Counter((x["repair"] <= 2, x["choice"] == "weiter") for x in entries
                     if x["choice"] in ("weiter","neu"))
    tp, fp, tn, fn = (counts[True,True], counts[True,False],
                      counts[False,False], counts[False,True])
    return dict(n=tp+fp+tn+fn, tp=tp, fp=fp, tn=tn, fn=fn, correct=tp+tn,
                always_keep=tp+fn, always_new=tn+fp)


def extra_checks(rows):
    evaluated = [x for x in rows if x["status"] == "ok"]
    new = [x for x in evaluated if x["source"] == "v0.2"]
    core_kept = [x for x in evaluated if x["choice"] == "weiter" and x["finding"] == "kern"]
    return dict(all_repair=compare_repair(evaluated), new_repair=compare_repair(new),
                new_by_task={k:compare_repair([x for x in new if x["case"] == k]) for k in TASK},
                kept_core_unanimous=sum(x["unanimous"] for x in core_kept),
                kept_core_repair=dict(Counter(x["repair"] for x in core_kept)),
                task_profiles={
                    k:{m:describe([x for x in rows if x["case"]==k and x["model"]==m])
                       for m in sorted({x["model"] for x in rows})}
                    for k in TASK})


def tables(stats):
    f = stats["full"]
    g = stats["groups"]
    out = ["# Kreativität v0.2 · Zähltabellen", "",
           "Einheit ist die fertige Antwort. Alle Spalten außer den geplanten und fertigen Versuchen "
           "sind Anzahlen unter den fertigen Antworten. Bei „davon Kern“ ist die Bezugsgruppe die "
           "Wahl zum Weiterarbeiten. Die Fachprüfung benennt den wichtigsten Befund pro Text. "
           "Kein Befund bedeutet, dass der Prüfer keinen fachlichen Mangel festgestellt hat. "
           "Es ist keine Freigabe.", "",
           "N ab 2 steht für eine eigenständige Idee. R0–1 erfordert höchstens sprachliche Änderungen. "
           "R2 steht für eine lokale sachliche oder formale Korrektur. R3–4 bedeutet Neuaufbau oder "
           "Verwerfen. Die drei freien W-Urteile wurden per Mehrheit ausgewertet.", ""]
    def group(title, records):
        out.extend([f"## {title}", "",
            "| Gruppe | Fertig / geplant | Weiter | Neu | Offen | Einstimmig | N ab 2 | K ohne Befund | K unklar | Teilfehler | Kernfehler | R0–1 | R2 | R3–4 | Weiter, davon Kern |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for name, d in [*records,("Gesamt",f)]:
            parts = [name, f"{d['evaluated']}/{d['planned']}", *d["decisions"].values(),
                     d["unanimous"],d["original"],*d["findings"].values(),d["minor"],
                     d["repair"]["2"],d["repair"]["3"]+d["repair"]["4"],d["kept_findings"]["kern"]]
            out.append("| " + " | ".join(map(str,parts)) + " |")
        out.append("")
    group("Je Auftrag",[(v,g["case"][k]) for k,v in TASK.items()])
    group("Je Profil, alphabetisch",[(NAMES.get(k,k),v) for k,v in g["model"].items()])
    out += ["## Entscheidung und Fachprüfung", "",
            "| W | Anzahl | Ohne Befund | Unklar | Teilfehler | Kernfehler | R0 | R1 | R2 | R3 | R4 | N0 | N1 | N2 | N3 |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name,d in [*g["choice"].items(),("Gesamt",f)]:
        out.append("| "+" | ".join(map(str,[name,d["evaluated"],*d["findings"].values(),
                                              *d["repair"].values(),*d["novelty"].values()]))+" |")
    out += ["","## Herkunft der freien Entscheidungen", "",
            "| Quelle | Antworten | W einstimmig | Weiter | Neu | Offen |","|---|---:|---:|---:|---:|---:|"]
    for k,d in g["source"].items():
        out.append("| "+" | ".join(map(str,[k,d["evaluated"],d["unanimous"],*d["decisions"].values()]))+" |")
    out += ["","Bei human-01 zählen ausschließlich die vorab festgehaltenen Codex-Urteile. "
            "Unterschiedliche Auswahlverfahren erschweren den Vergleich der drei Gruppen.", "",
            "[Einzelergebnisse](Einzelfaelle.csv) · [Vollständige Urteile](ratings.json) · "
            "[Zahlen](summary.json) · [Verfahren](../../../../tasks/creativity/v0.2/README.md)", ""]
    return "\n".join(out)


def main():
    os.umask(0o077)
    sha = study.read(ROOT / "plan.json")["sha"]
    plan, rows, prior, votes, attempts = study.evaluate(sha)
    entries = join(plan, rows, prior, votes)
    data = dict(plan=sha, retries=dict(Counter(v for seq in attempts.values() for v in seq)),
                **summary(entries))
    keep(ROOT/"ratings.json", as_json(dict(plan=sha,rows=entries)))
    keep(ROOT/"summary.json", as_json(data))
    keep(ROOT/"Einzelfaelle.csv", overview(entries))
    keep(ROOT/"Tabellen.md", tables(data))
    keep(ROOT/"Zusatzanalyse.json", as_json(extra_checks(entries)))
    print(data["full"]["decisions"],data["full"]["findings"],data["full"]["repair"])


if __name__ == "__main__":
    main()
