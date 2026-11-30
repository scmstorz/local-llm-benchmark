# Core profiles: selected settings and bounded live qualification

The owner selected Qwen `xhigh` after the three-case reasoning calibration and
instructed continuation on 25 November 2026. The active selection is explicitly
versioned in `models/core-comparison-profiles-v0.2.json`. The v0.1 registry stays
unchanged because historical plans bind its exact bytes. New work must select
v0.2 explicitly; legacy commands still retain their historical defaults.

| Installed deployment | Starting reasoning | Basis |
| --- | --- | --- |
| `nemotron-3.5-bolt:74b-a9b` | `true` | Captured installed starting control for qualification |
| `inkling-2-mini:26b-a5b-nvfp4` | `max` | Previously selected by owner |
| `qwen3.8:27b-mlx` | `xhigh` | Owner selected after the evaluated medium/xhigh calibration |

These are practical starting settings, not established universal optima. Exact
digests, renderer/parser identities and sampling values are bound in the
registry. Context remains 131072 tokens **per request**, whole-trial safety time
60 minutes, with no aggregate token cap. The large 123-cell performance study
is a separate phase and has not been authorized by this technical plan alone.

## Qualification scope

`local_llm_benchmark/core_live_qualification.py` prepares and executes a private,
prospectively hashed plan. Three one-token parity probes precede nine real CLI
read/tool-return probes: one per selected model with Pi, Mirror and Vibe.
Maximum 39 generations (3 + 9 × 4) and 12 hours of active safety budget are
upper safeguards, not runtime predictions. No automatic retry. The first failed
boundary stops the sequence with its evidence retained.

The parity requests intentionally use a one-token output ceiling and may finish
with `length`; they measure tokenizer/context admission, not answer quality.
The CLI probes use the actual remaining context as their output ceiling, with
thinking and final answer sharing that space. Their four-request guard bounds
an unexpected tool loop; it is not a token-total limit for the future suite.

Each CLI gets a fresh isolated workspace containing `probe.txt`. The file holds
a fresh random value omitted from the instructions. Acceptance requires a
nonce-bearing native tool result in a subsequent backend request, an exact final
answer, successful CLI exit, unchanged workspace and confirmed process cleanup.
A zero exit status or a plausible statement that the file was read is insufficient.

This is a distinct read-only technical fixture, not a coding benchmark result.
Pi exposes its native read tool; Mirror and Vibe keep their configured native
tools inside the OS boundary. No legacy coding run receipt is relabeled or repaired
to turn this fixture into performance evidence.

## Exact admission and history

Inkling and Qwen use their own installed, hash-bound `tokenizer.json` files with
the existing pinned tokenizers runtime. Bolt uses the exact loaded GGUF runner's
`/tokenize` endpoint. Runner identity is bound to the expected model blob, live
PID/start metadata, local port and executable. The pinned official Ollama0.40.17
source shows that `shift=false` completion admission calls this tokenizer with
`add_special=true`. The GGUF metadata prefix was inspected separately; tensor
weight bytes are not claimed to have been rehashed.

The source-reviewed render-only endpoint returns before generation, although
model loading happens earlier. Explicit renderer/parser metadata selects the
Go-rendered path for these deployments, including Bolt. The GGUF's embedded
Jinja template therefore does not justify inventing a different replay encoding.
Supplied reasoning and correlated tool results cross the gateway as recorded;
reasoning omitted by a CLI is not recreated. Every completed request must match
the exact input count and actual configured context before successful completion
is exposed to the CLI.

Thinking controls in a frontend enum are not authoritative for this condition:
the gateway applies the selected native value to each request. Original frontend
controls, effective requests, token counts and supplied history remain auditable.

## Resource and containment checks

Every trial gets a fresh 30-second exclusive resource gate and an independent
60-minute worker watchdog. The watchdog composition also terminates descendants
that start separate process groups, as these CLIs do. Backend unload and an empty
postflight are required independently. Previously stopped consumer services stay
stopped; known service registrations and the MCP consumer are monitored.

The new read-only sandbox composition grants workspace reads only for the probe
file and writes only to agent state and the two exact child output files. Those
output files are diagnostic; acceptance uses the controller-owned wire evidence.
Real OS probes must confirm private-read, workspace-write, direct-Ollama and
external-network denials before the candidate starts. The gateway is the only
permitted model destination. Historical sandbox builders are unchanged.

Offline development found two issues before inference: an empty writable target
list emitted an unfiltered allow in the reused coding builder, and Node aborted
when its inherited output files lacked the needed permissions. The separate
composition removes the empty allow and admits only those two exact output files.
Failed offline diagnostics are retained. All nine installed CLI/file-read/tool-
return cycles subsequently passed with synthetic responses and no model calls.

## Limits

A small read cycle can establish basic transport, native tools, effective control
propagation and input-token parity. It does not establish software quality, all
tool types, compaction behavior, long-generation frontend timeouts, full-window
memory capacity or suite performance. Context131072 configured on a tiny prompt
is not a stress test at131072 tokens. No benchmark winner is selected by these
technical probes. Report completed cells and failures explicitly before deciding
whether to admit the wider comparison.

## Separate follow-up after the relative-path Vibe/Bolt failure

The first plan stopped at Vibe/Bolt after three parity and six Pi/Mirror probes
had passed. Four Vibe/Bolt generations completed; a fifth request was rejected
before inference by the declared guard. It was not a 60-minute timeout. The model
tried shell navigation, which the read-only probe did not permit, then guessed
the probe file inside Vibe's scratchpad. The file was not there. No file was read
successfully. Original outcome remains failed and is not a software-quality score.

Unlike the regular external coding task, the technical prompt had omitted the
absolute workspace. That is a plausible contributor, not a proven sole cause.
`core_qualification_followup.py` defines one separately frozen condition with an
absolute workspace and probe-file hint for all three Vibe models. Sampler,
thinking, read-only permission, context, deadline and four-request guard stay the
same. Initial and final derived invocations are both retained before execution.
The two unstarted original Vibe cells are not resumed inside the terminal plan.
The original failure and new condition must be reported separately.

The same follow-up also fills a distinct interface gap with three two-request
Mini JSON read/finish cycles. Those use the unchanged shared Mini native payload,
action schema, strict action parser, real read helper and observation packaging.
Only a single in-scope read and a final exact nonce are allowed; there is no
write/test execution or action repair. This covers the structured-output/action
engine, not every production Mini controller lifecycle or task family.

Nineteen original generations plus at most eighteen new generations yield a
combined ceiling of37, within the initially announced39. The new six attempts
have a six-hour theoretical active safety maximum, not a runtime prediction.
This is one prospective condition amendment within the owner's continuation
instruction, not a claim that the owner approved a new exact hash. No further
automatic recovery, unchanged-condition retry, model fallback or broad suite
follows from it. The first failed follow-up boundary stops work for feedback.

## Completed rest probes after owner feedback

The owner instructed continuation after reviewing the partial results. The
prepared original-prompt Mini cycles for Inkling and Qwen both passed. Vibe/Bolt
then read the correct file and terminated cleanly, but copied the native read
tool's line-number decoration `1→` into its final answer. Its original strict
`qualified=false` and `exact_final_nonce=false` remain unchanged.

Only the two still-unstarted Vibe cells, Inkling and Qwen, were completed in a
separate prospective continuation under unchanged criteria. Both passed. No Bolt
retry, output normalization, profile change or additional cell was performed.
All five owner-authorized rest probes are now executed: four strict passes and
one exact-answer failure, ten new generations. Across all rounds32generations
were completed, within the initially announced39.

Observed basic tool transport now covers12/12 latest model/interface cells;
strict original task success covers11/12. This decomposition is retrospective
analysis of existing component checks, not a retroactive verifier change or an
all-pass qualification claim. Future measured plans should predeclare task-score
failures separately from shared transport/safety boundaries before inference.
See [the completed results](../reports/core-profile-live-qualification-v0.2.md).
Full123-cell execution remains a separate, not-yet-started step.
