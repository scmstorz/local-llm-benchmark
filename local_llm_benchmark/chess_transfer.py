"""Compile an offline, two-candidate chess lesson using a frozen study, not live inference."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

import chess
import chess.svg

from .chess_evidence import play, position
from .chess_harness import THRESHOLD
from .chess_lesson import PIECES

TEMPLATE = Path("tasks/chess/v0.2/training.html")
GERMAN = str.maketrans("QBRN", "DLTS")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def notation(board, move):
    return board.san(move).translate(GERMAN)


def frame(board, last=None):
    return {
        "pieces": {
            chess.square_name(s): p.symbol() for s, p in board.piece_map().items()
        },
        "last": last.uci() if last else "",
        "white": board.turn,
        "number": board.fullmove_number,
    }


def choices(b):
    return {m.uci(): notation(b, m) for m in b.legal_moves}


def check_record(board, record):
    """Distinguish a search starting at a position from evidence for reaching it."""
    prefix = [chess.Move.from_uci(x) for x in record["prefix"]]
    pos = play(board, *prefix)
    pv = [chess.Move.from_uci(x) for x in record["pv"]]
    play(pos, *pv)
    if (
        pos.fen() != record["fen"]
        or not pv
        or (record["forced"] and pv[0].uci() != record["forced"])
        or pos.variation_san(pv) != record["san"]
    ):
        raise ValueError("Invalid search replay")
    return prefix, pv


def signals(sets):
    gaps = [None if None in values else values[0] - values[1] for values in sets]
    if None in gaps:
        return "mate"
    if all(abs(n) < THRESHOLD for n in gaps):
        return "near"
    if all(n >= THRESHOLD for n in gaps):
        return "first"
    if all(n <= -THRESHOLD for n in gaps):
        return "second"
    return "uncertain"


def branch(board, move, lesson, evidence):
    child = play(board, move)
    if lesson["move"] != board.san(move):
        raise ValueError("Lesson and candidate disagree")
    frames = []
    path = [move]
    b = child
    for san, text, *arrows in lesson["line"]:
        reply = b.parse_san(san)
        if b.san(reply) != san:
            raise ValueError("Need unambiguous SAN")
        label = notation(b, reply)
        path.append(reply)
        b = play(b, reply)
        if tuple(path) not in evidence:
            raise ValueError("Missing evidence: " + board.variation_san(path))
        for arrow in arrows:
            if len(arrow) != 4 or b.piece_at(chess.parse_square(arrow[:2])) is None:
                raise ValueError("No piece at start of arrow: " + arrow)
            if chess.parse_square(arrow[2:]) not in b.attacks(
                chess.parse_square(arrow[:2])
            ):
                raise ValueError(
                    "Arrow does not show a real attack or defence: " + arrow
                )
        frames.append(dict(frame(b, reply), label=label, text=text, arrows=arrows))
    if not frames or not lesson["hint"].strip():
        raise ValueError("Missing reply or hint")
    offset = lesson.get("after", 0)
    if not 0 <= offset < len(frames):
        raise ValueError("No move to find")
    target = path[1 + offset]
    candidate = frame(child, move)
    child = play(child, *path[1 : 1 + offset])
    figure = PIECES[child.piece_type_at(target.from_square)]
    notes = {}
    for san, note in lesson.get("notes", {}).items():
        alt = child.parse_san(san)
        if not child.is_legal(alt) or child.san(alt) != san or alt == target:
            raise ValueError("Invalid alternative feedback")
        notes[alt.uci()] = note
    return {
        "move": move.uci(),
        "name": notation(board, move),
        "prompt": lesson["ask"],
        "notes": notes,
        "hint": lesson["hint"],
        "pieceHint": f"{figure} auf {chess.square_name(target.from_square)}",
        "candidate": candidate,
        "start": frame(child, path[offset]),
        "legal": choices(child),
        "response": target.uci(),
        "frames": frames,
        "offset": offset,
    }


def compile_case(row, controls, extra, text):
    case = row["case"]
    b, a, u = position(case)
    if b.fen() != row["fen"] or case["id"] != text["id"]:
        raise ValueError("Misaligned cases")
    roots = row["searches"][:2]
    if len(controls) != 4 or len(roots) != 2:
        raise ValueError("Incomplete comparison")
    checks = controls[1::-1]
    for i, m in enumerate((a, u)):
        for r, n in [(roots[i], 900000), (checks[i], 2700000)]:
            if r["prefix"] or r["forced"] != m.uci() or r["budget"] != n:
                raise ValueError("Wrong root or budget")
        reply = controls[i + 2]
        if reply["prefix"] != [m.uci()] or reply["forced"] or reply["budget"] != 900000:
            raise ValueError("Wrong reply search")
    evidence = set()
    examined = set()
    for r in row["searches"] + controls + extra:
        pre, pv = check_record(b, r)
        examined.add(tuple(pre))
        for n in range(1, len(pv) + 1):
            evidence.add(tuple(pre + pv[:n]))
    # A coach can test a tempting refuted move by analysing the position after it.
    branches = [
        branch(b, m, t, evidence | examined)
        for m, t in zip((a, u), text["branches"], strict=True)
    ]
    scores = [[r["cp"] for r in seq] for seq in [roots, checks]]
    status = signals(scores)
    if text["signal"] != status:
        raise ValueError("Coach must account for the actual score comparison")
    lesson = {
        "id": case["id"],
        "phase": case["phase"],
        "title": text["title"],
        "intro": text["intro"],
        "takeaway": text["takeaway"],
        "status": status,
        "board": frame(b),
        "legal": choices(b),
        "branches": branches,
    }
    return lesson, {
        "id": case["id"],
        "kind": row["kind"],
        "cp": scores,
        "signal": status,
        "extra": len(extra),
        "reply_in_pv": [
            (m, chess.Move.from_uci(br["frames"][0]["last"])) in evidence
            for m, br in zip((a, u), branches)
        ],
        "task_in_pv": [
            tuple(
                [m]
                + [
                    chess.Move.from_uci(f["last"])
                    for f in br["frames"][: br["offset"] + 1]
                ]
            )
            in evidence
            for m, br in zip((a, u), branches)
        ],
        "frames": sum(len(t["frames"]) for t in branches),
    }


def display_lesson(original, revision):
    """Keep the tested moves and exercise positions fixed across editorial changes."""

    def paths(lesson):
        return [
            (b["move"], b.get("after", 0), [row[0] for row in b["line"]])
            for b in lesson["branches"]
        ]

    if paths(original) != paths(revision):
        raise ValueError("A display revision cannot change the moves or exercise")
    return revision


def compile_study(root):
    cases = load(root / "cases.json")
    rows = [load(p) for p in sorted((root / "baseline").glob("*.json"))]
    lessons = load(root / "coaching.json")
    display = root / "coaching-display.json"
    revisions = load(display) if display.exists() else {}
    if revisions.keys() - {c["id"] for c in cases}:
        raise ValueError("Unknown lesson in display revision")
    if (
        not cases
        or len({c["id"] for c in cases}) != len(cases)
        or [r["case"] for r in rows] != cases
    ):
        raise ValueError("Missing, duplicated or changed case")
    compiled = []
    metrics = []
    for row, text in zip(rows, lessons, strict=True):
        k = row["case"]["id"]
        if not k.isascii() or not k.isdigit():
            raise ValueError("Need numeric case IDs")
        unit, m = compile_case(
            row,
            load(root / "control" / (k + ".json")),
            [load(p) for p in sorted((root / "extra").glob(k + "_*.json"))],
            display_lesson(text, revisions[k]) if k in revisions else text,
        )
        compiled.append(unit)
        metrics.append(m)
    return compiled, metrics


def build(lessons, template=TEMPLATE):
    source = template.read_text(encoding="utf-8")
    icons = {}
    for c in "KQRBNPkqrbnp":
        p = chess.Piece.from_symbol(c)
        svg = chess.svg.piece(p, size=120)
        icons[c] = {
            "src": "data:image/svg+xml;base64,"
            + base64.b64encode(svg.encode()).decode(),
            "name": ("Weiß" if p.color else "Schwarz") + ", " + PIECES[p.piece_type],
        }
    script = source.split("<script>", 1)[1].split("</script>", 1)[0]
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    data = json.dumps({"lessons": lessons, "icons": icons}, ensure_ascii=False).replace(
        "<", "\\u003c"
    )
    return source.replace("SCRIPT_HASH", digest).replace("COURSE_DATA", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    root = parser.parse_args().study
    lessons, metrics = compile_study(root)
    page = build(lessons)
    (root / "Partietraining.html").write_text(page, encoding="utf-8")
    (root / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )
    print(root / "Partietraining.html")


if __name__ == "__main__":
    main()
