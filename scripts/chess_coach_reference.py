"""Record the existing coach's offline rule-based answers in a separate directory."""

import argparse
import hashlib
import json
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

import chess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--coach", type=Path, required=True, help="Local trusted coach checkout"
    )
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    base = args.coach.resolve()
    commit = subprocess.check_output(
        ["git", "-C", base, "rev-parse", "HEAD"], text=True
    ).strip()
    if commit != "22b564037e6ab0e7945c6e3570cc7ccfb109aa3c":
        parser.error("Use the reference checkout specified in the study plan")
    subprocess.run(
        [
            "git",
            "-C",
            base,
            "diff",
            "--quiet",
            "HEAD",
            "--",
            "backend",
            "data/openings",
        ],
        check=True,
    )
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(base / "backend"))
    from chess_coach.engine import StockfishService
    from chess_coach.openings import OpeningBook
    from chess_coach.service import CoachService
    from chess_coach.storage import SQLiteStore
    from chess_coach.tutor import OllamaTutor

    class OfflineTutor(OllamaTutor):
        def status(self):
            return {"available": False, "model": None, "reason": "Offline reference"}

        def _request(self, *args, **kwargs):
            raise AssertionError("Ollama disabled")

    rows = json.loads(args.cases.read_text())
    boards = []
    for case in rows:
        board = chess.Board()
        for token in case["moves"].split():
            board.push_san(token)
        expected = [board.parse_san(case[x]) for x in ("focus", "alternative")]
        if CoachService._mentioned_legal_moves(board, case["question"])[:2] != expected:
            parser.error(f"Reference misinterpreted {case['id']}")
        boards.append(board)
    if args.check:
        print("Coach recognized both moves for", len(boards), "questions")
        return
    if not shutil.which("stockfish"):
        parser.error("Set PATH to include Stockfish")
    args.output.mkdir(parents=True, exist_ok=False)
    store = SQLiteStore(":memory:")
    engine = StockfishService(
        shutil.which("stockfish"), deep_time_seconds=5.0, multipv=4, cache=store
    )
    try:
        coach = CoachService(
            OpeningBook(base / "data" / "openings"),
            engine,
            OfflineTutor(""),
            store,
            rng=random.Random(0),
        )
        for i, (case, board) in enumerate(zip(rows, boards, strict=True)):
            sid = coach.create_session("white")["session_id"]
            session = coach.sessions[sid]
            session.board = board.copy()
            session.opening = coach.openings.identify(board)
            move = board.parse_san(case["focus"])
            start = time.monotonic()
            msg = coach.answer_question(sid, case["question"], move.uci(), deep=True)[
                "message"
            ]
            seconds = round(time.monotonic() - start, 3)
            if (
                msg["move_uci"] != move.uci()
                or msg["model"]
                or msg["references"]
                or not msg["engine"]["available"]
            ):
                raise ValueError(f"Unusable reference for {case['id']}")
            record = {
                k: msg[k]
                for k in (
                    "question",
                    "move",
                    "summary",
                    "details",
                    "explanation_sections",
                    "source",
                    "engine",
                    "analysis_mode",
                )
            }
            record.update(
                id=case["id"],
                fen=board.fen(),
                commit=commit,
                seconds=seconds,
                inputs=hashlib.sha256(args.cases.read_bytes()).hexdigest(),
            )
            (args.output / f"{i:02}.json").write_text(
                json.dumps(record, ensure_ascii=False, indent=2) + "\n"
            )
            print(case["id"], seconds, msg["source"], msg["summary"], flush=True)
    finally:
        engine.close()
        store.close()


if __name__ == "__main__":
    main()
