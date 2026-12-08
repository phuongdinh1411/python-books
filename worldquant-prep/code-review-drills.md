# Code-Review and Debugging Drills — Find, Rank, and Fix

[Guide index](README.md) · [Python craft drills](python-craft-drills.md) · [Week 5 references](week-05-coding.md) · [Practice log](interview-practice.md#mistake-and-evidence-log)

Senior and lead interviews often include reading someone else's code: a pull request to review, or a failing service to debug. The skill being tested is judgement: finding the bugs that lose data or money first, explaining why they matter, and proposing a test and the smallest safe fix. Each snippet below hides several realistic bugs. The answer key ranks them, and the fixed version is a tested `# runnable` block in the documentation harness.

## In 60 seconds

- **Read it all before commenting:** state what the code is supposed to guarantee, then look for where it does not.
- **Rank by impact:** silent data loss or wrong results, then security, then concurrency and reliability, then performance, then style.
- **Each finding has four parts:** the problem, a concrete failure ("a rerun returns no rows"), a test that would catch it, and the fix.
- **Silent failures are the worst:** a swallowed exception, a dropped row, or a retry that duplicates a write passes every happy-path test.
- **Recurring suspects:** mutable defaults, late-binding closures, bare `except:`, wall-clock time for durations, float money, string-built SQL, check-then-act races, unbounded buffers, and blocking calls inside `async def`.
- **Stay a reviewer:** ask about the intended contract when it is unclear, and separate must-fix issues from suggestions.

**Do not confuse**

| Pair | Difference |
|---|---|
| A bug vs a style preference | Produces a wrong result, lost data, or an outage vs code you would have written differently |
| Delivery retry vs idempotent effect | Sending again vs guaranteeing a repeated request changes nothing twice |
| `with conn:` vs closing a `sqlite3` connection | Commits or rolls back a transaction vs releases the connection; `with` does not close it |
| `except Exception` vs bare `except:` | Leaves `KeyboardInterrupt` and `asyncio.CancelledError` alone vs catches them too |
| `time.time()` vs `time.monotonic()` | Wall clock that can jump vs a clock for measuring elapsed time |

**Priority:** Must — Drills 1, 2, 4 · Should — 3 · Later — the follow-ups

> **Say this in the interview:** "I'll start with the two issues that can silently corrupt data, show the test that would catch each, and then list the smaller items; some of those are suggestions rather than blockers."

## How to practise

Set a 15-minute timer per snippet. Write your findings as numbered review comments ranked by severity, each with a failing test, then open the answer key and score yourself: one point per issue found, and a bonus for ranking the top two correctly. Implement the fix from a blank file, then compare with the fixed version.

## 1. Daily price loader

**Context:** a pull request loads a vendor's end-of-day price file and flags stale instruments before publication.

```python
# review: price loader
import csv
from datetime import datetime


def load_prices(path, seen=[]):
    rows = []
    f = open(path)
    for row in csv.DictReader(f):
        try:
            key = (row["instrument"], row["date"])
            if key in seen:
                continue
            seen.append(key)
            rows.append({
                "instrument": row["instrument"],
                "date": datetime.strptime(row["date"], "%Y-%m-%d"),
                "price": float(row["price"]),
            })
        except Exception:
            pass
    return rows


def is_stale(row, max_age_days=1):
    return (datetime.now() - row["date"]).days > max_age_days
```

<details><summary>Answer key: 7 issues, most severe first</summary>

1. **Blocker: `seen=[]` is a mutable default.** The list is created once and shared by every call, so a rerun of the same file (after a failure, or in a backfill) skips every row and returns nothing. *Test:* load the same file twice and compare. *Fix:* keep deduplication state local to the call.
2. **Blocker: `except Exception: pass` hides every failure.** Malformed rows vanish without a count, and a renamed column raises `KeyError` on every row, so the load "succeeds" with zero rows. *Test:* a file with one bad price and a file with a missing column. *Fix:* validate the header first, catch only parse errors, and record rejected rows with line numbers so the caller can enforce a threshold.
3. **Major: the first duplicate silently wins.** A later row with a different price may be a vendor correction. *Ask:* what does the vendor mean by a repeated key? *Fix:* count exact duplicates and reject or quarantine conflicting ones.
4. **Major: `float` prices.** Binary floating point cannot represent most decimal prices exactly, so sums drift and equality checks fail. *Fix:* `Decimal`, or integer units with an explicit scale.
5. **Major: staleness by calendar days on the local clock.** Every Monday, Friday's prices are three days old and flagged as stale; holidays do the same; `datetime.now()` is naive local time, not exchange time. *Fix:* compare against the previous session in the exchange calendar, with `today` injected for tests.
6. **Minor: the file is never closed**, and it is opened without `newline=""` (which the `csv` module requires for correct quoting) or an explicit encoding. Accepting an iterable of lines also makes the function testable.
7. **Minor: `key in seen` scans a list**, so the load is O(n²) for large files. A `set` or `dict` makes it O(n).

</details>

<details><summary>Fixed version and tests</summary>

```python
# runnable
import csv
import io
from bisect import bisect_left
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation

REQUIRED = {"instrument", "date", "price"}


@dataclass
class LoadResult:
    prices: dict = field(default_factory=dict)  # (instrument, date) -> Decimal
    rejected: list = field(default_factory=list)  # (line number, reason)
    duplicates: int = 0
    quarantined: set = field(default_factory=set)  # keys with conflicting prices


def load_prices(lines):
    """Callers pass open(path, newline="", encoding="utf-8") inside a with block."""
    reader = csv.DictReader(lines)
    missing = REQUIRED - set(reader.fieldnames or ())
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    result = LoadResult()
    for row in reader:
        try:
            key = (row["instrument"], date.fromisoformat(row["date"]))
            price = Decimal(row["price"])
            if not price.is_finite() or price <= 0:
                raise ValueError(f"price must be positive: {row['price']}")
        except (TypeError, ValueError, InvalidOperation) as error:
            result.rejected.append((reader.line_num, repr(error)))
            continue
        if key in result.quarantined:
            result.rejected.append((reader.line_num, "conflicting duplicate"))
            continue
        if key in result.prices:
            result.duplicates += 1
            if result.prices[key] != price:
                # Neither value is trustworthy until someone resolves the conflict.
                del result.prices[key]
                result.quarantined.add(key)
                result.rejected.append((reader.line_num, "conflicting duplicate"))
            continue
        result.prices[key] = price
    return result


def is_stale(last_date, today, sessions):
    """Stale if the last trading session before `today` is missing; `sessions` is sorted."""
    previous = bisect_left(sessions, today) - 1
    if previous < 0:
        raise ValueError("no trading session before today")
    return last_date < sessions[previous]


text = ("instrument,date,price\n"
        "A,2026-01-05,101.25\n"
        "A,2026-01-05,101.25\n"  # exact duplicate
        "B,2026-01-05,abc\n"
        "A,2026-01-06,-1\n"
        "B,2026-01-06\n"  # missing field
        "A,2026-01-05,102.00\n"  # conflicting duplicate
        "B,2026-01-07,50.00\n")
first, second = load_prices(io.StringIO(text)), load_prices(io.StringIO(text))
assert first == second  # no state leaks between calls
# The conflicting key is quarantined, not resolved in favour of the first row.
assert first.prices == {("B", date(2026, 1, 7)): Decimal("50.00")}
assert first.quarantined == {("A", date(2026, 1, 5))}
assert [line for line, _ in first.rejected] == [4, 5, 6, 7] and first.duplicates == 2
try:
    load_prices(io.StringIO("instrument,day,price\n"))
except ValueError as error:
    assert "date" in str(error)
else:
    raise AssertionError("missing column accepted")

sessions = [date(2026, 1, 2), date(2026, 1, 5), date(2026, 1, 6)]  # Fri, Mon, Tue
assert not is_stale(date(2026, 1, 2), today=date(2026, 1, 5), sessions=sessions)
assert is_stale(date(2026, 1, 2), today=date(2026, 1, 6), sessions=sessions)
```

</details>

**Follow-up:** make the rejection threshold part of the publication gate in [Week 3](week-03-ingestion-correctness.md): publish nothing if more than 1% of rows are rejected.

## 2. Concurrent HTTP fetcher

**Context:** a pull request speeds up a reference-data refresh by fetching many vendor URLs "concurrently".

```python
# review: async fetcher
import asyncio
import requests


async def fetch_all(urls, retries=3):
    async def fetch(url):
        for attempt in range(retries):
            try:
                response = requests.get(url)
                return response.json()
            except:
                await asyncio.sleep(1)

    jobs = [lambda: fetch(url) for url in urls]
    return await asyncio.gather(*(job() for job in jobs))
```

<details><summary>Answer key: 7 issues, most severe first</summary>

1. **Blocker: late-binding closures.** Every lambda reads the variable `url` when it runs, after the loop has finished, so all of them fetch the *last* URL. *Test:* fetch three distinct fake URLs and compare results. *Fix:* call `fetch(url)` directly in the comprehension.
2. **Blocker: `requests.get` blocks the event loop.** Nothing else runs during each request, so the fetcher is sequential and stalls every other task in the process. `requests` also has no default timeout, so one hung server hangs everything. *Fix:* an async HTTP client with timeouts, or `asyncio.to_thread` around a blocking library.
3. **Blocker: bare `except:`.** It catches `asyncio.CancelledError` and `KeyboardInterrupt`, so cancellation and shutdown turn into retries; it also retries permanent errors such as a 404 or invalid JSON. *Fix:* catch only transient errors.
4. **Major: silent `None` after the last attempt.** Callers get `None` mixed with data and cannot tell a failure from an empty answer. *Fix:* raise an error that names the URL.
5. **Major: unbounded concurrency** once the calls are truly async: `gather` starts every URL at once, which can exhaust file descriptors and hit vendor rate limits. *Fix:* an `asyncio.Semaphore` or a fixed pool of workers.
6. **Major: `gather` leaves siblings running on failure.** It propagates the first exception, but the other tasks keep running unobserved. *Fix:* `asyncio.TaskGroup` cancels the siblings and reports every failure.
7. **Minor: a fixed one-second sleep** with no backoff or jitter synchronizes retries across clients, and no HTTP status check means an error page is parsed as data.

</details>

<details><summary>Fixed version and tests</summary>

```python
# runnable
import asyncio


class FetchError(Exception):
    pass


async def fetch_all(urls, get, *, limit=10, attempts=3, timeout=5.0, base_delay=0.05):
    """`get` is an async callable such as an HTTP client's GET returning parsed data."""
    semaphore = asyncio.Semaphore(limit)
    results = [None] * len(urls)

    async def fetch(index, url):
        for attempt in range(1, attempts + 1):
            try:
                async with semaphore, asyncio.timeout(timeout):
                    results[index] = await get(url)
                return
            except (ConnectionError, TimeoutError) as error:
                if attempt == attempts:
                    raise FetchError(url) from error
            await asyncio.sleep(base_delay * 2 ** (attempt - 1))

    async with asyncio.TaskGroup() as group:
        for index, url in enumerate(urls):
            group.create_task(fetch(index, url))
    return results


async def scenario():
    in_flight = peak = 0
    calls = {}

    async def fake_get(url):
        nonlocal in_flight, peak
        calls[url] = calls.get(url, 0) + 1
        in_flight += 1
        peak = max(peak, in_flight)
        try:
            await asyncio.sleep(0.001)
            if url == "flaky" and calls[url] < 3:
                raise ConnectionError("connection reset")
            if url == "slow" and calls[url] == 1:
                await asyncio.sleep(1)  # exceeds the timeout once
            return url.upper()
        finally:
            in_flight -= 1

    urls = [f"u{i}" for i in range(20)] + ["flaky", "slow"]
    results = await fetch_all(urls, fake_get, limit=4, timeout=0.05, base_delay=0.001)
    assert results == [url.upper() for url in urls]  # every URL, in order
    assert peak <= 4 and calls["flaky"] == 3 and calls["slow"] == 2

    async def down(url):
        raise ConnectionError("down")

    failed = False
    try:
        await fetch_all(["a"], down, attempts=2, base_delay=0.001)
    except* FetchError:
        failed = True
    assert failed

    async def hang(url):
        await asyncio.sleep(10)

    task = asyncio.create_task(fetch_all(["x"], hang, timeout=20))
    await asyncio.sleep(0.01)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    else:
        raise AssertionError("cancellation was swallowed")


asyncio.run(scenario())
```

The semaphore is released before the backoff sleep, so a retrying URL does not hold a slot, and the timeout starts only after a slot is acquired, so queueing time is not counted against the request.

</details>

**Follow-up:** add a total deadline for the whole refresh, and decide whether one failed URL should fail the batch or be reported alongside partial results.

## 3. Shared reference-data cache

**Context:** a pull request adds an in-process cache in front of a slow reference-data service; many worker threads call `get`.

```python
# review: shared cache
import threading
import time


class ReferenceDataCache:
    def __init__(self, loader, ttl=60):
        self.loader = loader
        self.ttl = ttl
        self.data = {}
        self.lock = threading.Lock()
        self.hits = 0

    def get(self, key):
        if key in self.data:
            value, loaded_at = self.data[key]
            if time.time() - loaded_at < self.ttl:
                self.hits += 1
                return value
        with self.lock:
            value = self.loader(key)
            self.data[key] = (value, time.time())
        return value
```

<details><summary>Answer key: 7 issues, most severe first</summary>

1. **Blocker: the cached object is shared and mutable.** A caller that modifies the returned dictionary silently changes it for everyone, so other jobs compute on wrong reference data with no error. Under the ranking rule above, silent wrong results outrank availability problems. *Test:* mutate a returned value, then read the key from another caller. *Fix:* store immutable values (tuples, `frozenset`, `types.MappingProxyType`, frozen dataclasses) or return copies.
2. **Blocker: no single-flight on a miss.** When a hot key expires, every thread misses at the same moment and each calls the loader: a thundering herd on the service the cache was meant to protect. *Test:* eight threads request one slow key; count loader calls. *Fix:* the first thread loads while the others wait for its result.
3. **Major: one lock held during the load.** A slow load of one key blocks the loads of every other key, so throughput collapses to one load at a time. *Fix:* hold the lock only to update the dictionaries, and load outside it.
4. **Major: `time.time()` measures a TTL.** The wall clock can jump (NTP corrections, manual changes), so entries expire early or live too long. *Fix:* `time.monotonic()`, injected for tests.
5. **Major: `self.hits += 1` outside the lock** is a read-modify-write that can lose updates under concurrency, and the dictionary reads before the lock rely on implementation details.
6. **Minor: unbounded growth.** Every distinct key stays forever, which leaks memory when keys are many or unbounded. *Fix:* a size limit with least-recently-used eviction.
7. **Minor: failures are not throttled.** A failing upstream is called on every request; consider a short negative-cache period or backoff.

</details>

<details><summary>Fixed version and tests</summary>

```python
# runnable
import threading
import time
from collections import OrderedDict
from concurrent.futures import Future


class ReferenceDataCache:
    """The loader must return immutable values; they are shared by all callers."""

    def __init__(self, loader, ttl=60.0, max_entries=1024, clock=time.monotonic):
        self._loader, self._ttl, self._max, self._clock = loader, ttl, max_entries, clock
        self._lock = threading.Lock()
        self._entries = OrderedDict()  # key -> (value, expires_at)
        self._inflight = {}  # key -> Future shared by the waiting threads
        self.hits = self.loads = 0

    def get(self, key):
        with self._lock:
            entry = self._entries.get(key)
            if entry is not None and entry[1] > self._clock():
                self._entries.move_to_end(key)
                self.hits += 1
                return entry[0]
            future = self._inflight.get(key)
            leader = future is None
            if leader:
                future = self._inflight[key] = Future()
                self.loads += 1
        if not leader:
            return future.result()
        try:
            value = self._loader(key)
        except BaseException as error:
            with self._lock:
                del self._inflight[key]
            future.set_exception(error)
            raise
        with self._lock:
            del self._inflight[key]
            self._entries[key] = (value, self._clock() + self._ttl)
            self._entries.move_to_end(key)
            while len(self._entries) > self._max:
                self._entries.popitem(last=False)
        future.set_result(value)
        return value


started, release = threading.Event(), threading.Event()
loads = []

def loader(key):
    loads.append(key)
    if key == "slow":
        started.set()
        release.wait(5)
    return (key, len(loads))

now = [0.0]
cache = ReferenceDataCache(loader, ttl=10.0, max_entries=2, clock=lambda: now[0])
results = []
workers = [threading.Thread(target=lambda: results.append(cache.get("slow"))) for _ in range(8)]
for worker in workers:
    worker.start()
assert started.wait(5)
assert cache.get("fast") == ("fast", 2)  # not blocked behind the slow load
release.set()
for worker in workers:
    worker.join(5)
assert loads.count("slow") == 1 and len(results) == 8 and len(set(results)) == 1

now[0] = 10.0
assert cache.get("slow") == ("slow", 3)  # expired entries reload
cache.get("third")  # evicts "fast", the least recently used
cache.get("fast")
assert loads.count("fast") == 2

def failing(key):
    raise ConnectionError("upstream down")

broken = ReferenceDataCache(failing)
for _ in range(2):
    try:
        broken.get("x")
    except ConnectionError:
        pass
    else:
        raise AssertionError("loader failure was hidden")
assert broken.loads == 2  # failures are not cached; the next call retries
```

</details>

**Follow-up:** add a short negative-cache period for failures; compare this design with the [Week 5 TTL cache](week-05-coding.md#7-lru-with-per-entry-ttl), which holds one lock for simplicity.

## 4. Fill recording

**Context:** a pull request records trade fills and updates account positions in a database; the job runner retries the whole batch if the process crashes.

```python
# review: fills repository
import sqlite3


def record_fills(db_path, account, fills):
    conn = sqlite3.connect(db_path)
    for fill in fills:
        conn.execute(
            f"INSERT INTO fills (fill_id, account, qty, price) "
            f"VALUES ('{fill['id']}', '{account}', {fill['qty']}, {fill['price']})"
        )
        conn.execute(
            f"UPDATE positions SET qty = qty + {fill['qty']} WHERE account = '{account}'"
        )
        conn.commit()
    conn.close()


def positions_report(db_path):
    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT * FROM positions").fetchall()
    return {row[0]: row[1] for row in rows}
```

<details><summary>Answer key: 7 issues, most severe first</summary>

1. **Blocker: SQL built with f-strings.** An account such as `x'); DROP TABLE fills; --` becomes SQL, and an ordinary name with an apostrophe breaks the statement. *Fix:* parameters (`?` placeholders) for every value.
2. **Blocker: retries double-count positions.** The runner retries the whole batch, so fills already recorded are inserted again and positions move twice. *Test:* record the same batch twice. *Fix:* make `fill_id` a primary key, insert with `ON CONFLICT DO NOTHING`, and update the position only when the insert actually happened.
3. **Blocker: a partial batch is committed.** Committing after each fill means a crash halfway leaves half the batch applied with no record of which half. *Fix:* one transaction for the batch (together with idempotency, a retry then completes it safely).
4. **Major: `UPDATE` on a missing account changes nothing.** For a new account, the fill is recorded but no position row exists, silently. *Fix:* an upsert on `positions`.
5. **Major: connections leak on errors**, and `positions_report` never closes its connection. Note that `with sqlite3.connect(...) as conn:` manages a *transaction*, not the connection's lifetime; use `contextlib.closing` or let the caller own the connection.
6. **Major: float prices** (`fill['price']` interpolated as a number). Store integer price units with a known scale.
7. **Minor: `SELECT *` with positional `row[0]`, `row[1]`** breaks when a column is added or reordered; name the columns.

</details>

<details><summary>Fixed version and tests</summary>

```python
# runnable
import sqlite3

SCHEMA = """
CREATE TABLE fills (fill_id TEXT PRIMARY KEY, account TEXT NOT NULL,
                    qty INTEGER NOT NULL, price_units INTEGER NOT NULL);
CREATE TABLE positions (account TEXT PRIMARY KEY, qty INTEGER NOT NULL);
"""


def record_fills(conn, account, fills):
    """Apply a batch atomically; replaying fills that were already applied changes nothing."""
    applied = 0
    with conn:  # one transaction: commit on success, roll back on any exception
        for fill in fills:
            inserted = conn.execute(
                "INSERT INTO fills (fill_id, account, qty, price_units) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (fill_id) DO NOTHING",
                (fill["id"], account, fill["qty"], fill["price_units"]),
            ).rowcount
            if inserted:
                conn.execute(
                    "INSERT INTO positions (account, qty) VALUES (?, ?) "
                    "ON CONFLICT (account) DO UPDATE SET qty = positions.qty + excluded.qty",
                    (account, fill["qty"]),
                )
                applied += 1
    return applied


def positions_report(conn):
    return dict(conn.execute("SELECT account, qty FROM positions ORDER BY account"))


conn = sqlite3.connect(":memory:")
conn.executescript(SCHEMA)
batch = [{"id": "f1", "qty": 10, "price_units": 10_050},
         {"id": "f2", "qty": -4, "price_units": 10_060}]
assert record_fills(conn, "acct-1", batch) == 2
assert record_fills(conn, "acct-1", batch) == 0  # the retried batch changes nothing
assert positions_report(conn) == {"acct-1": 6}

hostile = "x'); DROP TABLE fills; --"
assert record_fills(conn, hostile, [{"id": "f3", "qty": 1, "price_units": 1}]) == 1
assert positions_report(conn)[hostile] == 1  # stored as data, never executed

bad_batch = [{"id": "f4", "qty": 5, "price_units": 1}, {"id": "f5", "qty": None, "price_units": 1}]
try:
    record_fills(conn, "acct-1", bad_batch)
except sqlite3.IntegrityError:
    pass
else:
    raise AssertionError("NOT NULL violation accepted")
assert positions_report(conn)["acct-1"] == 6  # f4 was rolled back with the batch
assert conn.execute("SELECT COUNT(*) FROM fills").fetchone()[0] == 3
conn.close()
```

In production the caller owns the connection, for example `with closing(sqlite3.connect(path)) as conn:`. Across processes, the fill ID's uniqueness is what makes the retry safe; an in-memory lock would not.

</details>

**Follow-up:** a replayed fill with the same ID but a different quantity is ignored here; decide whether it should raise, and connect the answer to the [outbox and idempotency boundaries](backend-data-foundations.md#4-kafka-outbox-and-airflow-three-different-boundaries).

## Sources

- Python documentation: [default argument values](https://docs.python.org/3/tutorial/controlflow.html#default-argument-values), [`csv` and `newline=""`](https://docs.python.org/3/library/csv.html#csv.reader), [`asyncio.TaskGroup` and `asyncio.timeout`](https://docs.python.org/3/library/asyncio-task.html), [`sqlite3` transaction control](https://docs.python.org/3/library/sqlite3.html#sqlite3-controlling-transactions), [`time.monotonic`](https://docs.python.org/3/library/time.html#time.monotonic).
- SQLite: [UPSERT](https://www.sqlite.org/lang_upsert.html).
- OWASP: [SQL injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html).
