"""Replay six pinned, local model requests without executing any generated action."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from urllib.request import Request

from local_llm_benchmark import coding_harness_study as study
from local_llm_benchmark.calibration_run import LocalClient, UPSTREAM, once
from local_llm_benchmark.runner import sha256_file, load_json
from scripts.coding_harness_report import DIGEST, STUDY


OUT = study.ROOT / "results/agentic-dry-runs/flint-mini-diagnostic-v0.1"
# First request of c013 was valid. Its messages match c061 exactly.
SAMPLES = (
    (13, 1, "fe35ad47191ee5512ba134ac76229b18ae2507c5b359421533788b8d57e0bbb4"),
    (61, 1, "5276140fc0bb4383ab0936aae736813538782b6b556fe06abb4fd2e88cec0cf1"),
    (29, 3, "c3f77c4c8d5780877335ac92fd60edb3fcc826a74942156a0fc9112cd96a9d06"),
    (45, 19, "b66866ddfc16413d77777ba6a772850c188891c073b39395fd1354c30a0513b2"),
    (100, 10, "449b03d57b44812330a378e27bb33b73bbae0785dcd16b27f6d616e40947fa4b"),
    (116, 9, "a45b9426889eca07c16b74b951c48eabe716716400975950d12264ac467d6ef0"),
)


def inputs():
    study.require(sha256_file(STUDY / "plan.json") == DIGEST, "wrong study")
    plan = load_json(STUDY / "plan.json")
    requests = []
    for n, turn, digest in SAMPLES:
        c = plan["cells"][n-1]
        f = STUDY / f"cells/c{n:03}/wire/request-{turn:04}.upstream.json"
        study.require(sha256_file(f) == digest, f"request drift c{n:03}")
        payload = load_json(f)
        study.require(c["system"] == "mini-coding" and payload["model"] == c["model"] == study.flint.MODEL
                      and payload["options"]["num_ctx"] == 262144 and payload["think"] is True
                      and payload["stream"] is True and not payload.get("tools") and payload["format"]["oneOf"],
                      "wrong profile or format")
        requests.append(payload)
    study.require(requests[0]["messages"] == requests[1]["messages"], "mismatched control")
    return plan, requests


def replay(request, client, path, seconds):
    call = Request(UPSTREAM + "/api/chat", data=json.dumps(request).encode(),
                   headers={"Content-Type": "application/json"})
    start = time.monotonic()
    text, tools, complete, error = [], 0, False, None
    with client.opener.open(call, timeout=seconds) as response, path.open("xb") as raw:
        for line in response:
            raw.write(line)
            event = json.loads(line)
            if event.get("error"):
                error = "glm_parse_error" if "incomplete GLM tool call" in event["error"] else "server_error"
                break
            message = event.get("message", {})
            text.append(message.get("content", ""))
            tools += len(message.get("tool_calls", []))
            complete = event.get("done") and event.get("done_reason") == "stop"
            if tools >= 128 or time.monotonic() - start > seconds:
                error = "diagnostic_stop"
                break
    action = study.repo.parse_action(study.mini.parse_mini_agent_action)("".join(text))
    valid = complete and not error and not tools and action["status"] == "valid"
    return dict(result=error or ("mini_action" if valid else "unexpected_output"),
                native_calls=tools, seconds=round(time.monotonic()-start, 2))


def worker(out, plan, requests):
    study.require(out.is_relative_to(OUT) and load_json(out / "resource-gate.json")["passed"]
                  and (out / "attempt-started.json").is_file(), "not admitted")
    client = LocalClient(10)
    profile = plan["cells"][12]["condition"]["candidate"]
    rows = []
    settings = load_json(out / "diagnostic.json")
    study.require(settings["source"] == DIGEST and settings["execute_tools"] is False
                  and settings["samples"] == [list(s) for s in SAMPLES]
                  and (settings["order"], settings["seconds"]) in [(list(range(6)), 180), ([4, 5, 3], 600)],
                  "unexpected diagnostic configuration")
    for i in settings["order"]:
        n, turn, digest = SAMPLES[i]
        payload = requests[i]
        for m in client.list_running_models()["models"]:
            study.require(m["name"] == profile["model"] and m["digest"] == profile["model_digest"]
                          and m["context_length"] == 262144, "unexpected model")
        study.smoke.memory()
        result = replay(payload, client, out / f"c{n:03}.ndjson", settings["seconds"])
        row = dict(cell=f"c{n:03}", request=turn, input_sha256=digest, **result)
        once(out / f"c{n:03}.json", row)
        rows.append(row)
        if result["result"] in ("diagnostic_stop", "server_error"):
            break
    once(out / "observations.json", {"observations": rows})


def main():
    os.umask(0o077)
    plan, requests = inputs()
    if sys.argv[1:] == ["check"]:
        print("Verified", len(requests), "frozen inputs, no model call")
        return
    if len(sys.argv) == 3 and sys.argv[1] == "worker":
        worker(Path(sys.argv[2]).resolve(), plan, requests)
        return
    study.require(sys.argv[1:] in (["run"], ["followup"]), "expected check, run or followup")
    followup = sys.argv[1] == "followup"
    OUT.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=OUT, prefix="probe-"))
    print(out, flush=True)
    once(out/"diagnostic.json", {"source": DIGEST, "samples": SAMPLES, "execute_tools": False,
                                "order": [4, 5, 3] if followup else list(range(6)),
                                "seconds": 600 if followup else 180})
    argv = [sys.executable, "-B", "-m", "scripts.flint_mini_diagnostic", "worker", str(out)]
    watch, clean = study.smoke.run_trial(out, plan, plan["cells"][12], argv)
    once(out/"watch.json", watch)
    study.require(clean and watch["cleanup_finished"] and watch["returncode"] == 0
                  and not watch["monitor_error"], "inspect isolated diagnostic")
    print(load_json(out/"observations.json"))


if __name__ == "__main__":
    main()
