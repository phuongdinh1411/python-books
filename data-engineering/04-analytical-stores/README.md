# Pillar 4: Analytical & columnar stores

> Duration: 1 week. Priority: medium-high.

## In 60 seconds

- Columnar storage reads only the columns a query needs and compresses well, so scans and aggregations are fast; single-row updates are slow.
- Parquet stores each column in row groups with min/max statistics and dictionary/RLE encoding, so readers skip columns (projection pushdown) and row groups (predicate pushdown).
- DuckDB is an in-process columnar engine ("SQLite for analytics") that queries Parquet, CSV, and DataFrames in place.
- Dimensional modeling: facts hold measures at a declared grain; dimensions describe them; SCD Type 2 keeps history with `valid_from`/`valid_to`.
- Cloud warehouses separate storage from compute (Snowflake virtual warehouses, BigQuery slots).
- ClickHouse sorts each table by its `ORDER BY` key and keeps a sparse index, so filters on a leading prefix of the key read only a few granules. For ticks the usual key is `(symbol, ts)`.
- As-of joins match each row to the latest row of another series at or before its time; always set a tolerance.

### Do not confuse

| Pair | Difference |
|---|---|
| OLTP vs OLAP | Many small reads/writes, normalized, row storage vs large scans and aggregations, denormalized, columnar. |
| Star vs snowflake schema | Denormalized dimensions, one join each vs normalized sub-dimensions, more joins. |
| SCD Type 1 vs Type 2 | Overwrite the attribute vs insert a new version row. |
| Partition pruning vs row-group skipping | Skips whole partitions/directories vs skips chunks inside a file by min/max stats. |
| ClickHouse `PARTITION BY` vs `ORDER BY` | Unit of data management (drop, move, TTL) vs sort order that the sparse index and query speed depend on. |
| Equi-join vs as-of join | Keys must be equal vs latest match at or before a time, within a key. |

Priority: study sections 1, 3, 4, 8 first, then 2, 7. Sections 5, 6 can wait.

> Say this in the interview: "Columnar formats win on scans because they read only the needed columns and skip row groups by min/max statistics. I model with a fact table at an explicit grain and SCD2 dimensions where history matters."

## Learning objectives

- Understand why columnar storage is faster for analytics
- Use DuckDB for fast local analytics on Parquet / CSV / S3
- Understand the architecture of Snowflake and BigQuery, and when ClickHouse fits better
- Know when to use OLTP (PostgreSQL) vs OLAP (columnar) stores
- Design star and snowflake schemas for analytics workloads
- Use Apache Parquet as the default analytics file format
- Choose between PostgreSQL, TimescaleDB, ClickHouse, DuckDB, and a cloud warehouse for time-series data
- Write as-of joins in DuckDB, ClickHouse, PostgreSQL, and Polars

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [DuckDB Docs](https://duckdb.org/docs/) | Docs | Free |
| [Apache Parquet Official Docs](https://parquet.apache.org/documentation/latest/) | Docs | Free |
| [What is Parquet? (Databricks glossary)](https://www.databricks.com/glossary/what-is-parquet) | Article | Free |
| [Snowflake Architecture Docs](https://docs.snowflake.com/en/user-guide/intro-key-concepts) | Docs | Free |
| [BigQuery Docs](https://cloud.google.com/bigquery/docs) | Docs | Free |
| [Kimball Group: dimensional modeling techniques](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/) | Article | Free |
| [Mode: SQL for business analytics](https://mode.com/sql-tutorial/sql-business-analytics/) | Tutorial | Free |

> Optional paid book: *Designing Data-Intensive Applications* by Martin Kleppmann, chapter 3 (O'Reilly)

## Section 1: Row vs columnar storage

### Why columnar is faster for analytics

```
ROW STORAGE (PostgreSQL heap):
  Disk page contains full rows:
  [id=1, name="Alice", age=30, revenue=500.00]
  [id=2, name="Bob",   age=25, revenue=750.00]
  [id=3, name="Carol", age=35, revenue=300.00]

  Query: SELECT AVG(revenue) FROM customers;
  Problem: must READ every byte of every row just to access revenue!
           If row is 200 bytes and revenue is 8 bytes → 96% waste!

COLUMNAR STORAGE (Parquet, Redshift, Snowflake):
  Each column stored together:
  [name]:    [Alice, Bob, Carol]
  [age]:     [30, 25, 35]
  [revenue]: [500.00, 750.00, 300.00]  ← only this is read

  Query: SELECT AVG(revenue) FROM customers;
  - Reads ONLY the revenue column (column pruning)
  - Values are similar → compress very well (run-length encoding, dict encoding)
  - Can vectorize computation (SIMD)
```

### Compression ratios

```
Columnar compression examples:
  status column: 'pending','completed','pending','pending','completed'
  → Dictionary encoding: {0:'pending', 1:'completed'}
  → Bit-packed: 0,1,0,0,1  (5 bits instead of 5×9 bytes = 45 bytes)
  → 90%+ compression!

  Timestamps in time-series:
  1704067200, 1704067201, 1704067202, 1704067203...
  → Delta encoding: 1704067200, +1, +1, +1...
  → Run-length: start=1704067200, delta=1, count=N
```

## Section 2: DuckDB

DuckDB is an in-process analytical database, often described as SQLite for analytics.
It queries Parquet, CSV, and JSON files where they sit and needs no server.

```bash
pip install duckdb
```

### Direct file queries

```python
import duckdb

# Query CSV directly
result = duckdb.sql("""
    SELECT
        DATE_TRUNC('month', created_at) AS month,
        COUNT(*) AS orders,
        SUM(total) AS revenue
    FROM read_csv_auto('orders.csv')
    GROUP BY 1
    ORDER BY 1
""").df()

# Query Parquet files (single or glob)
duckdb.sql("""
    SELECT COUNT(*), AVG(total)
    FROM read_parquet('data/orders/*.parquet')
    WHERE status = 'completed'
""").show()

# Query remote S3 files
duckdb.sql("""
    INSTALL httpfs;
    LOAD httpfs;
    SELECT * FROM read_parquet('s3://my-bucket/data/orders.parquet')
    LIMIT 100
""")
```

### In-memory and persistent mode

```python
import duckdb
import pandas as pd

# In-memory (default)
con = duckdb.connect()

# Persistent
con = duckdb.connect("analytics.duckdb")

# Register a Pandas DataFrame as a DuckDB table
df = pd.read_csv("large_file.csv")
con.register("orders_df", df)
result = con.execute("SELECT * FROM orders_df WHERE total > 100").df()

# Create persistent tables
con.execute("""
    CREATE TABLE IF NOT EXISTS orders AS
    SELECT * FROM read_parquet('s3://bucket/orders/*.parquet')
""")
```

### Advanced analytics with DuckDB

```python
import duckdb

con = duckdb.connect()

# Window functions — same syntax as PostgreSQL
result = con.execute("""
    WITH monthly AS (
        SELECT
            DATE_TRUNC('month', created_at) AS month,
            SUM(total) AS revenue
        FROM read_parquet('orders.parquet')
        GROUP BY 1
    )
    SELECT
        month,
        revenue,
        SUM(revenue) OVER (ORDER BY month) AS running_total,
        revenue / LAG(revenue) OVER (ORDER BY month) - 1 AS mom_growth
    FROM monthly
    ORDER BY month
""").df()

# PIVOT (DuckDB 0.8+): one column per status value.
# GROUP BY takes column names, not expressions, so compute the month in a subquery first.
result = con.execute("""
    PIVOT (
        SELECT DATE_TRUNC('month', created_at) AS month, status, total
        FROM read_parquet('orders.parquet')
    )
    ON status
    USING SUM(total)
    GROUP BY month
    ORDER BY month
""").df()
```

## Section 3: Apache Parquet

Parquet is the default file format for data lakes. Spark, DuckDB, Polars, Trino, Snowflake, BigQuery, and pandas all read it.

### Writing and reading Parquet with Python

```python
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

# Write Parquet with optimal settings
df = pd.read_csv("orders.csv")

# Convert to PyArrow table with explicit schema
schema = pa.schema([
    ("id", pa.int64()),
    ("customer_id", pa.int32()),
    ("status", pa.dictionary(pa.int8(), pa.utf8())),  # dict encoding for low-cardinality
    ("total", pa.float64()),
    ("created_at", pa.timestamp("us", tz="UTC")),
])

table = pa.Table.from_pandas(df, schema=schema)

# Write with compression and row groups
pq.write_table(
    table,
    "orders.parquet",
    compression="snappy",          # snappy: fast, good compression (default)
    # compression="zstd",          # zstd: better compression, slightly slower
    row_group_size=100_000,        # rows per row group (affects read performance)
)

# Write partitioned dataset (best practice for large data)
pq.write_to_dataset(
    table,
    root_path="data/orders/",
    partition_cols=["status"],     # one folder per status value
    # Creates: data/orders/status=completed/part-0.parquet
    #          data/orders/status=pending/part-0.parquet
)

# Read
table = pq.read_table("orders.parquet")
df = table.to_pandas()

# Read only specific columns (column pruning)
df = pq.read_table("orders.parquet", columns=["id", "total", "created_at"]).to_pandas()

# Read with filter pushdown (skips row groups)
df = pq.read_table(
    "orders.parquet",
    filters=[("status", "=", "completed"), ("total", ">", 100.0)]
).to_pandas()

# Read partitioned dataset
dataset = pq.ParquetDataset(
    "data/orders/",
    filters=[("status", "=", "completed")]  # only reads matching partitions
)
df = dataset.read().to_pandas()
```

### Parquet best practices

```python
# 1. Choose good partition columns
# GOOD: low-ish cardinality (10s to 1000s of values), often filtered
# (assumes year and month columns were derived from created_at first)
pq.write_to_dataset(table, "data/", partition_cols=["year", "month", "status"])
# BAD: high cardinality (never partition by user_id or order_id!)

# 2. Row group size: balance between parallelism and filter pushdown
# Small row groups (10K) → better filter pushdown, more metadata overhead
# Large row groups (1M)  → fewer row group stats, but bigger reads
# Sweet spot: 100K–500K rows

# 3. Use Polars for faster Parquet processing
import polars as pl

# A partitioned dataset keeps its files in status=.../ subfolders, so "data/orders/*.parquet"
# matches nothing. Point at the folder and let Polars read the partition values from the paths.
# scan_parquet is lazy: the filter and the column list are pushed down into the read.
(
    pl.scan_parquet("data/orders/", hive_partitioning=True)
    .select("id", "total", "status")      # column pruning
    .filter(pl.col("total") > 100)        # row-group skipping by min/max statistics
    .group_by("status")
    .agg(pl.col("total").sum())
    .collect()
)
```

## Section 4: Dimensional modeling (star schema)

Analytical warehouses usually model data as star schemas: one fact table at a declared grain, joined to denormalized dimension tables. Third normal form suits OLTP writes; a star schema suits scans and group-bys.

```
Normalized (OLTP):
  orders → order_items → products → categories
  Too many JOINs for analytics!

Star Schema (OLAP):
  Central FACT table surrounded by DIMENSION tables

                   ┌──────────────┐
                   │  dim_date    │
                   │  date_key PK │
                   └──────┬───────┘
                          │
  ┌──────────────┐    ┌───▼──────────────────┐    ┌──────────────┐
  │ dim_customer │    │   fact_orders         │    │ dim_product  │
  │ customer_key ├────┤ order_line_key PK     ├────┤ product_key  │
  │ full_name    │    │ order_id              │    │ name         │
  │              │    │ customer_key   FK      │    │              │
  │ country      │    │ product_key    FK      │    │ category     │
  │ segment      │    │ date_key       FK      │    │ brand        │
  └──────────────┘    │ quantity              │    └──────────────┘
                      │ unit_price            │
                      │ total_price           │
                      │ discount              │
                      └───────────────────────┘
```

```sql
-- Star schema SQL
-- Dimension tables: denormalized, descriptive
CREATE TABLE dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id  INTEGER,              -- source system key
    full_name    TEXT,
    email        TEXT,
    country      TEXT,
    city         TEXT,
    segment      TEXT,                 -- 'VIP', 'Regular', 'New'
    -- SCD Type 2 fields:
    valid_from   TIMESTAMPTZ,
    valid_to     TIMESTAMPTZ,
    is_current   BOOLEAN DEFAULT TRUE
);

CREATE TABLE dim_product (
    product_key  SERIAL PRIMARY KEY,
    product_id   INTEGER,              -- source system key
    name         TEXT,
    category     TEXT,
    brand        TEXT
);

CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,  -- 20240115: readable and sorts by date
    full_date    DATE NOT NULL,
    year         SMALLINT,
    quarter      SMALLINT,
    month        SMALLINT,
    month_name   TEXT,
    day_of_week  SMALLINT,
    is_weekend   BOOLEAN
);

-- Fill dim_date once for the years you need
INSERT INTO dim_date
SELECT TO_CHAR(d, 'YYYYMMDD')::int, d, EXTRACT(YEAR FROM d), EXTRACT(QUARTER FROM d),
       EXTRACT(MONTH FROM d), TO_CHAR(d, 'FMMonth'), EXTRACT(ISODOW FROM d), EXTRACT(ISODOW FROM d) >= 6
FROM generate_series('2020-01-01'::date, '2030-12-31'::date, interval '1 day') AS g(d);

-- Fact table: measurements, keys, no descriptions.
-- Grain: one row per order line (one product in one order).
CREATE TABLE fact_orders (
    order_line_key SERIAL PRIMARY KEY,
    order_id      INTEGER NOT NULL,     -- degenerate dimension: the source order number
    customer_key  INTEGER REFERENCES dim_customer(customer_key),
    product_key   INTEGER REFERENCES dim_product(product_key),
    date_key      INTEGER REFERENCES dim_date(date_key),
    quantity      INTEGER,
    unit_price    NUMERIC(10, 2),
    total_price   NUMERIC(10, 2),
    discount      NUMERIC(5, 2)
);

-- Analytics query on star schema: simple, fast
SELECT
    dc.country,
    dc.segment,
    dd.year,
    dd.month_name,
    SUM(fo.total_price)                                 AS revenue,
    COUNT(DISTINCT fo.order_id)                         AS orders,       -- not COUNT(*): that counts lines
    SUM(fo.total_price) / COUNT(DISTINCT fo.order_id)   AS avg_order_value  -- AVG(total_price) would be per line
FROM fact_orders fo
JOIN dim_customer dc ON fo.customer_key = dc.customer_key
JOIN dim_date     dd ON fo.date_key     = dd.date_key
JOIN dim_product  dp ON fo.product_key  = dp.product_key
WHERE dd.year = 2024
  AND dc.segment = 'VIP'
GROUP BY 1, 2, 3, 4
ORDER BY revenue DESC;
```

### Slowly changing dimensions (SCD)

```sql
-- SCD Type 2: keep history of changes
-- When a customer changes country, we keep the old record and add a new one

-- At most one current row per customer, enforced by the database
CREATE UNIQUE INDEX dim_customer_one_current ON dim_customer (customer_id) WHERE is_current;

-- SCD2 upsert procedure
CREATE OR REPLACE PROCEDURE upsert_dim_customer(
    p_customer_id INTEGER,
    p_full_name TEXT,
    p_country TEXT,
    p_segment TEXT
)
LANGUAGE plpgsql AS $$
DECLARE
    cur dim_customer%ROWTYPE;
BEGIN
    -- Lock the current version, if there is one
    SELECT * INTO cur
    FROM dim_customer
    WHERE customer_id = p_customer_id AND is_current
    FOR UPDATE;

    -- Nothing changed: do nothing, so reruns are harmless.
    -- IS NOT DISTINCT FROM treats NULL = NULL as equal; != would miss NULL -> 'DE'.
    IF FOUND
       AND cur.full_name IS NOT DISTINCT FROM p_full_name
       AND cur.country   IS NOT DISTINCT FROM p_country
       AND cur.segment   IS NOT DISTINCT FROM p_segment THEN
        RETURN;
    END IF;

    -- Something changed: expire the current version
    IF FOUND THEN
        UPDATE dim_customer
        SET valid_to = NOW(), is_current = FALSE
        WHERE customer_key = cur.customer_key;
    END IF;

    -- New customer or changed attributes: insert the new current version
    INSERT INTO dim_customer (customer_id, full_name, country, segment, valid_from, is_current)
    VALUES (p_customer_id, p_full_name, p_country, p_segment, NOW(), TRUE);
END;
$$;
```

## Section 5: Cloud analytical databases (concepts)

### Snowflake

```
Architecture:
  Storage layer    → S3/Azure Blob/GCS — Parquet files (micro-partitions)
  Compute layer    → Virtual Warehouses (independent, auto-suspend)
  Services layer   → metadata, optimizer, auth

Key features:
  - Separation of storage and compute (scale independently)
  - Zero-copy cloning (clone 10TB DB instantly — just metadata!)
  - Time Travel (query historical data: SELECT * FROM t AT(offset => -3600))
  - Automatic clustering (micro-partition pruning)
  - Semi-structured data: VARIANT type (like JSONB)
```

```sql
-- Snowflake-specific SQL
-- Time travel
SELECT * FROM orders AT (OFFSET => -60*60);  -- 1 hour ago
SELECT * FROM orders BEFORE (STATEMENT => 'statement_id');

-- Zero-copy clone
CREATE TABLE orders_backup CLONE orders;

-- VARIANT (semi-structured)
SELECT
    raw_data:order_id::INTEGER AS order_id,
    raw_data:customer.email::VARCHAR AS email
FROM events_raw;

-- Stream (CDC — change data capture)
CREATE STREAM orders_stream ON TABLE orders;
SELECT * FROM orders_stream WHERE METADATA$ACTION = 'INSERT';
```

### BigQuery

```sql
-- BigQuery-specific features

-- Partitioned tables (auto-managed)
CREATE TABLE `project.dataset.orders`
PARTITION BY DATE(created_at)
CLUSTER BY customer_id, status
AS SELECT * FROM `project.staging.orders`;

-- Approximate aggregations (for huge tables)
SELECT APPROX_COUNT_DISTINCT(customer_id) FROM orders;  -- much faster than COUNT(DISTINCT)
SELECT APPROX_QUANTILES(total, 100) FROM orders;        -- percentiles

-- Array and struct (nested/repeated fields)
SELECT
    order_id,
    items,                             -- ARRAY<STRUCT<...>>
    items[OFFSET(0)].product_id AS first_product
FROM orders;

-- UNNEST arrays
SELECT o.order_id, item.product_id, item.quantity
FROM orders o, UNNEST(o.items) AS item;
```

## Section 6: DuckDB advanced: ATTACH, COPY, and S3

```python
import duckdb

con = duckdb.connect("analytics.duckdb")

# ATTACH another DuckDB or SQLite file (joins across databases!)
con.execute("ATTACH 'other.duckdb' AS other_db")
con.execute("""
    SELECT a.*, b.extra_col
    FROM orders a
    JOIN other_db.ref_table b ON a.id = b.id
""")

# ATTACH a PostgreSQL database. The postgres extension can read and write;
# add READ_ONLY when you only mean to query it.
con.execute("""
    INSTALL postgres;
    LOAD postgres;
    ATTACH 'host=localhost dbname=ecommerce user=de password=de' AS pg (TYPE postgres, READ_ONLY);
""")
result = con.execute("SELECT * FROM pg.orders LIMIT 10").df()

# COPY TO — export results to files
con.execute("""
    COPY (
        SELECT country, SUM(total) AS revenue
        FROM orders
        WHERE status = 'completed'
        GROUP BY country
        ORDER BY revenue DESC
    ) TO 'revenue_by_country.parquet' (FORMAT PARQUET, COMPRESSION SNAPPY)
""")

con.execute("""
    COPY (SELECT * FROM orders LIMIT 10000)
    TO 'sample.csv' (FORMAT CSV, HEADER TRUE)
""")

# S3 credentials are configured as secrets (DuckDB 0.10+)
con.execute("""
    INSTALL httpfs; LOAD httpfs;
    -- explicit keys
    CREATE SECRET aws_keys (TYPE s3, KEY_ID 'AKIA...', SECRET '...', REGION 'us-east-1');
""")
# Or pick up credentials the way the AWS SDK does: environment, ~/.aws, or the
# IAM role of the EC2 instance or ECS task (needs the aws extension)
con.execute("CREATE SECRET aws_role (TYPE s3, PROVIDER credential_chain)")

# Query S3 directly (no download!)
df = con.execute("""
    SELECT status, COUNT(*), SUM(total)
    FROM read_parquet('s3://my-bucket/data/orders/*.parquet')
    WHERE created_at >= '2024-01-01'
    GROUP BY status
""").df()
```

## Section 7: When to use DuckDB vs Polars vs Pandas

```
┌────────────────┬───────────────────────────────┬──────────────────────────────┐
│                │ Best for                      │ Avoid when                   │
├────────────────┼───────────────────────────────┼──────────────────────────────┤
│ DuckDB         │ SQL analytics, Parquet/S3,    │ Row-by-row mutation, complex  │
│                │ joining across files/DBs,     │ Python logic per row          │
│                │ fast ad-hoc queries           │                              │
├────────────────┼───────────────────────────────┼──────────────────────────────┤
│ Polars         │ Pipeline transformations in   │ Ad-hoc SQL, joining across   │
│                │ Python code, lazy evaluation, │ multiple file sources        │
│                │ streaming large CSVs          │                              │
├────────────────┼───────────────────────────────┼──────────────────────────────┤
│ Pandas         │ Small data (<1M rows),        │ Large data, performance-     │
│                │ compatibility with ML libs    │ critical transforms          │
└────────────────┴───────────────────────────────┴──────────────────────────────┘

Rule of thumb:
  - Writing SQL? → DuckDB
  - Writing Python transforms in a pipeline? → Polars (lazy mode)
  - Interfacing with scikit-learn / statsmodels? → Pandas (convert at the end)
  - Data > single machine RAM? → Spark (Pillar 6)
```

```python
# Interop: DuckDB ↔ Polars ↔ Pandas (zero-copy via Arrow)
import duckdb, polars as pl, pandas as pd

# Polars → DuckDB: DuckDB finds the DataFrame by its Python variable name
df_pl = pl.read_parquet("orders.parquet")
result = duckdb.sql("SELECT status, SUM(total) FROM df_pl GROUP BY status").df()

# DuckDB → Polars (.pl() is a method of the relation that duckdb.sql returns)
result_pl = duckdb.sql("SELECT * FROM read_parquet('orders.parquet')").pl()

# DuckDB → Pandas
result_pd = duckdb.sql("SELECT * FROM df_pl LIMIT 1000").df()
```

## Section 8: Time-series stores and as-of joins

Most data at a quant firm is time series: ticks, quotes, daily prices, fundamentals with release dates, alternative data with event times. Three questions come up in almost every design discussion: where to store it, how to lay it out on disk, and how to join two series that do not share timestamps.

### Picking a store

| Store | Fits when | Watch out for |
|---|---|---|
| PostgreSQL | Reference data, metadata, moderate daily data (millions of rows), transactional corrections | Scans over billions of rows; row storage reads every column |
| TimescaleDB (Postgres extension) | You want SQL, joins, and transactions from Postgres plus time partitioning (hypertables), columnar compression of old chunks, and continuous aggregates | Write rates in the millions of rows per second; compressed chunks are expensive to update |
| ClickHouse | High insert rates of append-mostly events, sub-second aggregations for many concurrent users, a long history on one cluster | Updates and deletes are asynchronous mutations; joins between two large tables need care; dedup is eventual |
| DuckDB on Parquet | One researcher or one job scanning files on local disk or S3; no server to run | Many concurrent writers; it is a library inside one process |
| Snowflake / BigQuery | Shared warehouse for many teams, elastic compute, SQL-first analysts | Cost per scan; latency of seconds, not milliseconds |
| kdb+/q | Tick data in many banks and trading firms: in-memory and on-disk columnar tables with very fast as-of joins | Commercial license; the q language is a skill of its own |

### ClickHouse MergeTree in one page

A `MergeTree` table stores each insert as an immutable part, sorted by the table's `ORDER BY` key. Background merges combine parts into bigger sorted parts. The primary index is sparse: one entry per granule of 8,192 rows, so it fits in memory even for trillions of rows, and a query reads only the granules whose key range can match.

- `ORDER BY` is the main design decision. Put the columns you filter on with equality first, usually lower cardinality first, and time last: `(symbol, ts)`. A query on one symbol over a day then reads a contiguous range.
- `PARTITION BY` exists for data management (drop a month, move old data to cheaper disks), not for speed. Monthly partitions are typical; thousands of partitions slow every insert and merge.
- Insert in batches (thousands of rows or more per insert, or async inserts). One insert per row creates one part per row and the merges fall behind ("too many parts").

```sql
-- Ticks loaded from Kafka at least once: replays insert the same row again.
CREATE TABLE ticks
(
    symbol      LowCardinality(String),
    ts          DateTime64(6, 'UTC'),
    seq_no      UInt64,
    price       Decimal(18, 6),
    size        UInt32,
    venue       LowCardinality(String),
    ingested_at DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(ingested_at)   -- keeps the latest row per ORDER BY key
PARTITION BY toYYYYMM(ts)
ORDER BY (symbol, ts, seq_no)
TTL toDateTime(ts) + INTERVAL 5 YEAR;

-- ReplacingMergeTree removes duplicates only when parts merge, which happens
-- eventually. For an exact answer, deduplicate at read time:
SELECT count() FROM ticks FINAL WHERE symbol = 'AAPL' AND ts >= '2024-01-15';
```

Pre-aggregate one-minute bars with a materialized view. A ClickHouse materialized view is an insert trigger: it runs on each inserted block and writes the result into a target table.

```sql
CREATE TABLE bars_1m
(
    symbol LowCardinality(String),
    minute DateTime('UTC'),
    open   AggregateFunction(argMin, Decimal(18, 6), DateTime64(6, 'UTC')),
    high   SimpleAggregateFunction(max, Decimal(18, 6)),
    low    SimpleAggregateFunction(min, Decimal(18, 6)),
    close  AggregateFunction(argMax, Decimal(18, 6), DateTime64(6, 'UTC')),
    volume SimpleAggregateFunction(sum, UInt64)
)
ENGINE = AggregatingMergeTree
ORDER BY (symbol, minute);

CREATE MATERIALIZED VIEW bars_1m_mv TO bars_1m AS
SELECT
    symbol,
    toStartOfMinute(ts)    AS minute,
    argMinState(price, ts) AS open,
    max(price)             AS high,
    min(price)             AS low,
    argMaxState(price, ts) AS close,
    sum(toUInt64(size))    AS volume
FROM ticks
GROUP BY symbol, minute;

-- Read: partial aggregates from different inserts are merged at query time.
SELECT symbol, minute,
       argMinMerge(open)  AS open,
       max(high)          AS high,
       min(low)           AS low,
       argMaxMerge(close) AS close,
       sum(volume)        AS volume
FROM bars_1m
WHERE symbol = 'AAPL' AND minute >= '2024-01-15 14:30:00'
GROUP BY symbol, minute
ORDER BY minute;
```

The view sees each insert, not the deduplicated table. If a Kafka replay inserts the same ticks twice, `ticks` eventually collapses them but `bars_1m` has already counted the volume twice. Either make retried inserts identical so ClickHouse's insert deduplication drops them (same block contents, or the same `insert_deduplication_token`), or treat the bars as derived data you can rebuild for a day from `ticks FINAL`. Being able to explain this is a good signal in an interview.

### As-of joins

A trade at 14:30:00.123 has no quote with exactly that timestamp. An as-of join matches each row to the latest row of the other series at or before its time. It is also how you join prices to fundamentals without look-ahead: each price row gets the latest report that had been published by that date.

```sql
-- DuckDB
SELECT t.symbol, t.ts, t.price, q.bid, q.ask
FROM trades t
ASOF LEFT JOIN quotes q
  ON t.symbol = q.symbol AND t.ts >= q.ts;

-- ClickHouse (same idea, same shape)
SELECT t.symbol, t.ts, t.price, q.bid, q.ask
FROM trades AS t
ASOF LEFT JOIN quotes AS q
  ON t.symbol = q.symbol AND t.ts >= q.ts;

-- PostgreSQL has no ASOF JOIN: use LATERAL with an index on quotes (symbol, ts)
SELECT t.symbol, t.ts, t.price, q.bid, q.ask
FROM trades t
LEFT JOIN LATERAL (
    SELECT bid, ask
    FROM quotes q
    WHERE q.symbol = t.symbol AND q.ts <= t.ts
    ORDER BY q.ts DESC
    LIMIT 1
) q ON true;
```

```python
# Polars: both frames must be sorted by the "on" column
import polars as pl

matched = trades.sort("ts").join_asof(
    quotes.sort("ts"),
    on="ts",
    by="symbol",
    strategy="backward",   # latest quote at or before the trade
    tolerance="5s",        # no match if the latest quote is older than 5 seconds
)
```

Set a tolerance. Without one, a trade after a trading halt silently matches a quote from hours earlier, and the spread you compute looks fine but is wrong.

## Exercises

### Exercise 1: DuckDB analytics
Download a public dataset (NYC Taxi data: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
in Parquet format. Use DuckDB to:
- Find the top 10 busiest pickup locations
- Calculate average fare by hour of day
- Compute month-over-month revenue growth

### Exercise 2: Build a star schema
Take the e-commerce schema from Pillar 1 and transform it into a star schema:
- Create `dim_customer`, `dim_product`, `dim_date`, `fact_orders`
- Write an ETL query to populate fact_orders from the OLTP tables
- Write 3 analytics queries against the star schema

### Exercise 3: Parquet optimization
1. Write a 10M row DataFrame to Parquet with different settings (row_group_size, compression)
2. Measure read time for a filtered query with each setting
3. Demonstrate column pruning vs full scan performance difference

### Exercise 4: Trades to quotes
Generate one day of synthetic quotes (bid/ask every 100 ms for 50 symbols, with a 10-minute gap for one symbol) and trades at random times.
1. Attach the prevailing quote to each trade with DuckDB `ASOF JOIN` and with Polars `join_asof`; check that both give the same rows.
2. Add a 5-second tolerance and count the trades inside the gap that now match nothing.
3. Write the PostgreSQL `LATERAL` version, load the data, and compare `EXPLAIN ANALYZE` with and without an index on `quotes (symbol, ts)`.

## Interview Q&A

Answer aloud first, then open the answer.

1. Why is columnar storage faster for `SELECT AVG(revenue) FROM orders`?
   <details><summary>Answer</summary>

   Only the `revenue` column is read, not whole rows. Values of one type sit together, compress well, and are processed in vectorized batches. A row store has to read every column of every row.

   </details>

2. What is dictionary encoding in Parquet?
   <details><summary>Answer</summary>

   Repeated values are replaced by small integer codes pointing into a per-column-chunk dictionary of distinct values. It works best for low-cardinality columns (country, status) and is combined with run-length/bit-packing. Writers fall back to plain encoding if the dictionary grows too large.

   </details>

3. What is a row group and why does its size matter?
   <details><summary>Answer</summary>

   A horizontal chunk of rows inside a Parquet file, with one column chunk per column and min/max statistics. Larger groups compress better and mean fewer seeks; smaller groups allow finer skipping and parallelism and need less memory per reader. Very small groups add metadata overhead.

   </details>

4. What is partition pruning?
   <details><summary>Answer</summary>

   Skipping whole partitions (table partitions or directories like `date=2024-01-15/`) whose partition values cannot match the filter, so they are never read.

   </details>

5. What is the difference between a star schema and a snowflake schema?
   <details><summary>Answer</summary>

   Star: the fact table joins directly to denormalized dimension tables, one join per dimension. Snowflake: dimensions are normalized into sub-dimensions (product → category), with less redundancy but more joins. Star is the usual choice for analytics.

   </details>

6. What is a Slowly Changing Dimension (SCD) Type 2?
   <details><summary>Answer</summary>

   A dimension that keeps full history. A change inserts a new row with a new surrogate key and `valid_from`/`valid_to` (or `is_current`) and closes the old row, so each fact points to the version that was valid at event time.

   </details>

7. What is a fact table and what does it contain?
   <details><summary>Answer</summary>

   Measurements of a business process at a declared grain (one row per order line, per trade), with foreign keys to dimensions and numeric measures such as quantity and amount. Common types: transaction, periodic snapshot, accumulating snapshot.

   </details>

8. What makes DuckDB special compared to PostgreSQL?
   <details><summary>Answer</summary>

   It runs inside your process (no server), uses a columnar, vectorized engine built for analytics, and reads Parquet/CSV/Arrow/pandas in place. PostgreSQL is a client/server row store built for concurrent transactional writes.

   </details>

9. What is Snowflake's Virtual Warehouse and why is it useful?
   <details><summary>Answer</summary>

   A named compute cluster that runs queries against shared storage. It can be resized, started, and suspended independently; separate warehouses isolate workloads (ETL vs BI), and you pay only while it runs.

   </details>

10. When would you choose columnar storage over row storage?
   <details><summary>Answer</summary>

   For read-heavy analytics: scans and aggregations over many rows but few columns, append-mostly data, and a need for compression. Use row storage for transactional workloads with point lookups and frequent updates.

   </details>

11. How do you choose the `ORDER BY` key of a ClickHouse MergeTree table for tick data?
   <details><summary>Answer</summary>

   From the queries. Most tick queries filter on one or a few symbols over a time range, so `ORDER BY (symbol, ts)` keeps each symbol's rows contiguous and lets the sparse index skip everything else. Put equality-filtered columns first and time last; add a tie-breaker such as `seq_no` if you use ReplacingMergeTree, because the sort key is also the dedup key. `PARTITION BY toYYYYMM(ts)` is for retention and moving old data, not for query speed.

   </details>

12. What is an as-of join and where does it go wrong?
   <details><summary>Answer</summary>

   It matches each row to the most recent row of another series at or before the same time, by key: trades to the prevailing quote, prices to the latest published fundamentals. It goes wrong in three ways: with no tolerance it matches stale data across halts and gaps; joining on the wrong time column (the period a report covers instead of when it was published) brings in look-ahead bias; and if the right side has duplicate timestamps per key, the match is arbitrary unless you add a tie-breaker.

   </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| Too many small Parquet files | Write fewer, larger files: `coalesce`/`repartition` before writing in Spark, batch appends instead of writing per micro-batch, and target 128 MB to 1 GB per file. Compact existing tables with `OPTIMIZE` (Delta) or `rewrite_data_files` (Iceberg). Row group size does not change the file count |
| Filter pushdown not working (full scan despite predicate) | Ensure column statistics exist in row-group metadata; use `pyarrow.parquet.read_table(..., filters=[...])`; don't apply filters after reading |
| High-cardinality partition column creates explosion of tiny files | Never partition by `user_id` or `order_id`; use low-cardinality columns (`year`, `month`, `status`) |
| Columnar store slow for point lookups (single-row fetch) | Columnar is for analytics: keep OLTP data in PostgreSQL; use columnar store for aggregations only |
| Star schema query slow due to too many JOINs | Pre-aggregate into Gold tables; use materialized views; ensure fact table uses surrogate integer keys (not strings) |
| SCD Type 2 accidentally returns multiple current rows | Add a partial unique index `ON dim_table (source_id) WHERE is_current` so the database refuses a second current row, and make the load skip unchanged rows; filtering on `is_current` only hides the duplicates |
| DuckDB out-of-memory on large Parquet scans | Set `memory_limit` and `temp_directory` so large joins and sorts spill to disk; `SET preserve_insertion_order = false` for big exports; select only the columns you need |
| Pandas `read_csv` OOM on large files | Use Polars `scan_csv` (lazy) or DuckDB `read_csv_auto`; both stream without loading into RAM |
| ClickHouse "too many parts" errors | Inserts are too small or too frequent. Batch rows (thousands or more per insert) or turn on `async_insert`; check that `PARTITION BY` is not too fine (daily partitions over years means thousands of partitions) |
| ClickHouse returns duplicate rows from a ReplacingMergeTree | Deduplication happens at merge time, eventually. Query with `FINAL` or `argMax(col, version)` grouped by key when you need exact results |
| As-of join matches stale quotes | Add a tolerance (`tolerance=` in Polars, a time-difference filter in SQL) and count how many rows matched nothing |
| Snowflake Virtual Warehouse costs spiking | Suspend warehouses when idle (`AUTO_SUSPEND = 60`); use smaller warehouse for ad-hoc queries |
| Dictionary encoding not compressing well | The column has too many distinct values per column chunk, so the writer falls back to plain encoding. Sort the data by that column (or a correlated one) before writing so runs repeat, or use delta encoding for sorted integers and timestamps |

## GitHub practice repos

| Repo | Stars | What to do |
|------|----|-----------|
| [danielbeach/data-engineering-practice](https://github.com/danielbeach/data-engineering-practice) | 3k | Exercises 8 & 9: DuckDB analytics + Polars lazy computation map directly to this pillar |
| [DataTalksClub/data-engineering-zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp) | 47k | Week 03 (BigQuery data warehouse): the cloud-native columnar store perspective (partitioning, clustering, approximate aggregates) |

## Key links

- [DuckDB docs](https://duckdb.org/docs/)
- [Parquet documentation](https://parquet.apache.org/documentation/latest/)
- [ClickHouse: choosing a primary key](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)
- [ClickHouse: MergeTree engine family](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)
- [DuckDB: ASOF JOIN](https://duckdb.org/docs/sql/query_syntax/from#as-of-joins)
- [TimescaleDB docs](https://docs.timescale.com/)
- [Snowflake docs](https://docs.snowflake.com/)
- [BigQuery docs](https://cloud.google.com/bigquery/docs)
- [Kimball vs Inmon, a short overview (ThoughtSpot)](https://www.thoughtspot.com/data-trends/analytics/kimball-vs-inmon-data-warehouse)
