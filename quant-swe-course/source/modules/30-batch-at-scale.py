MODULE = {
    "id": "30-batch-at-scale",
    "lede": "Process datasets too big for one machine with Spark-style engines, model them so analysts can trust them, and keep them in sync with the systems they come from.",
    "diagram": {
        "alt": "Bars of task durations for one Spark stage: 199 tasks take about a minute each and one task takes 58 minutes.",
        "figcaption": "A stage ends when its slowest task ends. One hot key put 30% of the rows in one task, so 199 executors sat idle for most of an hour.",
        "spec": {
            "archetype": "barsToValue",
            "title": "200 tasks, one stage, one hot key",
            "barsTitle": "task durations (a few of 200)",
            "bars": [0.05, 0.06, 0.05, 0.07, 0.95],
            "value": "stage time 58 min",
            "valueSub": "set by the slowest task",
            "notes": ["Even split: about 1.4 min per task", "Salting the hot key spreads it over 20 tasks"],
            "caption": "Look at the task duration spread before adding executors; more executors cannot split one task.",
        },
    },
    "example": (
        "Suppose a nightly Spark job joins 2 billion trade rows to a 50,000-row instrument table and writes daily volume per instrument. It ran in 9 minutes "
        "for a year. After a vendor starts sending index-level rows tagged with one placeholder instrument id, 600 million rows share that key. The job now "
        "takes 70 minutes, and the Spark UI shows 199 tasks done in a minute and one still running."
    ),
    "metaphor": (
        "A shuffle is like a post office sorting letters by postcode, with one sorter per postcode. If one postcode is a giant office building that gets a third "
        "of all mail, its sorter works all night while the others finish by noon. Giving that building several sorters, each taking a slice of its letters, "
        "brings the whole office home on time."
    ),
    "test": (
        "Change one condition: the instrument table has 50,000 rows and fits in each executor's memory. Predict what happens to the shuffle and the hot key if "
        "Spark broadcasts the small table to every executor instead of shuffling both sides."
    ),
    "grid": [
        ("How do you process two billion rows when no single machine can hold them?",
         ["Split the rows into partitions and process them in parallel.",
          "Move rows between machines only when an operation needs it."]),
        ("Each machine works on its own slice, and rows with the same key meet in a shuffle.",
         ["Filters and maps run where the data already is.",
          "Joins, group-bys, and sorts need rows regrouped by key."]),
        ("Partitions, tasks, stages, shuffles, and the driver that plans them.",
         ["A stage is the work between two shuffles.",
          "A task processes one partition inside one stage."]),
        ("Stage time equals the slowest task, so time follows the largest partition.",
         ["Rows per key decide the size of shuffle partitions.",
          "One key with 30% of rows makes one huge task."]),
        ("2 billion trades join 50,000 instruments; 600 million rows share one key.",
         ["Nine minutes becomes seventy because one task does 30%.",
          "Broadcasting the small table removes the shuffle and the skew."]),
        ("Broadcast only works while the small side fits in each executor's memory.",
         ["A large table broadcast to every executor can crash them.",
          "Skew on both sides of a big join needs salting instead."]),
    ],
    "teach_back": (
        "Engines like Spark split a big table into partitions and run one task per partition on many machines. Filters and column changes run in place, but a "
        "join or group-by must move rows so each key lands in one place, which is a shuffle. A stage finishes only when its slowest task does, so if one key "
        "holds a third of the rows, one task does a third of the work and the job waits for it. I check the spread of task times first. If one side of the join is "
        "small, I broadcast it and skip the shuffle; if both are big, I salt the hot key across several tasks. Around that, I model the data as facts and "
        "dimensions and keep history with valid-from and valid-to dates."
    ),
    "core": [
        ("Partitions, stages, and the shuffle", r"""
A distributed engine such as Spark splits a dataset into partitions, often one per file block of about 128 MB. The driver turns your query into a
plan of stages, and each stage runs one task per partition on the executors, the worker processes on the cluster.

Some operations work on each partition alone: reading, filtering, selecting columns, adding a computed column. Spark chains these into one stage, and
no data crosses the network. Other operations need all rows with the same key together: <code>groupBy</code>, <code>join</code>, <code>distinct</code>,
<code>orderBy</code>, and window functions with a <code>partitionBy</code>. These trigger a shuffle. Each task writes its rows into buckets by a hash of the
key, and the next stage's tasks each fetch one bucket from every earlier task.

A shuffle is usually the most expensive part of a job, because it writes data to local disk, sends it over the network, and reads it back. So the first
questions about a slow job are: how many shuffles does the plan have, how many bytes does each move, and is any shuffle partition much larger than the
rest? <code>df.explain()</code> shows the plan, where each <code>Exchange</code> is a shuffle, and the Spark UI shows bytes and task times per stage.
"""),
        ("Skew, broadcast joins, and salting", r"""
Skew is uneven data per key. After a shuffle, all rows for one key go to one task, so a key with 30% of the rows makes one task do 30% of the work while
the others wait. Adding executors does not help, because one task runs on one core.

The first fix for a join with one small side is a broadcast join. Spark sends a full copy of the small table to every executor, and each task joins its own
partition of the big table locally. There is no shuffle of the big table, so there is no skew from it. Spark does this on its own below
<code>spark.sql.autoBroadcastJoinThreshold</code>, 10 MB by default, and you can request it with <code>broadcast(df)</code>.

When both sides are large, salt the hot keys. Add a random number from 0 to N minus 1 to the hot key on the big side, copy each matching row on the other
side N times with every salt value, and join on key plus salt. The hot key's rows now spread over N tasks. Spark 3's adaptive query execution can also
split skewed shuffle partitions automatically when <code>spark.sql.adaptive.skewJoin.enabled</code> is on, which is the default, so check whether it fired
before you salt by hand.
"""),
        ("ETL, ELT, and modelling for analysis", r"""
ETL transforms data before loading it into the warehouse; ELT loads raw data first and transforms it inside the warehouse or lake with SQL. ELT has
become common because columnar engines are fast enough to transform in place, and keeping the raw layer lets you rebuild any later layer when a rule
changes. Many teams use three layers: raw, an exact copy of each source; cleaned, with types fixed, duplicates removed, and keys standardised; and
modelled, tables shaped for the questions people ask.

The usual shape for the modelled layer is a star schema. A fact table holds events or measurements, one row per trade or per daily close, with numbers
and foreign keys. Dimension tables describe the things in those events: instrument, venue, account, date. Queries join one big fact table to a few small
dimensions, which engines do well, often with broadcast joins.

Decide the grain of each fact table first: what one row means, such as one fill or one instrument per day. Mixing grains in one table, such as daily
rows and monthly totals, is a common source of double counting.
"""),
    ],
    "small_case": r"""
A job joins 2,000,000,000 trades to instruments and groups by instrument. It runs with 200 shuffle partitions on 200 cores. Each core processes about
1,000,000 rows a second for this join.

With keys spread evenly, each task gets 2,000,000,000 / 200 = 10,000,000 rows, about 10 seconds of work, plus overhead. The stage takes about a minute.

Now 600,000,000 rows share one placeholder key. That key's task gets 600,000,000 rows plus its share of the rest, about 600 + 7 = 607 million, which is
607 seconds, about 10 minutes for that one task, while the others finish in about 7 seconds. Wall time is set by the 607-second task.

Salt the hot key over 20 values. Its rows split into 20 tasks of 30,000,000 rows, 30 seconds each, and the stage takes about 30 seconds plus overhead.
Broadcasting the 50,000-row instrument table is better still: no shuffle of the trades at all, and each task joins its own 10,000,000 rows. The group-by
afterward still shuffles, so pre-aggregate with a partial count per task first, which Spark does for sums and counts.
""",
    "campus": (
        "The nightly volume job misses its 05:00 deadline twice in a week. You open the Spark UI and see stage 4 with a median task time of 40 seconds and a max "
        "of 58 minutes. Its input shows 600 million rows for instrument id 0. You add a filter that sends id 0 rows to a quarantine table with an alert, "
        "broadcast the instrument table, and the job runs in 8 minutes."
    ),
    "boundary": (
        "Distributed engines pay off when data is larger than one machine's memory or disk can handle quickly. Below a few hundred gigabytes, a single node "
        "with DuckDB or Polars is often faster and much simpler, because there is no shuffle over a network and no cluster to run."
    ),
    "trap": r"""
The tempting fix for a slow Spark job is more executors. It is tempting because the job is "big data", the cluster has capacity, and doubling machines
usually halves the time of an even job.

The small case shows why it fails here. Doubling to 400 cores halves the 7-second tasks and leaves the 607-second task exactly where it was, because one
task runs on one core. The bill doubles and the job time barely moves.

The repair is to look at the spread of task times in the slow stage before changing anything. If the max is close to the median, the job is evenly
loaded, and more cores or fewer shuffles will help. If the max is many times the median, find the key that owns the big partition, and broadcast,
salt, or filter it.
""",
    "moves": [
        ("put-numbers-on-it",
         "Put numbers on the data. Rows per task, rows per second per core, and the size of the hot key predicted a ten-minute task before anyone opened the cluster settings."),
        ("measure-before-tuning",
         "Measure where the time goes first. The Spark UI's task time spread for one stage showed a median of 40 seconds and a max of 58 minutes, which pointed at skew and away from cluster size."),
    ],
    "recall": [
        "Which operations cause a shuffle, and why are shuffles expensive?",
        "Why do more executors not speed up a stage with one skewed task?",
        "What is the grain of a fact table, and what goes wrong when grains mix?",
    ],
    "show": (
        "Take a large job you know. Write each join and group-by it does, the key, the size of each side, and whether one key could hold a large share of rows. "
        "Say which joins could be broadcast."
    ),
    "practice": {
        "worked": r"""
A job counts page views per user over 500 million rows with 100 shuffle partitions. One bot account has 50 million views. Its task gets 50 million plus about
4.5 million rows, while the others get about 4.5 million each, so that task takes about 12 times as long. Spark's partial aggregation counts per user inside
each input task before the shuffle, so each input task sends one row for the bot instead of thousands, and the skew mostly disappears for a count.
A join on user id would not get that help.
""",
        "faded": {
            "prompt": r"""
You salt a hot key over N buckets on the big side of a join, and copy the matching rows of the other side N times. The other side has 1 million rows, of which
10 rows match the hot key. Finish: how many extra rows does salting add to the other side if you salt only the hot key with N = 20, and if you salt every key?
""",
            "solution": r"""
Salting only the hot key adds 10 × 19 = 190 rows. Salting every key copies all 1 million rows 20 times, adding 19 million rows and a much bigger shuffle. Salt
only the keys you measured as hot, and keep the rest unchanged with salt 0.
""",
        },
        "independent": {
            "prompt": r"""
Design a star schema for daily positions: each account holds instruments at the end of each day, with quantity and market value. Accounts belong to desks,
and instruments have sectors that change over time. Name the fact table, its grain, and the dimensions.
""",
            "model": r"""
Fact table <code>fact_position_daily</code>, grain one row per account, instrument, and business date, with quantity and market value in integer units.
Dimensions: <code>dim_account</code> with desk, <code>dim_instrument</code> with sector kept as a slowly changing dimension so a past day joins to the sector
it had then, and <code>dim_date</code> with business-day flags. Market value is additive across accounts and instruments but not across dates, which
the docs should say.
""",
        },
        "transfer": {
            "prompt": r"""
A delivery company splits parcels between 50 vans by postcode, and one postcode holds a hospital that receives 30% of all parcels. Using this module's ideas,
how would you plan the routes?
""",
            "model": r"""
That postcode is a hot key, so one van would carry 30% of parcels and finish hours after the others. Split the hospital's parcels across several vans, like
salting, so each van gets a share. Or send it a dedicated truck that loads directly at the depot, which is like a broadcast join: the hot destination is
handled separately instead of through the usual sort.
""",
        },
    },
    "quizzes": [
        {
            "q": "Which of these operations causes a shuffle in Spark?",
            "options": [
                "A groupBy on instrument id followed by a sum of the volume column.",
                "A filter that keeps only the rows whose trade date is today's date.",
                "Adding a column that multiplies the price by the quantity on each row.",
            ],
            "correct": 0,
            "explain": "A group-by needs every row for one instrument in the same task, so rows move across the network. Filters and per-row columns work on each partition where it already is, with no data movement.",
        },
        {
            "q": "A stage has 200 tasks: median 40 seconds, maximum 58 minutes. What is the most likely cause?",
            "options": [
                "One key holds a large share of rows, so one shuffle partition is huge.",
                "The cluster has too few executors, so most tasks are queued for a slot.",
                "The output format is slow to write, so every task waits on storage.",
            ],
            "correct": 0,
            "explain": "A huge gap between median and max in one stage means uneven work per task, which is skew. Too few executors or a slow writer would slow every task, so the median would rise too.",
        },
        {
            "q": "Why does a broadcast join remove the skew from a hot key in the big table?",
            "options": [
                "The big table is never shuffled, so its rows stay spread across the original partitions.",
                "The hot key's rows are dropped before the join because the broadcast side deduplicates.",
                "Broadcasting sorts the big table first, which splits each key evenly across the tasks.",
            ],
            "correct": 0,
            "explain": "With a copy of the small table on each executor, every task joins the partition it already has, so rows are never grouped by key and no task gets all of one key. Nothing is dropped or sorted.",
        },
        {
            "q": "A fact table holds one row per trade, and someone adds a row per day with the daily total. What breaks?",
            "options": [
                "Sums over the table count each trade twice, once alone and once in the daily total.",
                "Queries get slower because the table has a few more rows than before the change.",
                "Joins to the instrument dimension fail because daily rows have no instrument key.",
            ],
            "correct": 0,
            "explain": "Mixing two grains in one table means any sum adds trades and their totals together. The extra rows barely change speed, and daily totals per instrument would still have a key. Keep each grain in its own table.",
        },
        {
            "q": "Why do many teams load raw data first and transform it afterward (ELT) instead of transforming before loading (ETL)?",
            "options": [
                "Keeping the raw copy lets them rebuild any later table when a transformation rule changes.",
                "Raw data takes less space in a warehouse than cleaned and modelled tables would take.",
                "Warehouses reject data that was transformed elsewhere, so it must arrive in raw form.",
            ],
            "correct": 0,
            "explain": "With raw data kept, a fixed rule or a new question is a rerun of SQL, not a request to the vendor for old files. Raw data is usually larger, not smaller, and warehouses accept either form.",
        },
        {
            "q": "A small Spark job reads 20 GB of Parquet and runs on a 50-node cluster in 6 minutes. What should you try first?",
            "options": [
                "Run it on one machine with DuckDB or Polars, since the data fits on a single node.",
                "Add 50 more nodes to the cluster, since doubling machines should halve the time.",
                "Raise the shuffle partition count to 10,000 so that each task has less work to do.",
            ],
            "correct": 0,
            "explain": "Twenty gigabytes fits on one machine, where an in-process engine avoids cluster startup, scheduling, and network shuffles. More nodes or more partitions add overhead to a job that is small for the cluster.",
        },
    ],
    "build": {
        "goal": "A skew demonstration in PySpark, or in plain Python that simulates hash partitioning, plus a small star schema with a slowly changing dimension in DuckDB.",
        "steps": [
            "Generate 10 million trade rows where one instrument id holds 30% of rows, and an instrument table of 5,000 rows.",
            "Join them with a shuffle join and record the max and median rows per task; in plain Python, hash keys into 200 buckets and count rows per bucket.",
            "Fix the skew twice, once with a broadcast join and once by salting the hot key over 20 values, and record the new max rows per task.",
            "In DuckDB, build fact_trade and dim_instrument with valid_from and valid_to, and write a query that reports volume by the sector each instrument had on the trade date.",
        ],
        "check": "the skewed run's largest task has many times the median rows, both fixes bring the max within twice the median, and the sector report gives different totals from a join on the current sector for at least one instrument.",
        "stretch": "turn on adaptive query execution in Spark and check in the UI whether it split the skewed partition without your salting.",
        "mine": (
            "Find one join or group-by in a pipeline you know that could suffer from skew. Name the key, estimate its largest share of rows, and say which fix you "
            "would use and why."
        ),
        "rubric": [
            ("Skew is measured", "Rows or time per task are shown before and after each fix."),
            ("Both fixes work", "Broadcast and salting each bring the max close to the median."),
            ("History is correct", "The report uses the sector valid on each trade date."),
            ("Your job analysis is specific", "It names the key, its share, and the chosen fix."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a job that runs faster after adding executors, with no task-level numbers, and a dimension table that overwrites each instrument's sector in place.",
        "repair": "if salting does not help, check that the salt is added on the big side and the small side is copied for every salt value; if history is wrong, check the join uses trade_date between valid_from and valid_to.",
    },
    "glossary": [
        ("Shuffle", "Moving rows between machines so that all rows with the same key end up in the same task."),
        ("Stage", "In Spark, the group of tasks between two shuffles, which runs one task per partition."),
        ("Data skew", "Uneven rows per key, which makes one partition and its task much larger than the rest."),
        ("Broadcast join", "A join that copies the small table to every executor so the big table is not shuffled."),
        ("Salting", "Adding a random suffix to a hot key so its rows spread over several tasks."),
        ("Star schema", "A model with a central fact table of events joined to small dimension tables that describe them."),
        ("Grain", "What one row of a fact table means, such as one trade or one instrument per day."),
        ("Slowly changing dimension", "A dimension that keeps old versions of a row with valid-from and valid-to dates."),
    ],
}

MODULE["deeper"] = [
    ("Seeing skew without a cluster", r"""
You can see why skew hurts with plain Python that does what a shuffle does: hash each key into one of N buckets and count rows per bucket.

```python
import random
from collections import Counter

random.seed(7)
N = 200
rows = 2_000_000
keys = [0 if random.random() < 0.30 else random.randrange(1, 50_000) for _ in range(rows)]

def max_and_median(keys, salt_hot=0):
    buckets = Counter()
    for k in keys:
        if k == 0 and salt_hot:
            k = (0, random.randrange(salt_hot))
        buckets[hash(k) % N] += 1
    sizes = sorted(buckets.values())
    return sizes[-1], sizes[len(sizes) // 2]

print(max_and_median(keys))               # about (607000, 7000)
print(max_and_median(keys, salt_hot=20))  # about (37000, 7000)
```

With 30% of rows on one key, the largest bucket holds about 600,000 rows against a median near 7,000, so that task does about 87 times the median
work. Salting over 20 values brings the largest bucket down to about 30,000 hot rows plus its normal share, roughly 5 times the median. Salt over
more values, or broadcast, to close the rest of the gap.
"""),
    ("The same fixes in PySpark", r"""
The PySpark versions of the two fixes are short. These use the documented DataFrame API:

```python
from pyspark.sql import functions as F

# 1. Broadcast the small side: no shuffle of trades.
joined = trades.join(F.broadcast(instruments), "instrument_id")

# 2. Salt a hot key when both sides are large.
N = 20
hot = [0]
trades_s = trades.withColumn(
    "salt",
    F.when(F.col("instrument_id").isin(hot), (F.rand() * N).cast("int")).otherwise(0))
salts = spark.range(N).withColumnRenamed("id", "salt")
other_s = (other.filter(F.col("instrument_id").isin(hot)).crossJoin(salts)
           .unionByName(other.filter(~F.col("instrument_id").isin(hot))
                        .withColumn("salt", F.lit(0))))
joined = trades_s.join(other_s, ["instrument_id", "salt"]).drop("salt")
```

Check the plan with <code>joined.explain()</code>. A broadcast join shows <code>BroadcastHashJoin</code> and no <code>Exchange</code> on the trades side.
In the Spark UI, compare the max and median task duration in the join stage before and after.
"""),
    ("Partition counts and file sizes", r"""
The number of shuffle partitions, <code>spark.sql.shuffle.partitions</code>, defaults to 200. Too few, and each task is huge and may spill to disk; too
many, and the job spends its time scheduling tiny tasks and writes thousands of tiny files. A common target is 100 to 200 MB of shuffle data per
partition. For a stage that shuffles 400 GB, that is about 2,000 to 4,000 partitions.

Adaptive query execution in Spark 3 coalesces small shuffle partitions after it sees their real sizes, which fixes most cases of too many. It cannot
fix too few if a single partition is already huge.

The same arithmetic applies to output. Writing a day of data with 2,000 tasks into a date partition gives 2,000 small files, which module 15 and
problem p11 show slow down every reader. Repartition by the output partition column before writing, or let the table format's compaction merge
files, so each day ends up as a few files of a few hundred megabytes.
"""),
    ("Keeping history: slowly changing dimensions", r"""
An instrument's sector, a trader's desk, or an account's legal entity changes over time. If the dimension table overwrites the old value, every past
fact now joins to the new value, and last year's sector report changes when a company is reclassified. That is the same lookahead problem as module 16,
in a warehouse.

A type 2 slowly changing dimension keeps every version as its own row with <code>valid_from</code> and <code>valid_to</code>:

```sql
-- dim_instrument
-- instrument_id | sector     | valid_from | valid_to
-- 101           | Technology | 2019-01-01 | 2024-03-18
-- 101           | Comms      | 2024-03-18 | 9999-12-31

SELECT d.sector, SUM(f.qty) AS volume
FROM fact_trade f
JOIN dim_instrument d
  ON f.instrument_id = d.instrument_id
 AND f.trade_date >= d.valid_from AND f.trade_date < d.valid_to
GROUP BY d.sector;
```

A type 1 dimension overwrites in place and is fine for corrections, such as a typo in a name. Decide per column which behaviour readers need, and say
it in the table's docs.
"""),
    ("Change data capture: keeping a copy in sync", r"""
Many datasets come from operational databases, such as an order management system in PostgreSQL. Copying the whole table every night is slow and
misses changes made during the day. Change data capture, or CDC, reads the database's write-ahead log, where every insert, update, and delete is
already recorded in commit order, and publishes each change as an event.

Debezium is a common tool for this. It reads the PostgreSQL logical replication stream and writes one Kafka message per changed row, with the before
and after values and the commit position. A consumer applies the changes to the lake or warehouse with a merge keyed by primary key, and stores the
log position it reached in the same commit, so a restart continues without loss or duplicates.

CDC has the same hazards as any stream. An initial snapshot must line up with the log position where streaming starts. Schema changes in the source
must be handled, and deletes must reach the target as deletes, or the copy keeps rows the source removed.
"""),
    ("Schema evolution and data contracts", r"""
Upstream teams change their data: a new column, a renamed field, a type widened from int32 to int64. Table formats such as Iceberg and Delta handle
the safe changes in place. Adding a nullable column, widening a numeric type, or renaming by column id does not rewrite old files. Dropping a column
that readers use, or narrowing a type, is a breaking change, the same as removing a field from an API in module 28.

A data contract makes this explicit. The producing team publishes the schema, the meaning and unit of each column, the grain, the freshness target,
and the quality checks, and treats changes to it like API changes: additive changes are announced, breaking changes get a new version and a migration
period. Check the contract in CI on the producer side and in the load on the consumer side, so a breaking change fails before it lands.
"""),
    ("Modelling tools: SQL models and tests", r"""
Teams that use ELT often write each modelled table as a SQL SELECT in a file, with a tool such as dbt building them in dependency order. Each model
names its inputs, so the tool can draw the graph, rebuild only what changed, and run tests after each build.

Tests in this world are assertions about data: <code>exec_id</code> is unique in <code>fact_trade</code>, <code>instrument_id</code> is never null and
always exists in <code>dim_instrument</code>, and <code>qty</code> is positive. These are the audit step from module 17's write, audit, publish, written once
and run on every build.

Incremental models process only new partitions each night, as module 17 describes, and a full refresh rebuilds everything from raw. Keep the full
refresh working, because it is how you recover from a bug in the transformation, and test it on a schedule so it keeps working when you need it.
"""),
]

MODULE["interview"] = [
    ("A Spark job that took 10 minutes now takes 90. Nothing changed in the code. How do you investigate?", r"""
Open the Spark UI and find the stage that grew. Compare its input size with an old run, then look at task durations in that stage. If the max is far
above the median, it is skew: find the key with the largest partition, often a null or placeholder value from a data change, and broadcast, salt, or
filter it. If all tasks grew, look at input volume, spills to disk, small files, or a lost broadcast because a table grew past the threshold.
"""),
    ("When would you choose Spark over a single-node engine like DuckDB or Polars?", r"""
Choose Spark when the data or the intermediate results do not fit on one large machine, or when the job must share a cluster and scale with data
growth. Choose a single-node engine for anything under a few hundred gigabytes, because it avoids cluster startup, network shuffles, and operational
cost, and is often faster. I would estimate the bytes each query reads first, since that usually decides it.
"""),
    ("Design the tables for a warehouse of trades and positions that analysts will query by desk and sector.", r"""
Two fact tables at clear grains: one row per fill, and one row per account, instrument, and business day for positions. Dimensions for account with
desk, instrument with sector as a type 2 slowly changing dimension, venue, and date. Partition facts by date and sort by instrument inside partitions.
Add uniqueness and foreign-key tests on every build, and document which measures add up across which dimensions.
"""),
    ("How would you keep a lake copy of an operational PostgreSQL table current within a minute?", r"""
Use change data capture from the PostgreSQL write-ahead log, for example Debezium into Kafka. Start with a consistent snapshot tied to a log position,
then stream changes after it. A consumer merges changes into the lake table by primary key in small batches and commits the log position with the data.
Handle deletes, schema changes, and monitor lag in seconds as the freshness SLI.
"""),
]

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('15-columnar-storage',
     'Many small files make queries slow; files of hundreds of megabytes read well.',
     'A Spark job writes one day of trades, about 40 GB of Parquet. How do you choose the number of output files?',
     'Aim for files of roughly 128 MB to 1 GB. If a day is 40 GB of compressed Parquet, that is about 40 to 300 files, so repartition or coalesce to that number before writing, by the column readers filter on. Writing with 2,000 shuffle partitions and partitioning by symbol as well would create thousands of tiny files a day, which slows every later read.'),
    ('04-python-cost-model',
     'A dict finds a key in constant time with no scan.',
     'Explain a broadcast join as a dict lookup, and say when it stops being safe.',
     'Spark sends the small table to every executor, which builds a hash table from it, and then each row of the big table looks up its key locally, with no shuffle. It stops being safe when the small side is too big for executor memory, so keep it to tens or a few hundred megabytes, and check the size after filters, since a growing dimension table can cross the limit one day.'),
]
