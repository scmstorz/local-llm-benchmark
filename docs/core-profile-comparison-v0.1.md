# Profiled core comparison v0.1

This is a new prospective execution of the existing core suite, not a rerun or
reinterpretation of historical qualification evidence. Preparation is authorized;
large model execution requires the owner's subsequent start instruction, bound
to the exact private `plan.json` SHA-256. No model generation, loading, unloading
or consumer shutdown is part of preparation.

## Scope and conditions

Use `tasks/core-suite-v0.1.json` unchanged and the selected profiles in
`models/core-comparison-profiles-v0.2.json`. Preserve the historical v0.1 registry.

| Deployment | Reasoning | Role |
|---|---|---|
| nemotron-3.5-bolt:74b-a9b | true | New challenger |
| inkling-2-mini:26b-a5b-nvfp4 | max | New challenger |
| qwen3.8:27b-mlx | xhigh | Fresh reference |

Sampling parameters, deployment digests, runtime version and tokenizer artifacts
are frozen in the private plan. Each request has 131,072 tokens of context;
output may use its exact remaining space. There is no aggregate token limit.
The exact installed tokenizer and renderer determine input admission. A context
exhaustion is a task limit, not permission to silently change the context.

Each model gets the same 23 cases and 41 task/system combinations:

| Family | Cases | Combinations per model |
|---|---:|---:|
| Summarization | 3 | 3 direct |
| General knowledge | 10 | 10 direct |
| Source-grounded writing | 2 | 2 direct |
| Coding | 3 | 15: direct, Mini, Pi, Mirror, Vibe |
| Log investigation | 3 | 6: Mini, Pi |
| Multi-format documents | 2 | 5: rollout direct/Mini/Pi, supplier Mini/Pi |
| Total | 23 | 41 |

Across all three models: 123 attempts, including 57 direct, 24 Mini, 24 Pi,
9 Mirror and 9 Vibe. There are 13 concrete lifecycle variants. Mirror and Vibe
are used only on coding cases. The supplier case has no direct condition.
There is one attempt per cell, seed 42, with model order rotated within each
task/system block. No automatic retries or adaptive additions. One seed supports
an exploratory comparison, not an estimate of stochastic variation.

## Admission and safety

The prior interface report v0.2 observes tool transport for all 12 combinations
of three models and four interfaces. It does not prove arbitrary production
tools, full-window memory stability or compaction. Bolt/Vibe's copied line-number
prefix remains an exact-answer failure. Neither that result nor earlier failed
prompt variants are normalized, relabelled or retried here.

The new controller composes existing frozen kernels using additive modules.
Every attempt gets a fresh 30-second empty-resource admission gate, active
foreign-consumer monitoring, and one independent 3,600-second whole-worker
watchdog. The worker budget includes setup, model loading, rendering, thinking,
tools, candidate tests, harness review, and deterministic verification. Parent
admission and subsequent unloading are measured separately. Mirror/Vibe retain
their own inner 30-second gate inside the worker budget.

The maximum active safety allowance is 123 hours. This is 123 times the timeout,
not a runtime forecast. Outer admission alone needs at least 61.5 minutes if all
cells start. Unloading and operator interruptions add time. No parallel inference.
The emergency guards of 10,000 generation attempts and 20,000 controller steps
per agentic cell are runaway protection, not normal workflow targets; wall time
is expected to bind much earlier. No study-wide token budget is added.

Candidate code runs under read-only, network-denying macOS containment. Public
tests cannot read hidden tests or private study files. Hidden verifier access is
allowed only for the declared hidden-test invocation. Native Python/Node/PHP
executables are frozen. The local PHP shell wrapper is bypassed in this scoped
composition; no global executable or environment is changed. The existing
multi-format OS acceptance uses the current loopback gateway for its TCP probe,
avoiding an unconfigured loopback alias; it performs no inference.

## Task outcomes and stopping rules

- Record wrong answers, malformed actions, failed tests, invalid reports, missing
  finish actions and local limits as task failures. Continue to the next
  independent planned cell only after verified cleanup and an empty backend.
- A parent watchdog timeout is a failed trial even if a worker result was written
  just before termination. Preserve that raw result. Unknown partial token usage
  remains unknown; never infer zero tokens from a missing final receipt.
- Stop on foreign model/service activity, changed source/runtime/model identity,
  invalid tokenizer accounting, failed OS acceptance, incomplete cleanup or an
  unexpected controller error. Preserve partial evidence and report the stop.
- Never repeat a started cell. An explicit continuation opens a new execution
  epoch and admits only unstarted cells after verifying all preceding freezes.
  An unclosed cell or epoch requires investigation; it is not silently resumed.

Per-cell freezes preserve raw records, effective outcomes, watchdog, wire and
postflight evidence. Per-epoch freezes preserve prior executions. Historical
qualification and calibration directories remain terminal and unchanged.

## Evaluation

Use the existing case contracts and verifier versions without modification.
Report task outcome separately from strict transport, resource/safety incidents,
model calls, tools, generated tokens (including thinking where recorded), active
trial time and admission/unload time. The supplier uses execution v0.3,
verifier 2.1.0 and normalized metrics 0.2.0. A deterministic pass is not a general
claim of prose quality or complete source fidelity.

The 45 direct text answers require the existing per-case interactive Codex
rubric and result schema. A further 33 log/document reports require supplementary
free-text/source review under their existing contracts. No paid judge endpoint,
new writing-workflow checker or universal composite score is introduced.

The prepared review index links every case to its existing evaluation material;
the report later links the actual frozen run record and answer files. Before
individual semantic reviews, prepare masked candidate bundles and freeze each
judgment before examining the analytical model mapping. The operator knows the
model set and scheduling policy; this is not an independently blinded judge.
Review missing/timeout answers as such, not as fabricated zero-length prose.

Compare quality first within each family, with latency and reliability alongside.
The current high-context, model-specific profiles differ from historical defaults;
historical measurements provide context, not additional repetitions of this study.

## Offline evidence and execution interface

`tests/test_core_comparison_run.py` checks the exact 123-cell matrix, authorization,
task/infra failure policy, continuation integrity, cleanup exceptions and the
candidate-code containment using unchanged golden artifacts in three languages.
`tests/test_core_comparison_lifecycles.py` opts into all 13 real installed runner,
CLI, OS acceptance and verifier lifecycles, with synthetic responses and stubbed
metadata. These tests make zero model calls. They are not quality measurements.

Preparation:

```text
python3 -B -m local_llm_benchmark.core_comparison_run prepare --directory PRIVATE_NEW_DIRECTORY
```

After a separate owner start instruction, record it in a new authorization JSON:

```json
{
  "schema_version": "core-comparison-owner-authorization-v1",
  "study_plan_sha256": "EXACT_PREPARED_PLAN_SHA256",
  "execution_authorized": true,
  "owner_instruction": "ACTUAL_SUBSEQUENT_OWNER_START_INSTRUCTION"
}
```

Then use `execute --directory ... --plan-sha256 ... --authorization ...`.
The external CLI gate also requires a clean committed research tree. An explicit
continuation adds `--resume-unstarted`; it does not retry terminal cells.
`report --directory ... --plan-sha256 ...` reads evidence without model calls.
Inspect the returned status and completion files; a stopped execution exits 1.
Private plans, raw responses and source inputs must not be published. The local
research checkout must never be pushed; use the established sanitized export.
