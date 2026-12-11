"""Preserved zero-request path failure; absolute-path CLI continuation only.

No successful probe is repeated. The original source and failed fixture remain
frozen. At most36 additional requests plus9 previous requests stay within45.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import secrets

from . import comprehensive_qualification as q
from . import comprehensive_run as run
from .calibration_run import once
from .core_comparison_report import verify_hashes
from .runner import utc_now

MODULE = "local_llm_benchmark.comprehensive_qualification_paths"


def prepare(directory, prior):
    directory, prior = directory.resolve(), prior.resolve()
    if directory.exists() or not directory.is_relative_to(q.ROOT / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("Fresh private continuation directory required")
    frozen, progress = q.read(prior / "execution-frozen.json"), q.read(prior / "progress.json")
    old = q.verify(prior, frozen["plan_sha256"])
    verify_hashes(prior, frozen["artifacts_sha256"])
    trials = progress["trials"]
    if (progress["status"] != "stopped" or len(trials) != 7
            or not all(t.get("qualified") for t in trials[:6])
            or trials[-1].get("model_requests") != 0 or trials[-1].get("wire_requests") != 0
            or trials[-1].get("error", {}).get("type") != "RunnerError"
            or not trials[-1]["error"]["message"].startswith("Seatbelt paths must be absolute single-line paths:")):
        raise ValueError("Only the observed pre-generation absolute-path failure is covered")
    directory.mkdir(parents=True)
    (directory / "profiles.json").write_bytes((prior / "profiles.json").read_bytes())
    plan = copy.deepcopy(old)
    selected = []
    for source in old["trials"][6:]:
        trial = copy.deepcopy(source)
        trial.update(trial_id=f"p{len(selected)+1:02d}", nonce="QUAL-" + secrets.token_hex(12))
        selected.append(trial)
    previous_requests = sum(t["model_requests"] for t in trials)
    plan.update(schema_version="comprehensive-absolute-path-continuation-v1", prepared_at=utc_now(), trials=selected,
                maximum_model_requests=36, maximum_active_safety_seconds=9*3600,
                continuation={"prior": str(prior), "prior_freeze_sha256": q.base.sha(prior / "execution-frozen.json"),
                              "prior_generations": previous_requests, "maximum_combined_generations": previous_requests+36,
                              "preserved_failure": "t07 Pi/Gemma rejected relative sandbox paths before any model request",
                              "change": "Resolve all CLI entry-point directories absolutely. Same profiles, task prompt, tools, controls, bounds and isolation; fresh nonce fixtures.",
                              "reuse": "Six successful parity/Mini probes retained, never repeated. This is a separate technical continuation, not a rescore."})
    sources = plan["source_sha256"]
    for path in [Path(__file__).resolve(), prior / "execution-frozen.json", prior / "progress.json", directory / "profiles.json",
                 q.ROOT / "tests/test_comprehensive_paths.py"]:
        sources[str(path)] = q.base.sha(path)
    once(directory / "plan.json", plan)
    return {"directory": str(directory), "plan_sha256": q.base.sha(directory / "plan.json"),
            "new_trials": 9, "maximum_new_generations": 36, "previous_generations": previous_requests,
            "maximum_combined_generations": previous_requests+36}


def verify(directory, digest):
    directory = directory.resolve()
    if q.base.sha(directory / "plan.json") != digest:
        raise ValueError("Absolute-path continuation plan changed")
    plan = q.read(directory / "plan.json")
    expected = {(m, kind) for m in q.NEW_MODELS for kind in ("pi", "mirror", "vibe")}
    if (plan["schema_version"] != "comprehensive-absolute-path-continuation-v1"
            or len(plan["trials"]) != 9 or {(t["model"], t["kind"]) for t in plan["trials"]} != expected
            or plan["maximum_model_requests"] != 36 or plan["continuation"]["maximum_combined_generations"] != 45
            or plan["python_version"] != q.sys.version or plan["trial_seconds"] != 3600):
        raise ValueError("Absolute-path continuation scope drift")
    for path, digest in plan["source_sha256"].items():
        if q.base.sha(path) != digest:
            raise ValueError("Continuation dependency changed: " + path)
    prior = Path(plan["continuation"]["prior"])
    frozen = q.read(prior / "execution-frozen.json")
    verify_hashes(prior, frozen["artifacts_sha256"])
    q.verify(prior, frozen["plan_sha256"])
    return plan


@contextmanager
def configured():
    with q.configured():
        previous = q.base.MODULE, q.base.verify
        q.base.MODULE, q.base.verify = MODULE, verify
        try:
            yield
        finally:
            q.base.MODULE, q.base.verify = previous


def accepted_evidence(directory, continuation):
    """Explicit aggregate receipt with original provenance, never an executed plan."""
    directory, continuation = directory.resolve(), continuation.resolve()
    if directory.exists() or not directory.is_relative_to(q.ROOT / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("New private evidence directory required")
    frozen = q.read(continuation / "execution-frozen.json")
    current = verify(continuation, frozen["plan_sha256"])
    verify_hashes(continuation, frozen["artifacts_sha256"])
    latest = q.read(continuation / "progress.json")
    if latest["status"] != "complete" or len(latest["trials"]) != 9 or not all(t["qualified"] for t in latest["trials"]):
        raise ValueError("CLI continuation not fully successful")
    prior = Path(current["continuation"]["prior"])
    original = q.read(prior / "progress.json")
    rows = [{**t, "origin": str(prior), "origin_trial_id": t["trial_id"]} for t in original["trials"][:6]]
    rows += [{**t, "origin": str(continuation), "origin_trial_id": t["trial_id"]} for t in latest["trials"]]
    if len(rows) != 15 or not all(t["qualified"] and t["backend_empty"] and t["watchdog_passed"] for t in rows):
        raise ValueError("Missing accepted boundary or cleanup proof")
    directory.mkdir(parents=True)
    plan = copy.deepcopy(current)
    plan.update(schema_version="comprehensive-accepted-evidence-v1", evidence_only_not_executed_plan=True,
                trials=rows, maximum_model_requests=45,
                discarded_failure_preserved={"origin": str(prior), "trial_id": "t07", "model_requests": 0})
    for path in [continuation / "execution-frozen.json", continuation / "progress.json"]:
        plan["source_sha256"][str(path)] = q.base.sha(path)
    once(directory / "plan.json", plan)
    once(directory / "progress.json", {"status": "complete", "evidence_only_not_execution": True, "trials": rows,
         "model_requests_total": sum(t["model_requests"] for t in rows)})
    once(directory / "execution-frozen.json", {"schema_version": "accepted-qualification-aggregate-receipt-v1",
         "evidence_only_not_execution": True, "at": utc_now(), "plan_sha256": q.base.sha(directory / "plan.json"),
         "artifacts_sha256": {name: q.base.sha(directory / name) for name in ("plan.json", "progress.json")}})
    return {"directory": str(directory), "accepted_probes": 15, "requests": sum(t["model_requests"] for t in rows),
            "preserved_pre_generation_failures": 1}


def verify_accepted(directory, digest):
    if q.base.sha(directory / "plan.json") != digest:
        raise ValueError("Accepted-evidence aggregate changed")
    plan = q.read(directory / "plan.json")
    if plan.get("schema_version") != "comprehensive-accepted-evidence-v1" or plan.get("evidence_only_not_executed_plan") is not True:
        raise ValueError("Not an accepted-evidence aggregate")
    for path, expected in plan["source_sha256"].items():
        if q.base.sha(path) != expected:
            raise ValueError("Accepted-evidence source changed")
    return plan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "execute", "worker", "aggregate", "prepare-large"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--trial")
    parser.add_argument("--program", type=Path)
    args = parser.parse_args(argv)
    # Resolve at the boundary, before any sandbox or delegated subprocess sees it.
    directory = args.directory.resolve()
    if args.command == "prepare":
        result = prepare(directory, args.prior)
    elif args.command == "aggregate":
        result = accepted_evidence(directory, args.prior)
    elif args.command == "prepare-large":
        original = q.verify
        q.verify = verify_accepted
        try:
            result = run.prepare(directory, args.program, args.prior)
        finally:
            q.verify = original
    else:
        with configured():
            if args.command == "worker":
                return q.base.worker(directory, args.plan_sha256, args.trial)
            result = q.base.execute(directory, args.plan_sha256)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status", "complete") == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
