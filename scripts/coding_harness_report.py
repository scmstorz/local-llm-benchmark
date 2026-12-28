"""Audit only the frozen v0.4 coding study. No model, test execution or raw text export."""
from collections import Counter
import datetime as dt
import hashlib
from itertools import product
import json
from pathlib import Path
import re
from statistics import median


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "results/agentic-studies/opencode-comparison-v0.4"
DIGEST = "b3a665a02877fa009c86b9a0474f0e4b31d87c65d74bb8f7120ac587d1f25422"
MODELS = {"muse-glimmer-1.5:latest": "Muse", "inkling-2-mini:26b-a5b-nvfp4": "Inkling",
          "qwen3.8:27b-mlx": "Qwen", "flint-1.1:40b-a2b-nvfp4": "Flint"}
SYSTEMS = {"pi-coding": "Pi", "opencode": "OpenCode", "vibe": "Vibe",
           "mini-coding": "Mini", "mirror": "Mirror"}
TASKS = ["bulletin-merge", "stockroom-replay", "brief-publication"]
SEEDS = [42, 314159]
PUBLIC = " -B -m unittest discover -s tests -v"
WRITES = ("edit", "write", "write_file", "replace_text")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def lines(path):
    with path.open("rb") as stream:
        for line in stream:
            yield json.loads(line)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate(plan, records):
    keys = ["cell_id", "model", "system", "case_id", "seed"]
    expected = set(product(MODELS, SYSTEMS, ["coding.dev." + t for t in TASKS], SEEDS))
    require(len(records) == len(expected) == len(plan["cells"]), "incomplete matrix")
    require(plan["primary"] == "verified_success" and plan["retries"] == 0, "scoring")
    for n, (c, r) in enumerate(zip(plan["cells"], records), 1):
        key = tuple(c[k] for k in keys[1:])
        require(key in expected and c["cell_id"] == f"c{n:03}", "unexpected or duplicate cell")
        expected.remove(key)
        require(all(c[k] == r[k] for k in keys) and r["study_plan_sha256"] == DIGEST, c["cell_id"])
        require(c["whole_trial_seconds"] == r["watchdog"]["budget_seconds"] == 3600, "budget")


def test_result(output):
    # A CLI can report a completed tool call even if unittest failed.
    matches = re.findall(r"Ran \d+ tests? in [^\n]+\n\s*(OK|FAILED)\b", output)
    if matches:
        return matches[-1] == "OK"
    return None


def pi_tests(d):
    # A blocked test request (e.g. the 31st in c084) never executed.
    pending = set()
    results = []
    with (d / "pi-events.jsonl").open("rb") as f:
        for line in f:
            if b"tool_execution_start" not in line and b"tool_execution_end" not in line:
                continue
            e = json.loads(line)
            if e.get("type") == "tool_execution_start" and e["toolName"] == "bash":
                if e["args"].get("command", "").endswith(PUBLIC):
                    pending.add(e["toolCallId"])
            elif e.get("type") == "tool_execution_end" and e["toolCallId"] in pending:
                pending.remove(e["toolCallId"])
                output = "\n".join(x.get("text", "") for x in e["result"]["content"])
                result = test_result(output)
                if result is not None:
                    results.append(result)
    return results


def tool_events(d, system, run):
    """Native events, including refused tools. Do not equate requests to file changes."""
    calls = Counter()
    tests = []
    writes_before_test = []

    def observe(result):
        require(type(result) is bool, "indeterminate public test")
        tests.append(result)
        writes_before_test.append(sum(calls[t] for t in WRITES))

    if system == "Mini":
        file = d / "trajectory.jsonl"
        for e in lines(file) if file.exists() else ():
            action = (e["observation"] or {}).get("action")
            if action and action != "finish":
                calls[action] += 1
            if action == "run_public_tests":
                observe(e["observation"]["public_tests"]["passed"])
    elif system == "Pi":
        for e in lines(d / "pi-policy-audit.jsonl"):
            if e["kind"] in {"tool_allowed", "tool_blocked"}:
                calls[e["tool_name"]] += 1
                if (e["kind"] == "tool_allowed" and e["tool_name"] == "bash"
                        and e["input"].get("command", "").endswith(PUBLIC)):
                    writes_before_test.append(e["counts"]["file_writes"])
        tests = pi_tests(d)
        require(len(tests) == run["trajectory"]["public_test_runs"] == len(writes_before_test),
                "Pi public test count")
        require(sum(calls.values()) == run["trajectory"]["tool_calls"], "Pi tool count")
    elif system == "OpenCode":
        for e in lines(d / "stdout.jsonl"):
            if e["type"] == "tool_use":
                tool = e["part"]["tool"]
                calls[tool] += 1
                cmd = e["part"]["state"]["input"].get("command", "")
                if tool == "bash" and cmd.endswith(PUBLIC):
                    observe(test_result(e["part"]["state"]["output"]))
    elif system == "Vibe":
        for e in lines(d / "agent-state/export/session/messages.jsonl"):
            if e["role"] == "tool":
                calls[e["name"]] += 1
                if e["name"] == "bash" and PUBLIC in (e.get("content") or "").split("\n")[0]:
                    observe(test_result(e["content"]))
    elif system == "Mirror":
        for e in lines(d / "agent-state/events.jsonl"):
            chat = e.get("agent_message", {}).get("chat", {})
            if "tool" in chat:
                tool = chat["tool"]["name"]
                calls[tool] += 1
                if tool == "bash" and PUBLIC in str(chat.get("display")):
                    observe(test_result(chat["tool"]["content"]))
    allowed = {"read_file", "write_file", "inspect", "run_public_tests", "replace_text",
               "bash", "read", "write", "edit", "ls", "grep", "glob"}
    require(set(calls) <= allowed, "unexpected tool label")
    return dict(tools=sum(calls.values()), by_tool=dict(sorted(calls.items())),
                test_events=len(tests), public_during_trial=tests,
                failed_then_passed=False in tests and True in tests[tests.index(False)+1:],
                failed_after_write=any(not ok and n > 0 for ok, n in zip(tests, writes_before_test)),
                write_events=sum(calls[t] for t in WRITES))


def provider(d):
    rejected, elapsed = [], []
    journal = load(d / "provider-wire/journal.json")
    for i, e in enumerate(journal):
        start = dt.datetime.fromisoformat(e["started_at"])
        if e.get("upstream_status") == 409:
            response = d / f"provider-wire/request-{e['sequence']:04d}.response"
            require(load(response).get("error") == "Concurrent model requests are unsupported", "409")
            prev = journal[i-1]
            require(i > 0 and prev["status"] == "complete", "previous provider request")
            overlap = dt.datetime.fromisoformat(prev["finished_at"]) - start
            rejected.append(round(overlap.total_seconds() * 1000, 3))
        elif e["status"] != "complete":
            elapsed.append(round((dt.datetime.fromisoformat(e["finished_at"]) - start).total_seconds(), 3))
    return dict(http409_overlap_ms=rejected, other_provider_error_seconds=elapsed)


def vibe_history(request):
    """Last restored input only. The CLI logs some refused edits as bash results."""
    messages = request["messages"]
    edits = {tool["id"]: tool["function"]["arguments"] for m in messages
             for tool in m.get("tool_calls", []) if tool["function"]["name"] in ("edit", "write_file")}
    denied = {m["tool_call_id"] for m in messages if m["role"] == "tool" and
              m.get("content", "").startswith("Denied by workspace policy.")}
    return dict(edit_requests=len(edits), refused_edits=len(denied & edits.keys()),
                same_duplicate_path=sum(k in denied and "file_path" in args and
                                        args.get("path") == args["file_path"] for k, args in edits.items()))


def finding(r):
    """Descriptive grouping by observed evidence, not a rescore or causal attribution."""
    if r["accepted"]:
        return "accepted"
    if r["loop_intervention"]:
        return "loop_intervention"
    if r["pressure_stop"]:
        return "memory_pressure"
    if r["glm_parse_error"]:
        return "glm_parse_error"
    if r.get("native_rule_message"):
        return "opencode_denied_batch"
    if r["status"] == "tool_loop":
        return "tool_loop"
    if r.get("http409_overlap_ms"):
        return "http_409_observed"
    if r["harness"] == "Mirror" and any(590 <= s <= 630 for s in r["other_provider_error_seconds"]):
        return "mirror_600s"
    if r.get("emergency_stop"):
        return "pi_safeguard"
    if r["public"] and r["hidden"] is False:
        return "hidden_test_failure"
    if r["changed_files"] == 0:
        return "unchanged"
    raise ValueError(f"unexplained failure {r['cell']}")


def inspect_cell(study, c, r, interventions):
    key = c["cell_id"]
    path = study / "cells" / key
    require(r == load(path / "record.json") and load(path / "attempt-started.json")["cell"] == c, key)
    require(r["clean"] and r["watchdog"]["cleanup_finished"] and
            all(x["result"]["passed"] for x in r["watchdog"]["cleanup"]), key + " cleanup")
    h = SYSTEMS[c["system"]]
    root = path / "kernel"
    wire = (root if h == "OpenCode" else path) / "wire"
    files = sorted(wire.glob("request-*.upstream.ndjson"))
    streams = len(files)
    require(r["model_requests"] == streams or (r["model_requests"] is None and key in ("c013", "c051")), key)
    journal = load(wire / "journal.json")
    glm = [e for e in journal if str(e.get("detail")).startswith("incomplete GLM tool call")]
    usage = [e["usage"] for e in journal if e["status"] == "complete"]
    extra = {}
    if h == "OpenCode":
        d = root
        run = load(d / "execution.json")
        v = load(d / "verification.json")["tests"]
        denied = [load(p) for p in (d / "wire").glob("denial-*.json")]
        require(len(denied) == run["denied_calls"], key + " denials")
        paths = {e["arguments"].get("filePath", "") for e in denied if e["tool"] == "read"}
        rule = any(e.get("type") == "error" and "doom_loop" in str(e["error"])
                   for e in lines(d / "stdout.jsonl"))
        extra.update(denied=len(denied), distinct_denied_workspace_reads=sum(
            p.startswith("/workspace/") for p in paths), native_rule_message=rule)
        if rule:
            require(len({x["turn"] for x in denied if x["tool"] == "read"}) == 1, key + " batch")
            require(len(paths) >= 3 and all(p.startswith("/workspace/") for p in paths), key + " paths")
    else:
        file, = root.glob("*/run.json")
        d = file.parent
        run = load(file)
        v = run.get("verification")
        if h in ("Vibe", "Mirror"):
            extra.update(provider(d))
            extra["exit_code"] = run["execution"]["returncode"]
        if h == "Vibe":
            extra["last_history"] = vibe_history(load(files[-1].with_suffix(".json")))
        if h == "Mini":
            request = load(files[-1].with_suffix(".json"))
            require(not request.get("tools") and request["format"]["oneOf"], key + " format")
            extra["last_stream_native_calls"] = sum(
                len(e.get("message", {}).get("tool_calls", [])) for e in lines(files[-1]))
        if h == "Pi":
            extra["emergency_stop"] = run["trajectory"]["emergency_safeguard_triggered"]
    require(v is not None or key in ("c013", "c051"), key + " verifier")
    if v:
        require(v["integrity"]["passed"] and v["verified_success"] == all(
            v["tests"][k]["passed"] for k in ("public", "hidden")), key + " tests")
    require(not r["verified_success"] or (v and v["verified_success"] and r["status"] == "complete"), key)
    wd = r["watchdog"]
    row = dict(cell=key, model=MODELS[c["model"]], harness=h, task=c["case_id"].removeprefix("coding.dev."),
               seed=c["seed"], accepted=r["verified_success"], status=r["status"],
               seconds=r["seconds"], requests=streams, complete_requests=len(usage),
               output_tokens_complete=sum(u["completion_tokens"] for u in usage),
               artifact=v["verified_success"] if v else None,
               public=v["tests"]["public"]["passed"] if v else None,
               hidden=v["tests"]["hidden"]["passed"] if v else None,
               changed_files=len(v["integrity"]["changed_paths"]) if v else None,
               glm_parse_error=bool(glm), loop_intervention=key in interventions,
               pressure_stop="Memory pressure" in str(wd.get("monitor_error")),
               **tool_events(d, h, run), **extra)
    row["finding"] = finding(row)
    return row

def summary(rows):
    passed = [r for r in rows if r["accepted"]]
    groups = Counter((r["model"], r["harness"], r["task"]) for r in passed)

    def med(rs, field):
        return round(median(r[field] for r in rs), 2) if rs else None

    return dict(n=len(rows), passed=len(passed), artifacts=sum(r["artifact"] is True for r in rows),
                both_seeds=sum(n == 2 for n in groups.values()), total_seconds=round(sum(r["seconds"] for r in rows), 2),
                median_seconds=med(rows, "seconds"), median_success_seconds=med(passed, "seconds"),
                median_requests=med(rows, "requests"), median_success_requests=med(passed, "requests"),
                median_tools=med(rows, "tools"), median_success_tools=med(passed, "tools"),
                median_success_tokens=med(passed, "output_tokens_complete"),
                requests=sum(r["requests"] for r in rows), tools=sum(r["tools"] for r in rows),
                test_events=sum(r["test_events"] for r in rows), cases_with_tests=sum(r["test_events"] > 0 for r in rows),
                public_failed=sum(False in r["public_during_trial"] for r in rows),
                failed_then_passed=sum(r["failed_then_passed"] for r in rows),
                accepted_after_failed_test=sum(False in r["public_during_trial"] for r in passed),
                accepted_after_post_edit_failure=sum(r["failed_after_write"] for r in passed),
                cases_with_writes=sum(r["write_events"] > 0 for r in rows),
                no_change=sum(r["changed_files"] == 0 for r in rows))


def paired(rows, axis, left, right):
    """Match the same task and seed, with the other factor held constant."""
    match = ("model" if axis == "harness" else "harness", "task", "seed")
    def index(name):
        return {tuple(r[k] for k in match): r for r in rows if r[axis] == name}
    a, b = index(left), index(right)
    require(a.keys() == b.keys(), "unbalanced pairs")
    both = [k for k in a if a[k]["accepted"] and b[k]["accepted"]]
    diff = [a[k]["seconds"] - b[k]["seconds"] for k in both]
    def only(x, y):
        return [x[k]["cell"] for k in x if x[k]["accepted"] and not y[k]["accepted"]]
    return dict(n=len(a), left=left, right=right, left_only=only(a, b), right_only=only(b, a),
                both=len(both), left_faster=sum(x < 0 for x in diff), right_faster=sum(x > 0 for x in diff),
                median_delta_seconds=round(median(diff), 2) if diff else None)


def build(study=STUDY):
    require(sha(study / "plan.json") == DIGEST, "wrong study")
    plan = load(study / "plan.json")
    results = load(study / "results.json")
    require(results["study_plan_sha256"] == load(study / "authorization.json")["study_plan_sha256"] == DIGEST,
            "wrong authorization")
    validate(plan, results["records"])
    interventions = {"c013"}
    manual = load(study / "manual-stop-c013.json")
    require(manual["study_plan_sha256"] == DIGEST, "manual stop")
    for p, expected in manual["evidence_sha256"].items():
        require(sha(study / p) == expected, "manual stop evidence")
    resumes = []
    for day in ("20261226", "20261227"):
        for event in lines(study / f"nightwatch-{day}/events.jsonl"):
            if event["event"] == "loop_interrupted":
                interventions.add(event["cell"])
            if event["event"] == "resuming":
                resumes.append(event["cell"])
    rows = [inspect_cell(study, c, r, interventions) for c, r in zip(plan["cells"], results["records"])]
    progress = load(study / "progress.json")
    total = summary(rows)
    require(progress["state"] == "complete" and progress["accepted"] == total["passed"]
            and progress["finished"] == total["n"], "wrong progress")
    profiles = {}
    for c in plan["cells"]:
        settings = c["condition"]
        profile = settings["candidate"]
        name = MODELS[c["model"]]
        values = {k: profile[k] for k in ("model", "model_digest", "ollama_version", "think", "sampling")}
        values["num_ctx"] = settings["limits"]["num_ctx"]
        require(profiles.setdefault(name, values) == values and c["seed"] == settings["limits"]["seed"], name)
    def group(axis, values):
        return {x: summary([r for r in rows if r[axis] == x]) for x in values}

    subset = [r for r in rows if r["model"] != "Flint"]
    excluded = {(r["model"], r["task"], r["seed"]) for r in rows if not r["accepted"]}
    common = [r for r in rows if (r["model"], r["task"], r["seed"]) not in excluded]
    return dict(schema="coding-harness-report-v0.4", plan_sha256=DIGEST,
                results_sha256=sha(study / "results.json"), commit=plan["commit"], primary=plan["primary"],
                profiles=profiles, interventions=sorted(interventions), supervisor_resumes=resumes,
                findings=dict(Counter(r["finding"] for r in rows)),
                common_success={h: summary([r for r in common if r["harness"] == h])
                                for h in SYSTEMS.values()},
                without_flint={h: summary([r for r in subset if r["harness"] == h])
                               for h in SYSTEMS.values()},
                paired_without_flint=[paired(subset, "harness", "OpenCode", h)
                                      for h in SYSTEMS.values() if h != "OpenCode"],
                total=total, models=group("model", MODELS.values()), harnesses=group("harness", SYSTEMS.values()),
                tasks=group("task", TASKS), combinations={
                    m: {h: summary([r for r in rows if r["model"] == m and r["harness"] == h])
                        for h in SYSTEMS.values()} for m in MODELS.values()},
                paired=[paired(rows, axis, a, b) for axis, values in
                        [("model", list(MODELS.values())), ("harness", list(SYSTEMS.values()))]
                        for i, a in enumerate(values) for b in values[i+1:]],
                cells=rows)


if __name__ == "__main__":
    print(json.dumps(build(), indent=2, ensure_ascii=False, allow_nan=False))
