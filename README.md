# Local LLM Benchmark Lab

A reproducible benchmark suite for answering a practical question:

> Which local LLM deployment is good enough for a specific real-world task,
> and what quality, latency, reliability, and system trade-offs does it make?

The suite runs models through [Ollama](https://ollama.com/) on one local
machine. It currently covers German-language summarization, difficult
knowledge explanations, source-grounded professional writing, direct coding,
agentic coding, read-only log incident analysis and multi-format document decisions.

The [blind browser game comparison](tasks/falling-blocks/v0.1/README.md)
gives five local coding models up to one hour each with Mistral Vibe.
The player rates each original falling-block game before revealing its author.

The [chess coaching pilot](reports/chess-harness-pilot-v0.1.md) explores how
to explain a move using engine analysis and guided questions. A
[follow-up with twelve new positions](reports/chess-transfer-pilot-v0.1.md)
tests how far the first set of explanation rules transfers.

## Creativity across six German tasks · 30 December 2026

[Results by task and profile](reports/creativity-v0.2.md)
· [Tasks and study design](tasks/creativity/v0.1/README.md)
· [Blinded review](tasks/creativity/v0.2/README.md)

Across 13 profiles, the reviewer would keep working with 121 of 226 completed
drafts. A separate review found a core error in 70 of those drafts and judged
58 of the errors fixable with a local change. Both reviews used the same
judge model in separate contexts.

## Five coding harnesses · 27 December 2026

[Comparison in German](reports/coding/coding-harness-comparison-v0.4.md)
· [All 120 attempts](reports/coding/coding-harness-comparison-v0.4.json)
· [Three repository tasks](tasks/coding/track-b/repository-cases-v0.1.md)

Muse Glimmer passed 30/30 attempts. Pi led with 21/24 full passes across
the four models. OpenCode passed 20/24 and was faster in 18 of the 20
matched trials both passed. The report separates code correctness from
transport failures and examines the tool interface problems seen with Flint.

The [follow-up diagnostics](reports/coding/repository-diagnostics-v0.5.md)
cover the gateway handoff, OpenCode denials and Flint's Mini and Vibe failures.
The [next three coding tasks](tasks/coding/track-b/repository-cases-v0.2.md)
have passed offline checks across all five harnesses. Results from the
ongoing comparison are excluded from this release.

## Cascade 3 and the two Qwen profiles · 26 December 2026

[Comparison in German](reports/cascade-3-vs-qwen-v0.1.md)
· [Results by task and seed](reports/cascade-3-vs-qwen-v0.1.json)
· [Cascade profile](docs/cascade-3-suite-v0.1.md)

Cascade completed 80 of 86 attempts normally. It passed all six coding
attempts with Mini. In 34 paired text comparisons, the reviewer preferred
the archived Qwen 3.8 answer every time. The report separates task results,
waiting time and factual errors. The earlier ten-profile dashboard is unchanged.

## Muse Glimmer and Qwen · December 2026

The [Qwen 4 and Qwen 3.8 comparison](reports/qwen4-vs-qwen38-v0.1.md)
and [Muse Glimmer comparison](reports/muse-glimmer-1.5-vs-qwen-v0.1.md)
cover 86 attempts per profile. Qwen 3.8 scored higher than Muse on 25 of
34 texts. In direct comparisons reviewers preferred Muse on 28 of 34.
The [summary follow-up](reports/summary-review-v0.1.md) reuses the same
twelve summaries to examine the disagreement. The [verification audit](reports/automatic-evaluation-audit-v0.1.md)
examines how automated evidence checks affected earlier scores.

## Ten-profile comparison · 14 December 2026

**[Zehn lokale Modellprofile im Vergleich (Deutsch)](reports/comprehensive-comparison-with-ripple-v0.1.md)**
· [Offline dashboard](reports/comprehensive-comparison-with-ripple-v0.1.html)
· [Results by task and seed](reports/comprehensive-comparison-with-ripple-v0.1.json)
· [Evaluation method](docs/comprehensive-evaluation-v0.1.md)

Download the HTML file and open it locally to filter by task and workflow
or highlight a model.
The ten profiles cover the same 25 tasks and 43 task/workflow combinations,
each with two seeds. Of 860 attempts, 817 finished normally. The comparison
includes the [two Mistral profiles](reports/comprehensive-comparison-with-mistral-v0.1.md)
and [Ripple](docs/ripple-suite-v0.1.md). Earlier results are carried forward.

Qwen 3.8 xhigh led on knowledge and summarization. Gemma 4 produced four
usable German practical texts in four attempts. Inkling 2 Mini max passed
29 of 30 coding attempts. Ripple passed two of six coding attempts directly
and six of six each with Pi and Vibe. The writing judgments come from Codex
reviewers with model labels hidden. These are small development samples,
and runtime versions and model settings varied across rounds.

## Earlier studies and core suite

The original core suite covers **23 cases in six families**.
The [core-suite workflow](docs/core-suite-v0.1.md) joins the existing runners
through one offline task/system catalog, arbitrary-deployment command planning
and a coverage view. There are 35 applicable task/system combinations per
deployment; model names are registered separately. The
[first comparison template](tasks/core-first-comparison-v0.1.json) selects six
representative tasks and ten cells per deployment, with its candidate and
runtime deliberately unbound. Structured extraction and normalization is
reserved for the next suite version.

The [profiled Bolt/Inkling/Qwen comparison](reports/core-profile-comparison-assessment-v0.1.md)
now covers all 23 cases and 41 task/system positions per deployment (123 total),
including Mirror CLI and Mistral Vibe on coding. Its 44 direct-text judgments,
43 pairwise comparisons and 29 log/document source reviews were frozen before
analytical unmasking. Qwen xhigh leads the three text-family means; Inkling max
is faster on knowledge and summaries. Coding success, transport failures,
censored attempts and source grounding remain separate. This single-seed
development comparison does not establish a universal model or harness winner.

In the [systematic six-model comparison](reports/comprehensive-comparison-assessment-v0.1.md),
Qwen, Gemma, Inkling, Bolt, Lightning and Ornith each cover the
same 25 tasks and applicable systems with two repetitions (516 positions).
The common review froze 204 text judgments, 510 pair comparisons and 124
structured-output source audits before analytical unmasking. Qwen xhigh leads
summary and knowledge quality; Inkling has the most accepted coding attempts
(29/30); Gemma delivers four usable practical German texts out of four with
strong readability. The two practical cases remain known calibration material.

497 positions ended regularly, which does not establish correctness. Strict
structured acceptance is low: 13/72 logs and 14/60 document decisions. In the
supplier case, 21/22 submitted reports make the correct core decision while
0/24 attempts meet every evidence/action requirement. A possible log-verifier
gap for equivalent evidence is documented without revising frozen results.
The [machine-readable results](reports/comprehensive-comparison-assessment-v0.1.json)
retain both seeds, denominators, failures, profiles and provenance. The fixed
25 supplemental attempts replace only specified external gaps; genuine failures
remain. See the [original preparation](reports/comprehensive-comparison-preparation-v0.1.md),
[technical qualification](reports/comprehensive-qualification-v0.1.md) and
[plan/evaluation freeze](reports/comprehensive-study-readiness-v0.1.md) for the
prospective conditions. This is development evidence, not a held-out universal
model or harness ranking.

The [selected first cohort](models/cohorts/core-first-comparison-2026-10-17.json)
binds installed Qwen 3.8, Gemma 4 MLX and Nemotron 3.5 Lightning MLX under
Ollama 0.40.5. Its [first comparison results](reports/core-first-comparison-20261017.md)
cover six tasks and all thirty task/system/deployment cells, with no restarted
attempts. Task quality, deterministic checks, runtime, strict output and source
grounding are reported separately. Each cell is one observation.

The [Ornith extension](reports/core-ornith-extension-20261017.md) adds ten new
Ornith 1.5 cells and explicitly reuses the thirty exact reference measurements.
Its separate four-model text evaluation judges all twelve saved warm answers
anew; earlier scores stay unchanged. The joint view distinguishes model,
backend and harness effects, and discloses the later execution window and
partial cognitive blinding.

The [selected text confirmation](reports/quality-stochasticity/core-text-confirmation-v0.3.md)
adds three fresh warm answers per selected model/task condition. Qwen wins all
three Bayes pairs and Ornith all three writing pairs. Ornith repeats the same
material Bayes errors in three identical answers; Nemotron repeats its writing
productivity-direction error in two of three. This is fixed-setting repeatability
evidence with partial blinding, not a reliability probability or universal rank.
See the [protocol](docs/quality-confirmation-v0.3.md) for the twelve cold companions
and twelve measured warm generations.

The additive [coverage reader 0.2](docs/core-records-v0.2.md) also handles Pi's
separately recorded deployment admission: missing native identity stays unknown
unless the exact plan-bound pre-inference gate and final run hash validate it.
Existing task definitions, raw records and historical scores are unchanged.

The additive [coverage reader 0.3](docs/core-records-v0.3.md) recognizes the
native direct-coding execution/verification completion fields while preserving
failed outcomes, identity checks and the original records.

This is a personal benchmark lab, not a universal leaderboard. Its unit of
comparison is a deployed system, not a model name in isolation:

```text
task × model artifact × quantization × Ollama version × hardware/OS
     × context × inference settings × prompt × harness × verifier
```

## Why this project exists

Public benchmarks rarely answer the questions that matter in daily work. A
model can be excellent at summarizing a paper and weak inside a coding agent;
another can be fast enough to become the better default despite a small quality
gap. Quantization, runtime, context length, output protocol, tools, and
verification can change the result again.

This project therefore keeps four outcome layers separate:

- **quality** — is the answer accurate, complete, useful, and well calibrated?
- **performance** — how long did successful generation or task completion take?
- **reliability** — did the runtime and output contract complete successfully?
- **trajectory** — for agents, how many turns, tools, tests, retries, and tokens
  were needed?

It deliberately does not combine them into one opaque benchmark score.

## Current scope

### Track A: direct model capability

The model receives one frozen prompt without an agent loop.

- 3 English-to-German article and research-paper summaries
- 10 difficult German knowledge and transfer questions
- 2 German source-grounded professional-writing tasks
- 3 deterministic coding fixtures in Python, JavaScript, and PHP

### Track B: complete agent systems

The task and verifier remain fixed while the complete harness changes.

- a project-owned minimal JSON-action harness
- Pi coding agent, exactly pinned to version `0.84.4`
- 3 coding tasks with public and candidate-hidden tests
- 3 synthetic, multi-file log incident investigations with read-only tools

A first read-only multi-format decision case now has a tested semantic contract
for Word, PDF and Excel evidence. All three binary sources are qualified, while
the common canonical extraction is now schema-validated, reproducible and
qualified. Its bounded real-artifact backend and the complete Mini and pinned
Pi surfaces are also qualified. Excluded smokes for accepted Mini v0.1 and
corrected Pi v0.3 both passed all 11 semantic checks. The Pi result required
deterministic removal of surrounding text and therefore did not pass strict
transport. These are qualification outcomes, not measured evidence. See the
[v0.1 design and gate status](docs/multi-format-document-analysis-v0.1.md).
A separate 15-cell measured sweep is now complete: the five active-default
deployments each ran once over the common canonical representation, Mini v0.1
and Pi v0.3, with no retries. All resource gates passed. The result is 2/15
semantic successes and 12/15 strict transports; a separate prose audit accepts
7/13 parseable reports and both deterministic successes. Track A and the two
complete Track B systems remain separately reported.
A separately hash-authorized Qwen 3.8 follow-up is complete: three fresh
attempts per unchanged condition, nine cells total, no retries and no reuse of
the original observations. Mini passed semantics, prose review and strict
transport in 3/3 attempts. Pi passed semantics and prose review in 2/3 but
strict transport in 0/3. Canonical Track A failed semantics in 3/3 despite
strict transport. These are bounded consistency counts, not a population
reliability rate or universal ranking. See the
[deterministic report](reports/agentic/multi-format-qwen38-confirmation-v0.1.md)
and [separate prose audit](reports/agentic/multi-format-qwen38-confirmation-v0.1-quality-audit.md).

A second transfer case is now qualified offline through both complete Track B
systems without model contact. The
supplier-award case changes the task from independent regional gates to a
filter-then-rank decision: Atlas and Boreal are eligible, Cedar is cheapest but
fails signed-final assurance, and Delta fails formula-derived capacity
headroom. Its real DOCX, PDF and XLSX sources passed structural and full visual
QA; the 16-record canonical extraction rebuilds exactly from their frozen
bytes, and a bounded read-only artifact API returns the same records. Mini v0.2
and Pi v0.4 use those exact backend bytes. Pi v0.4 adds a schema-constrained
`finish_report` tool so only one validated structured report is admitted; a
real no-inference 13-check Seatbelt acceptance passed. The excluded smoke has
now completed under a separately frozen Ollama 0.40.2 execution identity,
retaining the original never-executed 0.33.2 preparation. Pi v0.4 ran once,
then Mini v0.2 once, without retry. Both runtime executions and strict transports
passed, and both selected the correct primary/reserve and supplier blockers.
Pi passed 11/12 frozen checks; Mini passed 10/12, including an exact-citation-set
failure caused by an extra valid source. A separate prose review rejects both
for calling the unsigned draft signed. Both Ollama postflights were empty.
These are excluded functionality observations, not model-ranking evidence.
See the [runtime amendment](docs/multi-format-transfer-smoke-runtime-v0.3.md),
[deterministic report](reports/agentic/multi-format-transfer-smoke-v0.3.md) and
[separate review and measurement limits](reports/agentic/multi-format-transfer-smoke-v0.3-quality-audit.md).

An offline follow-up adds explicitly versioned corrections: supplier verifier
2.1.0 accepts additional known conflict citations while retaining every required
anchor, and metrics 0.2.0 separates artifact operations from completion and
keeps unavailable request totals unknown. The historical checks and prose
judgments remain unchanged. See the
[correction contracts and usage](docs/multi-format-verification-v0.3.md) and
[corrected metrics](reports/agentic/multi-format-transfer-smoke-v0.3-metrics-v0.2.md).

Future supplier runs can select those corrections at preparation through
`local_llm_benchmark.supplier_execution`. It binds evaluation 0.3 and metrics
0.2 to a distinct complete-system identity while reusing Mini v0.2 or Pi v0.4.
Both finalization kernels use verifier 2.1.0 through that new entry point;
historical runs cannot be adopted or rescored. The core-suite registry routes
future supplier cells through this path.

A separate excluded readiness pair has now exercised this path under Ollama
0.40.5 while a background model download was declared. Both systems completed
with strict transport and verifier 2.1.0 / metrics 0.2.0. Each passed 11/12
deterministic checks: Mini missed reassessment after new evidence; Pi missed
the policy anchor in its dashboard-conflict citation list. Separate prose
review accepts Pi and rejects Mini's signed-draft claim. These are functionality
observations, with no timing comparison or promotion into the future measured
matrix. See the [readiness report](reports/agentic/core-runtime-readiness-v0.1.md).

OpenCode has a qualification card but is not yet admitted to measured runs.

### Current and planned studies

Most current results are capability screens with one observation per cell. Two
two-model, two-case quality-stochasticity studies are now complete: one on
summary and source-grounded writing, and one on difficult general knowledge.
Separate study modes cover:

- quality stochasticity, with two initial repeated studies complete;
- performance and reliability distributions, with v0.1 frozen for Qwen 3.8
  and Ornith;
- context scaling;
- multi-model collaboration;
- eventually, capability-aware model routing.

The routing goal is not to use the strongest model everywhere. It is to find
the smallest or fastest system that reaches a task-specific verified-success
threshold, with escalation when a strong verifier detects failure.

## Selected findings

These findings describe the tested local configurations and task set. They are
not claims about model families in general.

| Evidence block | Main observation |
| --- | --- |
| 15-case direct text cohort | Gemma 4, Muse Glimmer, and Qwen 3.8 were tightly grouped at the top; Gemma had no hard output failures. |
| 13-case Ornith comparison | Ornith combined the highest observed mean quality with Qwen-3.6-like warm latency; Glimmer still won more individual cases. |
| Repeated German text quality | Glimmer won 5/5 METR-summary pairs; Ornith won 5/5 source-grounded-writing pairs and avoided Glimmer's recurring historical/current claim error. |
| Repeated difficult knowledge | Qwen 3.8 and Glimmer split direct pairs 5–5; Qwen had the markedly narrower score ranges and the safer observed quality floor. |
| Performance and reliability v0.1 | Both Qwen 3.8 and Ornith completed 40/40 requests; Ornith had 22% lower controlled median wall time and 29% higher controlled median decode throughput. |
| Agentic coding with pinned Pi | Qwen 3.8 was the only model to verify all 3/3 Python, JavaScript, and PHP tasks. |
| Pi versus the Mini harness | Pi verified 9/15 cells and Mini 6/15, but opposite task-model interactions rule out a universal harness ranking. |
| Agentic log analysis | All 27 completed reports found the central incident mechanism, yet only 1/30 satisfied the entire deterministic semantic contract. |

The last result is especially important: a strict structured verifier and a
human or fixed-LLM review of free-text claims measure different things. A model
can diagnose the central problem correctly while omitting required evidence
roles, overstating a claim, or violating an output contract.

Start with the curated reports:

- [direct text results](reports/challenger-sweeps/september-2026-model-cohort-quality.md)
- [Ornith late-challenger study](reports/challenger-sweeps/ornith-1.5-35b-quality.md)
- [repeated German text quality study](reports/quality-stochasticity/text-quality-v0.1.md)
- [repeated difficult-knowledge study](reports/quality-stochasticity/knowledge-quality-v0.2-analysis.md)
- [selected core text confirmation](reports/quality-stochasticity/core-text-confirmation-v0.3.md)
- [Performance and Reliability Study v0.1 interpretation](reports/performance-reliability/performance-reliability-v0.1-analysis.md)
- [Performance and Reliability Study v0.1 protocol](docs/performance-reliability-v0.1.md)
- [Coding Track A](reports/coding/coding-track-a-v0.1.md)
- [Pi versus Mini agentic coding](reports/coding/track-b-pi-vs-mini-system-comparison-v0.3.md)
- [agentic log incident sweep](reports/agentic/log-incident-capability-sweep-v0.5.md)
- [log-report grounding audit](reports/agentic/log-incident-capability-sweep-v0.5-quality-audit.md)

## Methodological rules

- Store every raw run; derive reports later.
- Record exact model tags and digests, runtime version, inference parameters,
  prompt and task versions, and harness configuration.
- Separate cold start from warm inference.
- Keep runtime success, output validity, verifier success, and judged quality
  as distinct fields.
- Use deterministic verification whenever the task permits it.
- Use source-grounded rubrics for open-ended answers.
- Freeze task, prompt, rubric, execution order, and model identities before a
  measured comparison.
- Rejudge newcomers jointly with exact incumbent responses instead of comparing
  scores produced in different judge sessions.
- Never report P90, P95, P99, or reliability probabilities from tiny samples.
- Preserve failures and interrupted attempts instead of silently dropping or
  retrying them.
- Keep development cases separate from future private holdouts.

All quality rubrics use a 0–100 scale, but their category weights are
task-specific. A cross-task mean is only a descriptive summary of this personal
task mix, not a universal intelligence score.

See [benchmark design](docs/benchmark-design.md),
[study modes](docs/study-modes.md), and the
[coding/routing roadmap](docs/coding-routing-roadmap.md) for the full rationale.

## Requirements

- Python 3.11 or newer
- a local Ollama server
- at least one installed Ollama model
- Node.js 22.19 or newer only for the pinned Pi integration
- PHP 8.4 only for the PHP coding fixture
- macOS for the current Pi Seatbelt sandbox implementation

The core Python package has no third-party runtime dependencies.

## Installation

```bash
git clone https://github.com/scmstorz/local-llm-benchmark.git
cd local-llm-benchmark
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Make sure Ollama is running and pull a model you want to test:

```bash
ollama pull qwen3.6:35b-a3b-mxfp8
```

Model availability and memory requirements depend on your Ollama installation
and hardware. The model names in this repository are exact local deployment
identities, not installation recommendations.

## Quick start

The general-knowledge cases are fully reproducible from the public repository.
They ask the candidate to answer from internal knowledge while a frozen,
project-authored source dossier is reserved for evaluation.

Run one model on one case:

```bash
local-llm-benchmark run \
  --model qwen3.6:35b-a3b-mxfp8 \
  --case tasks/general-knowledge/dev/medical-screening-bayes/case.json
```

Compare several models with one explicit cold run followed by one warm run:

```bash
local-llm-benchmark compare \
  --models qwen3.6:35b-a3b-mxfp8 qwen3.8:27b-mlx \
  --case tasks/general-knowledge/dev/medical-screening-bayes/case.json
```

Raw requests, Ollama streams, responses, deployment metadata, deterministic
checks, and blinded judge bundles are written below `results/` and ignored by
Git. The runner never calls a paid judge API. Quality judgment is a separate,
explicit workflow.

For repeated quality studies, the additive v0.2 evaluation pipeline enforces
the order `scalar freeze -> pairwise freeze -> model reveal`. It validates each
judge result against the exact case schema, hashes both immutable freezes, and
only then reads private model mappings and performance data to generate
separate quality, reliability, variation, error, pairwise, and latency
aggregates:

```bash
python3 -m local_llm_benchmark.quality_evaluation_v02 init \
  --study-dir results/quality-stochasticity/studies/STUDY-ID

python3 -m local_llm_benchmark.quality_evaluation_v02 status \
  --study-dir results/quality-stochasticity/studies/STUDY-ID
```

See the [Quality Evaluation Pipeline v0.2](docs/quality-evaluation-v0.2.md)
for the complete result-file contracts and reveal workflow. The previously
published v0.1 quality study remains a historical, manually frozen evaluation;
it is not retroactively represented as a v0.2 pipeline run.

The completed second repeated-quality study is the
[General-Knowledge Quality Stochasticity Study v0.2](docs/quality-stochasticity-knowledge-v0.2.md).
It compares Qwen 3.8 with Muse Glimmer on one quantitative and one conceptual
transfer case, with five fresh repetitions per condition. Its preparation did
not call Ollama; the later live phase completed 20/20 measured units and used
Evaluation Pipeline v0.2 before reveal. See the public-safe
[interpretation](reports/quality-stochasticity/knowledge-quality-v0.2-analysis.md).

Inspect all commands:

```bash
local-llm-benchmark --help
local-llm-benchmark run --help
```

Run the dependency-free test set supported by a sanitized public clone:

```bash
python3 scripts/run_public_tests.py
```

The complete local research test suite additionally depends on the pinned Pi
installation, private source fixtures, and historical commits that are
intentionally absent from the clean public history.

## Recurring model onboarding

New models do not require runner changes or a new task-suite version. Register
the exact installed deployment without loading it or running inference:

```bash
local-llm-benchmark model-register --models \
  granite4.2:30b \
  nemotron-3.5-lightning:30b-mlx \
  gemma4:31b-mlx
```

Registration stores the Ollama tag, digest, metadata, and runtime version. If a
tag later points to a different digest, it becomes a new deployment identity
instead of replacing old evidence.

Run one deployment across the current 15-case direct-text manifest:

```bash
local-llm-benchmark suite \
  --model gemma4:31b-mlx \
  --suite tasks/capability-suite-v0.3.json
```

The complete suite includes copyrighted source material and personal writing
inputs that are intentionally not redistributed. A public clone can run the
general-knowledge subset immediately; summarization and source-grounded writing
cases require the private inputs declared in their case metadata.

Resume an interrupted append-only sweep without repeating completed cases:

```bash
local-llm-benchmark suite-resume \
  --sweep-dir results/sweeps/SWEEP-ID
```

See [model onboarding](models/README.md) for cohort manifests, challenger
bundles, lifecycle states, and retirement policy.

## Deterministic coding benchmarks

The [three new repository tasks](tasks/coding/track-b/repository-cases-v0.1.md)
cover a Git merge, a stock import interrupted by a service failure and a
public export for a research tool. Their offline checks are complete.
They are separate from the historical 86-attempt suite.

Validate a fixture and confirm that its intentionally incomplete baseline is
red:

```bash
local-llm-benchmark coding-check \
  --case tasks/coding/dev/async-cache-coalescing/case.json
```

Generate one direct, non-agentic Track A attempt:

```bash
local-llm-benchmark coding-run \
  --model qwen3.8:27b-mlx \
  --case tasks/coding/dev/pagination-cycle-guard/case-whole-file-v1.2.json
```

Candidate code is installed in a disposable fixture copy. Public tests and
candidate-hidden tests are recorded separately. Read
[the coding track documentation](tasks/coding/README.md) before executing
untrusted model output.

## Agentic coding

Track B compares complete systems rather than pretending the harness is a
neutral wrapper. The Mini harness and pinned Pi adapter use the same task
fixtures and final deterministic verifier, but differ in prompt, protocol,
tools, context handling, and recovery behavior.

The additive [Mirror and Mistral Vibe integration](integrations/external-cli-v0.1.md)
provides pinned, isolated CLI adapters for the same three coding cases. Real-CLI
qualification uses synthetic local responses to exercise tools and containment;
it is separate from a model smoke or measured capability result. The existing
core registry and historical results remain unchanged.
The [qualification report](reports/coding/external-cli-qualification-v0.1.md)
records the exact native-tool matrix, containment checks and interpretation limits.
The separate [v0.2 condition](integrations/external-cli-v0.2.md) adds an explicit
workspace hint and increases Mirror's response ceiling for normal-budget
development checks. Select it with `prepare --condition v0.2`; the original
condition remains the default.
Its [normal-budget results](reports/coding/external-cli-normal-budget-v0.2.md)
show passing code from both systems: Vibe finishes in about 12 minutes, while
Mirror reaches the 15-minute deadline after producing passing code. These
single-task development checks remain excluded from measured core coverage.

Mini separates the Ollama call from action execution:

```bash
local-llm-benchmark coding-agent-mini-start \
  --model qwen3.8:27b-mlx \
  --case tasks/coding/dev/php-payment-result-migration/case.json

local-llm-benchmark coding-agent-mini-call \
  --run-dir results/agentic-runs/agentic-run-ID

local-llm-benchmark coding-agent-mini-step \
  --run-dir results/agentic-runs/agentic-run-ID
```

Repeat the final two commands as directed by the persisted state.

Install the pinned Pi integration separately:

```bash
cd integrations/pi
npm install --ignore-scripts
npm test
cd ../..
```

Prepare and qualify a Pi run before live inference:

```bash
local-llm-benchmark coding-agent-pi-prepare \
  --model qwen3.8:27b-mlx \
  --case tasks/coding/dev/php-payment-result-migration/case.json

local-llm-benchmark coding-agent-pi-sandbox-check \
  --run-dir results/agentic-runs/pi-agentic-run-ID
```

The live trajectory and hidden final verification are deliberately separate.
See the [pinned Pi integration](integrations/pi/README.md) and
[Track B contract](tasks/coding/track-b/README.md) before running them.

## Safety

Coding and agentic benchmarks execute candidate-generated code. Do not run
them directly on a trusted working tree. The suite uses disposable fixture
copies and separates model access from final verification, but a standalone
deployment must still provide an explicit OS or container sandbox.

The current Pi backend uses a deny-by-default, run-specific macOS Seatbelt
profile and an adversarial acceptance suite. Apple deprecates `sandbox-exec`,
so this is a versioned experimental boundary, not a permanent portable
sandbox.

## Repository layout

```text
local_llm_benchmark/  Python runner, adapters, verifiers, and reports
tasks/                Versioned cases, prompts, fixtures, and contracts
models/               Deployment catalog, lifecycle, and cohort manifests
capabilities/         Harness capability inventories and isolation profiles
integrations/pi/      Exactly pinned external Pi integration
tests/                Offline unit and qualification tests
reports/              Curated public-safe result artifacts
docs/                 Benchmark methodology and roadmaps
results/              Ignored raw runs and private evaluation bundles
data/private/         Ignored copyrighted and personal benchmark inputs
```

## Publication boundary

The public repository is exported from a richer local research repository.
Private source texts, raw responses and rendered private prompts, candidate
mappings, machine-specific run paths, personal inputs, screenshots, and
internal chronological notes are excluded. Sanitized aggregate experiment IDs
remain in curated reports for provenance. The export is generated from an
explicit allowlist and scanned before push.

See [PUBLICATION.md](PUBLICATION.md) for the exact boundary and
[RELEASING.md](RELEASING.md) for the reproducible, locally gated update
procedure.

## Releases and versioning

Project releases version public repository snapshots. Task, prompt, verifier,
harness and study-protocol versions remain independent immutable identifiers;
for example, a task protocol named `v0.5` does not imply project release
`v0.5.0`. See [CHANGELOG.md](CHANGELOG.md) for tagged release scope and
interpretation boundaries.

## License

Copyright 2026 Sacha Storz.

Project-owned code, documentation, prompts, synthetic fixtures and reports are
licensed under the [Apache License 2.0](LICENSE). Third-party dependencies,
model artifacts and externally published source material remain subject to
their respective terms; the project license does not relicense them.

## Status and limitations

- The project is experimental and currently optimized for one local macOS
  setup.
- Most result cells have `n=1`; they map observed capability, not reliability
  or latency tails.
- Interactive LLM judgment improves open-ended evaluation but remains a source
  of judge variance and possible identity inference.
- Development prompts and public verifier fixtures are not hidden test sets.
- Model, Ollama, and harness updates create new deployment conditions and must
  not be silently pooled with old results.

Contributions and issue reports are welcome once the public workflow has been
used outside the original environment.
