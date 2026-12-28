"""Offline rollout verifier 1.1.0. Keeps the bound historical verifier intact."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from . import multi_format_document_analysis as original
from .multi_format_transfer_v021 import CITATION_POLICY, _conflicts_valid
from .runner import load_json, sha256_file

VERSION = "1.1.0"
BASE = Path("tasks/agentic/multi-format-document-analysis")
CASE = BASE / "rollout-readiness-reconciliation/case-v0.1.json"
CONTRACT = BASE / "evaluation-contract-v0.1.json"


def verify_rollout_report(repo_root: Path, case_path: Path, report: Any) -> dict[str, Any]:
    """Accept extra known sources, keeping all mandatory anchors per conflict.

    This is an explicit opt-in just for the rollout case. The supplier verifier
    uses the same predicate. Source relevance still needs a separate review.
    """
    if (repo_root / case_path).resolve() != (repo_root / CASE).resolve():
        raise ValueError("This evaluation applies only to the rollout case")
    result = original.verify_multi_format_report(repo_root, CASE, report)
    if result["verifier_version"] != "1.0.0":
        raise ValueError("Unexpected base verifier")
    checks = {c["check_id"]: c for c in result["checks"]}
    if list(checks) != original.EXPECTED_CHECK_IDS or len(checks) != len(result["checks"]):
        raise ValueError("Unexpected base checks")
    result["verifier_version"] = VERSION
    result["evaluation_contract"] = {
        "base_path": CONTRACT.as_posix(),
        "base_sha256": sha256_file(repo_root / CONTRACT),
        "conflict_citation_policy": dict(CITATION_POLICY),
        "version": VERSION,
    }
    if checks["report_schema"]["passed"]:
        loaded = original.load_multi_format_case(repo_root, CASE)
        checks["conflict_resolution"].update(
            passed=_conflicts_valid(report, loaded),
            detail="All required sources per conflict. Only unique known additions allowed.",
        )
    result["essential_pass_count"] = sum(c["passed"] for c in checks.values())
    result["semantic_verified_success"] = all(c["passed"] for c in checks.values())
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify_rollout_report(Path.cwd(), CASE, load_json(args.report)), indent=2))


if __name__ == "__main__":
    main()
