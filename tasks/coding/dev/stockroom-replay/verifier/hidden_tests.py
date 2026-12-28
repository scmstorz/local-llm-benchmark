"""Exercise the hosted API at the boundary between two durable services."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0, str(ROOT / "src"))

from stockroom import Event, Feed, sync
from stockroom.services import Checkpoints, Ledger, Source


class Outage(Exception):
    pass


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.feed = Feed("A", "B")
        self.events = [Event(0, 0, "X", 3), Event(0, 1, "X", -2),
                       Event(0, 12, "Y", 7), Event(1, 0, "X", 9)]
        self.source = Source({self.feed: self.events})
        self.db = Ledger()
        self.store = Checkpoints()

    def load(self, size=2):
        return sync(self.source, self.db, self.store, self.feed, page_size=size)

    def simulate(self, failure):
        outage = Outage(failure)
        trace = []
        store, db = self.store, self.db

        class Endpoint:
            def read(inner, feed):
                return store.read(feed)

            def write(inner, feed, text):
                trace.append("save")
                self.assertIsInstance(text, str)
                if trace.count("save") == 2 and failure == "before-save":
                    raise outage
                store.write(feed, text)
                if trace.count("save") == 2 and failure == "after-save":
                    raise outage

            def apply(inner, feed, event, key):
                trace.append("apply")
                self.assertIsInstance(key, str)
                if trace.count("apply") == 2 and failure == "before-apply":
                    raise outage
                db.apply(feed, event, key)
                if trace.count("apply") == 2 and failure == "after-apply":
                    raise outage

        with self.assertRaises(Outage) as caught:
            sync(self.source, Endpoint(), Endpoint(), self.feed, 4)
        self.assertIs(caught.exception, outage)
        self.assertEqual(trace, ["apply", "save", "apply"] +
                         (["save"] if failure.endswith("save") else []))
        committed = int(failure == "after-save")
        self.assertEqual(json.loads(store.read(self.feed)), {"tick": 0, "sequence": committed})
        self.assertEqual(self.load(1), 3 - committed)
        self.assertEqual(self.load(), 0)
        self.assertEqual(db.stock, {("A", "X"): 10, ("A", "Y"): 7})

    def test_before_posting(self):
        self.simulate("before-apply")

    def test_lost_ledger_acknowledgement(self):
        self.simulate("after-apply")

    def test_checkpoint_not_written(self):
        self.simulate("before-save")

    def test_checkpoint_written_but_response_lost(self):
        self.simulate("after-save")

    def test_namespace_survives_separator_collision_and_replay(self):
        feeds = [Feed("A:B", "C"), Feed("A", "B:C"), Feed("A", "Δ"), Feed("A", "δ")]
        event = Event(8, 2, "X", 17)
        source = Source({f: [event] for f in feeds})
        for f in feeds + feeds:
            self.assertEqual(sync(source, self.db, Checkpoints(), f), 1)
        self.assertEqual(self.db.stock, {("A", "X"): 51, ("A:B", "X"): 17})

    def test_numeric_components_do_not_collide(self):
        rows = [Event(1, 23, "A", 9), Event(12, 3, "A", 9)]
        for _ in range(2):
            sync(Source({self.feed: rows}), self.db, Checkpoints(), self.feed)
        self.assertEqual(self.db.stock, {("A", "A"): 18})

    def test_short_pages_are_not_terminal(self):
        calls = []

        class Sparse:
            def read(inner, feed, after, size):
                calls.append((after, size))
                self.assertLessEqual(len(calls), 5)
                return self.source.read(feed, after, 1)

        self.assertEqual(sync(Sparse(), self.db, self.store, self.feed, 8), 4)
        self.assertEqual(calls, [(p, 8) for p in (None, (0, 0), (0, 1), (0, 12), (1, 0))])

    def test_append_at_previous_tick(self):
        self.load(8)
        self.events.append(Event(1, 1, "Y", -2))
        self.assertEqual(self.load(8), 1)
        self.assertEqual(self.db.stock["A", "Y"], 5)

    def test_legacy_zero_and_no_phantom_write(self):
        self.store.write(self.feed, "0")
        self.assertEqual(self.load(1), 1)
        self.assertEqual(self.db.stock, {("A", "X"): 9})
        self.store.write(self.feed, "1")
        self.assertEqual(self.load(1), 0)
        self.assertEqual(self.store.read(self.feed), "1")

    def test_bad_checkpoint_is_not_an_empty_stream(self):
        for raw in ["", "not-json", "null", "-1", "1.5", "true", '"1"', "[]", "{}",
                    '{"tick":1,"sequence":false}', '{"tick":0,"sequence":-1}',
                    '{"tick":3,"sequence":1,"other":0}', '{"tick":0.0,"sequence":1}']:
            with self.subTest(raw=raw):
                self.store.write(self.feed, raw)
                with self.assertRaises(ValueError):
                    sync(None, None, self.store, self.feed)
                self.assertEqual(self.store.read(self.feed), raw)

    def test_zero_page_size_before_io(self):
        with self.assertRaises(ValueError):
            sync(None, None, None, self.feed, 0)

    def test_source_disappears_after_durable_page(self):
        class Broken:
            def read(inner, feed, after, size):
                if after is not None:
                    raise Outage("unreachable")
                return self.source.read(feed, after, size)

        with self.assertRaises(Outage):
            sync(Broken(), self.db, self.store, self.feed, 2)
        self.assertEqual(self.load(), 2)
        self.assertEqual(self.db.stock["A", "X"], 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)
