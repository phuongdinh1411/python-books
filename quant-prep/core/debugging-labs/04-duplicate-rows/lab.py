"""Lab 4: a fill loader that double-counts after network blips.

Ticket: "Position reports disagree with the broker on days with connection
errors. Some fills appear twice in the `fills` table; after a failed run,
a partial batch is sometimes left behind."

Batches are redelivered (at-least-once): the same batch can arrive again after
a retry or a consumer restart. `source_event_id` identifies a fill. Two
different fills can share instrument, time, price and quantity.
Keep the function signatures; change the schema and the loading logic.
Run `python lab_check.py` from this folder.
"""
import sqlite3
from collections.abc import Callable

SCHEMA = """
CREATE TABLE IF NOT EXISTS fills (
    source_event_id TEXT NOT NULL,
    instrument_id   INTEGER NOT NULL,
    event_time      TEXT NOT NULL,
    price_units     INTEGER NOT NULL,
    quantity        INTEGER NOT NULL
);
"""

INSERT = """
INSERT INTO fills (source_event_id, instrument_id, event_time, price_units, quantity)
VALUES (:source_event_id, :instrument_id, :event_time, :price_units, :quantity)
"""


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, isolation_level=None)   # autocommit: each statement commits
    conn.executescript(SCHEMA)
    return conn


def load_batch(conn: sqlite3.Connection, rows: list[dict],
               before_insert: Callable[[int], None] = lambda i: None) -> None:
    """Load one batch. `before_insert(i)` is a fault-injection hook used by the checks."""
    for i, row in enumerate(rows):
        before_insert(i)
        conn.execute(INSERT, row)


def with_retries(fn: Callable[[], None], attempts: int = 3,
                 retry_on: tuple[type[BaseException], ...] = (ConnectionError,)) -> None:
    for attempt in range(attempts):
        try:
            return fn()
        except retry_on:
            if attempt == attempts - 1:
                raise
