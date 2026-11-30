# Core transport amendment v0.2

This prospective amendment changes only how a narrowly identified local Mirror
deadline affects continuation of the existing core study. It does not change
the native harness, model profiles, prompts, context, seed, verifiers or the
60-minute whole-trial budget. The owner authorized diagnosis and continuation
of the 68 unstarted cells after the transport stop.

## Diagnosis and its limits

In cell055 (Bolt/Mirror), provider requests3 and4 failed after600.162s and600.296s.
Both had received thousands of reasoning SSE events, without a terminal event.
Mirror internally retried and ultimately exited0. All four public and seven
hidden code tests passed, while strict transport and the study's runtime
acceptance failed. The original infrastructure_failure, raw partial streams and
unknown partial token counts remain unchanged. This is not a retrospective pass.

The installed native agent reports0.1.8. Its corresponding release source sets
`DEFAULT_REQUEST_TIMEOUT` to600 seconds and supplies that value unconditionally
to the RPC worker's provider. The HTTP client's timeout covers the whole request,
including generation, even while reasoning deltas are arriving. The separate
HTTP `serve` interface has different configuration and was not used here.
Sources: [RPC construction](https://github.com/reflection-oss/mirror/blob/f9380337783b43804c25e5ffff60f389d311f018/mirror-agent/src/main.rs#L200),
[request timeout](https://github.com/reflection-oss/mirror/blob/f9380337783b43804c25e5ffff60f389d311f018/mirror-agent/src/providers/llm.rs#L19).

Version, source code path and observed timing jointly support the diagnosis.
A reproducible binary build against that source commit is not claimed. The
ten-minute limit remains a property of the pinned native harness; no binary
patch, dependency update, different protocol or fork is introduced to hide it.

## Prospective classification

Only future Mirror cells may be classified as a local harness task limit when
all of the following agree:

- The native process completed with no launch error or whole-trial timeout,
  and its existing process cleanup passed.
- Every failed core request is BrokenPipeError on the OpenAI completions route,
  with completed profile and context admission.
- The corresponding provider journal has exactly the same failed sequences,
  BrokenPipeError and a duration between590 and630 seconds. This tolerance
  allows time to observe the closed socket after the native600s deadline.
- Both recorded payloads are byte-identical. The recorded native stream is
  valid JSON, includes reasoning and has no error or successful terminal event.
- All existing parent resource monitoring, source/deployment identity checks,
  OS acceptance, watchdog and empty-backend cleanup checks remain in force.

Such a cell becomes `task_limit`, exits0 to the parent, and keeps a false full
acceptance result. Its raw wire failures remain failed. The existing artifact
verifier result is retained separately, so correct code and failed strict
transport are both visible. Missing partial usage stays unknown.
Unknown, early, contradictory or differently typed transport faults still stop
the study. Foreign activity, context accounting errors and unsafe cleanup always
retain the original global stop. Native internal retries are recorded; this
amendment adds no retry and never repeats a benchmark cell.

## Scope and evidence

`core_comparison_transport.py` composes the old controller in a scoped context.
The old runtime source files and all prior results remain byte-identical.
The amendment binds the old plan hash, all55 old cell freezes, both old epoch
freezes, its own source/test/method files, the diagnostic source snapshots and
the installed native binary. The original494 bindings are verified as well.

Only cells056..123 may start. Cells034 (owner interruption) and055 (historical
infrastructure failure) are not retried or rescored. The remaining active safety
allowance is at most68hours, not a runtime forecast. There is no aggregate token
cap. Conditions must be labelled with the amendment rather than silently pooled
as identical execution policies. Semantic text/source review remains pending
under the existing contracts.

The new owner authorization records the actual instruction to diagnose and
continue. It does not claim that the owner separately approved the resulting
hash. Preparation and fixture tests use no model generation. Live continuation
starts only after the amendment, tests and source are frozen and committed.
