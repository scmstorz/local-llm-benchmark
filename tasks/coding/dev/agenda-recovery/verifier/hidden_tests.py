import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv.pop(1)).resolve() / "src"))
from copy import deepcopy
from datetime import datetime, timedelta
from agenda import expand

T = datetime(2026, 1, 1, 1)
M, W = timedelta(minutes=1), timedelta(weeks=1)
H = 60*M
BASE = [("a", T, 1, 60, 0)]


class CalendarAcceptance(unittest.TestCase):
    def test_clock_against_utc_scan(self):
        # Independent oracle enumerates UTC instants, including a non-hour shift.
        clock = (-90, [(T, -45), (T+5*H, -75), (T+12*H, 15)])
        lookup = {}
        for step in range(-400, 1050):
            utc = T + step*M
            minutes = -90
            for at, value in clock[1]:
                if utc >= at:
                    minutes = value
            lookup.setdefault(utc + minutes*M, []).append(utc)
        for fold in (0, 1):
            for j in range(-155, 790):
                slot = T+j*M
                times = lookup.get(slot, [])
                expected = []
                if times:
                    begin = times[-fold]
                    expected = [("x", slot, begin, begin+57*M)]
                rows = expand([("x", slot, 1, 57, fold)], [], clock, T-W, T+W)
                self.assertEqual(rows, expected, (fold, j))

    def test_overlap_excludes_edges(self):
        for lo, hi, count in [(-1, 0, 0), (60, 90, 0), (59, 60, 1), (10, 10, 0), (-1, 1, 1)]:
            self.assertEqual(len(expand(BASE, [], (0, []), T+lo*M, T+hi*M)), count)
        with self.assertRaises(ValueError):
            expand([], [], (0, []), T+M, T)

    def test_gap_counts_towards_limit(self):
        slot = T+30*M
        rows = expand([("a", slot-W, 3, 5, 0)], [], (0, [(T,60)]), T-2*W, T+3*W)
        self.assertEqual([x[1] for x in rows], [slot-W, slot+W])

    def test_rescue_and_into_gap(self):
        series = [("a", T, 2, 10, 0)]
        changes = [("a", T, 1, T+H, None), ("a", T+W, 2, T+M, None)]
        self.assertEqual(expand(series, changes, (0, [(T,60)]), T-W, T+2*W),
                         [("a", T, T, T+10*M)])

    def test_revisions_and_reinstatement(self):
        changes = [("a", T, 9, None, None), ("a", T, 9, T+W, 1), ("a", T, 7, T, 3)]
        self.assertEqual(expand(BASE, changes, (0, []), T+W, T+W+M), [("a", T, T+W, T+W+M)])
        self.assertEqual(expand(BASE, changes[::-1], (0, []), T, T+2*W), [])

    def test_moved_into_fold(self):
        for fold in (0, 1):
            rows = expand([("a", T+W, 1, 90, fold)], [("a", T+W, 0, T, None)],
                          (60, [(T, 0)]), T-H, T+H)
            expected = T-H+fold*H
            self.assertEqual(rows, [("a", T+W, expected, expected+90*M)])

    def test_negative_initial_crosses_day(self):
        self.assertEqual(expand(BASE, [], (-90, []), T+H, T+2*H),
                         [("a", T, T+90*M, T+150*M)])

    def test_ties_and_unchanged_inputs(self):
        series = [("z", T, 1, 60, 1), ("a", T, 2, 60, 0)]
        changes = [("a", T+W, 1, T, 30), ("a", T-M, 1, T, 8), ("other", T, 1, T, 7)]
        copy = deepcopy((series, changes))
        for _ in range(2):
            rows = expand(series, changes, (0, []), T, T+H)
            self.assertEqual(rows, [("a", T, T, T+H), ("a", T+W, T, T+30*M), ("z", T, T, T+H)])
            self.assertEqual((series, changes), copy)

    def test_elapsed_across_shift(self):
        self.assertEqual(expand([("a", T-M, 1, 90, 0)], [], (0, [(T,60)]), T, T+M),
                         [("a", T-M, T-M, T+89*M)])


if __name__ == "__main__":
    unittest.main()
