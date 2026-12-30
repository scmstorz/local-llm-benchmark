"""Verify the frozen blind follow-up, then join and analyse it without calling a judge."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
import json
import os
from pathlib import Path
from statistics import median

from scripts import creativity_blind as study

LABELS = {
    "original": "Bisherige Regel Q und N",
    "proposal": "Idee bewahren und höchstens lokal korrigieren",
    "repeat": "Q und N erneut beurteilt",
    "quality": "Bisheriges Q allein",
    "idea": "Idee bewahren",
    "delivery": "Direkt brauchbar",
    "repair": "Höchstens lokal korrigieren",
    "always": "Immer weiterarbeiten",
}
TASKS = dict(regen="Schirme", buch="Buchhandlung", these="Blogthese",
             simpson="Erklärung", labor="Experiment", fund="Geschichte")


def metrics(entries, rule):
    table = Counter((x["rules"][rule], x["choose"]) for x in entries if x["choose"] is not None)
    tp, fp, tn, fn = (table[True, True], table[True, False],
                      table[False, False], table[False, True])
    return dict(correct=tp + tn, n=tp + fp + tn + fn, tp=tp, fp=fp, tn=tn, fn=fn,
                sensitivity=tp / (tp + fn) if tp + fn else None,
                specificity=tn / (tn + fp) if tn + fp else None)


def paired(entries, left, right):
    results = {k: [] for k in ("both", "left", "right", "neither", "open")}
    for x in entries:
        target = x["choose"]
        a = x["rules"][left] == target
        b = x["rules"][right] == target
        category = ("open" if target is None else "both" if a and b else
                    "left" if a else "right" if b else "neither")
        results[category].append(x["id"])
    return results


def stability(ratings):
    # Each row contains an equal number of ratings of the same text.
    pairs = [a == b for values in ratings for a, b in combinations(values, 2)]
    return dict(unanimous=sum(len(set(s)) == 1 for s in ratings), total=len(ratings),
                pairs=sum(pairs), possible_pairs=len(pairs))


def position(ratings, locations):
    # Same weight per answer, comparing its within-packet halves.
    early = late = 0
    more = less = 0
    for votes, indices in zip(ratings, locations, strict=True):
        first = [vote for vote, i in zip(votes, indices, strict=True) if i < 3]
        last = [vote for vote, i in zip(votes, indices, strict=True) if i >= 3]
        a, b = sum(first) / len(first), sum(last) / len(last)
        early += a
        late += b
        more += b > a
        less += b < a
    return dict(first=early / len(ratings), second=late / len(ratings),
                more_late=more, more_early=less)


def single(code, row, by_arm):
    if set(by_arm) != set(study.REPEATS):
        raise ValueError("Missing axis for " + code)
    numbers, slots = {}, {}
    for arm, n in study.REPEATS.items():
        ordered = sorted(by_arm[arm], key=lambda v: v["wave"])
        if [v["wave"] for v in ordered] != list(range(n)):
            raise ValueError("Wrong number of evaluations")
        slots[arm] = [v["slot"] for v in ordered]
        if n == 3 and (len(set(slots[arm])) != n or len({i // 3 for i in slots[arm]}) != 2):
            raise ValueError("Unbalanced order")
        by_arm[arm] = ordered
        field = "choice" if arm == "choice" else "score"
        numbers[arm] = [v["vote"][field] for v in ordered]
        if arm == "delivery":
            numbers["repair"] = [v["vote"]["repair"] for v in ordered]
            slots["repair"] = slots[arm]
    i, e, r = (median(numbers[k]) for k in ("idea", "delivery", "repair"))
    w = numbers["choice"]
    choose = True if w.count("weiter") >= 2 else False if w.count("neu") >= 2 else None
    old = {key: row[key]["score"] for key in ("quality", "novelty")}
    repeat = {k: numbers[k][0] for k in old}
    rules = dict(original=min(old.values()) >= 2, proposal=i >= 2 and r <= 2,
                 repeat=min(repeat.values()) >= 2, quality=old["quality"] >= 2,
                 idea=i >= 2, delivery=e >= 2, repair=r <= 2, always=True)
    if rules["original"] != row["both"] or rules["delivery"] != (r <= 1):
        raise ValueError("Inconsistent decisions")
    return dict(id=code, case=row["case"], model=row["model"], seed=row["seed"],
                original=old, repeat=repeat, idea=i, delivery=e, repair=r, choose=choose,
                rules=rules, values=numbers, slots=slots, assessments=by_arm)


def analyse(entries):
    measures = {}
    for key in ("idea", "delivery", "repair", "choice"):
        raw = [x["values"][key] for x in entries]
        def positive(v):
            if key == "repair":
                return v <= 2
            if key == "choice":
                return v == "weiter"
            return v >= 2
        flags = [[positive(v) for v in values] for values in raw]
        measures[key] = dict(exact=stability(raw), threshold=stability(flags),
                             positions=position(flags, [x["slots"][key] for x in entries]))
    for key in ("quality", "novelty"):
        raw = [(x["original"][key], x["repeat"][key]) for x in entries]
        measures[key] = dict(exact=stability(raw),
                             threshold=stability([[q >= 2 for q in values] for values in raw]),
                             switches=[x["id"] for x, (a, b) in zip(entries, raw)
                                       if (a >= 2) != (b >= 2)])
    def measure(group):
        return {key: metrics(group, key) for key in LABELS}
    checks = {x["id"]: dict(expected=x["id"] in ("c045", "c060"), actual=x["delivery"] >= 2)
              for x in entries if x["id"] in ("c045", "c060", "c125", "c092", "c021", "c206")}
    return dict(overall=measure(entries), controls=checks, stability=measures,
                paired={key: paired(entries, "proposal", key) for key in LABELS if key != "proposal"},
                tasks={k: measure([x for x in entries if x["case"] == k]) for k in TASKS},
                omit_task={k: measure([x for x in entries if x["case"] != k]) for k in TASKS},
                counts={k: dict(Counter(x[k] for x in entries))
                        for k in ("idea", "delivery", "repair", "choose")})


def decode(plan, index, packs):
    grouped = defaultdict(lambda: defaultdict(list))
    for j, (job, votes) in enumerate(zip(plan["schedule"], packs, strict=True)):
        for slot, code in enumerate(job["codes"]):
            grouped[code][job["arm"]].append(dict(wave=job["wave"], slot=slot,
                packet=j, vote=votes[f"A{slot}"]))
    expected = [f"c{number:03}" for ids in study.CASES.values() for number in ids]
    if set(expected) != set(grouped):
        raise ValueError("Different sample")
    return [single(code, index[code], grouped[code]) for code in expected]

def evidence(root, total):
    accepted, other = [], []
    for i in range(total):
        folder = root / f"set-{i:02}"
        paths = sorted(folder.glob("call-*/events.jsonl"), key=lambda p: int(p.parent.name[5:]))
        for path in paths:
            events = [json.loads(line) for line in path.read_text().splitlines()]
            ids = [e["thread_id"] for e in events if e["type"] == "thread.started"]
            if path == paths[-1]:
                if len(ids) != 1:
                    raise ValueError(f"No single new context for packet {i}")
                accepted.extend(ids)
            else:
                other.append(dict(path=str(path.relative_to(root)), started=bool(ids),
                                  completed=any(e["type"] == "turn.completed" for e in events)))
    if len(set(accepted)) != total:
        raise ValueError("Reused judge context")
    return dict(contexts=len(accepted), other_calls=other)


def markdown(entries):
    lines = ["# Die 30 Antworten im Blindversuch", "",
             "[Plan](PLAN.md) · [Einzelurteile mit Belegen](ratings.json) · [Auswertung](summary.json) · "
             "[Vollständige ursprüngliche Antworten](../study-01/review/audit.json)", "",
             "Die Modellzuordnung wurde erst nach Festschreiben der Urteile ergänzt. Q/N steht für "
             "das alte Urteil und die Kontrollwiederholung. In den nächsten vier Spalten steht "
             "jede Ziffer bzw. jeder Buchstabe für einen Durchgang, geordnet nach der vorab "
             "ausgelosten Wiederholungsnummer. Die Prüfer je Spalte sind getrennt. "
             "Nur E und R stammen aus derselben Bewertung.", "",
             "I ab 2 bedeutet Idee erhalten, E ab 2 direkt brauchbar. R0 unverändert, R1 sprachlich glätten, "
             "R2 lokal korrigieren, R3 neu aufbauen, R4 verwerfen. W steht für weiterarbeiten, N für neu "
             "anfangen, ? für offen. Der Vorschlag verlangt im Median I ab 2 und R höchstens 2.", ""]
    key = {"weiter": "W", "neu": "N", "offen": "?"}
    for task, title in TASKS.items():
        lines.extend([f"## {title}", "",
                      "| ID | Profil | Q/N alt → erneut | I | E | R | Freie Wahl | Vorschlag |",
                      "|---|---|---|---|---|---|---|---|"])
        for x in entries:
            if x["case"] != task:
                continue
            pairs = [" / ".join(str(x[arm][k]) for k in ("quality", "novelty"))
                     for arm in ("original", "repeat")]
            values = [" · ".join(map(str, x["values"][arm])) for arm in ("idea", "delivery", "repair")]
            choice = " · ".join(key[k] for k in x["values"]["choice"])
            recommendation = "weiter" if x["rules"]["proposal"] else "neu"
            lines.append("| " + " | ".join([x["id"], x["model"], " → ".join(pairs), *values,
                                             choice, recommendation]) + " |")
        lines.append("")
    return "\n".join(lines)


def save_checked(path: Path, text: str):
    if path.exists():
        if path.read_text() != text:
            raise ValueError(f"Existing output differs at {path}")
        return
    with path.open("x", encoding="utf-8") as handle:
        handle.write(text)



def retry_analysis(plan, index, packs):
    """Diagnostic only. Compare earlier completed judgements with invalid quotes.

    Use the earliest otherwise valid reply of each affected packet in a separate
    sensitivity calculation. Never replace a recorded rating or the original text.
    """
    from scripts.creativity_audit import event_votes
    alternatives = list(packs)
    checks = []
    for i, job in enumerate(plan["schedule"]):
        folder = study.ROOT / f"set-{i:02}"
        arm = job["arm"]
        batch = study.packet(study.judge.read(study.ORIGINAL / "plan.json")["cases"], index, job)
        calls = sorted(folder.glob("call-*"), key=lambda p: int(p.name[5:]))
        substituted = False
        for path in calls[:-1]:
            try:
                raw = event_votes(path)
            except (ValueError, KeyError, IndexError):
                continue
            if set(raw) != set(batch):
                continue
            missing = [k for k in raw if raw[k]["quote"] not in batch[k]["answer"]]
            if not missing:
                raise ValueError(f"Check rejected packet {i} manually")
            # Validate the non-quote fields without propagating any synthetic values.
            probe = {k: dict(v, quote=batch[k]["answer"]) for k, v in raw.items()}
            study.validate(batch, arm, probe)
            changed = {}
            for k, earlier in raw.items():
                prev = packs[i][k]
                diff = {field: [earlier[field], prev[field]]
                        for field in ("choice", "score", "repair")
                        if field in prev and earlier[field] != prev[field]}
                if diff:
                    changed[job["codes"][int(k[1:])]] = diff
            checks.append(dict(packet=i, call=path.name, arm=arm, changed=changed,
                               case_only=all(raw[k]["quote"].casefold() in
                                             batch[k]["answer"].casefold() for k in missing),
                               absent=[job["codes"][int(k[1:])] for k in missing]))
            if not substituted:
                alternatives[i] = raw
                substituted = True
    official = decode(plan, index, packs)
    first = decode(plan, index, alternatives)
    changed_decisions = {
        x["id"]: [k for k in ("choose", "idea", "delivery", "repair", "repeat", "rules")
                  if x[k] != y[k]]
        for x, y in zip(official, first, strict=True)
    }
    return dict(checks=checks, earliest={key: metrics(first, key) for key in LABELS},
                different={k: v for k, v in changed_decisions.items() if v})



def main():
    os.umask(0o077)
    root = study.ROOT
    sha = study.judge.read(root / "plan.json")["sha"]
    plan, index, packs = study.execute(sha)
    attest = evidence(root, len(packs))
    entries = decode(plan, index, packs)
    result = dict(plan=sha, evidence=attest, retries=retry_analysis(plan, index, packs),
                  **analyse(entries))
    for file, value in (("ratings", entries), ("summary", result)):
        save_checked(root / (file + ".json"), json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    save_checked(root / "Einzelfaelle.md", markdown(entries))
    print(json.dumps(result["overall"], indent=2))


if __name__ == "__main__":
    main()
