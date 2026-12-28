import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from review import merge


class Review(unittest.TestCase):
    def test_both_lists(self):
        self.assertEqual(merge("abcdef", [(4, 6, "!")], [(1, 2, "BB")], []),
                         ("aBBcd!", [], []))

    def test_browser(self):
        self.assertEqual(merge("A😀B", [(3, 4, "Z")], [], [("face", 1, 3)]),
                         ("A😀Z", [("face", 1, 3)], []))

    def test_stale(self):
        self.assertEqual(merge("abc", [], [(0, 1, "")], [("x", 0, 2), ("y", 1, 3)]),
                         ("bc", [("y", 0, 2)], ["x"]))

    def test_conflict(self):
        with self.assertRaises(ValueError):
            merge("abcd", [(0, 3, "a")], [(1, 4, "b")], [])
