# Public release policy

This project is developed in a local research repository that contains more
material than the public GitHub repository. Public releases are clean snapshots
with their own history. The local research history is never pushed directly.

## Included

The public snapshot is built from an explicit allowlist:

- Python package code and offline tests;
- versioned benchmark tasks, prompts, synthetic fixtures, and verifier
  contracts;
- model catalog, lifecycle policy, and cohort manifests;
- harness capability inventories and isolation profiles;
- the exactly pinned Pi integration;
- curated Markdown and JSON reports and the self-contained comparison dashboard;
- methodological documentation;
- root packaging and repository documentation; and
- the public-snapshot exporter itself.

## Excluded

The following remain local even if they are tracked in the research history:

- copyrighted source articles and paper text;
- personal writing inputs and non-public holdouts;
- local notes, personal chess training logs and the sensitive refusal study,
  including its prompts, review materials and dedicated code;
- rendered prompts containing private inputs, raw responses, Ollama event
  streams, and agent trajectories;
- candidate-to-model mappings and interactive judge bundles;
- owner-bound practical calibration plans and experimental workflow-draft bundles;
- raw run directories and machine-specific paths (sanitized aggregate
  experiment IDs may remain in curated reports);
- screenshots and other case-study working assets;
- the chronological research diary and mutable project status notes; and
- editor, environment, dependency, cache, and build artifacts.

The profiled-core assessment export removes opaque judge candidate IDs from
cell records while keeping numeric results and run IDs. The Flint and Mistral
assessments use compact JSON to meet the public file size limit. The export
leaves the frozen research files and all task fixtures unchanged.

The Mistral and Ripple JSON files store repeated defaults in `by_case_defaults`.
To read a case, merge the defaults first, then the case's own fields. Each
`seed_results` array is complete. For Mistral only empty `reading_means`
objects are omitted. The digest in the Mistral report refers to the original
indented file. To reproduce it, restore the fields in the order of a case
with reading scores and serialize with Python's `json` module.

```python
import hashlib
import json
from pathlib import Path

path = Path("reports/comprehensive-comparison-with-mistral-v0.1.json")
data = json.loads(path.read_bytes())
defaults = data.pop("by_case_defaults", {})
fields = next(row for row in data["by_case"] if row.get("reading_means"))
for row in data["by_case"]:
    if "reading_means" not in row:
        restored = {**defaults, **row}
        row.clear()
        row.update((key, restored[key]) for key in fields)
original = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
print(hashlib.sha256(original.encode()).hexdigest())
```

Project-authored reference dossiers are public where they summarize and cite
sources without reproducing them. All log-incident fixtures are synthetic.
Binary benchmark fixtures are admitted only by exact path and frozen SHA-256;
unknown or changed binary files fail the public-snapshot audit.

## Reproducible release preparation

The recommended update workflow uses a dedicated, clean clone of the public
repository. After fetching and fast-forwarding that clone to `origin/main`, run
the following command from a clean, committed research worktree:

```bash
python3 scripts/prepare_public_release.py /path/to/public-clone
```

The command exports the allowlisted snapshot, audits it, synchronizes it into
the public clone, audits the synchronized tree, checks its diff and runs the
public offline tests. It refuses an unsafe or stale release worktree and never
commits or pushes. The complete diff and Git author identity must still be
reviewed manually.

See [RELEASING.md](RELEASING.md) for the full release checklist.

## Low-level reproducible export

Create a snapshot only from a clean committed worktree:

```bash
python3 scripts/export_public_snapshot.py /tmp/local-llm-benchmark-public
```

The exporter copies only tracked allowlisted paths and prints every tracked
path it excluded. It refuses to overwrite a non-empty destination.

Run the repository-owned privacy, file and local-link gate before creating a
Git history:

```bash
python3 scripts/audit_public_snapshot.py /tmp/local-llm-benchmark-public
```

The exported directory is then audited as a new repository. At minimum:

```bash
cd /tmp/local-llm-benchmark-public
git init
git add -A
git diff --cached --check -- README.md PUBLICATION.md scripts
python3 scripts/run_public_tests.py
git status --short
```

The initial root snapshot preserves byte-identical frozen benchmark artifacts,
including a few historical Markdown hard breaks and extra final blank lines.
Running `git diff --cached --check` over the entire root addition would flag
those bytes. Do not reformat hash-bound artifacts merely to make that initial
check quiet. The scoped command above checks the newly maintained release
surface; normal later commits should use an unscoped `git diff --check`.

The full research-repository test suite is a separate gate. It additionally
depends on locally installed Pi packages, non-redistributed source fixtures and
the private commit history referenced by frozen experiment plans; it is not a
valid command for a clean public snapshot.

Before a push, also inspect the staged path list, complete diff and URLs
manually. A dedicated scanner such as Gitleaks may be added later, but it does
not replace the repository-owned gate or manual inspection of benchmark
content.

GitHub CI is deliberately deferred. If added, it should run only fast public
software tests on pull requests and manual invocation, never Ollama or model
benchmarks. Because a pushed branch is already public, CI cannot replace the
local privacy gate.

## History boundary

The public `main` branch begins with the first sanitized snapshot. Subsequent
public releases should be built from this same allowlist and committed on top
of the public branch. This retains a useful public history without disclosing
files that existed only in the local research history.

The local research branch and public branch are intentionally not expected to
share ancestry.

## Licensing

Project-owned content is published under the Apache License 2.0. The public
snapshot includes the unmodified standard text as `LICENSE`, and Python
package metadata points to that file.

This license does not relicense third-party dependencies, model artifacts or
externally published benchmark sources. Non-redistributable source texts remain
outside the public snapshot regardless of the repository license.
