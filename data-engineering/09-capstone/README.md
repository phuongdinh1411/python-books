# Capstone — End-to-End Data Platform (Portfolio Lab)

> **Duration:** 2 weeks | The project you show when interviewing for data engineering roles.
>
> **Status:** a blueprint, not a verified one-command deployment. The configuration fixes below address
> known integration traps (Kafka listeners, Airflow connections, a shared lake, CDC deletes,
> Delta-aware reads), but the full stack has not been run end-to-end here. Treat each step as a lab:
> make it run, then write the acceptance test that proves it.

## In 60 seconds

- **One writer per Bronze table.** CDC writes `bronze/orders_cdc/`; the optional batch DAG writes
  `bronze/orders_batch/`. Mixing two writers with different schemas in one folder is a classic bug.
- **CDC carries deletes; batch extraction cannot see hard deletes.** That is the main reason to prefer CDC.
- **Order CDC events by WAL position (`lsn`), not `updated_at`.** Clocks and triggers lie; the log order doesn't.
- **Silver is a Delta table — read it with a Delta reader** (`delta_scan`, `DeltaTable`), never `*.parquet`
  globs, which also pick up superseded and deleted files.
- **Every hop is idempotent:** offsets committed after the write, Silver `MERGE` guarded by LSN,
  warehouse load is a full refresh or a keyed upsert.

## 🎯 What We Build

| Concern | What We Build |
|---------|--------------|
| **Ingestion** | Debezium CDC (real-time) + Airflow DAGs (batch) |
| **Streaming** | Kafka producers/consumers with at-least-once + idempotent upsert |
| **Batch** | PySpark jobs with broadcast joins, proper partitioning, Delta Lake merge |
| **Transformation** | dbt with incremental models, schema tests, freshness checks |
| **Data Quality** | Great Expectations checkpoints in every pipeline stage |
| **Storage** | Bronze = append-only Parquet files; Silver = Delta Lake table; Gold = PostgreSQL warehouse (dbt) |
| **Orchestration** | Airflow 2.9 with TaskFlow API, SLAs, alerting, retries (Airflow 3 removes SLAs and changes catchup, data-interval and backfill defaults; see pillar 5) |
| **Observability** | Structured logs, Airflow task durations, consumer lag monitoring |
| **Reliability** | Idempotent loads (upsert), Alembic for source DB, schema evolution |
| **Developer UX** | Docker Compose, Makefile, seed data, README |

---

## 🏗️ Full Stack Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        DATA SOURCES                                      │
│    PostgreSQL (OLTP) ─── Debezium ───► Kafka (CDC topics)               │
│    REST API (products)                                                   │
│    CSV files (reference data)                                            │
└────────────────────────────────────────────────────────────────────────-┘
                │ CDC (real-time)                │ Batch (nightly)
                ▼                                ▼
        ┌──────────────┐               ┌──────────────────┐
        │  Kafka CDC   │               │  Airflow DAGs    │
        │  Consumer    │               │  (Python)        │
        └──────┬───────┘               └────────┬─────────┘
               │                                │
               └──────────────┬─────────────────┘
                              │
              ┌───────────────▼────────────────┐
              │        BRONZE LAYER             │
              │  Parquet files (raw, append)    │
              │  /data/lake/bronze/             │
              └───────────────┬────────────────┘
                              │  PySpark job
              ┌───────────────▼────────────────┐
              │        SILVER LAYER             │
              │  Delta Lake (clean, deduped,    │
              │  typed, schema-enforced)        │
              │  /data/lake/silver/             │
              └───────────────┬────────────────┘
                              │  dbt models
              ┌───────────────▼────────────────┐
              │  load_silver_to_dw (DuckDB)     │
              │         GOLD LAYER             │
              │  dbt (star schema, aggregates)  │
              │  PostgreSQL Data Warehouse      │
              └───────────────┬────────────────┘
                              │
              ┌───────────────▼────────────────┐
              │        SERVING LAYER           │
              │  DuckDB ad-hoc queries         │
              │  SQL views for BI tools        │
              └────────────────────────────────┘
```

---

## 📂 Full Project Structure

```
data-platform/
├── .github/
│   └── workflows/
│       └── ci.yml                      # lint → test → validate dbt
├── infrastructure/
│   ├── postgres/
│   │   └── init.sql                    # source schema + seed data
│   └── kafka/
│       └── connectors/
│           └── debezium-postgres.json  # Debezium connector config
├── airflow/
│   ├── dags/
│   │   ├── bronze_ingestion.py         # API + CSV → Bronze Delta Lake
│   │   ├── silver_processing.py        # Bronze → Silver (PySpark)
│   │   ├── gold_dbt_run.py             # Silver → Gold (dbt)
│   │   └── data_quality_check.py       # Great Expectations checkpoint DAG
│   └── plugins/
│       └── operators/
│           └── spark_local_operator.py # Run PySpark locally from Airflow
├── spark_jobs/
│   ├── bronze_to_silver_orders.py      # Full PySpark job
│   ├── bronze_to_silver_customers.py
│   └── common/
│       ├── delta_utils.py              # Delta merge helpers
│       ├── schema_registry.py          # Canonical schemas
│       └── quality.py                  # Reusable quality checks
├── streaming/
│   ├── cdc_consumer.py                 # Kafka → Bronze Delta Lake
│   └── metrics_consumer.py            # Real-time event metrics
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── models/
│   │   ├── staging/
│   │   │   ├── _sources.yml
│   │   │   ├── stg_orders.sql
│   │   │   ├── stg_customers.sql
│   │   │   └── stg_products.sql
│   │   ├── intermediate/
│   │   │   └── int_orders_enriched.sql
│   │   └── marts/
│   │       ├── finance/
│   │       │   ├── fct_orders.sql
│   │       │   └── schema.yml
│   │       └── marketing/
│   │           ├── dim_customers.sql
│   │           ├── agg_revenue_daily.sql
│   │           └── schema.yml
│   ├── macros/
│   │   └── surrogate_key.sql
│   └── tests/
│       └── assert_no_negative_revenue.sql
├── quality/
│   └── expectations/
│       ├── orders_suite.json
│       └── customers_suite.json
├── analytics/
│   └── query_engine.py                 # DuckDB serving layer
├── tests/
│   ├── unit/
│   │   ├── test_transformations.py
│   │   └── test_quality_checks.py
│   └── integration/
│       └── test_pipeline_e2e.py
├── docker-compose.yml
├── Makefile
├── pyproject.toml
└── README.md
```

---

## Step 1 — Infrastructure (Docker Compose)

### `docker-compose.yml`

```yaml
version: "3.9"

services:
  # ── Source OLTP Database ───────────────────────────────────────────
  postgres-source:
    image: postgres:16-alpine
    container_name: dp_postgres_source
    environment:
      POSTGRES_DB: ecommerce
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports: ["5432:5432"]
    volumes:
      - ./infrastructure/postgres/init.sql:/docker-entrypoint-initdb.d/init.sql
      - postgres_source_data:/var/lib/postgresql/data
    command: >
      postgres
        -c wal_level=logical
        -c max_replication_slots=5
        -c max_wal_senders=5
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 3s
      retries: 10

  # ── Data Warehouse ─────────────────────────────────────────────────
  postgres-dw:
    image: postgres:16-alpine
    container_name: dp_postgres_dw
    environment:
      POSTGRES_DB: data_warehouse
      POSTGRES_USER: dw_user
      POSTGRES_PASSWORD: dw_password
    ports: ["5433:5432"]
    volumes:
      - postgres_dw_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U dw_user"]
      interval: 5s

  # ── Zookeeper ──────────────────────────────────────────────────────
  zookeeper:
    image: confluentinc/cp-zookeeper:7.6.0
    container_name: dp_zookeeper
    environment:
      ZOOKEEPER_CLIENT_PORT: 2181
      ZOOKEEPER_TICK_TIME: 2000

  # ── Kafka Broker ───────────────────────────────────────────────────
  kafka:
    image: confluentinc/cp-kafka:7.6.0
    container_name: dp_kafka
    depends_on: [zookeeper]
    ports: ["9092:9092"]
    environment:
      KAFKA_BROKER_ID: 1
      KAFKA_ZOOKEEPER_CONNECT: zookeeper:2181
      # Two listeners: containers connect to kafka:29092, the host to localhost:9092.
      # With only PLAINTEXT://localhost:9092, Kafka Connect would be told to dial
      # "localhost" — i.e. itself — and fail.
      KAFKA_LISTENERS: INTERNAL://0.0.0.0:29092,EXTERNAL://0.0.0.0:9092
      KAFKA_ADVERTISED_LISTENERS: INTERNAL://kafka:29092,EXTERNAL://localhost:9092
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: INTERNAL:PLAINTEXT,EXTERNAL:PLAINTEXT
      KAFKA_INTER_BROKER_LISTENER_NAME: INTERNAL
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_AUTO_CREATE_TOPICS_ENABLE: "true"
      KAFKA_LOG_RETENTION_HOURS: 168
    healthcheck:
      test: kafka-topics --bootstrap-server kafka:29092 --list
      interval: 10s
      timeout: 5s
      retries: 10

  # ── Kafka Connect (Debezium) ────────────────────────────────────────
  kafka-connect:
    image: debezium/connect:2.6
    container_name: dp_kafka_connect
    depends_on:
      kafka:          { condition: service_healthy }
      postgres-source: { condition: service_healthy }
    ports: ["8083:8083"]
    environment:
      BOOTSTRAP_SERVERS: kafka:29092
      GROUP_ID: 1
      CONFIG_STORAGE_TOPIC: __connect_configs
      OFFSET_STORAGE_TOPIC: __connect_offsets
      STATUS_STORAGE_TOPIC: __connect_statuses

  # ── Airflow ────────────────────────────────────────────────────────
  airflow:
    build: ./airflow                 # custom image: Java + Spark + Delta + dbt (below)
    container_name: dp_airflow
    depends_on:
      postgres-dw: { condition: service_healthy }
    environment:
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://dw_user:dw_password@postgres-dw:5432/data_warehouse
      # Must be a real key: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
      AIRFLOW__CORE__FERNET_KEY: ${AIRFLOW_FERNET_KEY:?set AIRFLOW_FERNET_KEY in .env}
      AIRFLOW__CORE__LOAD_EXAMPLES: "false"
      # Airflow creates a connection from any AIRFLOW_CONN_<CONN_ID> env var.
      # This is what PostgresHook(postgres_conn_id="source_postgres") looks up.
      AIRFLOW_CONN_SOURCE_POSTGRES: postgresql://postgres:password@postgres-source:5432/ecommerce
      AIRFLOW_CONN_DW_POSTGRES: postgresql://dw_user:dw_password@postgres-dw:5432/data_warehouse
      AIRFLOW_VAR_LAKE_PATH: /data/lake
    volumes:
      - ./airflow/dags:/opt/airflow/dags
      - ./spark_jobs:/opt/spark_jobs
      - ./dbt:/opt/dbt
      - ./data/lake:/data/lake       # bind mount: the SAME directory the host CDC consumer writes
    ports: ["8080:8080"]
    command: >
      bash -c "airflow db migrate &&
               (airflow users create -u admin -p admin -f Admin -l User -r Admin
                  -e admin@example.com || true) &&
               (airflow scheduler &) && exec airflow webserver"

volumes:
  postgres_source_data:
  postgres_dw_data:
```

The stock Airflow image has no Java, Spark, or dbt, so `spark-submit` and `dbt` would fail inside it:

```dockerfile
# airflow/Dockerfile
FROM apache/airflow:2.9.1-python3.12
USER root
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/*
USER airflow
RUN pip install --no-cache-dir "pyspark==3.5.*" "delta-spark==3.2.*" "dbt-postgres==1.8.*" \
    "duckdb>=1.0" "apache-airflow-providers-postgres"
```

`infrastructure/kafka/connectors/debezium-postgres.json`:

```json
{
  "name": "ecommerce-cdc",
  "config": {
    "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
    "database.hostname": "postgres-source",
    "database.port": "5432",
    "database.user": "postgres",
    "database.password": "password",
    "database.dbname": "ecommerce",
    "topic.prefix": "ecommerce",
    "plugin.name": "pgoutput",
    "publication.name": "ecommerce_pub",
    "table.include.list": "public.orders,public.customers,public.products",
    "snapshot.mode": "initial",
    "tombstones.on.delete": "true"
  }
}
```

`snapshot.mode=initial` emits every existing row as an `op="r"` event before streaming changes. For CDC-sourced tables this makes a separate initial batch load unnecessary.

---

## Step 2 — Source DB Schema & Seed Data

### `infrastructure/postgres/init.sql`

```sql
-- Enable logical replication
CREATE PUBLICATION ecommerce_pub FOR ALL TABLES;

-- ── Tables ────────────────────────────────────────────────────────────────
CREATE TABLE customers (
    id          SERIAL PRIMARY KEY,
    email       VARCHAR(255) UNIQUE NOT NULL,
    full_name   VARCHAR(255),
    country     VARCHAR(100) NOT NULL DEFAULT 'US',
    segment     VARCHAR(50)  NOT NULL DEFAULT 'regular'
                             CHECK (segment IN ('regular', 'premium', 'vip')),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE products (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(255) NOT NULL,
    category    VARCHAR(100) NOT NULL,
    price       NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    cost        NUMERIC(10,2) NOT NULL CHECK (cost >= 0),
    stock       INTEGER NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE orders (
    id          SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    status      VARCHAR(50) NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending','completed','cancelled','refunded')),
    total       NUMERIC(10,2) NOT NULL CHECK (total >= 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE order_items (
    id          SERIAL PRIMARY KEY,
    order_id    INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id  INTEGER NOT NULL REFERENCES products(id),
    quantity    INTEGER NOT NULL CHECK (quantity > 0),
    unit_price  NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0)
);

-- ── Indexes ───────────────────────────────────────────────────────────────
CREATE INDEX idx_orders_customer ON orders (customer_id);
CREATE INDEX idx_orders_status   ON orders (status);
CREATE INDEX idx_orders_created  ON orders (created_at DESC);
CREATE INDEX idx_items_order     ON order_items (order_id);

-- ── auto-update updated_at ────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_customers_updated BEFORE UPDATE ON customers
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_orders_updated BEFORE UPDATE ON orders
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ── Seed data (100 k orders, realistic distribution) ─────────────────────
INSERT INTO customers (email, full_name, country, segment)
SELECT
    'user' || gs || '@example.com',
    'User ' || gs,
    (ARRAY['US','US','US','UK','DE','FR','JP','SG','CA','AU'])[1 + (gs % 10)],
    (ARRAY['regular','regular','regular','premium','premium','vip'])[1 + (gs % 6)]
FROM generate_series(1, 10000) AS gs;

INSERT INTO products (name, category, price, cost, stock)
SELECT
    'Product ' || gs,
    (ARRAY['Electronics','Clothing','Food','Books','Toys','Sport'])[1 + (gs % 6)],
    ROUND(((gs % 490) + 10 + random() * 10)::numeric, 2),
    ROUND(((gs % 490) + 10) * 0.6, 2),
    (gs % 1000) + 50
FROM generate_series(1, 500) AS gs;

INSERT INTO orders (customer_id, status, total, created_at)
SELECT
    (gs % 10000) + 1,
    (ARRAY['pending','completed','completed','completed','cancelled'])[1 + (gs % 5)],
    ROUND(((gs % 950) + 50 + random() * 50)::numeric, 2),
    NOW() - ((gs % 730) || ' days')::INTERVAL
FROM generate_series(1, 100000) AS gs;

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT
    o.id,
    (gs % 500) + 1,
    (gs % 5) + 1,
    p.price
FROM orders o
CROSS JOIN generate_series(1, 2) AS gs
JOIN products p ON p.id = (gs % 500) + 1
LIMIT 200000;
```

---

## Step 3 — Kafka CDC Consumer

### `streaming/cdc_consumer.py`

```python
#!/usr/bin/env python3
"""
Consumes Debezium CDC events from Kafka and appends them to Bronze as Parquet files.
Offsets are committed only after the files are written → at-least-once; Silver dedups.
Runs as a long-lived process alongside Airflow.
"""
from __future__ import annotations

import json
import logging
import os
import signal
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import pandas as pd
from confluent_kafka import Consumer, KafkaError, KafkaException, Message

logger = logging.getLogger(__name__)

KAFKA_CONFIG = {
    "bootstrap.servers": os.getenv("KAFKA_BROKERS", "localhost:9092"),
    "group.id": "cdc-bronze-writer-v1",
    "auto.offset.reset": "earliest",
    "enable.auto.commit": False,
    "max.poll.interval.ms": 300_000,
    "session.timeout.ms": 30_000,
}

CDC_TOPICS = [
    "ecommerce.public.orders",
    "ecommerce.public.customers",
    "ecommerce.public.products",
]

LAKE_PATH = Path(os.getenv("LAKE_PATH", "/data/lake"))
BATCH_SIZE = 500


def _table_from_topic(topic: str) -> str:
    """'ecommerce.public.orders' → 'orders'"""
    return topic.split(".")[-1]


def _extract_records(messages: list[Message]) -> Iterator[tuple[str, dict]]:
    """Yield (table_name, flat_record) for each CDC message."""
    for msg in messages:
        raw = msg.value()
        if raw is None:
            continue  # tombstone (compaction marker that follows a delete event)
        try:
            envelope = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as e:
            logger.error("bad_json offset=%s: %s", msg.offset(), e)
            continue

        payload = envelope.get("payload", {})
        op = payload.get("op")  # c=insert, u=update, d=delete, r=snapshot
        # Deletes carry the old row in `before` (only the primary key unless the
        # table has REPLICA IDENTITY FULL). Dropping them would make deleted rows
        # live forever in Silver.
        row = payload.get("before") if op == "d" else payload.get("after")
        if op not in ("c", "u", "r", "d") or not row:
            continue
        yield _table_from_topic(msg.topic()), {
            **row,
            "_op": op,
            "_source_lsn": payload.get("source", {}).get("lsn"),   # total order of changes
            "_source_ts_ms": payload.get("source", {}).get("ts_ms"),  # source commit time; envelope ts_ms is connector time
            "_kafka_offset": msg.offset(),
            "_kafka_partition": msg.partition(),
            "_ingested_at": datetime.now(timezone.utc).isoformat(),
        }


def _write_bronze_batch(table: str, records: list[dict]) -> None:
    """Write a batch to Bronze as Parquet, partitioned by date."""
    if not records:
        return

    df = pd.DataFrame(records)
    now = datetime.now(timezone.utc)
    out_dir = LAKE_PATH / "bronze" / f"{table}_cdc" / now.strftime("%Y/%m/%d")
    out_dir.mkdir(parents=True, exist_ok=True)

    ts = now.strftime("%H%M%S%f")
    path = out_dir / f"cdc-{ts}.parquet"
    df.to_parquet(path, index=False, compression="snappy")
    logger.info("bronze_written table=%s rows=%d path=%s", table, len(df), path)


class CDCConsumer:
    def __init__(self) -> None:
        self._consumer = Consumer(KAFKA_CONFIG)
        self._consumer.subscribe(
            CDC_TOPICS,
            on_assign=lambda c, p: logger.info("assigned partitions=%s", [x.partition for x in p]),
            # No commit on revoke: close() also fires it, and a bare commit() would mark
            # a batch whose Bronze write failed as consumed. run() commits after each write.
            on_revoke=lambda c, p: logger.info("revoked partitions=%s", [x.partition for x in p]),
        )
        self._running = True
        signal.signal(signal.SIGTERM, self._stop)
        signal.signal(signal.SIGINT, self._stop)

    def _stop(self, *_: object) -> None:
        logger.info("shutdown_signal_received")
        self._running = False

    def run(self) -> None:
        logger.info("cdc_consumer_started topics=%s", CDC_TOPICS)
        buffer: dict[str, list[dict]] = {}

        try:
            while self._running:
                messages = self._consumer.consume(num_messages=BATCH_SIZE, timeout=2.0)
                if not messages:
                    continue

                errors = [m for m in messages if m.error()]
                for m in errors:
                    if m.error().code() != KafkaError._PARTITION_EOF:
                        raise KafkaException(m.error())

                for table, record in _extract_records(
                    [m for m in messages if not m.error()]
                ):
                    buffer.setdefault(table, []).append(record)

                for table, records in buffer.items():
                    _write_bronze_batch(table, records)
                buffer.clear()

                self._consumer.commit(asynchronous=False)
                logger.debug("batch_committed size=%d", len(messages))

        finally:
            self._consumer.close()
            logger.info("cdc_consumer_stopped")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    CDCConsumer().run()
```

---

## Step 4 — PySpark Bronze → Silver Job

### `spark_jobs/bronze_to_silver_orders.py`

```python
#!/usr/bin/env python3
"""
Bronze → Silver: orders table.
Reads one day of Bronze Parquet, keeps the latest event per order (including
deletes), validates, and MERGEs into the Silver Delta table.

Usage:
    spark-submit bronze_to_silver_orders.py --date 2024-01-15 --source cdc
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime

from delta import configure_spark_with_delta_pip
from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F
from pyspark.sql.types import (
    BooleanType,
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

logger = logging.getLogger(__name__)

# ── Canonical Silver schema ────────────────────────────────────────────────
SILVER_SCHEMA = StructType([
    StructField("id",           IntegerType(),   nullable=False),
    StructField("customer_id",  IntegerType(),   nullable=False),
    StructField("status",       StringType(),    nullable=False),
    StructField("total",        DoubleType(),    nullable=False),
    StructField("created_at",   TimestampType(), nullable=False),
    StructField("updated_at",   TimestampType(), nullable=False),
    StructField("is_deleted",   BooleanType(),   nullable=False),
    StructField("_source_lsn",  LongType(),      nullable=True),   # NULL for batch rows
    StructField("_event_ts",    TimestampType(), nullable=False),  # commit time (CDC) or updated_at; never orders CDC
    StructField("_silver_at",   TimestampType(), nullable=False),
])

VALID_STATUSES = {"pending", "completed", "cancelled", "refunded"}


def create_spark() -> SparkSession:
    builder = (
        SparkSession.builder
        .appName("BronzeToSilver-Orders")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.shuffle.partitions", "8")  # small data locally; tune for cluster
    )
    return configure_spark_with_delta_pip(builder).getOrCreate()


def read_bronze(spark: SparkSession, lake_path: str, date: str, source: str) -> DataFrame:
    """Read one day of Bronze files from ONE source (cdc or batch)."""
    year, month, day = date.split("-")
    path = f"{lake_path}/bronze/orders_{source}/{year}/{month}/{day}/"
    logger.info("reading_bronze path=%s", path)
    df = spark.read.parquet(path)
    if source == "batch":                      # batch rows look like snapshot events
        df = (df.withColumn("_op", F.lit("r"))
                .withColumn("_source_lsn", F.lit(None).cast("long"))
                .withColumn("_source_ts_ms", F.lit(None).cast("long")))
    return df


def latest_per_order(df: DataFrame) -> DataFrame:
    """One row per id: the newest event wins, whether it is an upsert or a delete."""
    df = df.withColumn(
        "_event_ts",
        F.coalesce(F.timestamp_millis(F.col("_source_ts_ms")),
                   F.col("updated_at").cast(TimestampType())),
    )
    w = Window.partitionBy("id").orderBy(
        F.col("_source_lsn").desc_nulls_last(), F.col("_event_ts").desc()
    )
    return df.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").drop("_rn")


def clean_and_validate(df: DataFrame, quarantine_path: str) -> DataFrame:
    """Return Silver-shaped rows: validated upserts + delete markers."""
    df = latest_per_order(df.withColumn("id", F.col("id").cast(IntegerType())))

    deletes = (
        df.filter(F.col("_op") == "d")
        .select(
            "id",
            F.lit(None).cast(IntegerType()).alias("customer_id"),
            F.lit(None).cast(StringType()).alias("status"),
            F.lit(None).cast(DoubleType()).alias("total"),
            F.lit(None).cast(TimestampType()).alias("created_at"),
            F.lit(None).cast(TimestampType()).alias("updated_at"),
            F.lit(True).alias("is_deleted"),
            "_source_lsn",
            "_event_ts",
        )
    )

    upserts = (
        df.filter(F.col("_op") != "d")
        .withColumn("customer_id", F.col("customer_id").cast(IntegerType()))
        .withColumn("total",       F.col("total").cast(DoubleType()))
        .withColumn("created_at",  F.col("created_at").cast(TimestampType()))
        .withColumn("updated_at",  F.col("updated_at").cast(TimestampType()))
        .withColumn("status",      F.lower(F.trim(F.col("status"))))
    )
    is_valid = (
        F.col("id").isNotNull() & F.col("customer_id").isNotNull()
        & (F.col("total") >= 0) & F.col("status").isin(*VALID_STATUSES)
    )
    bad = upserts.filter(~is_valid)
    if bad.limit(1).count():
        bad.write.mode("append").parquet(quarantine_path)   # never silently drop
        logger.warning("quarantined_rows path=%s", quarantine_path)
    upserts = upserts.filter(is_valid).withColumn("is_deleted", F.lit(False))

    cols = [f.name for f in SILVER_SCHEMA.fields if f.name != "_silver_at"]
    return (upserts.select(cols).unionByName(deletes.select(cols))
            .withColumn("_silver_at", F.current_timestamp()))


def merge_to_silver(spark: SparkSession, silver_df: DataFrame, silver_path: str,
                    source: str = "cdc") -> None:
    """Idempotent MERGE: re-running a day (or an older day) never regresses a row."""
    if not DeltaTable.isDeltaTable(spark, silver_path):
        logger.info("creating_new_silver_table path=%s", silver_path)
        silver_df.filter(~F.col("is_deleted")).write.format("delta").save(silver_path)
        return

    # Batch rows have no LSN, so the batch path can only compare updated_at.
    newer = ("(t._source_lsn IS NULL OR s._source_lsn > t._source_lsn)" if source == "cdc"
             else "(s.updated_at >= t.updated_at)")
    (
        DeltaTable.forPath(spark, silver_path).alias("t")
        .merge(silver_df.alias("s"), "t.id = s.id")
        .whenMatchedUpdate(
            condition=f"s.is_deleted AND {newer}",
            set={"is_deleted": "true", "_source_lsn": "s._source_lsn",
                 "_event_ts": "s._event_ts", "_silver_at": "s._silver_at"})
        .whenMatchedUpdate(
            condition=f"NOT s.is_deleted AND {newer}",
            set={c: f"s.{c}" for c in ["customer_id", "status", "total", "created_at",
                                       "updated_at", "is_deleted", "_source_lsn",
                                       "_event_ts", "_silver_at"]})
        .whenNotMatchedInsert(
            condition="NOT s.is_deleted",
            values={f.name: f"s.{f.name}" for f in SILVER_SCHEMA.fields})
        .execute()
    )
    logger.info("silver_merge_complete")


def run(lake_path: str, date: str, source: str) -> None:
    spark = create_spark()
    spark.sparkContext.setLogLevel("WARN")

    try:
        bronze_df = read_bronze(spark, lake_path, date, source)
        silver_df = clean_and_validate(bronze_df, f"{lake_path}/quarantine/orders/{date}")
        merge_to_silver(spark, silver_df, f"{lake_path}/silver/orders", source)
    finally:
        spark.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--lake-path", default="/data/lake")
    parser.add_argument("--source", choices=["cdc", "batch"], default="cdc")
    args = parser.parse_args()
    run(lake_path=args.lake_path, date=args.date, source=args.source)
```

---

## Step 5 — Airflow DAGs

### `airflow/dags/bronze_ingestion.py` (alternative to CDC)

Use this batch path only for tables you do not capture with CDC, or to compare the two approaches.
Its blind spot is the main interview point: an `updated_at` window **cannot see hard deletes**, and it
misses rows whose `updated_at` is not maintained by a trigger.

```python
"""
Daily Bronze ingestion (batch): pulls rows changed in the data interval from the
source PostgreSQL and writes them to bronze/orders_batch/ as Parquet.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from airflow.decorators import dag, task
from airflow.models import Variable
from airflow.operators.python import get_current_context
from airflow.providers.postgres.hooks.postgres import PostgresHook

LAKE_PATH = Path(Variable.get("lake_path", "/data/lake"))
logger = logging.getLogger(__name__)

DEFAULT_ARGS = {
    "owner": "data-engineering",
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(hours=1),
    "on_failure_callback": lambda ctx: logger.error(
        "DAG FAILED task=%s", ctx["task_instance"].task_id
    ),
}


@dag(
    dag_id="bronze_ingestion_daily",
    schedule="0 1 * * *",
    start_date=datetime(2024, 1, 1),
    catchup=True,            # allow backfill
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["bronze", "daily", "ingestion"],
    doc_md=__doc__,
)
def bronze_ingestion() -> None:

    @task(task_id="extract_orders")
    def extract_orders(**context: dict) -> str:
        start = context["data_interval_start"].isoformat()
        end   = context["data_interval_end"].isoformat()
        date_str = context["data_interval_start"].strftime("%Y/%m/%d")

        hook = PostgresHook(postgres_conn_id="source_postgres")
        # Same columns as the CDC rows; customer attributes are joined in dbt.
        df = hook.get_pandas_df(
            """
            SELECT id, customer_id, status, total, created_at, updated_at
            FROM   orders
            WHERE  updated_at >= %(start)s
              AND  updated_at <  %(end)s
            """,
            parameters={"start": start, "end": end},
        )

        logger.info("extracted rows=%d window=[%s, %s)", len(df), start, end)

        if df.empty:
            return ""

        out_dir = LAKE_PATH / "bronze" / "orders_batch" / date_str
        out_dir.mkdir(parents=True, exist_ok=True)
        path = str(out_dir / "batch.parquet")   # fixed name → a retry overwrites, not duplicates
        pq.write_table(pa.Table.from_pandas(df), path, compression="snappy")
        return path

    @task(task_id="validate_bronze")
    def validate_bronze(parquet_path: str) -> dict:
        if not parquet_path:
            return {"rows": 0, "issues": []}

        df = pd.read_parquet(parquet_path)
        issues: list[str] = []

        null_ids = int(df["id"].isna().sum())
        if null_ids:
            issues.append(f"{null_ids} rows with null id")

        neg_totals = int((df["total"] < 0).sum())
        if neg_totals:
            issues.append(f"{neg_totals} rows with negative total")

        invalid_status = df[~df["status"].isin(["pending","completed","cancelled","refunded"])]
        if not invalid_status.empty:
            issues.append(f"{len(invalid_status)} rows with unknown status")

        if issues:
            raise ValueError(f"Bronze validation failed: {'; '.join(issues)}")

        logger.info("bronze_valid rows=%d", len(df))
        return {"rows": len(df), "issues": []}

    path = extract_orders()
    validate_bronze(path)


bronze_ingestion_dag = bronze_ingestion()
```

### `airflow/dags/silver_processing.py`

```python
"""
Daily Silver processing: runs the PySpark job that dedups Bronze CDC events
and MERGEs them into the Silver Delta table.
"""
from __future__ import annotations

import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from airflow.decorators import dag, task
from airflow.models import Variable

LAKE_PATH = Variable.get("lake_path", "/data/lake")
SPARK_JOBS_PATH = Variable.get("spark_jobs_path", "/opt/spark_jobs")

DEFAULT_ARGS = {
    "owner": "data-engineering",
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
}


@dag(
    dag_id="silver_processing_daily",
    schedule="0 2 * * *",          # 1 hour after bronze ingestion
    start_date=datetime(2024, 1, 1),
    catchup=True,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["silver", "daily", "spark"],
)
def silver_processing() -> None:

    @task(task_id="run_orders_silver")
    def run_orders_silver(**context: dict) -> None:
        date = context["data_interval_start"].strftime("%Y-%m-%d")
        result = subprocess.run(
            [
                "spark-submit",   # Delta jars come from configure_spark_with_delta_pip
                f"{SPARK_JOBS_PATH}/bronze_to_silver_orders.py",
                "--date", date,
                "--source", "cdc",
                "--lake-path", LAKE_PATH,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(f"Spark job failed:\n{result.stderr}")

    @task(task_id="verify_silver")
    def verify_silver() -> None:
        """Silver must be non-empty and have exactly one row per order id."""
        import duckdb
        con = duckdb.connect()
        con.execute("INSTALL delta; LOAD delta;")
        # delta_scan reads the Delta log; a *.parquet glob would also count
        # files that MERGE has already superseded.
        total, distinct_ids = con.execute(f"""
            SELECT COUNT(*), COUNT(DISTINCT id)
            FROM delta_scan('{LAKE_PATH}/silver/orders')
        """).fetchone()
        if total == 0 or total != distinct_ids:
            raise ValueError(f"Silver check failed: rows={total} distinct_ids={distinct_ids}")

    run_orders_silver() >> verify_silver()


silver_processing_dag = silver_processing()
```

### `airflow/dags/gold_dbt_run.py`

```python
"""Gold layer: loads Silver into the warehouse, then runs dbt to build the star schema."""
from __future__ import annotations

import subprocess
from datetime import datetime, timedelta

from airflow.decorators import dag, task
from airflow.models import Variable

DBT_PATH = "/opt/dbt"
LAKE_PATH = Variable.get("lake_path", "/data/lake")
DW_DSN = "host=postgres-dw dbname=data_warehouse user=dw_user password=dw_password"

@dag(
    dag_id="gold_dbt_run_daily",
    schedule="0 4 * * *",    # after silver
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args={"owner": "data-engineering", "retries": 1},
    tags=["gold", "dbt", "daily"],
)
def gold_dbt_run() -> None:

    @task
    def load_silver_to_dw() -> None:
        """dbt runs inside Postgres, so Silver must be copied there first.

        Full refresh inside one Postgres transaction: simple and idempotent at
        this size. At scale, switch to a keyed upsert of rows changed since the
        last load (_silver_at > watermark).
        """
        import duckdb
        con = duckdb.connect()
        con.execute("INSTALL delta; LOAD delta; INSTALL postgres; LOAD postgres;")
        con.execute(f"ATTACH '{DW_DSN}' AS dw (TYPE postgres)")
        con.execute("CREATE SCHEMA IF NOT EXISTS dw.silver")
        con.execute("BEGIN")
        for table in ("orders", "customers", "products"):
            con.execute(f"DROP TABLE IF EXISTS dw.silver.{table}")
            con.execute(f"""
                CREATE TABLE dw.silver.{table} AS
                SELECT * FROM delta_scan('{LAKE_PATH}/silver/{table}')
            """)
        con.execute("COMMIT")

    @task
    def dbt_run() -> None:
        result = subprocess.run(
            ["dbt", "run", "--profiles-dir", DBT_PATH, "--project-dir", DBT_PATH],
            capture_output=True, text=True, check=False,
        )
        print(result.stdout)
        if result.returncode != 0:
            raise RuntimeError(f"dbt run failed:\n{result.stderr}")

    @task
    def dbt_test() -> None:
        result = subprocess.run(
            ["dbt", "test", "--profiles-dir", DBT_PATH, "--project-dir", DBT_PATH],
            capture_output=True, text=True, check=False,
        )
        print(result.stdout)
        if result.returncode != 0:
            raise RuntimeError(f"dbt tests failed:\n{result.stderr}")

    @task
    def dbt_docs_generate() -> None:
        subprocess.run(
            ["dbt", "docs", "generate", "--profiles-dir", DBT_PATH, "--project-dir", DBT_PATH],
            check=True,
        )

    load_silver_to_dw() >> dbt_run() >> dbt_test() >> dbt_docs_generate()


gold_dbt_dag = gold_dbt_run()
```

---

## Step 6 — dbt Project

### `dbt/dbt_project.yml`

```yaml
name: data_platform
version: "1.0.0"
config-version: 2
profile: data_platform

model-paths: ["models"]
test-paths: ["tests"]
macro-paths: ["macros"]

models:
  data_platform:
    staging:
      +materialized: view
      +schema: staging
    intermediate:
      +materialized: ephemeral
    marts:
      +materialized: table
      finance:
        fct_orders:
          +materialized: incremental
          +unique_key: order_id
          +incremental_strategy: merge
```

### `dbt/models/staging/stg_orders.sql`

```sql
-- Staging: rename and type Silver orders. Soft-deleted rows are kept (with
-- is_deleted) so the incremental fact table can learn about deletes.
WITH source AS (
    SELECT * FROM {{ source('silver', 'orders') }}
)
SELECT
    id::INTEGER                             AS order_id,
    customer_id::INTEGER                    AS customer_id,
    status                                  AS status,
    total::NUMERIC(12,2)                    AS total_amount,
    created_at::TIMESTAMPTZ                 AS created_at,
    updated_at::TIMESTAMPTZ                 AS updated_at,
    is_deleted                              AS is_deleted,
    _event_ts::TIMESTAMPTZ                  AS changed_at    -- moves on updates AND deletes
FROM source
```

Validation already happened in Silver (bad rows are quarantined there); repeating the filters here
would hide data-quality problems instead of failing tests.

### `dbt/models/staging/stg_customers.sql`

```sql
SELECT
    id::INTEGER                     AS customer_id,
    COALESCE(country, 'unknown')    AS country,
    COALESCE(segment, 'regular')    AS customer_segment
FROM {{ source('silver', 'customers') }}
WHERE NOT is_deleted
```

### `dbt/models/staging/_sources.yml`

```yaml
version: 2

sources:
  - name: silver
    description: "Silver Delta tables copied into Postgres by load_silver_to_dw"
    schema: silver
    freshness:
      warn_after: { count: 1, period: day }
      error_after: { count: 2, period: day }
    loaded_at_field: _silver_at
    tables:
      - name: orders
        description: "Cleaned orders from Bronze → Silver pipeline"
        columns:
          - name: id
            tests: [not_null, unique]
          - name: customer_id
            tests: [not_null]
          - name: status
            tests:
              - not_null
              - accepted_values:
                  values: ['pending','completed','cancelled','refunded']
          - name: total
            tests:
              - not_null
              - dbt_utils.expression_is_true:
                  expression: ">= 0"
      - name: customers
      - name: products
```

### `dbt/models/marts/finance/fct_orders.sql`

```sql
{{
    config(
        materialized = 'incremental',
        unique_key   = 'order_id',
        incremental_strategy = 'merge',
        on_schema_change = 'append_new_columns',
    )
}}

WITH orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
    {% if is_incremental() %}
        -- >= not >: rows sharing the max timestamp are re-merged, not skipped
        WHERE changed_at >= (SELECT MAX(changed_at) FROM {{ this }})
    {% endif %}
),
customers AS (SELECT * FROM {{ ref('stg_customers') }}),
dim_dates AS (SELECT * FROM {{ ref('dim_date') }}),
enriched AS (
    SELECT
        o.order_id,
        o.customer_id,
        d.date_key,
        d.year,
        d.quarter,
        d.month,
        d.week_of_year,
        d.is_weekend,
        o.status,
        o.total_amount,
        COALESCE(c.country, 'unknown')            AS country,
        COALESCE(c.customer_segment, 'regular')   AS customer_segment,
        CASE
            WHEN o.total_amount >= 1000 THEN 'high'
            WHEN o.total_amount >= 100  THEN 'medium'
            ELSE 'low'
        END                                       AS order_tier,
        o.status = 'completed'                    AS is_completed,
        o.is_deleted,
        o.created_at,
        o.updated_at,
        o.changed_at,
        CURRENT_TIMESTAMP                         AS _fct_loaded_at
    FROM orders o
    LEFT JOIN customers c ON c.customer_id = o.customer_id
    LEFT JOIN dim_dates d ON d.date_actual = o.created_at::DATE
)
SELECT * FROM enriched
```

### `dbt/models/marts/marketing/agg_revenue_daily.sql`

```sql
{{ config(materialized='table') }}

SELECT
    fo.created_at::DATE                           AS date,
    fo.country,
    fo.customer_segment,
    COUNT(*)                                      AS order_count,
    COUNT(*) FILTER (WHERE fo.is_completed)       AS completed_orders,
    SUM(fo.total_amount)                          AS gross_revenue,
    SUM(fo.total_amount) FILTER (WHERE fo.is_completed) AS net_revenue,
    AVG(fo.total_amount) FILTER (WHERE fo.is_completed) AS avg_order_value,
    COUNT(DISTINCT fo.customer_id)                AS unique_customers,
    -- Running total per (country, segment): partition by every non-date group key
    SUM(SUM(fo.total_amount) FILTER (WHERE fo.is_completed))
        OVER (PARTITION BY fo.country, fo.customer_segment ORDER BY fo.created_at::DATE)
                                                  AS running_net_revenue
FROM {{ ref('fct_orders') }} fo
WHERE NOT fo.is_deleted
GROUP BY 1, 2, 3
ORDER BY 1, 2
```

### `dbt/models/marts/finance/schema.yml`

```yaml
version: 2
models:
  - name: fct_orders
    description: "One row per order — the primary facts table"
    columns:
      - name: order_id
        tests: [unique, not_null]
      - name: customer_id
        tests: [not_null]
      - name: total_amount
        tests:
          - not_null
          - dbt_utils.expression_is_true:
              expression: ">= 0"
      - name: status
        tests:
          - accepted_values:
              values: ['pending','completed','cancelled','refunded']
```

---

## Step 7 — DuckDB Serving Layer

### `analytics/query_engine.py`

```python
"""
DuckDB-based analytics engine: query the Silver Delta tables in place,
without loading anything into a database.

Usage:
    engine = AnalyticsEngine("/data/lake")
    df = engine.revenue_by_country(days=30)
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd


class AnalyticsEngine:
    def __init__(self, lake_path: str) -> None:
        self._lake = Path(lake_path)
        self._con = duckdb.connect()
        self._register_views()

    def _register_views(self) -> None:
        # delta_scan follows the Delta log. A read_parquet('**/*.parquet') glob
        # would also read files that MERGE/OPTIMIZE have logically removed,
        # returning stale and duplicate rows.
        self._con.execute("INSTALL delta; LOAD delta;")
        self._con.execute(f"""
            CREATE OR REPLACE VIEW orders AS
            SELECT o.*, COALESCE(c.country, 'unknown') AS country
            FROM delta_scan('{self._lake}/silver/orders') o
            LEFT JOIN delta_scan('{self._lake}/silver/customers') c ON c.id = o.customer_id
            WHERE NOT o.is_deleted;

            CREATE OR REPLACE VIEW products AS
            SELECT * FROM delta_scan('{self._lake}/silver/products');
        """)

    def execute(self, sql: str, params: dict | None = None) -> pd.DataFrame:
        return self._con.execute(sql, list(params.values()) if params else []).df()

    # ── Pre-built analytics queries ────────────────────────────────────────

    def revenue_by_country(self, days: int = 30) -> pd.DataFrame:
        return self.execute(f"""
            SELECT
                country,
                COUNT(*)                                             AS orders,
                COUNT(*) FILTER (WHERE status = 'completed')        AS completed,
                ROUND(SUM(total) FILTER (WHERE status = 'completed'), 2) AS revenue,
                ROUND(AVG(total) FILTER (WHERE status = 'completed'), 2) AS avg_order
            FROM orders
            WHERE created_at >= NOW() - INTERVAL '{days} days'
            GROUP BY country
            ORDER BY revenue DESC NULLS LAST
        """)

    def monthly_revenue_growth(self) -> pd.DataFrame:
        return self.execute("""
            WITH monthly AS (
                SELECT
                    DATE_TRUNC('month', created_at) AS month,
                    SUM(total) FILTER (WHERE status = 'completed') AS revenue
                FROM orders
                GROUP BY 1
            )
            SELECT
                month,
                revenue,
                LAG(revenue) OVER (ORDER BY month)                   AS prev_revenue,
                ROUND((revenue / LAG(revenue) OVER (ORDER BY month) - 1) * 100, 2)
                                                                     AS mom_growth_pct,
                SUM(revenue) OVER (ORDER BY month)                   AS running_total
            FROM monthly
            ORDER BY month
        """)

    def customer_ltv_segments(self) -> pd.DataFrame:
        return self.execute("""
            WITH ltv AS (
                SELECT
                    customer_id,
                    SUM(total) FILTER (WHERE status = 'completed') AS lifetime_value,
                    COUNT(*) FILTER (WHERE status = 'completed')   AS order_count,
                    MAX(created_at)                                AS last_order_at,
                    DATEDIFF('day', MAX(created_at), NOW())        AS days_since_last_order
                FROM orders
                GROUP BY customer_id
            )
            SELECT
                NTILE(5) OVER (ORDER BY lifetime_value)  AS ltv_quintile,
                COUNT(*)                                  AS customers,
                ROUND(AVG(lifetime_value), 2)             AS avg_ltv,
                ROUND(AVG(order_count), 1)                AS avg_orders,
                ROUND(AVG(days_since_last_order), 0)      AS avg_recency_days
            FROM ltv
            GROUP BY 1
            ORDER BY 1
        """)

    def funnel_analysis(self, days: int = 30) -> pd.DataFrame:
        return self.execute(f"""
            SELECT
                COUNT(DISTINCT customer_id)
                    FILTER (WHERE status IN ('pending','completed','cancelled','refunded'))
                                                      AS step1_placed,
                COUNT(DISTINCT customer_id)
                    FILTER (WHERE status IN ('completed','cancelled','refunded'))
                                                      AS step2_processed,
                COUNT(DISTINCT customer_id)
                    FILTER (WHERE status = 'completed')
                                                      AS step3_completed,
                ROUND(
                    COUNT(DISTINCT customer_id) FILTER (WHERE status IN ('completed','cancelled','refunded'))
                    * 100.0 / NULLIF(COUNT(DISTINCT customer_id), 0), 2
                )                                     AS step1_to_step2_pct,
                ROUND(
                    COUNT(DISTINCT customer_id) FILTER (WHERE status = 'completed')
                    * 100.0 / NULLIF(COUNT(DISTINCT customer_id) FILTER (
                        WHERE status IN ('completed','cancelled','refunded')), 0), 2
                )                                     AS step2_to_step3_pct
            FROM orders
            WHERE created_at >= NOW() - INTERVAL '{days} days'
        """)

    def close(self) -> None:
        self._con.close()

    def __enter__(self) -> "AnalyticsEngine":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
```

---

## Step 8 — Tests

### `tests/unit/test_transformations.py`

Test the real Spark functions, not a pandas re-implementation of them: a proxy test passes even
when the job is wrong.

```python
"""Unit tests for the Silver job on a local SparkSession (no Docker needed)."""
from datetime import datetime

import pytest
from delta.tables import DeltaTable

from spark_jobs.bronze_to_silver_orders import (
    clean_and_validate, create_spark, merge_to_silver,
)

# Explicit schema: a delete-only batch is all NULLs, which Spark cannot infer.
BRONZE_DDL = ("id INT, customer_id INT, status STRING, total DOUBLE, created_at TIMESTAMP, "
              "updated_at TIMESTAMP, _op STRING, _source_lsn LONG, _source_ts_ms LONG")
T0 = datetime(2024, 1, 15, 10, 0)


@pytest.fixture(scope="session")
def spark():
    session = create_spark()
    yield session
    session.stop()


def events(spark, rows):
    return spark.createDataFrame(rows, BRONZE_DDL)


def test_latest_event_by_lsn_wins_even_if_updated_at_is_older(spark, tmp_path):
    df = events(spark, [
        (1, 7, "pending",   10.0, T0, T0.replace(hour=12), "c", 100, 1),
        (1, 7, "completed", 10.0, T0, T0.replace(hour=11), "u", 200, 2),
    ])
    out = clean_and_validate(df, str(tmp_path / "q")).collect()
    assert [(r.id, r.status) for r in out] == [(1, "completed")]


def test_delete_becomes_marker_and_bad_rows_are_quarantined(spark, tmp_path):
    df = events(spark, [
        (1, 7, "pending", 10.0, T0, T0, "c", 100, 1),
        (1, None, None, None, None, None, "d", 200, 2),
        (2, 8, "garbage", 5.0, T0, T0, "c", 150, 1),
    ])
    out = {r.id: r for r in clean_and_validate(df, str(tmp_path / "q")).collect()}
    assert out[1].is_deleted and 2 not in out
    assert spark.read.parquet(str(tmp_path / "q")).count() == 1


def test_merge_is_idempotent_and_applies_deletes(spark, tmp_path):
    silver = str(tmp_path / "silver")
    day1 = clean_and_validate(events(spark, [
        (1, 7, "pending", 10.0, T0, T0, "c", 100, 1_705_312_800_000),
        (2, 8, "pending", 20.0, T0, T0, "c", 110, 1_705_312_800_000),
    ]), str(tmp_path / "q"))
    merge_to_silver(spark, day1, silver)
    merge_to_silver(spark, day1, silver)                    # rerun: no duplicates
    day2 = clean_and_validate(events(spark, [
        (1, None, None, None, None, None, "d", 300, 1_705_399_200_000),
    ]), str(tmp_path / "q"))
    merge_to_silver(spark, day2, silver)
    merge_to_silver(spark, day1, silver)                    # late replay of day 1: no resurrection

    rows = {r.id: r for r in DeltaTable.forPath(spark, silver).toDF().collect()}
    assert len(rows) == 2 and rows[1].is_deleted and not rows[2].is_deleted
```

### `tests/integration/test_pipeline_e2e.py`

```python
"""
End-to-end pipeline smoke test.
Requires Docker Compose stack to be running.
"""
import os
import pytest
import pandas as pd
from pathlib import Path

LAKE_PATH = Path(os.getenv("LAKE_PATH", "/data/lake"))


@pytest.mark.skipif(
    not LAKE_PATH.exists(),
    reason="Lake path not found — run docker-compose up first",
)
def test_bronze_files_exist():
    bronze_orders = LAKE_PATH / "bronze" / "orders_cdc"
    assert bronze_orders.exists(), "No bronze/orders_cdc directory found"
    parquet_files = list(bronze_orders.rglob("*.parquet"))
    assert len(parquet_files) > 0, "No Parquet files in bronze/orders_cdc"


@pytest.mark.skipif(not LAKE_PATH.exists(), reason="Lake path not found")
def test_silver_schema_matches():
    silver_orders = LAKE_PATH / "silver" / "orders"
    if not silver_orders.exists():
        pytest.skip("Silver orders not yet built — run silver_processing DAG")

    import duckdb
    df = duckdb.execute(f"SELECT * FROM delta_scan('{silver_orders}') LIMIT 1").df()
    required = {"id", "customer_id", "status", "total", "created_at", "is_deleted"}
    assert required.issubset(set(df.columns)), f"Missing columns: {required - set(df.columns)}"


@pytest.mark.skipif(not LAKE_PATH.exists(), reason="Lake path not found")
def test_silver_has_one_row_per_id():
    silver_orders = LAKE_PATH / "silver" / "orders"
    if not silver_orders.exists():
        pytest.skip("Silver not ready")

    import duckdb
    nulls, total, distinct_ids = duckdb.execute(f"""
        SELECT COUNT(*) FILTER (WHERE id IS NULL), COUNT(*), COUNT(DISTINCT id)
        FROM delta_scan('{silver_orders}')
    """).fetchone()
    assert nulls == 0 and total == distinct_ids


@pytest.mark.skipif(not LAKE_PATH.exists(), reason="Lake path not found")
def test_analytics_engine_runs():
    from analytics.query_engine import AnalyticsEngine
    with AnalyticsEngine(str(LAKE_PATH)) as engine:
        df = engine.revenue_by_country(days=365)
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
```

---

## Step 9 — CI/CD

### `.github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_DB: ecommerce
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: password
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready --health-interval 5s
          --health-timeout 3s --health-retries 10

    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v3
      - run: uv sync --extra dev

      - name: Lint (ruff)
        run: uv run ruff check .

      - name: Type check (mypy)
        run: uv run mypy spark_jobs/ streaming/ analytics/ --ignore-missing-imports

      - name: Unit tests
        run: uv run pytest tests/unit/ -v

      - name: Seed test database
        run: psql postgresql://postgres:password@localhost:5432/ecommerce < infrastructure/postgres/init.sql

      - name: Integration tests (no Spark/Delta needed)
        run: uv run pytest tests/integration/test_pipeline_e2e.py -v -k "not silver" || true

  dbt-validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install dbt-postgres dbt-utils
      - name: dbt debug (connection check)
        working-directory: dbt/
        run: dbt debug --no-version-check
        continue-on-error: true  # no live DB in CI
      - name: dbt parse (syntax check)
        working-directory: dbt/
        run: dbt parse --no-version-check
```

---

## Step 10 — Makefile

```makefile
.PHONY: help up down seed register-connector status logs test lint

help:          ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-22s\033[0m %s\n", $$1, $$2}'

up:            ## Start full Docker Compose stack
	docker-compose up -d --build
	@echo "Waiting for services..."
	@sleep 15
	@echo "✅ Stack is up — Airflow at http://localhost:8080 (admin/admin)"

down:          ## Stop and remove all containers + volumes
	docker-compose down -v

seed:          ## Seed the source PostgreSQL with 100k orders
	docker exec dp_postgres_source psql -U postgres -d ecommerce \
	  -c "SELECT COUNT(*) FROM orders;"

register-connector:  ## Register Debezium connector for CDC
	curl -s -X POST http://localhost:8083/connectors \
	  -H "Content-Type: application/json" \
	  -d @infrastructure/kafka/connectors/debezium-postgres.json | python3 -m json.tool

connector-status:    ## Check Debezium connector status
	curl -s http://localhost:8083/connectors/ecommerce-cdc/status | python3 -m json.tool

kafka-topics:        ## List Kafka topics
	docker exec dp_kafka kafka-topics --bootstrap-server localhost:9092 --list

consumer-lag:        ## Show consumer group lag
	docker exec dp_kafka kafka-consumer-groups --bootstrap-server localhost:9092 \
	  --group cdc-bronze-writer-v1 --describe

start-cdc-consumer:  ## Start CDC consumer (foreground)
	LAKE_PATH=./data/lake uv run python streaming/cdc_consumer.py

airflow-trigger-bronze:  ## Manually trigger the bronze ingestion DAG for today
	docker exec dp_airflow airflow dags trigger bronze_ingestion_daily

test:          ## Run full test suite
	uv run pytest tests/ -v

test-unit:     ## Run unit tests only (fast, no infrastructure)
	uv run pytest tests/unit/ -v --no-cov

lint:          ## Lint with ruff
	uv run ruff check .

dbt-run:       ## Run all dbt models
	cd dbt && dbt run

dbt-test:      ## Run all dbt tests
	cd dbt && dbt test

dbt-docs:      ## Generate and serve dbt docs
	cd dbt && dbt docs generate && dbt docs serve --port 8081

query-silver:  ## Ad-hoc DuckDB query on Silver layer
	uv run python -c "
from analytics.query_engine import AnalyticsEngine
with AnalyticsEngine('./data/lake') as e:
    print(e.revenue_by_country().to_string())
"

clean:         ## Remove compiled Python + cache files
	find . -type d -name __pycache__ | xargs rm -rf
	find . -name "*.pyc" -delete
	rm -rf .mypy_cache .ruff_cache .pytest_cache
```

---

## `pyproject.toml`

```toml
[project]
name = "data-platform"
version = "1.0.0"
requires-python = ">=3.12"
dependencies = [
    # Orchestration
    "apache-airflow[postgres]>=2.9",
    "apache-airflow-providers-postgres>=5.10",
    # Streaming
    "confluent-kafka[avro]>=2.4",
    # Batch + Delta Lake
    "pyspark>=3.5",
    "delta-spark>=3.1",
    # Transformation
    "dbt-postgres>=1.8",
    # Analytics
    "duckdb>=1.0",
    "polars>=1.0",
    "pandas>=2.0",
    "pyarrow>=16",
    # Data Quality
    "great-expectations>=0.18",
    # Utilities
    "psycopg2-binary>=2.9",
    "requests>=2.31",
    "python-dotenv>=1.0",
]

[dependency-groups]
dev = [
    "pytest>=8",
    "pytest-cov>=5",
    "ruff>=0.4",
    "mypy>=1.10",
]

[tool.ruff]
line-length = 100
target-version = "py312"
select = ["E", "F", "I", "UP", "B", "SIM"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.12"
strict = false
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-v --tb=short"
```

---

## `.env.example`

```bash
# Copy to .env and fill in values
# Never commit .env to git!

# Source database
SOURCE_POSTGRES_HOST=localhost
SOURCE_POSTGRES_PORT=5432
SOURCE_POSTGRES_DB=ecommerce
SOURCE_POSTGRES_USER=postgres
SOURCE_POSTGRES_PASSWORD=password

# Data warehouse
DW_POSTGRES_HOST=localhost
DW_POSTGRES_PORT=5433
DW_POSTGRES_DB=data_warehouse
DW_POSTGRES_USER=dw_user
DW_POSTGRES_PASSWORD=dw_password

# Kafka
KAFKA_BROKERS=localhost:9092
SCHEMA_REGISTRY_URL=http://localhost:8081

# Lake path (local dev) or S3 URI (production)
LAKE_PATH=/data/lake
# LAKE_PATH=s3://my-bucket/data/lake

# AWS (only needed if LAKE_PATH is S3)
# AWS_ACCESS_KEY_ID=AKIA...
# AWS_SECRET_ACCESS_KEY=...
# AWS_DEFAULT_REGION=us-east-1

# Airflow
AIRFLOW_ADMIN_USER=admin
AIRFLOW_ADMIN_PASSWORD=admin
```

---

## Step 11 — Monitoring and Observability

```python
# monitoring/consumer_lag.py
"""
Poll Kafka consumer lag every 30 seconds.
Alert (log ERROR + optionally send to PagerDuty) if lag > threshold.
"""
from __future__ import annotations

import logging
import time
from confluent_kafka import Consumer, TopicPartition
from confluent_kafka.admin import AdminClient

logger = logging.getLogger(__name__)

LAG_ALERT_THRESHOLD = 10_000   # alert if any partition > 10k messages behind

def get_lag(group_id: str, topics: list[str]) -> dict[str, int]:
    admin = AdminClient({"bootstrap.servers": "localhost:9092"})
    consumer = Consumer({
        "bootstrap.servers": "localhost:9092",
        "group.id": group_id,
    })
    lag = {}
    for topic in topics:
        meta = admin.list_topics(topic).topics[topic]
        partitions = [TopicPartition(topic, p) for p in meta.partitions]
        committed = consumer.committed(partitions, timeout=10)
        for tp in partitions:
            low, high = consumer.get_watermark_offsets(tp, timeout=10)
            committed_offset = committed[partitions.index(tp)].offset
            partition_lag = high - (committed_offset if committed_offset >= 0 else 0)
            lag[f"{topic}[{tp.partition}]"] = partition_lag
    consumer.close()
    return lag

def run_lag_monitor() -> None:
    while True:
        try:
            lag = get_lag("cdc-bronze-writer-v1", ["ecommerce.public.orders"])
            for key, l in lag.items():
                if l > LAG_ALERT_THRESHOLD:
                    logger.error("HIGH_LAG partition=%s lag=%d threshold=%d", key, l, LAG_ALERT_THRESHOLD)
                else:
                    logger.info("lag_ok partition=%s lag=%d", key, l)
        except Exception as e:
            logger.warning("lag_check_failed: %s", e)
        time.sleep(30)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_lag_monitor()
```

```makefile
# Add to Makefile:
monitor-lag:   ## Monitor Kafka consumer lag (press Ctrl+C to stop)
	uv run python monitoring/consumer_lag.py

airflow-logs:  ## Tail Airflow scheduler logs
	docker logs -f dp_airflow

pipeline-status: ## Show status of all Airflow DAGs
	docker exec dp_airflow airflow dags list-runs --dag-id bronze_ingestion_daily | head -20
	docker exec dp_airflow airflow dags list-runs --dag-id silver_processing_daily | head -20
	docker exec dp_airflow airflow dags list-runs --dag-id gold_dbt_run_daily | head -20
```

---

## ✅ Acceptance Checklist

### Ingestion & Reliability
- [ ] Debezium CDC connector captures INSERT / UPDATE / DELETE
- [ ] CDC consumer commits offsets after the Bronze write (at-least-once); Silver MERGE makes duplicates harmless
- [ ] Deleting a source row sets `is_deleted = true` in Silver (test it)
- [ ] Airflow DAGs: retries with exponential backoff, failure callbacks
- [ ] Airflow: `catchup=True` + `max_active_runs=1` for safe backfills
- [ ] All Bronze writes are append-only (never modify historical data)

### Data Quality
- [ ] Schema enforcement on Silver (cast errors → quarantine)
- [ ] Silver keeps the latest event per `id`, ordered by WAL `lsn` (not `updated_at`)
- [ ] Re-running any day, or an older day after a newer one, leaves Silver unchanged
- [ ] dbt source freshness checks (error after 2 days stale)
- [ ] dbt schema tests: `not_null`, `unique`, `accepted_values`, `relationships`
- [ ] Singular test: `assert_no_negative_revenue.sql`
- [ ] Integration test: Silver has 0 null IDs and exactly one row per `id`

### Observability
- [ ] Structured logs in every pipeline component
- [ ] Consumer lag monitoring via `kafka-consumer-groups --describe`
- [ ] Airflow task SLAs and email alerts on failure
- [ ] Silver verification step (non-empty, one row per id) in every DAG

### Developer Experience
- [ ] `make up` starts the stack from a clean checkout (with `.env` holding `AIRFLOW_FERNET_KEY`)
- [ ] `make register-connector` sets up CDC
- [ ] `make dbt-docs` generates interactive data lineage graph
- [ ] `make query-silver` runs DuckDB ad-hoc analytics instantly

---

## ⚠️ Common Challenges & Approaches

| Challenge | Approach |
|-----------|----------|
| **Docker Compose stack won't start (port conflict)** | Run `docker ps` to find conflicting containers; adjust host port mapping in `docker-compose.yml` |
| **Debezium connector keeps restarting** | Check `wal_level=logical` on source Postgres; verify `REPLICATION` privilege for the Debezium user; inspect `GET /connectors/{name}/status` |
| **CDC consumer writes partial batches to Bronze then crashes** | Commit Kafka offset only after `_write_bronze_batch` succeeds; Bronze is append-only so duplicates are removed by Silver's latest-per-id step |
| **Kafka Connect cannot reach the broker ("Connection to node -1 (localhost/127.0.0.1:9092)")** | The broker advertised `localhost`, which inside a container means the container itself. Advertise `kafka:29092` to containers and `localhost:9092` to the host (two listeners) |
| **Deleted source rows still appear in reports** | The consumer or Silver job is dropping `op = "d"` events. Carry deletes through as `is_deleted` markers, and filter `NOT is_deleted` in marts |
| **Silver MERGE is slow on first run (full table)** | Add `ZORDER BY (created_at)` after first build; ensure Bronze is partitioned by `year/month/day` so Spark reads only relevant files |
| **dbt `source freshness` check always fails** | `loaded_at_field` must be a load timestamp (`_silver_at`), not a business column like `updated_at`, and `load_silver_to_dw` must have run |
| **Airflow fails with "The conn_id `source_postgres` isn't defined"** | Define it as `AIRFLOW_CONN_SOURCE_POSTGRES` (env var name = `AIRFLOW_CONN_` + upper-case conn id) or in the Airflow UI |
| **DuckDB shows duplicate or stale Silver rows** | You are globbing `*.parquet` under a Delta table. Use `delta_scan('/data/lake/silver/orders')`, which reads only files in the current Delta snapshot |
| **Airflow sees an empty lake while the host consumer writes files** | Host and container must share the same directory: bind-mount `./data/lake:/data/lake`, not a named Docker volume |
| **Integration tests skip because `LAKE_PATH` missing** | Run `export LAKE_PATH=./data/lake`; or trigger at least one Airflow DAG run first to populate Bronze |
| **CI `dbt debug` fails (no live DB)** | Use `continue-on-error: true` for connection check in CI; validate syntax with `dbt parse` (no connection needed) |
| **Consumer lag growing because CDC events arrive faster than Bronze writes** | Increase `BATCH_SIZE` in `CDCConsumer`; switch to async Parquet writes; add a second CDC consumer instance with the same `group.id` |

---

## 🐙 GitHub Practice Repos

| Repo | ⭐ | What to do |
|------|---|------------|
| [josephmachado/beginner_de_project](https://github.com/josephmachado/beginner_de_project) | 621 | A simpler, well-structured reference capstone (Airflow + Spark + Delta Lake) — compare architecture decisions with this course's capstone |
| [ssp-data/practical-data-engineering](https://github.com/ssp-data/practical-data-engineering) | 833 | Alternative capstone in a real-estate domain (Delta Lake + dbt + Trino) — good for seeing how another engineer solved the same Bronze/Silver/Gold problem |
| [josephmachado/data_engineering_best_practices](https://github.com/josephmachado/data_engineering_best_practices) | 228 | The production-readiness checklist in code: idempotency, testing, CI/CD, data quality, alerting — verify your capstone ticks all these boxes |
| [alanchn31/Data-Engineering-Projects](https://github.com/alanchn31/Data-Engineering-Projects) | 1.1k | Multiple self-contained pipelines with different stacks — see how other engineers structure their repos and Docker Compose setups |
| [airbytehq/quickstarts](https://github.com/airbytehq/quickstarts) | 214 | Airbyte + dbt + BI quickstart templates — if you want to extend the capstone with a managed ingestion layer |
