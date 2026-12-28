"""Test the lesson contract without private games, an engine or network access."""

import unittest
from pathlib import Path

try:
    import chess
except ModuleNotFoundError:
    chess = None

if chess:
    from local_llm_benchmark.chess_transfer import (
        branch,
        build,
        check_record,
        choices,
        compile_case,
        display_lesson,
        signals,
    )


@unittest.skipUnless(chess, "optional chess extra")
class TransferTests(unittest.TestCase):
    def setUp(self):
        if not chess:
            return
        self.board = chess.Board()
        self.path = [chess.Move.from_uci(m) for m in ["e2e4", "e7e5", "g1f3"]]
        self.script = {
            "move": "e4",
            "ask": "Wie weiter?",
            "hint": "Entwickle eine Figur.",
            "after": 1,
            "line": [["e5", "Zentrum"], ["Nf3", "Angriff", "f3e5"]],
        }
        self.seen = {tuple(self.path[:n]) for n in (2, 3)}

    def lesson(self):
        return branch(self.board, self.path[0], self.script, self.seen)

    def test_comparison_requires_two_stable_scores(self):
        for scores, value in [
            ([[0, 75], [10, 115]], "second"),
            ([[110, 35], [0, -75]], "first"),
            ([[0, 74], [74, 0]], "near"),
            ([[80, 0], [0, 80]], "uncertain"),
            ([[90, 0], [10, 0]], "uncertain"),
            ([[None, 0], [23, 0]], "mate"),
        ]:
            self.assertEqual(signals(scores), value)

    def test_read_position_after_given_reply_and_german_notation(self):
        b = self.lesson()
        self.assertEqual(b["candidate"]["last"], "e2e4")
        self.assertEqual(b["candidate"]["pieces"]["e7"], "p")
        self.assertNotIn("e5", b["candidate"]["pieces"])
        self.assertEqual(b["start"]["pieces"]["e5"], "p")
        self.assertTrue(b["start"]["white"])
        self.assertEqual(b["start"]["last"], "e7e5")
        self.assertEqual(b["legal"][b["response"]], "Sf3")
        self.assertEqual(b["frames"][1]["arrows"], ["f3e5"])
        self.assertIn("g1", b["pieceHint"])

    def test_presentation_can_rephrase_but_cannot_replace_exercise(self):
        lesson = {"branches": [self.script]}
        revision = {"branches": [dict(self.script, ask="Dein Plan?")]}
        self.assertEqual(display_lesson(lesson, revision), revision)
        for change in ({"after": 0}, {"move": "d4"}, {"line": [["c5", "Test"]]}):
            with self.assertRaisesRegex(ValueError, "display revision"):
                display_lesson(lesson, {"branches": [dict(self.script, **change)]})

    def test_missing_support_cannot_be_filled_by_longer_line(self):
        self.seen.remove(tuple(self.path[:2]))
        with self.assertRaisesRegex(ValueError, "Missing evidence"):
            self.lesson()

    def test_unsupported_arrow_and_conflicting_feedback(self):
        self.script["notes"] = {"Nf3": "other"}
        with self.assertRaisesRegex(ValueError, "alternative feedback"):
            self.lesson()
        self.script.pop("notes")
        self.script["line"][1][2] = "f3g3"
        with self.assertRaisesRegex(ValueError, "real attack"):
            self.lesson()

    def test_underpromotion_remains_a_distinct_choice(self):
        b = chess.Board("8/7P/6k1/8/8/8/8/K7 w - - 0 1")
        moves = choices(b)
        self.assertEqual(moves["h7h8n"], "h8=S+")
        self.assertEqual(moves["h7h8q"], "h8=D")
        self.assertEqual(len([s for s in moves if s.startswith("h7h8")]), 4)

    def test_replay_checks_prefix_fen_and_legality(self):
        row = {
            "prefix": ["e2e4"],
            "pv": ["e7e5"],
            "san": "1...e5",
            "forced": None,
            "fen": self.board.fen(),
        }
        with self.assertRaises(ValueError):
            check_record(self.board, row)
        self.board.push(self.path[0])
        row["fen"] = self.board.fen()
        self.assertEqual(
            check_record(chess.Board(), row), ([self.path[0]], [self.path[1]])
        )
        row["pv"] = ["e7e4"]
        with self.assertRaises(ValueError):
            check_record(chess.Board(), row)

    def test_reversed_control_and_examined_trap(self):
        def search(before, pv, budget, score=0):
            b = self.board.copy()
            for u in before:
                b.push_uci(u)
            moves = [chess.Move.from_uci(x) for x in pv]
            return {
                "prefix": before,
                "pv": pv,
                "budget": budget,
                "fen": b.fen(),
                "san": b.variation_san(moves),
                "forced": None if before else pv[0],
                "cp": score,
            }

        a, b = "e2e4", "d2d4"
        row = {
            "case": {
                "id": "01",
                "phase": "Test",
                "fen": self.board.fen(),
                "focus": "e4",
                "alternative": "d4",
            },
            "fen": self.board.fen(),
            "kind": "open",
            "searches": [search([], [a], 900000, 80), search([], [b], 900000)],
        }
        controls = [
            search([], [b], 2700000),
            search([], [a], 2700000, 90),
            search([a], ["c7c5"], 900000),
            search([b], ["d7d5"], 900000),
        ]
        extra = [search([a, "e7e5"], ["g1f3"], 350000)]
        text = {
            "id": "01",
            "title": "Example",
            "intro": "choose",
            "signal": "first",
            "takeaway": "test",
            "branches": [
                dict(self.script, after=0),
                dict(self.script, move="d4", after=0, line=[["d5", "T"]]),
            ],
        }
        _, stats = compile_case(row, controls, extra, text)
        self.assertEqual(stats["reply_in_pv"], [False, True])
        self.assertEqual(stats["cp"], [[80, 0], [90, 0]])
        with self.assertRaisesRegex(ValueError, "Wrong root"):
            compile_case(row, controls[1::-1] + controls[2:], extra, text)

    def test_payload_cannot_close_script(self):
        template = (
            Path(__file__).resolve().parents[1] / "tasks/chess/v0.2/training.html"
        )
        html = build([{"title": "</script><img src=x>"}], template)
        self.assertNotIn("</script><img", html)
        self.assertNotIn("SCRIPT_HASH", html)
        self.assertNotIn("COURSE_DATA", html)
