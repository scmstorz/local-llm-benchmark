# Profiled core comparison: generation closed

All 123 planned trial positions are terminal. Generation closed on 2026-11-30 at
13:08:26UTC (14:08Europe/Berlin), pending semantic assessment. There are no
unstarted cells. The final controller is gone; the later read-only check found
Ollama empty and known consumer services still unregistered. No service restarts.

| Recorded outcome | Trials |
|---|---:|
| Regular lifecycle completion | 112 |
| Explicit owner interruption | 5 |
| Whole-trial watchdog timeout | 2 |
| Known native Mirror request limit | 1 |
| Transport/parser infrastructure failure | 2 |
| Resource-monitor interruption | 1 |
| Total | 123 |

Regular completion does not mean correctness or acceptance by the task verifier.
The final Qwen/Pi and Bolt/Pi supplier trials both completed; neither achieved
full deterministic acceptance. Their underlying records are preserved for the
comparison. No completed-trial count is used as a quality score.

There are 23 existing cases, 41 task/system positions per model, three selected
models (Bolt thinking=true, Inkling max, Qwen3.8 xhigh), one seed 42 attempt per
position. Same 131072 context/request, exact remaining output and 3600s whole-trial
watchdog, no aggregate token cap. The prospective Mirror deadline amendment
applies to the later continuation; the earlier failures are not relabelled.

All 123 cell freezes and 11642 artifact hashes across nine epochs were verified.
The original 494 and amendment 7 source bindings still match. No started trial
was repeated. A wrapper failure before the final launch created no epoch, trial
or generation and is retained separately. Partial token usage remains unknown
where interrupted. Owner interruptions are not model quality failures.

The existing evaluation index has 78 planned text/report positions: 73 reached
regular lifecycle completion (44 direct-text and 29 log/document positions).
These are trial counts; final-artifact existence, parseability and contract
admission must be inspected before creating semantic review bundles. Five
positions lack regular completion:034,091,107,112 and121. Missing or interrupted
answers must remain labelled rather than fabricated or silently rescored.

Next is the existing masked review and source-audit workflow. Use the original
rubrics/schemas and preserve individual judgments before analytical unmasking;
the operator already knows the model set and schedule, so this is not an
independent fully blinded judge. No paid judge or new universal metric.
Quality, latency and reliability remain separate and grouped by task family.
There is no overall winner established by this generation closeout.

See [machine-readable closeout](core-profile-comparison-generation-v0.1.json),
[study method](../docs/core-profile-comparison-v0.1.md) and
[prospective transport amendment](../docs/core-transport-amendment-v0.2.md).
