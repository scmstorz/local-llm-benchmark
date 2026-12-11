"""Owner-scoped admission, complete evaluation coverage and immutable launch gates."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from local_llm_benchmark import comprehensive_study as study
from local_llm_benchmark.comprehensive_comparison import catalog, registry, matrix
from local_llm_benchmark.runner import sha256_file


def rows_fixture():
    rows = []
    for model in study.NEW_MODELS:
        for kind in study.KINDS:
            strict = (model, kind) != (study.MODELS[4], "vibe")
            checks = ({**dict.fromkeys(study.CLI_CHECKS, True), "exact_final_nonce": strict}
                      if kind in {"pi", "mirror", "vibe"} else
                      dict.fromkeys(("exact_read_then_finish", "one_real_file_read", "workspace_unchanged", "no_writes_or_tests"), True)
                      if kind == "mini_json" else {})
            rows.append({"model": model, "interface": kind, "strict_probe_success": strict,
                         "transport_and_tools": True, "backend_empty": True, "watchdog_passed": True, "checks": checks})
    return rows


def owner_fixture():
    return {"schema_version": "comprehensive-technical-admission-owner-v1", "owner_instruction": "fixture agreement",
            "technical_admission_authorized": True, "strict_probe_failure_waived": False, "benchmark_task_contracts_unchanged": True}


class ComprehensiveStudyTests(unittest.TestCase):
    def test_owner_admission_preserves_failed_probe_and_cannot_waive_task_contract(self):
        rows = rows_fixture()
        original = copy.deepcopy(rows)
        admitted = study.technical_admission(rows, owner_fixture())
        self.assertEqual(rows, original)
        self.assertEqual(admitted["strict_passes"], 14)
        failure = next(r for r in admitted["rows"] if not r["strict_probe_success"])
        self.assertTrue(failure["technical_admitted"])
        self.assertFalse(failure["checks"]["exact_final_nonce"])
        self.assertFalse(admitted["raw_statuses_changed"])
        self.assertEqual(admitted["task_contract_exceptions"], [])
        changed = owner_fixture()
        changed["strict_probe_failure_waived"] = True
        with self.assertRaises(ValueError):
            study.technical_admission(rows, changed)

    def test_unrelated_failures_or_cleanup_faults_cannot_use_line_prefix_admission(self):
        for field in ("transport_and_tools", "backend_empty", "watchdog_passed"):
            rows = rows_fixture()
            rows[0][field] = False
            with self.assertRaises(ValueError):
                study.technical_admission(rows, owner_fixture())
        rows = rows_fixture()
        other = next(r for r in rows if r["model"] == study.NEW_MODELS[0] and r["interface"] == "pi")
        other.update(strict_probe_success=False)
        other["checks"]["exact_final_nonce"] = False
        with self.assertRaisesRegex(ValueError, "another failed"):
            study.technical_admission(rows, owner_fixture())

    def test_missing_duplicate_or_contradictory_evidence_is_rejected(self):
        rows = rows_fixture()
        with self.assertRaises(ValueError):
            study.technical_admission(rows[:-1], owner_fixture())
        rows[-1] = rows[0]
        with self.assertRaises(ValueError):
            study.technical_admission(rows, owner_fixture())
        rows = rows_fixture()
        next(r for r in rows if not r["strict_probe_success"])["checks"]["exact_final_nonce"] = True
        with self.assertRaisesRegex(ValueError, "contradict"):
            study.technical_admission(rows, owner_fixture())

    def test_index_keeps_all25_cases_and_existing_rubrics_without_private_pilot_views(self):
        cases = catalog(study.ROOT)["cases"]
        entries, sources = study.evaluation_index(study.ROOT, cases)
        self.assertEqual({r["case_id"] for r in entries}, {c["case_id"] for c in cases})
        self.assertEqual(len(entries), 25)
        practical = [r for r in entries if r["family"] == "practical_text"]
        self.assertEqual(len(practical), 2)
        for entry in practical:
            self.assertIn("unweighted_v2", entry["mode"])
            self.assertIn(study.METHOD, entry["artifacts_sha256"])
            self.assertFalse(entry["old_scores_imported"])
        self.assertNotIn(str(study.ROOT / "docs/practical-text-review-v0.2.md"), sources)
        for name, digest in sources.items():
            self.assertEqual(sha256_file(Path(name)), digest)

    def test_pair_schedule_covers_every_model_pair_without_mixing_repeats(self):
        profiles = registry(study.ROOT, {"shows": {m: {} for m in study.MODELS}})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "profiles.json"
            path.write_text(json.dumps(profiles))
            rows = matrix(catalog(study.ROOT)["cases"], profiles["profiles"], path)
        pairs = study.pairwise_schedule(rows)
        self.assertEqual(len(pairs), 510)
        index = {r["position_id"]: r for r in rows}
        for pair in pairs:
            a, b = [index[position] for position in pair["positions"]]
            self.assertNotEqual(a["model"], b["model"])
            self.assertEqual(a["case_id"], b["case_id"])
            self.assertEqual(a["system"], b["system"])
            self.assertEqual(a["seed"], b["seed"])
            self.assertEqual(a["repetition"], b["repetition"])
        with self.assertRaisesRegex(ValueError, "all six"):
            study.pairwise_schedule([r for r in rows if r["model"] != study.MODELS[0]])

    def test_model_artifact_and_runtime_changes_in_metadata_are_not_new_profiles(self):
        profiles = registry(study.ROOT, {"shows": {m: {} for m in study.MODELS}})
        observation = {"hardware": {"fixture": True}, "runtime": {"version": "0.40.17"}, "deployments": []}
        for p in profiles["profiles"]:
            show = {"capabilities": ["completion", "thinking", "tools"],
                    "model_info": {"fixture.context_length": p["maximum_context_tokens"]}}
            for key in ("renderer", "parser"):
                if key in p:
                    show[key] = p[key]
            if not p.get("unadvertised_boolean_probe"):
                show["thinking"] = {"values": [p["think"]]}
            observation["deployments"].append({"model": p["model"], "tag": {"name": p["model"], "digest": p["model_digest"]}, "show": show})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "profiles.json"
            path.write_text(json.dumps(profiles))
            study.verify_observation(profiles["profiles"], path, observation, {"fixture": True})
            wrong = copy.deepcopy(observation)
            wrong["deployments"][0]["tag"]["digest"] = "0" * 64
            with self.assertRaises(ValueError):
                study.verify_observation(profiles["profiles"], path, wrong, {"fixture": True})
            wrong = copy.deepcopy(observation)
            wrong["runtime"]["version"] = "0.40.5"
            with self.assertRaises(ValueError):
                study.verify_observation(profiles["profiles"], path, wrong, {"fixture": True})

    def test_eval_changes_after_approval_cannot_pass_bound_protocol(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "criteria.txt"
            source.write_text("original criterion")
            protocol = root / "evaluation-protocol-frozen.json"
            protocol.write_text(json.dumps({"schema_version": "comprehensive-evaluation-freeze-v1", "study_plan_sha256": "plan",
                                             "source_sha256": {str(source): sha256_file(source)}}))
            auth = {"evaluation_protocol_sha256": sha256_file(protocol)}
            study.runtime.verify_evaluation(root, "plan", auth)
            source.write_text("criterion changed after outputs")
            with self.assertRaisesRegex(ValueError, "dependency changed"):
                study.runtime.verify_evaluation(root, "plan", auth)


if __name__ == "__main__":
    unittest.main()
