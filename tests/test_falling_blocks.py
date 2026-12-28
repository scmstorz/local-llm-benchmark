"""Local-only fixture tests. No inference, browser or CLI runtime needed."""
from pathlib import Path
import tempfile
import time
import unittest

from local_llm_benchmark import falling_blocks as builds, game_browser, game_review
from local_llm_benchmark import falling_blocks_transport as transport


class Continuation(unittest.TestCase):
    def test_exact_history_and_no_extra_user_turn(self):
        old = [dict(role="system",content="pinned"),dict(role="user",content="same"),
               dict(role="assistant",content=None)]
        previous = dict(messages=old,temperature=1)
        tool = [dict(role="assistant",tool_calls=[dict(id="one")]),
                dict(role="tool",tool_call_id="one",content="ok")]
        post = [dict(role="assistant",content="new")]
        cli = [dict(role="system",content="runtime"),old[1].copy(),dict(role="assistant",content="")]
        marker = dict(role="user",content=transport.MARKER)
        payload = dict(messages=cli+tool+[marker]+post,temperature=1)
        self.assertEqual(transport.restore(payload,previous),dict(messages=old+tool+post,temperature=1))
        self.assertEqual(len(payload["messages"]),7)
        for item,field in [(cli[1],"content"), (marker,"content"), (tool[1],"tool_call_id"),
                           (payload,"temperature")]:
            before=item[field]
            item[field]="modified"
            with self.assertRaises(ValueError):
                transport.restore(payload,previous)
            item[field]=before

    def test_serialization_stops_waiting_at_deadline(self):
        lock=transport.Serial(time.monotonic())
        self.assertTrue(lock.acquire(blocking=False))
        self.assertFalse(lock.acquire(blocking=False))
        lock.release()


class Tournament(unittest.TestCase):
    def test_selection_unique_overlapping_reference(self):
        value=builds.ranking()
        self.assertEqual(value["totals"], {"direct-coding":26,"mini-coding":41,
                                          "pi-coding":48,"mirror":43,"vibe":49})
        cohort=value["cohort"]
        self.assertEqual([sum(value["matrix"][k].values()) for k in cohort],[30,29,27,21,20])
        self.assertEqual(len(set(cohort)),5)
        for key in ("pi-coding","vibe"):
            self.assertEqual(sum(value["matrix"][k][key] for k in cohort),29)

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)/"site"
            (folder/"lib").mkdir(parents=True)
            (folder/"index.html").write_bytes(b"test")
            (folder/"lib/a.js").write_bytes(b"1")
            (folder/".metadata").write_text("private")
            self.assertEqual(game_browser.snapshot(folder),{"lib/a.js":b"1","index.html":b"test"})
            hidden=Path(work)/"outside"
            hidden.write_text("test")
            (folder/"link").symlink_to(hidden)
            with self.assertRaises((OSError,ValueError)):
                game_browser.snapshot(folder)

    def test_missing_and_invalid_browser_cases(self):
        self.assertIn("error",game_browser.check({},[],{}))
        self.assertIn("error",game_browser.check({"index.html":b""},[{}]*161,{}))

    def test_anonymized_frozen_files(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            labels=list(builds.SLOTS)
            names=["entry"+str(i) for i in range(5)]
            plan=dict(anonymous=dict(zip(labels,reversed(names))),order=names)
            builds.once(root/"plan.json",plan)
            builds.once(root/"ready.json",{"plan_sha256":builds.sha256_file(root/"plan.json")})
            builds.once(root/"state.json",{"phase":"active"})
            with self.assertRaises(RuntimeError):
                game_review.load_games(root)
            for i,name in enumerate(names):
                run=root/f"attempt-{i+1}"
                (run/"workspace").mkdir(parents=True)
                (run/"workspace/index.html").write_text(name)
                builds.once(run/"result.json",dict(files=game_browser.fingerprints(
                    game_browser.snapshot(run/"workspace"))))
            builds.save(root/"state.json",{"phase":"finished"})
            self.assertEqual(game_review.load_games(root)["A"]["files"]["index.html"],b"entry4")
            (root/"attempt-5/workspace/index.html").write_text("changed")
            with self.assertRaises(RuntimeError):
                game_review.load_games(root)


class Sheet(unittest.TestCase):
    def test_absence_is_not_a_personal_vote(self):
        sheet=game_review.empty()
        for key in "ABDE":
            sheet["votes"][key].update(scores=dict.fromkeys(game_review.KEYS,2),again="maybe")
        sheet["favorite"]="A"
        self.assertFalse(game_review.complete(sheet))
        self.assertTrue(game_review.complete(sheet,["C"]))
        self.assertEqual(sheet["votes"]["C"],game_review.empty()["votes"]["C"])
        sheet["favorite"]="C"
        self.assertFalse(game_review.complete(sheet,["C"]))

    def test_no_default_ratings(self):
        sheet=game_review.empty()
        self.assertEqual(len(sheet["votes"]),5)
        self.assertEqual(len(game_review.KEYS),5)
        self.assertTrue({"fidelity","creative"}<=game_review.KEYS)
        self.assertFalse(game_review.complete(sheet))
        for vote in sheet["votes"].values():
            vote.update(scores=dict.fromkeys(game_review.KEYS,0),again="no")
        self.assertFalse(game_review.complete(sheet))
        sheet["favorite"]="none"
        self.assertTrue(game_review.complete(sheet))
        sheet["votes"]["A"]["again"]=None
        self.assertFalse(game_review.complete(sheet))
        sheet["votes"]["A"]["unplayable"]=True
        self.assertTrue(game_review.complete(sheet))
        sheet["favorite"]="A"
        self.assertFalse(game_review.complete(sheet))
        sheet["favorite"]="tie"
        self.assertTrue(game_review.complete(sheet))

    def test_invalid_grade_or_mapping(self):
        for value in (True,4,-1,"3",2.0):
            sheet=game_review.empty()
            sheet["votes"]["B"]["scores"]["creative"]=value
            with self.assertRaises(ValueError):
                game_review.validate(sheet)
        sheet=game_review.empty()
        sheet["models"]={}
        with self.assertRaises(ValueError):
            game_review.validate(sheet)

    def test_entry_points_have_no_static_identifiers(self):
        html=(game_browser.TASK/"playtest.html").read_text().lower()
        for name in builds.ranking()["cohort"]:
            self.assertNotIn(name.split(":")[0],html)
        self.assertNotIn("plan.json",html)
        self.assertNotIn("result.json",html)
