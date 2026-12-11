"""Safe pause before/after model admission, without running a model or signal."""
import json
from pathlib import Path
import signal
import tempfile
import unittest
from unittest.mock import Mock, patch

from local_llm_benchmark import comprehensive_study_executor as executor


class ComprehensiveExecutorTests(unittest.TestCase):
    def test_owner_pause_during_gate_becomes_recoverable_admission_failure(self):
        original_module = executor.run.MODULE
        with patch.object(executor.run.infra, "run_resource_gate", side_effect=KeyboardInterrupt) as gate:
            with executor.configured():
                self.assertEqual(executor.run.MODULE, executor.MODULE)
                with self.assertRaises(executor.OwnerPauseDuringAdmission):
                    executor.run.infra.run_resource_gate()
            self.assertIs(executor.run.infra.run_resource_gate, gate)
        self.assertEqual(executor.run.MODULE, original_module)

    def test_first_signal_requests_pause_second_does_not_interrupt_cleanup(self):
        original = signal.getsignal(signal.SIGTERM)
        with executor.owner_pause_signals() as state:
            handler = signal.getsignal(signal.SIGTERM)
            with self.assertRaises(KeyboardInterrupt):
                handler(signal.SIGTERM, None)
            self.assertTrue(state["requested"])
            handler(signal.SIGTERM, None)
        self.assertIs(signal.getsignal(signal.SIGTERM), original)

    def test_gate_only_folder_is_preserved_without_turning_into_a_started_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cell = root / "cells/position-001"
            cell.mkdir(parents=True)
            gate = b'{"fixture_gate": true}\n'
            (cell / "resource-gate.json").write_bytes(gate)
            result = executor.preserve_unstarted_admissions(root, set())
            self.assertFalse(cell.exists())
            self.assertFalse(result[0]["model_attempt_started"])
            target = next((root / "unstarted-admissions").iterdir())
            self.assertEqual((target / "resource-gate.json").read_bytes(), gate)
            self.assertTrue((target / "admission-only.json").exists())

    def test_preexisting_or_worker_evidence_never_uses_unstarted_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            old = root / "cells/old"
            old.mkdir(parents=True)
            active = root / "cells/started/watchdog"
            active.mkdir(parents=True)
            result = executor.preserve_unstarted_admissions(root, {"old"})
            self.assertEqual(result, [])
            self.assertTrue(old.exists())
            self.assertTrue(active.exists())

    def test_already_frozen_admission_evidence_is_never_relocated(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "cells/position-001").mkdir(parents=True)
            epoch = root / "executions/epoch-001"
            epoch.mkdir(parents=True)
            (epoch / "execution-frozen.json").write_text(json.dumps({"artifacts_sha256": {"cells/position-001/resource-gate.json": "hash"}}))
            with self.assertRaisesRegex(ValueError, "already frozen"):
                executor.preserve_unstarted_admissions(root, set())
            self.assertTrue((root / "cells/position-001").exists())

    def test_pause_postflight_unloads_only_last_owned_matching_artifact(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "cells/position-001/watchdog").mkdir(parents=True)
            cell = {"cell_id": "position-001", "condition": {"candidate": {"model": "owned", "model_digest": "digest"}}}
            client = Mock()
            client.list_running_models.side_effect = [{"models": [{"name": "owned", "digest": "digest"}, {"name": "foreign", "digest": "other"}]},
                                                       {"models": [{"name": "foreign", "digest": "other"}]}]
            with patch.object(executor, "LocalClient", return_value=client):
                receipt = executor.pause_postflight(root, {"cells": [cell]}, set())
            client.unload_model.assert_called_once_with("owned")
            self.assertFalse(receipt["clean"])
            self.assertEqual(len(list((root / "pause-cleanups").glob("*.json"))), 1)

    def test_pause_during_new_admission_does_not_assume_prior_completed_model_is_owned(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "cells/position-001/watchdog").mkdir(parents=True)
            (root / "cells/position-002").mkdir(parents=True)
            cells = [{"cell_id": f"position-{i:03d}", "condition": {"candidate": {"model": "same-name", "model_digest": "digest"}}} for i in [1, 2]]
            client = Mock()
            client.list_running_models.return_value = {"models": [{"name": "same-name", "digest": "digest"}]}
            with patch.object(executor, "LocalClient", return_value=client):
                receipt = executor.pause_postflight(root, {"cells": cells}, set())
            client.unload_model.assert_not_called()
            self.assertIsNone(receipt["last_worker_position"])


if __name__ == "__main__":
    unittest.main()
