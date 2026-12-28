import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bulletin import Batch, Job, batch


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(Path("src/bulletin/schema.sql").read_text())
        self.job = Job("west", "spring", 10)

    def put(self, reader, address, tick=1, enabled=1):
        self.db.execute("INSERT INTO subscriptions VALUES ('west', ?, ?, 1, ?, ?)",
                        (reader, tick, address, enabled))

    def test_snapshot_can_revoke_consent(self):
        self.put(3, "old@a")
        self.put(3, "old@a", 9, 0)
        self.put(4, "Keep@A")
        self.put(4, "later@a", 11)
        self.assertEqual(batch(self.db, self.job), Batch(((4, "keep@a"),), None))

    def test_shared_inbox_and_delivered_address(self):
        self.put(5, "  shared@a")
        self.put(2, "SHARED@a")
        self.put(3, "other@a")
        self.db.execute("INSERT INTO receipts VALUES ('west', 'spring', 'other@a')")
        self.assertEqual(batch(self.db, self.job).rows, ((2, "shared@a"),))

    def test_resume_without_skipping(self):
        for i in [3, 5, 9]:
            self.put(i, f"{i}@a")
        first = batch(self.db, self.job, size=2)
        self.assertEqual(first, Batch(((3, "3@a"), (5, "5@a")), 5))
        self.assertEqual(batch(self.db, self.job, first.next_after, 2),
                         Batch(((9, "9@a"),), None))

    def test_invalid_size(self):
        with self.assertRaises(ValueError):
            batch(self.db, self.job, size=0)
