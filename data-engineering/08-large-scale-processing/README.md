# Pillar 8: Large-scale data processing

> Duration: 1 week. Priority: medium-high.

## In 60 seconds

- Medallion layers: Bronze = raw, append-only, replayable; Silver = cleaned and deduplicated, one row per entity; Gold = business aggregates.
- Delta Lake = Parquet files + a transaction log (`_delta_log`): atomic commits, MERGE, time travel, and schema enforcement, with optimistic concurrency between writers.
- CDC (Debezium) reads the database's WAL and emits insert/update/delete events with before/after images. Apply the latest event per key (ordered by LSN) in one guarded MERGE.
- Small files hurt reads: compact with OPTIMIZE; delete unreferenced files with VACUUM after a retention period.
- Quality gates between layers: quarantine bad rows instead of silently dropping them.

### Do not confuse

| Pair | Difference |
|---|---|
| `VACUUM` vs `OPTIMIZE` (Delta) | Deletes files no longer referenced and older than retention vs compacts small files into larger ones. |
| Time travel vs backup | Only as far back as VACUUM retention allows vs an independent copy. |
| CDC vs `updated_at` batch extraction | Log-based, sees every change including deletes vs a periodic query that misses hard deletes and intermediate states. |
| `mergeSchema` vs `overwriteSchema` | Add new columns on write vs replace the table schema. |
| Hash vs range partitioning | Even spread, point lookups vs contiguous ranges, range scans and retention. |

Priority: study sections 1, 2, 3 first, then 4, 6. Sections 5, 7 can wait.

> Say this in the interview: "I apply CDC as the latest event per key by LSN in one MERGE, guarded so replays are no-ops. That makes Silver idempotent and delete-aware."

## Learning objectives

- Design data lakes with proper organization and partitioning
- Use Delta Lake for ACID transactions on data lakes
- Implement CDC (Change Data Capture) with Debezium
- Handle data quality at scale: schema enforcement, deduplication, reconciliation
- Design for scalability: horizontal sharding, partition strategies
- Understand data lineage and observability

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [Delta Lake Docs](https://docs.delta.io/) | Docs | Free |
| [Debezium Docs](https://debezium.io/documentation/reference/stable/) | Docs | Free |
| [Great Expectations Docs](https://greatexpectations.io/) | Docs | Free |
| [The Data Engineering Cookbook: GitHub](https://github.com/andkret/Cookbook) | Free PDF | Free |
| [Martin Kleppmann: Lecture notes (YouTube)](https://www.youtube.com/playlist?list=PLeKd45zvjcDFUEv_ohr_HdUFe97RItdiB) | Video | Free (covers DDIA topics) |
| [Databricks Delta Lake blog](https://www.databricks.com/blog/2019/08/14/productionizing-machine-learning-with-delta-lake.html) | Article | Free |

> Optional paid book: *Designing Data-Intensive Applications* by Martin Kleppmann, chapters 10-12 (O'Reilly)

## Section 1: Data lake architecture

```
Bronze / Raw Layer    → exact copy of source data, never modified
Silver / Clean Layer  → validated, deduplicated, typed, partitioned
Gold / Serving Layer  → business-ready aggregates, star schema tables

                Bronze                Silver              Gold
Source ──────→ raw/           ──────→ clean/     ──────→ marts/
  DB               orders/              orders/              fct_orders/
  API              events/              events/              dim_customers/
  Files            customers/           customers/           revenue_daily/
                (raw Parquet,       (validated,         (pre-aggregated,
                 append only,        deduped,            query-optimized)
                 all history)        typed)
```

### Storage layout best practices

```
# S3/GCS/ADLS path structure
s3://my-data-lake/
├── bronze/
│   └── ecommerce/
│       └── orders/
│           ├── year=2024/month=01/day=15/
│           │   └── part-00000.parquet
│           └── year=2024/month=01/day=16/
│               └── part-00000.parquet
├── silver/
│   └── ecommerce/
│       └── orders/
│           └── _delta_log/          ← Delta Lake transaction log
│           └── part-00000.parquet
└── gold/
    └── revenue_daily/
        └── part-00000.parquet

Partition by: (year, month) or (year, month, day) for daily jobs
Avoid partitioning by: high-cardinality columns (user_id, order_id)
File size target: 128MB–1GB per file
```

## Section 2: Delta Lake (ACID on data lakes)

Delta Lake adds database-like guarantees to Parquet files on object storage.

```python
from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from delta.tables import DeltaTable

builder = SparkSession.builder \
    .appName("DeltaLake ETL") \
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension") \
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")

spark = configure_spark_with_delta_pip(builder).getOrCreate()
```

### Writing Delta tables

```python
# Initial write
orders_df.write \
    .format("delta") \
    .mode("overwrite") \
    .partitionBy("year", "month") \
    .save("s3://lake/silver/orders/")

# Append new data
new_orders.write \
    .format("delta") \
    .mode("append") \
    .save("s3://lake/silver/orders/")

# MERGE (upsert) — the killer feature of Delta Lake
delta_table = DeltaTable.forPath(spark, "s3://lake/silver/orders/")

delta_table.alias("target").merge(
    new_data.alias("source"),
    "target.id = source.id"
).whenMatchedUpdate(set={
    "status": "source.status",
    "total": "source.total",
    "updated_at": "source.updated_at",
}).whenNotMatchedInsert(values={
    "id": "source.id",
    "customer_id": "source.customer_id",
    "status": "source.status",
    "total": "source.total",
    "created_at": "source.created_at",
    "updated_at": "source.updated_at",
}).execute()
```

### Time travel

```python
# Query historical version
v5 = (
    spark.read.format("delta")
    .option("versionAsOf", 5)                          # specific version
    .load("s3://lake/silver/orders/")
)
as_of = (
    spark.read.format("delta")
    .option("timestampAsOf", "2024-01-15 10:00:00")   # point-in-time
    .load("s3://lake/silver/orders/")
)

# View history
delta_table = DeltaTable.forPath(spark, "s3://lake/silver/orders/")
delta_table.history(10).show()

# Restore to previous version
delta_table.restoreToVersion(3)

# Vacuum (delete files no longer referenced, older than retention; default 7 days)
# After VACUUM you can no longer time-travel past the retention window.
delta_table.vacuum(retentionHours=168)
```

### Schema evolution

```python
# Additive schema change on write: new columns are added to the table schema
(
    new_data_with_new_col.write.format("delta")
    .option("mergeSchema", "true")
    .mode("append")
    .save("s3://lake/silver/orders/")
)

# Replace the schema entirely (destructive — e.g. column type change)
(
    df.write.format("delta")
    .option("overwriteSchema", "true")
    .mode("overwrite")
    .save("s3://lake/silver/orders/")
)

# Allow MERGE statements to evolve the schema too
spark.conf.set("spark.databricks.delta.schema.autoMerge.enabled", "true")
```

## Section 3: Change data capture (CDC) with Debezium

CDC captures every change (INSERT, UPDATE, DELETE) from a database in real time.

```
PostgreSQL WAL (Write-Ahead Log)
         ↓
    Debezium Connector
         ↓
    Kafka Topic (one per table)
         ↓
    Stream Processor (Spark/Flink)
         ↓
    Data Lake / DW
```

### Debezium PostgreSQL connector config

```json
{
  "name": "postgres-ecommerce-connector",
  "config": {
    "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
    "database.hostname": "postgres",
    "database.port": "5432",
    "database.user": "debezium",
    "database.password": "dbz_password",
    "database.dbname": "ecommerce",
    "table.include.list": "public.orders,public.customers,public.products",
    "publication.autocreate.mode": "filtered",
    "plugin.name": "pgoutput",
    "decimal.handling.mode": "double",
    "time.precision.mode": "adaptive",
    "tombstones.on.delete": "true",
    "topic.prefix": "cdc",
    "key.converter": "org.apache.kafka.connect.json.JsonConverter",
    "key.converter.schemas.enable": "false",
    "value.converter": "org.apache.kafka.connect.json.JsonConverter",
    "value.converter.schemas.enable": "false"
  }
}
```

Each table gets its own topic named `<topic.prefix>.<schema>.<table>`, here `cdc.public.orders`. The converter settings matter. With Kafka Connect's default JSON converter, every message is wrapped as `{"schema": {...}, "payload": {"before": ..., "after": ..., "op": ...}}`, so code that parses `before`, `after`, and `op` at the top level reads NULL for every field and writes nothing, with no error. Turning `schemas.enable` off sends the bare event. Debezium 2 and later name topics with `topic.prefix`; the older `database.server.name` setting is gone. Tested with Debezium 3.7 and PostgreSQL 16.

### Processing CDC events

```python
# CDC messages have this structure:
# {
#   "before": {old row or null for INSERT},
#   "after":  {new row or null for DELETE},
#   "op":     "c"=create, "u"=update, "d"=delete, "r"=read(snapshot)
#   "source": {"lsn": ..., ...}   # WAL position — total order per table
# }
from delta.tables import DeltaTable
from pyspark.sql import Window
from pyspark.sql import functions as F
from pyspark.sql.types import (DoubleType, LongType, StringType, StructType,
                               TimestampType)

row_schema = (StructType()
              .add("id", LongType()).add("customer_id", LongType())
              .add("status", StringType()).add("total", DoubleType())
              .add("updated_at", TimestampType()))
cdc_schema = (StructType()
              .add("before", row_schema).add("after", row_schema)
              .add("op", StringType()).add("ts_ms", LongType())
              .add("source", StructType().add("lsn", LongType())))

cdc_stream = (
    spark.readStream.format("kafka")
    .option("kafka.bootstrap.servers", "kafka:9092")
    .option("subscribe", "cdc.public.orders")
    .load()
    .where(F.col("value").isNotNull())        # skip tombstones (null value after deletes)
    .select(F.from_json(F.col("value").cast("string"), cdc_schema).alias("cdc"))
    .select("cdc.*")
    # With value.converter.schemas.enable left at true, parse
    # StructType().add("payload", cdc_schema) and select "cdc.payload.*" instead.
)


def apply_cdc(batch_df, batch_id):
    # 1. One row per key: keep only the LATEST event in this micro-batch.
    #    - MERGE fails if several source rows match one target row.
    #    - Applying upserts and deletes in separate passes loses ordering
    #      (update-then-delete in one batch could resurrect the row).
    latest = (
        batch_df
        .withColumn("key", F.coalesce("after.id", "before.id"))  # deletes only have `before`
        .withColumn("rn", F.row_number().over(
            Window.partitionBy("key").orderBy(F.col("source.lsn").desc())))
        .where("rn = 1")
        .select("key", "op", F.col("source.lsn").alias("lsn"),
                "after.customer_id", "after.status", "after.total", "after.updated_at")
    )

    # 2. One MERGE handles insert, update and delete together.
    #    Only apply events newer than what the target already has (replays are no-ops).
    target = DeltaTable.forPath(spark, "s3://lake/silver/orders/")
    (
        target.alias("t")
        .merge(latest.alias("s"), "t.id = s.key")
        .whenMatchedUpdate(
            condition="s.op = 'd' AND s.lsn > t.source_lsn",
            set={"is_deleted": "true", "deleted_at": "current_timestamp()",
                 "source_lsn": "s.lsn"})
        .whenMatchedUpdate(
            condition="s.op != 'd' AND s.lsn > t.source_lsn",
            set={"customer_id": "s.customer_id", "status": "s.status",
                 "total": "s.total", "updated_at": "s.updated_at",
                 "is_deleted": "false", "source_lsn": "s.lsn"})
        .whenNotMatchedInsert(
            condition="s.op != 'd'",
            values={"id": "s.key", "customer_id": "s.customer_id", "status": "s.status",
                    "total": "s.total", "updated_at": "s.updated_at",
                    "is_deleted": "false", "source_lsn": "s.lsn"})
        .execute()
    )


(
    cdc_stream.writeStream.foreachBatch(apply_cdc)
    .option("checkpointLocation", "/checkpoints/cdc_orders")
    .start()
)
```

The target table needs `is_deleted`, `deleted_at`, and `source_lsn` columns in addition to the business columns.

Why this is safe to replay: `foreachBatch` is at-least-once, so a batch can be re-run after a failure. The `s.lsn > t.source_lsn` condition makes re-applying an already-applied event a no-op.

## Section 4: Data quality at scale

```python
# Great Expectations 1.x: validate the Spark DataFrame in place (no toPandas)
# pip install "great_expectations[spark]"
import great_expectations as gx
import great_expectations.expectations as gxe

df = spark.read.format("delta").load("s3://lake/silver/orders/")

context = gx.get_context()                       # ephemeral; a file context persists suites
batch = (context.data_sources.add_spark("lake")
         .add_dataframe_asset("silver_orders")
         .add_batch_definition_whole_dataframe("all")
         .get_batch(batch_parameters={"dataframe": df}))

suite = gx.ExpectationSuite(name="silver_orders", expectations=[
    gxe.ExpectColumnValuesToNotBeNull(column="id"),
    gxe.ExpectColumnValuesToBeUnique(column="id"),
    gxe.ExpectColumnValuesToBeBetween(column="total", min_value=0, max_value=1_000_000),
    gxe.ExpectColumnValuesToBeInSet(column="status", value_set=["pending", "completed", "cancelled"]),
    gxe.ExpectColumnPairValuesAToBeGreaterThanB(column_A="updated_at", column_B="created_at",
                                                or_equal=True),
])

# Checkpoint: fail the pipeline if any expectation fails
result = batch.validate(suite)
if not result.success:
    failed = [r.expectation_config.type for r in result.results if not r.success]
    raise ValueError(f"Data quality checks failed: {failed}")
```

### Schema enforcement

```python
# Enforce schema strictly in Spark
import logging
from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

logger = logging.getLogger(__name__)


class SchemaError(Exception):
    pass


EXPECTED_SCHEMA = StructType([
    StructField("id", IntegerType(), nullable=False),
    StructField("customer_id", IntegerType(), nullable=False),
    StructField("total", DoubleType(), nullable=False),
    StructField("status", StringType(), nullable=False),
])

def enforce_schema(df, expected):
    actual_fields = {f.name: f.dataType for f in df.schema.fields}
    expected_fields = {f.name: f.dataType for f in expected.fields}

    missing = set(expected_fields) - set(actual_fields)
    extra = set(actual_fields) - set(expected_fields)
    type_mismatches = {
        col: (actual_fields[col], expected_fields[col])
        for col in expected_fields
        if col in actual_fields and actual_fields[col] != expected_fields[col]
    }

    if missing or type_mismatches:
        raise SchemaError(f"Schema mismatch — missing: {missing}, type issues: {type_mismatches}")

    if extra:
        logger.warning(f"Extra columns (will be dropped): {extra}")

    return df.select([f.name for f in expected.fields])
```

## Section 5: Horizontal sharding (database level)

Application-level sharding routes each write to a database chosen from a shard key:

```python
# Shard 0: customers where id % 4 = 0, shard 1: id % 4 = 1, ...
def get_shard(customer_id: int) -> str:
    shard_num = customer_id % 4
    return f"shard_{shard_num}"
# Changing 4 to 5 later moves most keys to a different shard; consistent hashing
# or a lookup table of key ranges keeps resharding to a fraction of the data.
```

Within one PostgreSQL server, hash partitioning gives the same spread without routing code:

```sql
CREATE TABLE orders (
    id BIGINT,
    customer_id INTEGER
) PARTITION BY HASH (customer_id);

CREATE TABLE orders_p0 PARTITION OF orders FOR VALUES WITH (MODULUS 4, REMAINDER 0);
CREATE TABLE orders_p1 PARTITION OF orders FOR VALUES WITH (MODULUS 4, REMAINDER 1);
CREATE TABLE orders_p2 PARTITION OF orders FOR VALUES WITH (MODULUS 4, REMAINDER 2);
CREATE TABLE orders_p3 PARTITION OF orders FOR VALUES WITH (MODULUS 4, REMAINDER 3);
```

## Section 6: Compaction scheduling and file management SLA

```python
# airflow/dags/delta_maintenance.py
"""
Weekly Delta Lake maintenance: OPTIMIZE + ZORDER + VACUUM.
Run off-peak hours to avoid impacting query performance.
"""
from __future__ import annotations

from datetime import datetime

from airflow.sdk import dag, task   # Airflow 3. On Airflow 2: from airflow.decorators import dag, task

SILVER_TABLES = [
    "/data/lake/silver/orders",
    "/data/lake/silver/customers",
    "/data/lake/silver/products",
]

# Match Delta to your Spark: delta-spark_2.13:4.x for Spark 4, delta-spark_2.12:3.x for Spark 3.5
DELTA_PACKAGE = "io.delta:delta-spark_2.13:4.0.0"


@dag(
    dag_id="delta_maintenance_weekly",
    schedule="0 2 * * 0",   # 2 AM every Sunday
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args={"owner": "data-engineering", "retries": 1},
    tags=["maintenance", "delta", "weekly"],
)
def delta_maintenance():

    # spark-submit has no "-e <code>" flag: it runs a file. Ship a small script
    # (jobs/delta_maintenance.py, below) and pass the table + action as arguments.
    @task
    def optimize_and_zorder(table_path: str) -> None:
        """Compact small files and Z-ORDER by common filter columns."""
        import subprocess
        subprocess.run(
            ["spark-submit", "--packages", DELTA_PACKAGE,
             "/opt/jobs/delta_maintenance.py", "optimize", table_path],
            check=True,            # fail the task (and alert) if Spark fails
        )

    @task
    def vacuum_old_files(table_path: str) -> None:
        """Remove unreferenced files older than 7 days (limits time travel to 7d)."""
        import subprocess
        subprocess.run(
            ["spark-submit", "--packages", DELTA_PACKAGE,
             "/opt/jobs/delta_maintenance.py", "vacuum", table_path],
            check=True,
        )

    # One table at a time, to limit cluster load. A plain loop of
    # optimize(t) >> vacuum(t) would create independent chains that Airflow runs in parallel.
    previous = None
    for table in SILVER_TABLES:
        optimize, vacuum = optimize_and_zorder(table), vacuum_old_files(table)
        optimize >> vacuum
        if previous is not None:
            previous >> optimize
        previous = vacuum


delta_maintenance_dag = delta_maintenance()
```

```python
# jobs/delta_maintenance.py — invoked by spark-submit
import sys

from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
from pyspark.sql import SparkSession

action, table_path = sys.argv[1], sys.argv[2]
spark = configure_spark_with_delta_pip(
    SparkSession.builder.appName(f"delta-{action}")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog")
).getOrCreate()

table = DeltaTable.forPath(spark, table_path)
if action == "optimize":
    table.optimize().executeZOrderBy("created_at")
elif action == "vacuum":
    table.vacuum(retentionHours=168)   # ≥ default 7 days: no safety-check override needed
else:
    raise SystemExit(f"unknown action {action}")
spark.stop()
```

Compaction SLA guidelines:

| Table write pattern | Optimize frequency | VACUUM retention |
|---------------------|--------------------|-----------------|
| Appended hourly (CDC) | Daily | 7 days |
| Appended daily (batch) | Weekly | 7 days |
| Heavily updated (MERGE) | Daily | 7 days |
| Rarely written | Monthly | 30 days |

## Section 7: Data lineage (concept + tools)

Data lineage answers: *"Where did this data come from and what transformations touched it?"*

```
lineage example:
  raw_orders (PostgreSQL)
      ↓ Debezium CDC
  bronze/orders (Delta Lake)
      ↓ bronze_to_silver PySpark job
  silver/orders (Delta Lake)
      ↓ dbt stg_orders model
  staging.stg_orders (PostgreSQL DW)
      ↓ dbt fct_orders incremental model
  marts.fct_orders (PostgreSQL DW)
      ↓ BI tool query
  Revenue Dashboard
```

Tools for lineage tracking:

| Tool | Type | Free? | Notes |
|------|------|-------|-------|
| dbt built-in lineage | DAG graph in `dbt docs` | Free | Model-level lineage across dbt |
| Apache Atlas | Open source | Free | Column-level lineage, metadata governance |
| OpenLineage | Standard (not a tool) | Free | Emit lineage events from Airflow/Spark |
| Marquez | OpenLineage backend | Free | Visualise lineage from OpenLineage events |
| DataHub | Open source | Free | LinkedIn's data catalog + lineage |
| Atlan / Alation | Commercial | Paid | Enterprise data catalog |

```bash
# Airflow 2.7+: the OpenLineage provider emits events for supported operators
pip install apache-airflow-providers-openlineage
export AIRFLOW__OPENLINEAGE__TRANSPORT='{"type": "http", "url": "http://marquez:5000"}'

# dbt has no built-in emitter: wrap the CLI with dbt-ol from openlineage-dbt
pip install openlineage-dbt
OPENLINEAGE_URL=http://marquez:5000 dbt-ol run --select fct_orders   # START/COMPLETE per model
```

## Exercises

### Exercise 1: Bronze → Silver pipeline
Build a pipeline that:
- Reads raw CSV files from a "bronze" folder
- Validates schema, deduplicates, type-casts
- Writes to Delta Lake in "silver" folder
- Uses time travel to verify before/after a bad batch

### Exercise 2: CDC pipeline
Set up Debezium + Kafka (via Docker Compose).
Capture changes from PostgreSQL orders table.
Write a Spark Streaming job to sync changes to a Delta Lake table.

### Exercise 3: Data quality gate
Add Great Expectations checks to your Airflow DAG.
Fail the pipeline if data quality checks don't pass.
Write checks for: not_null, unique, range, referential integrity.

## Interview Q&A

Answer aloud first, then open the answer.

1. What are the Bronze/Silver/Gold layers of a data lake?
   <details><summary>Answer</summary>

   Bronze holds data exactly as received, append-only, so it can be replayed. Silver holds cleaned, typed, deduplicated data: one row per entity. Gold holds business-level aggregates and marts. Each layer can be rebuilt from the one below.

   </details>

2. What is Delta Lake and what ACID guarantees does it provide?
   <details><summary>Answer</summary>

   An open table format: Parquet data files plus a JSON transaction log with periodic Parquet checkpoints. Each commit is one atomic log entry, so readers always see a complete snapshot (atomicity, snapshot isolation). Concurrent writers use optimistic concurrency with conflict detection; schema enforcement keeps data consistent; committed files are durable in object storage.

   </details>

3. What is a MERGE operation in Delta Lake?
   <details><summary>Answer</summary>

   An atomic upsert/delete from a source into a target by a match condition, with `whenMatched` update/delete clauses and `whenNotMatched` insert clauses, in one commit. The source must have at most one row per target row, so deduplicate it first.

   </details>

4. What is CDC and what does Debezium capture?
   <details><summary>Answer</summary>

   Change Data Capture: streaming row-level changes out of a database. Debezium reads the transaction log (PostgreSQL WAL through logical decoding, MySQL binlog) and emits one event per insert, update, or delete with before/after images, the operation, and source metadata (LSN, transaction id, timestamp). It can start with an initial snapshot.

   </details>

5. What is WAL (Write-Ahead Log)?
   <details><summary>Answer</summary>

   The log where the database records every change before applying it to data files. It is used for crash recovery (replay), replication, and point-in-time recovery; logical decoding of the WAL powers CDC.

   </details>

6. How does time travel work in Delta Lake?
   <details><summary>Answer</summary>

   Every commit creates a new table version in the log. `versionAsOf` or `timestampAsOf` rebuilds the file list for that version. It works only while those old files exist: VACUUM deletes them after the retention period (7 days by default).

   </details>

7. What is partition pruning in a data lake?
   <details><summary>Answer</summary>

   Skipping directories or files based on partition values in the filter: `WHERE date = '2024-01-15'` reads only that date's folder. Delta and Parquet add data skipping inside partitions using min/max statistics.

   </details>

8. What is schema evolution and why is it tricky?
   <details><summary>Answer</summary>

   Changing a table's schema over time (add, rename, or drop columns, widen types) while existing data stays readable. It is tricky because old files lack new columns, renames break name-based assumptions, some type changes require rewrites, and downstream consumers break. Use compatibility rules (e.g. only add nullable columns) and versioned contracts.

   </details>

9. What is a data quality checkpoint?
   <details><summary>Answer</summary>

   A validation step between pipeline stages (row counts, null and uniqueness checks, value ranges, freshness) that stops the pipeline or quarantines bad rows before they spread downstream.

   </details>

10. When would you use hash partitioning vs range partitioning?
   <details><summary>Answer</summary>

   Hash partitioning spreads keys evenly: good for point lookups and avoiding hot spots (e.g. `user_id`), bad for range scans. Range partitioning keeps contiguous key ranges together: good for range queries and time-based retention (e.g. `date`), but all new writes can hit the latest range.

   </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| Small file problem in data lake (thousands of tiny Parquet files) | Run `OPTIMIZE` (Delta) or `rewrite_data_files` (Iceberg) periodically; target 128 MB to 1 GB per file; set up Airflow maintenance DAG |
| Delta MERGE on a large table is slow | Include the partition column in the merge condition so Delta prunes partitions, and `ZORDER BY (join_key)` (or liquid clustering) so data skipping narrows the files inside them. Deduplicate the source first |
| Data lake has no ACID: partial write corrupts table | Migrate to Delta Lake or Iceberg; never write plain Parquet to a directory that readers query concurrently |
| CDC pipeline falls behind source DB | Tune Debezium `max.batch.size` and `poll.interval.ms`; scale Kafka Connect workers; increase topic partition count |
| Debezium replication slot fills disk on source DB | Alert on `pg_replication_slots.wal_status` and retained WAL (`pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)`); cap it with `max_slot_wal_keep_size` (PG 13+; the slot is invalidated past it and Debezium must resnapshot); enable Debezium heartbeats so quiet tables still advance the slot; drop stale slots. `wal_keep_size` does not limit slots |
| Schema change in source breaks CDC deserialization | Use Avro + Schema Registry. The producer (Debezium) changes first, so use FORWARD (old schema reads new data) or FULL; BACKWARD (default) assumes consumers upgrade first. Bronze should store raw bytes, not parse at ingest |
| Bronze layer growing unbounded | Set object lifecycle policies (S3 Intelligent-Tiering / Glacier after 90 days for cold data); separate hot/cold storage tiers |
| Great Expectations checkpoint fails entire pipeline on minor issues | Use `mostly=0.99` for tolerant thresholds; put soft checks in a separate suite that alerts (e.g. `SlackNotificationAction`) instead of raising; gate the pipeline only on the critical suite |
| Delta time-travel queries fail after VACUUM | Time travel reaches back only as far as `delta.deletedFileRetentionDuration` (7 days by default). Raise it on tables that need longer history, and do not override the safety check to vacuum below 7 days; running jobs can still be reading those files |
| Data quality issues not caught until Gold layer | Add validation at Bronze ingestion and Silver merge; quarantine bad rows early rather than propagating them downstream |
| Hash partitioning causes cross-shard joins for analytics | Use range partitioning for time-series analytics queries; reserve hash partitioning for write-heavy OLTP sharding |
| OpenLineage / lineage tracking not capturing all hops | Use the Airflow OpenLineage provider (`apache-airflow-providers-openlineage`, Airflow 2.7+); run dbt through `dbt-ol` (`openlineage-dbt`); emit events to Marquez for unified lineage graph |

## GitHub practice repos

| Repo | Stars | What to do |
|------|----|-----------|
| [delta-io/delta-examples](https://github.com/delta-io/delta-examples) | 242 | Official runnable code for every Delta Lake feature in this pillar: MERGE, time travel, schema evolution, Change Data Feed, Z-ORDER, delta-rs |
| [databricks/devrel](https://github.com/databricks/devrel) | 736 | Databricks Tech Talk notebooks: Delta Lake internals, Unity Catalog, Photon engine deep-dives from the Delta team itself |
| [ssp-data/practical-data-engineering](https://github.com/ssp-data/practical-data-engineering) | 833 | End-to-end project: scrape → Delta Lake → dbt → Trino: see the full Bronze/Silver/Gold pattern in a different domain |
| [shiningflash/data-engineering-practice-problems](https://github.com/shiningflash/data-engineering-practice-problems) | 14 | "Schema Drift" and "Data Hygiene" scenarios are good tests for the schema enforcement + quarantine patterns in this pillar |

## Key links

- https://docs.delta.io/latest/index.html
- https://debezium.io/documentation/reference/stable/
- https://greatexpectations.io/
- https://www.databricks.com/blog/2019/08/14/productionizing-machine-learning-with-delta-lake.html
