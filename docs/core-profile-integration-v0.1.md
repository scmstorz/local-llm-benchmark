# Core profile integration v0.1

Status: offline integration, not admission of a measured model sweep.

The new condition is `core-model-profile-overlay-v0.1`. Its model registry is
`models/core-comparison-profiles-v0.1.json`; its condition schema is
`ollama-native-core-model-profile-v2`. Historical source files, profile registries,
qualification receipts, raw answers and scores are unchanged.

## Candidates

| Deployment | Starting thinking control | Starting sampling |
| --- | --- | --- |
| `nemotron-3.5-bolt:74b-a9b` | `true` | temperature 1, top_p .95 |
| `inkling-2-mini:26b-a5b-nvfp4` | `max` | temperature 1, top_p 1, top_k 0, min_p 0, presence_penalty 0, repeat_penalty 1 |
| `qwen3.8:27b-mlx` | `medium` | temperature 1, top_p .95, top_k 20, min_p 0, presence_penalty 0, repeat_penalty 1 |

Exact digests, Ollama 0.40.17 and renderer/parser identities are bound in the
registry. Inkling max was selected by the owner in its earlier single-turn
pilot. Bolt uses the captured installed starting defaults. Qwen medium is the
current reference proposal, not a claim that it beats xhigh on all core tasks.
These are deployed artifacts with different quantizations/backends; their
comparison cannot isolate architecture effects.

The expanded scope is 23 existing cases and 41 task/system cells per model:
19 direct, eight Mini, eight Pi, three Mirror coding and three Vibe coding.
Three models yield 123 cells. Mirror/Vibe are not admitted for document/log tasks.

## Controller and transport

`ProfileBinding` validates one explicit condition. `CoreProfileGateway` accepts
native Ollama and OpenAI text/tool requests at one bound loopback origin. Every
generation, including a tool continuation, retry or compaction request, crosses
the same binding. Unknown fields, unbound models, unsupported strict function
promises, metadata drift and tokenizer parity failures fail closed.

The controller owns thinking, sampling, seed, context and output admission in
this new condition. Original CLI controls are retained in the wire audit. A
legacy 1600-token client ceiling is not silently reused as the model's output
budget. Pi's non-strict function marker is translated explicitly; strict=true
is rejected. Supplied reasoning and tool-call correlations are preserved. The
gateway cannot restore reasoning that a harness did not retain or transmit.

CLI reasoning switches remain frontend settings. In particular, Pi's off
switch and the limited Mirror/Vibe enums do not express Inkling max. The
authoritative backend control is the gateway's native `think` value, recorded
on every request. Do not describe the resulting new condition as native CLI
reasoning support or pool it with the historical think-off conditions.

The offline fixtures use 131072 context tokens and an initial output ceiling of
131071. Exact rendered input admission reduces output to the actual remaining
context on EACH request. There is no aggregate token cap. `truncate=false` and
`shift=false` prohibit silently discarding source/history. Completion usage must
match the exact input count and fit the context/output bounds before a successful
terminal event is delivered.

## Composition with existing kernels

Inside `activate(ProfileSession(...))`, the separate
`core_profile_adapters.py` composition routes existing direct/Mini/Pi and external
CLI kernels to the new gateway. It derives in-memory inference/time settings,
prepares Pi sandbox rules for the gateway instead of direct Ollama, and records
the new condition, source hashes and shared deadline in run artifacts. Task
files, action schemas, extraction tools and verifiers remain the underlying
contracts. The outer condition is a new complete-system identity.

This uses the project's existing scoped adapter composition pattern. It permits
one controller trial per process and restores dependencies on exit, including
exceptions. It must run inside an independently bounded worker process; it is
not a concurrent multi-tenant service. Reuse the same deadline for all lifecycle
actions. A new model profile/gateway/deadline cannot be attached to an existing
run. Historical CLI commands outside this scope still mean their original
conditions, not the new model-bound study.

## Verification and limits

The unit integration uses captured identities and deterministic native response
fixtures. It exercises both APIs, history, compaction requests, exact-admission
failure, all core kernel families and actual Mini read/continuation execution.
The opt-in CLI qualification runs the installed Pi, Mirror and Vibe under their
macOS containment with a real file-read/tool-return/next-answer cycle for each of
the three profiles. No model generates these fixture answers. The unchanged
historical tests and qualification hashes must still pass.

```sh
python3 -m unittest tests.test_core_profile tests.test_model_profiles -q
CORE_PROFILE_CLI_QUALIFICATION=1 python3 -m unittest tests.test_core_profile_cli -q
```

Live model behavior is still a separate qualification step after joint profile
and budget selection: thinking/tool parsing, actual history behavior, renderer
and exact tokenizer parity, effective runtime context, memory capacity and
cancellation/postflight. An advertised context maximum is not a memory test.
The injected context oracle must be qualified for the exact backend/artifact.
In particular, Gemma's MLX render/tokenizer proof cannot be reused for Bolt's
GGUF deployment; an unsupported debug-render flag must never be assumed to be
a no-generation endpoint. This adapter deliberately does not choose an oracle
or start a live probe by itself.

Before live execution retain the independent 60-minute whole-trial watchdog,
fresh exclusive resource gate and verified backend cancellation/postflight.
The gateway's per-event deadline check alone is not an independent cancellation
guarantee. No live qualification or 123-cell sweep follows from passing these
offline tests.
