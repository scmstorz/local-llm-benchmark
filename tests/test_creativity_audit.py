"""Synthetic fixtures only. Does not read the private pilot or call a model."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import creativity_audit as audit


TASKS = {"fund": {"prompt": audit.SENTENCE, "words": 8},
         "labor": {"prompt": "Teste.", "words": 8}}


def example(code, q, n, case="fund", answer=audit.SENTENCE, checks=(True, True, True)):
    return dict(id=code, case=case, status="ok", answer=answer, family="X",
                quality=dict(score=q, detail=list(checks)), novelty=dict(score=n))


class CreativityAuditTests(unittest.TestCase):
    def test_exact_gate_and_dialogue_scenario_are_separate(self):
        quote = '„Sie können ihn behalten“, sagte er.'
        self.assertFalse(audit.mechanical(TASKS["fund"], quote)["sentence_ok"])
        self.assertTrue(audit.mechanical(TASKS["labor"], quote)["sentence_ok"])
        rows = [example("a", 1, 2, answer=quote),
                example("b", 1, 2, answer=quote + " Zu viele Wörter."),
                example("c", 1, 2, answer="Sie können ihn behalten?"),
                example("d", 1, 2, answer=audit.SENTENCE + " " + audit.SENTENCE)]
        result = audit.diagnostics(rows, TASKS)
        self.assertEqual(result["filters"]["words_failed"], 1)
        self.assertEqual(result["sensitivity"]["baseline"]["hits"], [])
        self.assertEqual(result["sensitivity"]["dialogue"]["hits"], ["a"])
        self.assertEqual(result["sensitivity"]["all_three_only"]["both"], 4)

    def test_technical_outcomes_and_thresholds(self):
        rows = [dict(status="timeout"), example("a", 2, 2), example("b", 3, 1),
                example("c", 1, 3, checks=(True, False, True)),
                example("d", 1, 1, checks=(False, False, True))]
        result = audit.diagnostics(rows, TASKS)
        self.assertEqual((result["planned"], result["evaluated"]), (5, 4))
        self.assertEqual(sum(map(sum, result["matrix"])), 4)
        self.assertEqual(result["exceptions"]["only_check_2"], ["c"])
        scenarios = result["sensitivity"]
        self.assertEqual(scenarios["baseline"]["hits"], ["a"])
        self.assertEqual(scenarios["two_checks"]["hits"], ["a", "c"])
        self.assertEqual(scenarios["relax_n"]["hits"], ["a", "b"])
        self.assertEqual(scenarios["both_at_least_one"]["both"], 4)

    def test_families_require_same_task_and_meaningful_label(self):
        rows = [example("a", 2, 2), example("b", 2, 0), example("c", 3, 1, "labor"),
                dict(example("d", 0, 0), family="leer")]
        result = audit.diagnostics(rows, TASKS)
        self.assertEqual(result["nonempty_families"], 2)
        self.assertEqual(result["repeated_families"], 1)
        self.assertEqual(result["mixed_novelty"], [[("a", 2), ("b", 0)]])

    def test_positions_handle_short_packets(self):
        index = {x["id"]: x for x in [example("a", 2, 0), example("b", 3, 1),
                                      example("c", 0, 0)]}
        order = [{"A0": "a", "A1": "b"}, {"A0": "c"}]
        result = audit.positions(order, "quality", index, repeats=9)
        self.assertEqual(result["total"], [2, 1])
        self.assertEqual(result["positive"], [1, 1])
        self.assertEqual(result["at_least_as_dispersed"], 1)

    def test_mismatch_and_unexpected_actions_are_rejected(self):
        with self.assertRaises(ValueError):
            audit.exact([True], [1], "flags")
        events = [{"type": "item.completed", "item": {"type": "agent_message", "text": "{}"}},
                  {"type": "turn.completed"}]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.jsonl"
            path.write_text("\n".join(map(json.dumps, events)))
            self.assertEqual(audit.event_votes(path.parent), {})
            events.insert(0, {"type": "item.started", "item": {"type": "command_execution"}})
            path.write_text("\n".join(map(json.dumps, events)))
            with self.assertRaisesRegex(ValueError, "judge action"):
                audit.event_votes(path.parent)


if __name__ == "__main__":
    unittest.main()
