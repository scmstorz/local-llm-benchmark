"""Independent preview queries and complete dispatch walks."""
import random
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0, str(ROOT / "src"))

from bulletin import Batch, Job, batch

PACKAGE = ROOT / "src" / "bulletin"
SQL = (PACKAGE / "audience.sql").read_text()


def expected(records, receipts, job):
    latest = {}
    for tenant, reader, tick, rev, email, active in sorted(records, key=lambda r: r[2:4]):
        if tenant == job.tenant and tick <= job.snapshot:
            latest[reader] = (email or "").strip(" ").lower(), active
    seen = {a for t, c, a in receipts if (t, c) == (job.tenant, job.campaign)}
    rows = []
    for reader, (address, enabled) in sorted(latest.items()):
        if enabled and address and address not in seen:
            rows.append((reader, address))
            seen.add(address)
    return rows


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((PACKAGE / "schema.sql").read_text())
        self.job = Job("x", "news", 8)

    def check(self, records, receipts=(), sizes=(1, 2, 5)):
        self.db.executemany("INSERT INTO subscriptions VALUES (?,?,?,?,?,?)", records)
        self.db.executemany("INSERT INTO receipts VALUES (?,?,?)", receipts)
        self.db.execute("PRAGMA query_only=ON")
        rows = expected(records, receipts, self.job)
        for size in sizes:
            after = 0
            for index in range(0, max(1, len(rows)), size):
                part = rows[index:index + size]
                more = index + size < len(rows)
                params = dict(tenant=self.job.tenant, campaign=self.job.campaign,
                              snapshot=self.job.snapshot, after=after, take=size)
                self.assertEqual(self.db.execute(SQL, params).fetchall(), part)
                wanted = Batch(tuple(part), part[-1][0] if more else None)
                self.assertEqual(batch(self.db, self.job, after, size), wanted)
                after = wanted.next_after
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute("PRAGMA query_only").fetchone(), (1,))

    def test_revision_ties_and_tenant_boundaries(self):
        self.check([("x", 1, 8, 1, "wrong", 1), ("x", 1, 8, 3, "new", 1),
                    ("x", 1, 8, 2, "wrong", 0), ("y", 1, 8, 4, "foreign", 1),
                    ("x", 2, 9, 1, "future", 1), ("x", 3, 7, 9, "retain", 1)])

    def test_retired_address_can_be_claimed_by_another_reader(self):
        self.check([("x", 1, 3, 1, "old", 1), ("x", 2, 2, 1, "OLD", 1),
                    ("x", 1, 4, 1, "new", 1), ("x", 3, 3, 2, "new", 1)])

    def test_no_resurrection_for_empty_or_null(self):
        self.check([("x", 1, 1, 1, "a", 1), ("x", 1, 2, 1, "   ", 1),
                    ("x", 2, 2, 1, None, 1), ("x", 2, 1, 1, "b", 1)])

    def test_duplicate_after_boundary_is_not_a_new_winner(self):
        self.check([("x", r, 2, 1, a, 1) for r, a in
                    [(4, "n"), (9, "b"), (12, "N "), (13, "x"), (31, "b")]])

    def test_receipt_scope_and_short_last_page(self):
        self.check([("x", i, 1, 1, str(i), 1) for i in range(1, 6)],
                   [("y", "news", "1"), ("x", "other", "2"), ("x", "news", "3")])

    def test_absent_cursor_and_sql_parameters(self):
        job = Job("a'b", "c'd", 2)
        self.db.execute("INSERT INTO subscriptions VALUES (?, 9, 2, 1, ' A ', 1)", (job.tenant,))
        self.assertEqual(batch(self.db, job, 7, 1), Batch(((9, "a"),), None))
        self.assertEqual(batch(self.db, job, 9, 1), Batch((), None))

    def test_query_budget(self):
        calls = []

        class Preview:
            def execute(inner, sql, params):
                calls.append(params["take"])
                return self.db.execute(sql, params)

        with self.assertRaises(ValueError):
            batch(Preview(), self.job, size=-3)
        self.assertEqual(batch(Preview(), self.job, size=6), Batch((), None))
        self.assertEqual(calls, [7])

    def test_no_conflict_markers(self):
        for name in ("audience.sql", "dispatch.py"):
            self.assertNotRegex((PACKAGE / name).read_text(), r"(?m)^\s*(?:<{7,}|>{7,}|={7,}|\|{7,})")

    def test_snapshot_walk_across_overlapping_histories(self):
        rng = random.Random(253)
        rows = [(t, r, tick, rev, rng.choice([None, " ", " A ", "b", "C", f"key{r}"]),
                 rng.randrange(3) != 0)
                for t in ("x", "y") for r in range(1, 81)
                for tick, rev in ((3, 2), (7, 1), (7, 2), (10, 4))]
        rng.shuffle(rows)
        self.check(rows, [("x", "news", "b")], sizes=(1, 4, 12))


if __name__ == "__main__":
    unittest.main(verbosity=2)
