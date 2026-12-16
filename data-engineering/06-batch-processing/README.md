# Pillar 6: Batch processing (Spark & Polars)

> Duration: 2 weeks. Priority: critical.

## In 60 seconds

- Spark: the driver plans; executors run one task per partition. Transformations are lazy; an action triggers a job, split into stages at shuffle boundaries.
- Shuffles are the main cost (serialization, disk, network): filter and select early, broadcast small tables, avoid unnecessary `repartition`.
- Skew: one key holds most rows, so one task runs far longer. Spot it in the Spark UI (max vs median task time); fix with AQE skew-join handling, salting, or treating hot keys separately.
- Prefer built-in functions. Python UDFs ship every row to a Python worker; Pandas UDFs batch rows through Arrow (and Spark 4 uses Arrow for plain Python UDFs by default too).
- Polars for single-machine data: no cluster overhead.

### Do not confuse

| Pair | Difference |
|---|---|
| Transformation vs action | Builds the plan (`filter`, `join`) vs runs it (`count`, `write`). |
| Narrow vs wide transformation | No data movement vs requires a shuffle. |
| `repartition` vs `coalesce` | Full shuffle to n even partitions vs merge partitions without a shuffle (decrease only). |
| `cache` vs `checkpoint` | Keeps data and lineage vs writes data out and truncates lineage. |
| Python UDF vs Pandas UDF | One value per call (pickled per row before Spark 4, Arrow batches by default in Spark 4) vs a whole pandas Series per call. |

Priority: study sections 1, 2, 3 first, then 4, 5. Section 6 can wait.

> Say this in the interview: "I look for shuffles and skew first: filter and project early, broadcast the small side, and check the Spark UI for one task much slower than the median."

## Learning objectives

- Understand Spark's distributed execution model (RDD, DataFrame, Catalyst)
- Write PySpark jobs for large-scale batch transformations
- Use Polars for fast single-machine processing (pandas replacement)
- Optimize Spark jobs: partitioning, caching, broadcast joins, avoid shuffles
- Read/write Parquet, Delta Lake, and databases in Spark

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [*Learning Spark 2nd Ed* (free PDF from Databricks)](https://www.databricks.com/resources/ebook/learning-spark-lightning-fast-data-analytics) | Book | Free (registration required) |
| [PySpark Official Docs](https://spark.apache.org/docs/latest/api/python/) | Docs | Free |
| [Spark SQL & DataFrames Guide](https://spark.apache.org/docs/latest/sql-programming-guide.html) | Docs | Free |
| [Polars User Guide](https://docs.pola.rs/) | Docs | Free |
| [Data + AI Summit talks (Databricks YouTube channel)](https://www.youtube.com/@Databricks) | Videos | Free |
| [Spark Performance Tuning Guide](https://spark.apache.org/docs/latest/tuning.html) | Docs | Free |

## Section 1: Spark architecture

```
Driver Program
  │   Creates SparkContext, SparkSession
  │   Builds execution plan (DAG of transformations)
  │   Sends tasks to Cluster Manager
  │
  ├─→ Cluster Manager (YARN / Kubernetes / Spark Standalone)
  │       Allocates resources (Executors)
  │
  └─→ Executor 1 ──→ Task 1, Task 2, Task 3  (each task = one partition)
      Executor 2 ──→ Task 4, Task 5, Task 6
      Executor 3 ──→ Task 7, Task 8, Task 9

Partition  = one chunk of data (aim for 128MB–1GB per partition)
Stage      = set of tasks with no shuffle boundary
Shuffle    = redistribute data across executors (expensive!)
```

### Lazy evaluation

```python
from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("ETL Job") \
    .config("spark.sql.shuffle.partitions", "200") \
    .getOrCreate()

# TRANSFORMATIONS are lazy — no work done yet
df = spark.read.parquet("s3://bucket/orders/")            # 1. read
df2 = df.filter("status = 'completed'")                  # 2. filter
df3 = df2.groupBy("customer_id").agg({"total": "sum"})   # 3. aggregate

# ACTION triggers execution — all steps run now
df3.write.parquet("s3://bucket/output/")                  # trigger!
df3.show()                                                 # trigger!
df3.count()                                                # trigger!

# Check the execution plan BEFORE running
df3.explain(mode="formatted")  # shows physical plan, optimizations applied
```

## Section 2: PySpark DataFrames

### Reading data

```python
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, IntegerType, StringType, DoubleType, TimestampType

spark = SparkSession.builder.appName("ETL").getOrCreate()

# Explicit schema (always better than inferSchema for large files)
schema = StructType([
    StructField("id", IntegerType(), nullable=False),
    StructField("customer_id", IntegerType(), nullable=True),
    StructField("status", StringType(), nullable=True),
    StructField("total", DoubleType(), nullable=True),
    StructField("created_at", TimestampType(), nullable=True),
])

# CSV
df = spark.read.csv("orders.csv", schema=schema, header=True)

# Parquet (preferred — has schema embedded)
df = spark.read.parquet("s3://bucket/orders/year=2024/month=*/")

# JSON
df = spark.read.json("events.json")

# JDBC (database)
df = spark.read.jdbc(
    url="jdbc:postgresql://host:5432/mydb",
    table="orders",
    properties={"user": "user", "password": "pass", "driver": "org.postgresql.Driver"},
    column="id",                   # partition column; PySpark's jdbc() calls it column=
    lowerBound=1,                  # bounds only split the range into strides; rows
    upperBound=10_000_000,         # outside them are still read, by the first and last task
    numPartitions=10,              # read in parallel
)
# The option-style API uses the JDBC option names instead:
# spark.read.format("jdbc").option("partitionColumn", "id").option("lowerBound", 1)...
```

### Transformations

```python
from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Filter and select
df = orders.filter(
    (F.col("status") == "completed") &
    (F.col("total") > 0) &
    (F.col("created_at") >= F.lit("2024-01-01").cast("timestamp"))
).select("id", "customer_id", "total", "created_at")

# Derived columns
df = orders.withColumn(
    "total_cents", (F.col("total") * 100).cast("integer")
).withColumn(
    "order_month", F.date_trunc("month", F.col("created_at"))
).withColumn(
    "is_high_value", F.when(F.col("total") >= 1000, True).otherwise(False)
).withColumn(
    "clean_status", F.lower(F.trim(F.col("status")))
).drop("raw_status")

# Null handling (before the rename below, while the column is still customer_id)
df = df.fillna({"status": "unknown", "total": 0.0})
df = df.dropna(subset=["id", "customer_id"])

# Type casting
df = df.withColumn("total", F.col("total").cast("double"))

# Rename
df = df.withColumnRenamed("customer_id", "cust_id")

# String operations
df = df.withColumn(
    "email_domain",
    F.regexp_extract(F.col("email"), "@(.+)$", 1)
)
```

### Aggregations

```python
from pyspark.sql import functions as F

# Group by with multiple aggregations
result = orders.groupBy("customer_id", "status").agg(
    F.count("id").alias("order_count"),
    F.sum("total").alias("total_revenue"),
    F.avg("total").alias("avg_order"),
    F.min("created_at").alias("first_order"),
    F.max("created_at").alias("last_order"),
    F.approx_count_distinct("product_id").alias("unique_products"),
    F.percentile_approx("total", 0.5).alias("median_total"),
)

# Pivot
pivoted = orders.groupBy("customer_id").pivot("status").agg(F.sum("total"))
# Creates columns: customer_id | completed | pending | cancelled

# Window functions
window_spec = Window.partitionBy("customer_id").orderBy("created_at")

enriched = orders.withColumn(
    "row_num", F.row_number().over(window_spec)
).withColumn(
    "running_total", F.sum("total").over(window_spec)
).withColumn(
    "prev_order_total", F.lag("total", 1).over(window_spec)
).withColumn(
    "cumulative_rank", F.percent_rank().over(window_spec)
)
```

### Joins

```python
# Standard join
result = orders.join(
    customers,
    on="customer_id",
    how="left"   # inner, left, right, full, cross, semi, anti
)

# Join on multiple columns
result = fact_table.join(
    dim_table,
    on=(fact_table.product_id == dim_table.id) &
       (fact_table.valid_date.between(dim_table.start_date, dim_table.end_date)),
    how="left"
)

# BROADCAST JOIN — critical optimization for small dimension tables!
from pyspark.sql.functions import broadcast

# If customers is small (<= spark.sql.autoBroadcastJoinThreshold, default 10MB):
result = orders.join(
    broadcast(customers),   # explicitly broadcast
    on="customer_id",
    how="left"
)
# Avoids shuffle! Each executor gets full copy of customers in memory.
# Huge speedup when joining large table with small lookup table.
```

## Section 3: Spark optimization

### Partitioning strategy

```python
# Check current partition count
print(df.rdd.getNumPartitions())

# Too few partitions → not enough parallelism
# Too many partitions → too much overhead

# Target: each partition = 128MB–1GB on disk
# Rule: (data_size_bytes / 128MB) partitions, minimum = num_executors * num_cores

# Repartition (triggers shuffle — use for joins)
df = df.repartition(200, "customer_id")  # partition by column for co-location

# Coalesce (no shuffle — use to reduce partition count after filtering)
df = df.coalesce(10)  # reduce from 200 to 10 partitions (no shuffle!)

# Set shuffle partitions (default 200, often needs tuning)
spark.conf.set("spark.sql.shuffle.partitions", "400")
```

### Caching

```python
from pyspark import StorageLevel

# Cache in memory (default)
df.cache()
# or:
df.persist(StorageLevel.MEMORY_ONLY)

# Cache to disk if doesn't fit in memory
df.persist(StorageLevel.MEMORY_AND_DISK)

# When to cache:
# ✅ DataFrame used multiple times in the same job
# ❌ DataFrame used only once (wastes memory, adds overhead)

customers.cache()  # used in 3 different joins below — cache it!
orders.join(broadcast(customers), ...)
returns.join(broadcast(customers), ...)
refunds.join(broadcast(customers), ...)

# Unpersist when done
customers.unpersist()
```

### Avoiding common performance traps

```python
from pyspark.sql import functions as F

# 1. SKEW: some partitions are much larger than others
# Check with:
df.groupBy(F.spark_partition_id()).count().orderBy("count", ascending=False).show()

# First check AQE: since Spark 3.2, spark.sql.adaptive.skewJoin.enabled is on by default
# and splits oversized partitions of a sort-merge join on its own. Salt by hand when AQE
# cannot help, for example skew in a groupBy or a join type it does not handle.
# Fix: salt the skewed key

SALT = 10
large_df = large_df.withColumn(
    "salted_key",
    F.concat(F.col("customer_id"), F.lit("_"), (F.rand() * SALT).cast("int"))
)
small_df_salted = small_df.withColumn(
    "salt_id", F.explode(F.array([F.lit(i) for i in range(SALT)]))
).withColumn("salted_key", F.concat(F.col("customer_id"), F.lit("_"), F.col("salt_id")))

result = large_df.join(small_df_salted, on="salted_key")

# 2. UDFs are slow (Python ↔ JVM serialization)
# BAD:
from pyspark.sql.types import StringType
@F.udf(returnType=StringType())
def clean_status(s):
    return s.lower().strip() if s else None

df.withColumn("status", clean_status("status"))  # slow!

# GOOD: use built-in Spark functions
df.withColumn("status", F.lower(F.trim(F.col("status"))))  # fast!

# If you MUST use UDF, use Pandas UDF (vectorized)
from pyspark.sql.functions import pandas_udf
import pandas as pd

@pandas_udf("string")
def clean_status_fast(series: pd.Series) -> pd.Series:
    return series.str.lower().str.strip()

df.withColumn("status", clean_status_fast("status"))

# How much faster? It depends on the Spark version. On 2 million rows in Spark 4.3 (local,
# 4 cores), this cleaning step took 0.13 s built-in, 0.20 s as a Pandas UDF, and 0.25 s as
# a plain Python UDF, because Spark 4 runs plain Python UDFs through Arrow by default
# (spark.sql.execution.pythonUDF.arrow.enabled). On Spark 3.x a plain UDF pickles each row,
# and the gap is much wider. Built-in functions stay fastest, and Catalyst can optimize
# through them. Measure on your own version before rewriting.
```

## Section 4: Polars (fast single-machine processing)

Polars is a DataFrame library written in Rust. It runs multi-threaded, has a lazy query optimizer that pushes filters and column selection into the read, and needs no cluster. How much faster it is than pandas depends on the work: see the benchmark below.
Use it when the data fits on one machine (tens of GB in memory, more with the streaming engine).

```python
import polars as pl

# Reading
df = pl.read_csv("orders.csv")
df = pl.read_parquet("orders.parquet")
df = pl.read_parquet("data/*.parquet")  # glob

# Lazy mode (like Spark — optimized execution)
df = pl.scan_parquet("data/*.parquet")  # lazy!
result = (
    df
    .filter(pl.col("status") == "completed")
    .filter(pl.col("total") > 0)
    .group_by("customer_id")
    .agg([
        pl.col("total").sum().alias("lifetime_value"),
        pl.col("id").count().alias("order_count"),
        pl.col("created_at").max().alias("last_order"),
    ])
    .sort("lifetime_value", descending=True)
).collect()  # trigger execution

# Expressions — composable, powerful
result = df.with_columns([
    pl.col("total").cast(pl.Float64),
    # pl.col("created_at").str.to_datetime(),  # only for text columns (CSV); Parquet already stores datetimes
    (pl.col("total") * 100).round(0).alias("total_cents"),
    pl.col("status").str.to_lowercase().str.strip_chars().alias("clean_status"),
    pl.when(pl.col("total") >= 1000)
      .then(pl.lit("high"))
      .when(pl.col("total") >= 100)
      .then(pl.lit("medium"))
      .otherwise(pl.lit("low"))
      .alias("tier"),
])

# Window functions. shift and rolling follow row order, so give them a time order:
# without order_by="created_at", "previous order" means the previous row in the file.
result = df.with_columns([
    pl.col("total").sum().over("customer_id").alias("customer_total"),
    pl.col("total").rank(descending=True).over("customer_id").alias("order_rank"),
    pl.col("total").shift(1).over("customer_id", order_by="created_at").alias("prev_order"),
    pl.col("total").rolling_mean(window_size=7).over("customer_id", order_by="created_at").alias("rolling_avg_7_orders"),
])

# Joins
result = orders.join(
    customers.select(["id", "full_name", "country"]),
    left_on="customer_id",
    right_on="id",
    how="left",
)

# Aggregation
result = df.group_by(["country", pl.col("created_at").dt.month().alias("month")]).agg([
    pl.col("id").count().alias("orders"),
    pl.col("total").sum().alias("revenue"),
    pl.col("total").median().alias("median_order"),
    pl.col("total").quantile(0.95).alias("p95_order"),
])
```

### Polars vs Pandas performance

```python
import polars as pl
import pandas as pd
import time

# Generate 10M rows
n = 10_000_000
data = {"id": range(n), "value": [i % 1000 for i in range(n)], "group": [f"g{i%100}" for i in range(n)]}

# Pandas
df_pd = pd.DataFrame(data)
t = time.perf_counter()
result_pd = df_pd.groupby("group")["value"].agg(["sum", "mean", "std"])
print(f"Pandas: {time.perf_counter() - t:.2f}s")

# Polars
df_pl = pl.DataFrame(data)
t = time.perf_counter()
result_pl = df_pl.group_by("group").agg([
    pl.col("value").sum().alias("sum"),     # aliases are required: three outputs named
    pl.col("value").mean().alias("mean"),   # "value" raise DuplicateError
    pl.col("value").std().alias("std"),
])
print(f"Polars: {time.perf_counter() - t:.2f}s")

# One run on an Apple M-series laptop (best of 5): pandas 0.18 s, Polars 0.10 s, so 1.8x.
# With the group column as a pandas category, pandas took 0.08 s and won.
# A single group-by is not where Polars pulls ahead; lazy pipelines over Parquet that
# filter and select early, and data larger than memory with streaming, are.
```

## Section 5: Spark + Delta Lake integration

```python
from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
from pyspark.sql import SparkSession, functions as F

builder = (
    SparkSession.builder
    .appName("Delta ETL")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog")
    .config("spark.databricks.delta.schema.autoMerge.enabled", "true")
)
spark = configure_spark_with_delta_pip(builder).getOrCreate()

SILVER_PATH = "/data/lake/silver/orders"

# Read new Bronze data
new_df = spark.read.parquet("/data/lake/bronze/orders/2024/01/15/")

# Clean, and keep one row per id. MERGE fails with
# DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE if the batch holds the same id twice,
# which a Bronze batch with retried or corrected records often does.
from pyspark.sql import Window
latest_first = Window.partitionBy("id").orderBy(F.col("created_at").desc())
clean_df = (
    new_df
    .filter(F.col("id").isNotNull() & (F.col("total") >= 0))
    .withColumn("status", F.lower(F.trim(F.col("status"))))
    .withColumn("_rn", F.row_number().over(latest_first))
    .filter("_rn = 1").drop("_rn")
    .withColumn("_silver_at", F.current_timestamp())
)

# Idempotent MERGE into Delta Silver
if DeltaTable.isDeltaTable(spark, SILVER_PATH):
    DeltaTable.forPath(spark, SILVER_PATH).alias("t").merge(
        clean_df.alias("s"),
        "t.id = s.id"
    ).whenMatchedUpdateAll().whenNotMatchedInsertAll().execute()
else:
    clean_df.write.format("delta").save(SILVER_PATH)

# Compact + Z-ORDER (run weekly or when files get small)
spark.sql(f"OPTIMIZE delta.`{SILVER_PATH}` ZORDER BY (customer_id, created_at)")

# Time travel (inspect yesterday's state)
yesterday = (
    spark.read.format("delta")
    .option("timestampAsOf", "2024-01-14")   # or .option("versionAsOf", 3); see DESCRIBE HISTORY
    .load(SILVER_PATH)
)

# Always stop Spark when done (releases cluster resources)
spark.stop()
```

## Section 6: SparkSession lifecycle and best practices

```python
import atexit
import logging
from contextlib import contextmanager
from pyspark.sql import SparkSession

logger = logging.getLogger(__name__)

@contextmanager
def spark_session(app_name: str, **extra_configs):
    """Context manager that guarantees spark.stop() on exit."""
    builder = SparkSession.builder.appName(app_name)
    for k, v in extra_configs.items():
        builder = builder.config(k, v)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    try:
        yield spark
    except Exception as e:
        logger.error("Spark job failed: %s", e)
        raise
    finally:
        logger.info("Stopping SparkSession for %s", app_name)
        spark.stop()

# Usage
with spark_session(
    "DailyETL",
    **{"spark.sql.shuffle.partitions": "100",
       "spark.executor.memory": "4g"}
) as spark:
    df = spark.read.parquet("/data/bronze/orders/")
    df.write.format("delta").mode("append").save("/data/silver/orders/")
# spark.stop() called automatically

# Checkpoint strategy for long-running jobs (inside a live session).
# On a cluster the directory must be shared storage (HDFS, S3), not a local path.
spark.sparkContext.setCheckpointDir("s3://bucket/spark-checkpoints/")

df_complex = (
    large_df
    .groupBy("customer_id").agg(...)
    .join(another_large_df, "customer_id")
)
# Checkpoint before another expensive join to truncate the lineage DAG.
# checkpoint() returns a NEW DataFrame; df_complex itself keeps its full plan.
df_complex = df_complex.checkpoint()   # materialises to disk, breaks lineage
df_final = df_complex.join(yet_another_df, "id")
```

## Exercises

### Exercise 1: PySpark ETL job
Build a Spark job that:
- Reads 1M+ orders from Parquet
- Joins with customers and products
- Computes customer lifetime value and order statistics
- Writes output as partitioned Parquet by country and year

### Exercise 2: Spark optimization
Take a slow Spark job. Use `explain()` and Spark UI to:
- Identify shuffles
- Find skewed partitions
- Fix with broadcast join or salting
- Measure speedup

### Exercise 3: Polars pipeline
Rewrite a pandas data pipeline in Polars using lazy mode.
Benchmark and compare memory usage and execution time.

## Interview Q&A

Answer aloud first, then open the answer.

1. What is lazy evaluation in Spark?
   <details><summary>Answer</summary>

   Transformations (`select`, `filter`, `join`) only build a logical plan; nothing runs until an action (`count`, `collect`, `write`). That lets the Catalyst optimizer rewrite the whole plan: push filters down, prune columns, pick join strategies.

   </details>

2. What is a shuffle and why is it expensive?
   <details><summary>Answer</summary>

   Redistributing rows across executors by key so equal keys end up together, which `groupBy`, joins, `distinct`, and `repartition` need. Rows are serialized, written to local disk, sent over the network, and read back, and the shuffle is a stage boundary.

   </details>

3. When should you use a broadcast join?
   <details><summary>Answer</summary>

   When one side fits in each executor's memory. Spark does it automatically below `spark.sql.autoBroadcastJoinThreshold` (10 MB by default), and you can hint `broadcast(df)` for larger small tables. The small table is copied to every executor, so the large side is not shuffled.

   </details>

4. What is partition skew and how do you detect it?
   <details><summary>Answer</summary>

   A few keys or partitions hold far more data than the rest, so their tasks take much longer. Detect it in the Spark UI's stage task metrics (max vs median duration and shuffle read) or with `groupBy(key).count()`. Fix it with AQE skew-join handling, salting the hot keys, or broadcasting.

   </details>

5. Why are regular Python UDFs slow in Spark?
   <details><summary>Answer</summary>

   Rows go from the JVM to a Python worker and back, and the function is a black box to Catalyst, so there is no filter pushdown or code generation through it. Before Spark 4 each row was pickled; Spark 4 sends plain Python UDFs through Arrow by default, which narrows the gap to Pandas UDFs, but built-in functions are still faster.

   </details>

6. What is the difference between `repartition` and `coalesce`?
   <details><summary>Answer</summary>

   `repartition(n)` performs a full shuffle into exactly n roughly equal partitions (up or down, optionally by column). `coalesce(n)` merges existing partitions without a shuffle (down only): cheap, but partitions can end up uneven.

   </details>

7. When would you use Polars instead of Spark?
   <details><summary>Answer</summary>

   When the data fits on one machine (roughly up to tens of GB, more with lazy streaming execution): faster startup, lower cost, simpler operations. Use Spark when data or compute needs a cluster, or the platform is already Spark.

   </details>

8. What does `explain(mode="formatted")` show?
   <details><summary>Answer</summary>

   The physical plan in readable sections: scans with pushed filters and pruned columns, exchanges (shuffles), join strategies (`BroadcastHashJoin` vs `SortMergeJoin`), and code-generated stages.

   </details>

9. What is a Pandas UDF?
   <details><summary>Answer</summary>

   A vectorized UDF. Spark sends batches through Apache Arrow and the function works on pandas Series or DataFrames, removing most per-row overhead. For per-group logic use `groupBy(...).applyInPandas(fn, schema)`.

   </details>

10. What is the Catalyst optimizer?
   <details><summary>Answer</summary>

   Spark SQL's optimizer. It analyzes the logical plan, applies rules (predicate pushdown, column pruning, constant folding) and cost-based choices (join reordering with statistics), then produces a physical plan that Tungsten compiles into generated code.

   </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| Shuffle bottleneck (stage takes 10× longer than expected) | Identify with Spark UI → Stages → sort by shuffle write; increase `spark.sql.shuffle.partitions` or use broadcast join to avoid shuffle entirely |
| Data skew: one partition processes 90% of rows | Detect with `df.groupBy(spark_partition_id()).count()`; fix by salting the skewed join key |
| `OutOfMemoryError` in executor | Make partitions smaller: raise `spark.sql.shuffle.partitions` (or let AQE coalesce from a high starting value). Then check for skew, a broadcast that is too large, or `collect()` on a big result. Raise `spark.executor.memory` or `spark.executor.memoryOverhead` (Python workers, Arrow) only after that |
| Python UDF much slower than built-ins | Replace with built-in Spark SQL functions (`F.lower`, `F.regexp_extract`); if custom logic needed, use Pandas UDF (`@pandas_udf`) |
| Job re-runs read stale cached data | Call `df.unpersist()` after last use; don't cache DataFrames across job runs |
| Too many small output files | `coalesce(N)` before the write reduces file count without a shuffle. If that leaves a few huge, slow tasks, use `repartition(N, partition_cols)` instead: one shuffle, but even files, one set per output partition |
| JDBC read is single-threaded and slow | Set a partition column with bounds and `numPartitions` (`column=` in `spark.read.jdbc`, the `partitionColumn` option in `format("jdbc")`) so executors read ranges in parallel |
| Spark job spins up but tasks run on 1 executor | Data is in one file (1 partition); use `repartition(N)` after reading to distribute |
| Polars `collect()` OOM on large lazy plan | Run the plan on the streaming engine (`collect(engine="streaming")` in Polars 1.x; `collect(streaming=True)` in older versions), or `sink_parquet()` the result straight to disk instead of collecting it |
| Delta MERGE is slow on large tables | Put the partition column in the merge condition (`t.date = s.date AND t.id = s.id`) so Delta prunes files, and Z-ORDER or liquid-cluster by `id` so data skipping narrows the rest. Never partition by a high-cardinality key like `id` |
| Spark `explain()` shows many unnecessary stages | Checkpoint intermediate DataFrames to truncate long lineage DAGs: `df = df.checkpoint()` (it returns a new DataFrame) |
| Broadcast of a table that is too big (driver OOM, or "Cannot broadcast the table that is larger than 8GB") | Remove the `broadcast()` hint or lower `spark.sql.autoBroadcastJoinThreshold` so Spark uses a sort-merge join; filter and project the small side before the join so it really is small |

## GitHub practice repos

| Repo | Stars | What to do |
|------|----|-----------|
| [danielbeach/data-engineering-practice](https://github.com/danielbeach/data-engineering-practice) | 3k | Exercises 6, 7, 9: PySpark ingestion, PySpark built-in functions, Polars lazy computation |
| [josephmachado/efficient_data_processing_spark](https://github.com/josephmachado/efficient_data_processing_spark) | 397 | Deep-dives into broadcast joins, partitioning, caching, skew, Catalyst optimizer, the Spark optimization chapter in runnable code |
| [DataTalksClub/data-engineering-zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp) | 47k | Week 06: batch processing homework with NYC Taxi data in Spark |
| [databricks/devrel](https://github.com/databricks/devrel) | 736 | Databricks Tech Talk notebooks on Structured Streaming, Delta Lake internals, Photon engine, official deep-dives |
| [subhamkharwal/pyspark-zero-to-hero](https://github.com/subhamkharwal/pyspark-zero-to-hero) | 171 | PySpark basics → advanced with YouTube series: extra drills for each DataFrame operation in this pillar |
| [mrn-aglic/pyspark-playground](https://github.com/mrn-aglic/pyspark-playground) | 93 | PySpark DataFrame patterns, joins, UDFs: quick lookup reference for syntax edge cases |
| [subhamkharwal/ease-with-apache-spark](https://github.com/subhamkharwal/ease-with-apache-spark) | 56 | Daily Spark tips and workarounds: edge cases not covered in the official docs |

## Key links

- https://spark.apache.org/docs/latest/api/python/
- https://docs.pola.rs/
- https://www.databricks.com/blog/2015/04/13/deep-dive-into-spark-sqls-catalyst-optimizer.html
