# Pillar 11 — System Design for Data Engineers

> **Duration:** 1 week | **Priority:** 🔴 Critical for Senior roles
> **WorldQuant angle:** Every senior JD says *"design distributed, scalable,
> fault-tolerant systems; event-driven architecture; ETL/ELT pipelines"*.
> This pillar turns everything in Pillars 1–10 into interview-ready narratives.

## In 60 seconds

- **Framework:** requirements and numbers → API and data model → high-level flow → deep dives (failures, scale) → trade-offs.
- **Default guarantee:** at-least-once delivery + idempotent writes. Exactly-once holds only inside Kafka with transactions.
- **Point-in-time correctness:** bitemporal tables (valid time + system time) so a backtest only sees what was known at that moment.
- **Ordering and duplicates:** partition by instrument for per-key order; deduplicate by `(source, seq_no)`.
- **Late data:** watermark + correction path; publish provisional results fast and final results when the window closes.

**Do not confuse**

| Pair | Difference |
|---|---|
| Valid time vs system time | When a fact was true in the world vs when we recorded it. |
| Backpressure vs load shedding | Slow the producer or buffer vs deliberately drop work. |
| Exactly-once delivery vs exactly-once effects | A message is delivered once (rarely achievable end to end) vs duplicates are harmless because writes are idempotent. |
| Kafka partition vs PostgreSQL partition | Unit of parallelism and ordering vs storage unit for pruning and retention. |

**Priority:** Must — Sections 1, 2, 3, 5, 7 · Should — 4, 6 · Later — extra practice problems

> **Say this in the interview:** "I start with numbers — events per second, payload size, retention. Then: at-least-once with idempotent writes, partition by instrument for ordering, and a bitemporal store so backtests see only what was known at the time."

---

## 🎯 Learning Objectives

- Fluently walk through any data system design in 40 minutes
- Know the standard tradeoffs (batch vs stream, push vs pull, strong vs eventual)
- Apply the right patterns: idempotency, exactly-once, backpressure, fan-out, SCD
- Design with failure in mind: retries, dead-letters, circuit breakers, replay
- Draw and explain the Bronze/Silver/Gold + Lambda + Kappa architectures

---

## 📚 Resources

| Resource | Type | Free? |
|----------|------|-------|
| [*Designing Data-Intensive Applications*](https://dataintensive.net/) — Kleppmann | 📖 Book | Library/O'Reilly |
| [ByteByteGo — System Design Newsletter](https://bytebytego.com/) | 📄 Newsletter | Free tier |
| [Martin Kleppmann — Lecture Notes (YouTube)](https://www.youtube.com/playlist?list=PLeKd45zvjcDFUEv_ohr_HdUFe97RItdiB) | 🎥 Video | ✅ Free |
| [The Data Engineering Cookbook](https://github.com/andkret/Cookbook) | 📄 PDF | ✅ Free |
| Pillars 5–8 of this course | 📄 This repo | ✅ Free |

---

## Section 1 — Interview Framework (40-Minute Template)

Use this structure for every system design question. The interviewer is scoring
your *thinking process*, not just the final diagram.

```
 0–5 min   CLARIFY — scope, scale, constraints, non-goals
 5–15 min  HIGH-LEVEL DESIGN — components, data flow, APIs
15–30 min  DEEP DIVE — the hardest sub-problem (storage, queue, consistency)
30–35 min  FAILURE HANDLING — retries, DLQ, replay, monitoring
35–40 min  TRADEOFFS & ALTERNATIVES — what you chose and why you didn't pick X
```

### Clarifying Questions to Always Ask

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

---

## Section 2 — Design 1: Large-Scale ETL Pipeline

> **Most likely WorldQuant question.** JD verbatim: *"design, build, and operate
> large-scale data and ETL systems that power the firm's research and investment workflows"*

### Problem Statement
Design a system that ingests financial data from 10+ heterogeneous sources
(REST APIs, SFTP drops, database CDC, market data vendors), normalizes it,
validates quality, and makes it available for downstream research within 15 minutes
of source availability.

**Scale:** 500GB/day raw data, 50+ downstream consumers, 5-year history.

### Clarifications to surface
- Batch or streaming? → Both: vendors push daily files (batch) + real-time tick feeds (stream)
- Idempotency required? → Yes — re-running a pipeline day must produce same result
- Schema changes: → Sources change schema without notice — must handle gracefully
- SLA: → Raw data available in Bronze within 5 min; normalized Silver within 15 min

### High-Level Design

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

### Deep Dive: Idempotency

This is the #1 correctness concern in ETL. Re-running a pipeline twice must
produce **the same result** as running it once.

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

### Deep Dive: Schema Evolution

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

### Deep Dive: Backpressure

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

### Key Tradeoffs to Discuss

| Decision | Option A | Option B | Choose When |
|----------|----------|----------|-------------|
| Batch vs stream | Airflow batch | Kafka streaming | Batch if latency > 5 min OK; stream otherwise |
| ETL vs ELT | Transform in pipeline code | Transform in warehouse (dbt) | ELT if DW is powerful + SQL teams own transforms |
| Row vs columnar store | PostgreSQL (OLTP) | Parquet/DuckDB (OLAP) | Row for writes + point lookups; columnar for analytics |
| Reprocess strategy | Recompute from Bronze | Store raw + transforms separately | Always store raw so you can reprocess with new logic |
| Schema enforcement | Bronze (strict) | Silver (strict) | Bronze: accept everything; enforce in Silver |

### Failure Modes to Address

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

---

## Section 3 — Design 2: Real-Time Market Data Pipeline

### Problem Statement
Design a system that ingests tick-by-tick market data from 20 exchanges
(10M events/sec at peak), normalizes it, computes 1-min/5-min/1-hour OHLCV bars,
and makes it available to 50+ downstream research services with < 500ms latency.

**Scale:** 10M events/sec peak, 50 consumers, sub-second latency requirement.

### High-Level Design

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

### Deep Dive: Exactly-Once vs At-Least-Once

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

### Deep Dive: Late Data Handling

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

- **Watermark = max event time seen so far − 30 s.** It is one value for the whole query, not one per instrument, and it advances only when newer events arrive. If the entire stream goes quiet, no window closes.
- A window `[10:00, 10:01)` is finalized (append mode) once the watermark passes 10:01, i.e. after an event with time ≥ 10:01:30 has been seen, and then the next trigger fires. There is no fixed wall-clock "result after N seconds" guarantee.
- Spark guarantees to keep rows within the threshold; rows older than the watermark *may* be dropped (not guaranteed either way). If corrections matter, capture late ticks in a separate path instead of relying on the aggregation.
- **Trade-off:** a larger watermark gives more complete bars but higher latency and more state.
- **Serving pattern:** publish *provisional* bars at low latency (update mode). Then publish the *final* bar once the window closes, and issue a correction if late ticks arrive. Consumers must know which one they are reading.

### Deep Dive: Fan-Out to 50 Consumers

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

### Key Numbers to Know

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

---

## Section 4 — Design 3: Distributed Job Scheduler (Like Airflow)

### Problem Statement
Design a workflow orchestration system where users define DAGs of dependent tasks,
schedule them (cron or event-triggered), and the system executes them reliably
across a fleet of workers with retries, alerting, and audit logs.

**Scale:** 10,000 DAG runs/day, 100,000 task executions/day, 500 workers.

### High-Level Design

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

### Deep Dive: Exactly-Once Task Execution

The hardest problem: a worker crashes AFTER completing the task but BEFORE
reporting success. The scheduler retries the task → double execution.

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

### Deep Dive: Dependency Resolution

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

### Deep Dive: Leader Election for Scheduler

Only ONE scheduler should run at a time (to avoid duplicate DAG runs).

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

---

## Section 5 — Design 4: Financial Data Warehouse

### Problem Statement
Design a data warehouse that stores 10 years of daily price/volume/fundamental data
for 50,000 instruments across 100 countries. It must support point-in-time correct
queries (critical for backtesting — no look-ahead bias) and serve 100 concurrent
research analysts.

**Scale:** 500GB structured data, 100 analysts, point-in-time correctness required.

### The Core Problem: Point-in-Time Correctness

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

### Schema Design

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

### Revising a Fact (e.g. a 2:1 split adjustment)

Closing the old version and inserting the new one must happen in **one transaction** and share **one boundary timestamp**. Otherwise readers can see zero or two "current" rows.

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

### Point-in-Time Query Pattern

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

### Partitioning Strategy

The schema above is already range-partitioned by `valid_date`:

```sql
EXPLAIN SELECT * FROM prices
WHERE valid_date BETWEEN '2024-01-01' AND '2024-12-31';
-- Partition pruning: only prices_2024 is scanned
```

The benefit is that work scales with the partitions touched, not with total history. Old partitions can also be detached or archived cheaply. A partition key that queries don't filter on gives no pruning.

---

## Section 6 — Design 5: Backtesting Engine

### Problem Statement
Design a system where researchers can submit a trading strategy (Python function +
parameters), run it against 10 years of historical data for 5,000 instruments,
and get results (Sharpe ratio, max drawdown, returns) within 5 minutes.

### High-Level Design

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

### Deep Dive: Avoiding Look-Ahead Bias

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

### Deep Dive: Parallelism Strategy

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

---

## Section 7 — Key Patterns Reference Card

### The 6 Data Engineering Patterns Every Interviewer Expects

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

### CAP Theorem Applied to Data Systems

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

---

## 🏋️ Practice Problems

### Problem 1 — Design a Financial Data Ingestion System
*WorldQuant JD: "ingest data from multiple market data vendors, normalize it, store for research"*

You have 15 market data vendors, each with different formats (CSV, JSON, FIX protocol,
proprietary binary). Vendors push data at different times. Some are real-time (tick),
some are end-of-day batches. Design the ingestion and normalization system.

**Draw:** component diagram + data flow
**Discuss:** schema evolution, idempotency, failure isolation, monitoring

### Problem 2 — Design a Real-Time Signal Computation Pipeline
*WorldQuant JD: "event-driven architecture, streaming data"*

Researchers define alpha signals as Python functions of recent price/volume data.
The system must compute these signals in real time as new ticks arrive and
publish results to downstream position management systems.

**Draw:** component diagram
**Discuss:** exactly-once vs at-least-once, backpressure, fan-out

### Problem 3 — Scale Your ETL Pipeline 10x
*Classic follow-up question*

Your pipeline currently processes 50GB/day in 30 minutes.
The business just acquired a new data source: 500GB/day, same 30-minute SLA.
How do you scale it?

**Talk through:** partitioning strategy, horizontal vs vertical scaling,
Spark vs single-machine, storage tier optimization

---

## ✅ Interview Q&A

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

---

## 🐙 GitHub Practice Repos

| Repo | ⭐ | What to do |
|------|----|-----------|
| [andkret/Cookbook](https://github.com/andkret/Cookbook) | 15.6k | The "Platform & Tools" and "Stream Processing" sections map directly to the system design narratives in this pillar — read before interviews |
| [datastacktv/data-engineer-roadmap](https://github.com/datastacktv/data-engineer-roadmap) | 12.8k | Use the visual roadmap as a self-check: can you answer questions on every node? Gaps here = interview weak points |
| [kislerdm/data-engineering-interviews](https://github.com/kislerdm/data-engineering-interviews) | 67 | Interview Q&A collection for DE roles — quick drill on common system design questions |
| [datadriven-io/data-engineering-interview-handbook](https://github.com/datadriven-io/data-engineering-interview-handbook) | 24 | Airflow, SQL, Kafka, Spark interview questions — use alongside the self-check questions in this pillar |
| [josephmachado/socialetl](https://github.com/josephmachado/socialetl) | 54 | Pipeline design patterns: fan-out, retry, idempotency in real code — bridges theory (this pillar) to implementation |

---

## 🔗 Key Links

- https://dataintensive.net/ — DDIA (the bible)
- https://bytebytego.com/ — system design patterns
- https://kafka.apache.org/documentation/ — Kafka docs
- https://airflow.apache.org/docs/ — Airflow docs
- https://docs.delta.io/ — Delta Lake (ACID on data lakes)
- https://www.startdataengineering.com/ — practical data engineering patterns

---

## ⚠️ Common Challenges & Approaches

| Challenge | Approach |
|-----------|----------|
| **Look-ahead bias in backtesting** | Use bi-temporal table (`valid_time` + `system_time`); query with `WHERE system_start <= :as_of AND system_end > :as_of` (current rows have `system_end = 'infinity'`) to simulate what was known at that time |
| **Schema change from upstream source breaks the whole pipeline** | Accept raw in Bronze (schema-on-read); enforce and quarantine in Silver; never block Bronze ingestion on schema validation |
| **Pipeline re-run after failure creates duplicate rows** | All writes must be idempotent: upsert (`ON CONFLICT DO UPDATE`), partition-replace (`replaceWhere`), or content-hash dedup key |
| **Scheduler runs duplicate DAG instances after failover** | Use PostgreSQL advisory lock (or Redis `SETNX`) for leader election; only one scheduler process holds the lock at a time |
| **Task completes but scheduler doesn't know (worker crashes post-execution)** | Use Outbox pattern: write result + "mark complete" in one DB transaction; separate process reads outbox and updates task state |
| **Backpressure: fast producer overwhelms slow consumer** | Kafka consumer lag is natural backpressure; use `maxOffsetsPerTrigger` in Spark Streaming; use bounded `asyncio.Queue(maxsize=N)` in Python consumers |
| **Fan-out to 50 consumers all querying one API endpoint** | Write computed results to Kafka output topics; each downstream service is its own consumer group — no polling overhead on the serving layer |
| **Circular dependency in DAG definition** | Topological sort will raise `ValueError`; restructure pipeline into strict layers (ingest → transform → serve) with no back-edges |
| **Financial data warehouse serving wrong point-in-time values** | Bi-temporal model mandatory; test with known corporate-action events (splits, restatements) to verify no look-ahead leakage |
| **Worker pool exhausted; new jobs queue indefinitely** | Add Airflow pool limits and auto-scaling; use Kubernetes-based workers that scale to zero and spin up on demand |
| **Real-time tick pipeline produces out-of-order bars** | Set watermark equal to maximum expected network jitter + exchange delay; accept and merge late arrivals within the watermark window |
| **Data lineage gap — can't trace where a column came from** | Use the Airflow OpenLineage provider (`apache-airflow-providers-openlineage`); run dbt through `dbt-ol` (`openlineage-dbt`) for model-level lineage; emit all events to Marquez or DataHub |
