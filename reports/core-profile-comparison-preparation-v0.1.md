# Profiled core comparison: preparation complete

The 123-cell comparison is prepared and offline-verified. It has not started.
The next step is the agreed joint review of the concrete plan and start decision.

| Model | Reasoning | Cells |
|---|---|---:|
| nemotron-3.5-bolt:74b-a9b | true | 41 |
| inkling-2-mini:26b-a5b-nvfp4 | max | 41 |
| qwen3.8:27b-mlx | xhigh | 41 |

The 23 existing cases yield 19 direct, 8 Mini, 8 Pi, 3 Mirror and 3 Vibe cells per
model. Mirror/Vibe remain coding-only. One attempt per cell, seed 42, model order
rotated by task/system block. Registry v0.2 is selected; historical v0.1 unchanged.

131,072 context tokens per request, exact remaining space for output, no aggregate
token cap. A complete trial has a 60-minute parent watchdog. The maximum active
safety allowance is 123 hours, **not a runtime forecast**; idle admission and unload
are separate. No automatic retries. Wrong answers and safely cleaned timeouts are
recorded failures; shared infrastructure/safety problems stop the execution.
Explicit continuation admits only unstarted cells and preserves earlier freezes.

Validation: 8 focused tests passed; full regression ran 865 tests, with 855 passing
and 10 optional skips. All 13 installed lifecycle variants also passed a separate
fixture-backed test using real CLIs, OS acceptance and verifiers. Synthetic bad
code outcomes intentionally remained failures. No live model calls in these tests.
The initial full-suite invocation had two legacy test import errors; its log and
the corrected passing invocation are both retained privately.

All six historical execution freezes/source bindings and 112 protected files
remain unchanged. The prior Bolt/Vibe exact-answer failure is still a failure.
Offline lifecycle checks do not prove full-window memory stability or every
production tool. Existing rubrics queue 45 text judgments and 33 supplementary
log/document reviews; no quality ranking is inferred from formal checks.

Metadata-only preparation found Nomic and BGE resident and four known services
registered again. No consumers were stopped, no models loaded or unloaded, and
no generations made. A fresh exclusive Ollama window is required before execution.

Private plan: `results/agentic-studies/profiled-core-comparison-v0.1/preparation-20261126T173838Z/PLAN.md`.
Its machine-readable plan SHA-256 is
`90ba9ebc52f2a5ed8e18e494035dcb15d5fc77ddf90e4697bfa4d1a906c324f8`.
494 source bindings freeze the conditions. No owner execution authorization
exists yet. See [methodology](../docs/core-profile-comparison-v0.1.md) and
[machine-readable summary](core-profile-comparison-preparation-v0.1.json).
