"""Read-only checks on the v0.4 aggregate and synthetic evidence."""
from collections import Counter
import json
import re
from statistics import median
import unittest

from scripts import coding_harness_report as audit


REPORT = audit.ROOT / "reports/coding/coding-harness-comparison-v0.4.json"


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit.load(REPORT)
        cls.rows = cls.report["cells"]

    def test_matrix_and_frozen_outcomes(self):
        rows = self.rows
        self.assertEqual(len(rows), 120)
        self.assertEqual(len({(r["model"], r["harness"], r["task"], r["seed"]) for r in rows}), 120)
        self.assertEqual(audit.summary(rows), self.report["total"])
        self.assertEqual(Counter(r["status"] for r in rows), dict(
            complete=105, infrastructure_failure=12, safety_stop=1, task_limit=1, tool_loop=1))
        self.assertEqual(sum(r["accepted"] for r in rows), 91)
        self.assertEqual({r["cell"] for r in rows if r["artifact"] and not r["accepted"]},
                         {"c057", "c089", "c111"})
        self.assertEqual({r["cell"] for r in rows if r["artifact"] is None}, {"c013", "c051"})
        self.assertEqual({r["cell"] for r in rows if r["public"] and not r["hidden"]}, {"c035"})

    def test_match_by_task_seed_and_model_only_successful_times(self):
        p = audit.paired(list(reversed(self.rows)), "harness", "OpenCode", "Pi")
        self.assertEqual((p["n"], p["both"], p["left_faster"], p["right_faster"]), (24, 20, 18, 2))
        self.assertEqual(p["median_delta_seconds"], -122.19)
        self.assertEqual(p["right_only"], ["c052"])
        self.assertEqual(p["left_only"], [])
        self.assertTrue(all(g["n"] == 13 for g in self.report["common_success"].values()))
        with self.assertRaises(ValueError):
            audit.paired(self.rows[1:], "harness", "OpenCode", "Pi")

    def test_cli_completion_is_not_a_test_pass(self):
        self.assertIs(audit.test_result("Ran 4 tests in 0.1s\n\nFAILED (errors=3)\n[Completed]"), False)
        self.assertIs(audit.test_result("Ran 5 tests in 0.1s\n\nOK\n[Completed]"), True)
        self.assertIsNone(audit.test_result("OK"))
        self.assertEqual(sum(r["test_events"] for r in self.rows), 239)
        self.assertEqual({r["cell"] for r in self.rows if r["failed_after_write"] and r["accepted"]},
                         {"c017", "c054", "c076"})

    def test_provider_evidence_and_native_tools_are_distinct(self):
        self.assertEqual(sum(len(r.get("http409_overlap_ms", [])) for r in self.rows), 17)
        cells = {r["cell"]: r for r in self.rows}
        self.assertEqual(cells["c007"]["write_events"], 0)
        self.assertEqual(cells["c007"]["last_history"]["refused_edits"], 20)
        self.assertEqual(cells["c013"]["last_stream_native_calls"], 16862)
        self.assertEqual(cells["c013"]["test_events"], 1)
        self.assertEqual(cells["c103"]["status"], "complete")
        self.assertEqual(cells["c103"]["finding"], "loop_intervention")

    def test_no_local_paths_or_raw_payloads_in_export(self):
        encoded = json.dumps(self.report)
        for marker in ("/Users/", "/private/", "/var/", "127.0.0.1", "localhost", '"messages"',
                       '"stdout"', '"stderr"', '"content"', '"arguments"', '"tool_calls"'):
            self.assertNotIn(marker, encoded)

    def test_published_tables(self):
        body = REPORT.with_suffix(".md").read_text()
        tables = []
        for table in re.findall(r"(?:^\|.*\n)+", body, re.M):
            rows = [[v.strip().replace("**", "").removesuffix(" s").replace(".", "")
                     for v in line.strip("|").split("|")] for line in table.strip().splitlines()]
            self.assertEqual(len(set(map(len, rows))), 1)
            tables.append(rows[2:])
        self.assertEqual(len(tables), 8)
        for i, model in enumerate(self.report["models"]):
            subset = [r for r in self.rows if r["model"] == model and r["accepted"]]
            for j, harness in enumerate(self.report["harnesses"], 1):
                times = [r["seconds"] for r in subset if r["harness"] == harness]
                self.assertEqual(int(tables[0][i][j]), len(times))
                self.assertEqual(tables[2][i][j], str(round(median(times))) if times else "–")
            for j, task in enumerate(self.report["tasks"]):
                self.assertEqual(int(tables[1][j][i+1]), sum(r["task"] == task for r in subset))
        for row in tables[3]:
            def accepted_times(harness):
                return {(r["model"], r["seed"], r["task"]): r["seconds"] for r in self.rows
                        if r["harness"] == harness and r["accepted"]}
            a, b = accepted_times("OpenCode"), accepted_times(row[0])
            diff = [b[k]-a[k] for k in a.keys() & b.keys()]
            self.assertEqual(row[1:], [str(len(a.keys()-b.keys())), str(len(b.keys()-a.keys())),
                                      str(len(diff)), f"{sum(x>0 for x in diff)}/{len(diff)}",
                                      str(round(median(diff)))])
        for i, name in enumerate(self.report["harnesses"]):
            g = self.report["common_success"][name]
            h = self.report["harnesses"][name]
            self.assertEqual(list(map(int, tables[4][i][1:])), [
                round(g["median_seconds"]), g["median_requests"], g["median_tools"],
                g["median_success_tokens"], h["requests"], h["tools"]])
            self.assertEqual(list(map(int, tables[5][i][1:])), [
                h[k] for k in ("test_events", "cases_with_tests", "public_failed",
                               "failed_then_passed", "accepted_after_failed_test")])
        failed = [r for r in self.rows if not r["accepted"]]
        self.assertCountEqual(re.findall(r"\bc\d{3}\b", str(tables[6])), [r["cell"] for r in failed])
        self.assertCountEqual(re.findall(r"\bc\d{3}\b", str(tables[7])),
                              [r["cell"] for r in failed if r["artifact"]])

    @unittest.skipUnless((audit.STUDY / "results.json").exists(), "private study unavailable")
    def test_rebuild_from_private_study(self):
        self.assertEqual(audit.build(), self.report)
