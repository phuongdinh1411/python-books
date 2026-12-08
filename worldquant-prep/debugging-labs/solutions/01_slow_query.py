"""Reference fix for Lab 1. Compare after you have a passing fix of your own.

Diagnosis: the plan searches `trades_instrument (instrument_id=?)`, so every
query reads the instrument's *whole history* and applies `date(event_time)` to
each row (a function on the column cannot use an index on the column), then
sorts in a temp B-tree. Cost grows with history, which matches the ticket.

Fix: a composite index in predicate order (equality column first, then the
range column, which is also the ORDER BY), and a half-open range that the index
can seek. `< next day` is exact; `<= 'T23:59:59'` would drop 23:59:59.5Z.
An expression index on (instrument_id, date(event_time)) also works, but the
range keeps the ORDER BY served by the index.
"""
import sqlite3
from datetime import date, timedelta

SCHEMA = """
CREATE TABLE trades (
    trade_id      INTEGER PRIMARY KEY,
    instrument_id INTEGER NOT NULL,
    event_time    TEXT NOT NULL,          -- ISO-8601 UTC, e.g. 2026-11-04T09:30:00.123Z
    price_units   INTEGER NOT NULL,
    quantity      INTEGER NOT NULL
);
CREATE INDEX trades_instrument_time ON trades (instrument_id, event_time);
"""

QUERY = """
SELECT event_time, price_units, quantity
FROM trades
WHERE instrument_id = :instrument_id
  AND event_time >= :day_start AND event_time < :next_day_start
ORDER BY event_time, trade_id
"""


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def trades_for_session(conn: sqlite3.Connection, instrument_id: int, session_date: str) -> list[tuple]:
    day = date.fromisoformat(session_date)
    return conn.execute(QUERY, {
        "instrument_id": instrument_id,
        "day_start": day.isoformat(),
        "next_day_start": (day + timedelta(days=1)).isoformat(),
    }).fetchall()
