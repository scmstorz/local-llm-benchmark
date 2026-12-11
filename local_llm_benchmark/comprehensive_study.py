"""Compile an owner-reviewed technical admission and common evaluation freeze.

No inference or execution command. The new admission preserves the raw failed
Lightning/Vibe probe; historical strict qualification gates remain unchanged.
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
from collections import defaultdict
from pathlib import Path
import sys

from . import comprehensive_run as runtime
from . import comprehensive_run_monitor as monitored
from . import comprehensive_study_executor as executor
from . import comprehensive_qualification_remaining as qualification
from .calibration_run import once
from .comprehensive_comparison import ROOT, CORE, MODELS, read
from .core_comparison_report import verify_generation, verify_hashes
from .core_model_profiles import binding_sha256, validate_condition, validate_deployment
from .practical_calibration import materials
from .runner import sha256_file, utc_now

METHOD = "docs/comprehensive-evaluation-v0.1.md"
NEW_MODELS = (MODELS[1], MODELS[4], MODELS[5])
KINDS = ("parity", "mini_json", "pi", "mirror", "vibe")
CLI_CHECKS = ("cli_returncode_zero", "tool_result_nonce_observed", "workspace_unchanged",
              "last_generation_stop", "owned_cli_cleanup_passed")


def technical_admission(rows, owner):
    """Working transport is explicit admission, never a renamed strict success."""
    if (owner.get("schema_version") != "comprehensive-technical-admission-owner-v1"
            or owner.get("technical_admission_authorized") is not True
            or owner.get("strict_probe_failure_waived") is not False
            or owner.get("benchmark_task_contracts_unchanged") is not True
            or not owner.get("owner_instruction")):
        raise ValueError("Owner decision must preserve strict failure and task contracts")
    expected = {(m, k) for m in NEW_MODELS for k in KINDS}
    if len(rows) != 15 or {(r["model"], r["interface"]) for r in rows} != expected:
        raise ValueError("Missing or duplicate technical interface evidence")
    admitted = []
    for row in rows:
        strict = row["strict_probe_success"]
        if type(strict) is not bool or not all(row.get(k) is True for k in ("transport_and_tools", "backend_empty", "watchdog_passed")):
            raise ValueError("Failed transport, context, watchdog or cleanup cannot be waived")
        kind = row["interface"]
        checks = row.get("checks", {})
        if kind in {"pi", "mirror", "vibe"}:
            if not all(checks.get(k) is True for k in CLI_CHECKS) or checks.get("exact_final_nonce") is not strict:
                raise ValueError("CLI checks contradict the strict probe result")
        elif kind == "mini_json":
            if not all(checks.get(k) is True for k in ("exact_read_then_finish", "one_real_file_read", "workspace_unchanged", "no_writes_or_tests")):
                raise ValueError("Mini action contract failed")
        if not strict and (row["model"], kind) != (MODELS[4], "vibe"):
            raise ValueError("No owner admission for another failed probe")
        admitted.append({**copy.deepcopy(row), "technical_admitted": True,
                         "admission_basis": "owner_accepts_working_interface_with_preserved_exact_output_failure" if not strict else "strict_probe_passed"})
    if sum(not r["strict_probe_success"] for r in admitted) != 1:
        raise ValueError("Expected the one preserved Lightning/Vibe strict failure")
    return {"schema_version": "comprehensive-technical-admission-v1", "rows": admitted,
            "technical_admitted": True, "strict_passes": 14, "strict_total": 15,
            "task_contract_exceptions": [], "raw_statuses_changed": False,
            "earlier_three_profiles": "Prior source-bound Qwen/Inkling/Bolt qualification retained, not repeated."}


def verified_technical_inputs(root, review_path, owner_path):
    review, owner = read(review_path), read(owner_path)
    if sha256_file(review_path) != owner["review_sha256"]:
        raise ValueError("Owner review binding changed")
    admission = technical_admission(review["rows"], owner)
    counts = 0
    origin_map = {}
    for proof in review["execution_roots"]:
        directory = (root / proof["path"]).resolve()
        if not directory.is_relative_to(review_path.parent.resolve()):
            raise ValueError("Technical evidence escapes its preparation")
        receipt_path = directory / "execution-frozen.json"
        if sha256_file(receipt_path) != proof["freeze_sha256"]:
            raise ValueError("Technical execution receipt changed")
        receipt = read(receipt_path)
        verify_hashes(directory, receipt["artifacts_sha256"])
        if sha256_file(directory / "plan.json") != receipt["plan_sha256"]:
            raise ValueError("Technical plan changed")
        plan = read(directory / "plan.json")
        for path, digest in plan["source_sha256"].items():
            if sha256_file(Path(path)) != digest:
                raise ValueError("Technical source changed: " + path)
        origin_map[proof["path"]] = (directory, plan)
        counts += len(receipt["artifacts_sha256"])
    requests = 0
    for row in review["rows"]:
        directory, plan = origin_map[row["origin"]]
        spec = next(t for t in plan["trials"] if t["trial_id"] == row["trial_id"])
        raw = read(directory / "trials" / row["trial_id"] / "result.json")
        if (spec["model"] != row["model"] or spec["kind"] != row["interface"]
                or raw["qualified"] is not row["strict_probe_success"]
                or raw.get("checks", {}) != row["checks"]):
            raise ValueError("Review contradicts raw technical result")
        if not row["strict_probe_success"] and raw.get("final_answer") != "1→" + spec["nonce"]:
            raise ValueError("Not the owner-reviewed line-prefix failure")
        requests += raw["model_requests"]
    if counts != 595 or requests != 28:
        raise ValueError("Unexpected technical evidence scope")
    latest = review_path.parent / "technical-ornith-vibe-v1"
    latest_receipt = read(latest / "execution-frozen.json")
    qplan = qualification.verify(latest, latest_receipt["plan_sha256"])
    admission.update(verified_execution_artifacts=counts, actual_generations=requests,
                     review_sha256=sha256_file(review_path), owner_decision_sha256=sha256_file(owner_path))
    return admission, qplan


def evaluation_index(root, cases):
    entries, sources = [], {}
    for case in cases:
        path = root / case["case_path"]
        if sha256_file(path) != case["case_sha256"]:
            raise ValueError("Case changed")
        value = read(path)
        artifacts = {case["case_path"]: sha256_file(path)}
        if case["family"] == "practical_text":
            data = materials(root, case["case_path"])
            artifacts.update(data["artifact_hashes"])
            for name in ("tasks/calibration/practical-text-review-v0.2/judge-instructions.md",
                         "tasks/calibration/practical-text-review-v0.2/review.schema.json", METHOD):
                artifacts[name] = sha256_file(root / name)
            mode = "practical_v1_weighted_rubric_plus_unweighted_v2_readability"
            instructions = {"content": "Existing practical v1 rubric and reference unchanged", "process": "This common protocol supersedes the pilot's historical three-human-pair sampling; no mandatory manual owner grading."}
        else:
            for key, name in value["evaluation"].items():
                if key.endswith("_path"):
                    artifacts[name] = sha256_file(root / name)
            mode = ("existing_text_rubric" if case["family"] in {"summarization", "general_knowledge", "source_grounded_writing"}
                    else "existing_coding_verifier" if case["family"] == "coding" else "existing_contract_plus_source_claim_audit")
            instructions = value["evaluation"]
        entries.append({"case_id": case["case_id"], "family": case["family"], "systems": case["systems"],
                        "mode": mode, "criteria": instructions, "artifacts_sha256": artifacts,
                        "known_development_material": True, "old_scores_imported": False})
        sources.update({str(root / name): digest for name, digest in artifacts.items()})
    if len(entries) != 25:
        raise ValueError("Evaluation must cover all25 cases")
    return entries, sources


def pairwise_schedule(rows):
    groups = defaultdict(list)
    for row in rows:
        if row["family"] in {"summarization", "general_knowledge", "source_grounded_writing", "practical_text"}:
            groups[(row["case_id"], row["system"], row["repetition"])].append(row)
    pairs = []
    for (case_id, system, repetition), candidates in sorted(groups.items()):
        if len(candidates) != 6 or {r["model"] for r in candidates} != set(MODELS):
            raise ValueError("Pairwise coverage must include all six models")
        for a, b in itertools.combinations(sorted(candidates, key=lambda r: r["model"]), 2):
            pairs.append({"pair_id": f"planned-pair-{len(pairs)+1:03d}", "case_id": case_id,
                          "system": system, "repetition": repetition, "seed": a["seed"],
                          "positions": [a["position_id"], b["position_id"]],
                          "eligibility": "both complete gradable end-answers; otherwise record unavailable, never substitute another repeat",
                          "presentation_order": "masked randomization at intake, not this private source order"})
    if len(pairs) != 510:
        raise ValueError("Expected510 predeclared same-repeat text pairs")
    return pairs


def verify_observation(profiles, registry_path, observation, expected_hardware):
    if observation["hardware"] != expected_hardware:
        raise ValueError("Recorded hardware/OS differs; review conditions before planning")
    for profile in profiles:
        value = next(r for r in observation["deployments"] if r["model"] == profile["model"])
        from .core_model_profiles import condition
        c = condition(profile["profile_id"], num_ctx=131072, num_predict=131071, seed=42, registry_path=registry_path)
        validate_deployment(c, tag=value["tag"], show=value["show"], runtime=observation["runtime"], registry_path=registry_path)


def prepare(directory, program, review_path, owner_path, observation_path):
    root, directory, program = ROOT, directory.resolve(), program.resolve()
    if directory.exists() or not directory.is_relative_to(root / "results/agentic-studies/comprehensive-comparison-v0.1"):
        raise ValueError("New private study directory required")
    frozen = read(program / "preparation-frozen.json")
    verify_hashes(program, frozen["artifacts_sha256"])
    for name, expected in frozen["inputs_sha256"].items():
        if sha256_file(Path(name)) != expected:
            raise ValueError("Program input changed")
    admission, qplan = verified_technical_inputs(root, review_path, owner_path)
    generation_integrity = verify_generation(root / CORE)
    rows = read(program / "matrix.json")["positions"]
    pending = runtime.pending_cells(rows)
    cases = read(program / "catalog.json")["cases"]
    by_case = {c["case_id"]: c for c in cases}
    profiles = read(program / "profiles.json")
    observation = read(observation_path)
    verify_observation(profiles["profiles"], program / "profiles.json", observation,
                       read(review_path.parent / "host-compatibility.json")["current"])
    if observation["identities"] != qplan["identities"]:
        raise ValueError("Installed harness identity changed")
    for row in rows:
        validate_condition(row["condition"], row["model"], registry_path=program / "profiles.json")
        if binding_sha256(row["condition"]) != row["condition_sha256"]:
            raise ValueError("Position condition fingerprint changed")
        if row["generation_status"] == "reuse_raw_attempt":
            source = row["selected_source"]
            completion = read(root / source["root"] / "cells" / source["cell_id"] / "completion.json")
            if (completion.get("watchdog") or {}).get("monitor_error") is not None:
                raise ValueError("Reused attempt has a monitor failure; inspect policy compatibility")
    entries, evaluation_sources = evaluation_index(root, cases)
    pairs = pairwise_schedule(rows)
    cells = [{**copy.deepcopy(r), "cell_id": r["position_id"], "legacy_num_ctx": by_case[r["case_id"]].get("num_ctx", 8192)} for r in pending]
    directory.mkdir(parents=True)
    once(directory / "technical-admission.json", admission)
    once(directory / "profiles.json", profiles)
    once(directory / "coverage-and-reuse.json", {"positions": rows})
    once(directory / "evaluation-index.json", {"cases": entries, "scores_imported": False})
    once(directory / "planned-pairs.json", {"pairs": pairs, "private_position_mapping_not_judge_bundle": True})
    once(directory / "readiness-observation.json", observation)
    sources = dict(qplan["source_sha256"])
    for path in (root / "local_llm_benchmark").glob("*.py"):
        sources[str(path)] = sha256_file(path)
    for path in [root / METHOD, root / "tests/test_comprehensive_study.py", root / "tests/test_comprehensive_admission.py",
                 root / "tests/test_comprehensive_study_executor.py", program / "matrix.json", program / "catalog.json", program / "preparation-frozen.json",
                 review_path, owner_path, observation_path, review_path.parent / "host-compatibility.json",
                 *[p for p in directory.iterdir() if p.is_file()]]:
        sources[str(path)] = sha256_file(path)
    sources.update(evaluation_sources)
    per_model = [{"model": model, "planned": 86, "reused": sum(r["model"] == model and r["generation_status"] == "reuse_raw_attempt" for r in rows),
                  "new": sum(c["model"] == model for c in cells)} for model in MODELS]
    plan = {"schema_version": "comprehensive-execution-plan-v1", "prepared_at": utc_now(), "execution_authorized": False,
            "scope": "All six models;25 known tasks;43 applicable task/system combinations/model;two repetitions;516 positions with117 retained raw attempts and399 new attempts.",
            "cells": cells, "planned_positions": 516, "reused_raw_attempts": 117, "per_model": per_model,
            "replacement_positions": [c["cell_id"] for c in cells if c.get("replacement_requires_explicit_launch_plan")],
            "phases": [{"repetition": rep, "seed": seed, "new_attempts": sum(c["repetition"] == rep for c in cells)} for rep, seed in [(1, 42), (2, 314159)]],
            "trial_seconds": 3600, "aggregate_token_cap": None, "context_tokens_per_request": 131072,
            "automatic_retries": False, "normal_request_cap": None, "emergency_controller_steps": 20000,
            "maximum_generation_requests": sum(c["maximum_model_requests"] for c in cells),
            "maximum_generation_requests_is_emergency_bound_not_forecast": True,
            "maximum_active_safety_seconds": len(cells)*3600,
            "python": sys.executable, "python_version": sys.version, "source_sha256": sources,
            "tokenizers": qplan["tokenizers"], "identities": qplan["identities"], "resource_gate": qplan["resource_gate"],
            "candidate_test_runtimes": read(root / CORE / "plan.json")["candidate_test_runtimes"],
            "executor_module": executor.MODULE, "metadata_monitor_policy": monitored.POLICY,
            "monitor_amendment": "New bounded status-only transport outage tolerance, foreign workload/OS/service/cleanup guards unchanged. All117 retained attempts had no monitor_error; earlier policy and timing epochs remain disclosed, no retrospective rescue or rescoring.",
            "technical_admission": {"receipt": "technical-admission.json", "strict_passes": 14, "strict_total": 15,
                                    "interfaces_admitted": True, "raw_failed_probe_preserved": True, "task_contract_exceptions": []},
            "evaluation": {"method": METHOD, "old_scores_imported": False, "case_count": 25, "maximum_text_candidates": 204,
                           "maximum_coding_positions": 180, "maximum_source_audits": 132, "maximum_same_repeat_text_pairs": 510,
                           "judge": "interactive Codex; exact frontier model/version must be recorded when available, otherwise unknown",
                           "operator_knows_models_and_history": True, "independent_full_blinding_claim": False,
                           "paid_judge_api": False, "pooled_universal_score": False},
            "historical_generation_integrity": generation_integrity,
            "execution_blockers": ["Owner review of this exact plan and evaluation freeze", "Fresh exclusive resource preflight"],
            "native_mirror_request_seconds": 600, "original_censored_attempts_unchanged": True}
    once(directory / "plan.json", plan)
    digest = sha256_file(directory / "plan.json")
    # Protocol binds the plan; later execution authorization binds both hashes.
    # The plan does not bind this file, avoiding a circular digest dependency.
    core_sources = read(root / CORE / "plan.json")["source_sha256"]
    for name, expected in core_sources.items():
        path = Path(name)
        if path.is_relative_to(root) and path.relative_to(root).parts[0] in {"tasks", "data", "capabilities"}:
            evaluation_sources[name] = expected
    for name in [METHOD, "local_llm_benchmark/runner.py", "local_llm_benchmark/quality_evaluation_v02.py",
                 "local_llm_benchmark/practical_calibration.py", "local_llm_benchmark/practical_text_review.py",
                 "local_llm_benchmark/core_comparison_report.py", "local_llm_benchmark/comprehensive_study.py"]:
        evaluation_sources[str(root / name)] = sha256_file(root / name)
    protocol = {"schema_version": "comprehensive-evaluation-freeze-v1", "frozen_at": utc_now(), "study_plan_sha256": digest,
                "method": METHOD, "method_sha256": sha256_file(root / METHOD), "source_sha256": evaluation_sources,
                "case_index_sha256": sha256_file(directory / "evaluation-index.json"),
                "pair_schedule_sha256": sha256_file(directory / "planned-pairs.json"), **plan["evaluation"],
                "stages": ["verify raw artifacts and status", "prepare opaque source-bound judge bundles", "freeze independent scalar judgments",
                           "freeze same-repeat pairwise judgments and supplemental source audits", "analytical reveal and family/system summaries"],
                "practical_process_amendment": "Retain v1 content weights and v2 readability; replace historical three-human-pair pilot workflow by common cohort protocol. No mandatory manual owner review.",
                "failure_accounting": "Keep operational failures, owner/resource/monitor censoring, missing quality scores and strict task compliance separate; never replace by a better repeat or invent a zero.",
                "position_results_including_failures": 516, "benchmark_generations_in_preparation": 0}
    once(directory / "evaluation-protocol-frozen.json", protocol)
    protocol_digest = sha256_file(directory / "evaluation-protocol-frozen.json")
    template = {"schema_version": "comprehensive-owner-execution-v1", "study_plan_sha256": digest,
                "evaluation_protocol_sha256": protocol_digest, "execution_authorized": False,
                "external_censor_replacements_authorized": False, "owner_instruction": None,
                "note": "Template only. A later actual owner execution decision must bind these exact hashes and all six declared new replacement positions."}
    once(directory / "execution-authorization.example.json", template)
    summary = {"schema_version": "comprehensive-ready-plan-v1", "study_plan_sha256": digest,
               "evaluation_protocol_sha256": protocol_digest, "new_attempts": len(cells), "retained_raw_attempts": 117,
               "planned_positions": 516, "per_model": per_model, "phases": plan["phases"], "execution_authorized": False,
               "maximum_active_safety_hours": len(cells), "maximum_generation_requests": plan["maximum_generation_requests"],
               "maximum_generation_requests_is_emergency_bound_not_forecast": True,
               "preserved_strict_probe_failures": 1, "model_generations_in_preparation": 0,
               "readiness_observation_at": observation["at"], "fresh_resource_gate_still_required": True}
    once(directory / "summary.json", summary)
    text = ["# Ausführbarer Vergleichsplan zur Durchsicht", "", "**Noch nicht gestartet.** Vorbereitung und Bewertung sind eingefroren; der große Lauf benötigt die anschließende ausdrückliche Entscheidung und ein freies Ressourcenfenster.", "",
            "Sechs Modelle, 25 bekannte Aufgaben, 43 passende Kombinationen je Modell und zwei Wiederholungen: 516 Positionen. 117 Rohversuche bleiben erhalten, 399 werden neu ausgeführt.", "",
            "| Modell | Vorhanden | Neu | Gesamt |", "|---|---:|---:|---:|"]
    text += [f"| {r['model']} | {r['reused']} | {r['new']} | 86 |" for r in per_model]
    text += ["", "Zuerst 141 fehlende Versuche mit Seed 42, danach 258 mit Seed 314159. Darunter sind sechs explizit neue Versuche für historisch äußerlich unterbrochene Plätze; die alten Versuche bleiben erhalten.", "",
             "Profile: Qwen xhigh, Inkling max, alle anderen Thinking an. Vollständiges Sampling, History und unveränderte Modell-Digests sind in profiles.json gebunden.", "",
             "Grenzen: 131.072 Kontext pro Anfrage, tatsächlich verbleibender Kontext als Ausgabegrenze, kein Token-Gesamtlimit, 60 Minuten je ganzem Versuch. 399 Stunden sind die addierte aktive Sicherheitsgrenze, keine Laufzeitprognose. Gates, Cleanup und Pausen liegen separat. Mirror behält 600 Sekunden je Anfrage.", "",
             f"Die Notgrenzen ergeben rechnerisch höchstens {plan['maximum_generation_requests']:,} einzelne Generierungen. Das ist keine geplante Anfragezahl oder Prognose; maßgeblich sind die 60 Minuten je Versuch. Direkte Antworten verwenden eine Anfrage, autonome Abläufe behalten ihre dokumentierten Werkzeuge und zusätzlichen Notgrenzen.", "",
             "Lightning/Vibe nimmt unverändert teil; sein strikter Probe-Ausgabefehler bleibt fehlgeschlagen. Keine globale Lockerung von Aufgabenformaten. 14/15 strikte Proben sind nicht 15/15 Erfolge.", "",
             "Bewertung: vorhandene fallbezogene Rubriken für alle neuen und übernommenen Rohantworten erneut anwenden; alte Punkte bleiben unverändert. Fakten/Quellen, Lesbarkeit, Format, Transport, Zuverlässigkeit und Zeit getrennt. Höchstens 204 Textbewertungen, 132 Quellenprüfungen, 180 Coding-Vertragsprüfungen und 510 sekundäre Paare innerhalb gleicher Aufgabe/Ablauf/Wiederholung. Maskierte Ansichten; keine unabhängige vollständige Blindheit behauptet. Keine Pflicht, dass Du alle Texte manuell bewertest. Keine universelle Gesamtnote.", "",
             "Unterbrechung: auf Wunsch sicher stoppen, Prozessbaum bereinigen, eigenes Modell entladen, Stand einfrieren. Danach nur bisher ungestartete Positionen fortsetzen; kein automatischer Retry eines unterbrochenen Versuchs.", "",
             f"Plan-SHA256: `{digest}`", "", f"Bewertungs-SHA256: `{protocol_digest}`", "",
             "Methodik und vollständig gebundene Dateien stehen in evaluation-protocol-frozen.json und evaluation-index.json. execution-authorization.example.json bleibt ausdrücklich nicht autorisiert."]
    with (directory / "PLAN.md").open("x") as stream:
        stream.write("\n".join(text)+"\n")
    once(directory / "preparation-frozen.json", {"schema_version": "comprehensive-final-preparation-freeze-v1", "at": utc_now(),
         "execution_authorized": False, "artifacts_sha256": {p.name: sha256_file(p) for p in sorted(directory.iterdir()) if p.is_file()}})
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--program", required=True, type=Path)
    parser.add_argument("--review", required=True, type=Path)
    parser.add_argument("--owner-decision", required=True, type=Path)
    parser.add_argument("--observation", required=True, type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(prepare(args.directory, args.program, args.review, args.owner_decision, args.observation), indent=2))


if __name__ == "__main__":
    main()
