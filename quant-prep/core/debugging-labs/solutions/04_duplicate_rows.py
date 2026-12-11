"""Reference fix for Lab 4. Compare after you have a passing fix of your own.

Diagnosis: in autocommit mode each INSERT commits on its own, so a failure at
row 3 leaves rows 0-2 committed; the retry inserts them again. With no key on
`source_event_id`, redelivered batches also duplicate. Deduplicating on
(instrument, time, price, qty) would be wrong: distinct fills can match on all four.

Fix, in layers:
1. Identity in the schema: a primary key on `source_event_id`.
2. Atomic batch: one transaction per batch, rolled back on any error, so a
   retry starts from a clean state and exhausted retries leave nothing.
3. Idempotent insert: `ON CONFLICT DO NOTHING`, then verify that an existing
   row with the same id has the same content. A different payload under the
   same id is a data error to surface (quarantine), not a duplicate to drop.
"""
import sqlite3
from collections.abc import Callable

SCHEMA = """
CREATE TABLE IF NOT EXISTS fills (
    source_event_id TEXT PRIMARY KEY,
    instrument_id   INTEGER NOT NULL,
    event_time      TEXT NOT NULL,
    price_units     INTEGER NOT NULL,
    quantity        INTEGER NOT NULL
);
"""

COLUMNS = ("source_event_id", "instrument_id", "event_time", "price_units", "quantity")

INSERT = """
INSERT INTO fills (source_event_id, instrument_id, event_time, price_units, quantity)
VALUES (:source_event_id, :instrument_id, :event_time, :price_units, :quantity)
ON CONFLICT (source_event_id) DO NOTHING
"""


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, isolation_level=None)   # we manage transactions explicitly
    conn.executescript(SCHEMA)
    return conn


def load_batch(conn: sqlite3.Connection, rows: list[dict],
               before_insert: Callable[[int], None] = lambda i: None) -> None:
    """Load one batch atomically and idempotently."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        for i, row in enumerate(rows):
            before_insert(i)
            if conn.execute(INSERT, row).rowcount == 0:
                stored = conn.execute(
                    f"SELECT {', '.join(COLUMNS)} FROM fills WHERE source_event_id = ?",
                    (row["source_event_id"],)).fetchone()
                if stored != tuple(row[c] for c in COLUMNS):
                    raise ValueError(f"conflicting redelivery for {row['source_event_id']}: "
                                     f"stored {stored}, received {row}")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def with_retries(fn: Callable[[], None], attempts: int = 3,
                 retry_on: tuple[type[BaseException], ...] = (ConnectionError,)) -> None:
    for attempt in range(attempts):
        try:
            return fn()
        except retry_on:
            if attempt == attempts - 1:
                raise
