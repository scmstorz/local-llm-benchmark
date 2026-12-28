"""Board-level evidence for a pair of legal opening moves. Optional dependency: chess."""

from __future__ import annotations

import hashlib
import io
import json
import time
from pathlib import Path

import chess
import chess.engine
from chess import pgn

sq = chess.square_name
Move = chess.Move
Board = chess.Board
VALUES = (0, 1, 3, 3, 5, 9, 0)
MATERIAL = "1e3cd33344f99a38"
STUDY_SHA = "69d525865791847a2e1d8d736a7e4ee90eb65adca6d5f64d5e8dfcd6b76ca2dd"


def play(board: Board, *moves: Move) -> Board:
    b = board.copy()
    for move in moves:
        if not b.is_legal(move) or b.is_game_over():
            raise ValueError(f"{move} is not playable on {b.fen()}")
        b.push(move)
    return b


def material(b: Board, side: bool) -> int:
    return sum(
        VALUES[p.piece_type] * (1 if p.color == side else -1)
        for p in b.piece_map().values()
    )


def key(b: Board) -> str:
    return " ".join(b.fen().split()[:4])


def position(case: dict) -> tuple[Board, Move, Move]:
    if not case.get("moves") and not case.get("fen"):
        raise ValueError("Provide moves from the opening or a FEN")
    if case.get("moves"):
        b = Board()
        for token in case["moves"].split():
            b = play(b, b.parse_san(token))
        if case.get("fen", b.fen()) != b.fen():
            raise ValueError("Position and move history disagree")
    else:
        b = Board(case["fen"])
    if not b.is_valid() or b.is_game_over():
        raise ValueError("Invalid or finished position")
    focus, other = (b.parse_san(case[x]) for x in ("focus", "alternative"))
    if focus == other or not b.is_legal(focus) or not b.is_legal(other):
        raise ValueError("Provide two distinct legal moves")
    return b, focus, other


class Evidence:
    """All search scores are for the learner. Every example is replayed from the same root."""

    def __init__(self, engine, b: Board):
        self.engine = engine
        self.b = b
        self.searches = []
        self.lines = []

    def analyse(self, path=(), *, force=None, nodes=350_000):
        pos = play(self.b, *path)
        if pos.is_game_over():
            raise ValueError("Search beyond end of game")
        if force is not None and not pos.is_legal(force):
            raise ValueError("Illegal root restriction")
        start = time.monotonic()
        result = self.engine.analyse(
            pos,
            chess.engine.Limit(nodes=nodes),
            game=object(),
            root_moves=[force] if force else None,
        )
        pv = result["pv"]
        if not pv or (force and pv[0] != force):
            raise ValueError("Missing or conflicting engine move")
        play(pos, *pv)
        score = result["score"].pov(self.b.turn)
        record = {
            "fen": pos.fen(),
            "prefix": [m.uci() for m in path],
            "forced": force.uci() if force else None,
            "budget": nodes,
            "nodes": result["nodes"],
            "depth": result["depth"],
            "cp": score.score(),
            "mate": score.mate(),
            "seconds": round(time.monotonic() - start, 4),
            "pv": [m.uci() for m in pv],
            "san": pos.variation_san(pv),
        }
        self.searches.append(record)
        return record

    def line(self, title, path, arrows=()):
        pos = play(self.b, *path)
        self.lines.append(
            {
                "title": title,
                "san": self.b.variation_san(path),
                "moves": [m.uci() for m in path],
                "fen": pos.fen(),
                "arrows": [[sq(a), sq(b)] for a, b in arrows],
            }
        )


def discovered_line(b: Board, move: Move):
    """Trace a slider through a vacated square towards the learner's queen.

    A relative pin can make a legal capture disastrous. Also look for a
    remaining blocker that can be recaptured by the original moving piece.
    """
    child = play(b, move)
    side = b.turn
    for target in b.pieces(chess.QUEEN, side):
        if target == move.from_square:
            continue
        for src in b.attackers(not side, move.from_square):
            if child.piece_type_at(src) not in (chess.BISHOP, chess.ROOK, chess.QUEEN):
                continue
            between = chess.between(src, target)
            if not between & chess.BB_SQUARES[move.from_square]:
                continue
            direct = Move(src, target)
            if child.is_legal(direct):
                return {"ray": (src, target), "reply": direct, "back": None}
            remaining = list(chess.scan_forward(between & child.occupied))
            if len(remaining) != 1:
                continue
            block = remaining[0]
            reply = Move(src, block)
            back = Move(move.to_square, block)
            if (
                child.color_at(block) == side
                and child.is_legal(reply)
                and play(child, reply).is_legal(back)
            ):
                return {"ray": (src, target), "reply": reply, "back": back}
    return None


def lever(b: Board, strong: Move, weak: Move):
    """Find a common pawn move hitting a pawn on the more exposed king's wing."""
    safer, exposed = (play(b, m) for m in (strong, weak))
    side = b.turn
    king = exposed.king(side)
    if not (b.is_castling(strong) and b.is_castling(weak)):
        return
    zone = chess.SquareSet(chess.BB_KING_ATTACKS[king])
    for q in exposed.pieces(chess.QUEEN, not side):
        for hit in exposed.attacks(q) & zone & exposed.pieces(chess.PAWN, side):
            for push in exposed.legal_moves:
                if (
                    exposed.piece_type_at(push.from_square) != chess.PAWN
                    or exposed.is_capture(push)
                    or push.promotion
                    or not safer.is_legal(push)
                ):
                    continue
                after = play(exposed, push)
                safe_after = play(safer, push)
                if hit not in after.attacks(q) or hit not in safe_after.attacks(q):
                    continue
                if chess.square_distance(safer.king(side), hit) <= 1:
                    continue
                for target in after.attacks(push.to_square) & after.pieces(
                    chess.PAWN, side
                ):
                    take = Move(target, push.to_square)
                    if (
                        abs(chess.square_file(target) - chess.square_file(king)) <= 1
                        and after.is_legal(take)
                        and safe_after.is_legal(take)
                    ):
                        yield push, take, q, hit


def move_orders(b: Board, first: Move, other: Move, reply: Move):
    """Verify a common reply and reversed move order, including side and move rights."""
    ends = []
    for a, c in ((first, other), (other, first)):
        child = play(b, a)
        if not child.is_legal(reply):
            return False
        middle = play(child, reply)
        if not middle.is_legal(c):
            return False
        ends.append(key(play(middle, c)))
    return ends[0] == ends[1]


def wing_break(b: Board, move: Move, other: Move):
    """Detect the pawn advance contested by the new wing pawn in either direction."""
    side = b.turn
    if b.piece_type_at(move.from_square) != chess.PAWN or b.is_capture(move):
        return
    if chess.square_file(move.to_square) not in (0, 7):
        return
    a, x = play(b, move), play(b, other)
    for push in a.legal_moves:
        if a.piece_type_at(push.from_square) != chess.PAWN or a.is_capture(push):
            continue
        if not x.is_legal(push) or push.to_square not in a.attacks(move.to_square):
            continue
        capture = Move(move.to_square, push.to_square)
        after = play(a, push)
        if not after.is_legal(capture):
            continue
        victims = after.attacks(push.to_square) & after.pieces(chess.BISHOP, side)
        yield push, capture, next(iter(victims), None)


def preparation(
    b: Board, first: Move, other: Move, push: Move, take: Move, victim: int
):
    """Find a common pawn support and rook move, then test whether the file opens."""
    a, x = play(b, first), play(b, other)
    file = chess.square_file(first.to_square)
    for prep in a.legal_moves:
        if (
            a.piece_type_at(prep.from_square) != chess.PAWN
            or a.is_capture(prep)
            or chess.square_file(prep.to_square) != file
            or not x.is_legal(prep)
        ):
            continue
        one, two = play(a, prep), play(x, prep)
        if push.to_square not in one.attacks(prep.to_square):
            continue
        for quiet in one.legal_moves:
            if (
                one.piece_type_at(quiet.from_square) != chess.ROOK
                or one.is_capture(quiet)
                or chess.square_file(quiet.to_square) not in (3, 4)
                or not two.is_legal(quiet)
                or one.gives_check(quiet)
                or two.gives_check(quiet)
            ):
                continue
            p, q = play(one, quiet), play(two, quiet)
            if not p.is_legal(push) or not q.is_legal(push):
                continue
            p, q = play(p, push), play(q, push)
            back = Move(prep.to_square, push.to_square)
            bishop_takes = Move(victim, push.to_square)
            if not p.is_legal(take) or not q.is_legal(bishop_takes):
                continue
            p, q = play(p, take), play(q, bishop_takes)
            if not p.is_legal(back) or not q.is_legal(back):
                continue
            final = play(p, back)
            for win in final.generate_legal_captures():
                if (
                    final.piece_type_at(win.from_square) == chess.ROOK
                    and final.piece_type_at(win.to_square) == chess.ROOK
                    and chess.square_file(win.from_square)
                    == file
                    == chess.square_file(win.to_square)
                ):
                    return prep, quiet, back, win


def material_support(file: Path, b: Board, move: Move, other: Move):
    """Use only the previously screened material contrast. Recount each supporting board."""
    raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != STUDY_SHA:
        raise ValueError("Unrecognized study snapshot")
    data = json.loads(raw)
    for name, case in data["cases"].items():
        if MATERIAL not in case["main"]["stable"] or not case["large"]:
            continue
        if case["moves"] != [b.san(move), b.san(other)]:
            continue
        # The study has one material finding. Bind the input to the original board, not the case ID.
        raw_facts = (file.parent / "analysis" / "facts.json").read_bytes()
        if (
            hashlib.sha256(raw_facts).hexdigest()
            != "5585f2fedbf4c415690d6c347197f3d3c3509acc170a2c0e7bc96e2a72e75bf8"
        ):
            raise ValueError("Unrecognized study positions")
        facts = json.loads(raw_facts)
        if b.fen() != facts[name]["fen"] or not b.turn:
            continue
        counts = []
        for root_move, path in zip((move, other), case["paths"], strict=True):
            selected = [r for r in path if r["admitted"]]
            samples = []
            for row in selected:
                game = pgn.read_game(
                    io.StringIO(
                        '[SetUp "1"]\n[FEN "' + b.fen() + '"]\n\n' + row["line"] + " *"
                    )
                )
                if game is None or game.errors:
                    raise ValueError("Invalid study line")
                steps = list(game.mainline_moves())
                if len(steps) != 10:
                    raise ValueError("Truncated study line")
                if steps[0] != root_move:
                    raise ValueError("Study move mismatch")
                pos = play(b, *steps[:8])
                samples.append(
                    {
                        "uci": [m.uci() for m in steps[:8]],
                        "plus": material(pos, b.turn) > 0,
                    }
                )
            counts.append(samples)
        if not (
            all(r["plus"] for r in counts[0]) and not any(r["plus"] for r in counts[1])
        ):
            raise ValueError("Material claim did not reproduce")
        return {"rule": MATERIAL, "samples": counts}
    return None
