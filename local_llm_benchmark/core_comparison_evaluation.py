"""Read-only intake of the frozen core cohort; new, opaque evaluation artifacts.

No execution kernels, historical receipts, or original evaluation rules change.
The existing v0.2 scalar/pairwise freezer validates direct-text judgments.
"""

from __future__ import annotations

import argparse
import itertools
import json
import secrets
import shutil
from collections import defaultdict
from pathlib import Path

from .quality_evaluation_v02 import initialize_evaluation
from .runner import create_batch_judge_bundle, load_case, sha256_file, utc_now


def read(path: Path):
    return json.loads(path.read_text())


def write_new(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def verify_frozen_cells(study: Path) -> int:
    count = 0
    for cell in read(study / "plan.json")["cells"]:
        root = study / "cells" / cell["cell_id"]
        receipt = read(root / "cell-frozen.json")
        for relative, expected in receipt["artifacts_sha256"].items():
            artifact = (root / relative).resolve()
            if root.resolve() not in artifact.parents:
                raise ValueError(f"Escaping frozen artifact: {relative}")
            if sha256_file(artifact) != expected:
                raise ValueError(f"Frozen artifact changed: {artifact}")
            count += 1
    return count


def prepare(repo: Path, study: Path, destination: Path):
    if destination.exists():
        raise ValueError("Evaluation destination already exists")
    artifact_count = verify_frozen_cells(study)
    groups = defaultdict(list)
    private_map = {}
    missing = []
    for cell in read(study / "plan.json")["cells"]:
        if cell["family"] == "coding":
            continue
        result = read(study / "cells" / cell["cell_id"] / "completion.json")["result"]
        if result["status"] != "complete":
            missing.append({k: cell[k] for k in ("cell_id", "case_id", "system", "model")})
            continue
        record_path = Path(result["record_path"])
        record = read(record_path)
        candidate_id = "candidate-" + secrets.token_hex(6)
        private_map[candidate_id] = {
            **{k: cell[k] for k in ("cell_id", "case_id", "family", "system", "model")},
            "record_path": str(record_path.relative_to(repo)),
            "run_id": record["run_id"],
        }
        groups[cell["case_id"]].append((candidate_id, cell, record_path.parent, record))
    supplemental_count = 0
    for case_id, candidates in sorted(groups.items()):
        candidates.sort(key=lambda item: item[0])
        alias = case_id.split(".")[-1]
        if candidates[0][1]["system"] == "direct-text":
            bundle = destination / "judge-bundles" / alias
            create_batch_judge_bundle(
                repo_root=repo, bundle_dir=bundle,
                bundle_id="core-review-" + alias,
                loaded_case=load_case(repo, Path(candidates[0][1]["case_path"])),
                candidates=[{
                    "candidate_id": cid,
                    "response_text": (run_dir / "response.md").read_text(),
                    "checks": read(run_dir / "checks.json"),
                } for cid, _, run_dir, _ in candidates],
            )
            pairs = [{"pair_id": f"pair-{alias}-{i}", "repetition": 1,
                      "candidate_a": a[0], "candidate_b": b[0]}
                     for i, (a, b) in enumerate(itertools.combinations(candidates, 2), 1)]
            pair_file = bundle / "pairwise-plan.json"
            write_new(pair_file, {"schema_version": "1.0.0", "case_id": case_id,
                "rule": "All same-case pairs, after all independent scores are frozen; preserve scalar judgments.",
                "pairs": pairs})
            manifest_path = bundle / "manifest.json"
            manifest = read(manifest_path)
            manifest["artifacts"].append({"path": "pairwise-plan.json", "sha256": sha256_file(pair_file)})
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        else:
            bundle = destination / "supplemental-bundles" / alias
            source_case = repo / candidates[0][1]["case_path"]
            shutil.copytree(source_case.parent, bundle / "source-case")
            for cid, _, run_dir, record in candidates:
                report = run_dir / record["artifacts"]["candidate_report"]
                target = bundle / "candidates" / f"{cid}.json"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(report, target)
                supplemental_count += 1
    write_new(destination / "private-map.json", private_map)
    write_new(destination / "evaluation-plan.json", {
        "schema_version": "core-evaluation-v0.1", "prepared_at": utc_now(),
        "generation_plan_sha256": sha256_file(study / "plan.json"),
        "verified_frozen_artifact_count": artifact_count,
        "direct_text_candidates": len(private_map) - supplemental_count,
        "supplemental_candidates": supplemental_count, "unavailable_slots": missing,
        "judge": "interactive Codex; exact model label unavailable",
        "operator_knows_model_set_and_schedule": True,
        "blinding_limit": "Opaque files reduce identity cues; this is not an independent fully blinded assessor.",
        "rubrics": "Unchanged case cards, instructions, and source-grounded supplemental contracts.",
        "supplemental_rule": "Audit all prose assertions against original evidence; material contradiction or unsupported decision claim fails; no pooled numeric prose score.",
        "pairwise_rule": "All same-case pairs after scalar freeze, no score revision.",
        "analysis_rule": "No universal pooled score. Separate censoring, transport, deterministic correctness, prose grounding, and latency. Complete matched cases for model comparisons.",
        "generation_allowed": False, "paid_judge_api": False,
    })
    hashes = {str(f.relative_to(destination)): sha256_file(f)
              for f in sorted(destination.rglob("*")) if f.is_file()}
    write_new(destination / "intake-frozen.json", {"frozen_at": utc_now(), "sha256": hashes})
    initialize_evaluation(destination)
    return {"evaluation_dir": str(destination), "direct_text": len(private_map) - supplemental_count,
            "supplemental": supplemental_count, "frozen_artifacts_verified": artifact_count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(Path.cwd(), args.study, args.destination), indent=2))


if __name__ == "__main__":
    main()
