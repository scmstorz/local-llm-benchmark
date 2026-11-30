"""Aggregate the frozen cohort only after all masked assessments are frozen."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from .core_comparison_evaluation import read, write_new
from .runner import sha256_file, utc_now


def verify_hashes(root: Path, hashes: dict[str, str]) -> None:
    for name, digest in hashes.items():
        path = (root / name).resolve()
        if root.resolve() not in path.parents or sha256_file(path) != digest:
            raise ValueError(f"Changed or escaping input: {name}")


def validate_score_arithmetic(result: dict, card: dict) -> None:
    """Check score construction independently of the prose/schema validator."""
    writing = "score_construction" in card
    rules = card["score_construction"] if writing else card["rubric"]
    multipliers = {"full": 1, "partial": 0.5, "missing": 0, "contradicted": 0}
    summary = result["score_summary"]
    first_name = "evidence_assessments" if writing else "fact_assessments"
    first_items = card["evidence_requirements"] if writing else card["key_facts"]
    second_name = "personal_thought_assessments" if writing else "idea_assessments"
    second_items = [{"id": f"T0{i}", "weight": 5} for i in range(1, 4)] if writing else card["key_ideas"]
    totals = []
    for name, items in [(first_name, first_items), (second_name, second_items)]:
        assessments = result[name]
        if len({a["id"] for a in assessments}) != len(items) or {a["id"] for a in assessments} != {a["id"] for a in items}:
            raise ValueError("Coverage item identity mismatch")
        by_id = {a["id"]: a for a in assessments}
        totals.append(sum(item["weight"] * multipliers[by_id[item["id"]]["status"]] for item in items))
    coverage_names = ("evidence_coverage", "personal_thought_integration") if writing else ("key_fact_coverage", "key_idea_coverage")
    if any(summary[key] != total for key, total in zip(coverage_names, totals)):
        raise ValueError("Coverage arithmetic changed")
    raw = sum(totals) + sum(result["dimension_scores"].values())
    if raw != summary["raw_total"]:
        raise ValueError("Raw score arithmetic changed")
    checks = result["deterministic_checks"]
    conditions = {"empty_output": not checks["nonempty"],
                  "output_language_not_german": not checks["language_pass"],
                  f"word_count_above_{checks['maximum_words']}": not checks["maximum_words_pass"],
                  "generation_truncated_at_token_limit": not checks["generation_complete"],
                  "reasoning_markup_in_candidate_output": not checks["reasoning_markup_absent"]}
    if writing:
        conditions["technical_location_labels_in_output"] = not checks["source_location_labels_absent"]
    expected_caps = {name for name, applies in conditions.items() if applies}
    cap = 100
    for name in expected_caps:
        rule = rules["hard_constraints"][name]
        cap = min(cap, rule.get("final_score", rule.get("final_score_cap", 100)))
        for field in ("compression", "compression_format"):
            if field + "_score" in rule and result["dimension_scores"][field] != rule[field + "_score"]:
                raise ValueError("Required format deduction missing")
    critical = sum(error["severity"] == "critical" for error in result["errors"])
    if critical:
        name = "one_critical_error" if critical == 1 else "two_or_more_critical_errors"
        expected_caps.add(name)
        rule = rules["critical_error_caps"][name]
        accuracy = "factual_epistemic_accuracy" if writing else "factual_accuracy"
        if result["dimension_scores"][accuracy] > rule[accuracy + "_cap"]:
            raise ValueError("Critical error accuracy cap missing")
        cap = min(cap, rule["final_score_cap"])
    if set(summary["caps_applied"]) != expected_caps or summary["final_total"] != min(raw, cap):
        raise ValueError("Final score/caps arithmetic changed")


def verified_review_inputs(evaluation: Path):
    intake = read(evaluation / "intake-frozen.json")
    verify_hashes(evaluation, intake["sha256"])
    state = read(evaluation / "evaluation-v0.2/state.json")
    if state["phase"] != "pairwise_frozen":
        raise ValueError("All scalar and pairwise judgments must be frozen")
    for record in state["artifacts"].values():
        verify_hashes(evaluation / "evaluation-v0.2", {record["path"]: record["sha256"]})
    supplemental = read(evaluation / "supplemental-freeze.json")
    verify_hashes(evaluation, supplemental["results_sha256"])
    if supplemental["candidate_count"] != 29 or supplemental["mapping_opened"] is not False:
        raise ValueError("Incomplete or unmasked supplemental review")
    for key, filename in [("source_intake_sha256", "intake-frozen.json"),
                          ("scalar_freeze_sha256", "evaluation-v0.2/scalar-freeze.json"),
                          ("pairwise_freeze_sha256", "evaluation-v0.2/pairwise-freeze.json")]:
        if sha256_file(evaluation / filename) != supplemental[key]:
            raise ValueError(f"Review dependency changed: {filename}")
    scalar = read(evaluation / "evaluation-v0.2/scalar-freeze.json")
    if len(scalar["candidate_results"]) != 44:
        raise ValueError("Incomplete scalar cohort")
    for entry in scalar["candidate_results"]:
        bundle = evaluation / "judge-bundles" / entry["case_alias"]
        card = read(next((bundle / "tasks").rglob("benchmark-card.json")))
        validate_score_arithmetic(entry["result"], card)
    return scalar, supplemental


def terminal_kind(cell_id: str, raw_status: str, closeout: dict) -> str:
    for key, kind in [("owner_interrupted", "owner_censored"),
                      ("resource_interrupted", "resource_censored"),
                      ("whole_trial_timeouts", "whole_trial_timeout"),
                      ("known_local_native_deadline", "native_request_deadline"),
                      ("infrastructure_failures", "infrastructure_failure")]:
        if cell_id in closeout[key]:
            return kind
    if raw_status != "complete":
        raise ValueError(f"Unclassified terminal cell: {cell_id}")
    return "complete"


def verify_generation(study: Path) -> dict:
    plan = read(study / "plan.json")
    amendment = read(study / "transport-amendment-v0.2.json")
    for inputs in (plan["source_sha256"], amendment["source_sha256"]):
        for path, expected in inputs.items():
            if sha256_file(Path(path)) != expected:
                raise ValueError(f"Generation source changed: {path}")
    epochs = sorted((study / "executions").glob("epoch-*/execution-frozen.json"))
    if len(epochs) != 9:
        raise ValueError("Expected nine frozen execution epochs")
    count = 0
    for path in epochs:
        artifacts = read(path)["artifacts_sha256"]
        verify_hashes(study, artifacts)
        count += len(artifacts)
    return {"epochs": len(epochs), "epoch_artifact_hashes": count,
            "original_source_bindings": len(plan["source_sha256"]),
            "amendment_source_bindings": len(amendment["source_sha256"])}


def group_summary(rows: list[dict]) -> dict:
    eligible = [r for r in rows if not r["terminal_kind"].endswith("censored")]
    completed = [r for r in eligible if r["terminal_kind"] == "complete"]
    times = [r["trial_wall_seconds"] for r in completed if r["trial_wall_seconds"] is not None]
    return {
        "planned": len(rows), "uncensored_attempts": len(eligible),
        "terminal_counts": dict(Counter(r["terminal_kind"] for r in rows)),
        "regular_completions": len(completed),
        "artifact_test_passes": sum(r["artifact_test_pass"] is True for r in eligible),
        "deterministic_acceptances": sum(r["deterministic_acceptance"] is True for r in eligible),
        "fully_accepted": sum(r["fully_accepted"] is True for r in eligible),
        "source_review_passes": sum(r["source_grounding_pass"] is True for r in eligible),
        "source_reviews": sum(r["source_grounding_pass"] is not None for r in eligible),
        "completed_trial_time_n": len(times),
        "completed_trial_time_median_seconds": statistics.median(times) if times else None,
        "completed_trial_time_max_seconds": max(times) if times else None,
        "latency_excludes_failures_and_censoring": True,
    }


def aggregate(repo: Path, study: Path, evaluation: Path) -> dict:
    scalar, supplemental = verified_review_inputs(evaluation)
    generation_integrity = verify_generation(study)
    reveal_path = evaluation / "analytical-reveal.json"
    if not reveal_path.exists():
        write_new(reveal_path, {"revealed_at": utc_now(),
            "all_judgments_precede_mapping": True,
            "scalar_freeze_sha256": sha256_file(evaluation / "evaluation-v0.2/scalar-freeze.json"),
            "pairwise_freeze_sha256": sha256_file(evaluation / "evaluation-v0.2/pairwise-freeze.json"),
            "supplemental_freeze_sha256": sha256_file(evaluation / "supplemental-freeze.json"),
            "private_map_sha256": sha256_file(evaluation / "private-map.json")})
    else:
        reveal = read(reveal_path)
        if reveal["private_map_sha256"] != sha256_file(evaluation / "private-map.json"):
            raise ValueError("Mapping changed since reveal")
    mapping = read(evaluation / "private-map.json")
    by_cell = {entry["cell_id"]: cid for cid, entry in mapping.items()}
    scores = {entry["candidate_id"]: entry["result"] for entry in scalar["candidate_results"]}
    reviews = {read(evaluation / path)["candidate_id"]: read(evaluation / path)
               for path in supplemental["results_sha256"]}
    closeout = read(repo / "reports/core-profile-comparison-generation-v0.1.json")
    rows = []
    for cell in read(study / "plan.json")["cells"]:
        completion = read(study / "cells" / cell["cell_id"] / "completion.json")
        result = completion["result"]
        kind = terminal_kind(cell["cell_id"], result["status"], closeout)
        record = read(Path(result["record_path"])) if result.get("record_path") else {}
        kernel = result.get("kernel_result", {})
        verification = record.get("verification")
        if verification is None and result.get("record_path"):
            verify_path = Path(result["record_path"]).parent / "verification.json"
            verification = read(verify_path) if verify_path.exists() else {}
        verification = verification or {}
        cid = by_cell.get(cell["cell_id"])
        score = scores.get(cid)
        review = reviews.get(cid)
        accepted = kind == "complete" and result.get("deterministic_verified_success") is True
        source_pass = review["material_grounding_pass"] if review else None
        formal = result.get("formal_checks")
        outcome = record.get("outcome") or {}
        runtime = outcome.get("runtime_success", (record.get("execution") or {}).get("runtime_success"))
        row = {**{key: cell[key] for key in ("cell_id", "case_id", "family", "system", "model")},
            "run_id": record.get("run_id"), "raw_status": result["status"], "terminal_kind": kind,
            "candidate_id": cid, "trial_wall_seconds": (completion.get("watchdog") or {}).get("elapsed_seconds"),
            "artifact_test_pass": verification.get("verified_success") if cell["family"] == "coding" else None,
            "runtime_success": runtime,
            "strict_transport_compliance": outcome.get("strict_transport_compliance"),
            "output_status": outcome.get("output_status"),
            "deterministic_acceptance": accepted if cell["system"] != "direct-text" else None,
            "source_grounding_pass": source_pass,
            "fully_accepted": (accepted and source_pass is True) if review else accepted if cell["family"] == "coding" else None,
            "quality_score": score["score_summary"]["final_total"] if score else None,
            "raw_quality_score": score["score_summary"]["raw_total"] if score else None,
            "quality_verdict": score["verdict"] if score else None,
            "quality_caps": score["score_summary"]["caps_applied"] if score else [],
            "dimension_scores": score["dimension_scores"] if score else None,
            "word_count": formal["word_count"] if formal else None,
            "failed_checks": [c["check_id"] for c in verification.get("checks", []) if not c["passed"]],
            "verification_failure": verification.get("failure_code") or (record.get("outcome") or {}).get("failure_code"),
            "model_requests": result.get("model_requests"),
            "usage": result.get("usage"),
            "partial_usage_unknown": result.get("partial_usage_unknown", False) or result.get("usage") is None or any(x is None for x in (result.get("usage") or [])),
            "source_findings": review["findings"] if review else [],
        }
        # Preserve unavailable judgments as null, including schema/transport failures.
        if not review and cell["family"] != "coding":
            row["fully_accepted"] = None
        if kind.endswith("censored"):
            row["deterministic_acceptance"] = None
            row["fully_accepted"] = None
        rows.append(row)
    family_groups = defaultdict(list)
    quality_groups = defaultdict(list)
    for row in rows:
        family_groups[(row["family"], row["system"], row["model"])].append(row)
        if row["quality_score"] is not None:
            quality_groups[(row["family"], row["model"])].append(row)
    quality = []
    for (family, model), group in sorted(quality_groups.items()):
        complete_cases = {r["case_id"] for r in group}
        for (other_family, _), other_group in quality_groups.items():
            if family == other_family:
                complete_cases &= {r["case_id"] for r in other_group}
        matched = [r for r in group if r["case_id"] in complete_cases]
        quality.append({"family": family, "model": model, "n": len(group),
            "score_mean": statistics.fmean(r["quality_score"] for r in group),
            "raw_score_mean": statistics.fmean(r["raw_quality_score"] for r in group),
            "matched_cases": sorted(complete_cases), "matched_n": len(matched),
            "matched_score_mean": statistics.fmean(r["quality_score"] for r in matched),
            "matched_raw_score_mean": statistics.fmean(r["raw_quality_score"] for r in matched),
            "matched_median_wall_seconds": statistics.median(r["trial_wall_seconds"] for r in matched),
            "verdict_counts": dict(Counter(r["quality_verdict"] for r in group)),
            "capped_answers": sum(bool(r["quality_caps"]) for r in group),
            "median_wall_seconds": statistics.median(r["trial_wall_seconds"] for r in group),
        })
    return {"schema_version": "profiled-core-assessment-v0.1", "assessed_at": utc_now(),
        "generation_plan_sha256": sha256_file(study / "plan.json"),
        "generation_integrity_rechecked": generation_integrity,
        "evaluation_dir": str(evaluation.resolve().relative_to(repo.resolve())),
        "method": {"single_seed_per_cell": True, "seed": 42, "paid_judge_api": False,
                   "independent_fully_blinded_judge": False, "judgments_before_unmasking": True,
                   "missing_answers_are_not_zero_quality": True, "universal_pooled_score": False},
        "quality_by_family_model": quality,
        "execution_by_family_system_model": [{"family": family, "system": system, "model": model,
            **group_summary(group)} for (family, system, model), group in sorted(family_groups.items())],
        "cells": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("evaluation", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    value = aggregate(Path.cwd(), args.study, args.evaluation)
    write_new(args.output, value)
    print(json.dumps({"quality": value["quality_by_family_model"], "cells": len(value["cells"])}, indent=2))


if __name__ == "__main__":
    main()
