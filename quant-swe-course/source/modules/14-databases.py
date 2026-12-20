MODULE = {
    "id": "14-databases",
    "lede": "Write SQL that gives the right rows, read a query plan to see why it is slow, and choose transactions and constraints that keep data correct under concurrency.",
    "diagram": {
        "alt": "A line chart: rows read by a full table scan grow with table size, while an index lookup stays at a few pages.",
        "figcaption": "A scan reads every row, so it slows down as the table grows each month. A B-tree index lookup reads a few pages whatever the table size, as long as the query can use it.",
        "spec": {
            "archetype": "curve",
            "title": "Scan versus index as the table grows",
            "xlabel": "rows in the table",
            "ylabel": "rows read per query",
            "shape": "line",
            "points": [
                {"x": 0.2, "y": 0.2, "label": "1M rows: scan reads 1M"},
                {"x": 0.8, "y": 0.8, "label": "100M rows: scan reads 100M"},
                {"x": 0.8, "y": 0.06, "label": "index: about 4 pages"},
            ],
            "caption": "WHERE date(event_time) = ... cannot use an index on event_time; a range on event_time can.",
        },
    },
    "example": (
        "Suppose a dashboard runs <code>SELECT * FROM fills WHERE date(event_time) = '2024-05-06' AND account = 'A17'</code>. It took 50 ms when the "
        "table was new, and a year later it takes 9 seconds. The table grew from 2 million to 400 million rows, and wrapping the column in "
        "<code>date()</code> stopped the database from using its index, so every query reads every row."
    ),
    "metaphor": (
        "An index is like the index at the back of a textbook. To find every page that mentions \"spread\", you look up the word and jump straight "
        "to pages 41 and 212 instead of reading the whole book. But if you ask for \"every page where the third word starts with s\", the index cannot "
        "help, because it was built on whole words, and you are back to reading every page."
    ),
    "test": (
        "Change one condition: rewrite the filter as <code>event_time &gt;= '2024-05-06' AND event_time &lt; '2024-05-07'</code> with an index on "
        "<code>(account, event_time)</code>. Predict how many rows the query reads now, and what happens if the index is on "
        "<code>(event_time, account)</code> instead."
    ),
    "grid": [
        ("Why does the same query get slower every month?",
         ["The table grows, and a query that scans reads every new row.",
          "A query that uses an index reads about the same each time."]),
        ("SQL says what you want; the database's plan decides how to get it.",
         ["An index lets the plan jump to matching rows.",
          "A transaction groups changes so they all happen or none do."]),
        ("Tables, keys, indexes, query plans, transactions, and isolation levels.",
         ["A unique constraint makes the database refuse duplicate keys.",
          "An isolation level says what concurrent transactions can see."]),
        ("A B-tree lookup reads about log base f of n pages, for fan-out f.",
         ["With f = 500 and n = 100 million, that is about 3 to 4 pages.",
          "A full scan reads all n rows, here 100 million."]),
        ("A filter on <code>date(event_time)</code> against a range on event_time.",
         ["The function call hides the column from the index.",
          "The range keeps the index usable and reads one day."]),
        ("Indexes cost writes and space, and plans change with data.",
         ["Every insert must also update every index on the table.",
          "Stale statistics can make the planner choose a scan by mistake."]),
    ],
    "teach_back": (
        "A database stores rows and lets you ask for them in SQL, and it decides how to fetch them with a query plan. With the right index, it jumps "
        "straight to matching rows, reading three or four pages even in a table of 100 million rows. Without one, or with a filter like date(event_time) "
        "that hides the column from the index, it reads every row, and the query slows down as the table grows. Transactions bundle changes so they "
        "happen together, and unique constraints make the database itself refuse duplicates. Indexes are not free, though: every insert pays to update them, "
        "so a write-heavy table with ten indexes can become slow to load."
    ),
    "core": [
        ("SQL that returns the right rows", """
A join on a key that is not unique multiplies rows. Join 1,000 fills to a prices table that holds two rows per stock per day, one raw and one
adjusted, and you get 2,000 rows, and every sum doubles. Before joining, say what makes each side unique and check it with
<code>SELECT key, COUNT(*) ... GROUP BY key HAVING COUNT(*) &gt; 1</code>.

<code>NULL</code> needs care too. <code>NULL = NULL</code> is not true, so rows with a <code>NULL</code> key never match a join. And
<code>WHERE id NOT IN (SELECT id FROM t)</code> returns no rows at all if the subquery contains a single <code>NULL</code>; use
<code>NOT EXISTS</code> instead. For "latest row per key", use a window function:
<code>ROW_NUMBER() OVER (PARTITION BY obs_id ORDER BY revision DESC)</code> and keep rank 1.
"""),
        ("Indexes and query plans", """
A B-tree index keeps keys sorted in a tree whose nodes hold hundreds of keys each, so even 100 million keys need a tree only 3 or 4 levels deep.
A lookup reads one page per level. <code>EXPLAIN ANALYZE</code> shows the plan the database chose and how many rows each step read, which is the first
thing to look at for a slow query.

An index helps only when the query can use it. Wrapping the column in a function, as in <code>date(event_time)</code>, or comparing it with a different
type, hides it. Rewrite as a half-open range on the raw column. Column order in a composite index matters: an index on <code>(account, event_time)</code>
serves "one account, a time range" well, because all rows for an account sit together in time order. An index on <code>(event_time, account)</code> serves
"everything in a time range" well and makes the one-account query scan the whole day.
"""),
        ("Transactions, isolation, and constraints", """
A transaction makes several changes atomic: insert a fill and update the position together, or neither. If the process dies halfway, the database rolls
the transaction back. The isolation level says how concurrent transactions interact. Read Committed, the default in PostgreSQL, takes a fresh snapshot for
each statement. Repeatable Read keeps one snapshot for the whole transaction. Serializable makes the result match some one-at-a-time order, and aborts a
transaction when it cannot, so your code must retry it.

Constraints put rules where every writer must obey them. A unique constraint on <code>(venue, exec_id)</code> lets a retried load insert with
<code>ON CONFLICT DO NOTHING</code> and change nothing the second time. Two transactions that each check a rule and then write different rows can still
break the rule together. That is write skew, and only Serializable or an explicit lock prevents it. So decide which rules the database enforces and which your code does,
and prefer the database for anything money depends on.
"""),
    ],
    "small_case": """
A fills table has 400 million rows over about 1,000 trading days, so about 400,000 rows a day. One account trades about 2,000 times a day.

Query A: <code>WHERE date(event_time) = '2024-05-06' AND account = 'A17'</code>. The function hides <code>event_time</code>, so the plan scans all 400 million rows
and keeps 2,000.

Query B: <code>WHERE account = 'A17' AND event_time &gt;= '2024-05-06' AND event_time &lt; '2024-05-07'</code> with an index on <code>(account, event_time)</code>.
The plan descends the tree in about 4 page reads, then reads the 2,000 matching entries in order. That is about 200,000 times fewer rows than query A.

With the index on <code>(event_time, account)</code> instead, the plan finds the day in 4 reads but must then step through all 400,000 entries for that day to
pick out account A17, about 200 times the work of the right column order.
""",
    "campus": (
        "A risk report that lists each account's fills for the day has slowed from under a second to 40 seconds over a year, and the on-call engineer wants to "
        "add hardware. You run <code>EXPLAIN ANALYZE</code> and see a sequential scan over 380 million rows caused by <code>date(event_time)</code> in the filter. "
        "Rewriting it as a range and adding an index on <code>(account, event_time)</code> brings it back to 30 milliseconds."
    ),
    "boundary": (
        "Row-store databases like PostgreSQL fit transactions and point lookups. Research queries that scan billions of rows across a few columns belong in "
        "columnar storage, covered in the next module, where indexes matter less and file layout matters more."
    ),
    "trap": """
The tempting belief is that adding an index makes a slow query fast. It is tempting because indexes are the textbook answer, and creating one takes a
single statement.

Query A in the small case shows the gap. An index on <code>event_time</code> exists, and the query still scans 400 million rows, because the filter applies
<code>date()</code> to the column. And an index with the columns in the wrong order helps only partly, reading 400,000 entries instead of 2,000.

The repair is to read the plan before and after: run <code>EXPLAIN ANALYZE</code>, confirm the index is used and the rows read drop, and write both numbers
in the change. If the plan still scans, rewrite the predicate or the column order instead of adding another index.
""",
    "moves": [
        ("decide-what-is-unique",
         "Decide what makes a record unique before you design a table. For fills it is venue plus execution id; put a unique constraint on exactly that, and "
         "a retried load becomes harmless. The same question, asked of both sides, prevents joins that multiply rows."),
        ("measure-before-tuning",
         "Measure with the plan before you tune. <code>EXPLAIN ANALYZE</code> on the slow report showed a sequential scan over 380 million rows, which pointed at "
         "the predicate, not the hardware."),
    ],
    "recall": [
        "Why does <code>WHERE date(event_time) = ...</code> stop an index on event_time from being used?",
        "Why does the column order in a composite index matter for a one-account query?",
        "What does a unique constraint on (venue, exec_id) let a retried load do?",
    ],
    "show": (
        "In SQLite or PostgreSQL, create a table of one million fake fills, time a one-account one-day query with no index, with an index in each column order, "
        "and with the date() filter. Record the rows read from the plan and the time for each, and explain the differences."
    ),
    "practice": {
        "worked": """
Find the latest revision of each observation visible at 10:00:

<pre><code>SELECT obs_id, value FROM (
  SELECT obs_id, value,
         ROW_NUMBER() OVER (PARTITION BY obs_id ORDER BY revision DESC) AS rn
  FROM revisions
  WHERE available_at &lt;= '2024-05-06 10:00'
) t WHERE rn = 1;</code></pre>

The filter runs before ranking, so a revision published at 10:05 never wins. Filtering after ranking would let that late revision take rank 1 and then
be thrown away, which drops the observation entirely.
""",
        "faded": {
            "prompt": """
Two transactions run at Read Committed. Each checks that at least one approver is on duty for a desk, sees two, and removes a different approver. Both commit.
Say what rule broke and name the isolation level or lock that would stop it.
""",
            "solution": """
Each saw two approvers and removed one, so together they left zero, breaking "at least one approver". This is write skew. Serializable isolation would abort
one transaction, which your code must retry, and <code>SELECT ... FOR UPDATE</code> on the approvers' rows would make the second transaction wait for the first.
""",
        },
        "independent": {
            "prompt": """
<code>SELECT COUNT(*) FROM orders o JOIN prices p ON o.symbol = p.symbol AND o.trade_date = p.trade_date</code> returns twice the number of orders. Give the
likely cause and the query you would run to prove it.
""",
            "model": """
The prices table has more than one row per symbol and date, for example a raw and an adjusted price. Prove it with
<code>SELECT symbol, trade_date, COUNT(*) FROM prices GROUP BY 1, 2 HAVING COUNT(*) &gt; 1</code>. Then join on the full unique key, such as adding
<code>p.price_type = 'raw'</code>. A good answer checks uniqueness of the join key on both sides.
""",
        },
        "transfer": {
            "prompt": """
A key-value store like Redis has no SQL, no joins, and no multi-key transactions by default. Which ideas from this module still apply when you design keys
for it?
""",
            "model": """
Uniqueness still decides correctness: the key must name exactly one thing, such as <code>pos:{account}:{symbol}</code>. Access patterns still decide layout:
store data under the key you will look it up by, the same way index column order follows the query. Atomicity needs explicit tools, such as a Lua script or
MULTI, instead of a transaction you get for free.
""",
        },
    },
    "quizzes": [
        {
            "q": "A query filters on <code>date(event_time) = '2024-05-06'</code> and scans the whole table despite an index on event_time. Why?",
            "options": [
                "The function hides the column from the index, so the plan cannot jump to one day.",
                "The index holds timestamps, so it only answers equality on an exact timestamp value.",
                "The table has too many rows, so the planner always scans tables above 100 million.",
            ],
            "correct": 0,
            "explain": "An index on event_time is sorted by the raw values, and the query asks about date(event_time), which the index does not store. A range on the raw column can use it. B-tree indexes answer ranges, and the planner chooses scans from costs, not a size cut-off.",
        },
        {
            "q": "For \"one account's fills in a time range\", why is an index on (account, event_time) better than (event_time, account)?",
            "options": [
                "Rows for one account sit together in time order, so the range is read in one stretch.",
                "Indexes are always faster when the column with fewer distinct values comes second.",
                "The database can only use the first column of an index, so it must be the filter.",
            ],
            "correct": 0,
            "explain": "With account first, the index groups each account's entries by time, so the query reads only its 2,000 entries. With time first, it must step through every account's entries for the day. Databases can use later index columns, and no rule about distinct counts decides column order on its own.",
        },
        {
            "q": "<code>WHERE id NOT IN (SELECT id FROM t)</code> returns no rows, though many ids should qualify. What is the likely cause?",
            "options": [
                "The subquery returns a NULL, which makes every NOT IN comparison unknown.",
                "The subquery returns too many rows, so the database stops and returns nothing.",
                "NOT IN only works on integer ids, so text ids make the whole filter false.",
            ],
            "correct": 0,
            "explain": "x NOT IN (..., NULL) can never be true, because x <> NULL is unknown, so every row is filtered out. NOT EXISTS does not have this problem. Subquery size and id type do not cause it.",
        },
        {
            "q": "A nightly job inserts fills, and a retry after a crash inserts some of them again. Which fix belongs in the database?",
            "options": [
                "A unique constraint on (venue, exec_id) with ON CONFLICT DO NOTHING on insert.",
                "A larger connection pool, so the retry finishes before the crash can repeat.",
                "A trigger that deletes all of the day's fills before every load starts again.",
            ],
            "correct": 0,
            "explain": "The constraint states the identity of a fill, and the database then refuses the second copy whatever the code does. A bigger pool changes nothing about duplicates. Deleting before load opens a window where readers see no fills at all.",
        },
        {
            "q": "Two Read Committed transactions each see two approvers on duty and each remove a different one. What went wrong?",
            "options": [
                "Write skew: each read a state the other then changed, so together they broke the rule.",
                "A dirty read: each saw the other's uncommitted delete before it had been committed.",
                "A deadlock: each waited for the other's lock, so the database removed both of them.",
            ],
            "correct": 0,
            "explain": "Both read committed data, and neither saw the other's change, so each delete looked safe alone. Read Committed prevents dirty reads, and a deadlock would abort a transaction rather than let both commit. Serializable or a row lock prevents the skew.",
        },
        {
            "q": "Why can adding a tenth index to a busy fills table slow the nightly load?",
            "options": [
                "Each insert must update every index, so writes do about ten index updates per row.",
                "Each index locks the whole table, so only one insert can run at any one time.",
                "Each index doubles the table's size, so disks fill and inserts start to fail.",
            ],
            "correct": 0,
            "explain": "Indexes are kept in sync on every write, so their cost grows with their number. Inserts take row-level locks, not table locks, in PostgreSQL. An index takes space, but far less than doubling the table each time.",
        },
    ],
    "build": {
        "goal": "A SQLite experiment that measures a query with no index, with each column order, and with a function in the filter, plus an idempotent loader.",
        "steps": [
            "Create a fills table with one million rows across 200 accounts and 250 days, using Python's sqlite3 module.",
            "Time the one-account one-day query four ways: no index, index on (account, event_time), index on (event_time, account), and with date().",
            "Record the plan for each with <code>EXPLAIN QUERY PLAN</code> and note which uses the index.",
            "Add a unique constraint on (venue, exec_id), load the same 10,000 fills twice with INSERT OR IGNORE, and assert the count is 10,000.",
        ],
        "check": "your table of four timings shows the (account, event_time) index fastest, the plan for date() shows a scan, and the double load leaves exactly 10,000 rows.",
        "stretch": "write the latest-revision window query from practice and test it against a Python loop over the same rows.",
        "mine": (
            "Pick one slow query from your work or a project. Run EXPLAIN ANALYZE, write the rows read and the time, change one thing, and record the new numbers. "
            "If you have no slow query, pick the most frequent one and check that it uses an index."
        ),
        "rubric": [
            ("Plans back every claim", "Each timing comes with its query plan."),
            ("Column order is tested", "Both orders are timed and the difference is explained."),
            ("The loader is idempotent", "Loading twice leaves the count unchanged, by constraint, not by code."),
            ("Your query note has numbers", "It states rows read and time before and after one change."),
        ],
        "threshold": "all four rows pass.",
        "weak": "adding an index and reporting that the query \"seems faster\", with no plan and no measurement.",
        "repair": "if the index does not change the plan, check the predicate for a function call or a type mismatch and rewrite it as a range on the raw column.",
    },
    "glossary": [
        ("Index", "A sorted structure, usually a B-tree, that lets a database find matching rows without reading the whole table."),
        ("Query plan", "The steps a database chooses to answer a query, shown by EXPLAIN."),
        ("Transaction", "A group of database changes that all succeed or all fail together."),
        ("Isolation level", "The rule for what one transaction can see of others running at the same time."),
        ("Unique constraint", "A database rule that refuses a second row with the same key."),
        ("Write skew", "Two transactions that each check a rule, change different rows, and together break the rule."),
        ("Clustered index", "An index that stores the table's rows in key order, as InnoDB does with every primary key."),
        ("Covering index", "An index that holds every column a query needs, so the database can answer from the index alone."),
        ("Normalization", "Designing tables so each fact is stored once, which prevents copies from disagreeing."),
    ],
}

MODULE["deeper"] = [
    ("Reading a query plan", r"""
<code>EXPLAIN ANALYZE</code> runs the query and prints a tree of steps, innermost first, each with its estimated and actual row counts
and time. A few node types cover most plans. A sequential scan reads the whole table. An index scan walks the index and fetches each
matching row from the table. An index-only scan answers from the index alone, which is possible when the index holds every column the
query needs. A bitmap heap scan collects matching row locations from an index first and then reads the table pages in order, which suits
queries that match many rows.

```text
Index Scan using fills_account_time on fills  (cost=0.57..812.40 rows=1950 width=48)
                                              (actual time=0.031..1.902 rows=2013 loops=1)
  Index Cond: ((account = 'A17') AND (event_time >= '2024-05-06') AND (event_time < '2024-05-07'))
Planning Time: 0.210 ms
Execution Time: 2.118 ms
```

Compare <code>rows=1950</code>, the estimate, with <code>rows=2013</code>, the actual count. Close numbers mean the planner understood
the data. When the estimate is off by 100 times or more, the planner may pick the wrong join or skip a good index. The usual causes are
stale statistics, fixed by running <code>ANALYZE</code>, and columns whose values are correlated in ways the planner does not model.

Joins come in three kinds. A nested loop is fast when the outer side is small and the inner side has an index. A hash join builds a
hash table from one side and suits large unsorted inputs. A merge join walks two inputs already sorted on the key.
"""),
    ("How PostgreSQL keeps old versions: MVCC", r"""
PostgreSQL never updates a row in place. An update writes a new version of the row and marks the old one as replaced by a given
transaction. Each transaction reads with a snapshot, a record of which transactions had committed when it started, and it sees only the
versions that snapshot allows. So readers never block writers, and writers never block readers.

The old versions have to be cleaned up later, which is the job of <code>VACUUM</code>, usually run automatically. It can only remove a
version once no open snapshot might still need it. A single transaction left open for hours, such as an idle session in a notebook that
ran <code>BEGIN</code> and was forgotten, stops cleanup across the whole database. Tables then grow with dead rows, and queries slow
down even though the live data did not change.

Check for it with a query on <code>pg_stat_activity</code> for sessions whose state is <code>idle in transaction</code> and whose
transaction started long ago. Many teams set <code>idle_in_transaction_session_timeout</code> so the server ends such sessions on its own.
"""),
    ("Locking rows: pessimistic and optimistic", r"""
When two writers may change the same row, you can lock it first or detect conflicts at the end. Without either, both read qty 500,
both add their own fill, and the second write silently replaces the first. That is a lost update. Pessimistic locking takes the lock up
front. <code>SELECT ... FOR UPDATE</code> locks the selected rows until the transaction ends, so a second writer waits:

```sql
BEGIN;
SELECT qty, avg_cost FROM positions
 WHERE account = 'A17' AND instrument_id = 100231
 FOR UPDATE;
-- compute the new position in the application
UPDATE positions SET qty = 650, avg_cost = 51.20
 WHERE account = 'A17' AND instrument_id = 100231;
COMMIT;
```

Optimistic locking takes no lock. Each row carries a version number, and the update succeeds only if the version is still the one you
read:

```sql
UPDATE positions SET qty = 650, avg_cost = 51.20, version = version + 1
 WHERE account = 'A17' AND instrument_id = 100231 AND version = 41;
-- 0 rows updated means someone else changed it: re-read and retry
```

Pessimistic locking fits rows that many writers fight over, since retries would pile up. Optimistic locking fits rows that rarely
conflict and long gaps between read and write, such as a user editing a configuration in a web page. When transactions lock several
rows, lock them in a fixed order, for example by primary key, or the database will detect a deadlock and abort one of them.
"""),
    ("Write skew in a risk check", r"""
Two traders share a limit: the desk may hold at most 1,000 shares of ACME in total. Each trader's holding is its own row, and
each holds 300, so the desk total is 600. Both submit a buy of 300 at the same moment. Under Repeatable Read each transaction reads
the desk total from its own snapshot and sees 600. Each computes 600 + 300 = 900, which is under the limit, and passes. Each then
updates only its own row, so no single row has two writers and the database sees no conflict. Both commit, and the desk holds 1,200.

That is write skew: two transactions read the same data, write different rows, and together break a rule neither broke alone.
Serializable isolation in PostgreSQL detects this pattern and aborts one of the two with a serialization error, so the code must catch
it and retry. The other fix is to lock a shared row both transactions must touch, such as a <code>desk_limits</code> row read with
<code>FOR UPDATE</code>, which forces them to run one after the other.

```python
for attempt in range(5):
    try:
        with conn.transaction(isolation="serializable"):
            place_order_with_limit_check(conn, order)
        break
    except SerializationFailure:
        time.sleep(0.01 * 2 ** attempt)
```
"""),
    ("Commits, the write-ahead log, and replicas", r"""
Before PostgreSQL changes a data page, it writes a record of the change to the write-ahead log, and a commit returns only once that
record is flushed to disk. After a crash the database replays the log from the last checkpoint and reaches the committed state. So
commit latency is roughly the time of one log flush, from tens of microseconds on fast SSDs to milliseconds on network disks.

Batching writes amortizes that flush. Inserting 100,000 fills one per transaction pays 100,000 flushes. Inserting them in one
transaction, or with <code>COPY</code>, pays one, and can be a hundred times faster. A middle ground commits every few thousand rows so
a failure loses little work.

The same log feeds replicas. A standby replays the primary's log and can serve reads. With asynchronous replication, the primary
commits without waiting for the standby, so a failover can lose the last few transactions. Synchronous replication waits for a standby
to confirm, which adds a network round trip to every commit and protects those transactions. Reads from an asynchronous replica can
return data a little behind the primary. Code that writes a fill and immediately reads the position from a replica may not see its own
write.
"""),
    ("Schema choices for trading data", r"""
Pick types that match the meaning. Store times as <code>timestamptz</code>, which PostgreSQL keeps in UTC, so time zones are a display
concern. Store prices as integer ticks in <code>bigint</code>, or as <code>numeric</code> with a stated scale when you need decimals,
never as <code>double precision</code>. Put the rules in the schema: <code>NOT NULL</code> on required fields, <code>CHECK (qty
&lt;&gt; 0)</code>, a unique constraint on <code>(venue, exec_id)</code>, and foreign keys to the instrument table.

```sql
CREATE TABLE fills (
    venue          text        NOT NULL,
    exec_id        text        NOT NULL,
    account        text        NOT NULL,
    instrument_id  bigint      NOT NULL REFERENCES instruments(id),
    qty            bigint      NOT NULL CHECK (qty <> 0),
    px_ticks       bigint      NOT NULL CHECK (px_ticks > 0),
    event_time     timestamptz NOT NULL,
    loaded_at      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (venue, exec_id)
) PARTITION BY RANGE (event_time);
```

Large append-only tables are often split by time with declarative partitioning, one partition per month. Queries on a time range
then touch only the partitions they need, and dropping a partition removes old data instantly instead of running a huge
<code>DELETE</code>. For tick-level analytics over billions of rows, firms usually move to a column store or a time-series database,
such as kdb+, ClickHouse, or Parquet files queried with DuckDB, and keep PostgreSQL for orders, positions, and reference data.
"""),
    ("Talking to the database from code", r"""
Every connection to PostgreSQL is a server process with its own memory, so a few thousand idle connections can exhaust a server. Use a
connection pool in each service, and put a pooler such as PgBouncer in front of the database when many services share it.

Watch for the N+1 pattern: one query to fetch 500 orders, then one query per order to fetch its fills, 501 round trips in all. At
0.5 ms each that is a quarter of a second for a page that should take a few milliseconds. Fetch the fills for all 500 orders in one
query with <code>WHERE order_id = ANY(%s)</code>, or join them.

Always pass values as parameters, never by building SQL strings. Parameters prevent SQL injection, and they let the database reuse
plans. Make loads idempotent with <code>INSERT ... ON CONFLICT (venue, exec_id) DO NOTHING</code>, or <code>DO UPDATE</code> when a
correction should replace the old row, so a retried load changes nothing the second time.
"""),
]

MODULE["interview"] = [
    ("A query that took 5 ms yesterday takes 3 seconds today. How do you investigate?", r"""
Run <code>EXPLAIN ANALYZE</code> and compare the plan with a known good one, if you have it. Look for a sequential scan where an index
scan used to be and for estimates far from actual row counts. Common causes are stale statistics after a big load, fixed with
<code>ANALYZE</code>, a new parameter value that matches far more rows, a code change that wrapped the column in a function, or table
bloat from a long-open transaction blocking vacuum. Also check for lock waits in <code>pg_stat_activity</code>, since a query blocked
by another transaction looks slow but does no work.
"""),
    ("Explain the isolation levels and an anomaly each one allows.", r"""
Read Committed takes a new snapshot per statement, so two reads in one transaction can see different data, called a non-repeatable
read. Repeatable Read keeps one snapshot for the transaction, which removes that, but still allows write skew, where two transactions
read overlapping data and write different rows that together break a rule. Serializable guarantees the result equals some serial order
and aborts transactions that would break it, so the application must retry serialization failures. Mention that PostgreSQL's
Repeatable Read also prevents phantom reads, which the SQL standard allows at that level, and that it treats Read Uncommitted as Read
Committed, so dirty reads never happen. MySQL's InnoDB defaults to Repeatable Read instead.
"""),
    ("Design tables for fills and positions so a retried load never double-counts.", r"""
Fills get a primary key on the real identity of an execution, venue plus exec id, and loads use <code>ON CONFLICT DO NOTHING</code>.
Positions are either derived from fills by a query or view, or updated in the same transaction that inserts the fill, only when the
insert added a row. Add check constraints on quantity and price, foreign keys to instruments, and a <code>loaded_at</code>
column for audits. Reconcile positions against the sum of fills daily.
"""),
    ("When would you use optimistic locking instead of SELECT FOR UPDATE?", r"""
When conflicts are rare and the time between reading and writing is long or crosses a user interaction, since holding a row lock that
long blocks others. Add a version column and update with <code>WHERE version = ?</code>, retrying on zero rows updated. When many
writers fight over the same rows, such as a hot position, pessimistic locks avoid a storm of retries.
"""),
]

MODULE["deeper"].append(("Window functions for time series in SQL", r"""
Many research questions compare a row with its neighbours: today's close with yesterday's, or a value with its trailing average. Window
functions answer them in one pass, without a self-join. <code>PARTITION BY</code> restarts the calculation for each stock, and
<code>ORDER BY</code> inside the window defines "previous".

```sql
SELECT symbol, day, close_cents,
       close_cents * 1.0
         / LAG(close_cents) OVER (PARTITION BY symbol ORDER BY day) - 1 AS ret,
       AVG(close_cents) OVER (PARTITION BY symbol ORDER BY day
                              ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) AS avg_20,
       COUNT(*) OVER (PARTITION BY symbol ORDER BY day
                      ROWS BETWEEN 19 PRECEDING AND CURRENT ROW) AS n_20
FROM closes;
```

On a stock with closes of 10,000, 10,200, and 9,996 cents, <code>ret</code> is NULL, then +2%, then -2%. The first row has no previous
close, and a NULL is the right answer there. The <code>* 1.0</code> is there because some databases truncate integer division.

<code>ROWS</code> counts rows, while <code>RANGE</code> with an interval counts
time, so a 20-row window spans more than 20 calendar days whenever a stock missed days. Pick the one your definition means. The first
19 rows of each stock average fewer than 20 values, so return the count beside the average and treat rows with
<code>n_20 &lt; 20</code> as missing. And <code>LAG</code> uses the previous row, not the previous trading day, so a stock that was halted
for a week gets a one-row return that covers a week. Join to a trading calendar first if that matters.

An index on <code>(symbol, day)</code> lets the database read rows already in window order instead of sorting them.
"""))

MODULE["interview"].append(("Write SQL that gives each stock's daily return from a table of closes. What can go wrong?", r"""
Use LAG(close) OVER (PARTITION BY symbol ORDER BY day) and divide, multiplying by 1.0 first if the column is an integer. The first row of
each stock is NULL, which is correct. Problems to raise: LAG follows rows, so a missing day silently turns a two-day move into one return;
duplicate rows for one day give a zero return and a wrong one; prices must be adjusted for splits or a split looks like a 50% loss; and
without an index on (symbol, day) the database sorts the whole table.
"""))

MODULE["deeper"].append(("Index types beyond a plain B-tree", r"""
A B-tree on the columns you filter by is the default, and PostgreSQL has several variations for particular queries.

A covering index adds the columns a query reads, so the plan becomes an index-only scan and never visits the table. For the account
report in the small case:

```sql
CREATE INDEX fills_account_time_cover ON fills (account, event_time) INCLUDE (qty, px_ticks);
```

Index-only scans also need the table's visibility map to be current, which <code>VACUUM</code> maintains, so a table that is rarely
vacuumed gets less benefit.

A partial index covers only the rows that match a condition. If 1% of orders are open, <code>CREATE INDEX ON orders (created_at) WHERE
status = 'open'</code> is a hundredth of the size of a full index and costs nothing on writes to closed orders. The query must include
the same condition, or the planner cannot use it.

An expression index stores the result of a function, so <code>CREATE INDEX ON vendors (lower(ticker))</code> serves <code>WHERE
lower(ticker) = 'acme'</code>. It only accepts functions whose result never changes for the same input. PostgreSQL refuses an index on
<code>event_time::date</code> for a <code>timestamptz</code> column, because the date depends on the session's time zone. The half-open
range from the core section avoids the problem.

A BRIN index stores only the minimum and maximum value for each range of 128 table pages. On an append-only table whose rows arrive in
time order, an index on <code>event_time</code> over 400 million rows is about a megabyte, against several gigabytes for a B-tree, and
it lets the plan skip every block range outside the query's time window. It is useless when the physical order does not follow the
column. GIN indexes serve <code>jsonb</code> containment, arrays, and full-text search.

An index helps when it matches a small share of the rows. For a filter that matches 30% of a table, the planner rightly picks a
sequential scan, because jumping to scattered pages costs more than reading them in order. PostgreSQL's default
<code>random_page_cost</code> of 4 against a sequential cost of 1 encodes that.
"""))

MODULE["deeper"].append(("MySQL and InnoDB: what changes from PostgreSQL", r"""
MySQL's default engine, InnoDB, stores a table as a B-tree ordered by its primary key, called a clustered index, with the full rows in
the leaf pages. A secondary index stores the primary key value as its pointer, so a lookup through it walks two trees: the secondary
index to find the key, then the primary to find the row. Two rules follow. A wide primary key, such as a long text column, is copied into
every secondary index and makes them all bigger. A random primary key, such as a version 4 UUID, sends each insert to a random leaf
page, which splits pages and needs the whole tree in memory, while an increasing key appends at the right edge. PostgreSQL stores rows
in an unordered heap, and every index, including the primary key, points at a physical row location.

InnoDB updates rows in place and keeps old versions in an undo log, which a purge thread removes once no open snapshot needs them. A
long-open transaction blocks purge the same way it blocks <code>VACUUM</code> in PostgreSQL. The sign is a growing "History list
length" in <code>SHOW ENGINE INNODB STATUS</code>.

The default isolation level is Repeatable Read, against Read Committed in PostgreSQL. Plain <code>SELECT</code> statements read from a
snapshot. Locking reads and writes, such as <code>SELECT ... FOR UPDATE</code>, <code>UPDATE</code>, and <code>DELETE</code>, read the
latest committed row and take next-key locks, which lock the index records they scan and the gaps between them, so no other transaction
can insert into that range. That prevents phantoms. It is also why an <code>UPDATE</code> filtered on an unindexed column locks most of
the table and deadlocks against concurrent inserts: without an index, the scan locks every row it reads.

Some smaller differences catch people moving between the two. <code>EXPLAIN ANALYZE</code> exists in MySQL from 8.0.18.
<code>INSERT ... ON DUPLICATE KEY UPDATE</code> does the job of <code>ON CONFLICT DO UPDATE</code>, and <code>INSERT IGNORE</code> the
job of <code>DO NOTHING</code>, though it also hides other errors. The default collation in MySQL 8 ignores case and accents, so
<code>'acme' = 'ACME'</code> is true, and a unique key on ticker refuses both.
"""))

MODULE["deeper"].append(("Normalizing, and when to copy data on purpose", r"""
A normalized schema stores each fact once. The instrument's sector lives in <code>instruments</code>, and fills refer to it by
<code>instrument_id</code>. If every fill copied the sector, a reclassification would have to update millions of rows, and any rows
the update missed would disagree with the rest. That disagreement is called an update anomaly, and normalization exists to prevent it.

The normal forms come down to three checks. Each column holds one value, so no comma-separated lists of tags. Every other column depends
on the whole key: in a table keyed by <code>(venue, exec_id)</code>, nothing should depend on <code>venue</code> alone. And nothing
depends on another non-key column. A <code>venue_timezone</code> column in fills fails the second check, because it depends only on the
venue, so it belongs in a <code>venues</code> table.

You copy data on purpose for reads. A reporting table, a materialized view, or a star schema in the warehouse, covered in the batch
module, puts attributes next to the facts so queries skip joins. You pay with a refresh job and a window when the copy is stale. A
workable rule: normalize the system of record, and denormalize read copies that you can rebuild from it at any time.

Attributes that change over time hold two facts. "The sector this stock had when we traded it" and "the sector it has today" can differ. If research
needs the first, store it as its own column on the fill, or keep sector history with valid-from and valid-to dates. A join to the
current <code>instruments</code> row answers the second question, and using it for the first leaks today's classification into the past.
"""))

MODULE["deeper"].append(("Changing a schema on a live table", r"""
Most forms of <code>ALTER TABLE</code> in PostgreSQL take an ACCESS EXCLUSIVE lock, which conflicts with everything, including plain
reads. The change itself may take a millisecond. The lock, though, must wait for every running query on the table to finish, and while
it waits, every new query on the table queues behind it. One 10-minute report plus one quick <code>ADD COLUMN</code> can block all reads
and writes on the table for 10 minutes. Set a short <code>lock_timeout</code>, so the migration gives up and retries instead of
building a queue:

```sql
SET lock_timeout = '2s';
ALTER TABLE fills ADD COLUMN strategy_id bigint;
```

Then know which changes rewrite or scan the table while they hold the lock. Adding a column with no default, or with a constant
default, changes only the catalog since PostgreSQL 11. Changing a column's type usually rewrites the whole table. <code>SET NOT
NULL</code> scans every row under the lock to check for nulls, unless a validated <code>CHECK (col IS NOT NULL)</code> constraint
already proves it, which PostgreSQL 12 and later accept.

So big tables get constraints in two steps. Adding a constraint with <code>NOT VALID</code> is instant and applies to new rows.
<code>VALIDATE CONSTRAINT</code> then checks the old rows under a weaker lock that lets reads and writes continue:

```sql
ALTER TABLE fills ADD CONSTRAINT fills_strategy_nn CHECK (strategy_id IS NOT NULL) NOT VALID;
ALTER TABLE fills VALIDATE CONSTRAINT fills_strategy_nn;
ALTER TABLE fills ALTER COLUMN strategy_id SET NOT NULL;   -- no scan now
```

Foreign keys follow the same pattern, and new indexes use <code>CREATE INDEX CONCURRENTLY</code>. The shipping module covers the other
half: ordering schema changes and code deploys so old and new code both work during a rollout.
"""))

MODULE["interview"].append(("What does ACID mean, in terms of what PostgreSQL does?", r"""
Atomicity: a transaction's changes all commit or all roll back, and after a crash, replaying the write-ahead log keeps only committed
work. Consistency: constraints such as keys, checks, and foreign keys hold at every commit, though rules the schema does not state are
the application's job. Isolation: concurrent transactions see snapshots through MVCC, and the isolation level decides which anomalies
remain. Durability: a commit returns only after its log record is flushed to disk. Mention that <code>synchronous_commit = off</code>
trades the last few hundred milliseconds of durability for speed, and asynchronous replicas can lose recent commits on failover.
"""))

MODULE["interview"].append(("What changes when you design a table for MySQL InnoDB instead of PostgreSQL?", r"""
InnoDB clusters rows by primary key, and secondary indexes store that key, so choose a short, increasing primary key, such as a
<code>bigint</code> identity, and avoid random UUIDs that split pages on every insert. The default isolation is Repeatable Read, and
locking reads take next-key locks on ranges, so index the columns that writes filter on, or a range update locks far more than you
meant. Long transactions block undo purge as they block vacuum in PostgreSQL. Check the collation, because the default ignores case,
and use <code>ON DUPLICATE KEY UPDATE</code> for idempotent loads.
"""))

MODULE["interview"].append(("Adding a nullable column is instant, yet the migration stopped every query on the table for ten minutes. Why?", r"""
<code>ALTER TABLE</code> needs an ACCESS EXCLUSIVE lock. A long report was already reading the table, so the ALTER waited for it, and
every query that arrived after the ALTER queued behind its pending lock. Run migrations with
a short <code>lock_timeout</code> and retry, check <code>pg_stat_activity</code> for long queries first, and set a
<code>statement_timeout</code> on reporting users so no query holds the table that long.
"""))

MODULE["interview"].append(("Should the fills table store the instrument's sector?", r"""
It depends which fact you need. For "the sector today", no: keep it in the instruments table and join, so a reclassification is one
update. For "the sector when we traded", yes, or keep a sector history with valid-from and valid-to dates, because joining to today's
row rewrites the past. For heavy reporting, build a denormalized read table or view that copies the sector, and refresh it from the
normalized tables, so the copy can always be rebuilt.
"""))

MODULE["deeper"].append(("Three SQL shapes a live coding round asks for", r"""
Many data platform loops include a SQL exercise, and three shapes come up again and again. Each has one line where people go wrong.

A left join keeps every row on the left, but a filter on the right table in <code>WHERE</code> throws away the rows the join padded with
<code>NULL</code>, so the left join quietly becomes an inner join. Put conditions on the right table in the <code>ON</code> clause.

The top N rows per group, such as each symbol's two largest trades, needs a window function. Add a tie-breaker to the
<code>ORDER BY</code>, or two runs on the same data can return different rows. <code>ROW_NUMBER</code> keeps exactly N per group, while
<code>RANK</code> keeps every tied row and can return more.

Runs of consecutive days, such as every stretch where a vendor sent no close, are called gaps and islands. Number the matching rows in
order and subtract that number from the day: inside one unbroken run, both rise by one each step, so the difference stays the same and
works as a group key. With real dates, use a trading-day number from the calendar table instead of the date itself, or weekends split
every run.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript('''
CREATE TABLE instruments (id INT, symbol TEXT);
INSERT INTO instruments VALUES (1, 'AAA'), (2, 'BBB'), (3, 'CCC');
CREATE TABLE fills (instrument_id INT, qty INT, venue TEXT);
INSERT INTO fills VALUES (1, 100, 'XNAS'), (1, 50, 'ARCX'), (2, 70, 'ARCX');
CREATE TABLE trades (symbol TEXT, trade_id INT, notional INT);
INSERT INTO trades VALUES ('AAA', 1, 500), ('AAA', 2, 900), ('AAA', 3, 700),
                          ('BBB', 4, 300), ('BBB', 5, 300), ('BBB', 6, 100);
CREATE TABLE missing_closes (symbol TEXT, day_no INT);   -- trading-day numbers
INSERT INTO missing_closes VALUES ('AAA', 2), ('AAA', 3), ('AAA', 5), ('AAA', 6), ('AAA', 7);
''')

# 1. Every instrument with its XNAS volume, zero if none.
wrong = db.execute('''SELECT i.symbol, COALESCE(SUM(f.qty), 0) FROM instruments i
    LEFT JOIN fills f ON f.instrument_id = i.id
    WHERE f.venue = 'XNAS' GROUP BY i.symbol ORDER BY 1''').fetchall()
right = db.execute('''SELECT i.symbol, COALESCE(SUM(f.qty), 0) FROM instruments i
    LEFT JOIN fills f ON f.instrument_id = i.id AND f.venue = 'XNAS'
    GROUP BY i.symbol ORDER BY 1''').fetchall()
assert wrong == [('AAA', 100)]                                  # BBB and CCC vanished
assert right == [('AAA', 100), ('BBB', 0), ('CCC', 0)]

# 2. Each symbol's two largest trades, ties broken by trade id.
top2 = db.execute('''SELECT symbol, trade_id FROM (
    SELECT t.*, ROW_NUMBER() OVER (PARTITION BY symbol
                                   ORDER BY notional DESC, trade_id) AS rn
    FROM trades t) WHERE rn <= 2 ORDER BY symbol, rn''').fetchall()
assert top2 == [('AAA', 2), ('AAA', 3), ('BBB', 4), ('BBB', 5)]

# 3. Each run of missing closes: first day, last day, length.
runs = db.execute('''SELECT symbol, MIN(day_no), MAX(day_no), COUNT(*) FROM (
    SELECT symbol, day_no,
           day_no - ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY day_no) AS grp
    FROM missing_closes)
    GROUP BY symbol, grp ORDER BY 2''').fetchall()
assert runs == [('AAA', 2, 3, 2), ('AAA', 5, 7, 3)]
```

In the round, say the uniqueness of each table out loud before you join, state how you break ties, and run the query in your head on a
three-row example. Those three habits catch most wrong answers before the interviewer does.
"""))

MODULE["interview"].append(("Find every stretch of three or more trading days where a vendor sent no close for a symbol.", r"""
Start from the rows that are missing, numbered by trading day from the calendar table, so weekends and holidays do not break a run.
Within each symbol, compute <code>day_no - ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY day_no)</code>. Inside one unbroken run
both numbers rise by one, so the difference is constant and groups the run. Group by symbol and that difference, take MIN and MAX of
the day and COUNT, and keep groups with a count of at least three. I would test it on a symbol with two runs and a single missing day
between them, and say what happens if the vendor sent a close of zero instead of no row.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('04-python-cost-model',
     'Hash tables find exact keys fast; sorted structures also answer ranges and order.',
     'Why is a database index usually a B-tree and not a hash table? Use the query "latest 100 trades for my desk" in your answer.',
     'A B-tree keeps keys sorted, so it serves ranges, prefixes of composite keys, and ORDER BY with LIMIT, such as "latest 100 trades for my desk". A hash index finds only exact keys. Its nodes hold hundreds of keys each, so a tree over 100 million keys is 3 or 4 pages deep, which suits disk pages. PostgreSQL has hash indexes, but B-trees are the default because ranges are so common.'),
    ('12-python-concurrency',
     '<code>counter += 1</code> across threads loses updates, because read, add, and write are separate steps.',
     'Write the same lost-update bug in SQL for a positions table, then give two fixes.',
     'A read-modify-write in application code: <code>SELECT qty</code>, add in Python, then <code>UPDATE ... SET qty = :new</code>. Two transactions can read the same value and one update is lost. Fix it with an atomic update, <code>UPDATE positions SET qty = qty + :delta</code>, or with a lock, <code>SELECT ... FOR UPDATE</code>, or with optimistic locking on a version column that rejects a stale write.'),
]
