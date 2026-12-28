import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from brief import render
from brief.cli import main


class BriefTests(unittest.TestCase):
    def setUp(self):
        self.raw = Path("examples/import.json").read_text()
        self.book = json.loads(self.raw)

    def test_preview_keeps_raw_identifiers(self):
        self.assertEqual(render(self.book), "# Internal\n* Draft only (missing)\n"
                         "* First (old, internal, B, A)\n* Second (B, A)\n")

    def test_public_markdown(self):
        self.assertEqual(render(self.book, edition="public"),
                         "# Brief\n\n- First [1] [2]\n- Second [2] [1]\n\n"
                         "## Sources\n\n[1] One\n[2] Two\n")

    def test_cli_json(self):
        out, err = io.StringIO(), io.StringIO()
        code = main(["--edition", "public", "--format", "json"], io.StringIO(self.raw), out, err)
        self.assertEqual((code, err.getvalue()), (0, ""))
        self.assertEqual(json.loads(out.getvalue())["items"][0], {"text": "First", "refs": [1, 2]})

    def test_restricted_only(self):
        self.book["notes"] = [{"text": "Behind paywall", "cites": ["internal"]}]
        self.assertEqual(render(self.book, edition="public"), "# Brief\n")

    def test_unknown_reference(self):
        self.book["notes"][0]["private"] = False
        with self.assertRaises(ValueError):
            render(self.book, edition="public")
