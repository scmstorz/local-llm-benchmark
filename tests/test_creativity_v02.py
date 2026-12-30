"""Synthetic tests of allocation, isolation and ordinal rules without model calls."""
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

from scripts import creativity_v02 as study
from scripts import creativity_v02_report as report
from scripts import creativity_v02_resume as resume


class V02Tests(unittest.TestCase):
    def test_comparison_respects_open_choices(self):
        examples = [dict(choice=k,repair=r) for k,r in (
            ("weiter",0),("weiter",2),("weiter",3),("neu",2),("neu",4),("offen",1))]
        self.assertEqual(report.compare_repair(examples),
                         dict(n=5,tp=2,fp=1,tn=1,fn=1,correct=3,always_keep=3,always_new=2))

    def test_outage_extension_requires_absent_answers(self):
        job = dict(arm="choice")
        batch = {"A0":dict(answer="Ein Beleg.")}
        with tempfile.TemporaryDirectory() as w:
            folder = Path(w)
            for i in range(5):
                path = folder / f"call-{i+1}"
                path.mkdir()
                (path/"input.json").write_text(json.dumps(study.cli_input(job,batch)))
                (path/"events.jsonl").write_text(json.dumps(
                    dict(type="error",message="Reconnecting... 2/5")))
            ended = (path/"events.jsonl").stat().st_mtime
            self.assertEqual(resume.remaining_delay(folder,job,batch,ended),300)
            self.assertEqual(resume.remaining_delay(folder,job,batch,ended+400),0)
            for log in folder.glob("call-*/events.jsonl"):
                with log.open("a") as out:
                    out.write("\n"+json.dumps(dict(type="item.completed",item=dict(type="agent_message"))))
            with self.assertRaisesRegex(ValueError,"Limit"):
                resume.remaining_delay(folder,job,batch,ended+400)

    def test_decision_is_per_text(self):
        self.assertEqual(report.majority(["weiter", "neu", "weiter"]), "weiter")
        self.assertEqual(report.majority(["offen", "neu", "neu"]), "neu")
        self.assertEqual(report.majority(["weiter", "neu", "offen"]), "offen")
        self.assertEqual(report.majority(["offen", "offen", "weiter"]), "offen")
        with self.assertRaises(ValueError):
            report.majority(["weiter", "weiter"])

    def test_missing_and_reused_votes(self):
        row = dict(id="x", case="fund", seed=1, model="test", status="ok", seconds=3,
                   answer="Text", novelty=dict(score=2), quality=dict(score=1), family="A", both=False)
        failure = dict(id="z",case="fund",seed=2,model="test",status="timeout",seconds=3)
        prior = {"x":[dict(source="blind-01", vote=dict(quote="Text",choice=choice))
                      for choice in ("neu","weiter","weiter")]}
        tech = dict(arm="technical",wave=0,codes=["x"])
        vote = dict(A0=dict(quote="Text",repair=2,finding="kern",why="=danger",change="edit"))
        with self.assertRaises(ValueError):
            report.join(dict(jobs=[]),[row],prior,[])
        joined = report.join(dict(jobs=[tech]),[row,failure],prior,[vote])
        output = report.describe(joined)
        self.assertEqual((output["planned"],output["evaluated"]),(2,1))
        self.assertEqual(output["kept_core_ids"], ["x"])
        self.assertEqual(output["unanimous"], 0)
        self.assertEqual(output["kept_original"], 1)
        self.assertNotIn("choice",joined[1])
        csv_rows = list(csv.reader(io.StringIO(report.overview(joined)),delimiter=";"))
        self.assertEqual(list(map(len, csv_rows)),[14]*3)
        self.assertIn("'=danger",csv_rows[1])
        with self.assertRaises(ValueError):
            report.join(dict(jobs=[dict(tech,arm="choice")]), [row], prior,[vote])

    def test_schedule(self):
        rows = {f"{t}-{i}": dict(case=t) for t, n in zip(study.QUESTIONS, [38,37,39,37,38,37])
                for i in range(n)}
        old = {f"{t}-{i}" for t in study.QUESTIONS for i in range(6)}
        jobs = study.schedule(rows, old, "fixed")
        self.assertEqual(len(jobs), 138)
        self.assertEqual(jobs, study.schedule(rows, old, "fixed"))
        self.assertEqual(sum(len(job["codes"]) for job in jobs), 796)
        for job in jobs:
            self.assertEqual(len(set(rows[c]["case"] for c in job["codes"])), len(job["codes"]))
        for code in rows:
            tech = [job for job in jobs if job["arm"] == "technical" and code in job["codes"]]
            self.assertEqual(len(tech), 1)
            where = [(job["wave"], job["codes"].index(code)) for job in jobs
                     if job["arm"] == "choice" and code in job["codes"]]
            if code in old:
                self.assertEqual(where, [])
            else:
                self.assertEqual(sorted(w for w, _ in where), [0,1,2])
                self.assertEqual(len(set(p for _, p in where)), 3)
                self.assertEqual({p//3 for _,p in where}, {0,1})

    def test_separation_and_unchanged_choice(self):
        index = {"idX":dict(case="fund", answer="Genau dieser Wortlaut.", model="geheim",
                            seed=2, quality=3, novelty=3, vote="weiter")}
        cases = dict(system="System", tasks={"fund":dict(prompt="Ein Auftrag",words=10)})
        for arm in study.PROMPTS:
            job = dict(codes=["idX"],arm=arm)
            item = study.packet(cases,index,job)["A0"]
            fields = {"task","answer","system"}
            if arm == "technical":
                fields |= {"checks","words"}
            self.assertEqual(set(item),fields)
            self.assertEqual(item["answer"], index["idX"]["answer"])
        self.assertEqual(study.PROMPTS["choice"],study.blind.PROMPTS["choice"])

    def test_correction_is_independent_of_severity(self):
        item = dict(words=3, task="Test. Höchstens 3 Wörter.", answer="Das falsche Vorzeichen.")
        v = dict(finding="kern",repair=2,quote="Vorzeichen",why="Falsch",change="Umkehren")
        def verify(v):
            return study.validate({"A0":item},"technical",{"A0":v})
        self.assertEqual(verify(v)["A0"],v)
        for bad in (dict(repair=True), dict(repair=1), dict(repair=5), dict(why=" "),
                    dict(quote="fremd"), dict(finding="vielleicht")):
            with self.assertRaises(ValueError):
                verify({**v,**bad})
        ok = dict(v, finding="ok", repair=0)
        self.assertEqual(verify(ok)["A0"],ok)
        item["words"] += 1
        with self.assertRaises(ValueError):
            verify(ok)

    def test_retry_cannot_replace_valid_vote_or_tool_actions(self):
        job = dict(arm="choice")
        batch = {"A0":dict(answer="Ein Beleg.")}
        vote = dict(A0=dict(choice="neu",quote="Beleg",why="Grund"))
        with tempfile.TemporaryDirectory() as w:
            d = Path(w)
            (d/"input.json").write_text(json.dumps(study.cli_input(job,batch)))
            def classify(kind="agent_message"):
                events = [dict(type="item.completed",item=dict(type=kind,text=json.dumps(vote))),
                          dict(type="turn.completed")]
                (d/"events.jsonl").write_text("\n".join(map(json.dumps,events)))
                return study.retry_reason(d,job,batch)
            with self.assertRaisesRegex(ValueError, "Unsealed"):
                classify()
            with self.assertRaisesRegex(ValueError, "Unexpected action"):
                classify("command_execution")
            vote["A0"]["quote"]="beleg"
            self.assertEqual(classify(),"quote")


if __name__ == "__main__":
    unittest.main()
