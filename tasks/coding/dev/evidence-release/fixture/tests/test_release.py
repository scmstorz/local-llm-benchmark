import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dossier import preview, publish


class Release(unittest.TestCase):
    def test_preview(self):
        self.assertEqual(preview([("a", 9, "private", "old", []),
                                  ("a", 1, "public", "new", [])]), ["old", "new"])

    def test_withdrawal(self):
        notes = [("a", 1, "public", "one", []), ("a", 2, "withdrawn", "gone", [])]
        self.assertEqual(publish(notes, {}, ["a"], 2), {"roots": [], "items": []})

    def test_alias(self):
        notes = [("a", 1, "public", "fact", [])]
        self.assertEqual(publish(notes, {"b": "a"}, ["b"], 1)["items"], [(1, "a", "fact", [])])

    def test_proof(self):
        notes = [("R", 1, "public", "claim", [["B","A"], ["B"]]),
                 ("B", 1, "public", "2", []), ("A", 1, "public", "1", [])]
        self.assertEqual(publish(notes, {}, ["R","B"], 1),
                         {"roots": [1,3], "items": [(1, "R", "claim", [2,3]),
                         (2, "A", "1", []), (3, "B", "2", [])]})
