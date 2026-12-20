MODULE = {
    "id": "15-columnar-storage",
    "lede": "Lay out large research tables in columnar files and partitions so the common queries read megabytes instead of terabytes.",
    "diagram": {
        "alt": "A Parquet file in the middle with callouts: row groups, column chunks, pages, a footer holding min and max statistics, and dictionary encoding.",
        "figcaption": "A reader opens the footer first, uses its statistics to skip row groups that cannot match, and then reads only the columns the query asks for.",
        "spec": {
            "archetype": "parts",
            "title": "Inside one Parquet file",
            "center": "Parquet file",
            "parts": ["Row groups", "Column chunks", "Pages", "Footer stats", "Dictionary", "Compression"],
            "caption": "Skip whole row groups with min and max stats; read only the columns you need.",
        },
    },
    "example": (
        "Suppose researchers keep five years of minute bars for 8,000 US stocks with 20 columns each, about 630 GB uncompressed. A typical query asks for "
        "three columns on one day. Stored as one big row-oriented file, every query reads everything. Stored as Parquet partitioned by date, the same "
        "query opens one day's files and reads three columns, about 75 MB before compression."
    ),
    "metaphor": (
        "Row storage is like a filing cabinet with one folder per customer, holding every form they ever filled in. Columnar storage is like a cabinet with "
        "one drawer per question on the form. To total everyone's answers to question 7, the second cabinet lets you open one drawer instead of every folder, "
        "and partitions are labels on the drawers saying which month each holds."
    ),
    "test": (
        "Change one condition: the common query becomes \"one stock over five years\" instead of \"all stocks on one day\". Predict how much the date "
        "partitioning still helps, and what change to the sort order inside each file would help this query."
    ),
    "grid": [
        ("Why does a research query read a terabyte to return a few megabytes?",
         ["Row storage reads whole rows even when you need three columns.",
          "Without partitions, every file must be opened to check its dates."]),
        ("Store each column together, split files by partition, and keep statistics.",
         ["Columns let a query read only the fields it names.",
          "Partitions and statistics let it skip data that cannot match."]),
        ("Files, partitions, row groups, column chunks, and min-max statistics.",
         ["A row group is a horizontal slice of rows inside one file.",
          "Each column chunk stores the min and max of its values."]),
        ("Bytes read is about rows kept times bytes per column read.",
         ["One day, 3.12 million rows, 3 columns of 8 bytes: about 75 MB.",
          "Five years, all 20 columns, no partitions: about 630 GB."]),
        ("A query for price above 100 against a row group with max 99.",
         ["The footer proves no row can match, so the group is skipped.",
          "A group with min 50 and max 150 must be read."]),
        ("Columnar layout loses on point updates and many tiny files.",
         ["Changing one row means rewriting a compressed file.",
          "Thousands of small files make planning slower than reading."]),
    ],
    "teach_back": (
        "Research queries usually read a few columns across many rows, so storing each column together lets them skip the rest. Parquet does that, splits "
        "files into row groups, and writes each column's minimum and maximum in a footer, so a reader can skip whole groups that cannot match. Partitioning "
        "the table by date into separate folders lets a one-day query open one folder. Together, a three-column, one-day query over five years of minute "
        "bars reads about 75 MB instead of 630 GB. The layout suits big scans and suits small, frequent updates badly, because changing one row means "
        "rewriting a whole compressed file."
    ),
    "core": [
        ("Row stores and column stores", """
A row store such as PostgreSQL keeps each row's fields together on disk, which is ideal for "fetch order 12345 with all its fields" and for updating one
row. A column store keeps each column's values together, which is ideal for "average volume per sector over five years", because it reads two columns
and skips the other eighteen.

Columns also compress well, because similar values sit next to each other. A symbol column with 8,000 distinct values over millions of rows becomes a
small dictionary plus short integer codes. A sorted timestamp column becomes small differences between neighbours. Compression ratios of 3 to 10 times
are common for market data, which means fewer bytes read from disk or object storage on every query.
"""),
        ("Inside a Parquet file", """
A Parquet file holds one or more row groups, each a slice of, say, a million rows. Inside a row group, each column is a column chunk, split into pages
that are encoded and compressed. At the end of the file, the footer records the schema, where every column chunk starts, and statistics such as the min
and max of each chunk.

A reader fetches the footer first, then uses it twice. Projection reads only the requested columns. Pruning skips row groups whose statistics prove
no row can match: for <code>price &gt; 100</code>, a group with max 99 is skipped, while a group with min 50 and max 150 must be read. Sorting rows by the
column you filter on makes the min-max ranges narrow, so pruning skips far more groups.
"""),
        ("Partitions, small files, and table snapshots", """
Partitioning splits a table into folders by a column value, such as <code>date=2024-05-06/</code>. A query that filters on date opens only the matching
folders without reading any file inside the others. Choose a partition column that most queries filter on and that gives files of a sensible size,
often 100 MB to 1 GB. Partitioning by date and symbol for 8,000 stocks makes 8,000 tiny files a day, and listing and opening them can take longer than
reading the data.

Table formats such as Apache Iceberg and Delta Lake add a metadata layer over the files. Each write creates a new snapshot listing exactly which files
form the table, and readers pick a snapshot. So a research job can pin the snapshot it started with and get the same data even while a nightly load
adds new files, and a failed write leaves no half-visible files.
"""),
    ],
    "small_case": """
Five years of minute bars: 8,000 stocks × 390 minutes = 3.12 million rows a day. With 20 columns of 8 bytes, a row is 160 bytes, so a day is
3.12 × 10^6 × 160 = 499 MB and 1,260 trading days are about 629 GB, before compression.

Query: three columns, one day.

Row layout, no partitions: read everything, about 629 GB.
Row layout, partitioned by date: read one day's rows in full, about 499 MB.
Columnar, partitioned by date: read one day and three columns, 3.12 × 10^6 × 3 × 8 = 75 MB. With 4 times compression, about 19 MB.

The best layout reads about 33,000 times less than the worst for this query. For "one stock over five years", the date partitions all have to be
opened, so sorting each file by symbol and relying on row-group statistics is what keeps that query fast.
""",
    "campus": (
        "Researchers complain that a cross-sectional query over one month takes ten minutes. You look at the table and find it partitioned by date and "
        "symbol, which produced 8,000 files of about 60 KB per day, 170,000 files for the month. Most of the ten minutes is spent listing and opening files. "
        "Compacting each day into a few files sorted by symbol brings the query to about 20 seconds."
    ),
    "boundary": (
        "Columnar files suit data that is written in batches and read in large scans. Live order state, positions that change every second, and anything "
        "that needs single-row updates with transactions belong in a row-oriented database or an in-memory store."
    ),
    "trap": """
The tempting belief is that more partitions always mean faster queries. It is tempting because partition pruning is the first speedup people see, and
adding the symbol as a second partition looks like it would prune even more.

The scene above shows the cost. Partitioning by date and symbol creates 8,000 files a day of about 60 KB each. A month-long query must list and open
170,000 files, and the per-file overhead of planning, opening, and reading footers dwarfs the data itself.

The repair is to partition on the coarse column most queries filter on, keep files at hundreds of megabytes, and handle the second filter by sorting
inside each file so row-group statistics prune it. Then measure files opened and bytes read for your two most common queries.
""",
    "moves": [
        ("put-numbers-on-it",
         "Put numbers on the table before you choose a layout. Rows per day, bytes per row, and the columns a query reads gave 75 MB against 629 GB, which "
         "decided the design before any benchmark."),
        ("measure-before-tuning",
         "Measure files opened and bytes read for real queries before you change partitions. In the month-long query, the bytes were small and the file count "
         "was huge, which pointed at compaction instead of a new partition scheme."),
    ],
    "recall": [
        "Why does a column store read less than a row store for an average over two columns?",
        "How do row-group min and max statistics let a reader skip data?",
        "Why can partitioning by date and symbol make queries slower?",
    ],
    "show": (
        "Write a million rows of fake minute bars to Parquet three ways: one file, partitioned by date, and partitioned by date and symbol. Time a one-day "
        "three-column query and a one-symbol query on each, and count the files each layout creates."
    ),
    "practice": {
        "worked": """
A file has three row groups with price statistics: group 1 min 80, max 95; group 2 min 96, max 120; group 3 min 101, max 140. Query:
<code>price &lt; 100</code>. Group 1 must be read, since its max is below 100. Group 2 must be read, since its range contains values below 100. Group 3
is skipped, since its min of 101 proves no row is below 100. One of three groups skipped without reading a single row.
""",
        "faded": {
            "prompt": """
A table holds 10 years of daily fundamentals for 5,000 companies, 200 columns of 8 bytes. Most queries read 5 columns for all companies on one date.
Compute the bytes one query reads in a row layout with no partitions; the columnar, date-partitioned case is started: 5,000 rows × 5 columns × 8 bytes.
""",
            "solution": """
Rows: 5,000 × 2,520 days = 12.6 million; row size 200 × 8 = 1,600 bytes; total about 20 GB, all read by the row layout. Columnar and partitioned:
5,000 × 5 × 8 = 200 KB. The ratio is about 100,000 to 1.
""",
        },
        "independent": {
            "prompt": """
A nightly job writes new data into the same Parquet folder that research jobs are reading. Some research jobs see half of tonight's files. Explain why and
propose a fix.
""",
            "model": """
A plain folder of files has no atomic commit: readers list whatever files exist at that moment, including ones still being written. A table format such as
Iceberg or Delta writes the files first and then commits a new snapshot in one step, so readers see either the old file list or the new one. Research jobs
should also pin a snapshot so a long job reads one consistent version.
""",
        },
        "transfer": {
            "prompt": """
An e-commerce company stores clickstream events, about 2 billion a day, and analysts usually ask about one day and a handful of the 60 event fields.
Recommend a layout and explain it with this module's ideas.
""",
            "model": """
Columnar files partitioned by date, with each day compacted into files of a few hundred megabytes, and rows sorted within files by the field most often
filtered next, such as country or user id. The reasoning carries over unchanged: read few columns, open few partitions, and let sorted statistics skip
row groups.
""",
        },
    },
    "quizzes": [
        {
            "q": "A query averages volume per sector over five years from a 20-column table. Why does a column store read far less than a row store?",
            "options": [
                "It reads only the two columns the query names and skips the other eighteen.",
                "It keeps every row in memory, so the query never has to touch the disk at all.",
                "It sorts each row's fields by size, so reading a whole row takes fewer bytes.",
            ],
            "correct": 0,
            "explain": "Columnar layout stores each column's values together, so reading two columns touches about a tenth of the data. Column stores still read from disk or object storage, and field order within a row is a row-store concept.",
        },
        {
            "q": "A row group's price statistics are min 50 and max 150. The query asks for price above 100. What does the reader do?",
            "options": [
                "Reads the group, since its range could contain prices above 100.",
                "Skips the group, since its average price is exactly 100.",
                "Reads only half the group, since half its range is above 100.",
            ],
            "correct": 0,
            "explain": "Statistics prove where rows cannot be, never where they are. A range that overlaps the filter must be read. Parquet stores min and max, not the average, and a reader cannot read half a group by value range.",
        },
        {
            "q": "A table is partitioned by date and by symbol, creating 8,000 tiny files a day. Why are month-long queries slow?",
            "options": [
                "Listing and opening 170,000 small files costs more than reading their data.",
                "Each tiny file is compressed separately, so total data grows about tenfold.",
                "Partitions by symbol cannot be pruned, so the reader scans each file twice.",
            ],
            "correct": 0,
            "explain": "Per-file overhead, including listing, opening, and reading footers, dominates when files hold kilobytes each. Small files compress somewhat worse, but not tenfold, and symbol partitions can be pruned; there are too many of them.",
        },
        {
            "q": "Why does a research job pin an Iceberg snapshot instead of reading the table's current files?",
            "options": [
                "So it reads one consistent set of files, even while a nightly load commits new ones.",
                "So it reads faster, because a snapshot keeps the table's files cached in memory.",
                "So it can change the data, because only a pinned snapshot accepts any new writes.",
            ],
            "correct": 0,
            "explain": "A snapshot is a fixed list of files, so the job sees the same data from start to finish and can be rerun later. Snapshots are metadata, not a cache, and research jobs read them; writers create new snapshots.",
        },
        {
            "q": "Why does sorting each file by symbol help a one-symbol query on a date-partitioned table?",
            "options": [
                "Sorted rows give each row group a narrow symbol range, so most groups get skipped.",
                "Sorted files compress so well that the whole table then fits in one row group.",
                "Sorted files let the reader skip the footer, so opening each file costs nothing.",
            ],
            "correct": 0,
            "explain": "Sorting clusters each symbol's rows, so min-max statistics on symbol rule out almost every row group. Compression improves but does not shrink a table into one group, and readers always need the footer to find column chunks.",
        },
    ],
    "build": {
        "goal": "A benchmark that writes the same data in three layouts and reports files, bytes, and time for two common queries.",
        "steps": [
            "Generate one million fake minute bars for 100 symbols over 25 days with pandas, with a seed.",
            "Write them with pyarrow as one file, partitioned by date, and partitioned by date and symbol.",
            "Run a one-day three-column query and a one-symbol full-history query against each layout, timing each and counting files read.",
            "Write a table of results and a two-line recommendation for which layout fits which query.",
        ],
        "check": "your table shows the date-partitioned layout reading the fewest bytes for the one-day query, and the date-and-symbol layout creating the most files.",
        "stretch": "sort the date-partitioned files by symbol and show that the one-symbol query reads fewer row groups than before.",
        "mine": (
            "Take one large table you work with, or a public dataset. Estimate its rows per day and bytes per row, list the two most common queries, and "
            "recommend a partition column and a sort order with the bytes each query would read."
        ),
        "rubric": [
            ("Results have numbers", "Every layout reports files created, bytes read, and time for both queries."),
            ("Projection is used", "Queries name their columns instead of reading every column."),
            ("The recommendation follows the data", "It picks layouts by query, citing the measured numbers."),
            ("Your estimate shows its work", "It multiplies rows, columns, and bytes for each query."),
        ],
        "threshold": "all four rows pass.",
        "weak": "writing one Parquet file and calling the table optimized, without testing a single query against another layout.",
        "repair": "if the partitioned layout is not faster, check that the query filters on the partition column itself, not on a value computed from it.",
    },
    "glossary": [
        ("Columnar storage", "Storing each column's values together, so queries read only the columns they need."),
        ("Parquet", "An open columnar file format with row groups, compressed column chunks, and statistics in a footer."),
        ("Row group", "A horizontal slice of rows inside a Parquet file, with its own column chunks and statistics."),
        ("Partition pruning", "Skipping whole folders of files because their partition value cannot match a query's filter."),
        ("Projection", "Reading only the columns a query names."),
        ("Table snapshot", "A fixed list of the files that make up a table at one moment, used by formats such as Iceberg."),
    ],
}

MODULE["deeper"] = [
    ("Encodings inside a column", r"""
Before compression runs, Parquet encodes each column to make its values smaller and more regular. Dictionary encoding stores each
distinct value once and replaces every occurrence with a small integer. A symbol column with 8,000 distinct names needs 13 bits per
value instead of an 8-byte pointer plus a string. Run-length encoding stores a repeated value once with a count, so a column sorted by
symbol, where <code>AAPL</code> repeats 390 times in a row, becomes one pair per symbol. Delta encoding stores the difference from the
previous value, which turns sorted nanosecond timestamps, each about 1.7 × 10^18, into small numbers such as 60,000,000,000 for a
minute. Bit packing then writes those small integers with only as many bits as the largest one needs.

The general-purpose codec runs after that. Snappy and LZ4 are fast to decompress with moderate ratios. Zstandard compresses noticeably
better at similar decompression speed and is a common default for research data that is written once and read many times. Gzip
compresses well but decompresses slowly, which hurts scans.

Sorting decides how well all of this works. The same table sorted by <code>(symbol, ts)</code> can be several times smaller than when
sorted by <code>ts</code> alone, because each column has long runs and small deltas.
"""),
    ("Reading only what you need with pyarrow", r"""
Projection and pruning happen only if you ask for them. Name the columns and pass filters that the reader can push down to the file
statistics and the partition folders:

```python
import pyarrow.parquet as pq

table = pq.read_table(
    "bars/",
    columns=["ts", "symbol", "close"],
    filters=[("date", "=", "2024-05-06"), ("symbol", "in", ["AAPL", "MSFT"])],
)
```

Here <code>date</code> is a partition column from folder names such as <code>date=2024-05-06/</code>, so whole folders are skipped,
and the <code>symbol</code> filter uses each row group's min and max. Reading the whole table with <code>pd.read_parquet("bars/")</code>
and filtering afterwards reads every byte and throws most of them away.

You can look at the statistics yourself, which is the quickest way to check whether pruning can work on a file:

```python
meta = pq.ParquetFile("bars/date=2024-05-06/part-0.parquet").metadata
print(meta.num_row_groups, meta.num_rows)
stats = meta.row_group(0).column(1).statistics   # column 1 = symbol
print(stats.min, stats.max)
```

If every row group's symbol range runs from <code>A</code> to <code>ZYXI</code>, the file was not sorted by symbol, and no symbol
filter will skip anything.
"""),
    ("Object storage changes the cost model", r"""
Most research data lives in object storage such as Amazon S3 rather than on a local disk. Each request has a fixed latency, often tens
of milliseconds, and throughput per request is limited, so a reader fetches many byte ranges in parallel. A Parquet reader asks for the
footer with one ranged request, then for each needed column chunk with more. So a query that touches 10,000 small files pays at least
10,000 round trips before it reads any data, which is why the small-files problem is worse on object storage than on a local disk.

Listing is slow too. Listing a prefix returns at most 1,000 keys per call, so finding the files of a table with a million objects takes
a thousand sequential calls. Table formats avoid this by storing the file list in their own metadata.

S3 has given strong read-after-write consistency since December 2020: once a write returns, every reader sees the new object. It has no
atomic rename and no way to update several objects together. A writer that overwrites ten files in place can leave readers seeing a
mix of old and new files. Write new files under new names and publish them all at once with one metadata change, which is what Iceberg
and Delta Lake do.
"""),
    ("How Iceberg tracks a table", r"""
An Iceberg table is a tree of metadata files above the data files. A catalog holds one pointer per table to its current metadata file.
That file lists the schema, the partition spec, and the table's snapshots. Each snapshot points to a manifest list, which points to
manifests, and each manifest lists data files with their partition values and column statistics.

A write adds new data files, writes new manifests and a new metadata file, and then swaps the catalog pointer with a compare-and-swap.
If another writer committed first, the swap fails, and the writer retries against the newer snapshot. So commits are atomic, and
readers always see a complete snapshot.

Because every snapshot is kept until it is expired, you can read the table as of an earlier time:

```sql
SELECT symbol, close
FROM bars FOR TIMESTAMP AS OF '2024-06-03 06:00:00'
WHERE date = DATE '2024-06-03';
```

Snapshots and small files pile up, so tables need upkeep. A compaction job rewrites many small files into fewer large ones, and a
snapshot expiry job deletes snapshots older than your retention period along with files no live snapshot uses. Set the retention to
cover how far back reproducible research needs to reach, because an expired snapshot can no longer be read.
"""),
    ("Schemas, types, and timestamps", r"""
Parquet files carry their schema, and table formats track how it changes. Iceberg gives each column a numeric id, so renaming a column
or adding a new one does not break old files. A reader matches columns by id and fills a new column with nulls in files written before
it existed. Changing a column's type is limited to safe widenings, such as 32-bit to 64-bit integers.

Timestamps deserve care. Parquet stores them as 64-bit integers with a unit, milliseconds, microseconds, or nanoseconds, and a flag
that says whether the value is UTC. Writing nanosecond data through a tool that only supports microseconds truncates it, and two events
3 microseconds apart can then compare as equal. A timestamp without the UTC flag means local time of unknown zone to most readers, which
breaks any join across regions. Write UTC with the unit you need and check the written schema in a test:

```python
schema = pq.read_schema("fills/part-0.parquet")
assert str(schema.field("event_time").type) == "timestamp[ns, tz=UTC]"
```

Store money as integers or as Parquet decimals with a fixed precision and scale, for the same reasons Module 03 gave.
"""),
    ("Query engines over files", r"""
Once data sits in Parquet, several engines can query it without loading it into a database first. DuckDB runs SQL inside your Python
process and reads Parquet directly, with projection and pruning:

```python
import duckdb
query = (
    "SELECT symbol, avg(close) AS avg_close "
    "FROM read_parquet('bars/*/*.parquet', hive_partitioning = true) "
    "WHERE date BETWEEN '2024-05-01' AND '2024-05-31' "
    "GROUP BY symbol"
)
df = duckdb.sql(query).df()
```

Polars offers a lazy DataFrame API that also pushes filters and column selection into the scan. Spark and Trino spread a query over a
cluster for tables too large for one machine. The same storage rules apply to all of them. Partition by the column most queries filter
on, sort within files by the next one, keep files between about 100 MB and 1 GB, and check the bytes read in each engine's query
statistics after any layout change.
"""),
]

MODULE["interview"] = [
    ("Why does a column store answer analytical queries faster than a row store?", r"""
It reads only the columns the query names, so a query over 3 of 20 columns reads about 15% of the bytes. Values of one column sit
together, so they compress well with dictionary, run-length, and delta encodings, which cuts the bytes again. Per-chunk min and max
statistics let it skip whole row groups. And processing one column at a time suits vectorized CPU work. The price is slow single-row
updates and lookups, which is why order and position records stay in a row store.
"""),
    ("A query for one symbol over one day reads 40 GB of Parquet. How do you fix the layout?", r"""
Check whether the table is partitioned by date and whether the query filter hits the partition column directly. Then check row group
statistics for the symbol column. If every group spans the whole alphabet, rewrite each date partition sorted by symbol and time, so
min and max ranges are narrow and pruning skips most groups. Look at file counts and sizes, and compact small files. Measure bytes read
before and after.
"""),
    ("Why not partition by date and symbol?", r"""
With 8,000 symbols that makes 8,000 folders a day and about 10 million over five years, each with a tiny file. Listing, opening, and
reading the footer of each file costs more than reading the data, especially on object storage, and metadata grows huge. Partition by
date, which most queries filter on, and sort by symbol inside each file, so symbol filters still prune row groups.
"""),
    ("How does Iceberg let a nightly load and a research job run at the same time safely?", r"""
The load writes new data files that no snapshot references yet, then commits a new snapshot by atomically swapping the table's metadata
pointer. The research job pinned a snapshot when it started and keeps reading exactly those files. It never sees a half-written load,
and it can be rerun later against the same snapshot id, as long as that snapshot has not been expired.
"""),
]

MODULE["deeper"].append(("Deleting rows from files that never change", r"""
Parquet files are immutable, so a table format deletes rows in one of two ways. Copy-on-write rewrites every data file that contains a
deleted row, without those rows, and commits a snapshot that points at the new files. Reads stay fast, but deleting 10 rows from a
1 GB file rewrites 1 GB. Merge-on-read writes a small delete file that lists the removed rows, by position or by key, and readers
apply it while scanning. Deletes are cheap and reads get slower as delete files pile up, until a compaction rewrites the data. In
Iceberg the choice is a table property, <code>write.delete.mode</code>, set per table from how often you delete against how often you
read.

A delete is not gone when the statement returns. The old snapshots still point at the old files, so time travel can read the deleted
rows until those snapshots expire:

```sql
DELETE FROM research.trades WHERE client_id = 'C042';

CALL catalog.system.expire_snapshots(
  table => 'research.trades',
  older_than => TIMESTAMP '2024-06-01 00:00:00');

CALL catalog.system.remove_orphan_files(table => 'research.trades');
```

Expiry removes data files that no remaining snapshot needs. The orphan cleanup removes files left behind by writes that failed before
they committed. After both, the rows are gone from this table. They may still sit in a backup, a copy someone exported, or a feature
built from them. A legal deletion request therefore needs a list of every copy, which is the lineage problem from the pipelines module.

This also sets a trade-off you should state in a design: a long snapshot retention keeps research reproducible, and a short one makes
deletes final sooner.
"""))

MODULE["interview"].append(("How do you delete one client's data from an Iceberg table, and when is it gone for good?", r"""
Run a DELETE, which commits a new snapshot through copy-on-write rewrites or merge-on-read delete files. The rows remain readable through
older snapshots, so expire snapshots older than the deletion and remove orphan files; only then are the data files gone. Then handle the
copies outside the table, such as backups, exports, and derived features, using lineage to find them. Point out the conflict with
reproducibility: keeping snapshots for a year lets researchers rerun old results, but it also delays deletion by a year, so a deletion
policy may need its own expiry step.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('14-databases',
     'A B-tree index finds a few rows by touching a few pages.',
     'A query averages volume per sector over five years of Parquet files with no index. Why can it still be fast?',
     'They read a large fraction of rows but few columns, so they gain from reading only the needed columns and skipping files and row groups with partition pruning and min/max statistics. An index helps when you want a few rows; for averages over five years, sequential reads of compressed columns beat millions of random lookups. Sorting files by a common filter key gives the statistics the power an index would have had.'),
    ('11-operating-systems',
     'Disks and storage services handle a limited number of requests a second, and each request has a fixed delay.',
     'A month-long query opens 170,000 small Parquet files in object storage. Explain why it is slow even though the total bytes are small, and how to fix it.',
     'Every file costs at least one request with a fixed delay of tens of milliseconds before any data arrives, so reading 170,000 small files is dominated by request count, not bytes. Large files of 128 MB to 1 GB turn the same data into a few long sequential reads. Compaction, which rewrites small files into big ones, is how a lake keeps queries fast.'),
]
