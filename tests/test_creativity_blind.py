"""Synthetic tests for the follow-up. No private data or inference required."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import creativity_blind as study
from scripts import creativity_blind_analysis as analysis
from scripts import creativity_blind_resume as resume


def synthetic():
    tasks = {name: dict(words=20, prompt="Beschreibe das Thema.", checks=["a", "b", "c"],
                        excellent="D", axis="E", baselines=["Geläufiges Prinzip"])
             for name in study.CASES}
    index = {f"c{number:03}": dict(case=name, model="MODEL_MASK", seed=523407,
                                   answer=f"Ein Text über {name}.", quality=dict(score=2),
                                   novelty=dict(score=1), both=False)
             for name, ids in study.CASES.items() for number in ids}
    return dict(tasks=tasks, system="Deutsch"), index


class BlindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jobs = study.design("fixed-seed")
        cls.cases, cls.index = synthetic()

    def test_schedule(self):
        self.assertEqual(self.jobs, study.design("fixed-seed"))
        self.assertEqual(len(self.jobs), 55)
        self.assertEqual(len(self.index), 30)
        for job in self.jobs:
            self.assertEqual({self.index[c]["case"] for c in job["codes"]}, set(study.CASES))
        for arm, n in study.REPEATS.items():
            jobs = [job for job in self.jobs if job["arm"] == arm]
            for wave in range(n):
                observed = [c for job in jobs if job["wave"] == wave for c in job["codes"]]
                self.assertEqual(Counter(observed), Counter(self.index.keys()))
            if n == 3:
                for code in self.index:
                    slots = [j["codes"].index(code) for j in jobs if code in j["codes"]]
                    self.assertEqual(len(set(slots)), 3)
                    self.assertEqual({i // 3 for i in slots}, {0, 1})

    def test_no_hidden_information(self):
        for job in self.jobs:
            batch = study.packet(self.cases, self.index, job)
            text = json.dumps(batch)
            self.assertNotIn("MODEL_MASK", text)
            self.assertNotIn("523407", text)
            for code in self.index:
                self.assertNotIn(code, text)
            for i, item in enumerate(batch.values()):
                self.assertEqual(item["answer"], self.index[job["codes"][i]]["answer"])
                if job["arm"] in ("idea", "choice", "delivery"):
                    extra = {"words"} if job["arm"] == "delivery" else set()
                    self.assertEqual(set(item), {"system", "task", "answer"} | extra)

    def test_evidence_and_scales(self):
        batch = {"A0": dict(answer="Kurzer Hinweis.")}
        vote = dict(score=1, repair=2, change="Korrigieren", why="Ein Grund", quote="Hinweis")
        self.assertEqual(study.validate(batch, "delivery", {"A0": vote})["A0"], vote)
        for bad in (dict(quote="falsch"), dict(score=True), dict(score=2), dict(repair=5),
                    dict(repair=0), dict(why=""), dict(model="X")):
            with self.assertRaises(ValueError):
                study.validate(batch, "delivery", {"A0": {**vote, **bad}})

    def test_decode_ordinal_medians_open_and_shuffle(self):
        ratings = {"quality": [3], "novelty": [2], "idea": [3, 0, 2], "delivery": [0, 2, 1]}
        packs = []
        for j in self.jobs:
            k, t = j["arm"], j["wave"]
            if k == "choice":
                vote = dict(choice=["offen", "weiter", "neu"][t])
            else:
                vote = dict(score=ratings[k][t])
                if k == "delivery":
                    vote.update(repair=[4, 1, 2][t])
            packs.append({f"A{i}": vote for i in range(6)})
        entries = analysis.decode({"schedule": self.jobs}, self.index, packs)
        self.assertTrue(all(x["choose"] is None for x in entries))
        self.assertTrue(all(x["rules"]["proposal"] for x in entries))
        self.assertTrue(all(x["rules"]["repeat"] for x in entries))
        self.assertTrue(all(x["repair"] == 2 and x["delivery"] == 1 for x in entries))
        out = analysis.analyse(entries)
        self.assertEqual(out["overall"]["proposal"]["n"], 0)
        self.assertIsNone(out["overall"]["proposal"]["specificity"])
        self.assertEqual(out["stability"]["novelty"]["threshold"]["unanimous"], 0)
        self.assertEqual(len(out["paired"]["original"]["open"]), 30)
        self.assertIn("W", analysis.markdown(entries))

    def test_paired_counts(self):
        entries = [dict(id=str(i), choose=target, rules=dict(a=x, b=y))
                   for i, (target, x, y) in enumerate([(True, True, True), (False, True, False),
                       (True, False, False), (False, False, True), (None, True, True)])]
        out = analysis.metrics(entries, "a")
        self.assertEqual([out[k] for k in ("tp", "fp", "tn", "fn")], [1] * 4)
        self.assertEqual(analysis.paired(entries, "a", "b"),
                         dict(both=["0"], left=["3"], right=["1"], neither=["2"], open=["4"]))

    def test_positions_equal_weight_per_case(self):
        out = analysis.position([[True, True, False], [False, True, True]], [[0, 1, 3], [0, 4, 3]])
        self.assertEqual(out, dict(first=.5, second=.5, more_late=1, more_early=1))
        self.assertEqual(analysis.stability([[1, 1, 1], [1, 0, 1]])["pairs"], 4)

    def test_fresh_threads(self):
        with TemporaryDirectory() as work:
            for i in range(2):
                directory = Path(work) / f"set-{i:02}" / "call-1"
                directory.mkdir(parents=True)
                (directory / "events.jsonl").write_text(json.dumps(
                    dict(type="thread.started", thread_id="repeated")))
            with self.assertRaisesRegex(ValueError, "Reused"):
                analysis.evidence(Path(work), 2)

    def test_transport_recovery_still_rejects_judge_tools(self):
        events = [dict(type="error", message="Reconnecting... 2/5"),
                  dict(type="item.completed", item=dict(
                      type="error", message="Falling back from WebSockets to HTTPS transport."))]
        with TemporaryDirectory() as work:
            path = Path(work) / "events.jsonl"
            path.write_text("\n".join(map(json.dumps, events)))
            self.assertEqual(resume.reason(path.parent, "idea", {}), "transport")
            events.append(dict(type="item.started", item=dict(type="command_execution")))
            path.write_text("\n".join(map(json.dumps, events)))
            with self.assertRaisesRegex(ValueError, "Unexpected action"):
                resume.reason(path.parent, "idea", {})

    def test_only_capitalization_retry(self):
        batch = {"A0": dict(answer="Ein Satz.")}
        with TemporaryDirectory() as work:
            path = Path(work) / "events.jsonl"
            for quote in ("ein Satz.", "anders", "Ein Satz."):
                vote = dict(A0=dict(choice="neu", why="Ein Grund", quote=quote))
                events = [dict(type="item.completed", item=dict(type="agent_message",
                                                                text=json.dumps(vote))),
                          dict(type="turn.completed")]
                path.write_text("\n".join(map(json.dumps, events)))
                if quote == "ein Satz.":
                    self.assertEqual(resume.reason(path.parent, "choice", batch), "capitalization")
                else:
                    with self.assertRaises(ValueError):
                        resume.reason(path.parent, "choice", batch)


if __name__ == "__main__":
    unittest.main()
