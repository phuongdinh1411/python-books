"""Checks for Lab 3. Do not edit; run `python lab_check.py`."""
import gc
import tracemalloc
import unittest
from datetime import datetime, timedelta, timezone

import lab

START = datetime(2026, 11, 2, tzinfo=timezone.utc)
RETAINED_LIMIT = 1_500_000      # bytes still allocated after the run, after gc


def events_hot(n, symbols=10, days=5):
    """Many events over a few symbols and days, each with a distinct timestamp."""
    for i in range(n):
        yield {"symbol": f"SYM{i % symbols}",
               "event_time": START + timedelta(days=(i // symbols) % days, microseconds=i),
               "qty": 1}


def events_wide(n):
    """A long-running worker sees an ever-growing set of (symbol, session) pairs."""
    for i in range(n):
        yield {"symbol": f"W{i}", "event_time": START + timedelta(days=i % 30, seconds=i), "qty": 1}


def retained_after(events):
    lab.reset()
    gc.collect()
    tracemalloc.start(10)
    before = tracemalloc.take_snapshot()
    base = tracemalloc.get_traced_memory()[0]
    for event in events:
        lab.enrich(event)
    gc.collect()
    grown = tracemalloc.get_traced_memory()[0] - base
    after = tracemalloc.take_snapshot()
    tracemalloc.stop()
    top = "\n".join(str(stat) for stat in after.compare_to(before, "lineno")[:3])
    return grown, top


class Lab3(unittest.TestCase):
    def test_enrichment_is_correct(self):
        lab.reset()
        out = lab.enrich({"symbol": "ABC", "event_time": START, "qty": 5})
        self.assertEqual(out["qty"], 5)
        self.assertEqual(out["lot_size"], 100)
        self.assertEqual(out["sector"], lab.load_reference("ABC", "2026-11-02")["sector"])

    def test_cache_hits_within_a_session(self):
        lab.reset()
        for event in events_hot(20_000):
            lab.enrich(event)
        self.assertLessEqual(lab.calls_to_reference_store, 50,
                             "same symbol and session should hit the cache")

    def test_memory_is_bounded_for_hot_keys(self):
        grown, top = retained_after(events_hot(60_000))
        self.assertLess(grown, RETAINED_LIMIT, f"retained {grown:,} bytes. Top growth:\n{top}")

    def test_memory_is_bounded_for_a_long_running_worker(self):
        grown, top = retained_after(events_wide(30_000))
        self.assertLess(grown, RETAINED_LIMIT, f"retained {grown:,} bytes. Top growth:\n{top}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
