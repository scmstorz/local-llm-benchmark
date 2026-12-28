"""Audit the local v0.5 development probes. Never start a model or execute a tool."""
from collections import Counter
import json

from local_llm_benchmark import repository_tools as rt, opencode as oc
from scripts.coding_harness_report import DIGEST, ROOT, STUDY, load, lines, require, sha
from scripts.flint_mini_diagnostic import inputs, SAMPLES, OUT, study


DRY = ROOT / "results/agentic-dry-runs"
CHECKS = DRY / "repository-v05"
BATCHES = (
    ("probe-__68zacr", (0, 1, 2, 3), 180),
    ("probe-hd980uaw", (4, 5, 3), 600),
)


def probe_summary(requests):
    observations = []
    for name, order, seconds in BATCHES:
        folder = OUT / name
        config = load(folder / "diagnostic.json")
        watch = load(folder / "watch.json")
        postflight = load(folder / "postflight.json")
        require(config["source"] == DIGEST and config["execute_tools"] is False
                and config["samples"] == [list(s) for s in SAMPLES]
                and config.get("seconds", 180) == seconds
                and tuple(config.get("order", range(6)))[:len(order)] == order
                and load(folder / "resource-gate.json")["passed"] and watch["cleanup_finished"]
                and not (watch["returncode"] or watch["monitor_error"] or watch["timed_out"])
                and postflight["clean"] and not postflight["after"], name)
        rows = load(folder / "observations.json")["observations"]
        for row, i in zip(rows, order, strict=True):
            n, turn, digest = SAMPLES[i]
            cell = f"c{n:03}"
            require(row == load(folder / f"{cell}.json") and row["cell"] == cell
                    and row["input_sha256"] == digest and row["request"] == turn, cell)
            count, text, event = 0, [], None
            raw = folder / f"{cell}.ndjson"
            for event in lines(raw):
                msg = event.get("message", {})
                count += len(msg.get("tool_calls", []))
                text.append(msg.get("content", ""))
            require(event is not None, "empty stream")
            result = row["result"]
            if result == "mini_action":
                require(not count and event.get("done") and event["done_reason"] == "stop"
                        and study.repo.parse_action(study.mini.parse_mini_agent_action)(
                            "".join(text))["status"] == "valid", cell)
            elif result == "glm_parse_error":
                require("incomplete GLM tool call" in event["error"], cell)
            else:
                require(result == "diagnostic_stop" and row["seconds"] >= seconds, cell)
            require(count == row["native_calls"], cell)
            observations.append(dict(cell=cell, request=turn, input_sha256=digest, output_sha256=sha(raw),
                                     seed=requests[i]["options"]["seed"], control=i == 0,
                                     limit_seconds=seconds, seconds=row["seconds"], result=result,
                                     native_calls=count))
    return observations


def vibe_history(cell):
    directory = (STUDY / "cells" / cell).resolve()
    policy, = (directory / "kernel").glob("*/policy.json")
    config = load(policy)
    tools = rt.NativeTools(policy, config, rt.Queries("vibe", config["public_test_command"]))
    source = sorted((directory / "wire").glob("request-*.upstream.json"))[-1]
    messages = load(source)["messages"]
    denied = {m["tool_call_id"] for m in messages if m["role"] == "tool"
              and m["content"].startswith("Denied by workspace policy.")}
    counts = Counter(requests=0, denied=0, identical_paths_denied=0, newly_allowed=0, required_keys_present=0)
    seen = set()
    for message in messages:
        for call in message.get("tool_calls", []):
            f = call["function"]
            if f["name"] not in ("write_file", "edit"):
                continue
            require(call["id"] not in seen, "duplicate edit id")
            seen.add(call["id"])
            counts["requests"] += 1
            projection = tools.project(f)
            if call["id"] not in denied:
                require(projection["name"] == f["name"], "previously allowed edit lost")
                continue
            counts["denied"] += 1
            args = f["arguments"]
            if "path" in args and args["path"] == args.get("file_path"):
                counts["identical_paths_denied"] += 1
            if projection["name"] == f["name"]:
                counts["newly_allowed"] += 1
                keys = {"file_path", "content"} if f["name"] == "write_file" else {
                    "file_path", "old_string", "new_string"}
                if keys <= projection["arguments"].keys():
                    counts["required_keys_present"] += 1
    return counts


def offline():
    preflight = load(CHECKS / "preflight-02/preflight.json")
    transport = load(CHECKS / "transport-cli-01.json")
    proof = load(DRY / "opencode-v0.1/qualification-pky3x22h/result.json")
    cases = load(oc.PACK)["task_subset"]
    expected = {(c["case_id"], system) for c in cases for system in study.SYSTEMS if system != "opencode"}
    require(preflight["passed"] and len(preflight["checks"]) == len(expected)
            and all(c["workspace_query"] and c["unchanged_fixture_rejected"] and not c["real_generations"]
                    for c in preflight["checks"])
            and {(c["case"], c["system"]) for c in preflight["checks"]} == expected, "preflight")
    require(proof["passed"] and proof["pack_sha256"] == sha(oc.PACK) and not proof["model_requests"]
            and proof["tool_policy"] == oc.POLICY and len(proof["cases"]) == 6
            and all(c["passed"] for c in proof["cases"])
            and [c["case_path"] for c in proof["cases"][:3]] == [c["case_path"] for c in cases], "OpenCode")
    require(not transport["live_model_generations"] and len(transport["observations"]) == 9
            and all(c["native_read_and_continuation_passed"] and c["os_sandbox_acceptance_passed"]
                    for c in transport["observations"]), "transport")
    return dict(repository_cases=len(cases), harness_case_checks=len(expected) + len(cases),
                opencode_controls=len(proof["cases"]) - len(cases),
                legacy_profile_checks=len(transport["observations"]), real_generations=0)


def summary():
    plan, requests = inputs()
    profile = plan["cells"][12]["condition"]["candidate"]
    counts = {c["cell_id"]: vibe_history(c["cell_id"]) for c in plan["cells"]
              if c["system"] == "vibe" and c["model"] == profile["model"]}
    require(len(counts) == 6, "Vibe coverage")
    return dict(study="repository-diagnostics-v0.5", performance_evidence=False,
                source_plan_sha256=DIGEST, pack_sha256=sha(oc.PACK),
                repository_policy=rt.VERSION, opencode_policy=oc.POLICY, offline=offline(),
                flint={k: profile[k] for k in ("model", "model_digest", "ollama_version", "think", "sampling")},
                mini_context=requests[0]["options"]["num_ctx"], mini_actions_executed=0,
                mini=probe_summary(requests), vibe_by_cell=counts, vibe_total=sum(counts.values(), Counter()))


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
