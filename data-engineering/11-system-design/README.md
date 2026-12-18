# Pillar 11: System design for data engineers

> Duration: 1 week. Priority: critical for senior roles.
> The WorldQuant posting asks for a "proven ability to architect distributed, scalable, and fault-tolerant systems", names event-driven architecture, service decomposition, data partitioning, and caching, and asks for ETL/ELT with batch and streaming data. This pillar turns Pillars 1-10 into designs you can talk through in an interview.

## In 60 seconds

- Framework: requirements and numbers → API and data model → high-level flow → deep dives (failures, scale) → trade-offs.
- Default guarantee: at-least-once delivery + idempotent writes. Exactly-once holds only inside Kafka with transactions.
- Point-in-time correctness: bitemporal tables (valid time + system time) so a backtest only sees what was known at that moment.
- Ordering and duplicates: partition by instrument for per-key order; deduplicate by `(source, seq_no)`.
- Late data: watermark + correction path; publish provisional results fast and final results when the window closes.
- Multi-tenant ingestion: write-once raw landing keyed by content hash, validation gates with `BLOCK` and `WARN` severities, an owned quarantine queue, and replay from object storage with pinned parser and rules versions.
- Feature store: three timestamps per value (`valid_date`, `available_at`, `recorded_at`), append-only versions, and a backtest manifest of snapshot IDs so a result can be reproduced years later.
- Shared compute: workload classes, strict priority between classes and weighted fair share within them, admission queues for bursts, and a degradation order that never skips `BLOCK` gates.

### Do not confuse

| Pair | Difference |
|---|---|
| Valid time vs system time | When a fact was true in the world vs when we recorded it. |
| Backpressure vs load shedding | Slow the producer or buffer vs deliberately drop work. |
| Exactly-once delivery vs exactly-once effects | A message is delivered once (rarely achievable end to end) vs duplicates are harmless because writes are idempotent. |
| Kafka partition vs PostgreSQL partition | Unit of parallelism and ordering vs storage unit for pruning and retention. |
| `available_at` vs `recorded_at` | When the market could first know a value vs when our system wrote this version of it. |
| As recorded vs as computable | What production actually held at T (audit) vs what was knowable at T, using every version recorded up to a fixed cutoff (backtests). |
| Isolation vs fairness | Stop one workload from exhausting a resource vs divide the remaining capacity between tenants in proportion to their weights. |

Priority: study sections 1, 2, 3, 5, 7, 8 first, then 9, 10, 11, then 4, 6. Sections 9 to 11 build on 2, 5, and 4 respectively. The extra practice problems can wait.

> Say this in the interview: "I start with numbers: events per second, payload size, retention. Then: at-least-once with idempotent writes, partition by instrument for ordering, and a bitemporal store so backtests see only what was known at the time."

## Learning objectives

- Fluently walk through any data system design in 40 minutes
- Know the standard tradeoffs (batch vs stream, push vs pull, strong vs eventual)
- Apply the right patterns: idempotency, exactly-once, backpressure, fan-out, SCD
- Design with failure in mind: retries, dead-letters, circuit breakers, replay
- Draw and explain the Bronze/Silver/Gold + Lambda + Kappa architectures
- Design validation gates, quarantine, and replay for a platform shared by many teams
- Model features with point-in-time reads, lineage, and pinned snapshots for reproducible backtests
- Plan isolation, fair scheduling, and a degradation order for bursty shared compute

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [*Designing Data-Intensive Applications*](https://dataintensive.net/): Kleppmann | Book | Library/O'Reilly |
| [ByteByteGo: System Design Newsletter](https://bytebytego.com/) | Newsletter | Free tier |
| [Martin Kleppmann: Lecture Notes (YouTube)](https://www.youtube.com/playlist?list=PLeKd45zvjcDFUEv_ohr_HdUFe97RItdiB) | Video | Free |
| [The Data Engineering Cookbook](https://github.com/andkret/Cookbook) | PDF | Free |
| Pillars 5-8 of this course | This repo | Free |

## Section 1: Interview framework (40-minute template)

Use this structure for every system design question. Interviewers score how you
reason (which questions you ask, which trade-offs you name) as much as the final diagram.

```
 0–5 min   CLARIFY — scope, scale, constraints, non-goals
 5–15 min  HIGH-LEVEL DESIGN — components, data flow, APIs
15–30 min  DEEP DIVE — the hardest sub-problem (storage, queue, consistency)
30–35 min  FAILURE HANDLING — retries, DLQ, replay, monitoring
35–40 min  TRADEOFFS & ALTERNATIVES — what you chose and why you didn't pick X
```

### Clarifying questions to always ask

```
Scale:
  - How many events/records per second at peak?
  - How much data per day? Per year?
  - How many concurrent readers/writers?

Consistency:
  - Is exactly-once required, or is at-least-once + deduplication acceptable?
  - What is the acceptable latency? (sub-second? minutes? hours?)
  - Is strong consistency needed, or eventual consistency OK?

Reliability:
  - What is the SLA? (99.9% = 8.7 hrs downtime/year, 99.99% = 52 min)
  - What happens if a component goes down — data loss acceptable?

Scope:
  - Is this greenfield or migrating an existing system?
  - Any existing infrastructure constraints (must use Kafka, must use AWS)?
  - Are there regulatory requirements (data residency, audit trails)?
```

## Section 2: Design a large-scale ETL pipeline

> This is the system the posting describes in its first line about the role: *"design, build, and operate
> large-scale data and ETL systems that power the firm's research and investment workflows"*. Expect a version of it.

### Problem statement
Design a system that ingests financial data from 10+ heterogeneous sources
(REST APIs, SFTP drops, database CDC, market data vendors), normalizes it,
validates quality, and makes it available for downstream research within 15 minutes
of source availability.

Scale: 500GB/day raw data, 50+ downstream consumers, 5-year history.

### Clarifications to surface
- Batch or streaming? → Both: vendors push daily files (batch) + real-time tick feeds (stream)
- Idempotency required? → Yes: re-running a pipeline day must produce same result
- Schema changes: → Sources change schema without notice: must handle gracefully
- SLA: → Raw data available in Bronze within 5 min; normalized Silver within 15 min

### High-level design

```
                    ┌─────────────────────────────────────────────────────┐
                    │              DATA SOURCES                           │
                    │  REST APIs  │  SFTP/S3  │  DB CDC  │  Market Feeds │
                    └──────┬──────┴─────┬─────┴────┬─────┴───────┬───────┘
                           │            │          │             │
                    ┌──────▼────────────▼──────────▼─────────────▼───────┐
                    │              INGESTION LAYER                        │
                    │   Airflow DAGs (batch)  │  Kafka (streaming CDC)    │
                    │   Source connectors     │  Debezium (DB changes)    │
                    └──────────────────────────────────┬──────────────────┘
                                                       │
                    ┌──────────────────────────────────▼──────────────────┐
                    │              BRONZE LAYER  (Raw)                    │
                    │   Delta Lake / S3 Parquet — append-only, never      │
                    │   modified. Exact copy of source. Infinite history. │
                    └──────────────────────────────────┬──────────────────┘
                                                       │  PySpark / dbt
                    ┌──────────────────────────────────▼──────────────────┐
                    │              SILVER LAYER  (Clean)                  │
                    │   Validated, typed, deduplicated, schema-enforced.  │
                    │   Delta Lake with MERGE (upsert). Point-in-time OK. │
                    └──────────────────────────────────┬──────────────────┘
                                                       │  dbt models
                    ┌──────────────────────────────────▼──────────────────┐
                    │              GOLD LAYER  (Serving)                  │
                    │   Star schema, pre-aggregated, business-ready.      │
                    │   PostgreSQL DW + Parquet for bulk reads.           │
                    └──────────────────────────────────┬──────────────────┘
                                                       │
                    ┌──────────────────────────────────▼──────────────────┐
                    │              SERVING LAYER                          │
                    │   REST API (FastAPI)  │  DuckDB ad-hoc  │  BI tools │
                    └─────────────────────────────────────────────────────┘
```

### Deep dive: idempotency

Re-running a pipeline must produce the same result as running it once. Retries,
backfills, and manual reruns all depend on it, and most duplicate-row incidents trace back to a step that was not idempotent.

```python
# Pattern 1: Upsert (not append)
# Every load uses INSERT ... ON CONFLICT DO UPDATE instead of INSERT
# Same source record loaded twice → same DB row, no duplicate

# Pattern 2: Partition-replace
# Overwrite the full partition for a date instead of appending
spark.write.format("delta") \
    .mode("overwrite") \
    .option("replaceWhere", "date = '2024-01-15'") \
    .save("s3://lake/silver/prices/")
# Running this twice for the same date → same data, no duplicates

# Pattern 3: Watermark + dedup key
# Keep a "last_processed_at" watermark per source
# On each run: only fetch records updated after the watermark
# Dedup by (source_id, record_id) in target table

# Pattern 4: Content hash
# Hash the payload → use hash as the idempotency key
import hashlib
import json

def content_hash(record: dict) -> str:
    canonical = json.dumps(record, sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()
```

### Deep dive: schema evolution

Sources change schema without notice. The pipeline must not break.

```python
# Bronze: accept any schema (schema-on-read)
# Store raw bytes / JSON — never enforce schema at write time
df = spark.read.option("inferSchema", "false").json("s3://raw/vendor_a/")

# Silver: enforce canonical schema, quarantine invalid rows
from pyspark.sql import functions as F

def enforce_and_quarantine(df, expected_schema):
    """Cast to expected types; rows that fail go to quarantine table."""
    valid = df.select([
        F.col(f.name).cast(f.dataType).alias(f.name)
        for f in expected_schema.fields
    ])
    nulls = valid.filter(
        F.col("id").isNull() | F.col("symbol").isNull()
    )
    good = valid.filter(
        F.col("id").isNotNull() & F.col("symbol").isNotNull()
    )
    if nulls.count() > 0:
        nulls.write.format("delta").mode("append").save("s3://quarantine/")
    return good

# Schema registry (Confluent): enforce at Kafka level
# Producers register schema; consumers get type-safe deserialization
# Compatibility: BACKWARD (default; new schema reads old data): upgrade consumers first.
# FORWARD (old schema reads new data): upgrade producers first. FULL: either order.
```

### Deep dive: backpressure

When downstream is slower than upstream, you must not lose data or crash.

```python
# Kafka: natural backpressure via consumer offset lag
# Consumer slows down → offset lag grows → producer is unaffected
# Monitor: kafka-consumer-groups --describe | watch the LAG column

# Spark Structured Streaming: maxOffsetsPerTrigger
(
    spark.readStream.format("kafka")
    .option("maxOffsetsPerTrigger", 100_000)  # cap records per micro-batch
    .load()
)
# If processing is slower than arrival: lag grows, triggering more batches

# Airflow DAG: pool + concurrency limits
# pools limit how many tasks run simultaneously
# If DB is slow → tasks queue in pool → DAG doesn't crash

# asyncio: bounded queue
queue = asyncio.Queue(maxsize=1000)
# Producer blocks when full (backpressure) instead of growing unbounded
```

### Key tradeoffs to discuss

| Decision | Option A | Option B | Choose When |
|----------|----------|----------|-------------|
| Batch vs stream | Airflow batch | Kafka streaming | Batch if latency > 5 min OK; stream otherwise |
| ETL vs ELT | Transform in pipeline code | Transform in warehouse (dbt) | ELT if the warehouse has spare compute and SQL teams own the transforms |
| Row vs columnar store | PostgreSQL (OLTP) | Parquet/DuckDB (OLAP) | Row for writes + point lookups; columnar for analytics |
| Reprocess strategy | Recompute from Bronze | Store raw + transforms separately | Always store raw so you can reprocess with new logic |
| Schema enforcement | Bronze (strict) | Silver (strict) | Bronze: accept everything; enforce in Silver |

### Failure modes to address

```
Source goes down:
  → Airflow retries with exponential backoff
  → Alert on 3 consecutive failures
  → SLA miss notification to on-call

Bad data batch from source:
  → Failed rows → quarantine table (not lost)
  → Pipeline continues processing valid rows
  → Quarantine reviewed by data quality team

Pipeline job crashes mid-run:
  → Idempotent writes: re-run picks up where it left off
  → Bronze is append-only: partial run doesn't corrupt history
  → Silver uses MERGE: re-run updates to correct state

Schema change breaks Silver:
  → Bronze preserved raw → reprocess Silver with new schema
  → dbt tests catch regressions before Gold is affected
```

## Section 3: Design a real-time market data pipeline

### Problem statement
Design a system that ingests tick-by-tick market data from 20 exchanges
(10M events/sec at peak), normalizes it, computes 1-min/5-min/1-hour OHLCV bars,
and makes it available to 50+ downstream research services with < 500ms latency.

Scale: 10M events/sec peak, 50 consumers, sub-second latency requirement.

### High-level design

```
20 Exchanges
    │ WebSocket / FIX / binary TCP
    ▼
┌─────────────────────────────────────────────────────────────┐
│  INGESTION TIER (stateless, scale-out)                      │
│  Exchange Adapters — normalize to canonical Tick schema     │
│  Protocol: FIX → Protobuf → Kafka                          │
└──────────────────────┬──────────────────────────────────────┘
                       │  Kafka (1 topic per exchange)
                       │  Partitioned by instrument_id
                       ▼
┌─────────────────────────────────────────────────────────────┐
│  PROCESSING TIER (Flink or Spark Structured Streaming)      │
│  Windowed aggregations: 1m / 5m / 1h OHLCV bars            │
│  Deduplication by (exchange, instrument, sequence_no)       │
│  Late data: 30-second watermark                             │
└──────────────────────┬──────────────────────────────────────┘
                       │
           ┌───────────┴────────────┐
           ▼                        ▼
┌──────────────────┐    ┌──────────────────────────────────┐
│  Time-Series DB  │    │  Kafka output topics             │
│  (InfluxDB /     │    │  bars.1m / bars.5m / bars.1h     │
│   TimescaleDB)   │    │  → downstream services subscribe │
└──────────────────┘    └──────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────┐
│  SERVING TIER                    │
│  REST API: GET /bars/{sym}/{tf}  │
│  WebSocket push to research UIs  │
│  Redis cache (last 5 min bars)   │
└──────────────────────────────────┘
```

### Deep dive: exactly-once vs at-least-once

```
At-least-once (simpler, cheaper):
  - Kafka producer retries on failure → may send duplicate ticks
  - Consumer processes and commits offset AFTER writing to DB
  - Idempotent consumer: deduplicate by (exchange, instrument, seq_no, timestamp)
  - Chosen for: most pipelines — duplicates are cheaper than complexity

Exactly-once (Kafka Transactions):
  - Atomic: produce output records + commit input offsets, in one transaction
  - Producer: enable.idempotence=true + transactional.id
  - Consumer: isolation.level=read_committed
  - Scope: ONLY Kafka → (process) → Kafka. The guarantee ends at the Kafka boundary.
  - Cost: extra latency/throughput overhead (commit markers, coordinator round trips) — measure

Writing to PostgreSQL, a payment API, or any external system is NOT covered:
  a crash after the DB write but before the offset commit → message reprocessed.
  For external effects, get "exactly-once effects" with:
  - Idempotent sink: UPSERT keyed by a natural/event ID (dedup in the sink)
  - Offsets stored in the SAME DB transaction as the results (consumer reads its
    position from the DB on restart)
  - Outbox pattern for the reverse direction: write business row + outbox row in
    one DB transaction; a relay publishes the outbox to Kafka

For tick data: at-least-once + dedup by (exchange, instrument, seq_no) is sufficient.
For settlement: Kafka transactions inside the streaming tier + idempotent,
  transactional writes at the ledger (unique transfer_id).
```

### Deep dive: late data handling

Ticks arrive out of order due to network jitter and exchange delays.

```python
# Spark Structured Streaming: event-time OHLCV with a watermark
from pyspark.sql import functions as F

bars = (
    ticks
    .withWatermark("event_time", "30 seconds")       # tolerate up to 30s of lateness
    .groupBy(F.window("event_time", "1 minute"), "instrument_id")
    .agg(
        # first()/last() are NOT ordered by event time after a shuffle — they return
        # whichever row Spark sees first. Use min/max over an ordered struct instead:
        F.min(F.struct("event_time", "seq_no", "price")).getField("price").alias("open"),
        F.max("price").alias("high"),
        F.min("price").alias("low"),
        F.max(F.struct("event_time", "seq_no", "price")).getField("price").alias("close"),
        F.sum("volume").alias("volume"),
    )
)
# seq_no is the deterministic tie-breaker for ticks with identical timestamps.
```

How the watermark actually works:

- Watermark = max event time seen so far − 30 s. It is one value for the whole query, not one per instrument, and it advances only when newer events arrive. If the entire stream goes quiet, no window closes.
- A window `[10:00, 10:01)` is finalized (append mode) once the watermark passes 10:01, i.e. after an event with time ≥ 10:01:30 has been seen, and then the next trigger fires. There is no fixed wall-clock "result after N seconds" guarantee.
- Spark guarantees to keep rows within the threshold; rows older than the watermark *may* be dropped (not guaranteed either way). If corrections matter, capture late ticks in a separate path instead of relying on the aggregation.
- Trade-off: a larger watermark gives more complete bars but higher latency and more state.
- Serving pattern: publish *provisional* bars at low latency (update mode). Then publish the *final* bar once the window closes, and issue a correction if late ticks arrive. Consumers must know which one they are reading.

### Deep dive: fan-out to 50 consumers

```
Problem: 50 services all reading from the same Kafka topic is fine — that's what
consumer groups are for. Each group gets its own independent offset.

But: 50 services all querying the REST API for recent bars is not fine.

Solution: pub/sub at the serving layer

Option A — Kafka output topics (chosen):
  - Flink writes computed bars to: bars.1m, bars.5m, bars.1h
  - Each downstream service is its own consumer group
  - Backpressure handled naturally — slow consumers just lag

Option B — Redis Pub/Sub:
  - Push new bars to channel; subscribers receive in real time
  - No persistence — subscriber misses data if offline
  - Use for: dashboards and UIs, not for mission-critical consumers

Option C — WebSocket push:
  - API server pushes to connected research UIs
  - No polling overhead
  - Use for: interactive research tools

Design: combine all three
  Flink → Kafka output (durable, all services) ← primary
  API server → Redis Pub/Sub → WebSocket push  ← UI only
```

### Key numbers to know

```
Kafka throughput: ~100MB/s per broker, millions of msgs/sec
Kafka latency:    < 10ms end-to-end (producer → consumer)
Kafka retention:  default 7 days (configurable, up to petabytes)

TimescaleDB:      ~1M inserts/sec on commodity hardware (time-series optimized)
InfluxDB:         ~300K inserts/sec (purpose-built, compressed)
PostgreSQL:       ~50K inserts/sec with indexes (OLTP, not ideal for tick data)

Redis latency:    < 1ms for get/set
Flink throughput: 10M+ events/sec on a cluster
```

## Section 4: Design a distributed job scheduler (like Airflow)

### Problem statement
Design a workflow orchestration system where users define DAGs of dependent tasks,
schedule them (cron or event-triggered), and the system executes them reliably
across a fleet of workers with retries, alerting, and audit logs.

Scale: 10,000 DAG runs/day, 100,000 task executions/day, 500 workers.

### High-level design

```
┌───────────────────────────────────────────────────────────────┐
│  DAG AUTHORING                                                │
│  Python files in Git → CI validates → deployed to scheduler  │
└───────────────────────────────┬───────────────────────────────┘
                                │
┌───────────────────────────────▼───────────────────────────────┐
│  SCHEDULER (single leader, elected via lock)                  │
│  - Parses DAG files every 30s                                 │
│  - Creates DAG Runs on cron schedule                          │
│  - Resolves task dependencies → enqueues READY tasks          │
│  - Updates task states: queued → running → success/failed     │
└───────────────────────────────┬───────────────────────────────┘
                                │  Task queue (Redis LIST or DB)
┌───────────────────────────────▼───────────────────────────────┐
│  WORKER FLEET  (N stateless workers, scale horizontally)      │
│  - Pull tasks from queue                                      │
│  - Execute task function (subprocess or thread)              │
│  - Report result back to scheduler (via DB or message)        │
│  - Heartbeat every 10s — reaper reclaims stuck tasks          │
└───────────────────────────────┬───────────────────────────────┘
                                │
┌───────────────────────────────▼───────────────────────────────┐
│  METADATA DB  (PostgreSQL)                                    │
│  Tables: dag_runs, task_instances, dag_definitions            │
│  Source of truth for all state                                │
└───────────────────────────────┬───────────────────────────────┘
                                │
┌───────────────────────────────▼───────────────────────────────┐
│  WEBSERVER  (read-only UI)                                    │
│  - Browse DAG runs, task logs, gantt charts                   │
│  - Trigger manual runs, clear failed tasks                    │
└───────────────────────────────────────────────────────────────┘
```

### Deep dive: exactly-once task execution

The difficult case is a worker that crashes after completing the task but before
reporting success. The scheduler sees a lost task, retries it, and the work runs twice.

```
Solutions by task type:

Idempotent tasks (safe to run twice):
  → No special handling needed
  → Example: "compute stats for 2024-01-15" — same result each time

Non-idempotent tasks (dangerous to run twice):
  → Idempotency key: before executing, write (dag_run_id, task_id) to a
    "completed_tasks" table atomically with the work
  → If record exists: skip execution, report success
  → Example: "send email notification" — check sent_emails table first

Outbox pattern (most reliable):
  → Worker writes task result + "mark_complete" message to DB in ONE transaction
  → Separate process reads outbox, marks task complete in scheduler DB
  → Even if worker crashes, outbox record is committed → retried safely
```

### Deep dive: dependency resolution

```python
# DAG represented as adjacency list
dag = {
    "extract_orders":    [],
    "extract_customers": [],
    "join_orders":       ["extract_orders", "extract_customers"],
    "compute_metrics":   ["join_orders"],
    "send_report":       ["compute_metrics"],
}

# Topological sort → execution order
from collections import deque

def topological_sort(dag: dict[str, list[str]]) -> list[str]:
    in_degree = {node: 0 for node in dag}
    for node, deps in dag.items():
        for dep in deps:
            in_degree[node] += 1

    queue = deque(node for node, deg in in_degree.items() if deg == 0)
    result = []

    while queue:
        node = queue.popleft()
        result.append(node)
        # Find tasks that depended on this node
        for candidate, deps in dag.items():
            if node in deps:
                in_degree[candidate] -= 1
                if in_degree[candidate] == 0:
                    queue.append(candidate)

    if len(result) != len(dag):
        raise ValueError("Cycle detected in DAG!")
    return result

# Scheduler loop:
# 1. topological_sort(dag) → ordered task list
# 2. For each task: check all deps have status=success
# 3. If yes: enqueue task (status=queued)
# 4. Worker picks up: status=running
# 5. On completion: status=success/failed
# 6. Scheduler wakes (via DB poll or LISTEN/NOTIFY): re-run step 2
```

### Deep dive: leader election for scheduler

Only one scheduler may create runs at a time; two active schedulers create duplicate DAG runs.

```sql
-- PostgreSQL advisory lock for leader election
-- Scheduler tries to acquire lock every 10s
-- Only the lock holder runs the scheduling loop

SELECT pg_try_advisory_lock(123456789);  -- returns true if acquired

-- If true: I am the leader — run scheduling loop
-- If false: I am a standby — sleep and retry in 10s

-- Lock is automatically released if the process dies (session ends)
-- Standby notices within 10s and acquires leadership

-- Alternative: Zookeeper/etcd ephemeral node
-- Alternative: Redis SETNX with TTL + keepalive thread
```

## Section 5: Design a financial data warehouse

### Problem statement
Design a data warehouse that stores 10 years of daily price/volume/fundamental data
for 50,000 instruments across 100 countries. It must support point-in-time correct
queries (critical for backtesting: no look-ahead bias) and serve 100 concurrent
research analysts.

Scale: 500GB structured data, 100 analysts, point-in-time correctness required.

### The core problem: point-in-time correctness

```
Look-ahead bias = using data that wasn't available at time T when simulating time T
Example: Company reports earnings on 2024-02-15
         Analyst backtests strategy "as of 2024-01-01"
         If the warehouse returns Feb 15 earnings data for Jan 1 query → BIAS!

Solution: bi-temporal modeling — every row has TWO time dimensions:
  valid_time   = when the fact was true in the real world
  system_time  = when the fact was recorded in our system

Point-in-time query:
  "Give me all fundamentals as a researcher would have seen them on 2024-01-01"
  WHERE valid_time <= '2024-01-01'
    AND system_time <= '2024-01-01'  -- only data we had at that moment
  then keep, per key, the row with the latest system_time (see query below)
```

### Schema design

One executable schema, partitioned from the start. On a partitioned table, the primary key must include the partition key.

```sql
-- Bi-temporal prices table, partitioned by trading day
CREATE TABLE prices (
    id              BIGINT GENERATED ALWAYS AS IDENTITY,
    instrument_id   INTEGER     NOT NULL,
    symbol          VARCHAR(20) NOT NULL,
    exchange        VARCHAR(10) NOT NULL,

    -- The fact
    open            NUMERIC(18,6),
    high            NUMERIC(18,6),
    low             NUMERIC(18,6),
    close           NUMERIC(18,6),
    volume          BIGINT,
    adj_close       NUMERIC(18,6),  -- corporate-action adjusted

    -- Bi-temporal columns
    valid_date      DATE        NOT NULL,                     -- business time: the trading day
    system_start    TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),  -- when we learned it
    system_end      TIMESTAMPTZ NOT NULL DEFAULT 'infinity',  -- 'infinity' = current version

    -- Source tracking
    source          VARCHAR(50) NOT NULL,
    etl_run_id      UUID,

    PRIMARY KEY (id, valid_date),
    CHECK (system_start < system_end)
) PARTITION BY RANGE (valid_date);

CREATE TABLE prices_2023 PARTITION OF prices FOR VALUES FROM ('2023-01-01') TO ('2024-01-01');
CREATE TABLE prices_2024 PARTITION OF prices FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
-- ... one per year (automate with pg_partman or a scheduled job)

-- At most ONE current version per (instrument, day) — enforced, not hoped for
CREATE UNIQUE INDEX uq_prices_current ON prices (instrument_id, valid_date)
    WHERE system_end = 'infinity';

-- Point-in-time lookup
CREATE INDEX idx_prices_pit ON prices (instrument_id, valid_date, system_start);
```

### Revising a fact (e.g. a 2:1 split adjustment)

Closing the old version and inserting the new one must happen in one transaction and share one boundary timestamp. Otherwise readers can see zero or two "current" rows.

```sql
CREATE OR REPLACE FUNCTION revise_price(
    p_instrument_id INT, p_valid_date DATE, p_close NUMERIC, p_adj_close NUMERIC,
    p_source TEXT, p_run_id UUID
) RETURNS VOID LANGUAGE plpgsql AS $$
DECLARE
    v_now TIMESTAMPTZ := clock_timestamp();   -- one boundary for close + open
    v_old prices%ROWTYPE;
BEGIN
    -- Lock the current version so concurrent revisions serialize
    SELECT * INTO v_old FROM prices
    WHERE instrument_id = p_instrument_id AND valid_date = p_valid_date
      AND system_end = 'infinity'
    FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'no current version for % on %', p_instrument_id, p_valid_date;
    END IF;

    UPDATE prices SET system_end = v_now
    WHERE id = v_old.id AND valid_date = v_old.valid_date;

    INSERT INTO prices (instrument_id, symbol, exchange, open, high, low, close, volume,
                        adj_close, valid_date, system_start, source, etl_run_id)
    VALUES (v_old.instrument_id, v_old.symbol, v_old.exchange, v_old.open, v_old.high,
            v_old.low, p_close, v_old.volume, p_adj_close, p_valid_date, v_now,
            p_source, p_run_id);
END $$;

SELECT revise_price(42, '2023-01-15', 150.00, 75.00, 'corp_actions', gen_random_uuid());
```

Why `clock_timestamp()` and not `NOW()`: `NOW()` is frozen at transaction start. If you revise the same row twice in one transaction, `NOW()` gives `system_start = system_end` and breaks the `CHECK`. `clock_timestamp()` advances. The function captures it once, so the close and the open share exactly the same boundary.

### Point-in-time query pattern

```sql
-- "What prices would I have seen as of 2024-01-01?"
-- Correct for backtesting — no look-ahead bias

WITH pit_prices AS (
    SELECT
        instrument_id,
        valid_date,
        close,
        adj_close,
        ROW_NUMBER() OVER (
            PARTITION BY instrument_id, valid_date
            ORDER BY system_start DESC  -- most recent revision known at that time
        ) AS rn
    FROM prices
    WHERE valid_date <= '2024-01-01'          -- only valid before query date
      AND system_start <= '2024-01-01'         -- only data known at query date
)
SELECT instrument_id, valid_date, close, adj_close
FROM pit_prices
WHERE rn = 1  -- latest revision known at query time
ORDER BY instrument_id, valid_date;
```

### Partitioning strategy

The schema above is already range-partitioned by `valid_date`:

```sql
EXPLAIN SELECT * FROM prices
WHERE valid_date BETWEEN '2024-01-01' AND '2024-12-31';
-- Partition pruning: only prices_2024 is scanned
```

The benefit is that work scales with the partitions touched, not with total history. Old partitions can also be detached or archived cheaply. A partition key that queries don't filter on gives no pruning.

## Section 6: Design a backtesting engine

### Problem statement
Design a system where researchers can submit a trading strategy (Python function +
parameters), run it against 10 years of historical data for 5,000 instruments,
and get results (Sharpe ratio, max drawdown, returns) within 5 minutes.

### High-level design

```
Researcher submits strategy:
    POST /backtest { "strategy_code": "...", "universe": "SP500",
                     "start": "2014-01-01", "end": "2024-01-01" }
                     ↓
         ┌───────────────────────────────┐
         │  API Server (FastAPI)         │
         │  Validate code (sandboxed)    │
         │  Enqueue backtest job         │
         │  Return job_id immediately    │
         └───────────────┬───────────────┘
                         │  Job queue (Redis / PostgreSQL)
                         ▼
         ┌───────────────────────────────────────────────────┐
         │  BACKTEST WORKER POOL                             │
         │  Dequeue job → fetch historical data              │
         │  Chunk by instrument (parallelism)                │
         │                                                   │
         │  For each instrument:                             │
         │    for date in date_range:                        │
         │      signal = strategy(historical_data_at(date))  │
         │      position = execute_signal(signal, prices)    │
         │      pnl.append(compute_pnl(position, next_price))│
         │                                                   │
         │  Aggregate → Sharpe, drawdown, returns            │
         └───────────────┬───────────────────────────────────┘
                         │
         ┌───────────────▼───────────────┐
         │  RESULTS STORE                │
         │  PostgreSQL: metadata, stats  │
         │  S3/Parquet: full time series │
         └───────────────────────────────┘

Researcher polls: GET /backtest/{job_id}/status
                  GET /backtest/{job_id}/results
```

### Deep dive: avoiding look-ahead bias

```python
# sketch — BacktestResult, compute_pnl, load_prices_pit are application code
class BacktestEngine:
    def __init__(self, universe: list[str], start: str, end: str):
        self._prices = load_prices_pit(universe, start, end)  # point-in-time

    def run(self, strategy: Callable) -> BacktestResult:
        pnl = {}
        for date in self._trading_days:
            # CRITICAL: only pass data available at market close of `date`
            # historical_data_at() uses the bi-temporal query from Section 5
            snapshot = self._prices.as_of(date)   # ← no look-ahead!
            signals = strategy(snapshot)           # researcher's function
            # Execute next trading day's open (simulating overnight decision)
            next_open = self._prices.at(self._next_trading_day(date))
            pnl[date] = compute_pnl(signals, next_open)
        return BacktestResult(pnl)
```

### Deep dive: parallelism strategy

```python
# 5,000 instruments × 10 years × 252 trading days = 12.6M rows
# Single-threaded: ~30 minutes → too slow

# Strategy 1: Instrument-level parallelism
# Each worker handles a subset of instruments
# Results aggregated at the end

# With ProcessPoolExecutor:
from concurrent.futures import ProcessPoolExecutor
import numpy as np

def run_single_instrument(args):
    instrument_id, strategy_fn, prices_df = args
    return _run_backtest(instrument_id, strategy_fn, prices_df)

with ProcessPoolExecutor(max_workers=32) as pool:
    # Split 5,000 instruments across 32 processes
    futures = [
        pool.submit(run_single_instrument, (inst_id, strategy, data))
        for inst_id, data in price_data.items()
    ]
    results = [f.result() for f in futures]

# Strategy 2: Spark — one pandas DataFrame per instrument
# groupBy().applyInPandas(fn, schema): fn receives ALL rows of one group as a
# pandas DataFrame and returns a DataFrame matching `schema`.
# (A scalar @pandas_udf maps column batches to columns; it cannot be passed to
#  a grouped apply. The old groupBy().apply(GROUPED_MAP udf) form is deprecated.)
import pandas as pd

def backtest_instrument(pdf: pd.DataFrame) -> pd.DataFrame:
    pdf = pdf.sort_values("valid_date")             # order is not guaranteed — sort
    pdf["signal"] = strategy(pdf["close"])
    return pdf[["instrument_id", "valid_date", "signal"]]

signals = spark_df.groupBy("instrument_id").applyInPandas(
    backtest_instrument,
    schema="instrument_id int, valid_date date, signal double",
)
# Each group must fit in one executor's memory.
```

## Section 7: Reference data for research (security master, corporate actions, universes)

Price and fundamentals tables are only as correct as the reference data that keys them. Most backtest bugs that are not look-ahead bugs are reference-data bugs: a ticker that changed, a split applied with today's knowledge, a universe that forgot the companies that went bankrupt. Module 01 and module 16 of the [Quant SWE course](../../quant-swe-course/README.md) explain the finance; this section is the data model.

### Identifiers: never key history by ticker

Tickers change (FB became META in June 2022), get reused by unrelated companies after a delisting, and are unique only per exchange. Other identifiers have their own problems: ISINs change when a company redomiciles, CUSIP and SEDOL are licensed, and every vendor has its own ID. The usual answer is an internal `security_id` that is never reused, plus a mapping table where every external identifier has a validity range.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;   -- lets EXCLUDE mix = on text with && on ranges

CREATE TABLE securities (
    security_id   BIGINT PRIMARY KEY,         -- internal, never reused
    company_id    BIGINT NOT NULL,            -- one company, many listings and share classes
    asset_class   TEXT   NOT NULL,
    listed_on     DATE,
    delisted_on   DATE,
    delist_reason TEXT                        -- merger, bankruptcy, moved exchange, ...
);

CREATE TABLE security_identifiers (
    security_id BIGINT NOT NULL REFERENCES securities,
    id_type     TEXT   NOT NULL,              -- 'TICKER', 'ISIN', 'FIGI', 'CUSIP', 'SEDOL', 'VENDOR_X'
    id_value    TEXT   NOT NULL,
    exchange    TEXT   NOT NULL DEFAULT '',   -- tickers are unique only per exchange (MIC code)
    valid       DATERANGE NOT NULL,           -- [from, to); upper bound open while current
    -- One identifier value can point to only one security at any moment
    EXCLUDE USING gist (id_type WITH =, id_value WITH =, exchange WITH =, valid WITH &&)
);

-- Resolve a vendor row by ticker as of its own date, not today's date
SELECT security_id
FROM security_identifiers
WHERE id_type = 'TICKER' AND id_value = 'FB' AND exchange = 'XNAS'
  AND valid @> DATE '2021-06-01';
```

Ingestion resolves every vendor identifier to a `security_id` using the row's own business date. Rows that resolve to nothing, or to more than one security, go to a quarantine table with the vendor payload, and someone on the data team owns that queue. If vendors correct mappings after the fact, give the mapping table system-time columns too, exactly like the `prices` table above.

### Corporate actions: store raw prices, adjust at read time

A 2:1 split halves the price overnight. Stored adjusted prices are wrong the moment the next split is announced, because every earlier price has to change. Store raw (unadjusted) prices and the actions, and compute adjustment factors as of the date you are simulating.

```sql
CREATE TABLE corporate_actions (
    security_id  BIGINT      NOT NULL,
    ex_date      DATE        NOT NULL,
    action_type  TEXT        NOT NULL,   -- 'SPLIT', 'CASH_DIV', 'SPINOFF', ...
    ratio        NUMERIC,                -- SPLIT: new shares per old share (2 for a 2:1 split)
    cash_amount  NUMERIC,                -- CASH_DIV: amount per share
    announced_at TIMESTAMPTZ NOT NULL,   -- when the market learned about it
    PRIMARY KEY (security_id, ex_date, action_type)
);

-- Split-adjusted closes as a researcher would have seen them on 2024-06-28.
-- A close on day d is divided by every split ratio with ex_date after d,
-- but only splits already announced by the as-of date count.
SELECT p.security_id,
       p.trade_date,
       p.close_raw,
       p.close_raw * COALESCE(EXP(SUM(LN(1.0 / ca.ratio))), 1) AS close_split_adj
FROM daily_prices p
LEFT JOIN corporate_actions ca
       ON ca.security_id  = p.security_id
      AND ca.action_type  = 'SPLIT'
      AND ca.ex_date      >  p.trade_date
      AND ca.ex_date      <= DATE '2024-06-28'
      AND ca.announced_at <= TIMESTAMPTZ '2024-06-28 23:59:59+00'
WHERE p.trade_date <= DATE '2024-06-28'
GROUP BY p.security_id, p.trade_date, p.close_raw;
```

`EXP(SUM(LN(x)))` is a product aggregate; with no matching splits the sum is NULL and `COALESCE` turns the factor into 1. Dividend adjustment works the same way with factor `1 - dividend / previous_close`. Returns computed from adjusted prices are the same whenever you compute them, but price levels are not: a filter such as "price above $5" applied to today's adjusted series selects stocks a trader at the time would have seen at a different price. Store raw prices and compute the adjusted series as of the backtest date.

### Universes without survivorship bias

A universe built from today's index members leaves out every company that was removed, acquired, or went bankrupt, so the backtest only trades survivors and looks better than it should. Keep membership with date ranges and select it per rebalance date.

```sql
CREATE TABLE index_membership (
    index_code  TEXT      NOT NULL,
    security_id BIGINT    NOT NULL,
    valid       DATERANGE NOT NULL,
    EXCLUDE USING gist (index_code WITH =, security_id WITH =, valid WITH &&)
);

-- Members on each rebalance date, including names that later disappeared
SELECT d.rebalance_date, m.security_id
FROM rebalance_dates d
JOIN index_membership m
  ON m.index_code = 'SPX'
 AND m.valid @> d.rebalance_date;
```

The price history must keep delisted securities too, including the final delisting return. Dropping a stock the day before it is delisted at a 90% loss removes exactly the outcomes the strategy needed to see.

### Calendars, time zones, and availability time

- Each exchange has its own trading calendar (holidays, half days, unscheduled closures). Generate expected trading days from a calendar library such as `exchange_calendars` and alert on missing days per exchange, not per weekday.
- Store event timestamps in UTC and the exchange's local trading date next to them. "Daily close" for Tokyo is known before London opens; a global daily panel has to state which close it means.
- Record when each data point became available, not only the period it describes. Earnings for the quarter ending 31 March, released on 2 May after the close, can be used from the 3 May session at the earliest.

### Quality checks specific to market data

| Check | Catches |
|---|---|
| Day-over-day return beyond a threshold with no corporate action on that date | Missing split or dividend records, bad ticks, wrong identifier mapping |
| Same close for N consecutive trading days | A stale feed or a vendor that forward-filled |
| Trading days present vs the exchange calendar | Missing files, holidays loaded as zero-volume days |
| Zero or negative prices, volume far outside its history | Unit errors (cents vs dollars), parsing bugs |
| Two vendors disagree beyond a tolerance | Vendor errors; decide which source wins and log the decision |

## Section 8: Key patterns reference card

### Six patterns interviewers expect you to name

```
1. IDEMPOTENCY
   Problem: re-running a pipeline creates duplicates
   Solution: upsert (ON CONFLICT DO UPDATE) or partition-replace
   Test: run pipeline twice → row count is the same

2. EXACTLY-ONCE EFFECTS
   Problem: a message processed twice causes double-spend / duplicate records
   Solution: at-least-once delivery + idempotent consumer (dedup key / UPSERT);
             Kafka transactions give exactly-once only for Kafka→Kafka processing
   Rule: the external side effect is where duplicates must be neutralized

3. BACKPRESSURE
   Problem: fast producer overwhelms slow consumer → OOM or data loss
   Solution: bounded queue (Kafka partition, asyncio.Queue(maxsize=N))
   Kafka: consumer lag is the natural backpressure signal

4. POINT-IN-TIME CORRECTNESS
   Problem: backtesting uses future data → false signal
   Solution: bi-temporal table (valid_time + system_time)
   Query: WHERE system_start <= :as_of AND system_end > :as_of

5. SCHEMA EVOLUTION
   Problem: source changes schema → pipeline breaks
   Solution: Bronze accepts any schema (raw); Silver enforces + quarantines bad rows
   Tool: Delta Lake schema evolution (MERGE SCHEMA option)

6. FAULT ISOLATION
   Problem: one bad source/vendor takes down the whole pipeline
   Solution: pipeline per source, independent failure domains
   Airflow: separate DAGs per source; failure in one doesn't block others
```

### CAP theorem applied to data systems

```
CAP: during a network PARTITION, a replicated system must choose between
  C (every read sees the latest write, or errors) and
  A (every request gets a non-error answer, possibly stale).
Partitions are not optional in distributed systems, so "CA" only describes a
single node (e.g. one PostgreSQL primary) — it is not a third choice.

PACELC adds the everyday case: Else (no partition) choose Latency vs Consistency.

Most systems are CONFIGURABLE, so label the configuration, not the product:
  PostgreSQL + synchronous replica  → CP-leaning (writes block if replica is gone)
  PostgreSQL + async replicas       → reads from replicas can be stale
  Cassandra / DynamoDB              → tunable: QUORUM reads+writes ≈ C; ONE ≈ A, low latency
  Kafka                             → acks=all + min.insync.replicas=2 favours C
                                      (producer errors rather than lose data);
                                      unclean.leader.election=true favours A
  etcd / ZooKeeper                  → CP (majority quorum; minority side stops serving)

For financial data:
  - Price ticks: favour availability/latency — a slightly stale tick is acceptable
  - Trade settlement / ledger: favour consistency — reject rather than double-book
  - Research warehouse: consistency of published snapshots over uptime
```

## Section 9: Design a multi-tenant ingestion pipeline with validation gates, quarantine, and replay

Section 2 designed a pipeline for one team. Here the same platform serves many tenants. A tenant is a research team or production desk that owns some datasets and reads others, and some vendor datasets are licensed to specific teams only. The design has to meet three requirements: one tenant's bad file or traffic spike must not hurt the others, bad data must stop before a researcher reads it, and any batch must be reprocessable months later with the same result.

### Problem statement

40 vendors deliver about 300 datasets: end-of-day files over SFTP and S3, intraday REST pulls, and two streaming feeds. 30 research teams consume them, and the production signal pipeline consumes a subset. Raw volume is 2 TB a day, with most of it arriving in the two hours after the US close. A dataset must be published within 30 minutes of the vendor file landing, and nothing a researcher reads may have skipped validation.

### Clarifications to surface

- Who is a tenant? A team that owns datasets (writes rules, triages quarantine) and a team that reads datasets are often different. Ask whether entitlements follow vendor licences, because then access control is part of the design.
- Can a dataset be partly published? Ask whether researchers would rather get 99% of the rows on time or 100% late. The answer differs by dataset, so make it a per-dataset setting.
- How far back must replay go? Seven days fits in Kafka retention. Seven years means the object store is the source of truth and Kafka is only transport.
- Do vendors send corrections? If they resend a file for a past date, the pipeline has to publish a new version, and the as-of store in Section 10 has to keep the old one.

### High-level design

```
 Vendors (SFTP, S3, REST, streams)
        │
        ▼
┌────────────────────────────────────────────────────────────────┐
│ LANDING   s3://raw/{tenant}/{dataset}/{date}/{sha256}.gz       │
│           write-once, object lock; one manifest row per file   │
└───────────────┬────────────────────────────────────────────────┘
                │ event: batch_landed(tenant, dataset, batch_id)
                ▼
┌────────────────────────────────────────────────────────────────┐
│ INGEST QUEUE   Kafka topic per priority tier, key = dataset    │
│                per-tenant quotas; manifest table is the ledger │
└───────────────┬────────────────────────────────────────────────┘
                ▼
┌────────────────────────────────────────────────────────────────┐
│ PARSE + NORMALIZE   parser_version pinned per dataset          │
│ G1 file gate:  checksum, row count vs manifest, schema         │
│ G2 row gate:   types, keys, identifier resolution (Section 7)  │
│ G3 batch gate: calendar coverage, drift, cross-vendor checks   │
└──────┬─────────────────────────────────────────┬───────────────┘
       │ pass                                     │ fail
       ▼                                          ▼
┌─────────────────────────┐        ┌─────────────────────────────┐
│ STAGED VERSION          │        │ QUARANTINE                  │
│ Iceberg/Delta snapshot  │        │ rejected rows or whole batch│
│ not visible to readers  │        │ owner, reason, SLA, status  │
└──────┬──────────────────┘        └──────────────┬──────────────┘
       │ atomic publish (pointer or tag swap)     │ release = re-run
       ▼                                          │ through all gates
┌─────────────────────────┐                       │
│ PUBLISHED DATASET       │◄──────────────────────┘
│ entitlement-checked     │
│ readers pin a version   │
└─────────────────────────┘
```

### Tenancy: what is shared and what is not

Put `tenant_id` in every storage path, topic key, table name or partition, metric label, and log line from the first day. Adding it later means rewriting data and dashboards.

| Resource | Shared pool | Dedicated per tenant | Usual choice |
|---|---|---|---|
| Raw object storage | One bucket, prefix per tenant | Bucket per tenant | Shared bucket with prefix-scoped IAM; a separate bucket only where a licence requires it |
| Kafka | Shared topics keyed by dataset | Topics per tenant | Shared topics per priority tier, with client quotas (`producer_byte_rate`, `consumer_byte_rate`, `request_percentage`) per tenant |
| Parse workers | One pool | Pool per tenant | Shared pool with per-tenant concurrency caps; a dedicated pool for the production tier (Section 11) |
| Validation rules | Platform defaults | Dataset owner's rules | Both: platform rules run on every dataset, owners add their own |
| Published tables | One catalog | Catalog per tenant | One catalog, access enforced by entitlements, so a dataset is stored once and read by many |

Sharing cuts cost, and dedicated resources isolate failures. The usual compromise is to share storage and isolate compute and quotas.

### Validation gates

A gate is a set of checks with a decision attached. Each check has a severity: `BLOCK` stops publication, and `WARN` publishes and alerts the dataset owner. Run cheap file-level checks first, because a truncated file makes every row-level result meaningless.

Duplicate deliveries are handled before the gates, at landing: a file whose content hash is already in the manifest is recorded as a redelivery and not processed again. Processing is keyed on `(batch_id, parser_version, rules_version)`, so a deliberate replay with new code is a new run of the same batch, not a duplicate.

| Gate | Example checks | On failure |
|---|---|---|
| G1 file | Checksum matches the vendor's; row count matches the vendor manifest; header and column types match the registered schema | Hold the whole batch |
| G2 row | Primary key present and unique; types cast; prices positive; identifier resolves to exactly one `security_id` on the row's own date | Quarantine the bad rows. If more than a set share fails (1% by default), hold the whole batch |
| G3 batch | Coverage against the exchange calendar and the expected universe; day-over-day returns without a corporate action; distribution drift against the last 20 batches; disagreement with a second vendor | Per check: block for coverage on production datasets, warn for drift |

The threshold in G2 matters. Quarantining 3 bad rows out of 50,000 and publishing the rest is reasonable. If 30% of rows fail, the vendor changed something, and publishing the other 70% gives researchers a silently biased dataset.

```python
from dataclasses import dataclass
from enum import Enum
import csv
import hashlib
import io


class Severity(Enum):
    BLOCK = "block"   # the batch cannot be published
    WARN = "warn"     # publish, but alert the dataset owner


@dataclass(frozen=True)
class GateResult:
    gate: str
    passed: bool
    severity: Severity
    detail: str = ""


@dataclass(frozen=True)
class Decision:
    action: str                    # "PUBLISH" or "QUARANTINE_BATCH"
    publish_rows: tuple[dict, ...]
    quarantine_rows: tuple[dict, ...]
    results: tuple[GateResult, ...]


def batch_id_for(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()[:16]


def parse(raw: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(raw.decode())))


def completeness_gate(rows: list[dict], expected_rows: int) -> GateResult:
    return GateResult("completeness", len(rows) == expected_rows, Severity.BLOCK,
                      f"{len(rows)} rows, manifest says {expected_rows}")


def valid_row(r: dict) -> bool:
    try:
        return bool(r.get("security_id")) and float(r["close"]) > 0
    except (KeyError, TypeError, ValueError):
        return False


def row_gate(rows: list[dict], max_reject_ratio: float):
    # Pure function: the same rows give the same split, so a replay is deterministic.
    good = [r for r in rows if valid_row(r)]
    bad = [r for r in rows if not valid_row(r)]
    ratio = len(bad) / max(len(rows), 1)
    # A few bad rows go to quarantine and the rest publishes.
    # Too many bad rows means the file is broken, so hold the whole batch.
    result = GateResult("row_validity", ratio <= max_reject_ratio, Severity.BLOCK,
                        f"{len(bad)} rejected ({ratio:.1%})")
    return result, good, bad


def coverage_gate(rows: list[dict], expected_ids: set[str], min_coverage: float = 0.98) -> GateResult:
    cov = len({r["security_id"] for r in rows} & expected_ids) / max(len(expected_ids), 1)
    return GateResult("coverage", cov >= min_coverage, Severity.WARN, f"coverage {cov:.1%}")


def run_gates(raw: bytes, expected_rows: int, expected_ids: set[str],
              max_reject_ratio: float = 0.01) -> Decision:
    rows = parse(raw)
    g1 = completeness_gate(rows, expected_rows)
    if not g1.passed:
        return Decision("QUARANTINE_BATCH", (), tuple(rows), (g1,))
    g2, good, bad = row_gate(rows, max_reject_ratio)
    if not g2.passed:      # stop here: coverage of a broken file would mislead
        return Decision("QUARANTINE_BATCH", (), tuple(rows), (g1, g2))
    g3 = coverage_gate(good, expected_ids)
    return Decision("PUBLISH", tuple(good), tuple(bad), (g1, g2, g3))


raw = b"security_id,close\nS1,190.1\nS2,410.2\nS3,-1\n"
ids = {"S1", "S2", "S3"}

strict = run_gates(raw, expected_rows=3, expected_ids=ids)
print(strict.action, [(r.gate, r.passed) for r in strict.results])
# QUARANTINE_BATCH [('completeness', True), ('row_validity', False)]
# One bad row in three is 33%, far above the 1% limit, so the whole batch is held.

lenient = run_gates(raw, expected_rows=3, expected_ids=ids, max_reject_ratio=0.5)
print(lenient.action, len(lenient.publish_rows), len(lenient.quarantine_rows),
      [(r.gate, r.passed) for r in lenient.results])
# PUBLISH 2 1 [('completeness', True), ('row_validity', True), ('coverage', False)]
# With a 50% limit, S1 and S2 publish, S3 goes to the row quarantine,
# and the coverage warning (2 of 3 expected securities) alerts the owner.

assert run_gates(raw, 3, ids) == run_gates(raw, 3, ids)   # replay gives the same decision
```

Rules are versioned like code. Record `rules_version` with every gate result, so you can answer "why did this batch pass in March?" with the rules that ran in March.

### Quarantine queues

Quarantined rows are missing from the published dataset until someone fixes their cause. Each item therefore needs an owner, a reason a person can act on, and an age that triggers an alert.

```sql
CREATE TABLE quarantine (
    quarantine_id  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id      TEXT        NOT NULL,
    dataset        TEXT        NOT NULL,
    batch_id       TEXT        NOT NULL,         -- points at the raw file in landing
    scope          TEXT        NOT NULL CHECK (scope IN ('ROW', 'BATCH')),
    gate           TEXT        NOT NULL,
    reason         TEXT        NOT NULL,         -- 'identifier FB/XNAS resolves to 0 securities'
    payload        JSONB,                        -- the rejected row, for ROW scope
    rules_version  TEXT        NOT NULL,
    parser_version TEXT        NOT NULL,
    status         TEXT        NOT NULL DEFAULT 'OPEN'
                   CHECK (status IN ('OPEN', 'TRIAGED', 'RELEASED', 'DISCARDED')),
    owner          TEXT        NOT NULL,         -- the dataset owner's on-call alias
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at    TIMESTAMPTZ,
    resolution     TEXT                          -- what was done and by whom
);
CREATE INDEX ON quarantine (tenant_id, status, created_at);
```

- Releasing an item means fixing its cause (a new identifier mapping, a parser fix, a vendor resend) and re-running the batch through every gate. There is no button that publishes a quarantined row unchanged, because that would let a person skip validation.
- Each tenant has its own queue and its own alerts. A platform-wide count is useless when one team's broken vendor contributes 99% of it.
- Alert on age and on rate. An item open past its SLA pages the owner. A sudden jump in the rejection rate for one dataset usually means the vendor changed a format, and it should page before the queue fills.
- Discarding needs a written reason, and the raw file stays in landing either way.

### Replayability

Replay works when the output is a function of inputs you kept: the raw bytes, the parser version, the rules version, and the reference data as of the batch date. Store all four.

- Landing is write-once (S3 Object Lock or an equivalent), and the object key contains the content hash. A vendor resend with identical bytes gets the same `batch_id` and is recorded as a redelivery without reprocessing. A resend with different bytes is a new batch and, once published, a new version.
- The manifest table is the ledger: `(batch_id, tenant_id, dataset, business_date, landed_at, sha256, parser_version, rules_version, status, published_snapshot_id)`. Kafka carries events about batches, and the batches themselves live in object storage, so replay does not depend on Kafka retention.
- Publishing is idempotent. A re-run for the same batch and the same versions writes the same rows into a new snapshot and swaps the pointer, or it detects that the snapshot already exists and does nothing.
- Readers see versions, not mutations. A correction produces a new snapshot, and the old one stays readable for backtests that pinned it (Section 10).

Replay comes in three forms, and each needs its own guard:

| Replay | Trigger | Guard |
|---|---|---|
| One batch, same code | Transient failure, quarantine release | Idempotent publish; same versions produce the same output |
| Date range, new parser or rules | Parser bug fix, new validation rule | Write to a shadow version, diff it against the published one (row counts, keys, value changes), and promote only after the owner reviews the diff |
| Full rebuild of a dataset | Schema redesign, vendor history reload | Run in the backfill tier (Section 11) so it cannot delay production ingestion; publish as a new dataset version, never in place |

### Failure modes to address

```
Vendor sends a truncated file:
  → G1 row count vs manifest fails → whole batch quarantined, owner paged
  → Yesterday's version stays published; readers see staleness via freshness metadata

One tenant's vendor floods the ingest queue (re-sends 5 years of history):
  → Per-tenant Kafka quotas and worker concurrency caps contain it
  → History reload is routed to the backfill tier, not the SLA tier

Identifier mapping is missing for a new listing:
  → G2 quarantines those rows only; the reference data team fixes the mapping
  → Release re-runs the batch; the published version gains the rows

Parser bug found after three weeks of bad output:
  → Fix parser, bump parser_version, replay the 15 trading days to a shadow version
  → Diff, promote, notify readers which snapshots changed
```

## Section 10: Design a feature and time-series store for point-in-time queries and reproducible backtests

Section 5 made one table bitemporal. A feature store applies the same idea to thousands of derived series (momentum, earnings surprise, analyst revisions, liquidity), many of them written by researchers. On top of point-in-time correctness, it has to answer two audit questions: where did this number come from, and will a backtest run today give the same result as it did in March?

### Problem statement

Store 5,000 features for 60,000 securities with daily history back to 2000, plus intraday features for 5,000 securities at one-minute bars for the last two years. Researchers request "these 200 features for this universe, as known at each rebalance date" for backtests. Production reads the latest values for today's universe before the open. A backtest published to the investment committee must be reproducible bit for bit for seven years.

Rough size: 5,000 features × 60,000 securities × 6,000 days is 1.8 trillion cells at most, but most features cover a few thousand securities, so expect tens of billions of rows. The intraday part adds about 5,000 securities × 390 minutes × 504 days, roughly 1 billion rows per intraday feature. Both are columnar lake tables, not PostgreSQL.

### Three timestamps per value

Section 5 used valid time and system time. A feature store needs one more, because a fact can be recorded by us before the market could have acted on it, or long after.

| Column | Meaning | Example: Q1 EPS for one company |
|---|---|---|
| `valid_date` | The period or date the value describes | 2024-03-31 |
| `available_at` | The earliest moment a market participant could have known this version of the value | 2024-05-02 20:05 UTC, the press release after the close |
| `recorded_at` | When our system wrote this version | 2024-05-02 20:30 UTC |

Corrections come in two kinds, and they set `available_at` differently:

- A vendor restatement is new information. The company restates Q1 EPS on 2024-05-20, so the new row has `available_at` = 2024-05-20 08:00 and `recorded_at` = 2024-05-20 09:00. Before 20 May nobody could have traded on the new number.
- A fix of our own bug is not new information. If our parser misread the release and we correct it on 2024-06-01, the market knew the right number on 2 May, so the new row keeps `available_at` = 2024-05-02 20:05 and only `recorded_at` moves to 2024-06-01.

Copying the original `available_at` onto a vendor restatement is a look-ahead bug: a backtest would trade on the restated number from 2 May.

Filtering on `valid_date` alone is another way to leak the future: the quarter ended 31 March, but nobody knew the number until 2 May.

### Data model

```
feature_registry                      (one row per feature version, immutable)
  feature_id, version, owner, description, code_ref (git commit),
  image_digest, inputs (dataset + version list), availability_rule,
  status (DRAFT | PUBLISHED | DEPRECATED), created_at

feature_values                        (append-only, Iceberg or Delta)
  feature_id, version, security_id, valid_date,
  available_at, recorded_at, value, run_id
  partitioned by (feature_id, month(valid_date)), sorted by (security_id, valid_date)

feature_runs                          (lineage, one row per computation run)
  run_id, feature_id, version, input_snapshot_ids, started_at, finished_at,
  rows_written, triggered_by
```

A feature version is immutable. Changing the code, an input dataset, or the availability rule creates version 2, and version 1 stays readable. Nothing in `feature_values` is updated or deleted: a correction is a new row with a later `recorded_at`. Deletes happen only for legal reasons (a licence ends), and they get their own audit record.

### Point-in-time queries

A backtest asks, for each rebalance time `ts` and each security, for the value of the latest period known at `ts`, in its latest version known at `ts`. There are two readings of "known", and the store should support both:

- As recorded: what did our production system actually hold at `ts`? Filter `recorded_at <= ts`. This answers audit and incident questions ("what did the signal see on the morning of the loss?").
- As computable: what was knowable at `ts`, using everything we have recorded up to the backtest's knowledge cutoff? Filter `available_at <= ts` and `recorded_at <= cutoff`. This is the right reading for research backtests, because it includes fixes of our own bugs, and it is the only reading that works for a feature defined today and backfilled to 2000, whose rows all have today's `recorded_at`. The cutoff is fixed in the backtest manifest, so the result does not change when new corrections arrive.

Sample rows for security 42 (`eps_surprise`, version 1):

| run | `valid_date` | `available_at` | `recorded_at` | value | What happened |
|---|---|---|---|---|---|
| r0 | 2023-12-31 | 02-10 21:00 | 02-10 21:30 | 0.30 | Q4 release |
| r1 | 2024-03-31 | 05-02 20:05 | 05-02 20:30 | 0.12 | Q1 release |
| r2 | 2023-12-31 | 05-15 08:00 | 05-15 09:00 | 0.25 | Vendor restates Q4 |
| r3 | 2024-03-31 | 05-20 08:00 | 05-20 09:00 | 0.08 | Vendor restates Q1 |
| r4 | 2024-03-31 | 05-02 20:05 | 06-01 10:00 | 0.11 | We fix our parser bug on the Q1 release |

As computable, with cutoff 2024-06-03:

```sql
SELECT ts, security_id, valid_date, value, run_id
FROM (
    SELECT r.ts, v.security_id, v.valid_date, v.value, v.run_id,
           ROW_NUMBER() OVER (
               PARTITION BY r.ts, v.security_id
               ORDER BY v.valid_date DESC, v.available_at DESC, v.recorded_at DESC
           ) AS rn
    FROM rebalance_times r
    JOIN feature_values v
      ON v.available_at <= r.ts
    WHERE v.feature_id = 'eps_surprise' AND v.version = 1
      AND v.recorded_at <= TIMESTAMPTZ '2024-06-03 00:00+00'
) t
WHERE rn = 1
ORDER BY ts;
-- 05-02 14:30  Q4  0.30  r0   (Q1 not released until after the close)
-- 05-03 14:30  Q1  0.11  r4   (our fix: the market knew 0.11 on 2 May)
-- 05-16 14:30  Q1  0.11  r4   (the Q4 restatement does not replace the newer Q1 period)
-- 05-21 14:30  Q1  0.08  r3   (the vendor restatement is public from 20 May)
```

As recorded:

```sql
SELECT ts, security_id, valid_date, value, run_id
FROM (
    SELECT r.ts, v.security_id, v.valid_date, v.value, v.run_id,
           ROW_NUMBER() OVER (
               PARTITION BY r.ts, v.security_id
               ORDER BY v.valid_date DESC, v.recorded_at DESC
           ) AS rn
    FROM rebalance_times r
    JOIN feature_values v
      ON v.available_at <= r.ts
     AND v.recorded_at  <= r.ts
    WHERE v.feature_id = 'eps_surprise' AND v.version = 1
) t
WHERE rn = 1
ORDER BY ts;
-- 05-02 14:30  Q4  0.30  r0
-- 05-03 14:30  Q1  0.12  r1   (production held the buggy value until 1 June)
-- 05-16 14:30  Q1  0.12  r1
-- 05-21 14:30  Q1  0.08  r3
```

The sort order does the work. `valid_date DESC` picks the latest period, so a late restatement of Q4 cannot replace Q1. Within a period, the latest `available_at` wins, and `recorded_at` breaks the tie between our own versions.

A plain `ASOF JOIN` on one timestamp (DuckDB, ClickHouse, kdb+, pandas `merge_asof`) gives the wrong answer on raw rows: it returns the most recently known row, which on 16 May is the Q4 restatement. To use an as-of join for speed, first materialize a timeline per feature with one row per change of the answer above (security, time from which it holds, value), then as-of join rebalance times to that timeline. A join on `valid_date = rebalance_date` is also wrong: it would attach the Q1 number to dates in April, before anyone knew it.

The danger with backfills is a job that reads today's version of its inputs, such as restated fundamentals or today's index membership. Its `available_at` values look honest, but the values contain information from the future. The backfill job must read its inputs through the same as-computable API that backtests use, with each input's `available_at <= ts`, and the registry records which input snapshots it used.

### Reproducible backtests

A backtest is reproducible when everything it read is pinned. Write a manifest at submission time and store it with the results:

```json
{
  "backtest_id": "bt-2024-06-03-0042",
  "knowledge_cutoff": "2024-06-03T00:00:00Z",
  "features": [{"feature_id": "eps_surprise", "version": 1, "snapshot_id": 8812734}],
  "datasets": [{"name": "prices_eod", "snapshot_id": 77120},
               {"name": "index_membership", "snapshot_id": 3011}],
  "universe": "SPX", "calendar_version": "xnys-2024.05",
  "code_ref": "git:4f9c2e1", "image_digest": "sha256:ab12...",
  "params": {"lookback": 20, "rebalance": "monthly"}, "random_seed": 7
}
```

- Iceberg snapshot IDs or Delta table versions give time travel. Use them in the manifest rather than timestamps: a rollback can change which snapshot was current at a given time, an expired snapshot makes a timestamp resolve to nothing, and one ID per table pins a consistent set of tables without depending on clock alignment between writers.
- Snapshot expiry and compaction delete old files. Tag the snapshots that published research depends on (Iceberg tags with their own retention, or a Delta clone), or the seven-year promise breaks the first time someone runs `expire_snapshots`.
- Re-running with the same manifest must give identical numbers. Test it: rerun a sample of last quarter's published backtests every week and compare results. Floating-point differences usually come from non-deterministic aggregation order in parallel code, so sort before aggregating, fix the library versions in the image, pin the number of math-library threads, and run on the same CPU architecture.

### Auditability

- Lineage runs from a value to its run (`run_id`), from the run to its input snapshots, from those snapshots to ingestion batches (Section 9 manifest), and from batches to raw files by content hash. Being able to walk that chain for any number in a report is the audit requirement.
- The registry records who published each feature version and which review approved it. Treat a feature like code: merge request, tests (no look-ahead: the value at T must not change when data after T is deleted), and approval.
- Log reads as well as writes for licensed datasets. Vendors audit which teams accessed their data.

### Storage layout and serving

| Need | Store | Why |
|---|---|---|
| Backtest reads: many features × many securities × long history | Iceberg or Delta on object storage, read by Spark, DuckDB, or Polars | Cheap storage, time travel, column pruning, partition pruning by feature and month |
| Interactive research on recent intraday data | ClickHouse with `ASOF JOIN`, ordered by `(feature_id, security_id, ts)` | Sub-second scans over billions of rows |
| Production read before the open: latest value for today's universe | A materialized "latest" table, or Redis keyed by `(feature_id, version, security_id)` | Point lookups; rebuilt from the lake after each publish, so it can always be thrown away and recreated |

The lake is the source of truth. The other two are caches built from it, and each row they serve carries the snapshot ID it came from.

### Key trade-offs

| Decision | Option A | Option B | Choose when |
|---|---|---|---|
| Corrections | Append a new version row | Update in place | Always append when backtests or audits depend on history; update in place only for scratch data |
| Point-in-time logic | In a shared query API or library | In each researcher's SQL | Shared API: one place to get it right, and one place to test |
| Backfilled history | Compute from point-in-time inputs | Compute from current inputs | Point-in-time always for anything used in a backtest; current inputs only for exploratory plots, labelled as such |
| Wide vs long layout | One column per feature | One row per (feature, security, date) | Long for a store with thousands of independently versioned features; wide materialized views for a fixed model's input set |

## Section 11: Compute isolation, fair scheduling, observability, and graceful degradation

Sections 9 and 10 assume compute is there when needed. In practice the same cluster runs SLA-bound ingestion, production feature builds due before the open, interactive research queries, and backtest sweeps that arrive in bursts (200 jobs submitted the evening before a research review). The goal is to keep production on time and give research a fair share of the remaining capacity.

### Workload classes

Start the design by naming the classes, because every later mechanism (quotas, priorities, alerts) is keyed by them.

| Class | Examples | Shape | Objective |
|---|---|---|---|
| P0 production | Ingestion and publish for production datasets, pre-open feature build | Predictable peaks after each market close | Deadline: published by 05:30 New York time |
| P1 scheduled | Daily research datasets, nightly feature refreshes | Steady, scheduled | Finish within the night |
| P2 interactive | Notebook queries, small backtests | Short, latency-sensitive, working hours | p95 queue wait under 30 seconds |
| P3 bulk | Parameter sweeps, backfills, replays from Section 9 | Bursty, large, can be paused | Throughput; fair share between teams |

### Isolation

Isolate along every resource that one workload can exhaust. CPU and memory are the obvious ones; database connections, Kafka bandwidth, object-store request rates, and scheduler capacity are easy to forget and can stall production just as well.

| Layer | Mechanism |
|---|---|
| Nodes | A reserved node pool sized for P0's normal peak (Kubernetes taints and tolerations); above that, P0 overflows into the shared pool, where it outranks everything else. P3 runs on spot or preemptible nodes |
| Containers | CPU and memory requests and limits on every pod; a `LimitRange` default so nobody forgets; `ResourceQuota` per tenant namespace |
| Queueing | Kueue or YARN capacity queues: a guaranteed quota per team, with borrowing of idle capacity that is reclaimed when the owner needs it |
| Priority | Kubernetes `PriorityClass` per class. A higher class can preempt any lower one; to let P0 preempt only P3, do it in Kueue, and give P3 `preemptionPolicy: Never` so it never preempts anything |
| Databases | Research queries go to replicas, never the primary; a connection pool per tenant (PgBouncer); `statement_timeout` per role; ClickHouse `max_memory_usage` and `max_execution_time` per user profile |
| Kafka | Client quotas per tenant (`producer_byte_rate`, `consumer_byte_rate`, `request_percentage`) |
| Object storage | Spread hot prefixes, because request-rate limits apply per prefix; cap concurrent readers per job |
| Blast radius | Pipelines per source (Section 8, pattern 6); one tenant's broken DAG cannot block another's |

### Fair scheduling

Strict priority between classes and weighted fair share within a class is a common design. Inside P3, the next job comes from the tenant with the lowest usage relative to its weight. A team that submits 500 jobs then takes turns with a team that submits 5, instead of making them wait behind all 500. Usage should decay over time, so one burst last week does not count against a team forever.

```python
from collections import deque


class FairScheduler:
    """Weighted fair share across tenants, with strict priority between classes.

    Within a class, the next job comes from the tenant whose usage divided by
    weight is lowest. Usage is in core-seconds and decays every accounting window.
    """

    def __init__(self, weights: dict[str, float], decay: float = 0.5):
        self.weights = weights
        self.usage = {t: 0.0 for t in weights}
        self.queues = {}               # (priority, tenant) -> deque of jobs
        self.decay = decay

    def submit(self, tenant: str, job: str, priority: int) -> None:
        self.queues.setdefault((priority, tenant), deque()).append(job)

    def next_job(self):
        waiting = [k for k, q in self.queues.items() if q]
        if not waiting:
            return None
        top = min(p for p, _ in waiting)               # 0 = most urgent class
        tenants = [t for p, t in waiting if p == top]
        tenant = min(tenants, key=lambda t: self.usage[t] / self.weights[t])
        return tenant, self.queues[(top, tenant)].popleft()

    def record(self, tenant: str, core_seconds: float) -> None:
        self.usage[tenant] += core_seconds

    def tick(self) -> None:                            # call once per accounting window
        for t in self.usage:
            self.usage[t] *= self.decay


s = FairScheduler({"team-a": 1.0, "team-b": 1.0, "prod": 4.0})
for i in range(500):
    s.submit("team-a", f"a{i}", priority=3)
for i in range(5):
    s.submit("team-b", f"b{i}", priority=3)
s.submit("prod", "eod-publish", priority=0)

order = []
for _ in range(12):
    tenant, job = s.next_job()
    s.record(tenant, 60.0)
    order.append(job)
print(order)
# ['eod-publish', 'a0', 'b0', 'a1', 'b1', 'a2', 'b2', 'a3', 'b3', 'a4', 'b4', 'a5']
```

Points to raise when you present this:

- Jobs ask for CPU, memory, and GPUs in different proportions. Dominant resource fairness compares tenants by their largest share of any one resource, so a memory-heavy team cannot claim it is using little because its CPU share is small.
- Strict priority can starve P3 forever. Age waiting jobs (raise priority with wait time) or reserve a minimum share for P3.
- Preemption is only cheap if jobs checkpoint. Require P3 jobs longer than about 15 minutes to checkpoint, or preemption throws away hours of work and teams learn to request P1.
- Cap running jobs per user as well as per team, so one person's sweep does not take the team's whole quota.

### Handling bursts

- Queue at admission, outside the cluster. A burst becomes a longer queue with a visible position and an estimated start time, not 200 pods stuck in `Pending` that push the cluster autoscaler to its limit.
- Push back on submitters. The job API returns `429` with `Retry-After` once a tenant's queue passes its limit, and the client library respects it.
- Autoscale with a ceiling. Scale P3 node pools on queue depth, up to a budget cap per tenant. Scale P0 ahead of known peaks (the US close, month end) on a schedule, because reactive scaling takes minutes to add nodes.
- Split large jobs. A 5,000-instrument backtest becomes 50 shards of 100 instruments. Shards interleave fairly with other tenants' work, and a lost shard is retried alone.
- Cache shared inputs. Fifty backtests over the same universe and features should read one materialized snapshot, not run fifty identical scans.

### Observability

Measure each tenant and each class separately, as well as the platform overall. Pillar 12 covers instrumentation and SLO alerting; these are the signals specific to a shared platform.

| Signal | Why it matters |
|---|---|
| Dataset freshness: time since last successful publish, per dataset | The SLO researchers feel. Example: "US equity EOD prices published by 05:30 New York time on 99.5% of trading days" |
| Gate outcomes: pass, warn, block, quarantined rows, per dataset | A rise in rejections is often the first sign of a vendor format change |
| Quarantine age and size per tenant | Shows whether owners are triaging |
| Queue wait time p50 and p95 per class and tenant | Fairness problems show up here first; average wait hides one starved team |
| Quota use and borrowed capacity per tenant | Explains who is waiting for whom; input for chargeback |
| Preemptions and checkpoint restarts | Too many means P0 is under-provisioned or jobs do not checkpoint |
| Cost per tenant and per backtest | Makes bursts a budget conversation instead of an incident |

Keep `tenant_id` and `class` as metric labels. Put `batch_id`, `run_id`, and `backtest_id` in logs and trace attributes, not metric labels, or the metrics backend will hit its cardinality limit. Alert on SLO burn rate, so a freshness miss pages someone while there is still time to recover before the open.

### Graceful degradation

Decide the order of degradation steps before the incident, write it in the runbook, and automate the first steps. As pressure on P0 rises:

1. Pause new P3 backfills and replays. Running ones checkpoint and yield.
2. Stop P3 borrowing from other quotas; reclaim borrowed capacity for P0 and P1.
3. Lower per-user concurrency for P2 and P3, and return `429` with queue position to new submissions.
4. Serve the previous published version of datasets that are late, with a staleness flag in the response metadata, so readers can tell yesterday's data from today's.
5. Defer `WARN`-level checks that are expensive (cross-vendor comparison, drift statistics) and run them after the deadline.
6. Shed interactive queries above a cost estimate, with an error that says why and when to retry.

Two things never degrade: `BLOCK` gates and point-in-time semantics. Under pressure, the platform publishes late or serves an older version with a flag. It does not publish data that skipped validation, and it does not answer an as-of query with the current version because the as-of path is slow. A researcher who sees a staleness flag can wait or adjust; nobody notices silently wrong data until it has been used in a backtest.

### Failure modes to address

```
A team submits a 200-job sweep at 17:00 New York, while US close files are landing:
  → Sweep queues in P3; P0 ingestion runs on its reserved pool, and P3 cannot take the shared
    database replicas, Kafka quota, or object-store request budget that P0 also uses
  → Sweep starts on spot nodes; preempted shards resume from checkpoints

Vendor file arrives 2 hours late, pre-open build is at risk:
  → Freshness burn-rate alert pages the dataset owner
  → The late file compresses P0's work into a shorter window, so P0 overflows its reserved pool
  → Degradation steps 1 to 3 free shared capacity; P0 build runs as soon as the file passes gates
  → If still late: publish yesterday's features with a staleness flag; production
    signal owners decide whether to trade on them

One team's notebook runs a full-history scan on the ClickHouse cluster:
  → Per-user max_memory_usage and max_execution_time kill the query
  → The team gets an error that points to the lake for full-history reads

Kubernetes control plane slow during a burst (thousands of Pending pods):
  → Admission queue outside the cluster caps pods per tenant
  → Scheduler and API server metrics on the platform dashboard, separate from job metrics
```

## Practice problems

### Problem 1: Design a financial data ingestion system
*Posting lines it exercises: "build and maintain APIs, messaging systems, and integration layers that connect data producers and consumers" and "data storage and processing solutions, including schema design".*

You have 15 market data vendors, each with different formats (CSV, JSON, FIX protocol,
proprietary binary). Vendors push data at different times. Some are real-time (tick),
some are end-of-day batches. Design the ingestion and normalization system.

Draw: component diagram + data flow
Discuss: schema evolution, idempotency, failure isolation, monitoring

### Problem 2: Design a real-time signal computation pipeline
*Posting lines it exercises: "event-driven architecture" and "batch and streaming data".*

Researchers define alpha signals as Python functions of recent price/volume data.
The system must compute these signals in real time as new ticks arrive and
publish results to downstream position management systems.

Draw: component diagram
Discuss: exactly-once vs at-least-once, backpressure, fan-out

### Problem 3: Scale your ETL pipeline 10x
*Classic follow-up question*

Your pipeline currently processes 50GB/day in 30 minutes.
The business just acquired a new data source: 500GB/day, same 30-minute SLA.
How do you scale it?

Talk through: partitioning strategy, horizontal vs vertical scaling,
Spark vs single-machine, storage tier optimization

### Problem 4: Shared research data platform, end to end
*Posting lines it exercises: "own critical systems end-to-end" and "diagnose and resolve complex production issues".*

30 research teams and the production signal pipeline share one ingestion platform,
one feature store, and one compute cluster. A vendor resends six months of corrected
fundamentals at 17:00 New York, the same evening three teams submit backtest sweeps.
Walk through what happens from landing to the next morning's pre-open build.

Draw: Sections 9, 10, and 11 as one diagram
Discuss: which gates run, what gets quarantined, which snapshots change, which backtests
are affected, what is queued or preempted, and what the on-call engineer sees

### Problem 5: Reproduce a backtest from last year
*Posting lines it exercises: "schema design" and "improve testing, CI/CD, observability".*

The investment committee asks why a strategy's Sharpe ratio fell from 1.4 in last
year's report to 1.1 today. Design what the platform must have stored for you to
answer within a day, and how you would split the difference between data
corrections, feature version changes, and code changes.

Discuss: backtest manifests, snapshot retention and tags, as-recorded vs as-computable
reads, and the weekly reproducibility test

## Interview Q&A

Answer aloud first, then open the answer.

1. What is the difference between ETL and ELT? When would you choose each?
   <details><summary>Answer</summary>

   ETL transforms in a separate engine before loading; ELT loads raw data and transforms inside the warehouse. Choose ELT for warehouse-centric analytics with SQL transforms and raw-data retention. Choose ETL when data must be masked or filtered before it lands, when transforms do not fit SQL, or when the target cannot do heavy compute.

   </details>

2. What does idempotency mean for a data pipeline? How do you implement it?
   <details><summary>Answer</summary>

   Re-running produces the same final state. Implement it with deterministic input windows, upserts on a natural key or partition overwrites, deduplication by event id, idempotency keys for external side effects, and processed offsets/batches recorded in the same transaction as the results.

   </details>

3. What is backpressure? How does Kafka handle it naturally?
   <details><summary>Answer</summary>

   Backpressure is what happens when downstream is slower than upstream: without control, buffers and memory blow up. Kafka consumers pull at their own pace, so unconsumed data simply waits on disk (lag) up to the retention limit, and producers are not slowed by slow consumers. You monitor lag and scale consumers.

   </details>

4. What is look-ahead bias and how does bi-temporal modeling prevent it?
   <details><summary>Answer</summary>

   Using information in a backtest that was not available at the simulated time (later revisions, restatements, survivorship). Bitemporal modeling stores valid time and system time; querying "as known at T" (`system_start <= T AND system_end > T`) returns only what had been recorded by T.

   </details>

5. What is the Bronze/Silver/Gold (Medallion) architecture?
   <details><summary>Answer</summary>

   Bronze: raw, append-only, replayable. Silver: cleaned, typed, deduplicated, one row per entity. Gold: business aggregates for consumers. Each layer can be rebuilt from the one below.

   </details>

6. How does `SELECT FOR UPDATE SKIP LOCKED` enable safe distributed dequeue?
   <details><summary>Answer</summary>

   Each worker runs `SELECT … FOR UPDATE SKIP LOCKED LIMIT n` on pending rows. Rows locked by other workers are skipped instead of waited on, so workers claim disjoint jobs without blocking each other, and the claim (status, lease) is written in the same transaction. Add a lease token so a stale worker cannot overwrite a reclaimed job.

   </details>

7. What is the difference between at-least-once and exactly-once delivery?
   <details><summary>Answer</summary>

   At-least-once: nothing is lost, duplicates are possible. Exactly-once: each message's effect appears once, which Kafka guarantees only for Kafka→Kafka with transactions. Across system boundaries, use at-least-once with idempotent writes.

   </details>

8. What is partition pruning and what enables it in both Kafka and PostgreSQL?
   <details><summary>Answer</summary>

   In PostgreSQL the planner skips partitions whose bounds cannot match a filter on the partition key (with constants or parameters). Kafka has no query-time pruning: the closest idea is the message key, which decides the partition, so each consumer reads only the partitions it owns and per-key order is preserved. It cannot skip data by filter.

   </details>

9. How do you design a pipeline to handle schema changes from upstream sources?
   <details><summary>Answer</summary>

   Schema contracts and compatibility rules: a schema registry enforcing backward-compatible changes (add optional fields). Bronze stores raw data (schema-on-read); Silver enforces the schema and quarantines rows that do not conform. Alert on drift. Additive changes merge automatically; breaking changes get a new versioned topic or table and a coordinated migration.

   </details>

10. A pipeline job fails halfway through a 10M-row load. How do you recover?
   <details><summary>Answer</summary>

   Make the load restartable and idempotent. Load in chunks over a deterministic range (id or time) and record finished chunks in a checkpoint table, or write to a staging table/partition and swap it in atomically. On restart, skip finished chunks and redo the failed one with upserts: no duplicates, no manual cleanup.

   </details>

11. What is the CAP theorem? Where does Kafka sit?
   <details><summary>Answer</summary>

   During a network partition a system must choose consistency (reads see the latest write, or get an error) or availability (every request gets a non-error answer). Kafka's position depends on configuration: with `acks=all`, `min.insync.replicas=2`, and unclean leader election off, it chooses consistency, rejecting writes when too few replicas are in sync. With `acks=1` or unclean election on, it chooses availability and can lose acknowledged messages. PACELC adds the normal-case trade-off: latency vs consistency.

   </details>

12. How do you fan-out computed results to 50 downstream consumers efficiently?
   <details><summary>Answer</summary>

   Publish results once to a Kafka output topic; each downstream service reads it with its own consumer group and offsets, so adding a consumer affects neither producers nor other consumers. For request/response access, serve the latest values from a cache (e.g. Redis) or push them through a WebSocket gateway instead of 50 services polling the source.

   </details>

13. Why should a price history not be keyed by ticker?
   <details><summary>Answer</summary>

   Tickers change, are reused by different companies over time, and are unique only per exchange. Key history by an internal security ID that is never reused, and keep every external identifier (ticker, ISIN, FIGI, vendor IDs) in a mapping table with validity ranges. Resolve each incoming row using its own business date, and use an exclusion constraint so one identifier cannot map to two securities at the same time.

   </details>

14. How do you adjust prices for splits and dividends without look-ahead bias?
   <details><summary>Answer</summary>

   Store raw prices and the corporate actions with their ex-dates and announcement times. Compute the adjustment factor for each day as the product of the factors of actions after that day, counting only actions announced by the as-of date of the backtest. Pre-adjusted series from a vendor bake in actions that had not happened yet, which is harmless for returns but wrong for anything that uses price levels.

   </details>

15. What is survivorship bias, in data terms, and how does the schema prevent it?
   <details><summary>Answer</summary>

   A dataset that contains only securities alive today, so a backtest never holds the ones that were delisted or went bankrupt. Prevent it by keeping delisted securities and their final returns in the price history, and by storing universe membership with date ranges so each rebalance uses the members on that date.

   </details>

16. A vendor file fails validation for 30% of its rows. Do you publish the other 70%?
   <details><summary>Answer</summary>

   No. A rejection rate that high usually means the vendor changed the format or sent a broken file, and the remaining rows may be a biased subset (one exchange, one asset class). Hold the whole batch in quarantine, keep yesterday's version published with a staleness flag, and page the dataset owner. Publish good rows and quarantine bad ones only when the rejected share is below a per-dataset threshold, typically around 1%.

   </details>

17. How do you make ingestion replayable a year later?
   <details><summary>Answer</summary>

   Keep the raw bytes write-once in object storage with the content hash in the key, and record in a manifest table which parser version, rules version, and reference-data snapshot processed each batch. Kafka carries events about batches, so replay does not depend on its retention. Publishing is idempotent and creates a new snapshot. Replays with new code go to a shadow version, get diffed against the published one, and are promoted after review.

   </details>

18. What does releasing an item from quarantine mean?
   <details><summary>Answer</summary>

   Fixing the cause (an identifier mapping, a parser bug, a vendor resend) and re-running the batch through every gate. Nobody publishes a quarantined row unchanged, because that skips validation. Each tenant has its own queue, items have an owner and an SLA, and the platform alerts on item age and on sudden jumps in rejection rate.

   </details>

19. Why does a feature store need both `available_at` and `recorded_at`?
   <details><summary>Answer</summary>

   `available_at` is when the market could first have known a version of a value, such as an earnings release after the close. `recorded_at` is when our system wrote that version. A vendor restatement is new information, so it gets a new `available_at`; a fix of our own bug keeps the original `available_at` and only gets a new `recorded_at`. Research backtests read "as computable": `available_at <= ts` and `recorded_at <=` a cutoff fixed in the manifest, which also works for features backfilled today. Audits read "as recorded": `recorded_at <= ts`, which shows what production actually held. In both, take the latest `valid_date` first, so a late restatement of an older period does not replace a newer one.

   </details>

20. What do you need to store so a backtest from last year reproduces exactly?
   <details><summary>Answer</summary>

   A manifest written at submission: snapshot IDs (not timestamps) of every dataset and feature version read, the universe and calendar versions, the code commit, the container image digest, the parameters, and the random seed. Tag those snapshots so expiry and compaction keep their files. Rerun a sample of published backtests every week and compare the results to catch non-determinism, such as unordered parallel aggregation.

   </details>

21. 200 research jobs arrive at once on a cluster that also runs production ingestion. What keeps production on time?
   <details><summary>Answer</summary>

   Production runs on its own node pool with a higher priority class that can preempt bulk work. Research jobs go into an admission queue outside the cluster, with per-team quotas, weighted fair share between teams, and per-user caps, and they run on spot nodes with checkpoints so preemption is cheap. If production is still at risk, the runbook pauses backfills, reclaims borrowed capacity, and serves the previous dataset version with a staleness flag. `BLOCK` gates and point-in-time reads are never relaxed.

   </details>

## GitHub practice repos

| Repo | Stars | What to do |
|------|----|-----------|
| [andkret/Cookbook](https://github.com/andkret/Cookbook) | 15.6k | The "Platform & Tools" and "Stream Processing" sections map directly to the system design narratives in this pillar, read before interviews |
| [datastacktv/data-engineer-roadmap](https://github.com/datastacktv/data-engineer-roadmap) | 12.8k | Use the visual roadmap as a self-check: can you answer questions on every node? Gaps here = interview weak points |
| [kislerdm/data-engineering-interviews](https://github.com/kislerdm/data-engineering-interviews) | 67 | Interview Q&A collection for DE roles: quick drill on common system design questions |
| [datadriven-io/data-engineering-interview-handbook](https://github.com/datadriven-io/data-engineering-interview-handbook) | 24 | Airflow, SQL, Kafka, Spark interview questions: use alongside the self-check questions in this pillar |
| [josephmachado/socialetl](https://github.com/josephmachado/socialetl) | 54 | Pipeline design patterns: fan-out, retry, idempotency in real code: bridges theory (this pillar) to implementation |

## Key links

- [*Designing Data-Intensive Applications*, Martin Kleppmann](https://dataintensive.net/)
- [ByteByteGo system design newsletter](https://bytebytego.com/)
- [Kafka docs](https://kafka.apache.org/documentation/)
- [Airflow docs](https://airflow.apache.org/docs/)
- [Delta Lake docs](https://docs.delta.io/)
- [Start Data Engineering blog](https://www.startdataengineering.com/)

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| Look-ahead bias in backtesting | Use bi-temporal table (`valid_time` + `system_time`); query with `WHERE system_start <= :as_of AND system_end > :as_of` (current rows have `system_end = 'infinity'`) to simulate what was known at that time |
| Schema change from upstream source breaks the whole pipeline | Accept raw in Bronze (schema-on-read); enforce and quarantine in Silver; never block Bronze ingestion on schema validation |
| Pipeline re-run after failure creates duplicate rows | All writes must be idempotent: upsert (`ON CONFLICT DO UPDATE`), partition-replace (`replaceWhere`), or content-hash dedup key |
| Scheduler runs duplicate DAG instances after failover | Use PostgreSQL advisory lock (or Redis `SETNX`) for leader election; only one scheduler process holds the lock at a time |
| Task completes but scheduler doesn't know (worker crashes post-execution) | Use Outbox pattern: write result + "mark complete" in one DB transaction; separate process reads outbox and updates task state |
| Backpressure: fast producer overwhelms slow consumer | Kafka consumer lag is natural backpressure; use `maxOffsetsPerTrigger` in Spark Streaming; use bounded `asyncio.Queue(maxsize=N)` in Python consumers |
| Fan-out to 50 consumers all querying one API endpoint | Write computed results to Kafka output topics; each downstream service is its own consumer group, no polling overhead on the serving layer |
| Circular dependency in DAG definition | Topological sort will raise `ValueError`; restructure pipeline into strict layers (ingest → transform → serve) with no back-edges |
| Financial data warehouse serving wrong point-in-time values | Bi-temporal model mandatory; test with known corporate-action events (splits, restatements) to verify no look-ahead leakage |
| Worker pool exhausted; new jobs queue indefinitely | Add Airflow pool limits and auto-scaling; use Kubernetes-based workers that scale to zero and spin up on demand |
| Real-time tick pipeline produces out-of-order bars | Set watermark equal to maximum expected network jitter + exchange delay; accept and merge late arrivals within the watermark window |
| Data lineage gap: can't trace where a column came from | Use the Airflow OpenLineage provider (`apache-airflow-providers-openlineage`); run dbt through `dbt-ol` (`openlineage-dbt`) for model-level lineage; emit all events to Marquez or DataHub |
| One tenant's vendor reload floods the shared ingest queue | Per-tenant Kafka quotas and worker concurrency caps; route history reloads to the bulk tier so they cannot delay SLA datasets |
| Quarantine table grows and nobody triages it | Queue per tenant with a named owner and SLA; alert on item age and on jumps in rejection rate; release only by re-running all gates |
| Backtest from last year no longer reproduces | Store a manifest of snapshot IDs, code commit, and image digest with every backtest; tag those snapshots so expiry keeps them; rerun a sample weekly |
| Backfilled feature looks great in backtests, then fails live | The backfill read today's restated inputs; recompute it through the point-in-time input API and record the input snapshots in the feature registry |
| Research burst delays the pre-open production build | Separate node pool and higher priority class for production; admission queue, fair share, and spot nodes for bulk work; follow the degradation order in Section 11 |
