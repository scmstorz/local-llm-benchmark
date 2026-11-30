"""One separately frozen recovery after confirmed external embedding interference.

Never resume/relabel the terminal original study. Reuse its two technical probes,
start six fresh task attempts, preserve the interrupted attempt, and strengthen
resource admission with service registration and Mnemosyn MCP checks. No loop
that retries a failed task or selects an attempt by its answer quality.
"""
from __future__ import annotations

from contextlib import contextmanager
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from . import qwen_core_calibration as base
from .calibration_run import once
from .log_incident_smokes import _process_snapshot

ORDER = base.ORDER[2:]
SERVICES = ["local.mnemosyn.menubar", "local.localservices.chess-coach",
            "local.localservices.news-app", "local.localservices.blog-read-o-matic"]


def registered_services():
    output = subprocess.check_output(["launchctl", "list"], text=True, timeout=5)
    rows = []
    for line in output.splitlines():
        values = line.split()
        if len(values) == 3 and values[2] in SERVICES:
            rows.append({"pid": int(values[0]) if values[0].isdigit() else None,
                         "cpu_percent": 0, "elapsed": "service_registration",
                         "command": "resource-service:"+values[2]})
    return rows


def processes():
    return _process_snapshot()+registered_services()


@contextmanager
def configured():
    original = (base.ORDER, base.run_resource_gate, base.activity, base.run_bounded)
    base.ORDER = ORDER

    def gate(*args, **kwargs):
        return original[1](*args, **kwargs, process_reader=processes)

    def activity(*args, **kwargs):
        if registered_services():
            raise ValueError("A known consumer service was registered during calibration")
        return original[2](*args, **kwargs)

    def bounded(argv, *args, **kwargs):
        argv = ["local_llm_benchmark.qwen_core_calibration_recovery"
                if a == "local_llm_benchmark.qwen_core_calibration" else a for a in argv]
        return original[3](argv, *args, **kwargs)

    base.run_resource_gate, base.activity, base.run_bounded = gate, activity, bounded
    try:
        yield
    finally:
        base.ORDER, base.run_resource_gate, base.activity, base.run_bounded = original


def prepare(directory: Path, prior: Path) -> dict:
    """Prepare once, before any recovery generation; retain original raw evidence."""
    old = base.load(prior/"plan.json")
    frozen = base.load(prior/"execution-frozen.json")
    if (frozen["plan_sha256"] != base.sha(prior/"plan.json")
            or base.load(prior/"progress.json")["status"] != "stopped"):
        raise ValueError("A frozen interrupted original is required")
    for relative, digest in frozen["artifacts_sha256"].items():
        if base.sha(prior/relative) != digest:
            raise ValueError("Original evidence changed")
    for trial_id in ("t01", "t02"):
        result = base.load(prior/"trials"/trial_id/"result.json")
        if result.get("qualified") is not True:
            raise ValueError("Both original context probes must have passed")
    watch = base.load(prior/"trials/t03/watchdog/watchdog.json")
    post = base.load(prior/"trials/t03/postflight.json")
    if not watch["monitor_error"] or not any(m["name"].startswith("nomic-") for m in post["before"]["models"]):
        raise ValueError("This amendment covers the evidenced external-model interruption only")
    directory.mkdir(parents=True, exist_ok=False)
    for name in ("metadata-before.json", "tokenizer-binding.json", "render-source-review.json",
                 "tokenizer-runtime-verification.json"):
        (directory/name).write_bytes((prior/name).read_bytes())
    gate = copy.deepcopy(old["resource_gate"])
    gate["blocking_process_rules"] += [
        {"rule_id": "mnemosyn_mcp_consumer", "pattern": r"(?i)mnemosyn_mcp\.py"},
        {"rule_id": "registered_consumer_service", "pattern": r"^resource-service:"}]
    review = base.load(directory/"render-source-review.json")
    extra = [Path(name) for name in review["source_sha256"]]
    extra += [directory/"render-source-review.json", directory/"tokenizer-runtime-verification.json"]
    with configured():
        base.prepare(directory, gate, extra_source_files=extra)
    # Preserve the preparation draft; freeze accurate recovery totals separately.
    (directory/"plan.json").rename(directory/"plan.preparation-draft.json")
    plan = base.load(directory/"plan.preparation-draft.json")
    plan.update(maximum_trials=6, maximum_model_requests=36, maximum_active_safety_seconds=21600,
                qualification_output_tokens=None,
                authorization_basis="Standing owner instruction to complete the agreed medium/xhigh comparison; one explicitly documented infrastructure recovery after fixing the observed external workload. No owner approval of a new full-suite scope is claimed.",
                protocol_amendment={"kind": "single_separate_infrastructure_recovery",
                    "original_study": str(prior), "original_plan_sha256": base.sha(prior/"plan.json"),
                    "original_freeze_sha256": base.sha(prior/"execution-frozen.json"),
                    "reused_technical_probes": ["t01", "t02"],
                    "original_interrupted_attempt": "t03; excluded, never overwritten or completed",
                    "prior_generation_attempts": 3, "maximum_combined_generation_attempts": 39,
                    "extra_attempts_vs_original_maximum": 1,
                    "quality_outputs_inspected_before_amendment": False,
                    "further_automatic_recovery": False,
                    "scope": "Same six requested task/profile comparisons; no new models or tasks, no repeats after judging quality."})
    plan["source_sha256"].update({str(prior/name): digest for name, digest in frozen["artifacts_sha256"].items()})
    plan["source_sha256"][str(prior/"execution-frozen.json")] = base.sha(prior/"execution-frozen.json")
    once(directory/"plan.json", plan)
    return {"directory": str(directory), "plan_sha256": base.sha(directory/"plan.json"),
            "main_attempts": 6, "maximum_new_model_requests": 36, "maximum_combined_attempts": 39}


def main():
    with configured():
        return base.main()


if __name__ == "__main__":
    raise SystemExit(main())
