PROBLEM = {
    "id": "p11-one-day-query-slow",
    "learner_need": "Lay out large research tables so a narrow question reads a small amount of data.",
    "starting_intuition": "Parquet is a fast format, so any query against Parquet files should be quick.",
    "prerequisite": "You can multiply rows by bytes per row and read a folder listing.",
    "hidden_concepts": ["files a query must open", "columns a query must read", "statistics that let readers skip data"],
    "expert_terms": ["partition pruning", "columnar format"],
    "artifact": "A layout comparison for one table: bytes read and files opened for two common queries under three layouts.",
    "extends_from": "p10-double-counted-rows",
    "changed_assumption": "The rows are correct now; the question is how much data a research query has to read to get them.",
    "modules": ["15-columnar-storage"],
    "lede": "A query for one day of trades and four columns takes 25 minutes, though the answer is a few hundred megabytes. Find out how much it reads.",
    "learner_need_prose": (
        "You will design or inherit the tables researchers query all day, and the layout decides whether a question takes seconds or half an hour. Picking a fast "
        "file format is not enough: a query that has to open every file in a three-year table to find one day pays for all three years. Estimating bytes read "
        "before you choose a layout is a question senior data-platform interviews ask directly."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that because the files are Parquet, which researchers describe as fast, the slowness must be in the query engine or the "
        "cluster, and more machines would help."
    ),
    "prerequisite_prose": (
        "All you need is to multiply rows by bytes per row to get a size, and to look at a folder listing and see how files are named."
    ),
    "scenario": """
Three years of trades, about 756 trading days, live in object storage as 2,400 Parquet files of about 500 MB each, written in arrival order by a streaming job.
Each day is about 1.6 GB across 30 columns, so the table is about 756 × 1.6 = 1.2 TB. File names are like <code>part-01873.parquet</code>.

A researcher asks for one day, 2024-05-06, and four columns: symbol, time, price, size. The query takes about 25 minutes on a shared cluster, and the
researcher's notebook times out half the time.
""",
    "prediction": {
        "prompt": "Before reading on, estimate how much data the query needs and how much it probably reads. Then name one change to the layout that would shrink the second number.",
        "feedback": """
It needs one day, about 1.6 GB, and only 4 of 30 columns, about 1.6 × 4 / 30 ≈ 0.21 GB. With files in arrival order and no date in their names, any file might
contain trades from 2024-05-06, so the engine must at least open all 2,400 files, and probably read the date column from all of them, before it knows where the
day is.

Writing each day's trades into its own folder, such as <code>date=2024-05-06/</code>, lets the engine open only that folder. If your answer was "split files by
date so the query can skip the others", you have the main idea.
""",
    },
    "worked_title": "Count the bytes for each layout",
    "worked": """
Layout A, the current one: 2,400 files in arrival order. The engine opens every file and reads its footer to find the date ranges; because a streaming job wrote
them in arrival order, days spill across files, so it ends up reading the date column, plus the four wanted columns, from a large share of the 1.2 TB. That is
hundreds of gigabytes of reads and 2,400 file opens.

Layout B: one folder per date, each day compacted into four files of about 400 MB. The query opens only <code>date=2024-05-06/</code>, four files, and reads all of
them: about 1.6 GB.

Layout C: layout B, and the engine reads only the four columns it needs. Parquet stores each column separately, so the query reads about 1.6 × 4 / 30 ≈ 0.21 GB,
and with the usual 3 to 4 times compression of market data, about 60 MB from storage. From hundreds of gigabytes to tens of megabytes, the 25-minute query becomes
a few seconds, with no new machines.
""",
    "expert_name": """
Skipping whole folders of files because their name proves they cannot match a filter is called partition pruning, and the folder key, here the date, is the
partition column. Choose a partition column that most queries filter on and that gives files of a few hundred megabytes; partitioning by date and symbol for 8,000
symbols would create 8,000 tiny files a day and make planning slower than reading.

Reading only the requested columns works because Parquet is a columnar format: it stores each column's values together in each file, with the location of every
column chunk and its min and max values in a footer. So the engine fetches the footer, reads four column chunks, and skips the other 26. Sorting rows by symbol
inside each day's files would also let a one-symbol query skip most of a day using those min and max values.
""",
    "teach_back": (
        "The one-day query was slow because the files were in arrival order with no date in their names, so the engine had to open all 2,400 and read a lot of each "
        "to find one day. Putting each day in its own folder lets it open one folder, and reading only the four needed columns of a columnar file cuts that day's "
        "1.6 GB to about 0.2 GB before compression. The arithmetic of rows, bytes, days, and columns tells you the layout before any benchmark. It does not help a "
        "query that filters on something the layout ignores, such as one symbol across three years, which needs sorting inside the files."
    ),
    "diagram": {
        "alt": "A table comparing three layouts by data read and files opened for the one-day, four-column query.",
        "figcaption": "The same query on the same 1.2 TB of trades reads hundreds of gigabytes, 1.6 GB, or about 60 MB, depending only on how the files are laid out.",
        "spec": {
            "archetype": "matrix",
            "title": "One day, four columns, three layouts",
            "rows": ["Arrival order", "Date folders", "Date folders, 4 cols"],
            "cols": ["Files opened", "Data read"],
            "cells": [["2,400", "100s of GB"], ["4", "1.6 GB"], ["4", "about 60 MB"]],
            "rowTitle": "Layout",
            "colTitle": "Query for 2024-05-06",
            "caption": "Folders by date skip files; Parquet's columns skip the other 26 fields.",
        },
    },
    "example": (
        "Suppose a firm stores five years of daily fundamentals for 6,000 companies, 300 columns each, in one big file per year. Most research queries ask for 8 "
        "columns on a single date. Each query reads a whole year's file to find one date, about 6,000 × 252 × 300 × 8 bytes ≈ 3.6 GB, when the answer is "
        "6,000 × 8 × 8 = 384 KB, nearly ten thousand times smaller."
    ),
    "metaphor": (
        "Files in arrival order are like a library that shelves books in the order they were delivered. To find every book published in May, you must check every "
        "shelf. Shelving by publication month, with each book's chapters bound separately, lets you walk to one shelf and pull out only the chapters you need."
    ),
    "test": (
        "Change one condition: the common query becomes \"one symbol, all three years\". Predict how much the date folders help this query, and what change inside "
        "each day's files would help it most."
    ),
    "campus": (
        "Researchers complain that a cross-sectional query over one week takes 20 minutes, and the platform team is asked for a bigger cluster. You list the table's "
        "files and see arrival-order names and no date folders. You estimate bytes read for the three most common queries under the current and a date-partitioned "
        "layout, rewrite one month into the new layout as a test, and the week query drops to 15 seconds."
    ),
    "boundary": (
        "Partitioning helps queries that filter on the partition column. Queries that filter on something else, or tables small enough to fit in memory, gain little, "
        "and over-partitioning into many tiny files makes queries slower than no partitioning at all."
    ),
    "moves": [
        ("put-numbers-on-it",
         "Put numbers on the data before changing anything. Rows per day, bytes per row, days, and the share of columns needed showed the query needed 0.21 GB and "
         "read hundreds, which pointed at the layout instead of the cluster."),
    ],
    "trap": """
The tempting fix is to partition by every column researchers filter on, such as date and symbol together. It looks like it would skip even more data. For 8,000
symbols it creates 8,000 files of about 200 KB each per day, 1.6 million files a year, and the time spent listing and opening files then dwarfs the time spent
reading them. Partition by the coarse column most queries use, keep files in the hundreds of megabytes, and handle the second filter by sorting inside the files.
""",
    "discrimination": {
        "prompt": "For each query, say whether date folders, reading only some columns, or sorting by symbol inside files helps most: (a) all symbols, one day, 3 columns; (b) one symbol, three years, all columns; (c) all symbols, one day, all 30 columns.",
        "feedback": """
(a) Date folders and reading only 3 columns both help, and together they cut the read by about 1,000 times. (b) Date folders do not help, since every day is
needed; sorting by symbol inside each file lets the engine skip most of each day using min and max statistics. (c) Date folders help; reading only some columns
does not, since all 30 are needed. Each technique helps a different kind of filter.
""",
    },
    "transfer": {
        "prompt": "A logging system stores application logs from 300 services, and engineers usually search one service over the last hour. Design a layout using this problem's ideas.",
        "feedback": """
Partition by time, for example one folder per hour, so a last-hour search opens one or two folders. Inside each, sort by service, or write one file per service per
hour if services are few and large, so the search reads one service's rows. Store fields as columns so a search for error messages skips the other fields. Check
file sizes so you do not create millions of tiny files.
""",
    },
    "practice": {
        "worked": """
A table of minute bars has 8,000 symbols × 390 minutes = 3.12 million rows a day, 20 columns of 8 bytes, so 3.12 × 10^6 × 160 = 499 MB a day. A query for 3
columns on one day under date folders reads 3.12 × 10^6 × 3 × 8 = 75 MB. Over 5 years of 252 days with no folders and all columns, it would read
499 MB × 1,260 ≈ 629 GB, about 8,400 times more.
""",
        "faded": {
            "prompt": "The trades table is rewritten into date folders, but each day is written as 400 small files of 4 MB. A one-day query opens 400 files. Opening each file and reading its footer takes about 50 ms on object storage. Finish the estimate and propose a fix.",
            "solution": "400 × 50 ms = 20 seconds just to open files, before reading data, while reading 1.6 GB at 1 GB a second takes under 2 seconds. Compact each day into 4 files of about 400 MB, which cuts the open time to 0.2 seconds.",
        },
        "independent": {
            "prompt": "Write the folder structure and file naming you would use for the trades table, and estimate bytes read for \"one day, four columns\" and \"one symbol, one month, four columns\" under it.",
            "model": "<code>trades/date=YYYY-MM-DD/part-0..3.parquet</code>, files sorted by symbol then time. One day, four columns: about 0.21 GB before compression. One symbol, one month: 21 folders, and sorting lets the engine read only the row groups holding that symbol, roughly 1/8,000 of each day's 0.21 GB if symbols are evenly sized, so a few megabytes. A good answer shows both estimates.",
        },
        "transfer": {
            "prompt": "A spreadsheet-based report reads a 2 GB CSV export of all customers to show one region's monthly totals. Using this problem's ideas, what would you change about the export?",
            "model": "Export one file per region and month, so the report reads one small file, and use a columnar format such as Parquet so it reads only the columns the totals need. The same arithmetic applies: compute what the report needs against what it reads, and shape the files around the common question.",
        },
    },
    "quizzes": [
        {
            "q": "Why does a one-day query open all 2,400 arrival-order files?",
            "options": [
                "Nothing in the file layout says which files hold that day, so every file might.",
                "Parquet files must be read in order, so the engine starts from the first file.",
                "The engine caches files in order, so it must load each one before using any.",
            ],
            "correct": 0,
            "explain": "With arrival-order names and no date folders, the engine cannot rule any file out without looking inside. Parquet files can be read independently and in any order, and caching has nothing to do with which files a query must open.",
        },
        {
            "q": "With date folders, a query for one day and 4 of 30 columns reads about how much of a 1.6 GB day?",
            "options": [
                "About 0.21 GB, since it reads 4 of 30 columns of one day.",
                "About 1.6 GB, since folders give it one day of every column.",
                "About 0.05 GB, since folders compress each day thirtyfold.",
            ],
            "correct": 0,
            "explain": "Folders limit the read to one day, and the columnar format limits it to 4 / 30 of that day: 1.6 × 4 / 30 ≈ 0.21 GB before compression. Folders alone do not skip columns, and they do not compress anything.",
        },
        {
            "q": "Why is partitioning by date and symbol a poor choice for 8,000 symbols?",
            "options": [
                "It creates 8,000 tiny files a day, and opening them costs more than reading them.",
                "It stops queries from filtering by date, since symbol becomes the only partition.",
                "It makes the table larger, since each symbol's folder stores a copy of the data.",
            ],
            "correct": 0,
            "explain": "Per-file overhead dominates when files hold a few hundred kilobytes. Queries can still filter on both partition columns, and partitioning splits data without copying it.",
        },
        {
            "q": "Which change helps a query for one symbol over three years most?",
            "options": [
                "Sorting each day's files by symbol, so min and max statistics skip most row groups.",
                "Adding more date folders, so each day is split into hour folders for the query.",
                "Reading fewer columns, so the query touches only the symbol and price columns.",
            ],
            "correct": 0,
            "explain": "Every day is needed, so date folders cannot skip anything; sorting clusters each symbol's rows so the reader can skip the rest of each file. Reading fewer columns helps, but it still reads every row of three years for those columns.",
        },
        {
            "q": "The team asks for a bigger cluster for the 25-minute query. Why should you estimate bytes read first?",
            "options": [
                "The query reads far more than it needs, so fixing the layout beats adding machines.",
                "Bigger clusters cannot read Parquet faster, so new machines would add nothing at all.",
                "Byte estimates decide the cluster's price, so you need them to order the hardware.",
            ],
            "correct": 0,
            "explain": "Hundreds of gigabytes read for a 0.21 GB answer is wasted work that more machines would only do faster. More machines can read faster, which is why the request seems reasonable; it just leaves the waste in place.",
        },
    ],
    "build": {
        "goal": "A layout comparison for one table: bytes read and files opened for two common queries under three layouts.",
        "steps": [
            "Generate one million fake trades over 20 days for 200 symbols with pandas.",
            "Write them three ways with pyarrow: many files in random order, one folder per date, and one folder per date with rows sorted by symbol.",
            "Run a one-day four-column query and a one-symbol full-period query against each layout, recording time and files opened.",
            "Write a short table of the results and a recommendation for which layout fits which query.",
        ],
        "check": "the date-folder layouts open far fewer files for the one-day query, and the sorted layout reads fewer row groups for the one-symbol query, both shown in your table.",
        "stretch": "write the date-and-symbol partitioned layout too and record how many files it creates and how its query times compare.",
        "mine": (
            "Pick one large table you query at work or in a project. Estimate rows per day and bytes per row, list its two most common queries, and estimate bytes "
            "read for each under its current layout and under the layout you would choose."
        ),
        "rubric": [
            ("Numbers come first", "Each query has a bytes-read estimate before any benchmark."),
            ("Layouts are compared fairly", "All three layouts hold the same rows and are queried the same way."),
            ("Results match the estimates", "Measured differences point the same way as the estimates."),
            ("Your own table has a proposal", "It names a partition column and a sort order with estimates."),
        ],
        "threshold": "all four rows pass.",
        "weak": "rewriting the table as Parquet and calling it fixed, without checking how many files a query opens.",
        "repair": "if date folders do not speed up the one-day query, check that the query filters on the date column itself and not on a value computed from a timestamp.",
    },
}

PROBLEM["deeper"] = [
    ("Filters that turn pruning off without warning", r"""
Pruning works only when the engine can compare your filter with the partition value directly. Several harmless-looking filters stop it.
Wrapping the partition column in a function, such as <code>WHERE year(date) = 2024</code> or <code>WHERE CAST(date AS VARCHAR) LIKE
'2024-05%'</code>, can make some engines evaluate the function on every partition's rows rather than on the folder names. Comparing a
string partition with a date literal can force a cast per row. Filtering on a different column, such as <code>trade_time</code> when the
table is partitioned by <code>date</code>, prunes nothing at all, even though the two always agree.

Check the plan or the query statistics after writing the query. DuckDB's <code>EXPLAIN ANALYZE</code>, Spark's SQL tab, and Athena's
"data scanned" figure all show how much was read. For a one-day query on a well-laid-out table, that number should be close to one
day's size for the columns you named.
"""),
    ("Partitioning that follows the filter users write", r"""
Users filter on timestamps, and asking them to also add a <code>date = ...</code> filter works only until someone forgets. Iceberg's
hidden partitioning removes the problem. You declare the partition as a transform of a column, such as <code>day(event_time)</code>, and
the table format maps any filter on <code>event_time</code> to the right partitions:

```sql
CREATE TABLE trades (event_time timestamp, symbol string, qty bigint, px_ticks bigint)
USING iceberg
PARTITIONED BY (day(event_time));

-- prunes to one day's files without any date column in the query
SELECT symbol, sum(qty) FROM trades
 WHERE event_time >= TIMESTAMP '2024-05-06 00:00:00'
   AND event_time <  TIMESTAMP '2024-05-07 00:00:00'
 GROUP BY symbol;
```

The partition spec can also change later, for example from daily to hourly for a fast-growing table, without rewriting old files. Old
data keeps the old layout, and the engine plans each part with the spec it was written under.
"""),
]

PROBLEM["interview"] = [
    ("A one-day query on a date-partitioned table still scans the whole table. What do you check?", r"""
That the filter is on the partition column itself, with a matching type, and not wrapped in a function or cast. That the engine sees the
table as partitioned, for example with Hive partitioning enabled or the partitions registered in the catalog. Then read the plan or the
bytes-scanned figure to confirm, and if users naturally filter on a timestamp, consider hidden partitioning.
"""),
    ("Users query by date most of the time and by symbol across years sometimes. How do you lay out the table?", r"""
Partition by date, since that serves the common query and keeps file counts sane. Sort each file by symbol and time, so a symbol filter
prunes row groups by their min and max statistics. If the cross-year symbol queries are frequent and slow, keep a second copy laid out by
symbol, or a summary table, and accept the storage cost.
"""),
    ("Why might a query read far more bytes on Athena or BigQuery than the data it returns?", r"""
Because those engines charge and plan by data scanned, and a missing partition filter, a function on the partition column, selecting
all columns, or files that are not sorted by the filter column all make it scan more. Name only the columns you need and check the scanned
bytes on every new query that will run often.
"""),
]

PROBLEM["interview"].append(('Why can adding more partitions make queries slower?', r"""
Each partition holds its own files, so finer partitions mean more and smaller files. The engine then spends its time listing directories,
opening files, and reading footers, and small files compress worse and give each scan task too little work. Query planning on a table
format also reads more metadata. Partition only on columns that most queries filter on, aim for files of a few hundred megabytes, sort
within files for the other filters, and run compaction to merge small files.
"""))

PROBLEM["recall"] = [
    'Estimate the bytes a one-day, four-column query reads with date folders and a columnar format, from a 1.6 GB day with 30 columns.',
    'Why does partitioning by date and symbol make queries slower for 8,000 symbols?',
    "What does sorting each day's files by symbol do for a one-symbol query over three years?",
]
