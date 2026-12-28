"""Feedback sessions must never leak a competitor's vote or replace the original."""
from pathlib import Path
import tempfile
import unittest

from local_llm_benchmark import game_feedback as study, game_review as review


class Feedback(unittest.TestCase):
    def test_exact_voter_text_own_score_and_new_time(self):
        vote = dict(note="Bitte flüssiger.",again="maybe",scores=dict.fromkeys(review.KEYS,2),unplayable=False)
        text = study.prompt(vote,True)
        self.assertIn(vote["note"], text)
        self.assertEqual(text.count("2/3"), 5)
        self.assertIn("Noch eine Runde? Vielleicht",text)
        self.assertIn("30 Minuten",text)
        self.assertNotIn("60 Minuten",text)
        self.assertNotIn("leeren Arbeitsordner",text)
        self.assertNotIn("Favorit",text)
        self.assertIn("game-check",text)
        self.assertEqual(study.LIMIT,1800)

    def test_no_invented_scores_or_feedback(self):
        blank = review.empty()["votes"]["E"]
        self.assertIn("erste spielbare Fassung",study.prompt(blank,False))
        self.assertNotIn("Vergebene Noten",study.prompt(blank,False))
        played = dict(blank,note="Funktioniert nicht.",unplayable=True)
        self.assertIn(played["note"],study.prompt(played,True))
        self.assertNotIn("Vergebene Noten",study.prompt(played,True))
        with self.assertRaises(ValueError):
            study.prompt(played,False)

    def test_isolated_copy(self):
        with tempfile.TemporaryDirectory() as td:
            a = Path(td)/"original"
            b = Path(td)/"new"/"site"
            study.write_assets(a,{"index.html":b"first","src/test.js":b"ok"})
            study.write_assets(b,study.fb.game.snapshot(a))
            (b/"index.html").write_bytes(b"changed")
            self.assertEqual((a/"index.html").read_bytes(),b"first")
            with self.assertRaises(FileExistsError):
                study.write_assets(a,{"index.html":b"overwrite"})
            with self.assertRaises(ValueError):
                study.write_assets(b,{"../outside":b"bad"})

    def test_only_pending_call_may_be_replayed(self):
        entry=dict(model="toy",messages=[dict(role="system",content="session 1"),
                                         dict(role="user",content="one task")])
        resumed=dict(model="toy",messages=[dict(role="system",content="session 2"),entry["messages"][1],
                                           dict(role="user",content=study.MARKER)])
        self.assertEqual(study.match_open(resumed,entry),entry)
        with self.assertRaises(ValueError):
            study.match_open(dict(resumed,model="different"),entry)
        with self.assertRaises(ValueError):
            study.match_open(entry,entry)
        with self.assertRaises(ValueError):
            study.match_open(dict(resumed,messages=resumed["messages"]+[dict(role="user",content="hint")]),entry)
        compact=dict(model="toy",messages=[dict(role="user",content="real\n\n### user\n"+study.MARKER)])
        self.assertEqual(study.strip_marker(compact)["messages"][0]["content"],"real")

    def test_feedback_response_only_for_revision(self):
        sheet=review.empty()
        for v in sheet["votes"].values():
            v.update(scores=dict.fromkeys(review.KEYS,1),again="no")
        sheet["favorite"]="none"
        self.assertTrue(review.complete(sheet,compared={"B"}))
        sheet["votes"]["B"]["addressed"]="part"
        self.assertTrue(review.complete(sheet,compared={"B"}))
        with self.assertRaises(ValueError):
            review.validate(sheet)
        with self.assertRaises(ValueError):
            review.validate(sheet,compared={"C"})
        sheet["votes"]["B"]["addressed"]="err"
        with self.assertRaises(ValueError):
            review.validate(sheet,compared={"B"})
