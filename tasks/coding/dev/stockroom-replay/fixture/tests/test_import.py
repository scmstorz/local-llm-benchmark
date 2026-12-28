import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from stockroom import Event, Feed, sync
from stockroom.services import Checkpoints, Ledger, Source


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.feed = Feed("east", "deliveries")
        self.events = [Event(710, 9, "P", 6), Event(710, 10, "P", -1),
                       Event(711, 2, "P", 4)]
        self.checkpoints = Checkpoints()
        self.source = Source({self.feed: self.events})
        self.ledger = Ledger()

    def load(self, size):
        return sync(self.source, self.ledger, self.checkpoints, self.feed, size)

    def test_incident_replay(self):
        self.assertEqual(self.load(1), 3)
        self.assertEqual(self.ledger.stock["east", "P"], 9)
        self.assertEqual(json.loads(self.checkpoints.read(self.feed)), {"tick": 711, "sequence": 2})

    def test_legacy_record(self):
        self.checkpoints.write(self.feed, "710")
        self.assertEqual(self.load(10), 1)
        self.assertEqual(self.ledger.stock["east", "P"], 4)

    def test_error_before_ledger_commit(self):
        class Offline:
            def apply(self, feed, event, key):
                raise ConnectionError("warehouse unavailable")

        with self.assertRaises(ConnectionError):
            sync(self.source, Offline(), self.checkpoints, self.feed)
        self.assertIsNone(self.checkpoints.read(self.feed))

    def test_no_new_rows(self):
        self.assertEqual(self.load(9), 3)
        self.assertEqual(self.load(9), 0)

    def test_negative_size(self):
        with self.assertRaises(ValueError):
            self.load(-1)
