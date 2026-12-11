"""Offline counterfactual for one log-evidence amendment; never runs a model.

The original v0.5 verifier and inputs stay unchanged. A temporary copy changes
exactly one accepted evidence group. Both outcomes and all unaffected checks
are compared on the existing cohort, including outputs that still fail.
No live runner or case configuration activates this diagnostic amendment.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from local_llm_benchmark.log_incident_v05 import (
    load_log_incident_case_v05,
    verify_incident_report_v05,
)

ROOT = Path(__file__).resolve().parents[1]
AMENDMENT = Path(
    "tasks/agentic/log-incident-analysis/checkout-pool-regression/reference/"
    "auth-counterevidence-amendment-v0.1.json"
)


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


@contextmanager
def amended_checkout(repo: Path = ROOT) -> Iterator[tuple[Path, Path, str]]:
    """Materialize a hash-bound diagnostic copy, never patch shared globals."""
    rule = read(repo / AMENDMENT)
    if (
        rule["amendment_id"] != "checkout-auth-counterevidence-v0.1"
        or rule["operation"] != "append_one_accepted_evidence_group"
        or rule["hypothesis_code"] != "authentication_failure"
        or rule["evidence_group"] != ["AUTH-502", "GATE-104"]
    ):
        raise ValueError("Unreviewed amendment scope")
    for relative, expected in rule["base_sha256"].items():
        if sha(repo / relative) != expected:
            raise ValueError(f"Amendment base drift: {relative}")
    case = Path(rule["case_path"])
    loaded = load_log_incident_case_v05(repo, case)
    if loaded["case"]["case_id"] != rule["case_id"]:
        raise ValueError("Amendment case mismatch")
    truth = copy.deepcopy(loaded["ground_truth"])
    groups = truth["accepted_rejected_hypothesis_evidence_groups"][rule["hypothesis_code"]]
    if rule["evidence_group"] in groups:
        raise ValueError("Amendment already present in baseline")
    groups.append(rule["evidence_group"])
    with tempfile.TemporaryDirectory(prefix="checkout-evidence-audit-") as temporary:
        target = Path(temporary)
        paths = {repo / case}
        paths.update(loaded[k] for k in (
            "task_path", "schema_path", "normalization_path", "criteria_path",
            "ground_truth_path", "reference_report_path", "card_path", "manifest_path",
        ))
        for path in paths:
            destination = target / path.relative_to(repo)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
        shutil.copytree(loaded["fixture_root"], target / loaded["fixture_root"].relative_to(repo))
        truth_path = target / loaded["ground_truth_path"].relative_to(repo)
        truth_path.write_text(json.dumps(truth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        yield target, case, sha(truth_path)


def checks(result: dict) -> dict[str, bool]:
    return {c["check_id"]: c["passed"] for c in result["checks"]}


def verify_freeze(evaluation: Path, name: str) -> None:
    value = read(evaluation / name)
    for relative, digest in value["sha256"].items():
        if sha(evaluation / relative) != digest:
            raise ValueError(f"Frozen evaluation drift: {relative}")


def audit(evaluation: Path) -> tuple[dict, dict]:
    for name in ("intake-frozen.json", "scalar-freeze.json", "pairwise-freeze.json", "source-freeze.json"):
        verify_freeze(evaluation, name)
    delivery = read(evaluation / "delivery-freeze.json")
    for path, digest in delivery["sha256_by_absolute_private_path"].items():
        if sha(Path(path)) != digest:
            raise ValueError("Delivered study artifact drift")
    frozen_rows = read(evaluation / "assessment-private.json")["rows"]
    ledger = {r["position_id"]: r for r in read(evaluation / "effective-ledger.json")["rows"]}
    log_rows = [r for r in frozen_rows if r["family"] == "log_investigation"]
    if len(log_rows) != 72:
        raise ValueError("Expected the complete fixed 72-position log cohort")
    original_hashes: dict[str, str] = {}

    def guard(path: Path) -> None:
        original_hashes.setdefault(str(path), sha(path))
    results = []
    rule = read(ROOT / AMENDMENT)
    with amended_checkout() as (target, checkout_case, amended_truth_sha):
        for row in log_rows:
            entry = ledger[row["position_id"]]
            common = {k: row[k] for k in ("position_id", "model", "case_id", "system", "seed", "lifecycle_status")}
            completion_path = Path(entry["completion_path"])
            guard(completion_path)
            record_name = entry["result"].get("record_path")
            if not row.get("candidate_id"):
                # Preserve the missing trial; never invent a semantic score.
                results.append({**common, "replayed": False, "reason": "no_delivered_parseable_output",
                    "baseline_deterministic": row["deterministic_verified_success"],
                    "amended_deterministic": row["deterministic_verified_success"],
                    "baseline_fully_accepted": row["fully_accepted"],
                    "amended_fully_accepted": row["fully_accepted"], "changed_checks": []})
                continue
            if not record_name:
                raise ValueError("A parseable output must have its original record")
            record_path = Path(record_name)
            guard(record_path)
            record = read(record_path)
            report_path = record_path.parent / record["artifacts"]["candidate_report"]
            guard(report_path)
            report = read(report_path)
            stored = record.get("verification")
            if stored is None:
                verification_path = record_path.parent / "final-verification.json"
                guard(verification_path)
                stored = read(verification_path)
            case = Path(entry["case_path"])
            baseline = verify_incident_report_v05(ROOT, case, report)
            if checks(baseline) != checks(stored):
                raise ValueError(f"Stored baseline not reproducible: {row['position_id']}")
            amended = verify_incident_report_v05(target, case, report) if case == checkout_case else baseline
            changed = [key for key, value in checks(baseline).items() if checks(amended).get(key) != value]
            if set(changed) - {"distractor_rejection"}:
                raise ValueError("An unrelated check changed")
            outcome = record["outcome"]
            valid_trial = (
                row["lifecycle_status"] == "complete"
                and outcome["runtime_success"] is True
                and outcome["agent_termination_valid"] is True
            )
            original_det = valid_trial and baseline["semantic_verified_success"]
            revised_det = valid_trial and amended["semantic_verified_success"]
            source_pass = row["source_grounding_pass"]
            original_full = original_det and source_pass is True and row["postflight_clean"] is True
            revised_full = revised_det and source_pass is True and row["postflight_clean"] is True
            if (original_det, original_full) != (row["deterministic_verified_success"], row["fully_accepted"]):
                raise ValueError(f"Runtime/source baseline mismatch: {row['position_id']}")
            results.append({**common, "replayed": True,
                "baseline_passed_checks": baseline["essential_pass_count"],
                "amended_passed_checks": amended["essential_pass_count"],
                "changed_checks": changed,
                "baseline_deterministic": original_det, "amended_deterministic": revised_det,
                "source_grounding_pass_unchanged": source_pass,
                "baseline_fully_accepted": original_full, "amended_fully_accepted": revised_full})
    # All replay calls are read-only; verify the original files and freezes again.
    if any(sha(Path(path)) != digest for path, digest in original_hashes.items()):
        raise ValueError("An original run artifact changed during replay")
    if any(sha(ROOT / path) != digest for path, digest in rule["base_sha256"].items()):
        raise ValueError("An original verifier/task/fixture changed during replay")
    if any(sha(Path(path)) != digest for path, digest in delivery["sha256_by_absolute_private_path"].items()):
        raise ValueError("A delivered study artifact changed during replay")
    for name in ("intake-frozen.json", "scalar-freeze.json", "pairwise-freeze.json", "source-freeze.json"):
        verify_freeze(evaluation, name)
    model_rows = []
    for model in sorted({r["model"] for r in results}):
        group = [r for r in results if r["model"] == model]
        model_rows.append({"model": model, "planned": len(group), **{
            key: sum(r[key] is True for r in group)
            for key in ("baseline_deterministic", "amended_deterministic", "baseline_fully_accepted", "amended_fully_accepted")
        }})
    public = {
        "schema_version": "checkout-auth-evidence-audit-v0.1",
        "status": "offline_counterfactual_not_integrated",
        "amendment_id": rule["amendment_id"], "amendment_sha256": sha(ROOT / AMENDMENT),
        "amended_effective_truth_sha256": amended_truth_sha,
        "baseline_verifier_version": "5.0.0", "amended_verifier_code_version": "5.0.0",
        "only_truth_addition": {"authentication_failure": ["AUTH-502", "GATE-104"]},
        "source_freezes_sha256": {name: sha(evaluation / name) for name in (
            "intake-frozen.json", "scalar-freeze.json", "pairwise-freeze.json", "source-freeze.json")},
        "planned": 72, "replayed": sum(r["replayed"] for r in results),
        "unavailable": sum(not r["replayed"] for r in results),
        "only_changed_check": "distractor_rejection",
        "changed_check_positions": [r["position_id"] for r in results if r["changed_checks"]],
        "new_deterministic_pass_positions": [r["position_id"] for r in results if not r["baseline_deterministic"] and r["amended_deterministic"]],
        "new_fully_accepted_positions": [r["position_id"] for r in results if not r["baseline_fully_accepted"] and r["amended_fully_accepted"]],
        "models": model_rows, "positions": results,
        "new_model_calls": 0, "original_outputs_changed": False,
        "baseline_reproduced_for_every_available_output": True,
        "original_artifact_hashes_verified_before_and_after": True,
        "source_reviews_changed": False, "frozen_study_results_changed": False,
        "selection": "Every planned log position; same rule for all models, systems and seeds; no best-of selection.",
        "limitation": "Post-reveal amendment motivated by a known answer; diagnostic correction, not an independent prospective confirmation.",
    }
    private = {"original_paths_sha256": original_hashes, "public_result": public}
    return public, private


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--private-evidence", type=Path, required=True)
    args = parser.parse_args()
    public, private = audit(args.evaluation.resolve())
    write_new(args.output, public)
    write_new(args.private_evidence, private)
    print(json.dumps({k: public[k] for k in ("planned", "replayed", "unavailable", "changed_check_positions", "new_deterministic_pass_positions", "new_fully_accepted_positions", "models")}, indent=2))


if __name__ == "__main__":
    main()
