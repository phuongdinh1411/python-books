"""Checks for Lab 1. Do not edit; run `python lab_check.py`."""
import random
import sqlite3
import unittest
from datetime import date, timedelta

import lab

INSTRUMENTS, DAYS, PER_DAY = 20, 120, 50
START = date(2026, 1, 1)
# SQLite VM instructions allowed for one session query; the fix needs a small fraction of this.
BUDGET = 5_000


def build():
    rng = random.Random(7)
    conn = sqlite3.connect(":memory:")
    lab.create_schema(conn)
    rows = []
    for d in range(DAYS):
        day = START + timedelta(days=d)
        for inst in range(INSTRUMENTS):
            for _ in range(PER_DAY):
                ms = rng.randrange(86_400_000)
                hh, rem = divmod(ms, 3_600_000)
                mm, rem = divmod(rem, 60_000)
                ss, mss = divmod(rem, 1000)
                rows.append((inst, f"{day}T{hh:02}:{mm:02}:{ss:02}.{mss:03}Z", rng.randint(1, 999), rng.randint(1, 50)))
    # Boundary rows: last millisecond of a day, first of the next, and a duplicate timestamp.
    rows += [(3, "2026-02-10T23:59:59.999Z", 1, 1), (3, "2026-02-11T00:00:00.000Z", 2, 1),
             (3, "2026-02-10T12:00:00.000Z", 3, 1), (3, "2026-02-10T12:00:00.000Z", 4, 1)]
    rng.shuffle(rows)
    conn.executemany(
        "INSERT INTO trades (instrument_id, event_time, price_units, quantity) VALUES (?, ?, ?, ?)", rows)
    conn.execute("ANALYZE")
    return conn


def expected(conn, inst, session):
    every = conn.execute(
        "SELECT trade_id, instrument_id, event_time, price_units, quantity FROM trades").fetchall()
    hits = sorted((r for r in every if r[1] == inst and r[2][:10] == session), key=lambda r: (r[2], r[0]))
    return [(r[2], r[3], r[4]) for r in hits]


def cost(conn, inst, session):
    steps = 0

    def tick():
        nonlocal steps
        steps += 100
        return 0

    conn.set_progress_handler(tick, 100)
    try:
        lab.trades_for_session(conn, inst, session)
    finally:
        conn.set_progress_handler(None, 0)
    return steps


class Lab1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = build()

    def test_results_are_correct(self):
        for inst, session in [(3, "2026-02-10"), (3, "2026-02-11"), (0, "2026-01-01"), (19, "2026-04-30"),
                              (5, "2025-12-31")]:
            with self.subTest(instrument=inst, session=session):
                self.assertEqual(lab.trades_for_session(self.conn, inst, session),
                                 expected(self.conn, inst, session))

    def test_work_does_not_grow_with_history(self):
        executed = []
        self.conn.set_trace_callback(executed.append)  # SQL with bound values expanded
        try:
            used = cost(self.conn, 3, "2026-02-10")
        finally:
            self.conn.set_trace_callback(None)
        plan = "\n".join(
            row[-1] for sql in executed if sql.lstrip().upper().startswith(("SELECT", "WITH"))
            for row in self.conn.execute("EXPLAIN QUERY PLAN " + sql))
        self.assertLess(used, BUDGET, f"query used ~{used} VM steps (budget {BUDGET}).\nPlan:\n{plan}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
