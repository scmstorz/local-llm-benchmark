# Core profile qualification: Qwen xhigh selected, remaining probes prepared

Stand: 25. November 2026. Qwen `xhigh` is owner-selected for the next comparison.
The explicit registry is `models/core-comparison-profiles-v0.2.json`; v0.1 remains
unchanged for historical evidence. Bolt thinking=true and Inkling=max are the
other declared starting settings. These are not claims of universal optimality.

**The basic Pi/Mirror integrations pass for all three models. Full technical
admission is still open. Two new technical prompts were underspecified; their
failures remain recorded. Corrected rest probes are prepared, not executed.**

| Deployment / reasoning | Actual context and exact tokenizer count | Pi native read cycle | Mirror native read cycle | Mini JSON action cycle | Vibe native read cycle |
| --- | --- | --- | --- | --- | --- |
| Bolt / true | passed | passed | passed | passed | relative-path probe failed; absolute-path variant unstarted |
| Inkling / max | passed | passed | passed | short-prompt probe failed; original-prompt variant unstarted | unstarted |
| Qwen 3.8 / xhigh | passed | passed | passed | new coding-action probe unstarted | unstarted |

Qwen's earlier successful xhigh Mini log calibration remains valid historical
evidence; it is not a newly executed coding-action qualification here. No broad
123-cell performance comparison has started, and no model quality ranking is
derived from these technical fixtures.

## What passed

Three one-token parity probes confirmed 131072 context per request, the bound
deployed artifacts and exact agreement between input token counts and the
backend's reported usage. Bolt uses its exact live GGUF runner tokenizer;
Inkling and Qwen use their own hash-bound tokenizer JSON. Render-only calls
load the model but return before generation according to the source-reviewed
Ollama0.40.17 handlers. A tiny input is not a full-window memory stress test.

Six real Pi/Mirror probes each completed a native file-read/tool-result/final
cycle in two model calls. The fresh random file value was absent from the task
instructions. Acceptance required the value in a subsequent native tool result,
an exact final answer, unchanged workspace, successful CLI exit and owned-process
cleanup. Supplied reasoning was retained in continuations. The gateway applied
the chosen thinking and sampling controls despite narrower frontend enums.

Bolt also passed a two-call Mini structured-output cycle using the unchanged
Mini schema, strict parser, real file-read action helper and observation packaging.
That qualifies the shared JSON/action path, not every production Mini lifecycle,
write/test tool, log/document task, compaction behavior or long-generation timeout.

## First stopped condition: Vibe/Bolt with a relative-only path

In `preparation-20261125T185820Z/t10`, Bolt made three shell-navigation attempts.
The read-only fixture denied shell execution. It then guessed `probe.txt` inside
Vibe's scratchpad, where the file did not exist. Four generations completed; a
fifth wire request was rejected **before inference** by the four-call safeguard.
The attempt took 69.03 active seconds, without a timeout or resource interference.

The technical prompt had omitted the actual workspace. The regular external
coding task already provides an explicit workspace hint and permits its declared
shell tools. The missing hint is a plausible contributor, not a causally isolated
explanation or proof that Bolt/Vibe cannot work. The failed condition remains
failed. A new absolute-workspace/file-hint condition was defined uniformly for all
three Vibe models and passed offline with fixture responses; it has not run live.

## Second stopped condition: Inkling under a shortened Mini prompt

In `followup-20261125T192919Z/t02`, Inkling returned a syntactically valid finish
action saying that no native `read_file` tool was available and declining to invent
the contents. It did not request a JSON read action. The backend finished normally:
86 input tokens,1772 generated tokens including thinking,53.38 seconds active.

The custom shortened system prompt referred to a supplied schema but omitted the
explicit JSON action examples in the regular Mini system prompt. Mini executes
model-selected JSON actions through the controller rather than declaring a native
API tool. The test instructions therefore confound any conclusion about model
action selection. The result demonstrates valid structured transport but fails
the intended read cycle. It does not prove that Inkling cannot use Mini, that
reasoning max is unsuitable, or that the model lacks JSON capability.

The remaining preparation now uses the **exact unchanged original Mini v0.3
system prompt**, including its action examples. Offline tests confirm that this
prompt reaches the backend on both turns. No corrected live result is claimed.
The declared follow-up stop boundary was honored; no further model round ran.

## Counts, controls and evidence preservation

- Twelve attempted trials:10 passed and2 failed;22 completed generations and
  one additional wire request blocked before generation. No partial or unknown
  generation usage in this phase. Total5132 generated tokens, including thinking.
- Total active attempt time365.23 seconds. Idle gates, offline preparation and
  investigation are excluded. These times are telemetry, not a performance ranking.
- Context131072/request,60-minute whole-attempt watchdog,seed42,no aggregate token
  cap. Only parity probes intentionally used a one-token output cap; other calls
  had the exact remaining context available. There were no timeouts.
- All attempted postflights were empty. Final read-only inspection found Ollama
  empty and the four previously stopped consumer services still unregistered.
  No service files changed and no service was silently restarted.
- Original206 source bindings/427 artifacts and follow-up589 bindings/59 artifacts
  were verified unchanged. All112 protected historical files and the previous
  Qwen calibration freezes remain unchanged. Failed outputs are not relabeled,
  repaired or substituted by later variants.
- Offline evidence includes nine real CLI/read cycles with synthetic responses,
  the affected47-test run with one opt-in skip, three final protocol tests and
  two original-prompt composition tests. These checks overlap and are not summed
  as independent test counts. No paid judge or external generation service used.

## Prepared next action, not started

Five rest probes: Mini with the original system prompt for Inkling and Qwen;
Vibe with the absolute workspace/file hint for all three models. Reuse the passed
Bolt Mini result. At most16 new generations, yielding at most38 combined, within
the originally announced39. The five-hour theoretical active safety maximum is
not a runtime forecast. Profiles, context and per-attempt safety time are unchanged.

Preparation: `original-prompt-preparation-20261125T193758Z`.
Plan SHA256: `a915375f9afb38e07f36ed9add0a019fe9bd4e29c7419893d326ffde32c87523`.
Status: **prepared, not started; owner feedback after the failed follow-up**.
The exact invocable plan is private under
`results/agentic-dry-runs/core-profile-live-qualification-v0.1/`.

The useful next step is to finish these limited checks using the actual harness
instructions, then prepare the larger Bolt/Inkling/Qwen comparison. The writing
source/conclusion checker and other backlog topics remain deferred.

Machine-readable rows, controls, limits and trial IDs:
[core-profile-live-qualification-v0.1.json](core-profile-live-qualification-v0.1.json).
Method and source contract:
[core-profile-live-qualification-v0.1.md](../docs/core-profile-live-qualification-v0.1.md).
