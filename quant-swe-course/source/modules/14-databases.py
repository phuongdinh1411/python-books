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
<code>ON CONFLICT DO NOTHING</code> and change nothing the second time. A check that two transactions read and then write different rows can still break a
rule together, called write skew, which only Serializable or an explicit lock prevents. So decide which rules the database enforces and which your code does,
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
    ],
}
