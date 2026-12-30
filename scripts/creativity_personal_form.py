"""Render the local questionnaire or compare a returned human ballot with the frozen votes."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

from scripts import creativity_personal as study
from scripts.creativity_audit import check

FORM = study.ROOT / "Lesetest.html"
TEMPLATE = Path(__file__).with_name("creativity_personal.html")


def public_items(items, code):
    fields = ("title", "task", "system", "answer")
    # Keep private plan, model, trial keys and predictions out of the HTML.
    payload = {"items": [{f: row[f] for f in fields} for row in items], "code": code}
    return json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")


def render(items, code, template):
    check(template.count("__ITEMS__") == 1, "template")
    return template.replace("__ITEMS__", public_items(items, code))


def parse(text, code):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    check(len(lines) == 7 and lines[0] == "Lesetest " + code, "test identity or length")
    answers = []
    for i, line in enumerate(lines[1:], 1):
        m = re.fullmatch(rf"L{i} (weiter|neu|offen|bekannt)(?: — (.+))?", line)
        check(bool(m), f"answer L{i}")
        answers.append({"choice": m[1], "note": m[2] or ""})
    return answers


def compare(plan, packets, answers):
    results = []
    for index, (case, answer) in enumerate(zip(plan["ids"], answers, strict=True), 1):
        votes = [packet[f"A{wave.index(case)}"] for wave, packet in
                 zip(plan["waves"], packets, strict=True)]
        counts = Counter(v["choice"] for v in votes)
        majority = next((k for k in ("weiter", "neu") if counts[k] >= 2), "offen")
        h = answer["choice"]
        valid = h in ("weiter", "neu") and majority != "offen"
        results.append(dict(slot=f"L{index}", id=case, human=answer, majority=majority,
                            unanimous=len(counts) == 1, votes=votes,
                            agree=(h == majority) if valid else None))
    included = [x for x in results if x["agree"] is not None]
    return dict(cases=results, clear=len(included), matches=sum(x["agree"] for x in included),
                baselines={k: sum(x["human"]["choice"] == k for x in included)
                           for k in ("weiter", "neu")})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["render", "compare"])
    args = parser.parse_args()
    os.umask(0o077)
    sha = study.judge.read(study.ROOT / "plan.json")["sha"]
    plan, items, packets = study.judge_rounds(sha)
    code = plan["payload"][:10]
    if args.command == "render":
        html = render(items, code, TEMPLATE.read_text(encoding="utf-8"))
        if FORM.exists():
            check(FORM.read_text(encoding="utf-8") == html, "existing form differs")
        else:
            with FORM.open("x", encoding="utf-8") as file:
                file.write(html)
        print(FORM)
    else:
        answers = parse(sys.stdin.read(), code)
        record = dict(plan=sha, code=code, answers=answers)
        path = study.ROOT / "human.json"
        if path.exists():
            check(study.judge.read(path) == record, "previous ballot")
        else:
            study.blind.once(path, record)
        result = compare(plan, packets, answers)
        output = study.ROOT / "comparison.json"
        if output.exists():
            check(study.judge.read(output) == result, "previous comparison")
        else:
            study.blind.once(output, result)
        print(json.dumps({k: v for k, v in result.items() if k != "cases"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
