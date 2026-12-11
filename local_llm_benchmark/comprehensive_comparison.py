"""Offline preparation and conservative raw-run reuse for the six-model program.

This module has no model client or execution command. It creates a reviewable
coverage matrix, not an executable or owner-approved benchmark launch plan.
Historical controllers, prompts, scores, interruptions and receipts stay intact.
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
from collections import Counter
from pathlib import Path

from .core_comparison_report import terminal_kind, verify_generation, verify_hashes
from .core_model_profiles import binding_sha256, condition, validate_deployment
from .practical_calibration import materials
from .runner import sha256_file

ROOT = Path(__file__).resolve().parents[1]
CORE = "results/agentic-studies/profiled-core-comparison-v0.1/preparation-20261126T173838Z"
PILOT = "results/agentic-dry-runs/profile-calibration-v0.1/pilot-20261018T182422Z"
INKLING = "results/agentic-dry-runs/inkling-text-pilot-v0.1/pilot-20261124T184328Z"
QWEN = "results/agentic-dry-runs/qwen-reasoning-calibration-v0.1/recovery-20261125T174552Z"
MODELS = ("qwen3.8:27b-mlx", "gemma4:31b-mlx", "inkling-2-mini:26b-a5b-nvfp4",
          "nemotron-3.5-bolt:74b-a9b", "nemotron-3.5-lightning:30b-mlx", "ornith-1.5:35b")
SEEDS = (42, 314159)
CONTEXT = 131072
SECONDS = 3600
PRACTICAL = tuple(f"tasks/calibration/practical-profiles-v0.1/{name}/calibration-case.json"
                  for name in ("document-decision", "library-article"))


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    with Path(path).open("x") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def registry(root, metadata):
    """Retain exact old candidates; new runtime bindings need technical probes."""
    profiles = read(root / "models/core-comparison-profiles-v0.2.json")["profiles"]
    profiles += read(root / "models/offline-writing-profiles-v0.1.json")["profiles"]
    old = read(root / "models/practical-profiles-v0.1.json")["profiles"]
    for model in MODELS[-2:]:
        p = copy.deepcopy(next(p for p in old if p["model"] == model))
        p.update(profile_id=("lightning-thinking-ollama04017-comprehensive-v1" if model == MODELS[-2]
                             else "ornith15-thinking-ollama04017-comprehensive-v1"),
                 ollama_version="0.40.17", status="proposed_pending_owner_and_live_qualification")
        show = metadata["shows"][model]
        for key in ("renderer", "parser"):
            if show.get(key) is not None:
                p[key] = show[key]
        profiles.append(p)
    profiles.sort(key=lambda p: MODELS.index(p["model"]))
    if tuple(p["model"] for p in profiles) != MODELS:
        raise ValueError("Expected exactly the six selected models")
    return {"schema_version": "model-starting-profiles-v2",
            "registry_id": "comprehensive-comparison-profiles-v0.1",
            "status": "proposal_not_launch_authorization",
            "selection": "Keep established settings. Lightning/Ornith runtime migration is a proposal; metadata is not live qualification.",
            "profiles": profiles}


def catalog(root):
    core = read(root / "tasks/core-suite-v0.1.json")
    cases = copy.deepcopy(core["cases"])
    for case in cases:
        if sha256_file(root / case["case_path"]) != case["case_sha256"]:
            raise ValueError("Core case changed: " + case["case_id"])
        case["comparison_block"] = "existing_core_development_suite"
        if case["family"] == "coding":
            case["systems"] += ["mirror", "vibe"]
    for path in PRACTICAL:
        data = materials(root, path)
        cases.append({"case_id": data["case"]["case_id"], "case_path": path,
                      "case_sha256": sha256_file(root / path), "family": "practical_text",
                      "systems": ["direct-practical"], "comparison_block": "existing_calibration_material",
                      "scored_benchmark_case": False, "holdout": False,
                      "artifact_sha256": data["artifact_hashes"],
                      "messages_sha256": binding_sha256(data["messages"])})
    if len(cases) != 25 or sum(len(c["systems"]) for c in cases) != 43:
        raise ValueError("Unexpected task/system scope")
    return {"schema_version": "comprehensive-task-catalog-v1", "cases": cases,
            "core_catalog_sha256": sha256_file(root / "tasks/core-suite-v0.1.json"),
            "calibration_notice": "Two reused calibration cases remain development material, not independent holdout or a new universal score."}


def matrix(cases, profiles, registry_path):
    rows = []
    for repetition, seed in enumerate(SEEDS, 1):
        block = 0
        for case in cases:
            for system in case["systems"]:
                # Prospective order only; historical generation order is preserved.
                offset = (block + repetition - 1) % len(profiles)
                order = profiles[offset:] + profiles[:offset]
                block += 1
                for profile in order:
                    value = condition(profile["profile_id"], num_ctx=CONTEXT,
                                      num_predict=CONTEXT - 1, seed=seed, registry_path=registry_path)
                    rows.append({"position_id": f"position-{len(rows)+1:03d}", "repetition": repetition,
                                 "seed": seed, "block": block, "model": profile["model"],
                                 "profile_id": profile["profile_id"], "case_id": case["case_id"],
                                 "case_path": case["case_path"], "case_sha256": case["case_sha256"],
                                 "family": case["family"], "system": system,
                                 "comparison_block": case["comparison_block"],
                                 "condition": value, "condition_sha256": binding_sha256(value),
                                 "whole_trial_seconds": SECONDS,
                                 "output_policy": "actual_remaining_context_after_render_and_reserve",
                                 "maximum_model_requests": 1 if system in {"direct-text", "direct-practical", "direct-coding", "canonical-rollout"} else 10000,
                                 "generation_status": "new_attempt_needed",
                                 "historical_sources": [], "evaluation_status": "new_cohort_review_pending"})
    keys = {(r["model"], r["case_id"], r["system"], r["seed"]) for r in rows}
    if len(rows) != 516 or len(keys) != 516:
        raise ValueError("Duplicate or missing comparison positions")
    return rows


def compatible(row, cell, trial_seconds):
    """No partial matching on names, seed changes or success-based selection."""
    reasons = []
    for key in ("model", "case_id", "case_path", "case_sha256", "system", "maximum_model_requests"):
        if row[key] != cell[key]:
            reasons.append(key + "_differs")
    if binding_sha256(row["condition"]) != binding_sha256(cell["condition"]):
        reasons.append("condition_differs")
    if row["whole_trial_seconds"] != trial_seconds:
        reasons.append("whole_trial_seconds_differs")
    return reasons


def admit(row, source, reasons):
    if source["terminal_kind"] not in {"complete", "whole_trial_timeout", "native_request_deadline",
                                        "infrastructure_failure", "owner_censored", "resource_censored"}:
        raise ValueError("Unknown terminal kind; never assume successful completion")
    row["historical_sources"].append({**source, "incompatibilities": reasons})
    if reasons:
        return "incompatible"
    if source["terminal_kind"] in {"owner_censored", "resource_censored"}:
        row["replacement_requires_explicit_launch_plan"] = True
        return "external_censor_not_a_model_failure"
    if row["generation_status"] != "new_attempt_needed":
        raise ValueError("Multiple sources selected for one repetition")
    row.update(generation_status="reuse_raw_attempt", selected_source=source)
    return "reuse_raw_attempt"


def audit_core(root, rows, identities):
    study = root / CORE
    integrity = verify_generation(study)
    plan = read(study / "plan.json")
    if identities != read(study / "cli-identities.json"):
        raise ValueError("Installed harness identity differs; prepare a separate condition")
    closeout = read(root / "reports/core-profile-comparison-generation-v0.1.json")
    index = {(r["model"], r["case_id"], r["system"], r["seed"]): r for r in rows}
    decisions = []
    allowed_plans = {sha256_file(study / f) for f in ("plan.json", "transport-amendment-v0.2.json")}
    for cell in plan["cells"]:
        cid = cell["cell_id"]
        directory = study / "cells" / cid
        freeze = read(directory / "cell-frozen.json")
        if freeze["plan_sha256"] not in allowed_plans:
            raise ValueError("Unknown historical cell binding")
        if freeze["artifacts_sha256"].get("completion.json") != sha256_file(directory / "completion.json"):
            raise ValueError("Unbound historical completion")
        completion = read(directory / "completion.json")
        kind = terminal_kind(cid, completion["result"]["status"], closeout)
        source = {"root": CORE, "cell_id": cid, "terminal_kind": kind,
                  "raw_status": completion["result"]["status"],
                  "cell_freeze_sha256": sha256_file(directory / "cell-frozen.json"),
                  "historical_plan_sha256": freeze["plan_sha256"],
                  "scores_imported": False, "generation_order": cell["block"]}
        row = index[(cell["model"], cell["case_id"], cell["system"], cell["condition"]["limits"]["seed"])]
        reasons = compatible(row, cell, plan["trial_seconds"])
        decision = admit(row, source, reasons)
        decisions.append({**source, "position_id": row["position_id"], "decision": decision,
                          "incompatibilities": reasons})
    return {"root": CORE, "integrity": integrity, "decisions": decisions,
            "policy_equivalence": "Mirror amendment changed prospective stop/classification only, not native 600s behavior, payloads, tools, context or trial limit. Original055 remains infrastructure_failure;071 remains task_limit. No retrospective rescoring.",
            "timing_stratum": "Historical three-model order/epochs; do not claim simultaneous randomized six-model latency measurements."}


def audit_practical(root, profiles):
    audits = []
    selected = {p["model"]: p for p in profiles}
    for origin in (PILOT, INKLING):
        directory = root / origin
        plan, frozen = read(directory / "plan.json"), read(directory / "execution-frozen.json")
        if frozen["plan_sha256"] != sha256_file(directory / "plan.json"):
            raise ValueError("Practical pilot plan changed")
        hashes = frozen.get("unit_files")
        if hashes is None:
            hashes = {f"units/{uid}/{name}": digest for uid, files in frozen["units"].items()
                      for name, digest in files.items()}
        verify_hashes(directory, hashes)
        units = []
        for unit in sorted((directory / "units").iterdir()):
            if not unit.is_dir():
                continue
            request, meta = read(unit / "request.native.json"), read(unit / "deployment-metadata.json")
            record = read(unit / "record.json")
            profile = selected[request["model"]]
            budget = plan.get("budget_seconds", plan.get("per_answer_seconds"))
            reasons = []
            if meta["runtime"]["version"] != profile["ollama_version"]:
                reasons.append("runtime_differs")
            if meta["tag"]["digest"] != profile["model_digest"]:
                reasons.append("model_artifact_differs")
            if type(request["think"]) is not type(profile["think"]) or request["think"] != profile["think"]:
                reasons.append("thinking_differs")
            if request["options"]["num_ctx"] != CONTEXT:
                reasons.append("context_differs")
            if request["options"]["num_predict"] != CONTEXT - 1:
                reasons.append("fixed_output_limit_differs")
            if budget != SECONDS:
                reasons.append("whole_trial_seconds_differs")
            if not reasons:
                raise ValueError("Potential practical match requires a full new reuse adapter, not automatic rejection")
            units.append({"unit_id": unit.name, "case_id": record["case_id"], "model": request["model"],
                          "seed": request["options"]["seed"], "decision": "incompatible",
                          "incompatibilities": reasons, "request_sha256": sha256_file(unit / "request.native.json"),
                          "answer_sha256": sha256_file(unit / "answer.md")})
        audits.append({"root": origin, "verified_frozen_unit_artifacts": len(hashes), "units": units})
    return audits


def audit_other_history(root):
    """Exclude older profiles without pretending to revalidate every raw file."""
    legacy = {}
    for path in ("reports/core-first-comparison-20261017.json", "reports/core-ornith-extension-20261017.json"):
        report = read(root / path)
        if report["runtime"]["version"] == "0.40.17":
            raise ValueError("Legacy report now needs per-condition audit")
        for row in report["cells"]:
            key = row["record_sha256"]
            legacy.setdefault(key, {"record_sha256": key, "case_id": row["case_id"], "model": row["model"],
                                    "system": row["system"], "decision": "incompatible", "references": [],
                                    "incompatibilities": ["runtime_differs", "legacy_profile_and_budgets"]})["references"].append(
                                        {"report": path, "cell_id": row["cell_id"]})
    qpath = root / QWEN
    qplan, qfreeze = read(qpath / "plan.json"), read(qpath / "execution-frozen.json")
    if qfreeze["plan_sha256"] != sha256_file(qpath / "plan.json"):
        raise ValueError("Qwen calibration plan changed")
    verify_hashes(qpath, qfreeze["artifacts_sha256"])
    calibration = [{"root": QWEN, "trial_id": t["trial_id"], "case_path": t["case_path"],
                    "think": t["think"], "seed": t["condition"]["limits"]["seed"],
                    "decision": "profile_selection_only_not_an_additional_repeat",
                    "reason": "Different medium control or duplicate seed42. Prefer the predesignated full core cohort, irrespective of scores; tool calibration also has a16-request cap."}
                   for t in qplan["trials"]]
    confirmation = []
    for path in sorted((root / "results/quality-stochasticity/core-confirmation-20261017T183336Z/runs").glob("*/run.json")):
        record = read(path)
        if record["deployment"]["ollama_version"] == "0.40.17":
            raise ValueError("Confirmation run needs full condition audit")
        confirmation.append({"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path),
                             "run_id": record["run_id"], "decision": "incompatible",
                             "incompatibilities": ["runtime_differs", "legacy_profile_and_budgets"]})
    inventory = []
    for path in sorted((root / "results").glob("**/plan.json")):
        relative = path.relative_to(root).as_posix()
        if "source-snapshot/" in relative:
            continue
        if any(relative.startswith(p + "/") for p in (CORE, PILOT, INKLING, QWEN)):
            continue
        if "/comprehensive-comparison-v0.1/" in relative:
            continue
        if "offline-writing-workflow" in relative:
            reason = "different_workflow_task_and_prompts_or_offline_fixture"
        elif "qualification" in relative or "external-cli" in relative or "runtime-readiness" in relative:
            reason = "interface_probe_or_legacy_readiness_not_a_program_task"
        elif "qwen-reasoning-calibration" in relative:
            reason = "superseded_calibration_preparation_not_an_additional_repeat"
        elif "/core-suites/" in relative:
            reason = "legacy_cohort_excluded_above_by_runtime"
        elif "/quality-stochasticity/" in relative:
            reason = "legacy_confirmation_excluded_above_by_runtime"
        else:
            raise ValueError("Unreviewed historical plan: " + relative)
        inventory.append({"path": relative, "sha256": sha256_file(path), "exclusion": reason})
    return {"legacy_unique_records": list(legacy.values()), "legacy_proof_scope": "Report metadata suffices to reject runtime mismatch; no claim of complete legacy raw-source verification.",
            "qwen_profile_selection": calibration, "qwen_frozen_artifacts_verified": len(qfreeze["artifacts_sha256"]),
            "legacy_confirmation_run_records": confirmation,
            "other_plan_inventory": inventory,
            "inventory_limit": "Enumerates current results/**/plan.json, excluding source snapshots and this preparation. Historical report-only text sweeps are not admitted without raw condition proof."}


def prepare(root, directory, metadata_path, identities_path):
    root, directory = root.resolve(), directory.resolve()
    if directory.exists() or not directory.is_relative_to(root / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("Use a new private comprehensive-comparison preparation directory")
    metadata, identities = read(metadata_path), read(identities_path)
    profiles, cases = registry(root, metadata), catalog(root)
    directory.mkdir(parents=True)
    save(directory / "profiles.json", profiles)
    save(directory / "catalog.json", cases)
    validations = []
    for profile in profiles["profiles"]:
        value = condition(profile["profile_id"], num_ctx=CONTEXT, num_predict=CONTEXT - 1,
                          seed=42, registry_path=directory / "profiles.json")
        tag = next(t for t in metadata["tags"]["models"] if t["name"] == profile["model"])
        validations.append({"model": profile["model"], **validate_deployment(value, tag=tag,
                           runtime=metadata["version"], show=metadata["shows"][profile["model"]],
                           registry_path=directory / "profiles.json"), "live_qualification": "not_established_by_metadata"})
    rows = matrix(cases["cases"], profiles["profiles"], directory / "profiles.json")
    audit = {"core": audit_core(root, rows, identities), "practical": audit_practical(root, profiles["profiles"]),
             "other_history": audit_other_history(root)}
    totals = Counter(r["generation_status"] for r in rows)
    per_model = [{"model": model, "positions": sum(r["model"] == model for r in rows),
                  **dict(Counter(r["generation_status"] for r in rows if r["model"] == model))} for model in MODELS]
    result = {"schema_version": "comprehensive-comparison-preparation-v1", "execution_authorized": False,
              "status": "coverage_and_reuse_audited_not_executable_launch_plan", "distinct_tasks": 25,
              "task_system_combinations_per_model": 43, "repetitions": 2, "seeds": list(SEEDS),
              "positions": len(rows), "counts": dict(totals), "per_model": per_model,
              "external_censors_preserved": sum(bool(r.get("replacement_requires_explicit_launch_plan")) for r in rows),
              "existing_scores_imported": False, "model_requests": 0,
              "remaining_work": ["Joint profile and replacement-attempt review", "Offline six-profile controller/adapter integration and meaningful safety checks",
                                 "Bounded current-runtime tool/history/context qualification for Gemma, Lightning and Ornith",
                                 "Freeze executable plan and review exact count before any large run"],
              "evaluation": "Retain old scores. Freeze one common cohort protocol before new generations; map all eligible raw answers into a new masked review, with family-specific existing rubrics, separate source checks, readability, reliability and latency. No pooled universal ranking.",
              "schedule": "First finish all missing seed42 positions, then seed314159. Historical order stays recorded. Runtime comparisons stratify old/new epochs; seeds do not guarantee reproducibility across models or autonomous trajectories.",
              "censor_policy": "Six old external interruptions remain visible and unscored. Six new independently identified attempts are proposed under a future explicit plan, never silent overwrites or resumes of original cells.",
              "runtime_limits": {"context_tokens_per_request": CONTEXT, "whole_trial_seconds": SECONDS,
                                 "aggregate_token_cap": None, "output": "actual remaining context", "automatic_retries": False,
                                 "mirror_native_request_seconds": 600, "emergency_request_ceiling": 10000, "emergency_controller_steps": 20000}}
    save(directory / "metadata-validation.json", validations)
    save(directory / "reuse-audit.json", audit)
    save(directory / "matrix.json", {"schema_version": "comprehensive-comparison-matrix-v1", "positions": rows})
    save(directory / "summary.json", result)
    fields = ["position_id", "repetition", "seed", "model", "case_id", "family", "system", "generation_status"]
    with (directory / "matrix.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    sources = {str(p): sha256_file(p) for p in (metadata_path, identities_path, Path(__file__).resolve(),
               root / "models/core-comparison-profiles-v0.2.json", root / "models/offline-writing-profiles-v0.1.json",
               root / "models/practical-profiles-v0.1.json", root / "tasks/core-suite-v0.1.json")}
    save(directory / "preparation-frozen.json", {"status": "preparation_only_not_execution_authorization",
         "inputs_sha256": sources, "artifacts_sha256": {p.name: sha256_file(p) for p in sorted(directory.iterdir()) if p.is_file()}})
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--metadata", required=True, type=Path)
    parser.add_argument("--identities", required=True, type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(prepare(ROOT, args.output, args.metadata, args.identities), indent=2))


if __name__ == "__main__":
    main()
