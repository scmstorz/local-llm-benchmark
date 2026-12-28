#!/usr/bin/env python3
"""Export the public subset of the local research repository."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path


ROOT_FILES = {
    ".gitattributes",
    ".gitignore",
    "CHANGELOG.md",
    "LICENSE",
    "LICENSE.md",
    "PUBLICATION.md",
    "RELEASING.md",
    "README.md",
    "pyproject.toml",
}

PUBLIC_PREFIXES = (
    ".github/",
    "capabilities/",
    "integrations/",
    "local_llm_benchmark/",
    "models/",
    "reports/",
    "scripts/",
    "tasks/",
    "tests/",
)

PUBLIC_DOCS = {
    "docs/cascade-3-suite-v0.1.md",
    "docs/cascade-3-vibe-probe-v0.1.md",
    "docs/chess-coach-research-20261223.bib",
    "docs/chess-coach-research-20261223.md",
    "docs/muse-glimmer-1.5-suite-v0.1.md",
    "docs/qwen4-suite-v0.1.md",
    "docs/text-use-review-v0.1.md",
    "docs/ripple-suite-v0.1.md",
    "docs/mistral-technical-qualification-v0.1.md",
    "docs/mistral-suite-v0.1.md",
    "docs/mini-reasoning-history-v0.1.md",
    "docs/comprehensive-evaluation-v0.1.md",
    "docs/comprehensive-comparison-v0.1.md",
    "docs/comprehensive-qualification-v0.1.md",
    "docs/core-records-v0.3.md",
    "docs/core-records-v0.2.md",
    "docs/core-suite-v0.1.md",
    "docs/model-profile-controls-v0.1.md",
    "docs/core-profile-integration-v0.1.md",
    "docs/core-profile-comparison-v0.1.md",
    "docs/core-profile-live-qualification-v0.1.md",
    "docs/core-transport-amendment-v0.2.md",
    "docs/benchmark-design.md",
    "docs/coding-routing-roadmap.md",
    "docs/hard-knowledge-v0.2.md",
    "docs/multi-format-document-analysis-v0.1.md",
    "docs/multi-format-transfer-v0.2.md",
    "docs/multi-format-transfer-smoke-runtime-v0.3.md",
    "docs/multi-format-verification-v0.3.md",
    "docs/non-coding-agentic-roadmap.md",
    "docs/performance-reliability-v0.1.md",
    "docs/quality-evaluation-v0.2.md",
    "docs/quality-confirmation-v0.3.md",
    "docs/quality-stochasticity-knowledge-v0.2.md",
    "docs/quality-stochasticity-v0.1.md",
    "docs/study-modes.md",
    "docs/summarization-v0.1.md",
}

PRIVATE_EXACT_PATHS = {
    "INTERNAL_LEARNING_CASE_STUDY.md",
    "PROJECT_STATUS.md",
    "SESSION_HANDOFF.md",
    "docs/case-study-log.md",
    "docs/case-study-writing-agent-brief.md",
    "docs/learning-workflow-blog-post-agent-brief.md",
    # These immutable plans bind a private driver and literal owner authorization.
    "tasks/studies/quality-confirmation-bayes-v0.3.json",
    "tasks/studies/quality-confirmation-writing-v0.3.json",
    "tasks/studies/practical-model-profiles-v0.1.draft.json",
    "tasks/studies/practical-profile-calibration-v0.1.draft.json",
}

# Keep owner-bound drafts and the sensitive prompt study in the research tree.
PRIVATE_RESEARCH_PREFIXES = (
    "tasks/workflow-drafts/",
    "tasks/refusal/",
    "local_llm_benchmark/refusal_",
    "tests/test_refusal_",
)

PRIVATE_RUNTIME_PREFIXES = (
    "integrations/.python/",
    "integrations/mirror/.venv/",
    "integrations/vibe/.venv/",
)


ASSESSMENT_SCHEMAS = {
    "reports/comprehensive-comparison-with-flint-v0.1.json": "common-seven-model-assessment-with-flint-v0.1",
    "reports/comprehensive-comparison-with-mistral-v0.1.json": "common-nine-model-assessment-with-mistral-v0.1",
    "reports/comprehensive-comparison-with-ripple-v0.1.json": "common-ten-model-assessment-with-ripple-v0.1",
}


def public_report_payload(relative: str, payload: bytes) -> bytes:
    """Create narrow public copies; never mutate frozen research reports."""
    if relative in ASSESSMENT_SCHEMAS:
        value = json.loads(payload)
        if value.get("schema_version") != ASSESSMENT_SCHEMAS[relative]:
            raise ValueError("Unreviewed public assessment schema")
        if (relative == "reports/comprehensive-comparison-with-mistral-v0.1.json"
                and "by_case_defaults" not in value):
            # Use Ripple's sparse representation for one repeated empty field.
            for case in value["by_case"]:
                if case["reading_means"] == {}:
                    del case["reading_means"]
            value["by_case_defaults"] = {"reading_means": {}}
        encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        compact = (encoded + "\n").encode("utf-8")
        if re.search(
            rb'"(?:candidate_id|run_id|completion_path|answer_quote|raw_response|owner_instruction)"'
            rb'|candidate-[a-z0-9-]+|/Users/|results/agentic-studies/',
            compact,
        ):
            raise ValueError("Private material in public assessment")
        return compact
    if relative != "reports/core-profile-comparison-assessment-v0.1.json":
        return payload
    value = json.loads(payload)
    if value.get("schema_version") != "profiled-core-assessment-v0.1":
        raise ValueError("Unreviewed core assessment report schema")
    for cell in value["cells"]:
        cell.pop("candidate_id", None)
    result = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if re.search(rb"candidate-[a-z0-9-]+|\"candidate_id\"", result):
        raise ValueError("Unexpected private candidate identity in public report")
    return result


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def is_public(path: str) -> bool:
    return (
        path not in PRIVATE_EXACT_PATHS
        and not path.startswith(PRIVATE_RESEARCH_PREFIXES)
        and not path.startswith(PRIVATE_RUNTIME_PREFIXES)
        and (
            path in ROOT_FILES
            or path in PUBLIC_DOCS
            or path.startswith(PUBLIC_PREFIXES)
        )
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Copy the allowlisted public snapshot to an empty directory."
    )
    parser.add_argument("destination", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo = Path(__file__).resolve().parents[1]
    destination = args.destination.expanduser().resolve()

    if git(repo, "status", "--porcelain"):
        raise SystemExit("Refusing to export: commit or stash worktree changes first.")

    if destination == repo or repo in destination.parents:
        raise SystemExit("Destination must be outside the research repository.")
    if destination.exists() and any(destination.iterdir()):
        raise SystemExit(f"Destination is not empty: {destination}")
    destination.mkdir(parents=True, exist_ok=True)

    tracked = [line for line in git(repo, "ls-files").splitlines() if line]
    included = sorted(path for path in tracked if is_public(path))
    excluded = sorted(set(tracked) - set(included))

    for relative in included:
        source = repo / relative
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_symlink():
            target.symlink_to(source.readlink())
        elif relative in ASSESSMENT_SCHEMAS or relative == "reports/core-profile-comparison-assessment-v0.1.json":
            target.write_bytes(public_report_payload(relative, source.read_bytes()))
            shutil.copystat(source, target)
        else:
            shutil.copy2(source, target)

    total_bytes = sum(
        (destination / relative).lstat().st_size for relative in included
    )
    print(f"Exported {len(included)} tracked files ({total_bytes} bytes).")
    print(f"Destination: {destination}")
    print("Excluded tracked paths:")
    for relative in excluded:
        print(f"  {relative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
