PROBLEM = {
    "id": "p23-one-task-runs-for-an-hour",
    "learner_need": "Diagnose a distributed batch job where one task runs far longer than the rest, and fix the data layout instead of buying more machines.",
    "starting_intuition": "A big job that got slow needs more machines, because the work will spread across them.",
    "prerequisite": "You know that a distributed job splits rows across many workers, and you can divide a row count by a number of workers.",
    "hidden_concepts": ["rows per key decide work per task", "the slowest task sets the stage time", "copying the small side instead of moving the big one"],
    "expert_terms": ["data skew", "salting"],
    "artifact": "Task-level numbers for the slow stage before and after a fix, with an estimate that predicted the slow task before you changed anything.",
    "extends_from": "p22-which-call-is-slow",
    "changed_assumption": "The slow work is now a nightly batch job across many machines instead of one request across many services.",
    "modules": ["30-batch-at-scale", "15-columnar-storage"],
    "lede": "A nightly Spark job that ran in 9 minutes for a year now takes 70. In its slowest stage, 199 tasks finish in about a minute and one runs for nearly an hour. The team has asked for twice the cluster. Find out whether that would help.",
    "learner_need_prose": (
        "Data platform teams run hundreds of batch jobs on shared clusters, and when one misses its deadline the first request is usually for more machines. Sometimes "
        "that is right. Often the work is piled onto one task that no extra machine can split, and the bigger cluster doubles the bill and saves a minute. Telling "
        "the two cases apart from the job's own numbers is a skill senior data engineering interviews probe directly."
    ),
    "starting_intuition_prose": (
        "The natural belief is that distributed engines spread work evenly over however many machines you give them, so a job that got slower has more data than "
        "the cluster can handle, and twice the cluster should take about half the time."
    ),
    "prerequisite_prose": (
        "All you need is to know that the engine splits rows across many tasks running at the same time, and to divide a number of rows by a number of tasks."
    ),
    "scenario": r"""
The job reads 2 billion trades, joins them to a table of 50,000 instruments on <code>instrument_id</code>, and sums volume per instrument per day. The join
runs with 200 tasks on 200 cores. Each core joins about 1 million rows a second.

The Spark UI for the join stage shows: median task time 40 seconds, 75th percentile 44 seconds, maximum 58 minutes. The longest task read 607 million rows; the
median task read about 7 million.

Three weeks ago, a vendor began sending index-level rows with <code>instrument_id = 0</code> as a placeholder. A quick count shows 600 million rows with that id.
""",
    "prediction": {
        "prompt": "Before reading on, estimate how long the slowest task should take, and predict the stage time if the cluster doubles to 400 cores.",
        "feedback": r"""
The slowest task has 607 million rows at about 1 million a second, roughly 600 seconds of join work, and the UI shows 58 minutes once spilling to disk and
garbage collection are added. Doubling to 400 cores splits the other tasks in half, from about 7 million rows to 3.5 million, but every row with id 0 still goes to
one task, because rows with the same key always land together. The stage time stays close to 58 minutes.

If you predicted that more cores leave the one big task where it is, you have the main idea.
""",
    },
    "worked_title": "Count the rows per task, then move them",
    "worked": r"""
First, check where the rows go. In a join, the engine sends each row to a task chosen by a hash of its key. With 200 tasks and an even spread, each gets 2,000,000,000 /
200 = 10 million rows. Here 600 million rows have one key, so they all go to one task, and the other 1.4 billion spread over 200 tasks, about 7 million each.

Second, look at the small side. The instrument table has 50,000 rows, a few megabytes. Instead of sending trades to tasks by key, the engine can copy the whole
instrument table to every worker, and each task joins the trades it already has. No trades move, so no task gets all the id 0 rows. The join stage drops to about
the median task, under a minute.

Third, decide about id 0 itself. Those rows are not trades in a real instrument. Route them to a quarantine table with a count and an alert, and ask the vendor what
they are. The job now runs in about 8 minutes, and the cluster stays the same size.

If the other side had also been large, a broadcast would not fit. Then you split the hot key: add a random number from 0 to 19 to id 0 on the trades side, copy
the matching instrument row 20 times with each number, and join on both. The 600 million rows spread over 20 tasks of 30 million, about 30 seconds each.
""",
    "expert_name": r"""
Uneven rows per key are called data skew, and it shows up as a long tail in one stage's task times: a maximum many times the median. The fix of copying the small
table to every worker is a broadcast join, which Spark chooses on its own for tables under <code>spark.sql.autoBroadcastJoinThreshold</code>, and which you can
request with <code>broadcast(df)</code>.

Splitting a hot key by adding a random suffix is called salting, and the copying of the other side once per suffix is what makes the join still find every match.
Spark 3's adaptive query execution can split a skewed partition on its own, so check the plan and the UI for a skew join before salting by hand. Placeholder and
null keys, such as id 0 here, are the most common source of skew, which is why a count of the top keys belongs in the job's audits.
""",
    "teach_back": (
        "The job slowed down because 600 million rows shared one instrument id, and a join sends every row with the same key to the same task. That one task did 600 "
        "million rows while the others did 7 million, and the stage could not end until it did. More machines would only make the short tasks shorter. Copying the "
        "small instrument table to every worker means the trades never move, so no task gets all of one key, and quarantining the placeholder rows fixed the data. If "
        "both sides had been big, I would have split the hot key across 20 tasks with a random suffix."
    ),
    "diagram": {
        "alt": "A table comparing three setups for the join stage by largest task, median task, and stage time: the current job, double the cluster, and a broadcast join.",
        "figcaption": "Doubling the cluster halves the median and leaves the largest task alone. The broadcast join removes the large task.",
        "spec": {
            "archetype": "matrix",
            "title": "Three ways to run the slow join",
            "rows": ["Now, 200 cores", "400 cores", "Broadcast, 200 cores"],
            "cols": ["Largest task", "Median task", "Stage time"],
            "cells": [["607M rows", "7M rows", "58 min"], ["604M rows", "3.5M rows", "about 57 min"], ["10M rows", "10M rows", "under 1 min"]],
            "rowTitle": "Setup",
            "colTitle": "Join stage of the nightly volume job",
            "caption": "Read the largest and median task together before you change the cluster size.",
        },
    },
    "example": (
        "Suppose a job counts page views per user to find heavy readers, and one test account used by a monitoring robot makes 40% of all requests. A join on user id "
        "sends all of that account's rows to one task. The job's run time grows with that one account's traffic, however many machines run the other users' rows."
    ),
    "metaphor": (
        "A hot key is like a supermarket that sends shoppers to checkouts by the first letter of their surname, on the day a family reunion of three hundred Nguyens "
        "arrives. One checkout has a queue out the door while the others are idle. Opening more checkouts by letter does nothing for the Nguyens; letting them use any "
        "checkout does."
    ),
    "test": (
        "Change one condition: the instrument table grows to 500 million rows, with history, and no longer fits in each worker's memory. Predict what happens if you "
        "still force a broadcast, and which fix you would use instead."
    ),
    "campus": (
        "A data engineer on your team asks for a cluster upgrade because the positions rollup misses its 05:00 deadline. You open the stage view, sort tasks by "
        "duration, and see one task with 40 times the median input. Its key is a null account id from a broken upstream feed. You filter nulls into a quarantine "
        "table with an alert, and the job meets its deadline on the existing cluster."
    ),
    "boundary": (
        "This diagnosis is for jobs where one stage's maximum task time is far above its median. If every task is slow, the cause is something they share, such as "
        "input volume, small files, or spilling to disk, and more cores or fewer shuffles may well be the right fix."
    ),
    "moves": [
        ("put-numbers-on-it",
         "Put numbers on the data before changing the cluster. Rows per key, rows per task, and rows per second per core predicted a ten-minute task before anyone "
         "changed a setting, and showed that 400 cores would not change it."),
    ],
    "trap": r"""
The tempting fix is to raise the number of shuffle partitions, from 200 to 2,000, so each task has less work. It helps an evenly loaded job with oversized tasks. Here
it shrinks every task except the one that matters, because the hash of id 0 still picks exactly one partition, and it adds 1,800 more tasks to schedule and up
to 2,000 small output files. Partition count changes how many buckets there are, not which bucket a key goes into.
""",
    "discrimination": {
        "prompt": "For each stage, say whether more cores, a broadcast join, or splitting a hot key fits best: (a) max 45 s, median 40 s, 2 TB shuffled; (b) max 50 min, median 40 s, joining to a 20 MB table; (c) max 50 min, median 40 s, joining two 3 TB tables on account id.",
        "feedback": r"""
(a) More cores or fewer shuffles, since the tasks are even and the job is large. (b) Broadcast the 20 MB table, which removes the shuffle of the big side and the skew
with it. (c) Neither side fits in memory, so split the hot account ids with a random suffix, or check whether adaptive skew handling already does it.
""",
    },
    "transfer": {
        "prompt": "A web shop's order service shards orders by customer id across 16 databases, and one business customer places 25% of all orders. Using this problem's ideas, what goes wrong and how would you fix it?",
        "feedback": r"""
That customer's shard handles a quarter of all writes while the others handle about 5% each, so it saturates first and its users see slow checkouts. Split that
customer's orders across several shards with a suffix on the key, such as customer id plus order id modulo 4, or give it a dedicated shard. Watch per-shard load
as part of normal monitoring, since one customer can grow into a hot key at any time.
""",
    },
    "practice": {
        "worked": r"""
A group-by on 1 billion rows with 100 tasks: one key has 100 million rows. Without help, its task gets about 100 + 9 = 109 million rows against 9 million for the others,
so it runs about 12 times longer. For a sum, Spark adds up rows inside each input task before the shuffle, so the hot key sends one partial sum per input task
instead of 100 million rows, and the skew mostly vanishes. For a join, there is no such shortcut.
""",
        "faded": {
            "prompt": "You split id 0 over 20 suffixes. The trades side has 600 million id 0 rows; the instrument side has one id 0 row. Finish: rows per id 0 task, and rows added to the instrument side.",
            "solution": "600 million / 20 = 30 million rows per id 0 task, about 30 seconds at 1 million rows a second. The instrument side gains 19 rows, one copy of the id 0 row for each extra suffix.",
        },
        "independent": {
            "prompt": "Write an audit that would have caught the placeholder rows on the first night, before the job slowed down.",
            "model": "After loading, count rows per instrument id and compare the largest share with a threshold, such as no id above 1% of rows, and check that every id exists in the instrument table. Fail the publish and alert with the offending id and its count. id 0 with 30% of rows fails both checks. A good answer runs the audit before the join, so the slow stage never starts.",
        },
        "transfer": {
            "prompt": "A school assigns exam marking to 20 teachers by the first letter of the student's surname, and in one year 30% of students share one surname. Using this problem's ideas, how would you assign marking?",
            "model": "That letter's teacher has 30% of the scripts and finishes days after the others. Assign scripts by a number that spreads evenly, such as candidate number modulo 20, or split the large surname group across several teachers. Check the counts per teacher before marking starts, as you would check rows per key.",
        },
    },
    "quizzes": [
        {
            "q": "In the join stage, median task time is 40 seconds and the maximum is 58 minutes. What does that spread point to?",
            "options": [
                "One task got far more rows than the others, usually from one key.",
                "The cluster is too small, so tasks wait in a queue for a free core.",
                "The output storage is slow, so every task waits on its final write.",
            ],
            "correct": 0,
            "explain": "A cluster or storage problem slows every task and raises the median too. A huge maximum with a normal median means uneven work per task, which comes from uneven rows per key.",
        },
        {
            "q": "Why does doubling the cores leave the 58-minute task about the same?",
            "options": [
                "All rows with one key go to one task, and one task runs on one core.",
                "Spark caps each job at 200 cores, whatever size the cluster is, unless you change a setting.",
                "The extra cores are used for shuffle reads instead of join work.",
            ],
            "correct": 0,
            "explain": "Rows with the same key are always sent to the same task, so adding cores splits the other keys more finely and leaves the hot key's 600 million rows in one place. Spark uses as many cores as you give it.",
        },
        {
            "q": "Why does copying the 50,000-row instrument table to every worker fix this join?",
            "options": [
                "Trades are joined where they already are, so no task receives all the rows for one key.",
                "The copy removes duplicate trades, so the hot key has far fewer rows to process.",
                "Each worker sorts its copy of the table, which spreads the hot key across tasks.",
            ],
            "correct": 0,
            "explain": "With a full copy on each worker, the big side is never regrouped by key, so the hot key's rows stay spread across the original tasks. Nothing is removed or sorted.",
        },
        {
            "q": "Raising shuffle partitions from 200 to 2,000 does not fix the hot key. Why?",
            "options": [
                "The hot key still hashes to exactly one partition, so its task is just as large.",
                "Spark ignores the partition setting for joins and uses the count of input files as the partition count.",
                "More partitions make each hash collision larger, so the hot task grows.",
            ],
            "correct": 0,
            "explain": "A key's hash picks one bucket however many buckets exist, so all 600 million rows stay together. The setting does apply to joins, and it shrinks only the other tasks.",
        },
        {
            "q": "Which audit would have flagged the placeholder rows on the first night?",
            "options": [
                "Fail if any single instrument id holds more than 1% of the day's rows.",
                "Fail if the job takes more than twice its usual time to run to the end.",
                "Fail if the total row count changes by more than 50% from yesterday.",
            ],
            "correct": 0,
            "explain": "A top-key share check catches one id taking 30% of rows directly. A run-time alarm fires only after the damage, and total rows grew from 1.4 to 2 billion, about 43%, under a 50% threshold.",
        },
    ],
    "build": {
        "goal": "Task-level numbers for the slow stage before and after a fix, with an estimate that predicted the slow task before you changed anything.",
        "steps": [
            "Generate 10 million rows where one key holds 30% of rows, and a 5,000-row lookup table; estimate rows per task for 200 tasks before running anything.",
            "Run the join in PySpark with broadcast disabled, or simulate it in Python by hashing keys into 200 buckets, and record max and median rows per task.",
            "Fix it with a broadcast join, then separately with a 20-way random suffix on the hot key, and record the same numbers.",
            "Add a top-key audit that fails the run when one key passes 1% of rows, and show it failing on the skewed data.",
        ],
        "check": "your estimate of the largest task is within 10% of the measured one, both fixes bring the max within twice the median, and the audit fails on the skewed input.",
        "stretch": "turn on adaptive query execution with skew join handling, rerun without your fixes, and report from the plan whether it split the hot partition.",
        "mine": (
            "Pick one join or group-by in a job you know. Write the key, its five most common values and their row shares, and say whether any of them would make one task "
            "much larger than the rest."
        ),
        "rubric": [
            ("The estimate comes first", "Rows per task were predicted before the run."),
            ("Task spread is measured", "Max and median rows per task are shown for every version."),
            ("Both fixes work", "Broadcast and the suffix each bring the max near the median."),
            ("The audit catches it", "The top-key check fails on the skewed data."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a run on a larger cluster that is a few minutes faster, with no task-level numbers and no audit.",
        "repair": "if the suffix fix does not help, check that the suffix is added on the large side and that the small side has one copy per suffix value for the hot key.",
    },
}

PROBLEM["deeper"] = [
    ("Finding the hot key fast", r"""
The Spark UI shows which task is large but not which key. To find it, count the top keys on the input before the join:

```python
from pyspark.sql import functions as F

(trades.groupBy("instrument_id").count()
       .orderBy(F.desc("count")).limit(10).show())
```

The count is itself a group-by, but Spark adds up partial counts inside each task before the shuffle, so it runs fast even with a hot key. Null keys deserve a
separate check: in a join, rows with null keys never match, but they are still sent somewhere, and in some engines they all land in one partition. Filter
them before the join if they cannot match anything.
"""),
    ("Skew on both sides, and in group-bys", r"""
A hot key on both sides of a join is the worst case: 600 million trades and 1 million quotes for id 0 produce 600 million times 1 million candidate pairs in one
task. Check first whether the join is right at all, since a many-to-many join on a placeholder key is usually a bug. If it is real, split both sides on a
second key, such as date or venue, so each pair of slices is small.

Group-bys with sums and counts rarely suffer, because of the partial aggregation in the worked practice. Group-bys that collect every row of a group, such as
<code>collect_list</code> or a window over a whole partition, suffer the same way as joins. For those, aggregate in two steps: first by key plus a random suffix,
then by key alone, so each step's largest group is small.
"""),
]

PROBLEM["interview"] = [
    ("A Spark stage has one task running 50 times longer than the median. What do you do?", r"""
Confirm it is skew: compare that task's input rows with the median in the UI. Find the key with a top-key count on the input. If it is a null or
placeholder, filter or quarantine it and fix the source. If the other side of the join is small, broadcast it. If both sides are large, check whether
adaptive skew handling applied, and if not, add a random suffix to the hot key and copy the matching rows on the other side.
"""),
    ("When does adding executors speed up a Spark job, and when does it not?", r"""
It helps when the work is spread evenly and tasks wait for free cores, which shows up as an even task time distribution and queued tasks. It does not help
when one task holds most of the work, because one task runs on one core, or when the bottleneck is something shared, such as reading many small files from
storage or a driver doing heavy planning. Look at task times before changing the cluster.
"""),
    ("How would you prevent skew from surprising a pipeline in the future?", r"""
Add an audit after loading that checks the largest key's share of rows and the share of null or unknown keys, and fail the publish with an alert above
a threshold. Track the max to median task time ratio per stage as a metric, and alert when it jumps. Keep adaptive query execution on, and document
which joins rely on broadcast, so a dimension that grows past the threshold is noticed.
"""),
    ("Explain how a random suffix on a key fixes a skewed join without losing matches.", r"""
On the big side, each hot-key row gets a random number from 0 to N minus 1, which spreads those rows over N tasks. On the other side, each matching row
is copied N times, once with each number. The join is on key plus number, so every big-side row still meets exactly one copy of its match, and the
hot key's work is split N ways. Only the hot keys need this; others keep suffix 0.
"""),
]

PROBLEM["recall"] = [
    'Median task 40 seconds, maximum 58 minutes. What does that spread tell you, and why do more cores not help?',
    "Why does raising shuffle partitions from 200 to 2,000 leave a hot key's task just as large?",
    'When do you broadcast the small side of a join, and when do you salt the hot key instead?',
]
