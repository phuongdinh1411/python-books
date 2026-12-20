PROBLEM = {
    "id": "p09-query-slower-monthly",
    "learner_need": "Explain why a query slows down as its table grows, and fix it with evidence from the database itself.",
    "starting_intuition": "The database server is getting old or overloaded, so it needs more CPU and memory.",
    "prerequisite": "You can read a simple SQL query with WHERE, ORDER BY, and LIMIT.",
    "hidden_concepts": ["reading every row", "jumping to the rows you need", "sorted lookup structures"],
    "expert_terms": ["B-tree index", "query plan"],
    "artifact": "A before-and-after record for one slow query: the database's own description of how it ran, the rows read, the time, and the change.",
    "extends_from": "p08-threads-slower",
    "changed_assumption": "The slow part is no longer Python code; it is a database query that reads more rows every month as the table grows.",
    "modules": ["14-databases"],
    "lede": "A dashboard's \"latest 100 trades for my desk\" query took 0.4 seconds in January and 2.4 in June. Find out what grows each month and stop it from growing.",
    "learner_need_prose": (
        "You will write and maintain queries behind dashboards, reports, and APIs, and the tables under them grow every day. A query that slows a little each "
        "month is easy to ignore until a trader's screen takes ten seconds at the open. The database can tell you exactly how it runs a query and how many "
        "rows it reads, and that evidence usually points to a one-line fix instead of new hardware."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that the server is struggling under more users or more data, so the fix is a bigger machine or a read replica for the "
        "dashboard."
    ),
    "prerequisite_prose": (
        "All you need is to read a query that filters rows with WHERE, sorts them with ORDER BY, and keeps the first few with LIMIT."
    ),
    "scenario": """
A trading dashboard shows each desk its latest 100 trades with this query on PostgreSQL:

<pre><code>SELECT trade_id, symbol, qty, price, trade_time
FROM trades
WHERE desk = 'FX'
ORDER BY trade_time DESC
LIMIT 100;</code></pre>

The trades table gains about 10 million rows a month. The query took 0.4 seconds in January, when the table held 10 million rows, and 2.4 seconds in June,
at 60 million. The desk head has asked for a bigger database server.
""",
    "prediction": {
        "prompt": "Before reading on, explain why the time grows in step with the table size, and predict what the time would be in December if nothing changes.",
        "feedback": """
The time grows about in proportion to the rows: 0.4 seconds at 10 million and 2.4 at 60 million is about 0.04 seconds per million rows. That pattern means the
database reads every row in the table, keeps the FX ones, sorts them by time, and returns 100. Each month adds rows to read, even though the answer is always
100 rows.

By December, at about 120 million rows, the same pattern predicts about 120 × 0.04 = 4.8 seconds. If your guess said "it reads the whole table every time",
you have the main idea.
""",
    },
    "worked_title": "Ask the database how it runs the query",
    "worked": """
Run <code>EXPLAIN ANALYZE</code> in front of the query. The output shows the steps PostgreSQL used and how many rows each step touched: a sequential scan of
<code>trades</code> reading 60,000,000 rows, a filter keeping about 6,000,000 FX rows, a sort of those 6,000,000 by time, and a limit returning 100. The scan and
the sort take almost all of the 2.4 seconds.

Now give the database a sorted structure that matches the question, one that keeps rows ordered by desk and then by time:

<pre><code>CREATE INDEX trades_desk_time ON trades (desk, trade_time DESC);</code></pre>

Run <code>EXPLAIN ANALYZE</code> again. The plan now descends the new structure to the start of the FX entries, reads the first 100 in time order, and stops. It
touches about 100 rows plus three or four pages of the structure, and the query takes about 2 milliseconds. The time no longer grows with the table, because
the work is "find FX, read 100", whatever the table's size.
""",
    "expert_name": """
The steps the database prints with EXPLAIN are the query plan: the database's chosen way of answering a query, with the rows and time for each step. Reading it
is the first thing to do with any slow query, because it shows whether the database read every row, used a sorted lookup, or sorted millions of rows in memory.

The structure you created is a B-tree index: a sorted tree whose nodes each hold hundreds of keys, so even 100 million rows need only three or four levels.
Column order matters. An index on <code>(desk, trade_time DESC)</code> keeps each desk's trades together, newest first, which is exactly what this query asks for.
An index on <code>trade_time</code> alone would let the database walk trades newest first, but it would have to skip every non-FX trade on the way.
""",
    "teach_back": (
        "The dashboard got slower every month because the database read the whole trades table each time, kept the FX rows, and sorted them, just to show 100. "
        "More rows each month meant more work, about 0.04 seconds per million rows. Asking the database for its plan showed the full scan and the big sort. An "
        "index sorted by desk and then time lets it jump to FX and read the newest 100 directly, so the query takes milliseconds and stays that way as the table "
        "grows. The fix has a cost: every new trade must also be added to the index, which matters for tables with very heavy writes."
    ),
    "diagram": {
        "alt": "Query time against table size: a rising line for the full scan, reaching 2.4 seconds at 60 million rows, and a flat line near 2 milliseconds with the index.",
        "figcaption": "Without a matching index, time grows with the table. With an index on desk and time, the query reads the same 100 rows whatever the table holds.",
        "spec": {
            "archetype": "curve",
            "title": "Latest 100 FX trades as the table grows",
            "xlabel": "rows in trades (millions)",
            "ylabel": "query time",
            "shape": "line",
            "points": [
                {"x": 0.15, "y": 0.15, "label": "10M rows: 0.4 s"},
                {"x": 0.8, "y": 0.8, "label": "60M rows: 2.4 s scan"},
                {"x": 0.8, "y": 0.05, "label": "with index: 2 ms"},
            ],
            "caption": "A scan reads all rows; the index reads about 100.",
        },
    },
    "example": (
        "Suppose an API returns a client's orders with <code>WHERE client_id = ? AND status = 'OPEN'</code>, and the orders table has an index on status only. Half "
        "the table is open orders, so the database decides the index barely helps and scans everything, which takes 3 seconds at 40 million rows. An index on "
        "<code>(client_id, status)</code> lets it jump to one client's open orders, a few dozen rows, in under 10 milliseconds."
    ),
    "metaphor": (
        "A query without a matching index is like finding the last 100 letters from one sender by reading every letter in the post room and sorting the matches by "
        "date. An index sorted by sender and then by date is like pigeonholes labelled by sender, with the newest letter on top: you go to one pigeonhole and take "
        "the top 100."
    ),
    "test": (
        "Change one condition: the dashboard now asks for the latest 100 trades across all desks, with no WHERE clause. Predict which index would serve this query, "
        "and whether the desk-and-time index still helps."
    ),
    "campus": (
        "The desk head's request for a bigger server lands in your queue. Before ordering anything, you run EXPLAIN ANALYZE on the dashboard's three slowest queries. "
        "All three scan the trades table. Two indexes, each matching a query's filter and sort, bring every query under 10 milliseconds, and you post the plans before "
        "and after in the ticket so the next engineer can see why the server stayed the same."
    ),
    "boundary": (
        "An index fits queries that pick a small, specific slice of a large table. Research queries that read most rows of a few columns, such as averages over years "
        "of trades, are better served by columnar storage, where indexes matter far less than file layout."
    ),
    "moves": [
        ("measure-before-tuning",
         "Measure with the database's own evidence before changing anything. EXPLAIN ANALYZE showed a full scan and a 6-million-row sort, which pointed at a missing "
         "index and away from the hardware request."),
    ],
    "trap": """
The tempting response is a bigger server or a read replica. A faster machine reads the 60 million rows somewhat faster, but next month it reads 70 million, and
the year after 180 million, so the time keeps climbing and the new hardware buys a few months. A read replica moves the scan to another machine without making
it smaller. Fix the work the query does, then size hardware for what remains.
""",
    "discrimination": {
        "prompt": "For the query WHERE desk = 'FX' ORDER BY trade_time DESC LIMIT 100, rank these indexes from most to least helpful: (trade_time), (desk), (desk, trade_time DESC), (trade_time, desk). Say why for the top two.",
        "feedback": """
(desk, trade_time DESC) is best: it jumps to FX and reads its entries already in the right order, so it stops after 100. (desk) is next: it finds the FX rows
without a full scan, but they are not in time order, so the database must sort all 6 million of them. (trade_time) lets it walk newest first and skip non-FX
rows, which can be fine if FX is common and poor if it is rare. (trade_time, desk) behaves like (trade_time) for this query.
""",
    },
    "transfer": {
        "prompt": "A help-desk app shows each agent their 20 most recent tickets, and the page gets slower each month. Which ideas from this problem apply, and what index would you try?",
        "feedback": """
It is the same shape: filter by one owner, sort by time, keep a few. Check the query plan for a full scan and a sort, then add an index on (agent_id, created_at
DESC) so the database reads 20 entries from one agent's section. Confirm with the plan and the timing before and after.
""",
    },
    "practice": {
        "worked": """
A query <code>SELECT * FROM fills WHERE account = 'A17' AND fill_date = '2024-06-03'</code> runs on a table with an index on fill_date. The plan shows an index
scan over all 400,000 fills on that date, then a filter keeping 2,000 for A17. An index on (account, fill_date) reads only A17's 2,000 rows for the day, about
200 times fewer. The plan before and after makes the difference visible as rows read.
""",
        "faded": {
            "prompt": "A query took 0.6 seconds at 15 million rows and 1.8 seconds at 45 million. The plan shows a sequential scan. Estimate the time at 90 million rows. Start with seconds per million rows.",
            "solution": "0.6 / 15 = 0.04 and 1.8 / 45 = 0.04 seconds per million rows, so at 90 million it would take about 90 × 0.04 = 3.6 seconds. The constant rate per row is the signature of a full scan.",
        },
        "independent": {
            "prompt": "Write the steps you would take, in order, for any query someone reports as \"slower than last month\", and the evidence you would attach to the ticket.",
            "model": "Run EXPLAIN ANALYZE and note the plan, rows read, and time; check whether the plan scans or sorts many more rows than the query returns; design an index whose column order matches the filter and the sort; rerun EXPLAIN ANALYZE; and attach both plans and timings. A good answer measures before and after and explains the column order.",
        },
        "transfer": {
            "prompt": "A MongoDB collection of user events serves \"the last 50 events for a user\", and it slows as the collection grows. How does this problem's method carry over?",
            "model": "MongoDB has an explain() that shows whether a query scanned the whole collection, and compound indexes like SQL's. Create an index on { user_id: 1, ts: -1 }, confirm with explain() that it reads about 50 documents, and record the before and after times. The database differs; reading the plan and matching the index to the query do not.",
        },
    },
    "quizzes": [
        {
            "q": "A query takes 0.4 s at 10 million rows and 2.4 s at 60 million. What does that pattern suggest?",
            "options": [
                "The database reads every row, so time grows in step with the table.",
                "The server is overloaded, so every query slows by the same factor.",
                "The network is slow, so larger tables take longer to send back.",
            ],
            "correct": 0,
            "explain": "A constant cost per row, 0.04 seconds per million here, is the mark of a full scan. An overloaded server would slow queries regardless of table size, and the query always returns 100 rows, so the network sends the same amount.",
        },
        {
            "q": "Why does an index on (desk, trade_time DESC) make the query fast at any table size?",
            "options": [
                "Each desk's trades sit in time order, so it reads 100 and stops.",
                "It stores a copy of the newest 100 trades, so the query never touches the table.",
                "It compresses the trades table, so a full scan reads far fewer bytes than before.",
            ],
            "correct": 0,
            "explain": "The index is sorted by desk and then time, so the database jumps to FX and reads in order until it has 100. It does not cache results or compress the table; it changes how the rows are found.",
        },
        {
            "q": "A stopwatch says the desk query takes 2.4 s. Why run EXPLAIN ANALYZE before you change anything?",
            "options": [
                "It shows each step and the rows it read, so a full scan or a big sort points at the fix.",
                "It shows the server's CPU and memory, so you can tell whether to buy more hardware.",
                "It lists the queries other users ran at that moment, so you can see who slowed you.",
            ],
            "correct": 0,
            "explain": "The plan reveals the work behind the time, which tells you what to change. Server metrics come from monitoring, and EXPLAIN shows only your query's plan, not other sessions.",
        },
        {
            "q": "Why is a bigger database server a weak fix for this query?",
            "options": [
                "The table keeps growing, so the faster scan slows again in months.",
                "Bigger servers run PostgreSQL slower, because more cores make scans less efficient.",
                "A bigger server needs a migration, which always takes longer than the gain it brings.",
            ],
            "correct": 0,
            "explain": "Hardware makes each row cheaper but leaves the number of rows growing, so the time climbs again. More cores do not slow PostgreSQL, and migrations can be quick; the problem is that the work keeps growing.",
        },
        {
            "q": "What does the new index cost?",
            "options": [
                "Each insert must also update the index, which adds work and disk space for writes.",
                "Each read must check the index and the table, which makes every query slower.",
                "Each index locks the table during queries, so only one reader can run at once.",
            ],
            "correct": 0,
            "explain": "Indexes speed reads and charge writes: every new trade is added to the index too. Reads that use it get faster, not slower, and PostgreSQL indexes do not block other readers.",
        },
    ],
    "build": {
        "goal": "A before-and-after record for one slow query: plan, rows read, time, and the change.",
        "steps": [
            "Create a trades table in SQLite or PostgreSQL with 2 million fake rows across 10 desks.",
            "Run the latest-100-for-a-desk query with EXPLAIN QUERY PLAN or EXPLAIN ANALYZE, and time it.",
            "Add an index on (desk, trade_time), run the plan and timing again, and record both.",
            "Double the table to 4 million rows and show that the indexed query's time stays about the same while the unindexed one doubles.",
        ],
        "check": "the plan changes from a scan to an index search, the indexed time stays flat when the table doubles, and both plans are saved in your record.",
        "stretch": "try an index on (trade_time) alone and on (desk) alone, and explain from their plans why each is weaker.",
        "mine": (
            "Pick the slowest query you know of in your own work. Record its plan and time, propose one index or rewrite, and estimate what the plan would read after "
            "the change."
        ),
        "rubric": [
            ("The plan backs the claim", "Plans before and after are recorded next to the timings."),
            ("Growth is tested", "The indexed time stays flat when the table doubles."),
            ("Column order is explained", "The record says why desk comes before trade_time."),
            ("Your own query has a proposal", "It names the index and the rows it expects to read."),
        ],
        "threshold": "all four rows pass.",
        "weak": "adding several indexes at once and reporting that the query feels faster, with no plan showing which one was used.",
        "repair": "if the plan still scans after adding the index, check that the WHERE clause uses the column directly and that statistics are up to date with ANALYZE.",
    },
}

PROBLEM["deeper"] = [
    ("Covering indexes", r"""
Even with the right index, the database still visits the table for each matching row to fetch columns the index does not hold. If the
query reads only a few columns, you can put them in the index and skip the table entirely:

```sql
CREATE INDEX CONCURRENTLY trades_desk_time_cover
    ON trades (desk, trade_time DESC) INCLUDE (symbol, qty, px_ticks);
```

The plan then shows an index-only scan. In PostgreSQL that works best on tables that are vacuumed regularly, because the database must
know each page holds only visible rows before it trusts the index alone. Covering indexes are bigger and slower to update, so use them
for hot queries, not for every query.
"""),
    ("Pagination that does not slow down", r"""
A trades screen often pages with <code>LIMIT 100 OFFSET 5000</code>. The database still reads and throws away the first 5,000 rows, so
each page is slower than the one before. Keyset pagination remembers where the last page ended and starts from there, using the same
index:

```sql
SELECT trade_time, id, symbol, qty, px_ticks
  FROM trades
 WHERE desk = :desk
   AND (trade_time, id) < (:last_time, :last_id)
 ORDER BY trade_time DESC, id DESC
 LIMIT 100;
```

Including <code>id</code> breaks ties between trades with the same timestamp, so no row is skipped or shown twice. Each page now costs
the same, whether it is the first or the five-hundredth.
"""),
    ("Adding an index to a big live table", r"""
A plain <code>CREATE INDEX</code> blocks writes to the table until it finishes, which on 400 million rows can be many minutes. In
PostgreSQL, <code>CREATE INDEX CONCURRENTLY</code> builds it while writes continue, taking longer and doing two passes. If it fails
partway, it leaves an invalid index that you must drop and retry, so check afterwards.

Every index also costs on each insert and update, plus disk and memory. Check that an index is used before you keep it:
<code>pg_stat_user_indexes</code> shows how many scans each index has served since statistics were reset. An index with zero scans over
a month of normal traffic is a candidate to drop.
"""),
]

PROBLEM["interview"] = [
    ("Why does OFFSET pagination get slower on later pages, and what do you use instead?", r"""
The database must produce and discard every row before the offset, so page n costs work proportional to n. Keyset pagination filters on
the last seen sort key, with a unique tiebreaker such as id, and uses the index to start right there, so every page costs the same. The
trade-off is that you cannot jump to an arbitrary page number.
"""),
    ("How would you add an index to a 400-million-row table in production?", r"""
Use <code>CREATE INDEX CONCURRENTLY</code> so writes continue, run it in a quiet period, and watch I/O and replication lag. Check the
index is valid afterwards and drop and retry if not. Confirm with <code>EXPLAIN ANALYZE</code> that the target query uses it, and plan to
check its usage stats later.
"""),
    ("An index on (trade_time, desk) exists. Why doesn't it help a query for one desk's latest trades?", r"""
The index is sorted by time first, so one desk's rows are spread across the whole index. The database must scan from the newest entry
backwards and filter by desk, which reads many entries for other desks. An index on (desk, trade_time) groups one desk's rows together in
time order, so the query reads exactly the rows it returns.
"""),
]

PROBLEM["interview"].append(('The planner chooses a sequential scan even though a matching index exists. When is that the right choice?', r"""
When the query reads a large share of the table. An index lookup costs random reads, one per matching row in the worst case, while a
sequential scan reads pages in order, so past a few percent of the rows the scan is cheaper. It can also be wrong, when statistics are
stale and the planner overestimates the matches. Compare the estimated and actual row counts in EXPLAIN ANALYZE; if they differ a lot, run
ANALYZE or raise the statistics target on that column before forcing anything.
"""))

PROBLEM["recall"] = [
    "A query's time grows in step with the table. What is the database most likely doing, and how do you confirm it?",
    'Why does an index on <code>(desk, trade_time DESC)</code> keep "latest 100 for my desk" fast at any size? Why does the column order matter?',
    'What does the new index cost on the write side?',
]
