"""Offline contract tests. Stockfish is exercised separately in the six-position study."""

import json
import unittest
from pathlib import Path

try:
    import chess
except ModuleNotFoundError:
    chess = None

if chess:
    from local_llm_benchmark.chess_evidence import (
        Evidence,
        discovered_line,
        lever,
        material,
        move_orders,
        play,
        position,
        preparation,
        wing_break,
    )
    from local_llm_benchmark.chess_harness import explain
    from local_llm_benchmark.chess_lesson import compile_lessons
    from local_llm_benchmark.chess_view import build

FIXTURE = Path(__file__).resolve().parents[1] / "tasks/chess/v0.1/cases.json"


@unittest.skipUnless(chess, "optional chess extra")
class ChessHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {r["id"]: r for r in json.loads(FIXTURE.read_text())}

    def test_illegal_alias_null_and_duplicate_inputs(self):
        for other in ["Nxd4", "f3d4", "O-O", "--", "b1a3"]:
            with self.subTest(other=other), self.assertRaises(ValueError):
                position(dict(self.cases["N1"], alternative=other))
        with self.assertRaises(ValueError):
            position(dict(self.cases["N1"], fen=chess.STARTING_FEN))

    def test_queen_line_is_visible_in_only_one_case(self):
        for k, ray in (("N1", "g4d1"), ("N2", "g4e2")):
            b, m, _ = position(self.cases[k])
            info = discovered_line(b, m)
            self.assertEqual(info["reply"].uci(), ray)
            self.assertFalse(b.is_pinned(chess.WHITE, chess.F3))
            child = play(b, m)
            self.assertEqual(child.is_legal(chess.Move.from_uci("g4d1")), k == "N1")
            if info["back"]:
                end = play(child, info["reply"], info["back"])
                self.assertEqual(material(end, True) - material(b, True), 3)
                self.assertEqual(end.piece_at(chess.D1).symbol(), "Q")

    def test_same_diagonal_with_black_as_learner(self):
        b, m, _ = position(self.cases["N1"])
        inverted = b.mirror()
        flipped = chess.Move(
            chess.square_mirror(m.from_square), chess.square_mirror(m.to_square)
        )
        self.assertEqual(discovered_line(inverted, flipped)["reply"].uci(), "g5d8")
        inverted.remove_piece_at(chess.G5)
        self.assertIsNone(discovered_line(inverted, flipped))

    def test_king_and_pawn_geometry(self):
        b, m, u = position(self.cases["R"])
        self.assertEqual(
            list(lever(b, m, u)),
            [
                (
                    chess.Move.from_uci("h6h5"),
                    chess.Move.from_uci("g4h5"),
                    chess.C7,
                    chess.H2,
                )
            ],
        )
        b.remove_piece_at(chess.C7)
        self.assertFalse(list(lever(b, m, u)))

    def test_alternative_and_tempo(self):
        b, m, u = position(self.cases["A2"])
        self.assertTrue(move_orders(b, m, u, chess.Move.from_uci("a7a6")))
        self.assertFalse(move_orders(b, m, u, chess.Move.from_uci("a7a4")))
        self.assertEqual(
            play(*position(self.cases["N1"])[::2]).fen(),
            play(*position(self.cases["N2"])[::2]).fen(),
        )

    def test_rook_recapture_requires_open_file(self):
        b, m, u = position(self.cases["A3"])
        push, take, bishop = next(wing_break(b, m, u))
        p, quiet, reply, win = preparation(b, m, u, push, take, bishop)
        self.assertEqual(win.uci(), "a1a8")
        self.assertTrue(play(b, m, p, quiet, push, take, reply).is_legal(win))
        b.remove_piece_at(chess.A8)
        self.assertFalse(preparation(b, m, u, push, take, bishop))

    def test_unknown_pair_abstains_and_score_perspective(self):
        class Analysis:
            def analyse(self, b, limit, game, root_moves):
                score = chess.engine.PovScore(chess.engine.Cp(43), chess.WHITE)
                return {"pv": root_moves, "score": score, "nodes": 1, "depth": 1}

        result = explain(
            Analysis(), {"moves": "e4", "focus": "e5", "alternative": "c5"}
        )
        self.assertEqual(result["kind"], "open")
        self.assertEqual(result["facts"], result["enriched"])
        self.assertEqual([x["cp"] for x in result["searches"]], [-43, -43])
        self.assertEqual(len(result["lines"]), 2)

    def test_reject_arbitrary_engine_replacement(self):
        class Wrong:
            def analyse(self, b, *args, **kwargs):
                return {"pv": [b.parse_san("e4")]}

        with self.assertRaises(ValueError):
            Evidence(Wrong(), chess.Board()).analyse(force=chess.Move.from_uci("d2d4"))

    def test_view_checks_replay_and_escapes_question(self):
        class Fake:
            def analyse(self, b, limit, game, root_moves):
                return {
                    "pv": root_moves,
                    "score": chess.engine.PovScore(chess.engine.Cp(0), b.turn),
                    "nodes": 1,
                    "depth": 1,
                }

        payload = "</script><p>example</p>"
        row = explain(Fake(), {**self.cases["N1"], "question": payload})
        page, _ = build([row], {})
        self.assertNotIn(payload, page)
        row["lines"][0]["fen"] = chess.STARTING_FEN
        with self.assertRaises(ValueError):
            build([row], {})

    def knight_lesson(self):
        case = self.cases["N1"]
        b, capture, shield = position(case)
        ev = Evidence(None, b)
        ev.line("Capture", [capture, play(b, capture).parse_san("Bxd1")])
        ev.line("Shield", [shield])
        record = {"case": case, "fen": b.fen(), "lines": ev.lines}
        topics = json.loads(FIXTURE.with_name("lessons.json").read_text())
        lesson = next(t for t in topics if t["id"] == case["id"])
        return [record], [case], [lesson]

    def test_lesson_replays_prefix_and_resets_before_alternative(self):
        steps = compile_lessons(*self.knight_lesson())[0]["steps"]
        first, capture, shield = steps
        self.assertEqual(capture["startLine"], "7. Nxd4")
        self.assertEqual(capture["endLine"], "7. Nxd4 Bxd1")
        self.assertEqual(capture["result"]["d1"], "Schwarz, Läufer")
        self.assertEqual(shield["startLine"], "")
        self.assertEqual(shield["pieces"], first["pieces"])
        self.assertEqual(shield["result"]["d1"], "Weiß, Dame")
        self.assertEqual(shield["result"]["e2"], "Weiß, Läufer")

    def test_lesson_requires_recorded_line_and_reachable_destination(self):
        records, cases, topics = self.knight_lesson()
        topics[0]["steps"][-1]["target"] = "e3"
        with self.assertRaisesRegex(ValueError, "Unreachable"):
            compile_lessons(records, cases, topics)
        records[0]["lines"].pop()
        with self.assertRaisesRegex(ValueError, "Unverified path"):
            compile_lessons(records, cases, topics)
        records[0]["lines"][0]["fen"] = chess.STARTING_FEN
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            compile_lessons(records, cases, topics)

    def test_queen_loss_needs_evaluation_and_verified_response(self):
        class Fake:
            def __init__(self, delta, reply):
                self.delta, self.reply = delta, reply

            def analyse(self, b, limit, game, root_moves):
                score = (
                    self.delta if root_moves and root_moves[0].uci() == "f3d4" else 0
                )
                pv = root_moves or [b.parse_san(self.reply)]
                return {
                    "pv": pv,
                    "score": chess.engine.PovScore(chess.engine.Cp(score), True),
                    "nodes": 1,
                    "depth": 2,
                }

        case = dict(self.cases["N1"], id="unknown")
        for diff, reply, expected in [
            (-500, "Bxd1", "queen_loss"),
            (-50, "Bxd1", "open"),
            (-500, "Bxd4", "open"),
        ]:
            self.assertEqual(explain(Fake(diff, reply), case)["kind"], expected)
