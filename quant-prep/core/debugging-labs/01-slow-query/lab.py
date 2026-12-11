"""Lab 1: a per-instrument session query that got slow as history grew.

Ticket: "The intraday chart for one instrument and one day took 40 ms a year ago
and takes 2 s now. Nothing in the code changed." Researchers call
`trades_for_session` thousands of times a day.

You may change SCHEMA (tables stay the same, indexes may change) and QUERY.
`session_date` means the UTC calendar date of `event_time`.
Run `python lab_check.py` from this folder; it prints the query plan on failure.
"""
import sqlite3

SCHEMA = """
CREATE TABLE trades (
    trade_id      INTEGER PRIMARY KEY,
    instrument_id INTEGER NOT NULL,
    event_time    TEXT NOT NULL,          -- ISO-8601 UTC, e.g. 2026-11-04T09:30:00.123Z
    price_units   INTEGER NOT NULL,
    quantity      INTEGER NOT NULL
);
CREATE INDEX trades_instrument ON trades (instrument_id);
CREATE INDEX trades_time ON trades (event_time);
"""

QUERY = """
SELECT event_time, price_units, quantity
FROM trades
WHERE instrument_id = :instrument_id
  AND date(event_time) = :session_date
ORDER BY event_time, trade_id
"""


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


def trades_for_session(conn: sqlite3.Connection, instrument_id: int, session_date: str) -> list[tuple]:
    return conn.execute(QUERY, {"instrument_id": instrument_id, "session_date": session_date}).fetchall()
