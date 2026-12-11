"""One never-started Ornith/Vibe probe; do not retry Lightning's format failure."""
import argparse
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import secrets

from . import comprehensive_qualification_monitor as previous
from .calibration_run import once
from .core_comparison_report import verify_hashes
from .runner import utc_now

q = previous.q
MODULE = "local_llm_benchmark.comprehensive_qualification_remaining"


def prepare(directory, prior):
    directory, prior = directory.resolve(), prior.resolve()
    if directory.exists() or not directory.is_relative_to(q.ROOT / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("New private remaining-probe directory required")
    frozen, progress = q.read(prior / "execution-frozen.json"), q.read(prior / "progress.json")
    old = previous.verify(prior, frozen["plan_sha256"])
    verify_hashes(prior, frozen["artifacts_sha256"])
    if progress["status"] != "stopped" or len(progress["trials"]) != 1 or (prior / "trials/m02").exists():
        raise ValueError("Only the genuinely unstarted final Ornith probe may continue")
    failed = progress["trials"][0]
    checks = failed.get("checks", {})
    if failed.get("qualified") is not False or checks.get("exact_final_nonce") is not False or not all(
            checks.get(key) is True for key in ("cli_returncode_zero", "tool_result_nonce_observed", "workspace_unchanged", "last_generation_stop", "owned_cli_cleanup_passed")):
        raise ValueError("Prior boundary is not the observed strict-output-only failure")
    directory.mkdir(parents=True)
    (directory / "profiles.json").write_bytes((prior / "profiles.json").read_bytes())
    plan = copy.deepcopy(old)
    trial = copy.deepcopy(old["trials"][1])
    trial.update(trial_id="o01", nonce="QUAL-"+secrets.token_hex(12))
    plan.update(schema_version="comprehensive-unstarted-ornith-vibe-v1", prepared_at=utc_now(), trials=[trial],
                maximum_model_requests=4, maximum_active_safety_seconds=3600,
                remaining_continuation={"prior": str(prior), "original_unstarted_trial": "m02",
                    "preserved_failure": "m01 Lightning/Vibe: transport and tool cycle passed; exact final nonce failed due copied line-number prefix.",
                    "model_profile_or_task_prompt_changes": None, "lightning_retried": False,
                    "known_prior_generations": old["monitor_continuation"]["known_prior_generations"] + failed["model_requests"]})
    for path in [Path(__file__).resolve(), prior / "execution-frozen.json", prior / "progress.json", directory / "profiles.json"]:
        plan["source_sha256"][str(path)] = q.base.sha(path)
    once(directory / "plan.json", plan)
    return {"directory": str(directory), "plan_sha256": q.base.sha(directory/"plan.json"), "new_trials": 1,
            "maximum_new_generations": 4, "known_prior_generations": plan["remaining_continuation"]["known_prior_generations"]}


def verify(directory, digest):
    if q.base.sha(directory/"plan.json") != digest:
        raise ValueError("Remaining probe plan changed")
    plan = q.read(directory/"plan.json")
    if (plan["schema_version"] != "comprehensive-unstarted-ornith-vibe-v1" or len(plan["trials"]) != 1
            or plan["trials"][0]["model"] != q.NEW_MODELS[2] or plan["trials"][0]["kind"] != "vibe"
            or plan["maximum_model_requests"] != 4 or plan["monitor_policy"] != previous.POLICY):
        raise ValueError("Unstarted-probe scope changed")
    for name, expected in plan["source_sha256"].items():
        if q.base.sha(name) != expected:
            raise ValueError("Remaining-probe source changed")
    prior = Path(plan["remaining_continuation"]["prior"])
    frozen = q.read(prior/"execution-frozen.json")
    verify_hashes(prior, frozen["artifacts_sha256"])
    previous.verify(prior, frozen["plan_sha256"])
    return plan


@contextmanager
def configured():
    with previous.configured():
        original = q.base.MODULE, q.base.verify
        q.base.MODULE, q.base.verify = MODULE, verify
        try:
            yield
        finally:
            q.base.MODULE, q.base.verify = original


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "execute", "worker"))
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--trial")
    args = parser.parse_args(argv)
    directory = args.directory.resolve()
    if args.command == "prepare":
        result = prepare(directory, args.prior)
    else:
        with configured():
            if args.command == "worker":
                return q.base.worker(directory, args.plan_sha256, args.trial)
            result = q.base.execute(directory, args.plan_sha256)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status", "complete") == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
