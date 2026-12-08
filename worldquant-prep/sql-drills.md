# SQL Drills — Window Functions, As-Of Joins, and Time-Series Queries

[Guide index](README.md) · [SQL foundations](backend-data-foundations.md#3-postgresql-correctness-before-index-slogans) · [pandas/NumPy drills](pandas-numpy-drills.md) · [Practice log](interview-practice.md#progress-tracker)

A data-platform interview can test SQL directly or inside a design question, and market-data SQL rewards the same habits as the platform chapters: state the row identity, the time semantics, and the tie policy before writing the query. Every query below runs in the documentation harness against these practice tables, and a randomized plain-Python oracle checks it on fresh data.

## In 60 seconds

- **Ask three questions before typing:** what makes a row unique, what each timestamp means (and whether a cutoff is inclusive), and how ties should be handled.
- **Filter, then rank:** apply a cutoff in `WHERE` before `ROW_NUMBER()`. Ranking first and filtering afterwards silently drops observations.
- **Name the frame:** with `ORDER BY`, the default frame includes *peers* (rows with an equal sort key). For per-row running totals, write `ROWS` and add a unique tiebreaker.
- **The previous row is not the previous day:** `LAG()` returns the previous row; check the gap explicitly.
- **As-of joins look backward only:** take the latest quote at or before the trade, never the "nearest" one, which can look into the future.
- **Two shapes solve most puzzles:** "value minus `ROW_NUMBER()`" groups consecutive values into islands; a "running `SUM` of a start flag" numbers sessions.

**Do not confuse**

| Pair | Difference |
|---|---|
| `ROW_NUMBER` vs `RANK` vs `DENSE_RANK` | Ties get 1, 2, 3 (arbitrary unless you add a tiebreaker) vs 1, 1, 3 (gap after ties) vs 1, 1, 2 (no gap) |
| `WHERE` vs filtering a window result | `WHERE` runs before window functions; filter a window result in an outer query (or `QUALIFY` where the engine supports it) |
| `ROWS` vs `RANGE` frame | A count of physical rows vs every row whose sort value is within the range, including peers |
| `NOT IN` vs `NOT EXISTS` | `NOT IN` returns no rows if the subquery yields a `NULL`; `NOT EXISTS` behaves as expected |
| `COUNT(*)` vs `COUNT(col)` | All rows vs non-`NULL` values of `col` |
| `LAST_VALUE` with the default frame | With `ORDER BY`, the default `RANGE` frame ends at the current row's last peer, so it returns the current row's value only when the sort key is unique; extend the frame to `UNBOUNDED FOLLOWING` to get the partition's last value |

**Priority:** Must — Drills 1, 2, 3, 6, 7 · Should — 4, 5, 8 · Later — the follow-ups

> **Say this in the interview:** "Before I write it: is a row unique by trade ID or by instrument and timestamp, is the cutoff inclusive, and how should ties be handled?"

## How to practise

Spend about 15 minutes per drill. Read the task and the expected output, write the query in a blank editor, run it, and only then open the solution. Redo any drill you missed after three days.

To run a query, paste the setup block below into the `sqlite3` command-line shell, or call `sqlite3.connect(":memory:").executescript(setup)` in Python, then pass `{"cutoff": 100}` as parameters for Drill 1. The queries use standard window syntax that also runs in PostgreSQL. The `:cutoff` placeholder is SQLite's named style; PostgreSQL drivers use `%(cutoff)s` (psycopg) or `$1` (asyncpg), so substitute that or a literal. Integer `/` truncates in both engines; MySQL needs `DIV`.

## Practice tables

Prices are integer cents and `ts` is seconds since the session opened. `day` is a trading-day number from an exchange calendar, so day 4 missing means a missing session, not a weekend.

```sql
-- fixture: practice tables
CREATE TABLE trades (
    trade_id   INTEGER PRIMARY KEY,
    instrument TEXT    NOT NULL,
    ts         INTEGER NOT NULL CHECK (ts >= 0),
    price      INTEGER NOT NULL,
    qty        INTEGER NOT NULL CHECK (qty > 0)
);
CREATE TABLE quotes (
    instrument TEXT    NOT NULL,
    ts         INTEGER NOT NULL,
    bid        INTEGER NOT NULL,
    ask        INTEGER NOT NULL,
    PRIMARY KEY (instrument, ts)
);
CREATE TABLE revisions (
    obs_id       TEXT    NOT NULL,  -- one logical observation, possibly revised
    instrument   TEXT    NOT NULL,
    value        INTEGER NOT NULL,
    available_at INTEGER NOT NULL,  -- when this revision became visible
    revision_seq INTEGER NOT NULL,
    PRIMARY KEY (obs_id, revision_seq)
);
CREATE TABLE daily_closes (
    instrument TEXT    NOT NULL,
    day        INTEGER NOT NULL,
    close      INTEGER NOT NULL,
    PRIMARY KEY (instrument, day)
);
INSERT INTO trades VALUES
    (1, 'A',  10, 10000,  5), (2, 'A',  10, 10010,  3), (3, 'A',  45, 10020, 4),
    (4, 'A',  70,  9990,  2), (5, 'A', 130, 10030,  4),
    (6, 'B',   5,  5000, 10), (7, 'B',  20,  5010, 10), (8, 'B',  95,  4990, 1),
    (9, 'B', 100,  5000,  7);
INSERT INTO quotes VALUES
    ('A',   0,  9995, 10005), ('A',  10, 10000, 10010), ('A',  60,  9985,  9995),
    ('A', 200, 10020, 10040), ('B',  10,  4995,  5005), ('B',  90,  4985,  4995);
INSERT INTO revisions VALUES
    ('A-d1', 'A', 100,  50, 1), ('A-d1', 'A', 101,  90, 2), ('A-d1', 'A', 102, 150, 3),
    ('A-d2', 'A', 200, 120, 1),
    ('B-d1', 'B', 300,  80, 1), ('B-d1', 'B', 305,  80, 2),
    ('B-d2', 'B', 410,  60, 2), ('B-d2', 'B', 400,  95, 1);  -- revision 1 backfilled late
INSERT INTO daily_closes VALUES
    ('A', 1, 100), ('A', 2, 102), ('A', 3, 101), ('A', 5, 105), ('A', 6, 104), ('A', 9, 110),
    ('B', 2, 50), ('B', 3, 51), ('B', 4, 49);
```

The data is small but deliberate: trades 1 and 2 share a timestamp, quantities tie, one revision arrives after the cutoff, `B-d2`'s revision 1 arrives after its revision 2, trade 6 precedes the first `B` quote, and `A` skips trading days 4, 7, and 8.

## 1. Latest revision visible at a cutoff

**Task:** for each observation, return the revision a researcher could see at `:cutoff`: the highest `revision_seq` among revisions with `available_at` at or before the cutoff. Arrival order does not decide: a late backfill of an older revision must not replace a newer one (the rule from [Week 3](week-03-ingestion-correctness.md)). Omit observations with nothing visible yet.

**Ask first:** is the cutoff inclusive? Can an older revision arrive after a newer one, and is `revision_seq` trustworthy?

**Expected at cutoff 100:**

| obs_id | instrument | value | revision_seq |
|---|---|---:|---:|
| A-d1 | A | 101 | 2 |
| B-d1 | B | 305 | 2 |
| B-d2 | B | 410 | 2 |

<details><summary>Solution</summary>

```sql
-- drill: latest_revision
WITH visible AS (
    SELECT obs_id, instrument, value, revision_seq,
           ROW_NUMBER() OVER (
               PARTITION BY obs_id
               ORDER BY revision_seq DESC
           ) AS pick
    FROM revisions
    WHERE available_at <= :cutoff
)
SELECT obs_id, instrument, value, revision_seq
FROM visible
WHERE pick = 1
ORDER BY obs_id;
```

**Why it works:** the cutoff removes invisible revisions first, so `ROW_NUMBER()` ranks only what the researcher could have seen.

**Trap:** ranking all revisions and then filtering `pick = 1 AND available_at <= :cutoff` drops `A-d1`. `A-d1`'s latest revision (available at 150) wins the ranking and is then discarded, so the visible revision 2 disappears with it. Ordering by `available_at DESC` instead returns `B-d2`'s stale revision 1, because it arrived last.

</details>

**Follow-up:** return the full history as of the cutoff for one observation; add a `cancelled` flag that hides an observation entirely.

## 2. Top N per group, with ties

**Task:** return the two largest trades by quantity for each instrument. If trades tie at the cut, keep all of them, so the result can exceed two rows per instrument.

**Ask first:** two rows exactly, or the top two *quantities*, or everything ranked first or second?

**Expected:**

| instrument | trade_id | qty | qty_rank |
|---|---:|---:|---:|
| A | 1 | 5 | 1 |
| A | 3 | 4 | 2 |
| A | 5 | 4 | 2 |
| B | 6 | 10 | 1 |
| B | 7 | 10 | 1 |

<details><summary>Solution</summary>

```sql
-- drill: top_trades
WITH ranked AS (
    SELECT instrument, trade_id, qty,
           RANK() OVER (PARTITION BY instrument ORDER BY qty DESC) AS qty_rank
    FROM trades
)
SELECT instrument, trade_id, qty, qty_rank
FROM ranked
WHERE qty_rank <= 2
ORDER BY instrument, qty_rank, trade_id;
```

**Why it works:** `RANK()` gives tied rows the same rank and skips the next one. In `B`, trades 6 and 7 tie at rank 1, so trade 9 is rank 3 and excluded.

**Trap:** `ROW_NUMBER()` returns exactly two rows but picks arbitrarily between tied trades unless you add a tiebreaker such as `trade_id`. `DENSE_RANK() <= 2` would also return trade 9 (quantity 7) because it ranks distinct quantities.

</details>

**Follow-up:** "top two distinct quantities" (`DENSE_RANK`); "exactly two rows, earliest trade wins ties" (`ROW_NUMBER` ordered by `qty DESC, trade_id`).

## 3. Running totals: `ROWS` versus the default frame

**Task:** for each trade, show the instrument's cumulative quantity up to and including that trade, and the quantity over the last three trades, in `(ts, trade_id)` order.

**Ask first:** when two trades share a timestamp, which one comes first?

**Expected:**

| instrument | trade_id | ts | qty | cumulative_qty | last3_qty |
|---|---:|---:|---:|---:|---:|
| A | 1 | 10 | 5 | 5 | 5 |
| A | 2 | 10 | 3 | 8 | 8 |
| A | 3 | 45 | 4 | 12 | 12 |
| A | 4 | 70 | 2 | 14 | 9 |
| A | 5 | 130 | 4 | 18 | 10 |
| B | 6 | 5 | 10 | 10 | 10 |
| B | 7 | 20 | 10 | 20 | 20 |
| B | 8 | 95 | 1 | 21 | 21 |
| B | 9 | 100 | 7 | 28 | 18 |

<details><summary>Solution</summary>

```sql
-- drill: running_volume
SELECT instrument, trade_id, ts, qty,
       SUM(qty) OVER (
           PARTITION BY instrument ORDER BY ts, trade_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS cumulative_qty,
       SUM(qty) OVER (
           PARTITION BY instrument ORDER BY ts, trade_id
           ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
       ) AS last3_qty
FROM trades
ORDER BY instrument, ts, trade_id;
```

**Why it works:** `ROWS` counts physical rows, and `trade_id` makes the order unique, so every row gets its own running total.

**Trap:** `SUM(qty) OVER (PARTITION BY instrument ORDER BY ts)` uses the default `RANGE ... CURRENT ROW` frame, which includes peers. Trades 1 and 2 (both at `ts = 10`) would both show 8.

</details>

**Follow-up:** a trailing 60-second volume per trade, using `ORDER BY ts RANGE BETWEEN 59 PRECEDING AND CURRENT ROW`. A value offset needs a single numeric sort key, and here including peers is exactly what you want.

## 4. One-minute OHLCV bars

**Task:** build one-minute bars per instrument: open (first trade), high, low, close (last trade), and volume. A bar starts at `ts / 60 * 60`. Use `trade_id` to order trades with the same timestamp.

**Ask first:** are empty minutes required as rows? Which trade is "first" when timestamps tie?

**Expected:**

| instrument | bar_start | open | high | low | close | volume |
|---|---:|---:|---:|---:|---:|---:|
| A | 0 | 10000 | 10020 | 10000 | 10020 | 12 |
| A | 60 | 9990 | 9990 | 9990 | 9990 | 2 |
| A | 120 | 10030 | 10030 | 10030 | 10030 | 4 |
| B | 0 | 5000 | 5010 | 5000 | 5010 | 20 |
| B | 60 | 4990 | 5000 | 4990 | 5000 | 8 |

<details><summary>Solution</summary>

```sql
-- drill: minute_bars
WITH ranked AS (
    SELECT instrument, ts / 60 * 60 AS bar_start, price, qty,
           ROW_NUMBER() OVER (
               PARTITION BY instrument, ts / 60 ORDER BY ts, trade_id
           ) AS from_open,
           ROW_NUMBER() OVER (
               PARTITION BY instrument, ts / 60 ORDER BY ts DESC, trade_id DESC
           ) AS from_close
    FROM trades
)
SELECT instrument, bar_start,
       MAX(CASE WHEN from_open = 1 THEN price END)  AS open,
       MAX(price)                                   AS high,
       MIN(price)                                   AS low,
       MAX(CASE WHEN from_close = 1 THEN price END) AS close,
       SUM(qty)                                     AS volume
FROM ranked
GROUP BY instrument, bar_start
ORDER BY instrument, bar_start;
```

**Why it works:** two `ROW_NUMBER()` passes mark the first and last trade in each bucket; conditional aggregation picks their prices while `MAX`/`MIN`/`SUM` handle the rest in one `GROUP BY`.

**Trap:** `LAST_VALUE(price) OVER (... ORDER BY ts, trade_id)` returns the *current* row's price, because the default frame stops at the current row. Integer division also assumes `ts >= 0`; negative values truncate toward zero and land in the wrong bucket.

</details>

**Follow-up:** emit empty bars by joining to a generated minute calendar (a recursive CTE, or `generate_series` in PostgreSQL); add VWAP as `SUM(price * qty) / SUM(qty)` and decide the rounding.

## 5. Gaps and islands: consecutive trading days

**Task:** for each instrument, list each run of consecutive trading days that have a close: first day, last day, and length.

**Ask first:** are days already trading-session numbers, or calendar dates that need a session calendar first?

**Expected:**

| instrument | first_day | last_day | days |
|---|---:|---:|---:|
| A | 1 | 3 | 3 |
| A | 5 | 6 | 2 |
| A | 9 | 9 | 1 |
| B | 2 | 4 | 3 |

<details><summary>Solution</summary>

```sql
-- drill: trading_islands
WITH numbered AS (
    SELECT instrument, day,
           day - ROW_NUMBER() OVER (PARTITION BY instrument ORDER BY day) AS island
    FROM daily_closes
)
SELECT instrument, MIN(day) AS first_day, MAX(day) AS last_day, COUNT(*) AS days
FROM numbered
GROUP BY instrument, island
ORDER BY instrument, first_day;
```

**Why it works:** within a run of consecutive days, `day` and `ROW_NUMBER()` both rise by one, so their difference is constant. Each gap changes the difference, which starts a new island.

**Trap:** this needs one row per `(instrument, day)`; duplicates break the arithmetic, so deduplicate first. With calendar dates, map each date to a session index from the exchange calendar, or weekends become false gaps.

</details>

**Follow-up:** list the *gaps* instead: `LAG(day)` and keep rows where `day - previous_day > 1`.

## 6. As-of join: the latest quote at or before each trade

**Task:** for every trade, attach the latest quote for the same instrument with `quote.ts <= trade.ts`, and report how old that quote is. Keep trades with no earlier quote.

**Ask first:** does a quote at exactly the trade time count? Is there a maximum acceptable quote age?

**Expected:**

| trade_id | instrument | ts | bid | ask | quote_age |
|---:|---|---:|---:|---:|---:|
| 1 | A | 10 | 10000 | 10010 | 0 |
| 2 | A | 10 | 10000 | 10010 | 0 |
| 3 | A | 45 | 10000 | 10010 | 35 |
| 4 | A | 70 | 9985 | 9995 | 10 |
| 5 | A | 130 | 9985 | 9995 | 70 |
| 6 | B | 5 | NULL | NULL | NULL |
| 7 | B | 20 | 4995 | 5005 | 10 |
| 8 | B | 95 | 4985 | 4995 | 5 |
| 9 | B | 100 | 4985 | 4995 | 10 |

<details><summary>Solution</summary>

```sql
-- drill: asof_quotes
SELECT t.trade_id, t.instrument, t.ts, q.bid, q.ask, t.ts - q.ts AS quote_age
FROM trades AS t
LEFT JOIN quotes AS q
       ON q.instrument = t.instrument
      AND q.ts = (SELECT MAX(q2.ts)
                  FROM quotes AS q2
                  WHERE q2.instrument = t.instrument AND q2.ts <= t.ts)
ORDER BY t.trade_id;
```

**Why it works:** the correlated subquery finds the latest eligible quote time, and the `(instrument, ts)` primary key makes the join return exactly one quote. With that index, each lookup is a seek rather than a scan. `LEFT JOIN` keeps trade 6, which has no earlier quote.

**Trap:** choosing the *nearest* quote looks ahead. Trade 6 would take the quote at `ts = 10` and trade 3 the one at 60, neither of which existed when they traded. Using `<` instead of `<=` silently drops the exact-time quote for trades 1 and 2.

</details>

**Follow-up:** treat quotes older than 30 seconds as missing (`CASE WHEN t.ts - q.ts <= 30 ...`); name the engine features that do this natively: `ASOF JOIN` in DuckDB and `pandas.merge_asof` (see [pandas drill 4](pandas-numpy-drills.md#4-as-of-join-trades-to-quotes-without-look-ahead)).

## 7. Day-over-day change with an explicit gap policy

**Task:** for each instrument and day, show the close and the change from the previous trading day. If the previous trading day is missing, the change is `NULL`.

**Ask first:** after a missing session, should the change compare with the last available close or be unknown?

**Expected:**

| instrument | day | close | change |
|---|---:|---:|---:|
| A | 1 | 100 | NULL |
| A | 2 | 102 | 2 |
| A | 3 | 101 | -1 |
| A | 5 | 105 | NULL |
| A | 6 | 104 | -1 |
| A | 9 | 110 | NULL |
| B | 2 | 50 | NULL |
| B | 3 | 51 | 1 |
| B | 4 | 49 | -2 |

<details><summary>Solution</summary>

```sql
-- drill: daily_change
SELECT instrument, day, close,
       CASE WHEN LAG(day) OVER w = day - 1
            THEN close - LAG(close) OVER w
       END AS change
FROM daily_closes
WINDOW w AS (PARTITION BY instrument ORDER BY day)
ORDER BY instrument, day;
```

**Why it works:** `LAG(day)` exposes the gap, and the `CASE` returns a change only when the previous row is the previous session. A `CASE` without `ELSE` yields `NULL`, and so does the first row because `LAG` returns `NULL` there.

**Trap:** `close - LAG(close) OVER w` alone reports `A` day 5 as `+4`, a two-session move presented as one day. Without `PARTITION BY`, `B`'s first day would also be compared with `A`'s last close.

</details>

**Follow-up:** return a percentage in basis points with integer arithmetic, and state how you round and handle a zero previous close.

## 8. Sessionization: bursts of trading activity

**Task:** split each instrument's trades into bursts: a new burst starts when more than 30 seconds pass since the previous trade. Report each burst's number, first and last timestamps, and trade count.

**Ask first:** is a gap of exactly 30 seconds the same burst? How are simultaneous trades ordered?

**Expected:**

| instrument | burst | start_ts | end_ts | trades |
|---|---:|---:|---:|---:|
| A | 1 | 10 | 10 | 2 |
| A | 2 | 45 | 70 | 2 |
| A | 3 | 130 | 130 | 1 |
| B | 1 | 5 | 20 | 2 |
| B | 2 | 95 | 100 | 2 |

<details><summary>Solution</summary>

```sql
-- drill: trade_bursts
WITH flagged AS (
    SELECT instrument, trade_id, ts,
           CASE WHEN ts - LAG(ts) OVER (PARTITION BY instrument ORDER BY ts, trade_id) <= 30
                THEN 0 ELSE 1
           END AS starts_burst
    FROM trades
),
numbered AS (
    SELECT instrument, ts,
           SUM(starts_burst) OVER (
               PARTITION BY instrument ORDER BY ts, trade_id
               ROWS UNBOUNDED PRECEDING
           ) AS burst
    FROM flagged
)
SELECT instrument, burst, MIN(ts) AS start_ts, MAX(ts) AS end_ts, COUNT(*) AS trades
FROM numbered
GROUP BY instrument, burst
ORDER BY instrument, burst;
```

**Why it works:** mark each row that starts a burst with 1, then a running `SUM` of the marks numbers the bursts. The first trade has no previous row, so `ts - NULL` is `NULL`, the comparison is not true, and the `ELSE 1` starts burst 1.

**Trap:** window functions cannot be nested, so the flag needs its own CTE before it is summed. Writing the test the other way round, `CASE WHEN ts - LAG(ts) ... > 30 THEN 1 ELSE 0 END`, flags the first row 0 because its comparison is `NULL`, so the first burst is numbered 0.

</details>

**Follow-up:** the same pattern sessionizes user activity, groups consecutive job failures, and detects quote outages longer than a threshold.

## Sources

- SQLite: [window functions](https://www.sqlite.org/windowfunctions.html), including frame defaults and the `WINDOW` clause; [UPSERT](https://www.sqlite.org/lang_upsert.html) for the [code-review drills](code-review-drills.md).
- PostgreSQL: [window function tutorial](https://www.postgresql.org/docs/current/tutorial-window.html) and [window function calls](https://www.postgresql.org/docs/current/sql-expressions.html#SYNTAX-WINDOW-FUNCTIONS), which define frames and peers.
- DuckDB: [`ASOF JOIN`](https://duckdb.org/docs/stable/guides/sql_features/asof_join.html).
