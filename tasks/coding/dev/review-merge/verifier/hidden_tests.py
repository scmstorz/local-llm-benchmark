import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv.pop(1)).resolve() / "src"))
from review import merge


class ReviewAcceptance(unittest.TestCase):
    def test_edit_union_stable_at_seam(self):
        left = [(1, 2, "Y"), (1, 1, "z"), (0, 1, "X"), (1, 1, "a")]
        right = [(1, 1, "a"), (1, 1, "b"), (1, 2, "Y")]
        self.assertEqual(merge("ab", left, right, [("m", 1, 1)]),
                         ("XzabY", [("m", 4, 4)], []))

    def test_duplicate_within_side(self):
        self.assertEqual(merge("", [(0, 0, "q")]*2, [(0, 0, "q")], []), ("q", [], []))

    def test_both_edges(self):
        self.assertEqual(merge("abc", [(1, 1, "x"), (2, 2, "z")], [], [("h", 1, 2), ("c", 2, 2)]),
                         ("axbzc", [("h", 2, 3), ("c", 4, 4)], []))

    def test_cursors_and_identity_edit(self):
        marks = [("z", 1, 2), ("inside", 2, 2), ("a", 0, 4), ("r", 3, 3), ("l", 1, 1)]
        self.assertEqual(merge("abcd", [(1, 3, "bc")], [], marks),
                         ("abcd", [("r", 3, 3), ("l", 1, 1)], ["z", "inside", "a"]))

    def test_every_insertion_boundary(self):
        # Independent oracle: count UTF-16 units on the two sides of one inserted label.
        for point in (0, 1, 3, 4):
            for first in (0, 1, 3):
                for last in (1, 3, 4):
                    if last <= first:
                        continue
                    actual = merge("a😀b", [], [(point, point, "💡")], [("h", first, last)])
                    expected = ("h", first + 2*(point <= first), last + 2*(point < last))
                    self.assertEqual(actual[1], [expected])

    def test_combining_and_surrogates(self):
        self.assertEqual(merge("e\u0301😀", [(0, 1, "😺")], [], [("accent", 1, 2)]),
                         ("😺\u0301😀", [("accent", 2, 3)], []))

    def test_bad_positions(self):
        for a, b in [(1, 1), (-1, 0), (3, 2), (0, 4), (True, 2), (0.0, 2)]:
            with self.assertRaises(ValueError):
                merge("😀a", [], [(a, b, "")], [])
            with self.assertRaises(ValueError):
                merge("😀a", [], [], [("id", a, b)])

    def test_interior_and_same_origin(self):
        for edit in [(1, 1, "x"), (0, 2, "y"), (0, 1, "x")]:
            with self.assertRaises(ValueError):
                merge("ab", [(0, 2, "x")], [edit], [])
        self.assertEqual(merge("ab", [(0, 2, "x")], [(1, 1, "")], [])[0], "x")

    def test_unordered_and_immutable(self):
        edits = [(4, 5, "ZZ"), (1, 2, "")]
        marks = [("b", 4, 5), ("a", 2, 4)]
        before = (edits.copy(), marks.copy())
        self.assertEqual(merge("abcde", edits, [], marks), ("acdZZ", [("a", 1, 3)], ["b"]))
        self.assertEqual((edits, marks), before)


if __name__ == "__main__":
    unittest.main()
