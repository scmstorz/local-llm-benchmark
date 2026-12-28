import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from datetime import datetime, timedelta
from agenda import expand

T = datetime(2026, 3, 29, 1)
W = timedelta(weeks=1)
H = timedelta(hours=1)


class Agenda(unittest.TestCase):
    def test_weekly(self):
        rows = expand([("a", T, 2, 60, 0)], [], (0, []), T, T+2*W)
        self.assertEqual(rows, [("a", T, T, T+H), ("a", T+W, T+W, T+W+H)])

    def test_offset_change(self):
        rows = expand([("s", T-W+3*H, 2, 60, 0)], [], (60, [(T, 120)]), T, T+W)
        self.assertEqual(rows, [("s", T+3*H, T+H, T+2*H)])

    def test_move(self):
        rows = expand([("s", T, 1, 60, 0)], [("s", T, 1, T+H, 30)], (0, []), T, T+W)
        self.assertEqual(rows, [("s", T, T+H, T+H+timedelta(minutes=30))])

    def test_cancel(self):
        self.assertEqual(expand([("a", T, 1, 60, 0)], [("a", T, 3, None, None)],
                                (0, []), T, T+W), [])
