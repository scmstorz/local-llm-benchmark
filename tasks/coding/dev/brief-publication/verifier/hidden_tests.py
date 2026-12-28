"""Exercise both editions, the two public encodings and CLI failure atomicity."""
import copy
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0, str(ROOT / "src"))

from brief import render
from brief.cli import main


def note(text, *refs, **extra):
    return {"text": text, "cites": list(refs), **extra}


def book(*notes):
    return {"notes": list(notes), "sources": {
        "A": {"title": "Gäste", "owner": "PII"},
        "a": {"title": "Gäste"}, "b": {"title": "海"},
        "a1": {"alias": "a2"}, "a2": {"alias": "A"},
        "b1": {"alias": "b"}, "c": {"alias": "d"}, "d": {"alias": "c"},
        "locked": {"alias": "c", "private": True},
        "skip": {"alias": "locked"}, "pay": {"alias": "p"},
        "p": {"title": "secret", "private": True},
        "hidden": {"alias": "b", "private": True},
    }}


class PublicationTests(unittest.TestCase):
    def assert_export(self, data, items, titles, md):
        before = copy.deepcopy(data)
        for _ in range(2):
            self.assertEqual(render(data, edition="public", format="md"), md)
            raw = render(data, edition="public", format="json")
            self.assertTrue(raw.endswith("\n") and not raw.endswith("\n\n"))
            obj = json.loads(raw)
            self.assertEqual(obj, {"items": [{"text": t, "refs": r} for t, r in items],
                                   "sources": [{"n": i, "title": s}
                                               for i, s in enumerate(titles, 1)]})
            self.assertTrue(all(type(r) is int for item in obj["items"] for r in item["refs"]))
            self.assertTrue(all(type(row["n"]) is int for row in obj["sources"]))
            self.assertEqual(data, before)

    def cli(self, flags, raw, expected, code=0):
        stdout, stderr = io.StringIO(), io.StringIO()
        status = main(flags, io.StringIO(raw), stdout, stderr)
        self.assertEqual((status, stdout.getvalue(), stderr.getvalue()),
                         (code, expected, "Cannot export brief\n" if code else ""))

    def test_canonical_identity_not_title_or_alias(self):
        data = book(note("N", "a1", "a", "A", "a2"), note("N", "a", "b", "a1"))
        self.assert_export(data, [("N", [1, 2]), ("N", [2, 3, 1])], ["Gäste", "Gäste", "海"],
                           "# Brief\n\n- N [1] [2]\n- N [2] [3] [1]\n\n"
                           "## Sources\n\n[1] Gäste\n[2] Gäste\n[3] 海\n")

    def test_private_alias_stops_before_cycle_or_missing_target(self):
        data = book(note("hidden", "missing", private=True), note("skip", "skip", "pay"),
                    note("mix", "hidden", "A", "pay", "locked", "x", extra="editor"))
        data["sources"]["x"] = {"private": True, "alias": "nowhere"}
        self.assert_export(data, [("mix", [1])], ["Gäste"],
                           "# Brief\n\n- mix [1]\n\n## Sources\n\n[1] Gäste\n")

    def test_private_alias_does_not_hide_public_target_elsewhere(self):
        self.assert_export(book(note("one", "hidden", "A", "b1")), [("one", [1, 2])],
                           ["Gäste", "海"], "# Brief\n\n- one [1] [2]\n\n## Sources\n\n[1] Gäste\n[2] 海\n")

    def test_empty_export(self):
        for data in [book(), book(note("x"), note("y", "pay"), note("z", "c", private=True))]:
            self.assert_export(data, [], [], "# Brief\n")

    def test_cli_json_only_contains_publishable_fields(self):
        data = book(note("gone", "secret", private=True), note("note", "pay", "b1"))
        out, err = io.StringIO(), io.StringIO()
        flags = ["--format", "json", "--edition", "public"]
        status = main(flags, io.StringIO(json.dumps(data)), out, err)
        self.assertEqual((status, err.getvalue()), (0, ""))
        self.assertTrue(out.getvalue().endswith("\n"))
        self.assertEqual(json.loads(out.getvalue()),
                         {"items": [{"text": "note", "refs": [1]}],
                          "sources": [{"n": 1, "title": "海"}]})

    def test_long_chain(self):
        data = book(note("∑", "0", "b"))
        for i in range(2400):
            data["sources"][str(i)] = {"alias": str(i + 1) if i < 2399 else "b"}
        self.assert_export(data, [("∑", [1])], ["海"], "# Brief\n\n- ∑ [1]\n\n## Sources\n\n[1] 海\n")

    def test_cycle_and_missing_target_after_valid_rows(self):
        for key in ["c", "bad", "self"]:
            data = book(note("ready", "b"), note("draft", "a1", key))
            data["sources"].update({"bad": {"alias": "gone"}, "self": {"alias": "self"}})
            for fmt in ["md", "json"]:
                with self.assertRaises(ValueError):
                    render(data, edition="public", format=fmt)
                self.cli(["--format", fmt, "--edition", "public"], json.dumps(data), "", 2)

    def test_multiple_calls_and_unescaped_text(self):
        one = book(note(" *A* ", "b"))
        self.assert_export(one, [(" *A* ", [1])], ["海"],
                           "# Brief\n\n-  *A*  [1]\n\n## Sources\n\n[1] 海\n")
        one["sources"]["b"]["title"] = "Second"
        self.assert_export(one, [(" *A* ", [1])], ["Second"],
                           "# Brief\n\n-  *A*  [1]\n\n## Sources\n\n[1] Second\n")

    def test_legacy_and_cli_defaults(self):
        data = book(note("hidden", "c", "a1", private=True), note("blank"), note("new", "b"))
        internal = "# Internal\n* hidden (c, a1)\n* blank (-)\n* new (b)\n"
        self.assertEqual(render(data, edition="internal"), internal)
        self.cli([], json.dumps(data), internal)
        self.cli(["--format", "md", "--edition", "internal"], json.dumps(data), internal)
        self.cli(["--edition", "public"], json.dumps(data), "# Brief\n\n- new [1]\n\n## Sources\n\n[1] 海\n")

    def test_option_and_parse_failures(self):
        for opts in (["--edition"], ["--editor"], ["--format", "json"],
                     ["--edition", "public", "--format", "html"], ["--edition", "unknown"]):
            self.cli(opts, json.dumps(book()), "", 2)
        self.cli(["--edition", "public"], "{", "", 2)
        for kwargs in ({"format": "json"}, {"edition": "new"}, {"edition": "public", "format": "csv"}):
            with self.assertRaises(ValueError):
                render(book(), **kwargs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
