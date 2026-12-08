"""Checks for Lab 4. Do not edit; run `python lab_check.py`."""
import os
import sqlite3
import tempfile
import unittest

import lab


def fill(i, **overrides):
    row = {"source_event_id": f"E{i}", "instrument_id": 7, "event_time": "2026-11-04T10:00:00Z",
           "price_units": 1000, "quantity": 5}
    row.update(overrides)
    return row


BATCH = [fill(i) for i in range(6)]        # identical except for source_event_id: six real fills


def fail_once_at(index):
    state = {"failed": False}

    def hook(i):
        if i == index and not state["failed"]:
            state["failed"] = True
            raise ConnectionError("connection reset by peer")
    return hook


def always_fail_at(index):
    def hook(i):
        if i == index:
            raise ConnectionError("connection reset by peer")
    return hook


def fills(path):
    with sqlite3.connect(path) as conn:
        return sorted(conn.execute(
            "SELECT source_event_id, instrument_id, event_time, price_units, quantity FROM fills"))


def as_tuples(rows):
    return sorted(tuple(r.values()) for r in rows)


class Lab4(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "fills.db")
        self.conn = lab.connect(self.path)

    def tearDown(self):
        self.conn.close()
        self.dir.cleanup()

    def test_identical_looking_fills_are_all_kept(self):
        lab.load_batch(self.conn, BATCH)
        self.assertEqual(fills(self.path), as_tuples(BATCH))

    def test_retry_after_mid_batch_failure_does_not_duplicate(self):
        hook = fail_once_at(3)
        lab.with_retries(lambda: lab.load_batch(self.conn, BATCH, hook))
        self.assertEqual(fills(self.path), as_tuples(BATCH))

    def test_redelivered_batch_is_a_no_op(self):
        lab.load_batch(self.conn, BATCH)
        lab.load_batch(self.conn, BATCH)
        lab.load_batch(self.conn, BATCH[2:4] + [fill(9)])
        self.assertEqual(fills(self.path), as_tuples(BATCH + [fill(9)]))

    def test_exhausted_retries_leave_nothing_behind(self):
        with self.assertRaises(ConnectionError):
            lab.with_retries(lambda: lab.load_batch(self.conn, BATCH, always_fail_at(4)))
        self.assertEqual(fills(self.path), [], "a failed batch must not leave a partial load")

    def test_conflicting_redelivery_is_rejected_not_ignored(self):
        lab.load_batch(self.conn, BATCH)
        changed = [fill(10), fill(2, price_units=999)]     # same id, different content
        with self.assertRaises(ValueError):
            lab.load_batch(self.conn, changed)
        self.assertEqual(fills(self.path), as_tuples(BATCH),
                         "reject the whole batch, and don't overwrite or drop the stored fill silently")


if __name__ == "__main__":
    unittest.main(verbosity=2)
