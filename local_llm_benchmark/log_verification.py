"""Opt-in offline replay with the audited checkout alternative and full ID checks."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import log_incident_v05 as original
from .log_incident_v02 import _event_index
from .runner import load_json, sha256_file

VERSION = "5.1.0"
AMENDMENT = Path(
    "tasks/agentic/log-incident-analysis/checkout-pool-regression/reference/"
    "auth-counterevidence-amendment-v0.1.json"
)


def verify_log_report(repo_root: Path, case_path: Path, report: Any) -> dict[str, Any]:
    """Evaluate every attached ID and require one complete group in one entry."""
    result = original.verify_incident_report_v05(repo_root, case_path, report)
    if result["verifier_version"] != "5.0.0":
        raise ValueError("Unexpected base verifier")
    result["verifier_version"] = VERSION
    if not result["checks"][0]["passed"]:
        return result
    loaded = original.load_log_incident_case_v05(repo_root, case_path)
    groups = loaded["ground_truth"]["accepted_rejected_hypothesis_evidence_groups"]
    amendment = load_json(repo_root / AMENDMENT)
    if loaded["case"]["case_id"] == amendment["case_id"]:
        if (
            amendment["hypothesis_code"] != "authentication_failure"
            or amendment["evidence_group"] != ["AUTH-502", "GATE-104"]
            or (repo_root / case_path).resolve() != (repo_root / amendment["case_path"]).resolve()
            or any(sha256_file(repo_root / p) != digest
                   for p, digest in amendment["base_sha256"].items())
        ):
            raise ValueError("Checkout amendment or its frozen inputs changed")
        groups["authentication_failure"].append(amendment["evidence_group"])
        result["amendment_sha256"] = sha256_file(repo_root / AMENDMENT)

    # Repeated codes must neither hide invalid references nor let partial
    # entries borrow evidence from one another.
    events = _event_index(loaded["fixture_root"])
    entries = report["rejected_hypotheses"]
    known = all(eid in events for entry in entries for eid in entry["evidence_ids"])
    sufficient = all(
        any(entry["code"] == code and set(group).issubset(entry["evidence_ids"])
            for entry in entries for group in alternatives)
        for code, alternatives in groups.items()
    )
    checks = {c["check_id"]: c for c in result["checks"]}
    checks["distractor_rejection"].update(
        passed=known and sufficient,
        detail="Known IDs in every entry and a complete direct group per required hypothesis.",
    )
    passed = sum(c["passed"] for c in checks.values())
    success = passed == result["essential_check_count"]
    result.update(
        essential_pass_count=passed,
        semantic_verified_success=success,
        verified_success=success,
        failure_code=None if success else "deterministic_checks_failed",
    )
    return result
