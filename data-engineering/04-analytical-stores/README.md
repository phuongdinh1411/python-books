# Pillar 4 — Analytical & Columnar Stores

> **Duration:** 1 week | **Priority:** 🟡 Medium-High

## In 60 seconds

- **Columnar storage** reads only the columns a query needs and compresses well, so scans and aggregations are fast; single-row updates are slow.
- **Parquet** stores each column in row groups with min/max statistics and dictionary/RLE encoding, so readers skip columns (projection pushdown) and row groups (predicate pushdown).
- **DuckDB** is an in-process columnar engine ("SQLite for analytics") that queries Parquet, CSV, and DataFrames in place.
- **Dimensional modeling:** facts hold measures at a declared grain; dimensions describe them; SCD Type 2 keeps history with `valid_from`/`valid_to`.
- **Cloud warehouses** separate storage from compute (Snowflake virtual warehouses, BigQuery slots).

**Do not confuse**

| Pair | Difference |
|---|---|
| OLTP vs OLAP | Many small reads/writes, normalized, row storage vs large scans and aggregations, denormalized, columnar. |
| Star vs snowflake schema | Denormalized dimensions, one join each vs normalized sub-dimensions, more joins. |
| SCD Type 1 vs Type 2 | Overwrite the attribute vs insert a new version row. |
| Partition pruning vs row-group skipping | Skips whole partitions/directories vs skips chunks inside a file by min/max stats. |

**Priority:** Must — Sections 1, 3, 4 · Should — 2, 7 · Later — 5, 6

> **Say this in the interview:** "Columnar formats win on scans because they read only the needed columns and skip row groups by min/max statistics. I model with a fact table at an explicit grain and SCD2 dimensions where history matters."

---

## 🎯 Learning Objectives

- Understand WHY columnar storage is faster for analytics
- Use DuckDB for fast local analytics on Parquet / CSV / S3
- Understand the architecture of Snowflake, BigQuery, and Redshift
- Know when to use OLTP (PostgreSQL) vs OLAP (columnar) stores
- Design star and snowflake schemas for analytics workloads
- Use Apache Parquet as the universal analytics file format

---

## 📚 Resources

| Resource | Type | Free? |
|----------|------|-------|
| [DuckDB Docs](https://duckdb.org/docs/) | 📄 Docs | ✅ Free |
| [Apache Parquet Official Docs](https://parquet.apache.org/documentation/latest/) | 📄 Docs | ✅ Free |
| [Apache Parquet format explainer — Databricks](https://www.databricks.com/glossary/what-is-parquet) | 📄 Article | ✅ Free |
| [Snowflake Architecture Docs](https://docs.snowflake.com/en/user-guide/intro-key-concepts) | 📄 Docs | ✅ Free |
| [BigQuery Docs](https://cloud.google.com/bigquery/docs) | 📄 Docs | ✅ Free |
| [Kimball Dimensional Modeling Techniques (PDF — archived)](https://www.thoughtspot.com/data-trends/analytics/kimball-vs-inmon-data-warehouse) | 📄 Article | ✅ Free |
| [Star Schema — mode.com tutorial](https://mode.com/sql-tutorial/sql-business-analytics/) | 📄 Tutorial | ✅ Free |

> 💡 **Optional paid book:** *Designing Data-Intensive Applications* Ch 3 — Martin Kleppmann (O'Reilly)

---

## Section 1 — Row vs Columnar Storage

### Why Columnar Is Faster for Analytics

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

### Compression Ratios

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

---

## Section 2 — DuckDB (The Local Analytical Engine)

DuckDB is an **in-process** analytical database — think SQLite but for analytics.
Runs queries directly on Parquet, CSV, JSON files. Zero infrastructure needed.

```bash
pip install duckdb
```

### Direct File Queries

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

### In-Memory and Persistent Mode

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

### Advanced Analytics with DuckDB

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

# PIVOT (DuckDB 0.8+)
result = con.execute("""
    PIVOT orders
    ON status
    USING SUM(total)
    GROUP BY DATE_TRUNC('month', created_at)
""").df()
```

---

## Section 3 — Apache Parquet (The Universal Analytics Format)

Parquet is the standard file format for data lakes. Every data tool understands it.

### Writing and Reading Parquet with Python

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

### Parquet Best Practices

```python
# 1. Choose good partition columns
# GOOD: low-ish cardinality (10s to 1000s of values), often filtered
pq.write_to_dataset(table, "data/", partition_cols=["year", "month", "status"])
# BAD: high cardinality (never partition by user_id or order_id!)

# 2. Row group size: balance between parallelism and filter pushdown
# Small row groups (10K) → better filter pushdown, more metadata overhead
# Large row groups (1M)  → fewer row group stats, but bigger reads
# Sweet spot: 100K–500K rows

# 3. Use Polars for faster Parquet processing
import polars as pl

df = pl.read_parquet(
    "data/orders/*.parquet",
    columns=["id", "total", "status"],   # column pruning
)
df.filter(pl.col("total") > 100).group_by("status").agg(pl.col("total").sum())
```

---

## Section 4 — Dimensional Modeling (Star Schema)

Analytics databases are designed with **star schemas**, not normalized schemas.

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
  │ customer_key ├────┤ order_key      PK     ├────┤ product_key  │
  │ full_name    │    │ customer_key   FK      │    │ name         │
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

-- Fact table: measurements, keys, no descriptions
CREATE TABLE fact_orders (
    order_key     SERIAL PRIMARY KEY,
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
    SUM(fo.total_price)   AS revenue,
    COUNT(DISTINCT fo.order_key) AS orders,
    AVG(fo.total_price)   AS avg_order_value
FROM fact_orders fo
JOIN dim_customer dc ON fo.customer_key = dc.customer_key
JOIN dim_date     dd ON fo.date_key     = dd.date_key
JOIN dim_product  dp ON fo.product_key  = dp.product_key
WHERE dd.year = 2024
  AND dc.segment = 'VIP'
GROUP BY 1, 2, 3, 4
ORDER BY revenue DESC;
```

### Slowly Changing Dimensions (SCD)

```sql
-- SCD Type 2: keep history of changes
-- When a customer changes country, we keep the old record and add a new one

-- SCD2 upsert procedure
CREATE OR REPLACE PROCEDURE upsert_dim_customer(
    p_customer_id INTEGER,
    p_full_name TEXT,
    p_country TEXT,
    p_segment TEXT
)
LANGUAGE plpgsql AS $$
DECLARE
    existing_key INTEGER;
BEGIN
    -- Check if current record is different
    SELECT customer_key INTO existing_key
    FROM dim_customer
    WHERE customer_id = p_customer_id
      AND is_current = TRUE
      AND (full_name != p_full_name OR country != p_country OR segment != p_segment);

    IF FOUND THEN
        -- Expire old record
        UPDATE dim_customer
        SET valid_to = NOW(), is_current = FALSE
        WHERE customer_key = existing_key;

        -- Insert new record
        INSERT INTO dim_customer (customer_id, full_name, country, segment, valid_from, is_current)
        VALUES (p_customer_id, p_full_name, p_country, p_segment, NOW(), TRUE);
    ELSIF NOT FOUND THEN
        -- No current record exists — insert fresh
        INSERT INTO dim_customer (customer_id, full_name, country, segment, valid_from, is_current)
        VALUES (p_customer_id, p_full_name, p_country, p_segment, NOW(), TRUE)
        ON CONFLICT DO NOTHING;
    END IF;
END;
$$;
```

---

## Section 5 — Cloud Analytical Databases (Concepts)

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

---

## Section 6 — DuckDB Advanced: ATTACH, COPY, and S3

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

# ATTACH a PostgreSQL database (read-only via postgres scanner)
con.execute("""
    INSTALL postgres;
    LOAD postgres;
    ATTACH 'host=localhost dbname=ecommerce user=de password=de' AS pg (TYPE postgres);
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

# S3 access with credentials
con.execute("""
    INSTALL httpfs; LOAD httpfs;
    SET s3_region = 'us-east-1';
    SET s3_access_key_id = 'AKIA...';
    SET s3_secret_access_key = '...';
    -- Or use IAM role on EC2/ECS (no keys needed):
    SET s3_use_ssl = true;
""")

# Query S3 directly (no download!)
df = con.execute("""
    SELECT status, COUNT(*), SUM(total)
    FROM read_parquet('s3://my-bucket/data/orders/*.parquet')
    WHERE created_at >= '2024-01-01'
    GROUP BY status
""").df()
```

---

## Section 7 — When to Use DuckDB vs Polars vs Pandas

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

# Polars → DuckDB
df_pl = pl.read_parquet("orders.parquet")
result = duckdb.execute("SELECT status, SUM(total) FROM df_pl GROUP BY status").df()

# DuckDB → Polars
result_pl = duckdb.execute("SELECT * FROM read_parquet('orders.parquet')").pl()

# DuckDB → Pandas
result_pd = duckdb.execute("SELECT * FROM orders LIMIT 1000").df()
```

---

## 🏋️ Exercises

### Exercise 1 — DuckDB Analytics
Download a public dataset (NYC Taxi data: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
in Parquet format. Use DuckDB to:
- Find the top 10 busiest pickup locations
- Calculate average fare by hour of day
- Compute month-over-month revenue growth

### Exercise 2 — Build a Star Schema
Take the e-commerce schema from Pillar 1 and transform it into a star schema:
- Create `dim_customer`, `dim_product`, `dim_date`, `fact_orders`
- Write an ETL query to populate fact_orders from the OLTP tables
- Write 3 analytics queries against the star schema

### Exercise 3 — Parquet Optimization
1. Write a 10M row DataFrame to Parquet with different settings (row_group_size, compression)
2. Measure read time for a filtered query with each setting
3. Demonstrate column pruning vs full scan performance difference

---

## ✅ Interview Q&A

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

---

## ⚠️ Common Challenges & Approaches

| Challenge | Approach |
|-----------|----------|
| **Too many small Parquet files** | Increase `row_group_size` (100K–500K rows); run periodic compaction (`OPTIMIZE` in Delta, `rewrite_data_files` in Iceberg) |
| **Filter pushdown not working (full scan despite predicate)** | Ensure column statistics exist in row-group metadata; use `pyarrow.parquet.read_table(..., filters=[...])`; don't apply filters after reading |
| **High-cardinality partition column creates explosion of tiny files** | Never partition by `user_id` or `order_id`; use low-cardinality columns (`year`, `month`, `status`) |
| **Columnar store slow for point lookups (single-row fetch)** | Columnar is for analytics — keep OLTP data in PostgreSQL; use columnar store for aggregations only |
| **Star schema query slow due to too many JOINs** | Pre-aggregate into Gold tables; use materialized views; ensure fact table uses surrogate integer keys (not strings) |
| **SCD Type 2 accidentally returns multiple current rows** | Always filter `WHERE is_current = TRUE`; add partial unique index `ON dim_table (source_id) WHERE is_current = TRUE` |
| **DuckDB out-of-memory on large Parquet scans** | Switch to lazy mode (`scan_parquet` not `read_parquet`); project only needed columns; use `LIMIT` during development |
| **Pandas `read_csv` OOM on large files** | Use Polars `scan_csv` (lazy) or DuckDB `read_csv_auto`; both stream without loading into RAM |
| **Snowflake Virtual Warehouse costs spiking** | Suspend warehouses when idle (`AUTO_SUSPEND = 60`); use smaller warehouse for ad-hoc queries |
| **Dictionary encoding not compressing well** | Column has too many distinct values — use delta/RLE encoding or hash-partition to reduce cardinality per file |

---

## 🐙 GitHub Practice Repos

| Repo | ⭐ | What to do |
|------|----|-----------|
| [danielbeach/data-engineering-practice](https://github.com/danielbeach/data-engineering-practice) | 3k | **Exercises 8 & 9** — DuckDB analytics + Polars lazy computation map directly to this pillar |
| [DataTalksClub/data-engineering-zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp) | 47k | **Week 03** (BigQuery data warehouse) — the cloud-native columnar store perspective (partitioning, clustering, approximate aggregates) |

---

## 🔗 Key Links

- https://duckdb.org/docs/
- https://parquet.apache.org/documentation/latest/
- https://docs.snowflake.com/
- https://cloud.google.com/bigquery/docs
- https://www.thoughtspot.com/data-trends/analytics/kimball-vs-inmon-data-warehouse (Kimball vs Inmon modeling overview — free article)
