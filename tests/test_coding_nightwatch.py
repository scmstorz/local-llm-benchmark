"""Synthetic supervisor checks. Never send a signal, start a model or edit the run."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

from scripts import coding_nightwatch as w


class Loops(unittest.TestCase):
    def test_single_stream(self):
        events = [{"message": {"tool_calls": [{"id": str(i), "function": {
            "index": i, "name": "run_public_tests", "arguments": {}}}]}} for i in range(70)]
        self.assertIsNone(w.stream_loop(events[:63]))
        self.assertEqual(w.stream_loop(events)["kind"], "streamed_tool_loop")
        self.assertIsNone(w.stream_loop(events+[{"done": True}]))
        self.assertIsNone(w.stream_loop(events+[{"message": {"content": "different"}}]))
        self.assertIsNone(w.stream_loop([{"message": {"content": " " * 12000}}]))
        self.assertEqual(w.stream_loop([{"message": {"thinking": "repeating abcdefg. " * 800}}])["kind"],
                         "streamed_text_loop")

    def test_turns_need_identical_results(self):
        repeated = [{"role": "assistant", "content": '{"action": "inspect", "command": "ls"}'},
                    {"role": "user", "content": "files"}]
        self.assertIsNone(w.turn_loop(repeated*7))
        self.assertEqual(w.turn_loop(repeated*8)["period"], 1)
        self.assertIsNone(w.turn_loop(repeated*7+[repeated[0], {"role":"user","content":"new"}]))

    def test_identity(self):
        rows = {10:(1, (), f"python -B -m {w.MODULE} resume --digest {w.PLAN}"),
                15:(10, (), f"python -B -m {w.MODULE} worker --digest {w.PLAN} --cell c013")}
        self.assertEqual(w.target(rows, "c013"), 15)
        self.assertIsNone(w.target(rows, "c012"))
        rows[10] = (1, (), "unrelated")
        self.assertIsNone(w.target(rows, "c013"))


class WatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.c = self.d/"cells/c001"
        self.c.mkdir(parents=True)
        self.plan = {"cells":[dict(cell_id="c001", model="flint", system="mini-coding", case_id="c", seed=1),
                              dict(cell_id="c002")]}
        self.state = dict(state="paused", current=self.plan["cells"][0], finished=0, accepted=0, at="time")
        (self.d/"progress.json").write_text(json.dumps(self.state))
        child = Mock(pid=12)
        child.poll.return_value = None
        self.launch = Mock(return_value=child)
        self.stop = Mock(return_value=True)
        self.resources = Mock(return_value="ready")
        ctx = patch.multiple(w, STUDY=self.d, AUDIT=self.d, launch=self.launch,
                             stop_loop=self.stop, checked_plan=lambda:self.plan, processes=lambda:{},
                             resources=self.resources)
        ctx.start()
        self.addCleanup(ctx.stop)
        self.watch = w.Watch()

    def test_stable_recovery_and_owner_pause(self):
        with patch.object(w.time, "monotonic", side_effect=[0, 100, 180, 359, 360]):
            self.watch.tick()
            self.resources.return_value = "memory_pressure"
            self.watch.tick()
            self.resources.return_value = "ready"
            self.watch.tick()
            self.watch.tick()
            self.launch.assert_not_called()
            self.watch.tick()
            self.launch.assert_called_once()
        (self.d/"PAUSE").touch()
        self.assertFalse(self.watch.tick())
        self.assertTrue((self.d/"PAUSE").exists())

    def test_never_retry_incomplete_or_unclean(self):
        (self.c/"attempt-started.json").touch()
        self.assertEqual(w.recovery(self.state,self.plan,set()), "incomplete_attempt")
        (self.c/"record.json").write_text('{"clean":false}')
        self.assertEqual(w.recovery(self.state,self.plan,set()), "unverified_cleanup")
        self.watch.tick()
        self.launch.assert_not_called()

    def test_confirm_then_interrupt_once(self):
        self.state["state"]="running"
        (self.d/"progress.json").write_text(json.dumps(self.state))
        result=({},dict(kind="streamed_tool_loop",signature="s"))
        with patch.object(w,"running",return_value=True), patch.object(w,"inspect_cell",return_value=result):
            self.watch.tick()
            self.stop.assert_not_called()
            self.watch.tick()
            self.watch.tick()
            self.stop.assert_called_once()
            self.launch.assert_not_called()

    def test_verified_loop_record_advances_after_clean_exit(self):
        rec = dict(study_plan_sha256=w.PLAN, cell_id="c001", clean=True, status="infrastructure_failure",
                   watchdog=dict(cleanup_finished=True,cleanup=[dict(result=dict(passed=True))]))
        (self.c/"record.json").write_text(json.dumps(rec))
        self.watch.interventions.add("c001")
        self.watch.tick()
        self.launch.assert_called_once()

    def test_pause_between_detection_and_dispatch(self):
        (self.d/"PAUSE").touch()
        self.assertFalse(self.watch.tick())
        self.launch.assert_not_called()

    def test_end_of_watch_does_not_stop_controller(self):
        with patch.object(w, "END", 0):
            self.assertFalse(self.watch.tick())
        self.stop.assert_not_called()
        self.launch.assert_not_called()

    def test_watch_ends_on_completion_without_time_cutoff(self):
        with patch.object(w, "running", return_value=True):
            self.assertTrue(self.watch.tick())
        self.assertEqual(w.read(self.d/"status.json")["until"], "completion")
        self.state.update(state="complete", current=None)
        (self.d/"progress.json").write_text(json.dumps(self.state))
        self.assertFalse(self.watch.tick())
        self.assertEqual(w.read(self.d/"status.json")["mode"], "complete")
        self.launch.assert_not_called()
        self.stop.assert_not_called()

    def test_stop_disarms_only_the_watch(self):
        (self.d/"STOP").touch()
        self.assertFalse(self.watch.tick())
        self.assertFalse((self.d/"PAUSE").exists())
        self.launch.assert_not_called()
        self.stop.assert_not_called()
