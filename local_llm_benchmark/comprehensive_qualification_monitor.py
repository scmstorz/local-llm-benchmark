"""Bounded status-transport tolerance after a captured cold-load interruption.

Preserve both terminal preparations. Complete only Vibe/Lightning and
Vibe/Ornith; do not repeat any of the thirteen accepted interface probes.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import secrets
import time

from . import comprehensive_qualification_paths as paths
from .calibration_run import activity, once
from .core_comparison_report import verify_hashes
from .runner import utc_now

q = paths.q
MODULE = "local_llm_benchmark.comprehensive_qualification_monitor"
POLICY = "status-transport-unavailable-at-most60s-v1"


class StatusMonitor:
    """OS blockers remain fatal; transport unavailability has a finite window."""
    def __init__(self, *, call=activity, clock=time.monotonic):
        self.call, self.clock, self.unavailable_since, self.model = call, clock, None, None

    def __call__(self, client, model, rules):
        started = self.clock()
        if model != self.model:
            self.unavailable_since, self.model = None, model
        original_timeout = client.timeout_seconds
        if self.unavailable_since is not None:
            remaining = 60 - (started - self.unavailable_since)
            if remaining <= 0:
                raise TimeoutError("Ollama status unavailable for60s")
            client.timeout_seconds = min(original_timeout, remaining)
        try:
            value = self.call(client, model, rules, tolerate_transport=True)
        finally:
            client.timeout_seconds = original_timeout
        if value.get("metadata_transport_unavailable"):
            if self.unavailable_since is None:
                self.unavailable_since = started
            elapsed = self.clock() - self.unavailable_since
            if elapsed >= 60:
                raise TimeoutError("Ollama status unavailable for60s")
            return {**value, "monitor_policy": POLICY, "transport_unavailable_seconds": elapsed}
        self.unavailable_since = None
        return {**value, "monitor_policy": POLICY}


def prepare(directory, prior):
    directory, prior = directory.resolve(), prior.resolve()
    if directory.exists() or not directory.is_relative_to(q.ROOT / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("Fresh private monitor continuation required")
    frozen, progress = q.read(prior / "execution-frozen.json"), q.read(prior / "progress.json")
    old = paths.verify(prior, frozen["plan_sha256"])
    verify_hashes(prior, frozen["artifacts_sha256"])
    trials = progress["trials"]
    watch = q.read(prior / "trials/p08/watchdog/watchdog.json")
    cell = prior / "trials/p08"
    render = q.read(cell / "render-0001.request.json")
    if (progress["status"] != "stopped" or len(trials) != 8 or not all(t.get("qualified") for t in trials[:7])
            or watch["timed_out"] or watch.get("monitor_error", {}).get("type") != "TimeoutError"
            or render.get("_debug_render_only") is not True
            or list((cell / "wire").glob("*.upstream.json")) or list(cell.glob("resident-before-*.json"))):
        raise ValueError("Continuation covers only the observed pre-generation status-transport interruption")
    directory.mkdir(parents=True)
    (directory / "profiles.json").write_bytes((prior / "profiles.json").read_bytes())
    plan = copy.deepcopy(old)
    selected = []
    for row in old["trials"][7:]:
        row = copy.deepcopy(row)
        row.update(trial_id=f"m{len(selected)+1:02d}", nonce="QUAL-"+secrets.token_hex(12))
        selected.append(row)
    known_generations = old["continuation"]["prior_generations"] + sum(t.get("model_requests", 0) for t in trials)
    plan.update(schema_version="comprehensive-status-monitor-continuation-v1", prepared_at=utc_now(), trials=selected,
                maximum_model_requests=8, maximum_active_safety_seconds=7200, monitor_policy=POLICY,
                monitor_continuation={"prior": str(prior), "preserved_trial": "p08", "known_prior_generations": known_generations,
                    "generation_not_reached": "Only debug-render request exists; no upstream generation payload or resident-before-generation receipt. First CLI request retained.",
                    "maximum_combined_generations": known_generations+8, "owner_technical_ceiling": 45,
                    "change": "Bounded status transport outage tolerance only; OS/service blockers remain immediately fatal; same profiles and whole-trial limit."})
    for path in [Path(__file__).resolve(), q.ROOT / "tests/test_comprehensive_monitor.py", prior / "execution-frozen.json",
                 prior / "progress.json", directory / "profiles.json"]:
        plan["source_sha256"][str(path)] = q.base.sha(path)
    once(directory / "plan.json", plan)
    return {"directory": str(directory), "plan_sha256": q.base.sha(directory / "plan.json"), "new_trials": 2,
            "maximum_new_generations": 8, "known_prior_generations": known_generations,
            "maximum_combined_generations": known_generations+8}


def verify(directory, digest):
    if q.base.sha(directory / "plan.json") != digest:
        raise ValueError("Monitor continuation plan changed")
    plan = q.read(directory / "plan.json")
    if (plan["schema_version"] != "comprehensive-status-monitor-continuation-v1" or plan["monitor_policy"] != POLICY
            or {(t["model"], t["kind"]) for t in plan["trials"]} != {(m, "vibe") for m in q.NEW_MODELS[1:]}
            or len(plan["trials"]) != 2 or plan["maximum_model_requests"] != 8
            or plan["monitor_continuation"]["maximum_combined_generations"] > 45):
        raise ValueError("Monitor continuation scope changed")
    for name, expected in plan["source_sha256"].items():
        if q.base.sha(name) != expected:
            raise ValueError("Monitor continuation source changed: " + name)
    prior = Path(plan["monitor_continuation"]["prior"])
    frozen = q.read(prior / "execution-frozen.json")
    verify_hashes(prior, frozen["artifacts_sha256"])
    paths.verify(prior, frozen["plan_sha256"])
    return plan


@contextmanager
def configured():
    with paths.configured():
        previous = q.base.MODULE, q.base.verify, q.base.activity
        q.base.MODULE, q.base.verify, q.base.activity = MODULE, verify, StatusMonitor()
        try:
            yield
        finally:
            q.base.MODULE, q.base.verify, q.base.activity = previous


def aggregate(directory, latest):
    directory, latest = directory.resolve(), latest.resolve()
    if directory.exists() or not directory.is_relative_to(q.ROOT / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("Fresh private evidence directory required")
    frozen = q.read(latest / "execution-frozen.json")
    final = verify(latest, frozen["plan_sha256"])
    verify_hashes(latest, frozen["artifacts_sha256"])
    progress = q.read(latest / "progress.json")
    if progress["status"] != "complete" or len(progress["trials"]) != 2 or not all(t["qualified"] for t in progress["trials"]):
        raise ValueError("Final Vibe probes not accepted")
    cli = Path(final["monitor_continuation"]["prior"])
    original = Path(q.read(cli / "plan.json")["continuation"]["prior"])
    rows = []
    for origin, count in [(original, 6), (cli, 7), (latest, 2)]:
        for row in q.read(origin / "progress.json")["trials"][:count]:
            rows.append({**row, "origin": str(origin), "origin_trial_id": row["trial_id"]})
    if len(rows) != 15 or not all(t["qualified"] and t["backend_empty"] and t["watchdog_passed"] for t in rows):
        raise ValueError("Missing accepted cleanup/interface proof")
    plan = copy.deepcopy(final)
    plan.update(schema_version="comprehensive-accepted-evidence-v1", evidence_only_not_executed_plan=True,
                trials=rows, maximum_model_requests=45,
                preserved_failures=[{"origin": str(original), "trial_id": "t07", "kind": "relative_path_before_generation"},
                                    {"origin": str(cli), "trial_id": "p08", "kind": "status_transport_during_debug_render"}])
    for path in [latest / "execution-frozen.json", latest / "progress.json"]:
        plan["source_sha256"][str(path)] = q.base.sha(path)
    directory.mkdir(parents=True)
    once(directory / "plan.json", plan)
    once(directory / "progress.json", {"status": "complete", "evidence_only_not_execution": True, "trials": rows,
         "model_requests_total": sum(t["model_requests"] for t in rows)})
    once(directory / "execution-frozen.json", {"schema_version": "accepted-qualification-aggregate-receipt-v1",
         "evidence_only_not_execution": True, "at": utc_now(), "plan_sha256": q.base.sha(directory / "plan.json"),
         "artifacts_sha256": {name: q.base.sha(directory/name) for name in ("plan.json", "progress.json")}})
    return {"accepted_probes": 15, "requests": sum(t["model_requests"] for t in rows), "preserved_infrastructure_stops": 2}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "execute", "worker", "aggregate", "prepare-large"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--trial")
    parser.add_argument("--program", type=Path)
    args = parser.parse_args(argv)
    directory = args.directory.resolve()
    if args.command == "prepare":
        result = prepare(directory, args.prior)
    elif args.command == "aggregate":
        result = aggregate(directory, args.prior)
    elif args.command == "prepare-large":
        previous = q.verify
        q.verify = paths.verify_accepted
        try:
            result = paths.run.prepare(directory, args.program, args.prior)
        finally:
            q.verify = previous
    else:
        with configured():
            if args.command == "worker":
                return q.base.worker(directory, args.plan_sha256, args.trial)
            result = q.base.execute(directory, args.plan_sha256)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status", "complete") == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
