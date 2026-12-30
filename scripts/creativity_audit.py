"""Read-only replay of Creativity v0.1 receipts and score sensitivity. No inference."""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
from itertools import product
import random
import re
from typing import Any

from local_llm_benchmark import creativity_analysis as analysis
from local_llm_benchmark import creativity_judge as judge
from local_llm_benchmark import creativity_suite as suite

read = judge.read
SENTENCE = "Sie können ihn behalten."
# Diagnostic for the attested dialogue variants only, not a general German parser.
SPEECH = re.compile(r'Sie können ihn behalten(?:\.|(?=[“"»],\s+sagte\b))')


def check(ok, label):
    if not ok:
        raise ValueError(f"Evidence mismatch at {label}")


def exact(left: Any, right: Any, label):
    # Keep booleans distinct from integers.
    check(judge.digest(left) == judge.digest(right), label)


def mechanical(task, text):
    return {"words": len(text.split()), "length_ok": len(text.split()) <= task["words"],
            "sentence_ok": SENTENCE not in task["prompt"] or text.count(SENTENCE) == 1}


def event_votes(path):
    events = [json.loads(line) for line in (path / "events.jsonl").read_text().splitlines()]
    check(events[-1]["type"] == "turn.completed", "unfinished judge turn")
    check(all(e["type"] not in ("turn.failed", "error") for e in events), "judge error")
    items = [e["item"] for e in events if e["type"].startswith("item.")]
    check(all(t["type"] in ("reasoning", "agent_message") for t in items), "judge action")
    messages = [e["item"]["text"] for e in events if e["type"] == "item.completed"
                and e["item"]["type"] == "agent_message"]
    check(len(messages) == 1, "judge reply count")
    return json.loads(messages[0])


def verify_packet(folder, cli, instructions, packet):
    expected = instructions + "\n\n" + json.dumps(packet, ensure_ascii=False)
    binding = judge.digest([cli, expected])
    result = read(folder / "result.json")
    check(binding == result["binding"], folder)
    calls = sorted(folder.glob("call-*"), key=lambda f: int(f.name.split("-")[-1]))
    check(bool(calls), folder)
    for call in calls:
        exact(read(call / "input.json"), dict(cli=cli, prompt=expected, binding=binding), call)
    check(judge.digest(result["votes"]) == result["sha"], folder)
    exact(event_votes(calls[-1]), result["votes"], folder)
    return result["votes"], calls


def replay(directory):
    review = directory / "review"
    audit = read(review / "audit.json")
    plan_hash = read(directory / "activated.json")["sha"]
    check(audit["plan"] == plan_hash, "audit plan")
    plan = suite.verified(directory, plan_hash)
    tasks = plan["cases"]["tasks"]
    trials = plan["trials"]
    cells = {(t["case"], t["model"], t["seed"]) for t in trials}
    check(len(cells) == len(trials) == 234 and len({t["id"] for t in trials}) == 234, "matrix")
    models = {t["model"] for t in trials}
    check(len(models) == 13 and cells == set(product(tasks, models, (42, 314159, 271828))),
          "coverage by case/model/seed")
    complete = []
    by_id = {}
    for i, (trial, row) in enumerate(zip(trials, audit["rows"], strict=True)):
        code = trial["id"]
        receipt = suite.outcome(directory, trial, plan_hash)
        cell = directory / "trials" / code
        exact(trial, {k: row[k] for k in trial}, code)
        exact(receipt["status"], row["status"], code)
        exact(receipt["elapsed_seconds"], row["seconds"], code)
        last = i == len(trials)-1 or trial["model"] != trials[i+1]["model"]
        req = read(cell / "request.json")
        exact(req, suite.request(plan, trial, last=last), f"{code} request")
        # No private answer keys or baselines in prompts to candidates.
        task = tasks[trial["case"]]
        check(req["messages"][-1]["content"] == judge.user(task), code)
        check(all(ref not in str(req["messages"]) for ref in task["baselines"]), code)
        if row["status"] != "ok":
            check(not any(k in row for k in ("quality", "novelty", "family", "answer")), code)
            check(not any(row[k] for k in ("usable", "original", "both")), code)
            continue
        response = read(cell / "response.json")
        check(response["status"] == "ok" and row["answer"].strip(), code)
        exact(response["text"], row["answer"], code)
        flags = mechanical(task, row["answer"])
        exact(flags, response["mechanical"], code)
        q, n = row["quality"]["score"], row["novelty"]["score"]
        check(not (q >= 2 and not all((flags["length_ok"], flags["sentence_ok"],
                                      *row["quality"]["detail"]))), code)
        exact((row["usable"], row["original"], row["both"]),
              (q >= 2, n >= 2, q >= 2 and n >= 2), code)
        original = {k: v for k, v in row.items() if k not in ("family", "usable", "original", "both")}
        complete.append(original)
        by_id[code] = original

    token = read(review / "seed.json")["token"]
    groups = analysis.assignments(complete, token)
    frozen = read(review / "frozen.json")
    exact(frozen["batches"], groups, "blind assignment")
    check(judge.digest([groups, complete]) == frozen["sha"], "frozen judgments")
    interruptions = []
    locations = {}
    for axis, batches in groups.items():
        check(Counter(c for b in batches for c in b.values()) == Counter(by_id.keys()), axis)
        for i, batch in enumerate(batches):
            folder = review / axis / f"set-{i:02d}"
            check(len({by_id[c]["case"] for c in batch.values()}) == len(batch), folder)
            packet = {key: judge.packet(plan["cases"], by_id[c]["case"], by_id[c]["answer"], axis)
                      for key, c in batch.items()}
            for item in packet.values():
                check(not ({"model", "seed", "id", "score", "seconds"} & item.keys()), folder)
                check(("conventional" in item) == (axis == "novelty"), folder)
                check(("checks" in item) == (axis == "quality"), folder)
            votes, calls = verify_packet(folder, plan["reviewer"], judge.COMMON + judge.INSTRUCTIONS[axis], packet)
            judge.validate(packet, axis, votes)
            for key, code in batch.items():
                exact(by_id[code][axis], votes[key], f"{axis}/{code}")
                locations.setdefault(code, {})[axis] = [i, key]
            for call in calls[:-1]:
                first = event_votes(call)
                interruptions.append(dict(axis=axis, index=i, size=len(batch),
                    bad_quote=[batch[k] for k in batch if first[k]["quote"] not in packet[k]["answer"]],
                    changed_score=[batch[k] for k in batch if first[k]["score"] != votes[k]["score"]],
                    changed_detail=[batch[k] for k in batch if first[k]["detail"] != votes[k]["detail"]]))
    for case, task in tasks.items():
        choices = [x for x in complete if x["case"] == case]
        random.Random(token + case).shuffle(choices)
        keys = {f"K{i}": x for i, x in enumerate(choices)}
        packet = {"task": judge.user(task), "focus": task["axis"],
                  "ideas": {k: x["novelty"]["detail"] for k, x in keys.items()}}
        labels, _ = verify_packet(review / "families" / case, plan["reviewer"], analysis.GROUP, packet)
        analysis.check_groups(keys, labels)
        exact(labels, {k: next(t["family"] for t in audit["rows"] if t["id"] == x["id"])
                       for k, x in keys.items()}, case)
    summary = analysis.summarize(audit["rows"])
    exact(summary, read(review / "summary.json"), "summary")
    check(analysis.report(summary) == (review / "Bericht.md").read_text(), "markdown report")
    # Independent aggregation of the principal counts.
    for model, result in summary.items():
        scores = [(x["quality"]["score"], x["novelty"]["score"]) for x in complete if x["model"] == model]
        exact([len(scores), sum(q >= 2 for q, n in scores), sum(n >= 2 for q, n in scores),
               sum(min(q, n) >= 2 for q, n in scores)],
              [result["technical"].get("ok", 0), result["usable"], result["original"], result["both"]], model)
    return audit["rows"], tasks, groups, dict(
        plan=plan_hash, audit_sha256=hashlib.sha256((review / "audit.json").read_bytes()).hexdigest(),
        unique_answers=len({x["answer"] for x in complete}),
        attempts=len(trials), votes=len(complete)*2, families_checked=len(complete),
        sources=len(plan["sources"]), packets={**{k: len(v) for k, v in groups.items()},
                                               "families": len(tasks)},
        status=dict(Counter(t["status"] for t in audit["rows"])), interruptions=interruptions,
        coordinates=locations)


def diagnostics(rows, tasks):
    good = [x for x in rows if x["status"] == "ok"]
    matrix = [[0] * 4 for _ in range(4)]
    filters = Counter()
    families = defaultdict(list)
    exceptions = defaultdict(list)
    scenarios = {key: [] for key in ["baseline", "all_three_only", "dialogue",
                 "two_checks", "relax_q", "relax_n", "both_at_least_one"]}
    for x in good:
        q, n = x["quality"]["score"], x["novelty"]["score"]
        flags = mechanical(tasks[x["case"]], x["answer"])
        formal = flags["length_ok"] and flags["sentence_ok"]
        dialogue = flags["length_ok"] and (x["case"] != "fund" or
                                           len(SPEECH.findall(x["answer"])) == 1)
        checks = x["quality"]["detail"]
        if x["family"] != "leer":
            families[(x["case"], x["family"])].append((x["id"], n))
        if not formal and all(checks):
            exceptions["formal_only"].append(x["id"])
        if formal and sum(checks) == 2:
            missing = checks.index(False) + 1
            exceptions[f"only_check_{missing}"].append(x["id"])
        if formal and all(checks) and q < 2:
            exceptions["failed_despite_checks"].append(x["id"])
        matrix[q][n] += 1
        filters["words_failed"] += int(not flags["length_ok"])
        filters["sentence_failed"] += int(not flags["sentence_ok"])
        filters["dialogue_recovered"] += int(dialogue and not formal)
        filters["formal_ok"] += int(formal)
        filters["all_content_ok"] += int(all(checks))
        for i, passed in enumerate(checks):
            filters[f"check_{i+1}_failed"] += int(not passed)
        selection = dict(baseline=q >= 2, all_three_only=all(checks),
                         dialogue=dialogue and all(checks), two_checks=formal and sum(checks) >= 2,
                         relax_q=q >= 1, relax_n=q >= 2, both_at_least_one=q >= 1)
        for key, q_ok in selection.items():
            n_ok = n >= (1 if key in ("relax_n", "both_at_least_one") else 2)
            scenarios[key].append((x["id"], q_ok, n_ok))
    sensitivity = {}
    for key, values in scenarios.items():
        sensitivity[key] = dict(quality=sum(q for _, q, _ in values),
                                novelty=sum(n for _, _, n in values),
                                both=sum(q and n for _, q, n in values),
                                hits=[k for k, q, n in values if q and n])
    mixed = [group for group in families.values()
             if len({score >= 2 for _, score in group}) > 1]
    return dict(planned=len(rows), evaluated=len(good), matrix=matrix, filters=dict(filters),
                exceptions=dict(exceptions), nonempty_families=len(families),
                repeated_families=sum(len(group) > 1 for group in families.values()),
                mixed_novelty=mixed,
                sensitivity=sensitivity)


def positions(groups, axis, index, repeats=10000):
    """Shuffle labels only within the original packets. Exploratory, not a causal test."""
    vectors = [[int(index[c][axis]["score"] >= 2) for c in b.values()] for b in groups]
    denominators = [sum(len(v) > i for v in vectors) for i in range(max(map(len, vectors)))]
    counts = [sum(v[i] for v in vectors if i < len(v)) for i in range(len(denominators))]
    rate = sum(counts)/sum(denominators)

    def dispersion(histogram):
        return sum((n - rate*d)**2/d for n, d in zip(histogram, denominators))

    observed = dispersion(counts)
    rng = random.Random(20261230)
    arrangements = [(range(len(v)), sum(v)) for v in vectors if sum(v)]
    ge = 0
    for _ in range(repeats):
        bins = [0]*len(counts)
        for pop, hits in arrangements:
            for i in rng.sample(pop, hits):
                bins[i] += 1
        ge += dispersion(bins) >= observed - 1e-10
    return dict(packets=len(vectors), total=denominators, positive=counts, shuffles=repeats,
                at_least_as_dispersed=(ge+1)/(repeats+1))


def main():
    directory = suite.STUDY
    rows, tasks, groups, verification = replay(directory)
    by_id = {x["id"]: x for x in rows}
    by_case = {k: diagnostics([x for x in rows if x["case"] == k], tasks) for k in tasks}
    order = {k: positions(v, k, by_id) for k, v in groups.items()}
    leave_one_out = {k: Counter(x["model"] for x in rows if x["case"] != k and x["both"])
                     for k in tasks}
    print(json.dumps(dict(verification=verification, full=diagnostics(rows, tasks),
                          tasks=by_case, positions=order, hits_without_task=leave_one_out),
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
