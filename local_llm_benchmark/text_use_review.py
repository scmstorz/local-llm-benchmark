"""Validate evidence-backed editorial judgments. No model or inferred preferences."""

from __future__ import annotations

from typing import Any

VERSION = "text-use-review-v0.1"
AXES = ("fidelity", "task_fit", "editing")
VERDICTS = {"clear", "local", "substantial", "unknown"}
CHOICES = {"A", "B", "tie", "undecided"}
BASES = {"A", "B", "either", "neither", "undecided"}


def _nonempty(s: Any) -> bool:
    return isinstance(s, str) and bool(s.strip())


def check_text_use(review: dict, answer: str) -> dict:
    """Check internal consistency. A severity is independent of repair effort."""
    if review.get("schema") != VERSION or not answer.strip():
        raise ValueError("Expected an existing answer and the current review format")
    if review.get("reviewer") not in {"human", "codex"} or not _nonempty(review.get("purpose")):
        raise ValueError("Missing intended use or reviewer")
    findings = review.get("assessments")
    if not isinstance(findings, dict) or set(findings) != set(AXES):
        raise ValueError("A separate assessment per axis is required")
    issues = []
    for axis in AXES:
        obs = findings[axis]
        status = obs.get("status")
        if status not in VERDICTS or not _nonempty(obs.get("why")):
            raise ValueError("Expected explicit status and reasoning")
        quote = obs.get("quote")
        if status != "unknown" and not (_nonempty(quote) and quote in answer):
            raise ValueError("Missing literal answer evidence")
        if axis == "fidelity" and status != "unknown" and not _nonempty(obs.get("reference")):
            raise ValueError("Source evidence is required for a factual judgment")
        if status != "clear":
            issues.append(axis)
        if status in {"local", "substantial"} and not _nonempty(obs.get("repair")):
            raise ValueError("Describe what needs to change")
    use = review["usability"]
    if use is not None and (type(use) is not int or not 0 <= use <= 4):
        raise ValueError("Use an ordinal judgment from 0 to 4, or null")
    if not _nonempty(review.get("reason")):
        raise ValueError("Document the practical judgment")
    if use == 4 and issues:
        raise ValueError("Open checks and repairs preclude immediate use")
    return {"usability": use, "open_axes": issues,
            "ready": False if issues else None if use is None else use == 4,
            "reviewer": review["reviewer"]}


def check_pair_choice(choice: dict) -> None:
    """Validate a personal comparison while keeping preference distinct from use."""
    if choice.get("preference") not in CHOICES or choice.get("basis") not in BASES:
        raise ValueError("Record preference and acceptable basis separately")
    if choice.get("stage") not in {"first_read", "after_sources"}:
        raise ValueError("Missing decision stage")
    if not _nonempty(choice.get("why")):
        raise ValueError("Give a reason for the comparison")
