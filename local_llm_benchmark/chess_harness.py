"""An offline, rule-based prototype for explaining a contrast between two chess moves."""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

import chess
import chess.engine

from .chess_evidence import (
    Evidence,
    Move,
    discovered_line,
    lever,
    material,
    material_support,
    move_orders,
    play,
    position,
    preparation,
    sq,
    wing_break,
)

THRESHOLD = 75


def difference(left, right):
    if left["cp"] is None or right["cp"] is None:
        return None
    return left["cp"] - right["cp"]


def after(b, m):
    return play(b, m)


def first(result):
    return Move.from_uci(result["pv"][0])


def queen_line(e: Evidence, m: Move, u: Move, gap: int):
    b = e.b
    info = discovered_line(b, m)
    if (
        not info
        or b.piece_type_at(m.from_square) != chess.KNIGHT
        or not b.is_capture(m)
    ):
        return
    src, q = info["ray"]
    if b.piece_type_at(src) != chess.BISHOP:
        return
    reply, back = info["reply"], info["back"]
    c = after(b, m)
    a = b.san(m)
    san = c.san(reply)
    if not back and gap <= -THRESHOLD:
        best = e.analyse((m,))
        if first(best) != reply:
            return
        e.line("Jetzt ist der Weg zur Dame frei", [m], [(src, q)])
        e.line("Der Läufer nimmt die Dame", [m, reply])
        other = after(b, u)
        if other.is_legal(reply) or other.piece_at(q) != b.piece_at(q):
            return
        e.line("Die Alternative", [u])
        return (
            "queen_loss",
            f"Spiel lieber {b.san(u)}. Nach {a} kann der Läufer von {sq(src)} mit {san} deine Dame auf {sq(q)} schlagen.",
            f"Dein Springer auf {sq(m.from_square)} versperrt ihm den Weg. Mit dem Schlag auf {sq(m.to_square)} räumst du die Diagonale.",
            f"Kann der Läufer auch gleich nach {b.san(u)} die Dame schlagen?",
            f"Nein. Der Weg ist nach {b.san(u)} versperrt."
            if other.piece_at(m.from_square) == b.piece_at(m.from_square)
            else "Nein. Dieser Schlag ist dann nicht legal.",
        )
    if not back or gap < THRESHOLD:
        return
    block = reply.to_square
    end = play(c, reply, back)
    if (
        b.piece_type_at(block) != chess.BISHOP
        or b.piece_type_at(m.to_square) != chess.KNIGHT
        or material(end, b.turn) - material(b, b.turn) != 3
        or end.piece_type_at(q) != chess.QUEEN
    ):
        return
    if (
        e.searches[0]["cp"] < THRESHOLD
        or (e.analyse((m, reply, back))["cp"] or 0) < THRESHOLD
    ):
        return
    e.line("Der eigene Läufer steht dazwischen", [m], [(src, block)])
    e.line("Eine mögliche Antwort", [m, reply], [(m.to_square, block)])
    e.line(
        "Weiß hat einen Springer gewonnen"
        if b.turn
        else "Schwarz hat einen Springer gewonnen",
        [m, reply, back],
    )
    e.line("Die Alternative", [u])
    follow = first(e.analyse((u,)))
    aside = ""
    if follow.from_square == m.to_square and follow.to_square == block:
        e.line("Der Springer kann selbst nehmen", [u, follow])
        aside = f" Nach {b.san(u)} könnte der gegnerische Springer selbst mit {after(b, u).san(follow)} zuschlagen."
    return (
        "queen_shield",
        f"Spiel {a}. Dein Läufer auf {sq(block)} steht zwischen dem gegnerischen Läufer auf {sq(src)} und deiner Dame auf {sq(q)}.",
        f"Auf {san} schlägt dein Springer mit {after(c, reply).san(back)} zurück. Damit sind die Läufer getauscht und du hast einen Springer gewonnen.{aside}",
        "Welche Figur schützt hier die Dame, wenn der Springer wegzieht?",
        f"Der Läufer auf {sq(block)} unterbricht die Diagonale.",
    )


def castles(e: Evidence, m: Move, u: Move, gap: int):
    b = e.b
    if not (b.is_castling(m) and b.is_castling(u)) or abs(gap) < THRESHOLD:
        return
    good, bad = (m, u) if gap > 0 else (u, m)
    good_b, bad_b = after(b, good), after(b, bad)
    best = e.analyse((bad,))
    for push, take, q, hit in lever(b, good, bad):
        if first(best) != push:
            continue
        better = e.analyse((good, push, take))
        worse = e.analyse((bad, push, take))
        if (difference(better, worse) or 0) < THRESHOLD:
            continue
        target = take.from_square
        ks, kw = sq(good_b.king(b.turn)), sq(bad_b.king(b.turn))
        e.line(
            "Der König steht neben dem Angriffsziel",
            [bad, push],
            [(q, hit), (push.to_square, target)],
        )
        e.line(
            "Derselbe Hebel am anderen Brett",
            [good, push],
            [(q, hit), (push.to_square, target)],
        )
        for move in [bad, good]:
            e.line("Nach dem Abtausch mit " + b.san(move), [move, push, take])
        return (
            "king_wing",
            f"Mit {b.san(good)} steht dein König auf {ks}, abseits des Angriffs. Nach {b.san(bad)} steht er auf {kw}, direkt neben {sq(hit)}.",
            f"Die gegnerische Dame auf {sq(q)} zielt schon auf {sq(hit)}. Mit {bad_b.san(push)} kann dein Gegner den Bauern auf {sq(target)} angreifen und dort Linien öffnen.",
            "Was ändert die andere Rochade am Angriff der Dame?",
            f"Die Dame erreicht in beiden Fällen {sq(hit)}. Nur auf {kw} steht dein König direkt daneben.",
        )


def route(b, m, u, push):
    # A geometric route, never presented as a forced sequence of moves.
    child = after(b, m)
    for n in b.pieces(chess.KNIGHT, b.turn):
        if chess.square_file(n) not in (1, 6) or u.from_square != n:
            continue
        for jump in sorted(
            b.generate_legal_moves(from_mask=chess.BB_SQUARES[n]),
            key=lambda v: v.to_square,
        ):
            if (
                chess.square_file(jump.to_square) != chess.square_file(m.to_square)
                or child.piece_at(jump.to_square)
                or jump.to_square == u.to_square
            ):
                continue
            targets = (
                chess.BB_KNIGHT_ATTACKS[jump.to_square]
                & chess.BB_KNIGHT_ATTACKS[u.to_square]
                & chess.BB_PAWN_ATTACKS[not b.turn][push.to_square]
                & ~child.occupied
            )
            for dst in chess.scan_forward(targets):
                if dst != n:
                    return jump, dst


def pawn_plan(e: Evidence, m: Move, u: Move, gap: int):
    if abs(gap) >= THRESHOLD:
        return
    b = e.b
    a, x = after(b, m), after(b, u)
    for push, take, victim in wing_break(b, m, u):
        flank = sq(push.to_square)
        base = f"Mit {b.san(m)} gewinnst du Raum und kontrollierst {flank}."
        e.line("Neues Angriffsfeld des Bauern", [m], [(m.to_square, push.to_square)])
        if victim is None:
            plan = route(b, m, u, push)
            if plan is None:
                continue
            jump, dst = plan
            e.line(
                "Möglicher Springerweg, kein erzwungener Ablauf",
                [m],
                [(jump.from_square, jump.to_square), (jump.to_square, dst)],
            )
            e.line("Die zweite Route", [u], [(u.to_square, dst)])
            e.line(
                "Der Vorstoß bleibt legal",
                [m, push],
                [(push.to_square, dst), (take.from_square, push.to_square)],
            )
            return (
                "knight_route",
                base,
                f"Dein Springer auf {sq(jump.from_square)} könnte über {sq(jump.to_square)} oder {sq(u.to_square)} nach {sq(dst)} gelangen. Ein gegnerischer Bauer auf {flank} würde ihn dort angreifen. Mit dem Bauern auf {sq(m.to_square)} kannst du auf diesen Vorstoß mit {after(a, push).san(take)} antworten.",
                f"Brauchst du {b.san(m)}, um {b.san(jump)} spielen zu dürfen?",
                f"Nein. {b.san(jump)} ist schon vorher legal. Der Unterschied liegt auf {flank}.",
            )
        prep = preparation(b, m, u, push, take, victim)
        if not prep:
            continue
        support, wait, back, win = prep
        p = a.san(support)
        if (
            b.piece_type_at(u.from_square) == chess.PAWN
            and chess.square_file(u.to_square) in (2, 5)
            and move_orders(b, m, u, support)
        ):
            paths = [[m, support, u], [u, support, m]]
            paths_score = [e.analyse(path) for path in paths]
            # Require a reasonable position after both orders, not just legality.
            if any(z["cp"] is None or z["cp"] < -THRESHOLD for z in paths_score):
                continue
            for line in paths:
                e.line("Gleiche Stellung nach " + b.san(line[0]), line)
            e.line(
                "Angriff auf den Läufer",
                [m, push],
                [(push.to_square, victim), (m.to_square, push.to_square)],
            )
            return (
                "transposition",
                base,
                f"Greift der Gegner mit {a.san(push)} deinen Läufer auf {sq(victim)} an, kannst du mit {after(a, push).san(take)} antworten. Du hältst dir zugleich {b.san(u)} offen. Nach {p} kannst du die beiden Züge sogar vertauschen.",
                f"Was unterscheidet die Stellungen nach {b.variation_san(paths[0])} und {b.variation_san(paths[1])}?",
                "Beide Wege führen hier zur gleichen Stellung. Auf andere Antworten kann die Reihenfolge wichtig sein.",
            )
        now = after(x, push)
        bishop_takes = Move(victim, push.to_square)
        if not now.is_legal(bishop_takes):
            continue
        left = [m, support, wait, push]
        right = [u, support, wait, push]
        left_b, right_b = play(b, *left), play(b, *right)
        left_eval = e.analyse(left)
        right_eval = e.analyse(right)
        bishop_eval = e.analyse([*right, bishop_takes])
        if (
            first(left_eval) != take
            or first(bishop_eval) != back
            or (difference(left_eval, right_eval) or 0) < THRESHOLD
            or (difference(right_eval, bishop_eval) or 0) < THRESHOLD
        ):
            continue
        retreat = first(right_eval)
        if retreat.from_square != victim or right_b.is_capture(retreat):
            continue
        counter = e.analyse([*left, take])
        other_reply = first(counter)
        if other_reply == back:
            continue
        open_line = [*left, take, back]
        recapture = e.analyse(open_line)
        if first(recapture) != win or (difference(recapture, counter) or 0) < THRESHOLD:
            continue
        e.line(
            "Ohne Vorbereitung kann der Läufer selbst nehmen", [u, push, bishop_takes]
        )
        e.line(
            "Der Vorstoß ist jetzt gedeckt",
            right,
            [(support.to_square, push.to_square), (push.to_square, victim)],
        )
        e.line("Warum der Läufer besser ausweicht", [*right, bishop_takes, back])
        e.line("Mit dem Bauern schlagen", [*left, take])
        e.line(
            "Falls der Gegner zurücknimmt",
            open_line,
            [(win.from_square, win.to_square)],
        )
        e.line("Der Turm kann durchschlagen", [*open_line, win])
        follow = [Move.from_uci(x) for x in recapture["pv"][:3]]
        if len(follow) > 1:
            e.line("Was nach dem Turmschlag folgen kann", [*open_line, *follow])
        e.line("Stärkere Abweichung", [*left, take, other_reply])
        return (
            "open_file",
            f"Dein Gegner kann den Läufer auf {sq(victim)} mit {a.san(push)} angreifen und diesen Vorstoß mit {p} vorbereiten. Mit {b.san(m)} hast du dann einen eigenen Bauern zum Schlagen.",
            f"Nach {b.variation_san(right)} weicht der Läufer besser mit {right_b.san(retreat)} aus. Mit {b.san(m)} statt {b.san(u)} kann dein Bauer auf {flank} schlagen. Nimmt der andere Bauer zurück, ist die ganze {sq(win.from_square)[0]}-Linie frei. Dein Turm kann von {sq(win.from_square)} den Turm auf {sq(win.to_square)} schlagen.",
            "Gewinnst du damit zwangsläufig einen Turm?",
            f"Nein. Nach {b.variation_san([*left, take])} zieht der Gegner besser {after(left_b, take).san(other_reply)}. Schon die Vorbereitung mit {p} ist nur ein Beispiel.",
        )


def explain(engine, case, study=None):
    b, m, u = position(case)
    start = time.monotonic()
    e = Evidence(engine, b)
    roots = [e.analyse(force=v, nodes=900_000) for v in (m, u)]
    gap = difference(*roots)
    result = None
    if gap is not None:
        for detector in (queen_line, castles, pawn_plan):
            result = detector(e, m, u, gap)
            if result:
                break
            e.lines.clear()
    if not result:
        for move, root in zip((m, u), roots, strict=True):
            e.line(
                "Beispiel nach " + b.san(move),
                [Move.from_uci(x) for x in root["pv"][:4]],
            )
        result = (
            "open",
            f"Beide Züge sind legal. Für den Unterschied zwischen {b.san(m)} und {b.san(u)} habe ich noch keine geprüfte Erklärung.",
            "Die Varianten zeigen mögliche Antworten. Eine Bewertung allein erklärt den Grund nicht.",
            None,
            None,
        )
    kind, summary, detail, question, answer = result
    if kind != "open" and abs(gap) < THRESHOLD:
        detail += f" {b.san(m)} und {b.san(u)} sind laut Stockfish ähnlich gut."
    facts = {"summary": summary, "detail": detail, "quiz": question, "solution": answer}
    elapsed = time.monotonic() - start
    enriched = facts.copy()
    motif = None
    if study is not None and kind == "queen_shield":
        motif = material_support(study, b, m, u)
        if motif:
            yes, no = motif["samples"]
            enriched["detail"] += (
                f" Nach vier Zügen pro Seite hatte Weiß in allen {len(yes)} geprüften Folgen mit {b.san(m)} mehr Material."
                f" Mit {b.san(u)} war das in keiner der {len(no)} Vergleichsfolgen so."
            )
    return {
        "case": case,
        "fen": b.fen(),
        "kind": kind,
        "focus": b.san(m),
        "alternative": b.san(u),
        "facts": facts,
        "enriched": enriched,
        "motif": motif,
        "lines": e.lines,
        "searches": e.searches,
        "gap_cp": gap,
        "seconds": round(elapsed, 4),
        "extra_seconds": round(time.monotonic() - start - elapsed, 5),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--cases", type=Path)
    source.add_argument("--fen")
    parser.add_argument("--focus")
    parser.add_argument("--alternative")
    parser.add_argument(
        "--study", type=Path, help="Frozen comparison.json from the motif pilot"
    )
    parser.add_argument("--stockfish", default=shutil.which("stockfish"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.fen:
        if not (args.focus and args.alternative):
            parser.error("Provide --focus and --alternative with --fen")
        rows = [
            {
                "id": "custom",
                "fen": args.fen,
                "focus": args.focus,
                "alternative": args.alternative,
                "question": f"Was unterscheidet {args.focus} von {args.alternative}?",
            }
        ]
    else:
        rows = json.loads(args.cases.read_text())
    if not args.stockfish or not rows:
        parser.error("Need Stockfish and at least one question")
    for row in rows:
        position(row)
    if args.output.exists():
        parser.error("Output directory already exists")
    with chess.engine.SimpleEngine.popen_uci(args.stockfish) as engine:
        engine.configure({"Threads": 1, "Hash": 64})
        args.output.mkdir(parents=True)
        for i, row in enumerate(rows):
            record = explain(engine, row, args.study)
            record.update(engine=engine.id["name"], chess=chess.__version__)
            (args.output / f"{i:02}.json").write_text(
                json.dumps(record, ensure_ascii=False, indent=2) + "\n"
            )
            print(
                row["id"],
                record["kind"],
                record["seconds"],
                record["enriched"]["summary"],
                flush=True,
            )


if __name__ == "__main__":
    main()
