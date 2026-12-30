"""Offline pilot tests. No network, model calls, services or process control."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from local_llm_benchmark import creativity_analysis as a, creativity_judge as j, creativity_suite as s
from local_llm_benchmark.calibration_run import save


class TestCreativity(unittest.TestCase):
    def setUp(self):
        self.models, self.cases = s.inventory()
        self.rows = s.matrix(self.models, self.cases["tasks"])
        self.plan = dict(cases=self.cases, models=self.models, trials=self.rows, seconds=3600)

    def test_matrix(self):
        self.assertEqual(len(self.rows), 234)
        self.assertEqual(len({(r["model"], r["case"], r["seed"]) for r in self.rows}), 234)
        self.assertEqual(set(Counter(r["model"] for r in self.rows).values()), {18})
        self.assertEqual(set(Counter(r["case"] for r in self.rows).values()), {39})
        self.assertEqual(self.rows, s.matrix(self.models, self.cases["tasks"]))

    def test_same_message_and_profile(self):
        for r in self.rows:
            p = s.request(self.plan, r, last=True)
            reg = self.models[r["model"]]
            self.assertEqual(p["keep_alive"], 0)
            self.assertEqual(p["messages"][1]["content"], j.user(self.cases["tasks"][r["case"]]))
            self.assertEqual(p["options"]["num_ctx"], reg["num_ctx"])
            self.assertEqual(p["options"]["seed"], r["seed"])
            self.assertEqual(p.get("think"), reg["think"])
            self.assertEqual("think" in p, reg["think"] is not None)
            self.assertFalse(p["shift"] or p["truncate"])
            self.assertNotIn("baselines", json.dumps(p))

    def test_separation_and_blinding(self):
        groups = a.assignments(self.rows, "test")
        by_id = {r["id"]: r for r in self.rows}
        self.assertNotEqual(groups["quality"], groups["novelty"])
        for axis, batches in groups.items():
            self.assertEqual(len(batches), 39)
            self.assertEqual({code for group in batches for code in group.values()}, set(by_id))
            for batch in batches:
                self.assertEqual(len({by_id[code]["case"] for code in batch.values()}), 6)
                for code in batch.values():
                    packet = j.packet(self.cases, by_id[code]["case"], "Beispiel", axis)
                    self.assertFalse({"id", "model", "seed", "seconds"} & packet.keys())
                    self.assertEqual("conventional" in packet, axis == "novelty")
                    self.assertEqual("checks" in packet, axis == "quality")

    def test_hard_checks(self):
        t = self.cases["tasks"]["fund"]
        self.assertFalse(j.mechanics(t, "Sie können ihn behalten." * 2)["sentence_ok"])
        self.assertFalse(j.mechanics(t, "eins " * 251)["length_ok"])
        for axis in j.AXES:
            batch = {"a": j.packet(self.cases, "fund", "Der Brief", axis)}
            vote = {"a": dict(score=3, why="Begründung", quote="Brief",
                              detail=[True]*3 if axis == "quality" else "Post")}
            if axis == "quality":
                with self.assertRaises(ValueError):
                    j.validate(batch, axis, vote)
            else:
                j.validate(batch, axis, vote)
            vote["a"]["score"] = 1
            j.validate(batch, axis, vote)
            vote["a"]["quote"] = "Erfunden"
            with self.assertRaises(ValueError):
                j.validate(batch, axis, vote)

    def test_channels(self):
        p = s.request(self.plan, self.rows[0], last=False)

        def events(body, reason="stop"):
            return [dict(model=p["model"], message=dict(content=body), done=True,
                         done_reason=reason, eval_count=23, prompt_eval_count=40)]
        body = "[THINK]privat[/THINK]sichtbar"
        self.assertEqual(s.receive(p, events(body), True)["text"], "sichtbar")
        self.assertEqual(s.receive(p, events(body), False)["status"], "channel_leak")
        self.assertEqual(s.receive(p, events(""), False)["status"], "empty")
        self.assertEqual(s.receive(p, events("Text", "length"), False)["status"], "length")
        self.assertEqual(s.receive(p, events("gut"), False)["status"], "ok")

    def test_failures_and_duplicates(self):
        rows = [dict(model="m", case="x", status="ok", seconds=4,
                     quality={"score": q}, novelty={"score": n}, family=f)
                for q, n, f in [(3, 0, "a"), (0, 3, "a"), (2, 2, "b")]]
        rows.append(dict(model="n", case="x", status="timeout", seconds=3600))
        result = a.summarize(rows)
        self.assertEqual(result["m"]["both"], 1)
        self.assertEqual(result["m"]["tasks"]["x"]["distinct"], 2)
        self.assertEqual(result["n"]["planned"], 1)
        self.assertEqual(result["n"]["both"], 0)
        self.assertIsNone(result["n"]["seconds_median"])

    def test_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            t = self.rows[0]
            p = d / "trials" / t["id"]
            self.assertEqual(s.outcome(d, t, "sha")["status"], "pending")
            save(p / "started.json", {})
            self.assertEqual(s.outcome(d, t, "sha")["status"], "in_progress")
            save(p / "request.json", {})
            save(p / "response.json", {"text": "a"})
            s.seal(p, "sha", t, "ok", "", 15)
            self.assertEqual(s.outcome(d, t, "sha")["status"], "ok")
            save(p / "response.json", {"text": "b"})
            with self.assertRaises(ValueError):
                s.outcome(d, t, "sha")

    def test_pause_resume_without_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(s, "gate"), \
                patch.object(s, "verify_tag"), patch.object(s, "deployment", return_value={}), \
                patch.object(s.time, "monotonic", side_effect=range(0, 1000000, 60)), \
                patch("builtins.print"):
            d = Path(tmp)
            subset = self.rows[:2]
            m = subset[0]["model"]
            plan = dict(self.plan, trials=subset, runtime="test", deployments={m: {}})
            calls = []

            def measure(directory, plan, sha, trial, client):
                calls.append(trial["id"])
                cell = d / "trials" / trial["id"]
                save(cell / "started.json", {})
                save(cell / "request.json", {})
                save(cell / "response.json", {})
                if len(calls) == 1:
                    (d / "PAUSE").touch()
                return s.seal(cell, sha, trial, "ok", "ok", 1.0)

            with patch.object(s, "verified", return_value=plan), patch.object(s, "measure", measure):
                s.run(d, "abc", None)
                self.assertEqual(calls, ["c001"])
                self.assertEqual(j.read(d / "status.json")["state"], "paused")
                s.run(d, "abc", None, resume=True)
                self.assertEqual(calls, ["c001", "c002"])
                self.assertEqual(j.read(d / "status.json")["state"], "complete")

    def test_full_offline_analysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            rows = [dict(t, status="ok", seconds=10, answer="Antwort") for t in self.rows]

            def synthetic(folder, instructions, batch, validate):
                if "ideas" in batch:
                    result = {k: "Idee" for k in batch["ideas"]}
                else:
                    result = {k: dict(score=1, why="Test", quote="Antwort",
                                      detail=[False]*3 if "checks" in item else "A")
                              for k, item in batch.items()}
                validate(result)
                return result

            with patch.object(j, "assess", synthetic):
                result = a.review(d, self.plan, rows, "abc")
                summary = a.summarize(result)
                self.assertEqual(len(summary), 13)
                self.assertIn("0/18", a.report(summary))
                self.assertEqual(len(a.audit_sheet(rows, "abc")[0]), 6)
