# OpenCode 1.19.0 for the coding benchmark

The macOS arm64 CLI runs from a private installation. The controller invokes
the pinned native executable directly. The npm postinstall script is unnecessary.
From the repository root, install with `npm ci --prefix integrations/opencode --ignore-scripts --no-audit --no-fund`.
The installation and the active binary have separate SHA-256 checks.

## Offline check

Run `python3 -B -m local_llm_benchmark.opencode_qualification` on macOS with
permission to start Seatbelt. The harness sees only a disposable copy of
the files listed in the case manifest. The CLI starts outside the home
directory because ancestor configuration discovery otherwise reaches
the user's OpenCode directory. User and repository data remain denied
by the OS. No personal configuration, credentials or persistent session
are passed to the CLI. A fresh loopback gateway is the only permitted peer.

The script checks the command help, effective configuration and wire traffic.
The enabled tools are read, edit, write and bash. The latter runs the public
test command or a [read-only workspace query](../../reports/coding/repository-tools-v0.4.md).
The debug catalogue contains the built-in
`customize-opencode` entry. The skill tool is denied and the system
prompt is checked for its absence. Files, child processes, executable
access, symlinks, data outside the fixture and network destinations
are checked under the actual OS policy. A separate timeout probe must
terminate the CLI and leave no owned process behind.

The four scripted trajectories cover [three new cases](../../tasks/coding/track-b/repository-cases-v0.1.md)
and the old pagination control. Each calls the simulated model ten times.
The script requests nine tools, including three prohibited operations,
a successful read after the denials and a diff of the actual edit.
A separate loop probe must stop
after four identical attempts to list the directory, before a fifth generation.
The public tests must still fail after the harmless edits. Hidden tests run
in a separate copy after exit and evidence capture. Synthetic tokens and
offline probes never enter a measured result.

## Tool feedback and loop handling, revisions 2 through 4

The [local tool adapter](../../local_llm_benchmark/opencode_tools.py) runs on
both the scripted and the real inference path. When an operation is denied,
the original event, reason and call ID are retained in a private
`wire/denial-*.json` file. The CLI receives the same tool with empty arguments.
All four pinned tool schemas require input. OpenCode rejects this before
execution and returns a tool error. The adapter checks the correlated error,
then supplies the original arguments and the actual policy explanation to the
model before token counting. The wire event stream records the safe projection.
Original rejected arguments never reach an executable tool.

Each completed tool batch counts as one turn. The controller checks the
arguments, results and contents of the writable files. It ignores tool IDs,
descriptions and time allowances. Four identical turns or three repetitions
of a two-, three- or four-turn cycle stop the attempt. Eight consecutive
fully denied turns also stop it even when the arguments change. These are
heuristics. A loop with changing outputs may escape detection.

The decision is made before the next generation. The private file
`wire/stop.json` records the cause and the turn count. A cleanly terminated
`tool_loop` counts as a failed attempt and lets the study continue.
Provider errors and safety stops pause the study. The [current offline evidence](../../reports/coding/opencode-offline-v0.4.json)
and earlier evidence from [revision 3](../../reports/coding/opencode-offline-v0.3.json)
and [revision 2](../../reports/coding/opencode-offline-v0.2.json) are separate.
The live trial described below concerns the
original adapter. A new live probe has its own output directory.

## Historical excluded trial

The first live qualification is one unscored pagination attempt with
Muse Glimmer 1.5 xhigh, seed 42, 131072 tokens per request, temperature 1,
top_p 0.95 and top_k 64. One 3600 second deadline covers the tool loop.
There is no aggregate token limit or automatic retry. OpenCode specifies
32000 max_tokens in the observed client requests. The existing profile
gateway records this and sets native num_predict from the actual remaining
context after rendering and tokenization. Usage is checked against Ollama.

The attempt needs the committed integration and a validated offline receipt.
A fresh 30 second idle gate, memory monitor, process cleanup and postflight
apply. CLI exit, agent termination, tool activity and code acceptance are
reported separately. Only this combination is tested by the live probe.
Wire logs, resolved configuration and private receipts live under ignored
`results/agentic-dry-runs/opencode-v0.1/`.
