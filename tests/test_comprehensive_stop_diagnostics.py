"""Stop evidence from the original guard's exact sample, with no live model."""
from contextlib import contextmanager, redirect_stderr
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from local_llm_benchmark import comprehensive_stop_diagnostics as diag
from local_llm_benchmark.comprehensive_qualification_monitor import StatusMonitor
from local_llm_benchmark.log_incident_smokes import ResourceGatePause


class StopDiagnosticsTests(unittest.TestCase):
    rules = [{"rule_id": "other_test_runner", "pattern": r"(?:^|[\s/])pytest(?:\s|$)"}]

    @contextmanager
    def scope(self, *, rows=None, services=None, models=None, watch=None, gate=None, clock=None):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cell = root / "cells/position-new"
            cell.mkdir(parents=True)
            client = Mock(timeout_seconds=15)
            client.list_running_models.return_value = {"models": models if models is not None else [{"name": "owned"}]}
            (root / "plan.json").write_text(json.dumps({"cells": [{"cell_id": cell.name, "model": "owned", "system": "pi-log", "case_id": "fixture"}]}))

            def bounded(argv, output, *, monitor, **kwargs):
                try:
                    monitor()
                except Exception as exc:
                    # The diagnostic must already exist before worker/model cleanup.
                    self.assertTrue((root / "STOP_REASON.md").exists())
                    client.list_running_models.return_value = {"models": []}
                    return {"monitor_error": {"type": type(exc).__name__, "message": str(exc)}}
                return {"timed_out": False}

            with patch.object(diag.calibration, "_process_snapshot", return_value=rows or []) as snapshot, \
                 patch.object(diag.run.infra, "processes", return_value=services or []) as processes, \
                 patch.object(diag.run, "activity", StatusMonitor(**({"clock": clock} if clock else {}))), \
                 patch.object(diag.run.infra, "run_resource_gate", gate or Mock(return_value={"passed": True})), \
                 patch.object(diag.run.infra.workflow_watchdog, "run_bounded", watch or bounded), \
                 diag.instrumented(root) as recorder:

                def monitor():
                    if any(p.get("elapsed") == "service_registration" for p in diag.run.infra.processes()):
                        raise RuntimeError("Consumer service restarted")
                    return diag.run.activity(client, "owned", self.rules)

                def run():
                    return diag.run.infra.workflow_watchdog.run_bounded([], cell / "watchdog", seconds=3600, monitor=monitor)

                yield root, cell, client, recorder, run, snapshot, processes

    def test_exact_process_and_rule_saved_before_cleanup_without_argv_secrets(self):
        rows = [{"pid": 321, "cpu_percent": 8.5, "elapsed": "01:23", "command": "/bin/python3 /work/pytest --api-key do-not-save-this"}]
        with self.scope(rows=rows) as (root, cell, client, recorder, run, snapshot, processes):
            self.assertIn("monitor_error", run())
            event = recorder.events[0]
            self.assertEqual(event["reason_code"], "competing_processes")
            p = event["blocking_processes"][0]
            self.assertEqual((p["pid"], p["rule_id"], p["program"]), (321, "other_test_runner", "python3"))
            self.assertEqual(p["elapsed"], "01:23")
            self.assertEqual(event["case_id"], "fixture")
            saved = (cell / "stop-evidence.json").read_text()
            self.assertNotIn("do-not-save-this", saved)
            self.assertNotIn("_process_rows", saved)
            self.assertIn("PID 321", (root / "STOP_REASON.md").read_text())
            client.list_running_models.assert_not_called()
            snapshot.assert_called_once()
            processes.assert_called_once()

    def test_foreign_model_is_preserved_even_if_it_disappears_during_cleanup(self):
        with self.scope(models=[{"name": "owned"}, {"name": "foreign", "digest": "artifact", "context_length": 8192}]) as (root, cell, client, recorder, run, *_):
            run()
            event = recorder.events[0]
            self.assertEqual(event["reason_code"], "unexpected_models")
            self.assertEqual(event["unexpected_models"][0]["name"], "foreign")
            self.assertEqual(client.list_running_models.return_value, {"models": []})
            client.list_running_models.assert_called_once()
            self.assertIn("foreign", (root / "STOP_REASON.md").read_text())

    def test_service_label_is_captured_without_an_extra_process_scan(self):
        rows = [{"pid": 99, "elapsed": "service_registration", "command": "resource-service:local.localservices.chess-coach"}]
        with self.scope(services=rows) as (root, cell, client, recorder, run, snapshot, processes):
            run()
            event = recorder.events[0]
            self.assertEqual(event["reason_code"], "consumer_service")
            self.assertEqual(event["expected_model"], "owned")
            self.assertEqual(event["blocking_processes"][0]["service"], "local.localservices.chess-coach")
            snapshot.assert_not_called()
            client.list_running_models.assert_not_called()
            processes.assert_called_once()

    def test_high_cpu_alone_is_not_a_stop_and_normal_path_adds_no_requests(self):
        rows = [{"pid": 7, "cpu_percent": 799, "elapsed": "10:00", "command": "/bin/ollama runner"}]
        with self.scope(rows=rows) as (root, cell, client, recorder, run, snapshot, processes):
            self.assertEqual(run(), {"timed_out": False})
            self.assertEqual(recorder.events, [])
            self.assertFalse((root / "STOP_REASON.md").exists())
            client.list_running_models.assert_called_once()
            snapshot.assert_called_once()
            processes.assert_called_once()

    def test_transport_timeout_retains_original_60_second_policy_and_timeout_restore(self):
        with self.scope(clock=Mock(side_effect=[0, 15, 60])) as (root, cell, client, recorder, run, *_):
            client.list_running_models.side_effect = TimeoutError("offline")
            run()
            self.assertEqual(recorder.events, [])
            run()
            self.assertEqual(recorder.events[0]["reason_code"], "status_transport_timeout")
            self.assertEqual(recorder.events[0]["last_transport_error"]["type"], "TimeoutError")
            self.assertEqual(client.timeout_seconds, 15)
            client.list_running_models.assert_called_once()

    def test_diagnostic_disk_failure_cannot_suppress_the_safety_stop(self):
        rows = [{"pid": 44, "command": "pytest", "elapsed": "00:10"}]
        # This fake watchdog lets the original exception propagate to the caller.
        def watch(argv, output, *, monitor, **kwargs):
            return monitor()
        with self.scope(rows=rows, watch=watch) as (root, cell, client, recorder, run, *_):
            err = io.StringIO()
            with patch.object(recorder, "_persist", side_effect=OSError("disk full")), redirect_stderr(err):
                with self.assertRaisesRegex(ValueError, "Competing workload"):
                    run()
            self.assertIn('"stop_diagnostic_write_error": "OSError"', err.getvalue())
            self.assertEqual(len(recorder.events), 1)

    def test_owner_pause_and_trial_timeout_are_distinct_and_not_retried(self):
        watch = Mock(side_effect=KeyboardInterrupt("Owner requested safe pause"))
        with self.scope(watch=watch) as (root, cell, client, recorder, run, *_):
            with self.assertRaises(KeyboardInterrupt):
                run()
            self.assertEqual(recorder.events[0]["reason_code"], "owner_pause")
            self.assertTrue((cell / "stop-evidence.json").exists())
            watch.assert_called_once()
        watch = Mock(return_value={"timed_out": True, "budget_seconds": 3600})
        with self.scope(watch=watch) as (root, cell, client, recorder, run, *_):
            run()
            self.assertEqual(recorder.events[0]["reason_code"], "trial_time_limit")
            self.assertEqual(recorder.events[0]["scope"], "trial")
            self.assertFalse((root / "STOP_REASON.md").exists())

    def test_admission_failure_keeps_folder_empty_and_records_gate_evidence(self):
        gate = Mock(side_effect=ResourceGatePause("blocked", {"reason": "loaded_models", "running_models": ["embedding"]}))
        with self.scope(gate=gate) as (root, cell, client, recorder, run, *_):
            with self.assertRaises(ResourceGatePause):
                diag.run.infra.run_resource_gate({"deployment": {"name": "owned"}})
            self.assertEqual(list(cell.iterdir()), [])
            event = recorder.events[0]
            self.assertEqual(event["cell_id"], cell.name)
            self.assertEqual(event["gate_evidence"]["running_models"], ["embedding"])
            self.assertIn("embedding", (root / "STOP_REASON.md").read_text())

    def test_wrapped_owner_admission_pause_is_not_mislabeled(self):
        gate = Mock(side_effect=diag.executor.OwnerPauseDuringAdmission("Owner requested pause"))
        with self.scope(gate=gate) as (root, cell, client, recorder, run, *_):
            with self.assertRaises(diag.executor.OwnerPauseDuringAdmission):
                diag.run.infra.run_resource_gate({"deployment": {"name": "owned"}})
            self.assertEqual(recorder.events[0]["reason_code"], "owner_pause")

    def test_controller_failure_explains_cleanup_or_infrastructure_without_editing_frozen_cells(self):
        result = {"status": "stopped", "error": {"message": "boundary"}, "cells": [{"postflight_clean": False, "result": {"error": {"message": "gateway rejected request"}}}]}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cell = root / "cells/old"
            cell.mkdir(parents=True)
            frozen = cell / "cell-frozen.json"
            frozen.write_text("original bytes")
            with patch.object(diag.run, "execute", return_value=result) as execute, diag.instrumented(root) as recorder:
                recorder.current_cell = cell
                self.assertIs(diag.run.execute(), result)
                self.assertEqual(recorder.events[0]["reason_code"], "cleanup_failure")
                self.assertIn("gateway rejected request", (root / "STOP_REASON.md").read_text())
            self.assertEqual(list(cell.iterdir()), [frozen])
            self.assertEqual(frozen.read_text(), "original bytes")
            execute.assert_called_once()

    def test_composition_restores_all_original_functions_after_an_exception(self):
        previous = (diag.calibration._blocking_processes, diag.run.infra.processes, diag.run.activity,
                    diag.run.infra.run_resource_gate, diag.run.infra.workflow_watchdog.run_bounded, diag.run.execute)
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(RuntimeError, "fixture"):
                with diag.instrumented(Path(temp)):
                    raise RuntimeError("fixture")
        self.assertEqual(previous, (diag.calibration._blocking_processes, diag.run.infra.processes, diag.run.activity,
                                   diag.run.infra.run_resource_gate, diag.run.infra.workflow_watchdog.run_bounded, diag.run.execute))

    def test_gate_records_process_identity_from_the_gate_sample(self):
        rows = [{"pid": 55, "command": "python3 /work/pytest --secret not-saved", "elapsed": "00:10"}]

        def gate(plan, *, process_reader):
            observed = process_reader()
            raise ResourceGatePause("blocked", {"blocking_processes": diag.calibration._blocking_processes(self.rules, observed)})

        with self.scope(services=rows, gate=gate) as (root, cell, client, recorder, run, snapshot, processes):
            with self.assertRaises(ResourceGatePause):
                diag.run.infra.run_resource_gate({"deployment": {"name": "owned"}}, process_reader=diag.run.infra.processes)
            self.assertEqual(recorder.events[0]["blocking_processes"][0]["program"], "python3")
            self.assertNotIn("not-saved", (root / "STOP_REASON.md").read_text())
            self.assertEqual(list(cell.iterdir()), [])
            processes.assert_called_once()
            snapshot.assert_not_called()

    def test_worker_limit_explains_local_end_before_the_cell_is_frozen(self):
        watch = Mock(return_value={"timed_out": False})
        with self.scope(watch=watch) as (root, cell, client, recorder, run, *_):
            (cell / "result.json").write_text(json.dumps({"status": "task_limit", "error": {"type": "CellLimit", "message": "Mirror native600s request deadline"}}))
            run()
            event = recorder.events[0]
            self.assertEqual((event["scope"], event["reason_code"]), ("trial", "trial_task_limit"))
            self.assertIn("native600s", (cell / "STOP_REASON.md").read_text())
            self.assertFalse((root / "STOP_REASON.md").exists())

    def test_pause_between_trials_is_not_called_an_infrastructure_error(self):
        with tempfile.TemporaryDirectory() as temp:
            result = {"status": "stopped", "error": {"type": "KeyboardInterrupt", "message": "Owner requested safe pause"}, "cells": []}
            with patch.object(diag.run, "execute", return_value=result), diag.instrumented(Path(temp)) as recorder:
                diag.run.execute()
                self.assertEqual(recorder.events[0]["reason_code"], "owner_pause")

    def test_source_bound_entrypoint_combines_worker_composition_and_restores_it(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "fixture-source.py"
            source.write_text("original")
            path = root / "stop-diagnostics-binding-v1.json"
            auth_path = root / "authorization.json"
            digest = "f" * 64
            binding = {"schema_version": "comprehensive-stop-diagnostics-binding-v1", "policy": diag.POLICY, "study_plan_sha256": digest, "evaluation_protocol_sha256": "e" * 64,
                       "metadata_handoff_sha256": "b" * 64, "source_sha256": {str(Path(diag.__file__).resolve()): diag.sha(diag.__file__), str(source): diag.sha(source)},
                       "admitted_unstarted_positions": ["new"]}
            path.write_text(json.dumps(binding))
            auth = {"schema_version": "comprehensive-owner-execution-v1", "study_plan_sha256": digest,
                    "execution_authorized": True, "external_censor_replacements_authorized": True, "owner_instruction": "offline fixture",
                    "evaluation_protocol_sha256": "e" * 64, "runtime_amendment_sha256": "b" * 64,
                    "stop_diagnostics_binding_path": str(path), "stop_diagnostics_binding_sha256": diag.sha(path)}
            auth_path.write_text(json.dumps(auth))
            argv = ["worker", "--directory", str(root), "--plan-sha256", digest, "--authorization", str(auth_path), "--cell", "new"]

            @contextmanager
            def existing_metadata_composition(*args):
                yield

            @contextmanager
            def existing_configured():
                yield

            def main(received):
                self.assertEqual(received, argv)
                with diag.executor.configured():
                    self.assertEqual(diag.run.MODULE, diag.MODULE)
                    diag.run.verify(root, digest)
                return 0

            with patch.dict(os.environ, {diag.BINDING_ENV: str(path), diag.DIGEST_ENV: diag.sha(path)}), \
                 patch.object(diag.importlib, "import_module", return_value=SimpleNamespace(composed=existing_metadata_composition)), \
                 patch.object(diag.executor, "configured", existing_configured), \
                 patch.object(diag.executor, "main", main), \
                 patch.object(diag.run, "verify", return_value={}) as verified:
                previous = diag.run.MODULE
                self.assertEqual(diag.main(argv), 0)
                self.assertEqual(diag.run.MODULE, previous)
                self.assertIs(diag.run.verify, verified)
                verified.assert_called_once_with(root, digest)
                with self.assertRaisesRegex(ValueError, "previously started"):
                    diag.main(["old" if v == "new" else v for v in argv])
                source.write_text("changed")
                with self.assertRaisesRegex(ValueError, "source changed"):
                    diag.verify_binding(root, digest, auth_path)
                source.write_text("original")
                path.write_text(json.dumps({**binding, "policy": "tampered"}))
                with self.assertRaisesRegex(ValueError, "binding changed"):
                    diag.verify_binding(root, digest, auth_path)


if __name__ == "__main__":
    unittest.main()
