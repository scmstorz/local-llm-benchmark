"""Compile the hand-authored lesson sequence against an existing six-case run."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

import chess
import chess.svg

from .chess_evidence import Move, play, position

MATERIAL = Path("tasks/chess/v0.1")
PIECES = ("", "Bauer", "Springer", "Läufer", "Turm", "Dame", "König")


def frames(record):
    """Keep only legal positions on recorded demonstration lines, including prefixes."""
    start, focus, other = position(record["case"])
    if start.fen() != record["fen"] or not start.turn:
        raise ValueError(
            "These lessons require the original positions with White to move"
        )
    boards = {"": start}
    for line in record["lines"]:
        b = start
        path = []
        moves = [Move.from_uci(token) for token in line["moves"]]
        if not moves or moves[0] not in (focus, other):
            raise ValueError("Line is not about the requested move pair")
        for move in moves:
            path.append(b.san(move))
            b = play(b, move)
            boards[" ".join(path)] = b
        if b.fen() != line["fen"] or start.variation_san(moves) != line["san"]:
            raise ValueError("Inconsistent demonstration line")
    return boards


def picture(board, arrows, last):
    svg = chess.svg.board(
        board,
        size=656,
        coordinates=False,
        lastmove=board.peek() if last else None,
        arrows=[
            chess.svg.Arrow(
                chess.parse_square(a[:2]), chess.parse_square(a[2:]), color="#aa361ade"
            )
            for a in arrows
        ],
        colors={
            "square light": "#f5ebd7",
            "square dark": "#91ac98",
            "square light lastmove": "#f5dc8c",
            "square dark lastmove": "#dfbb61",
        },
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def describe(board):
    return {
        chess.square_name(s): ("Weiß" if p.color else "Schwarz")
        + ", "
        + PIECES[p.piece_type]
        for s, p in board.piece_map().items()
    }


def compile_lessons(records, cases, topics):
    """Keep tutoring prompts separate from measured outputs and from engine inputs."""
    by_id = {row["case"]["id"]: row for row in records}
    expected = {case["id"]: case for case in cases}
    if (
        len(by_id) != len(records)
        or len(topics) != len(expected)
        or set(by_id) != set(expected)
        or {t["id"] for t in topics} != set(expected)
    ):
        raise ValueError("The lessons require exactly one result per study case")
    compiled = []
    for lesson in topics:
        ident = lesson["id"]
        record = by_id[ident]
        if record["case"] != expected[ident]:
            raise ValueError(f"Different question or position for {ident}")
        boards = frames(record)
        steps = []
        for item in lesson["steps"]:
            path = item["path"]
            show = item.get("show", path)
            if (
                path not in boards
                or show not in boards
                or (path and show != path and not show.startswith(path + " "))
            ):
                raise ValueError(f"Unverified path in {ident}: {path} -> {show}")
            start, end = boards[path], boards[show]
            mark, target = (chess.parse_square(item[k]) for k in ("mark", "target"))
            if not start.piece_at(mark) or mark == target:
                raise ValueError("Focus must show a piece without revealing the answer")
            for square in item.get("wrong", {}):
                if chess.parse_square(square) == target:
                    raise ValueError("Correct answer erroneously marked wrong")
            # A selected square either identifies an occupied square or a legal destination.
            if not start.piece_at(target):
                # The route question asks where the opposing b-pawn could advance.
                probe = start.copy(stack=False)
                probe.turn = start.color_at(mark)
                if not probe.is_valid() or not probe.is_legal(Move(mark, target)):
                    raise ValueError(f"Unreachable answer in {ident}: {item['target']}")
            moves = end.move_stack[len(boards[""].move_stack) :]
            count = len(path.split())
            if (
                show != path
                and not start.piece_at(target)
                and moves[count].to_square != target
            ):
                raise ValueError("Move and destination disagree")
            steps.append(
                {
                    **item,
                    "before": picture(start, [], bool(path)),
                    "after": picture(end, item.get("arrows", []), bool(show)),
                    "pieces": describe(start),
                    "result": describe(end),
                    "startLine": boards[""].variation_san(moves[:count]),
                    "endLine": boards[""].variation_san(moves),
                }
            )
        compiled.append({"id": ident, "title": lesson["title"], "steps": steps})
    return compiled


def build(run: Path, material: Path = MATERIAL):
    records = [json.loads(p.read_text()) for p in sorted(run.glob("[0-9]*.json"))]
    cases = json.loads((material / "cases.json").read_text())
    topics = json.loads((material / "lessons.json").read_text())
    data = compile_lessons(records, cases, topics)
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    html = (material / "lesson.html").read_text()
    script = html.split("<script>", 1)[1].split("</script>", 1)[0]
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    return html.replace("SCRIPT_HASH", digest).replace("LESSON_DATA", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--material", type=Path, default=MATERIAL)
    args = parser.parse_args()
    html = build(args.run, args.material)
    output = args.run / "Lektion.html"
    output.write_text(html)
    print(output)


if __name__ == "__main__":
    main()
