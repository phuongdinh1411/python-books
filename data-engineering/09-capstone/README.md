# Capstone: research data platform for market and reference data (portfolio lab)

> Duration: 2 weeks. This is the project you show when interviewing for data platform roles at
> quant firms. It builds the data that research and backtests depend on: a security master,
> vendor end-of-day prices with corrections, live trades and quotes, and point-in-time reads.
>
> Status: a blueprint, not a verified one-command deployment. The unit tests in step 8 (Spark,
> Delta, and the research API) pass with PySpark 3.5, delta-spark 3.2, and Java 17. A smoke run
> covered the Bronze writer → `availableNow` CDC and tick jobs, and landing → price versions →
> quarantine. Debezium, Kafka, Airflow, and dbt have not been run end to end here, though the
> configuration addresses the known traps (Kafka listeners, Debezium type encodings, Spark and
> Delta jars, nanosecond Parquet timestamps, a shared lake). Treat each step as a lab: make it
> run, then make the integration tests in step 8 pass.

## In 60 seconds

- Key every history by an internal `security_id`, never by ticker. Vendor files arrive keyed by
  ticker; resolve each row with the identifier that was valid on that row's own `price_date`.
  Rows that resolve to nothing go to quarantine with a reason.
- Store raw prices and corporate actions; compute returns and adjustments when you read.
  A stored adjusted series is wrong the day the next split is announced.
- Prices are append-only versions with `available_at` (when the vendor published) and
  `recorded_at` (when we wrote it). A correction is a new row, never an update. Backtests read
  "as computable", audits read "as recorded" (Pillar 11, section 10).
- Universe membership has date ranges, and delisted securities stay in the data with their
  delisting return. Dropping them is survivorship bias.
- Every hop is idempotent: Kafka offsets committed after the Bronze write, CDC `MERGE` guarded by
  WAL position, price versions inserted only when new, minute bars recomputed per affected day.
- A backtest pins the Delta version of every table and a knowledge cutoff in a manifest, so it
  gives the same answer after new corrections arrive.

### Do not confuse

| Pair | Difference |
|---|---|
| `price_date` vs `available_at` vs `recorded_at` | The day the price describes; when the market could first know this version; when our system wrote it |
| Ticker vs `security_id` | A ticker changes and gets reused; `security_id` is internal and never reused |
| `ex_date` vs `announced_at` | The day the split or dividend changes the price; the moment the market learned it was coming |
| As computable vs as recorded | What was knowable at T using every version recorded up to a fixed cutoff (backtests) vs what production actually held at T (audits) |
| Event time vs ingest time | When the trade happened vs when the row reached Bronze. Bronze is partitioned by ingest time, Silver by event time |
| Raw vs adjusted prices | Raw prices drop on a split ex-date; adjusted prices are rescaled as of some date. Store raw, adjust at read time |
| Quarantine vs dead-letter queue | Rows that failed validation, kept with a reason for a person to review, vs messages a consumer could not process at all |

## What we build

| Concern | What we build |
|---|---|
| Reference data | PostgreSQL security master: securities, identifiers with validity ranges (enforced by an `EXCLUDE` constraint), corporate actions, index membership |
| Change data capture | Debezium streams the security master into Kafka; Silver applies changes in WAL order and keeps deletes as markers |
| Batch ingestion | Airflow waits for each vendor delivery (`_SUCCESS` marker), lands it in Bronze, and appends price versions to Silver |
| Streaming | A tick simulator (or real crypto feeds through cryptofeed) publishes trades and quotes; a consumer lands them in Bronze; Spark deduplicates, quarantines bad ticks, and builds 1-minute bars |
| Processing | PySpark with Delta Lake: Structured Streaming with `availableNow` for incremental Bronze reads, `MERGE` for CDC, insert-only merges for versions, `replaceWhere` for bars |
| Transformation | dbt on PostgreSQL: security dimension, latest prices, total returns with delisting returns, point-in-time universe, data tests that catch missing splits |
| Serving | A research API on DuckDB and delta-rs: prices as computable or as recorded, ticker resolution by date, split-adjusted closes as of a date, trades as-of-joined to quotes, backtest manifests |
| Data quality | Typed validation and quarantine in Silver, coverage and quarantine-rate gates in Airflow, dbt tests for survivorship and look-ahead |
| Orchestration | Airflow 2.9: a micro-batch DAG, a daily DAG with backfill, and a dataset-triggered Gold DAG (Airflow 3 changes some defaults; see Pillar 5) |
| Observability | Structured logs, consumer lag, freshness and coverage checks |
| Developer experience | Docker Compose, Makefile, deterministic data generators, unit tests that need no Docker |

## The data is built to break naive pipelines

The seed data and generators plant the problems that interviewers ask about. Each one has an
acceptance test.

| Scenario | Data | What a correct platform does |
|---|---|---|
| Ticker change | Security 1 trades as `ACME` until 2024-03-29, then as `ACMX` from 2024-04-01 | One continuous price history under `security_id = 1` |
| Ticker reuse | `OLDCO` is security 2 until it goes bankrupt on 2024-03-01, then an unrelated security 3 from 2024-05-01 | A 2024-02-15 row maps to 2, a 2024-05-15 row maps to 3 |
| Stale vendor mapping | On 2024-04-02 the vendor still sends `ACME` | The row is quarantined as `unmapped_ticker`, not attached to the wrong security |
| 2:1 split | Securities 4, 54, 104, ... split on 2024-03-15, announced 2024-02-15 | The raw close halves; the total return that day is ordinary |
| Cash dividends | Every fifth security goes ex-dividend on 2024-02-15 and 2024-05-15 | Total return includes the dividend |
| Bankruptcy | Security 2 delists on 2024-03-01 with nothing paid | A delisting return of -100% exists; the universe before March includes security 2 |
| Acquisitions | Every 40th security is acquired for cash at its last close on 2024-04-30 | Delisting return of 0; no prices after delisting |
| Index changes | Securities 91 to 100 leave `TOP100` on 2024-04-01; 101 to 110 join | The universe on each date matches membership on that date |
| Vendor corrections | Every tenth delivery restates five closes from two business days earlier | A new version with a later `available_at`; backtests before the correction see the original |
| Bad rows | A negative close on 2024-01-10, an unknown ticker `ZZZZ` on 2024-01-17 | Quarantined with a reason; the delivery still loads |
| Bad ticks | Duplicate trades, zero prices, crossed quotes, trades two minutes late | Duplicates dropped, bad ticks quarantined, late trades rebuild their day's bars |

## Architecture

```
 SOURCES
 PostgreSQL security master      Vendor EOD deliveries          Tick feed
 securities, identifiers,        CSV + _SUCCESS per day,        tick_simulator.py
 corporate actions, index        keyed by ticker, with          (or cryptofeed)
 membership                      corrections
        │                               │                              │
        │ Debezium → Kafka              │ Airflow sensor               │ Kafka md.trades, md.quotes
        ▼                               ▼                              ▼
  kafka_to_bronze.py             land_vendor_eod.py             kafka_to_bronze.py
        │                               │                              │
 ───────▼───────────────────────────────▼──────────────────────────────▼───────
 BRONZE   raw payloads, append-only Parquet, one writer per table
          <table>_cdc/ingest_date=...  vendor_eod/delivery_date=...  trades/  quotes/
 ───────┬───────────────────────────────┬──────────────────────────────┬───────
        │ cdc_to_silver.py              │ eod_prices_to_silver.py      │ ticks_to_silver.py
        │ availableNow, MERGE by LSN    │ ticker → security_id by      │ dedup, quarantine,
        │                               │ date, append-only versions   │ 1-minute bars
 ───────▼───────────────────────────────▼──────────────────────────────▼───────
 SILVER   Delta Lake
          securities  security_identifiers  corporate_actions  index_membership
          eod_prices (versions)  trades  quotes  bars_1m
 ───────┬──────────────────────────────────────────────────────┬───────────────
        │ load_silver_to_dw + dbt build                        │ delta-rs + DuckDB
        ▼                                                      ▼
 GOLD  PostgreSQL (dbt)                          RESEARCH API  analytics/research_api.py
 dim_security, fct_eod_prices,                   prices as computable / as recorded,
 fct_daily_returns (incl. delisting),            ticker by date, PIT universe,
 fct_universe_daily                              split-adjusted as of a date,
                                                 trades ASOF quotes, manifests
```

Gold serves dashboards and today's production view ("latest known"). Research reads go through
the API, because only the Silver versions can answer "what was known at T".

## Project structure

```
research-platform/
├── .github/workflows/ci.yml            # lint → type check → unit tests → dbt parse
├── infrastructure/
│   ├── postgres-source/init.sql        # security master schema + seed data
│   ├── postgres-dw/init.sql            # creates the Airflow metadata database
│   └── kafka/connectors/debezium-refdata.json
├── airflow/
│   ├── Dockerfile                      # Airflow + Java + Spark/Delta + dbt in its own venv
│   └── dags/
│       ├── _jobs.py                    # helpers: run a job, query a Delta table
│       ├── refdata_and_ticks.py        # every 15 min: CDC → Silver, ticks → Silver
│       ├── vendor_eod_daily.py         # daily: wait, land, Silver versions, gates
│       └── gold_dbt.py                 # on new prices: Silver → Postgres, dbt build
├── jobs/
│   ├── common/
│   │   ├── spark.py                    # SparkSession with Delta, UTC
│   │   └── bronze.py                   # Bronze schema, incremental reads, quarantine
│   ├── cdc_to_silver.py
│   ├── land_vendor_eod.py
│   ├── eod_prices_to_silver.py
│   └── ticks_to_silver.py
├── streaming/
│   ├── kafka_to_bronze.py              # one consumer for CDC and market data topics
│   └── cryptofeed_producer.py          # optional: real crypto trades and quotes
├── tools/
│   ├── generate_vendor_files.py        # deterministic vendor deliveries
│   └── tick_simulator.py               # trades and quotes with injected faults
├── dbt/
│   ├── dbt_project.yml  packages.yml  profiles.yml
│   ├── models/
│   │   ├── staging/                    # _sources.yml, stg_*.sql
│   │   └── marts/
│   │       ├── reference/              # dim_date, dim_security
│   │       ├── prices/                 # fct_eod_prices, fct_daily_returns
│   │       ├── universe/               # fct_universe_daily
│   │       └── schema.yml
│   └── tests/                          # singular tests for look-ahead and survivorship
├── analytics/
│   ├── research_api.py                 # point-in-time reads + manifests
│   └── demo.py
├── monitoring/
│   ├── consumer_lag.py
│   └── freshness.py
├── tests/
│   ├── conftest.py
│   ├── unit/                           # Spark and API tests, no Docker
│   └── integration/test_platform.py    # runs against the live stack
├── docker-compose.yml
├── Makefile
├── pyproject.toml
└── .env.example
```

`jobs/`, `jobs/common/`, `analytics/`, and `tests/` each need an empty `__init__.py`.

## Step 1: Infrastructure (Docker Compose)

### `docker-compose.yml`

```yaml
services:
  # ── Security master (OLTP source for CDC) ──────────────────────────
  postgres-source:
    image: postgres:16-alpine
    container_name: dp_postgres_source
    environment:
      POSTGRES_DB: refdata
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports: ["5432:5432"]
    volumes:
      - ./infrastructure/postgres-source/init.sql:/docker-entrypoint-initdb.d/init.sql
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

  # ── Warehouse (Gold) and Airflow metadata ─────────────────────────
  postgres-dw:
    image: postgres:16-alpine
    container_name: dp_postgres_dw
    environment:
      POSTGRES_DB: data_warehouse
      POSTGRES_USER: dw_user
      POSTGRES_PASSWORD: dw_password
    ports: ["5433:5432"]
    volumes:
      - ./infrastructure/postgres-dw/init.sql:/docker-entrypoint-initdb.d/init.sql
      - postgres_dw_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U dw_user -d data_warehouse"]
      interval: 5s
      retries: 10

  zookeeper:
    image: confluentinc/cp-zookeeper:7.6.0
    container_name: dp_zookeeper
    environment:
      ZOOKEEPER_CLIENT_PORT: 2181
      ZOOKEEPER_TICK_TIME: 2000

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
      # "localhost", which inside its container is itself, and fail.
      KAFKA_LISTENERS: INTERNAL://0.0.0.0:29092,EXTERNAL://0.0.0.0:9092
      KAFKA_ADVERTISED_LISTENERS: INTERNAL://kafka:29092,EXTERNAL://localhost:9092
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: INTERNAL:PLAINTEXT,EXTERNAL:PLAINTEXT
      KAFKA_INTER_BROKER_LISTENER_NAME: INTERNAL
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_MIN_ISR: 1
      KAFKA_AUTO_CREATE_TOPICS_ENABLE: "true"
      KAFKA_NUM_PARTITIONS: 3              # market data topics are keyed by symbol
      KAFKA_LOG_RETENTION_HOURS: 168
    healthcheck:
      test: kafka-topics --bootstrap-server kafka:29092 --list
      interval: 10s
      timeout: 5s
      retries: 10

  kafka-connect:
    image: debezium/connect:2.6         # newer tags are published on quay.io/debezium/connect
    container_name: dp_kafka_connect
    depends_on:
      kafka:           { condition: service_healthy }
      postgres-source: { condition: service_healthy }
    ports: ["8083:8083"]
    environment:
      BOOTSTRAP_SERVERS: kafka:29092
      GROUP_ID: 1
      CONFIG_STORAGE_TOPIC: __connect_configs
      OFFSET_STORAGE_TOPIC: __connect_offsets
      STATUS_STORAGE_TOPIC: __connect_statuses

  airflow:
    build: ./airflow
    container_name: dp_airflow
    depends_on:
      postgres-dw: { condition: service_healthy }
    environment:
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://dw_user:dw_password@postgres-dw:5432/airflow
      # Must be a real key: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
      AIRFLOW__CORE__FERNET_KEY: ${AIRFLOW_FERNET_KEY:?set AIRFLOW_FERNET_KEY in .env}
      AIRFLOW__CORE__LOAD_EXAMPLES: "false"
      AIRFLOW__CORE__MAX_ACTIVE_TASKS_PER_DAG: 2   # each Spark task starts its own JVM
      LAKE_PATH: /data/lake
      LANDING_PATH: /data/landing
      DW_DSN: host=postgres-dw port=5432 dbname=data_warehouse user=dw_user password=dw_password
      DW_HOST: postgres-dw
      DW_PORT: "5432"
      PYTHONPATH: /opt                   # makes `python -m jobs.<name>` work
    volumes:
      - ./airflow/dags:/opt/airflow/dags
      - ./jobs:/opt/jobs
      - ./dbt:/opt/dbt
      # Bind mounts: the SAME directories the host consumer and generators write.
      - ./data/lake:/data/lake
      - ./data/landing:/data/landing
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

`infrastructure/postgres-dw/init.sql` gives Airflow its own database, so its metadata tables do
not mix with the warehouse:

```sql
CREATE DATABASE airflow OWNER dw_user;
```

### `airflow/Dockerfile`

The stock Airflow image has no Java, Spark, or dbt. dbt gets its own virtual environment, because
its pinned dependencies conflict with Airflow's.

```dockerfile
FROM apache/airflow:2.9.1-python3.11
USER root
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
# On Apple silicon the JVM path ends in -arm64; check with `ls /usr/lib/jvm` in the container.
RUN python -m venv /opt/dbt-venv && /opt/dbt-venv/bin/pip install --no-cache-dir "dbt-postgres==1.8.*"
USER airflow
RUN pip install --no-cache-dir "pyspark==3.5.*" "delta-spark==3.2.*" "deltalake>=0.18" \
    "duckdb>=1.0" "apache-airflow-providers-postgres"
```

Python 3.11, not 3.12: PySpark 3.5 is not reliable on 3.12. Keep the host, the image, and CI on
the same minor version.

### `infrastructure/kafka/connectors/debezium-refdata.json`

```json
{
  "name": "refdata-cdc",
  "config": {
    "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
    "database.hostname": "postgres-source",
    "database.port": "5432",
    "database.user": "postgres",
    "database.password": "password",
    "database.dbname": "refdata",
    "topic.prefix": "refdata",
    "plugin.name": "pgoutput",
    "publication.name": "refdata_pub",
    "publication.autocreate.mode": "disabled",
    "slot.name": "refdata_slot",
    "table.include.list": "public.securities,public.security_identifiers,public.corporate_actions,public.index_membership",
    "decimal.handling.mode": "string",
    "snapshot.mode": "initial",
    "tombstones.on.delete": "true"
  }
}
```

- `snapshot.mode=initial` emits every existing row as an `op = "r"` event before streaming
  changes, so the security master needs no separate initial load.
- `decimal.handling.mode=string`: by default Debezium encodes `NUMERIC` as base64 bytes, which
  arrive in Bronze as unreadable strings like `"AeJA"`. Strings keep the exact value.
- Dates still arrive as integers (days since 1970-01-01) and `TIMESTAMPTZ` as ISO-8601 strings.
  Silver converts both (step 4).

## Step 2: Source data

### `infrastructure/postgres-source/init.sql`

```sql
-- btree_gist lets one EXCLUDE constraint mix "=" on text with "&&" on date ranges
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- ── Tables ────────────────────────────────────────────────────────────────
CREATE TABLE securities (
    security_id   BIGINT PRIMARY KEY,            -- internal, never reused
    name          TEXT   NOT NULL,
    asset_class   TEXT   NOT NULL DEFAULT 'equity',
    exchange      TEXT   NOT NULL DEFAULT 'XNAS',
    currency      TEXT   NOT NULL DEFAULT 'USD',
    listed_on     DATE   NOT NULL,
    delisted_on   DATE,
    delist_reason TEXT CHECK (delist_reason IN ('acquired', 'bankruptcy', 'moved_exchange')),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (delisted_on IS NULL OR delisted_on > listed_on),
    CHECK ((delisted_on IS NULL) = (delist_reason IS NULL))
);

-- Two DATE columns instead of a DATERANGE column: Debezium emits ranges as strings such as
-- "[2024-01-01,)", which every consumer would have to parse. The constraint still uses a range.
CREATE TABLE security_identifiers (
    identifier_id BIGSERIAL PRIMARY KEY,
    security_id   BIGINT NOT NULL REFERENCES securities,
    id_type       TEXT   NOT NULL CHECK (id_type IN ('TICKER', 'ISIN', 'FIGI')),
    id_value      TEXT   NOT NULL,
    valid_from    DATE   NOT NULL,
    valid_to      DATE,                          -- exclusive; NULL while current
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (valid_to IS NULL OR valid_to > valid_from),
    -- One identifier value points to at most one security on any date
    EXCLUDE USING gist (id_type WITH =, id_value WITH =, daterange(valid_from, valid_to) WITH &&)
);

CREATE TABLE corporate_actions (
    security_id  BIGINT NOT NULL REFERENCES securities,
    ex_date      DATE   NOT NULL,
    action_type  TEXT   NOT NULL CHECK (action_type IN ('SPLIT', 'CASH_DIV', 'DELIST')),
    ratio        NUMERIC(18,8),   -- SPLIT: new shares per old share (2 for a 2:1 split)
    cash_amount  NUMERIC(18,6),   -- CASH_DIV: per share. DELIST: cash paid per share; NULL = last close
    announced_at TIMESTAMPTZ NOT NULL,           -- when the market learned about it
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (security_id, ex_date, action_type),
    CHECK (action_type <> 'SPLIT' OR ratio > 0),
    CHECK (action_type <> 'CASH_DIV' OR cash_amount >= 0)
);

CREATE TABLE index_membership (
    membership_id BIGSERIAL PRIMARY KEY,
    index_code    TEXT   NOT NULL,
    security_id   BIGINT NOT NULL REFERENCES securities,
    valid_from    DATE   NOT NULL,
    valid_to      DATE,                          -- exclusive; NULL while a member
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    EXCLUDE USING gist (index_code WITH =, security_id WITH =, daterange(valid_from, valid_to) WITH &&)
);

CREATE INDEX idx_identifiers_lookup ON security_identifiers (id_type, id_value, valid_from);
CREATE INDEX idx_actions_ex_date    ON corporate_actions (ex_date);

-- ── updated_at maintenance ────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = now(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_securities  BEFORE UPDATE ON securities           FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_identifiers BEFORE UPDATE ON security_identifiers FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_actions     BEFORE UPDATE ON corporate_actions    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_membership  BEFORE UPDATE ON index_membership     FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Only these four tables are replicated
CREATE PUBLICATION refdata_pub
    FOR TABLE securities, security_identifiers, corporate_actions, index_membership;

-- ── Seed: 500 listings and the planted scenarios ─────────────────────────
INSERT INTO securities (security_id, name, listed_on)
SELECT gs, 'Company ' || gs, DATE '2020-01-02' FROM generate_series(1, 500) AS gs;

-- Every 40th security is acquired for cash at its last close
UPDATE securities SET delisted_on = DATE '2024-04-30', delist_reason = 'acquired'
WHERE security_id % 40 = 0;

UPDATE securities SET name = 'Acme Corp' WHERE security_id = 1;
UPDATE securities SET name = 'Old Company', delisted_on = DATE '2024-03-01',
                      delist_reason = 'bankruptcy' WHERE security_id = 2;
UPDATE securities SET name = 'New Company', listed_on = DATE '2024-05-01' WHERE security_id = 3;

-- Tickers: T0004 ... T0500, valid for the whole listing
INSERT INTO security_identifiers (security_id, id_type, id_value, valid_from, valid_to)
SELECT security_id, 'TICKER', 'T' || lpad(security_id::text, 4, '0'), listed_on, delisted_on
FROM securities WHERE security_id > 3;

INSERT INTO security_identifiers (security_id, id_type, id_value, valid_from, valid_to) VALUES
    (1, 'TICKER', 'ACME',  DATE '2020-01-02', DATE '2024-04-01'),   -- ticker change
    (1, 'TICKER', 'ACMX',  DATE '2024-04-01', NULL),
    (2, 'TICKER', 'OLDCO', DATE '2020-01-02', DATE '2024-03-01'),   -- ends at bankruptcy
    (3, 'TICKER', 'OLDCO', DATE '2024-05-01', NULL);                -- reused by another company

INSERT INTO security_identifiers (security_id, id_type, id_value, valid_from, valid_to)
SELECT security_id, 'ISIN', 'US' || lpad(security_id::text, 9, '0') || '0', listed_on, delisted_on
FROM securities;

-- 2:1 splits, announced a month ahead
INSERT INTO corporate_actions (security_id, ex_date, action_type, ratio, announced_at)
SELECT security_id, DATE '2024-03-15', 'SPLIT', 2, TIMESTAMPTZ '2024-02-15 21:00+00'
FROM securities WHERE security_id % 50 = 4;

-- Dividends on every fifth security while it is listed
INSERT INTO corporate_actions (security_id, ex_date, action_type, cash_amount, announced_at)
SELECT s.security_id, d.ex_date, 'CASH_DIV', 0.25, (d.ex_date - 14)::timestamptz
FROM securities s
CROSS JOIN (VALUES (DATE '2024-02-15'), (DATE '2024-05-15')) AS d(ex_date)
WHERE s.security_id % 5 = 0
  AND d.ex_date > s.listed_on
  AND (s.delisted_on IS NULL OR d.ex_date < s.delisted_on);

-- Delistings carry the cash paid per share: 0 for the bankruptcy, NULL (= last close) for cash deals
INSERT INTO corporate_actions (security_id, ex_date, action_type, cash_amount, announced_at)
SELECT security_id, delisted_on, 'DELIST',
       CASE delist_reason WHEN 'bankruptcy' THEN 0 END,
       (delisted_on - 30)::timestamptz
FROM securities WHERE delisted_on IS NOT NULL;

-- TOP100: securities 1-100 (except the 2024 listing), membership ending at delisting;
-- 91-100 leave and 101-110 join on 2024-04-01
INSERT INTO index_membership (index_code, security_id, valid_from, valid_to)
SELECT 'TOP100', security_id, DATE '2020-01-02',
       CASE WHEN delisted_on IS NOT NULL THEN delisted_on
            WHEN security_id BETWEEN 91 AND 100 THEN DATE '2024-04-01' END
FROM securities WHERE security_id BETWEEN 1 AND 100 AND security_id <> 3;

INSERT INTO index_membership (index_code, security_id, valid_from, valid_to)
SELECT 'TOP100', security_id, DATE '2024-04-01', NULL
FROM securities WHERE security_id BETWEEN 101 AND 110;
```

Try the constraint once by hand. This insert fails, because `OLDCO` already points to security 3
from 2024-05-01:

```sql
INSERT INTO security_identifiers (security_id, id_type, id_value, valid_from)
VALUES (7, 'TICKER', 'OLDCO', DATE '2024-06-01');
-- ERROR: conflicting key value violates exclusion constraint ...
```

### `tools/generate_vendor_files.py`

The vendor sends one delivery per business day: CSV files keyed by ticker, then a `_SUCCESS`
marker with the publication time. The generator reads the security master so that prices drop on
split and dividend ex-dates, as a raw feed does.

```python
#!/usr/bin/env python3
"""Write simulated vendor end-of-day deliveries to <out>/vendor_eod/delivery_date=YYYY-MM-DD/.

Each delivery holds prices.csv, sometimes corrections.csv, and a _SUCCESS marker whose JSON gives
the vendor's publication time and the file list. Prices are raw (unadjusted). The same seed
writes the same files.

Usage: python tools/generate_vendor_files.py --out ./data/landing
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import psycopg2

START, END = date(2024, 1, 2), date(2024, 6, 28)
HEADER = ["ticker", "price_date", "open", "high", "low", "close", "volume"]
Row = list  # [ticker, price_date, open, high, low, close, volume]


def business_days(start: date, end: date) -> list[date]:
    days, d = [], start
    while d <= end:
        if d.weekday() < 5:           # weekdays only; real calendars come from exchange_calendars
            days.append(d)
        d += timedelta(days=1)
    return days


def load_refdata(dsn: str):
    with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("SELECT security_id, listed_on, delisted_on FROM securities ORDER BY 1")
        securities = cur.fetchall()
        cur.execute("SELECT security_id, id_value, valid_from, valid_to "
                    "FROM security_identifiers WHERE id_type = 'TICKER'")
        tickers: dict[int, list] = defaultdict(list)
        for sid, value, valid_from, valid_to in cur.fetchall():
            tickers[sid].append((value, valid_from, valid_to))
        cur.execute("SELECT security_id, ex_date, action_type, ratio, cash_amount "
                    "FROM corporate_actions WHERE action_type IN ('SPLIT', 'CASH_DIV')")
        splits, dividends = {}, {}
        for sid, ex_date, kind, ratio, cash in cur.fetchall():
            if kind == "SPLIT":
                splits[(sid, ex_date)] = float(ratio)
            else:
                dividends[(sid, ex_date)] = float(cash)
    return securities, tickers, splits, dividends


def ticker_on(history: list, d: date) -> str | None:
    for value, valid_from, valid_to in history:
        if valid_from <= d and (valid_to is None or d < valid_to):
            return value
    return None


def simulate(securities, tickers, splits, dividends, rng: random.Random) -> dict[date, list[Row]]:
    last_close = {sid: 20.0 + sid % 200 for sid, _, _ in securities}
    rows: dict[date, list[Row]] = defaultdict(list)
    for d in business_days(START, END):
        for sid, listed_on, delisted_on in securities:
            if d < listed_on or (delisted_on is not None and d >= delisted_on):
                continue
            ticker = ticker_on(tickers[sid], d)
            if ticker is None:
                continue
            # On an ex-date the reference price drops by the split ratio and the dividend.
            # Every ex-date in the seed data is a business day.
            ref = last_close[sid] / splits.get((sid, d), 1.0) - dividends.get((sid, d), 0.0)
            open_ = ref * math.exp(rng.gauss(0, 0.005))
            close = max(ref * math.exp(rng.gauss(0.0003, 0.02)), 0.5)
            high = max(open_, close) * (1 + abs(rng.gauss(0, 0.01)))
            low = min(open_, close) * (1 - abs(rng.gauss(0, 0.01)))
            rows[d].append([ticker, d.isoformat(), round(open_, 4), round(high, 4),
                            round(low, 4), round(close, 4), int(rng.lognormvariate(12, 1))])
            last_close[sid] = close
    return rows


def inject_vendor_mistakes(rows: dict[date, list[Row]]) -> None:
    """Faults a real feed produces. The pipeline must quarantine each one."""
    for row in rows[date(2024, 4, 2)]:
        if row[0] == "ACMX":
            row[0] = "ACME"                                   # stale mapping at the vendor
    rows[date(2024, 1, 10)][0][5] = -1.0                      # negative close
    rows[date(2024, 1, 17)].append(["ZZZZ", "2024-01-17", 10, 10, 10, 10, 100])  # unknown ticker


def corrections(rows: dict[date, list[Row]], rng: random.Random) -> dict[date, list[Row]]:
    """Every tenth delivery restates five closes from two business days earlier."""
    days = business_days(START, END)
    out: dict[date, list[Row]] = {}
    for i, d in enumerate(days):
        if i % 10 != 9:
            continue
        candidates = [r for r in rows[days[i - 2]] if r[5] > 0 and r[0] != "ZZZZ"]
        fixed = []
        for r in rng.sample(candidates, 5):
            close = round(r[5] * 1.02, 4)
            fixed.append([r[0], r[1], r[2], max(r[3], close), r[4], close, r[6]])
        out[d] = fixed
    return out


def _write_csv(path: Path, rows: list[Row]) -> None:
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        writer.writerows(rows)


def write_deliveries(rows, fixes, out_root: Path) -> None:
    for d, day_rows in sorted(rows.items()):
        folder = out_root / "vendor_eod" / f"delivery_date={d.isoformat()}"
        folder.mkdir(parents=True, exist_ok=True)
        files = ["prices.csv"]
        _write_csv(folder / "prices.csv", day_rows)
        if d in fixes:
            _write_csv(folder / "corrections.csv", fixes[d])
            files.append("corrections.csv")
        published = datetime(d.year, d.month, d.day, 22, 0, tzinfo=timezone.utc)
        # The marker is written last. The pipeline waits for it, so it never reads half a delivery.
        (folder / "_SUCCESS").write_text(
            json.dumps({"published_at": published.isoformat(), "files": files}))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dsn", default="postgresql://postgres:password@localhost:5432/refdata")
    parser.add_argument("--out", default="./data/landing")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    securities, tickers, splits, dividends = load_refdata(args.dsn)
    rows = simulate(securities, tickers, splits, dividends, rng)
    inject_vendor_mistakes(rows)
    write_deliveries(rows, corrections(rows, rng), Path(args.out))
    print(f"wrote {len(rows)} deliveries to {args.out}/vendor_eod/")


if __name__ == "__main__":
    main()
```

About 125 deliveries of roughly 490 rows each: small enough to run on a laptop, large enough to
make the gates in step 5 meaningful.

## Step 3: Kafka to Bronze

One consumer process lands every topic. Each topic has its own Bronze folder, so there is still
exactly one writer per Bronze table.

| Topic | Bronze folder | Producer |
|---|---|---|
| `refdata.public.securities` | `bronze/securities_cdc/` | Debezium |
| `refdata.public.security_identifiers` | `bronze/security_identifiers_cdc/` | Debezium |
| `refdata.public.corporate_actions` | `bronze/corporate_actions_cdc/` | Debezium |
| `refdata.public.index_membership` | `bronze/index_membership_cdc/` | Debezium |
| `md.trades` | `bronze/trades/` | `tick_simulator.py` or `cryptofeed_producer.py` |
| `md.quotes` | `bronze/quotes/` | same |

### `streaming/kafka_to_bronze.py`

```python
#!/usr/bin/env python3
"""Kafka → Bronze for Debezium CDC and market data topics.

Bronze keeps the payload as a raw string plus Kafka metadata, so an upstream schema change never
breaks this writer; Silver parses and enforces types. Offsets are committed only after the files
are on disk (at-least-once). File names come from the offsets they hold, so a batch that is read
again after a crash overwrites its own file instead of adding a copy.
"""
from __future__ import annotations

import json
import logging
import os
import signal
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from confluent_kafka import Consumer, KafkaError, KafkaException, Message

logger = logging.getLogger(__name__)

TOPIC_TO_BRONZE = {
    "refdata.public.securities": "securities_cdc",
    "refdata.public.security_identifiers": "security_identifiers_cdc",
    "refdata.public.corporate_actions": "corporate_actions_cdc",
    "refdata.public.index_membership": "index_membership_cdc",
    "md.trades": "trades",
    "md.quotes": "quotes",
}

KAFKA_CONFIG = {
    "bootstrap.servers": os.getenv("KAFKA_BROKERS", "localhost:9092"),
    "group.id": "bronze-writer-v1",
    "auto.offset.reset": "earliest",
    "enable.auto.commit": False,
    "max.poll.interval.ms": 300_000,
    "session.timeout.ms": 30_000,
}
LAKE_PATH = Path(os.getenv("LAKE_PATH", "./data/lake"))
BATCH_SIZE = 1_000

# The same schema for every topic. jobs/common/bronze.py mirrors it for Spark.
BRONZE_SCHEMA = pa.schema([
    ("kafka_topic", pa.string()),
    ("kafka_partition", pa.int32()),
    ("kafka_offset", pa.int64()),
    ("kafka_key", pa.string()),
    ("kafka_ts_ms", pa.int64()),
    ("op", pa.string()),             # CDC only: c=insert, u=update, d=delete, r=snapshot
    ("source_lsn", pa.int64()),      # CDC only: WAL position, the total order of changes
    ("source_ts_ms", pa.int64()),    # CDC only: commit time in the source database
    ("payload", pa.string()),        # CDC: the row as JSON. Market data: the raw message
    ("error", pa.string()),          # set when the message could not be unpacked
    ("ingested_at", pa.timestamp("us", tz="UTC")),
])


def to_record(msg: Message, now: datetime) -> dict | None:
    raw = msg.value()
    if raw is None:
        return None                  # tombstone that follows a Debezium delete
    record = {
        "kafka_topic": msg.topic(),
        "kafka_partition": msg.partition(),
        "kafka_offset": msg.offset(),
        "kafka_key": msg.key().decode("utf-8", "replace") if msg.key() else None,
        "kafka_ts_ms": msg.timestamp()[1],
        "op": None, "source_lsn": None, "source_ts_ms": None, "payload": None, "error": None,
        "ingested_at": now,
    }
    text = raw.decode("utf-8", "replace")
    if not msg.topic().startswith("refdata."):
        record["payload"] = text
        return record
    try:
        envelope = json.loads(text)
        event = envelope.get("payload", envelope)   # JsonConverter with schemas wraps the event
        op = event["op"]
        # Deletes carry the old row in `before` (only the primary key unless the table
        # has REPLICA IDENTITY FULL). Dropping them would keep deleted rows alive in Silver.
        row = event["before"] if op == "d" else event["after"]
        record.update(op=op, source_lsn=event["source"].get("lsn"),
                      source_ts_ms=event["source"].get("ts_ms"), payload=json.dumps(row))
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        # Keep the bad message in Bronze; Silver sends it to quarantine. Never drop silently.
        record.update(payload=text, error=f"{type(e).__name__}: {e}")
    return record


def write_batch(records: list[dict]) -> None:
    groups: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for r in records:
        groups[(r["kafka_topic"], r["kafka_partition"])].append(r)

    for (topic, partition), rows in groups.items():
        rows.sort(key=lambda r: r["kafka_offset"])
        day = rows[0]["ingested_at"].strftime("%Y-%m-%d")
        out_dir = LAKE_PATH / "bronze" / TOPIC_TO_BRONZE[topic] / f"ingest_date={day}"
        out_dir.mkdir(parents=True, exist_ok=True)
        first, last = rows[0]["kafka_offset"], rows[-1]["kafka_offset"]
        name = f"{topic}-p{partition}-{first:012d}-{last:012d}.parquet"
        tmp = out_dir / f".{name}.tmp"   # Spark ignores names that start with "." or "_"
        pq.write_table(pa.Table.from_pylist(rows, schema=BRONZE_SCHEMA), tmp, compression="zstd")
        os.replace(tmp, out_dir / name)  # atomic rename: readers never see half a file
        logger.info("bronze_written topic=%s partition=%d offsets=%d-%d rows=%d",
                    topic, partition, first, last, len(rows))


class BronzeWriter:
    def __init__(self) -> None:
        self._consumer = Consumer(KAFKA_CONFIG)
        self._consumer.subscribe(
            list(TOPIC_TO_BRONZE),
            on_assign=lambda c, p: logger.info("assigned %s", [(x.topic, x.partition) for x in p]),
            # No commit on revoke: close() also fires it, and a bare commit() would mark
            # a batch whose Bronze write failed as consumed. run() commits after each write.
            on_revoke=lambda c, p: logger.info("revoked %s", [(x.topic, x.partition) for x in p]),
        )
        self._running = True
        signal.signal(signal.SIGTERM, self._stop)
        signal.signal(signal.SIGINT, self._stop)

    def _stop(self, *_: object) -> None:
        logger.info("shutdown_signal_received")
        self._running = False

    def run(self) -> None:
        try:
            while self._running:
                messages = self._consumer.consume(num_messages=BATCH_SIZE, timeout=2.0)
                if not messages:
                    continue
                for m in messages:
                    if m.error() and m.error().code() != KafkaError._PARTITION_EOF:
                        raise KafkaException(m.error())
                now = datetime.now(timezone.utc)
                records = [r for m in messages if not m.error() if (r := to_record(m, now))]
                write_batch(records)
                self._consumer.commit(asynchronous=False)   # only after the files exist
        finally:
            self._consumer.close()
            logger.info("bronze_writer_stopped")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    BronzeWriter().run()
```

The offset-based file name makes a replay idempotent only when the replayed batch has the same
boundaries. After a crash the next `consume()` can return a different number of messages, giving
overlapping files with different names. Silver deduplicates on natural keys, so overlap is
harmless.

### `tools/tick_simulator.py`

```python
#!/usr/bin/env python3
"""Publish simulated trades and quotes to Kafka, keyed by symbol.

Injects the faults Silver must handle: duplicate trades, zero prices, crossed quotes, and trades
that arrive two minutes late. Symbols are tickers from the security master.

Usage: python tools/tick_simulator.py --rate 200 --seconds 600
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import time

from confluent_kafka import Producer

SYMBOLS = [f"T{i:04d}" for i in range(5, 25)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rate", type=float, default=200, help="quotes per second")
    parser.add_argument("--seconds", type=int, default=600)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    producer = Producer({
        "bootstrap.servers": os.getenv("KAFKA_BROKERS", "localhost:9092"),
        # Idempotence drops the producer's own retries; the resends below are deliberate.
        "enable.idempotence": True,
        "linger.ms": 20,
    })
    mid = {s: 50.0 + i for i, s in enumerate(SYMBOLS)}
    seq = dict.fromkeys(SYMBOLS, 0)
    trade_no = dict.fromkeys(SYMBOLS, 0)

    def send(topic: str, msg: dict) -> None:
        producer.produce(topic, key=msg["symbol"], value=json.dumps(msg))

    end = time.time() + args.seconds
    while time.time() < end:
        s = rng.choice(SYMBOLS)
        now_us = time.time_ns() // 1_000
        mid[s] *= math.exp(rng.gauss(0, 0.0005))
        half_spread = mid[s] * rng.uniform(0.0002, 0.001)
        bid, ask = round(mid[s] - half_spread, 4), round(mid[s] + half_spread, 4)
        seq[s] += 1
        quote = {"venue": "SIM", "symbol": s, "seq": seq[s], "ts_us": now_us,
                 "bid": bid, "bid_size": rng.randint(1, 50) * 100,
                 "ask": ask, "ask_size": rng.randint(1, 50) * 100}
        if rng.random() < 0.005:
            quote["bid"], quote["ask"] = ask, bid                    # crossed quote
        send("md.quotes", quote)

        if rng.random() < 0.3:
            trade_no[s] += 1
            side = rng.choice(["buy", "sell"])
            trade = {"venue": "SIM", "symbol": s, "trade_id": f"{s}-{trade_no[s]}",
                     "ts_us": now_us + 1,                             # 1 µs after the quote it hit
                     "price": ask if side == "buy" else bid,
                     "size": rng.randint(1, 10) * 100, "side": side}
            if rng.random() < 0.01:
                trade["ts_us"] -= 120_000_000                         # arrives two minutes late
            if rng.random() < 0.002:
                trade["price"] = 0.0                                  # bad tick
            send("md.trades", trade)
            if rng.random() < 0.01:
                send("md.trades", trade)                              # venue resend: duplicate

        producer.poll(0)
        time.sleep(1 / args.rate)
    producer.flush()


if __name__ == "__main__":
    main()
```

### `streaming/cryptofeed_producer.py` (optional, real data)

The same message shapes from live Coinbase trades and top-of-book, through
[cryptofeed](https://github.com/bmoscon/cryptofeed). Needs network access and
`uv sync --extra crypto`. cryptofeed's callback API changes between releases, so check the
attribute names against the version you install.

```python
"""Real crypto trades and quotes → md.trades / md.quotes, in tick_simulator.py's message shapes."""
import json
import os

from confluent_kafka import Producer
from cryptofeed import FeedHandler
from cryptofeed.defines import TICKER, TRADES
from cryptofeed.exchanges import Coinbase

producer = Producer({"bootstrap.servers": os.getenv("KAFKA_BROKERS", "localhost:9092"),
                     "enable.idempotence": True})


def _send(topic: str, msg: dict) -> None:
    producer.produce(topic, key=msg["symbol"], value=json.dumps(msg))
    producer.poll(0)


async def on_trade(t, receipt_ts: float) -> None:
    _send("md.trades", {"venue": t.exchange, "symbol": t.symbol, "trade_id": str(t.id),
                        "ts_us": int((t.timestamp or receipt_ts) * 1e6),
                        "price": float(t.price), "size": float(t.amount), "side": t.side})


async def on_ticker(tk, receipt_ts: float) -> None:
    # The ticker channel has no sequence number. Receipt time in nanoseconds stays unique across
    # restarts; a per-process counter would restart at 1 and collide with stored quotes.
    _send("md.quotes", {"venue": tk.exchange, "symbol": tk.symbol, "seq": int(receipt_ts * 1e9),
                        "ts_us": int((tk.timestamp or receipt_ts) * 1e6),
                        "bid": float(tk.bid), "bid_size": None,
                        "ask": float(tk.ask), "ask_size": None})


if __name__ == "__main__":
    fh = FeedHandler()
    fh.add_feed(Coinbase(symbols=["BTC-USD", "ETH-USD"], channels=[TRADES, TICKER],
                         callbacks={TRADES: on_trade, TICKER: on_ticker}))
    try:
        fh.run()
    finally:
        producer.flush()
```

Crypto symbols are not in the security master. Mapping venue symbols to `security_id` is one of
the extensions at the end.

## Step 4: Bronze to Silver (PySpark and Delta Lake)

Run every job as `python -m jobs.<name>`, not `spark-submit`. `configure_spark_with_delta_pip`
adds the Delta jars through `spark.jars.packages` while the session is created. Under
`spark-submit` the JVM is already running by then, so the setting is ignored and the first
`format("delta")` fails with a class-not-found error.

### `jobs/common/spark.py`

```python
from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession


def create_spark(app_name: str) -> SparkSession:
    builder = (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog",
                "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        # Dates derived from timestamps (trade_date, quote_date) must not depend on the host.
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "8")   # small data locally; tune for a cluster
        .config("spark.driver.memory", "2g")
    )
    return configure_spark_with_delta_pip(builder).getOrCreate()
```

### `jobs/common/bronze.py`

```python
from collections.abc import Callable

from pyspark.sql import Column, DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (DateType, IntegerType, LongType, StringType, StructField,
                               StructType, TimestampType)

# Mirrors BRONZE_SCHEMA in streaming/kafka_to_bronze.py
BRONZE_SCHEMA = StructType([
    StructField("kafka_topic", StringType()),
    StructField("kafka_partition", IntegerType()),
    StructField("kafka_offset", LongType()),
    StructField("kafka_key", StringType()),
    StructField("kafka_ts_ms", LongType()),
    StructField("op", StringType()),
    StructField("source_lsn", LongType()),
    StructField("source_ts_ms", LongType()),
    StructField("payload", StringType()),
    StructField("error", StringType()),
    StructField("ingested_at", TimestampType()),
    StructField("ingest_date", DateType()),   # partition column, filled in from the path
])


def read_bronze_stream(spark: SparkSession, lake: str, folder: str) -> DataFrame:
    """Incremental read: the checkpoint remembers which Bronze files were already processed."""
    return (spark.readStream.schema(BRONZE_SCHEMA)
            .option("maxFilesPerTrigger", 200)
            .parquet(f"{lake}/bronze/{folder}"))


def run_available_now(df: DataFrame, process: Callable[[DataFrame, int], None],
                      checkpoint: str) -> None:
    """Process every file that exists now, in micro-batches, then stop. Runs as a batch job
    from Airflow but keeps Structured Streaming's file tracking and its retry semantics."""
    query = (df.writeStream.foreachBatch(process)
             .option("checkpointLocation", checkpoint)
             .trigger(availableNow=True)
             .start())
    query.awaitTermination()


def null_safe(condition: Column) -> Column:
    """NULL becomes False. Without this, filter(ok) and filter(~ok) both drop rows where ok
    is NULL, and those rows vanish instead of going to quarantine."""
    return F.coalesce(condition, F.lit(False))


def write_quarantine(df: DataFrame, path: str) -> None:
    """Overwrite, keyed by batch: a retried batch replaces its own quarantine output."""
    if df.limit(1).count():
        df.write.mode("overwrite").parquet(path)
```

### `jobs/cdc_to_silver.py`

```python
"""Bronze CDC events → Silver Delta table, one source table per run.

Reads new Bronze files incrementally, keeps the newest event per primary key by WAL position,
and MERGEs it into Silver. Deletes become is_deleted markers. foreachBatch is at-least-once;
the LSN guard makes a replayed batch a no-op.

Usage: python -m jobs.cdc_to_silver --table security_identifiers --lake-path /data/lake
"""
from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from pathlib import Path

from delta.tables import DeltaTable
from pyspark.sql import Column, DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from jobs.common.bronze import null_safe, read_bronze_stream, run_available_now, write_quarantine
from jobs.common.spark import create_spark

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TableSpec:
    keys: tuple[str, ...]
    columns: tuple[tuple[str, str], ...]   # (name, Silver type), keys included


TABLES: dict[str, TableSpec] = {
    "securities": TableSpec(
        keys=("security_id",),
        columns=(("security_id", "bigint"), ("name", "string"), ("asset_class", "string"),
                 ("exchange", "string"), ("currency", "string"), ("listed_on", "date"),
                 ("delisted_on", "date"), ("delist_reason", "string"),
                 ("updated_at", "timestamp"))),
    "security_identifiers": TableSpec(
        keys=("identifier_id",),
        columns=(("identifier_id", "bigint"), ("security_id", "bigint"), ("id_type", "string"),
                 ("id_value", "string"), ("valid_from", "date"), ("valid_to", "date"),
                 ("updated_at", "timestamp"))),
    "corporate_actions": TableSpec(
        keys=("security_id", "ex_date", "action_type"),
        columns=(("security_id", "bigint"), ("ex_date", "date"), ("action_type", "string"),
                 ("ratio", "decimal(18,8)"), ("cash_amount", "decimal(18,6)"),
                 ("announced_at", "timestamp"), ("updated_at", "timestamp"))),
    "index_membership": TableSpec(
        keys=("membership_id",),
        columns=(("membership_id", "bigint"), ("index_code", "string"), ("security_id", "bigint"),
                 ("valid_from", "date"), ("valid_to", "date"), ("updated_at", "timestamp"))),
}

META_COLUMNS = ("is_deleted", "_source_lsn", "_source_ts", "_kafka_offset", "_silver_at")


def _json_type(silver_type: str) -> str:
    """How Debezium's JSON converter encodes each type (decimal.handling.mode=string)."""
    if silver_type == "date":
        return "int"                 # days since 1970-01-01
    if silver_type == "timestamp" or silver_type.startswith("decimal"):
        return "string"              # TIMESTAMPTZ as ISO-8601; NUMERIC as an exact string
    return silver_type


def _to_silver(col: Column, silver_type: str) -> Column:
    if silver_type == "date":
        return F.date_from_unix_date(col)
    if silver_type == "timestamp":
        return F.to_timestamp(col)
    return col.cast(silver_type)


def parse_cdc(bronze: DataFrame, spec: TableSpec) -> tuple[DataFrame, DataFrame]:
    """Return (typed rows, rejects)."""
    ddl = ", ".join(f"`{name}` {_json_type(t)}" for name, t in spec.columns)
    parsed = bronze.withColumn("r", F.from_json("payload", ddl))
    has_keys = F.lit(True)
    for k in spec.keys:
        has_keys = has_keys & F.col(f"r.{k}").isNotNull()
    is_ok = null_safe(F.col("error").isNull() & F.col("op").isin("c", "u", "d", "r")
                      & F.col("source_lsn").isNotNull() & has_keys)

    rejects = parsed.filter(~is_ok).select(
        "kafka_topic", "kafka_partition", "kafka_offset", "op", "payload", "error",
        F.current_timestamp().alias("_quarantined_at"))
    rows = parsed.filter(is_ok).select(
        *[_to_silver(F.col(f"r.{name}"), t).alias(name) for name, t in spec.columns],
        (F.col("op") == "d").alias("is_deleted"),
        F.col("source_lsn").alias("_source_lsn"),
        F.timestamp_millis("source_ts_ms").alias("_source_ts"),
        F.col("kafka_offset").alias("_kafka_offset"),
        F.current_timestamp().alias("_silver_at"),
    )
    return rows, rejects


def latest_per_key(rows: DataFrame, keys: tuple[str, ...]) -> DataFrame:
    """The WAL position orders changes; updated_at does not (clocks and triggers lie)."""
    w = Window.partitionBy(*keys).orderBy(F.col("_source_lsn").desc(),
                                          F.col("_kafka_offset").desc())
    return rows.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").drop("_rn")


def merge_cdc(spark: SparkSession, rows: DataFrame, spec: TableSpec, silver_path: str) -> None:
    latest = latest_per_key(rows, spec.keys)
    if not DeltaTable.isDeltaTable(spark, silver_path):
        latest.write.format("delta").save(silver_path)
        return

    on = " AND ".join(f"t.{k} = s.{k}" for k in spec.keys)
    newer = "s._source_lsn > t._source_lsn"
    non_keys = [name for name, _ in spec.columns if name not in spec.keys]
    delete_set = {c: f"s.{c}" for c in META_COLUMNS}   # keep the last known values for history
    update_set = {**{c: f"s.{c}" for c in non_keys}, **delete_set}
    (
        DeltaTable.forPath(spark, silver_path).alias("t")
        .merge(latest.alias("s"), on)
        .whenMatchedUpdate(condition=f"s.is_deleted AND {newer}", set=delete_set)
        .whenMatchedUpdate(condition=f"NOT s.is_deleted AND {newer}", set=update_set)
        # Delete markers are inserted too: a late replay of an older insert then meets the
        # marker, loses the LSN comparison, and cannot bring the row back.
        .whenNotMatchedInsertAll()
        .execute()
    )


def run(table: str, lake: str) -> None:
    spec = TABLES[table]
    if not (Path(lake) / "bronze" / f"{table}_cdc").exists():
        logger.warning("no_bronze_yet table=%s", table)
        return
    spark = create_spark(f"cdc-to-silver-{table}")
    silver = f"{lake}/silver/{table}"

    def process(batch: DataFrame, batch_id: int) -> None:
        batch.persist()
        rows, rejects = parse_cdc(batch, spec)
        write_quarantine(rejects, f"{lake}/quarantine/{table}/batch_id={batch_id}")
        merge_cdc(batch.sparkSession, rows, spec, silver)
        batch.unpersist()
        logger.info("cdc_batch_merged table=%s batch_id=%d", table, batch_id)

    try:
        run_available_now(read_bronze_stream(spark, lake, f"{table}_cdc"), process,
                          f"{lake}/_checkpoints/silver_{table}")
    finally:
        spark.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--table", required=True, choices=sorted(TABLES))
    parser.add_argument("--lake-path", default="/data/lake")
    args = parser.parse_args()
    run(args.table, args.lake_path)
```

Silver reference tables hold the current state with validity ranges. That is right for
valid-time questions ("which security was `OLDCO` on 2024-02-15?"). It cannot answer "which
mapping did we believe on 2024-02-15?" if someone later corrects a range. Pillar 11 section 7
gives the mapping table system-time columns for that; it is an extension below.

### `jobs/land_vendor_eod.py`

```python
"""Landing → Bronze for vendor deliveries. Partition replace: a rerun rewrites the folder.

Bronze keeps the vendor's text exactly (every column a string) plus file metadata, so a parser
fix can be replayed over old deliveries.

Usage: python -m jobs.land_vendor_eod --delivery-date 2024-03-15
       python -m jobs.land_vendor_eod --start 2024-01-01 --end 2024-06-30
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import logging
import shutil
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)
VENDOR_COLUMNS = ["ticker", "price_date", "open", "high", "low", "close", "volume"]


def land(landing: Path, lake: Path, delivery_date: str) -> dict:
    src = landing / "vendor_eod" / f"delivery_date={delivery_date}"
    marker = json.loads((src / "_SUCCESS").read_text())
    available_at = pd.Timestamp(marker["published_at"])        # the vendor's publication time
    out = lake / "bronze" / "vendor_eod" / f"delivery_date={delivery_date}"
    tmp = out.parent / f"_tmp_{out.name}"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)

    rows = 0
    for file_seq, name in enumerate(marker["files"]):
        raw = (src / name).read_bytes()
        df = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
        missing = set(VENDOR_COLUMNS) - set(df.columns)
        if missing:                                           # fail loudly on schema drift
            raise ValueError(f"{name}: missing columns {sorted(missing)}")
        df["_vendor_file"] = name
        df["_file_seq"] = file_seq                            # later files win within a delivery
        df["_row_number"] = range(1, len(df) + 1)
        df["_file_sha256"] = hashlib.sha256(raw).hexdigest()
        df["_delivery_date"] = delivery_date
        df["available_at"] = available_at
        df["_ingested_at"] = pd.Timestamp.now(tz="UTC")
        # Spark 3.5 cannot read nanosecond Parquet timestamps, pandas' default.
        df.to_parquet(tmp / f"{Path(name).stem}.parquet", index=False,
                      coerce_timestamps="us", allow_truncated_timestamps=True)
        rows += len(df)

    shutil.rmtree(out, ignore_errors=True)
    tmp.rename(out)
    return {"delivery_date": delivery_date, "files": len(marker["files"]), "rows": rows}


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--delivery-date")
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--landing-path", default="/data/landing")
    parser.add_argument("--lake-path", default="/data/lake")
    args = parser.parse_args()

    if args.delivery_date:
        dates = [args.delivery_date]
    else:
        start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
        dates = [(start + timedelta(days=i)).isoformat() for i in range((end - start).days + 1)]
    for d in dates:
        if (Path(args.landing_path) / "vendor_eod" / f"delivery_date={d}" / "_SUCCESS").exists():
            logger.info("landed %s", land(Path(args.landing_path), Path(args.lake_path), d))


if __name__ == "__main__":
    main()
```

### `jobs/eod_prices_to_silver.py`

```python
"""Bronze vendor prices → Silver price versions (append-only).

For one delivery: type and validate the vendor rows, resolve each ticker to a security_id with
the identifier valid on the row's own price_date, keep the last row per key within the delivery,
and append a version only when the values differ from the latest known version.

Silver never updates or deletes a version. Each version carries
  available_at  when the vendor published it (from the delivery's _SUCCESS marker)
  recorded_at   when this job wrote it

Usage: python -m jobs.eod_prices_to_silver --delivery-date 2024-03-15
       python -m jobs.eod_prices_to_silver --start 2024-01-01 --end 2024-06-30   # in date order
"""
from __future__ import annotations

import argparse
import logging
from datetime import date, timedelta
from pathlib import Path

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from jobs.common.spark import create_spark

logger = logging.getLogger(__name__)

PRICE_KEY = ["security_id", "price_date"]
PRICE_TYPE = "decimal(18,6)"
VALUE_COLUMNS = ["open", "high", "low", "close", "volume"]


def type_and_validate(bronze: DataFrame) -> tuple[DataFrame, DataFrame]:
    typed = bronze.select(
        F.upper(F.trim("ticker")).alias("vendor_ticker"),
        F.to_date("price_date").alias("price_date"),     # unparseable → NULL (ANSI mode off)
        *[F.col(c).cast(PRICE_TYPE).alias(c) for c in ("open", "high", "low", "close")],
        F.col("volume").cast("bigint").alias("volume"),
        "_vendor_file", "_file_seq", "_row_number",
        F.to_date("_delivery_date").alias("_delivery_date"),
        "available_at",
    )
    any_null = F.lit(False)
    for c in VALUE_COLUMNS:
        any_null = any_null | F.col(c).isNull()
    reason = (
        F.when(F.col("vendor_ticker").isNull() | (F.col("vendor_ticker") == ""), "missing_ticker")
        .when(F.col("price_date").isNull(), "bad_price_date")
        .when(any_null, "bad_number")
        .when(F.least("open", "high", "low", "close") <= 0, "non_positive_price")
        .when((F.col("high") < F.greatest("open", "close"))
              | (F.col("low") > F.least("open", "close")), "inconsistent_ohlc")
        .when(F.col("volume") < 0, "negative_volume")
    )
    typed = typed.withColumn("_reject_reason", reason)
    valid = typed.filter(F.col("_reject_reason").isNull()).drop("_reject_reason")
    return valid, typed.filter(F.col("_reject_reason").isNotNull())


def resolve_securities(prices: DataFrame, identifiers: DataFrame) -> tuple[DataFrame, DataFrame]:
    """Map vendor tickers to security_id using the identifier valid on each row's price_date."""
    tickers = (identifiers.filter((F.col("id_type") == "TICKER") & ~F.col("is_deleted"))
               .select(F.col("id_value").alias("_ticker"), "security_id",
                       F.col("valid_from").alias("_valid_from"),
                       F.col("valid_to").alias("_valid_to")))
    joined = prices.join(
        tickers,
        (F.col("vendor_ticker") == F.col("_ticker"))
        & (F.col("price_date") >= F.col("_valid_from"))
        & (F.col("_valid_to").isNull() | (F.col("price_date") < F.col("_valid_to"))),
        "left",
    )
    per_row = Window.partitionBy("_vendor_file", "_row_number")
    joined = joined.withColumn("_matches", F.count("security_id").over(per_row))
    helper = ["_ticker", "_valid_from", "_valid_to", "_matches"]

    resolved = joined.filter(F.col("_matches") == 1).drop(*helper)
    unresolved = (
        joined.filter(F.col("_matches") != 1)
        .withColumn("_reject_reason", F.when(F.col("_matches") == 0, "unmapped_ticker")
                                       .otherwise("ambiguous_ticker"))
        .drop("security_id", *helper)
        .dropDuplicates(["_vendor_file", "_row_number"])
    )
    return resolved, unresolved


def latest_in_delivery(resolved: DataFrame) -> DataFrame:
    w = Window.partitionBy(*PRICE_KEY).orderBy(F.col("_file_seq").desc(),
                                               F.col("_row_number").desc())
    return resolved.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").drop("_rn")


def to_versions(rows: DataFrame) -> DataFrame:
    return rows.select(
        "security_id", "price_date", *VALUE_COLUMNS,
        F.sha2(F.concat_ws("|", *[F.col(c).cast("string") for c in VALUE_COLUMNS]), 256)
         .alias("row_hash"),
        "available_at",
        F.current_timestamp().alias("recorded_at"),
        "vendor_ticker",
        "_vendor_file",
        "_delivery_date",
    )


def latest_versions(versions: DataFrame) -> DataFrame:
    """The current value per key: newest publication first, our newest write breaks ties."""
    w = Window.partitionBy(*PRICE_KEY).orderBy(F.col("available_at").desc(),
                                               F.col("recorded_at").desc())
    return versions.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").drop("_rn")


def append_versions(spark: SparkSession, versions: DataFrame, silver_path: str) -> None:
    if not DeltaTable.isDeltaTable(spark, silver_path):
        versions.write.format("delta").save(silver_path)
        return
    # Skip values identical to the latest version (a vendor resending unchanged rows).
    current = latest_versions(spark.read.format("delta").load(silver_path))
    changed = versions.join(current.select(*PRICE_KEY, "row_hash"),
                            on=[*PRICE_KEY, "row_hash"], how="left_anti")
    # Insert-only merge: replaying a delivery matches its own versions and adds nothing,
    # even after a later correction has become the latest version.
    (
        DeltaTable.forPath(spark, silver_path).alias("t")
        .merge(changed.alias("s"),
               "t.security_id = s.security_id AND t.price_date = s.price_date "
               "AND t.available_at = s.available_at AND t.row_hash = s.row_hash")
        .whenNotMatchedInsertAll()
        .execute()
    )


def process_delivery(spark: SparkSession, bronze: DataFrame, identifiers: DataFrame,
                     silver_path: str, quarantine_path: str) -> dict[str, int]:
    valid, invalid = type_and_validate(bronze)
    resolved, unresolved = resolve_securities(valid, identifiers)
    rejects = invalid.unionByName(unresolved)
    # Always overwrite, even when empty, so a rerun after a fix clears the old quarantine.
    rejects.write.mode("overwrite").parquet(quarantine_path)
    append_versions(spark, to_versions(latest_in_delivery(resolved)), silver_path)
    return {"bronze_rows": bronze.count(), "quarantined": rejects.count()}


def run(lake: str, dates: list[str]) -> None:
    spark = create_spark("eod-prices-to-silver")
    try:
        identifiers = spark.read.format("delta").load(f"{lake}/silver/security_identifiers")
        for d in dates:                                   # date order matters for history
            bronze_dir = Path(lake) / "bronze" / "vendor_eod" / f"delivery_date={d}"
            if not bronze_dir.exists():
                continue
            stats = process_delivery(
                spark, spark.read.parquet(str(bronze_dir)), identifiers,
                f"{lake}/silver/eod_prices", f"{lake}/quarantine/vendor_eod/delivery_date={d}")
            logger.info("delivery_processed date=%s %s", d, stats)
    finally:
        spark.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--delivery-date")
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--lake-path", default="/data/lake")
    args = parser.parse_args()
    if args.delivery_date:
        dates = [args.delivery_date]
    else:
        start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
        dates = [(start + timedelta(days=i)).isoformat() for i in range((end - start).days + 1)]
    run(args.lake_path, dates)
```

How `available_at` and `recorded_at` behave in each case:

| Event | New version? | `available_at` | `recorded_at` |
|---|---|---|---|
| First delivery of a price | Yes | Vendor publication time | Now |
| The same delivery reprocessed | No (merge matches) | | |
| Vendor restatement in a later delivery | Yes | The restatement's publication time | Now |
| Vendor resends an unchanged value | No (hash equals the latest) | | |
| We fix our own parser and replay the old delivery | Yes, if the values change | Unchanged: the market knew the right number then | Now |

The last row is why a backtest reads "as computable" (it gets the fix) while an audit reads "as
recorded" (it sees what production held). Step 7 implements both.

### `jobs/ticks_to_silver.py`

```python
"""Bronze trades and quotes → Silver trades, quotes, and 1-minute bars.

Bronze is partitioned by ingest date; Silver by event date. A trade that arrives late is merged
into its own trade_date, and the bars for every trade_date touched by a batch are rebuilt, so
late data corrects the bars instead of being dropped by a watermark.

Usage: python -m jobs.ticks_to_silver --lake-path /data/lake
"""
from __future__ import annotations

import argparse
import logging
from datetime import date
from pathlib import Path

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from jobs.common.bronze import null_safe, read_bronze_stream, run_available_now, write_quarantine
from jobs.common.spark import create_spark

logger = logging.getLogger(__name__)

TRADE_DDL = ("venue STRING, symbol STRING, trade_id STRING, ts_us BIGINT, price DOUBLE, "
             "size DOUBLE, side STRING")
QUOTE_DDL = ("venue STRING, symbol STRING, seq BIGINT, ts_us BIGINT, bid DOUBLE, "
             "bid_size DOUBLE, ask DOUBLE, ask_size DOUBLE")
TRADE_KEY = ["trade_date", "venue", "symbol", "trade_id"]
QUOTE_KEY = ["quote_date", "venue", "symbol", "seq"]
MAX_CLOCK_SKEW = "INTERVAL 1 MINUTE"   # a string: building a Column needs an active session
BRONZE_META = ["payload", "ingested_at", "kafka_partition", "kafka_offset"]


def _parse(bronze: DataFrame, ddl: str) -> DataFrame:
    return (bronze.select(F.from_json("payload", ddl).alias("m"), *BRONZE_META)
            .select("m.*", *BRONZE_META)
            .withColumn("ts", F.timestamp_micros("ts_us")))


def parse_trades(bronze: DataFrame) -> tuple[DataFrame, DataFrame]:
    df = _parse(bronze, TRADE_DDL).withColumn("trade_date", F.to_date("ts"))
    ok = null_safe(
        F.col("venue").isNotNull() & F.col("symbol").isNotNull() & F.col("trade_id").isNotNull()
        & (F.col("price") > 0) & (F.col("size") > 0) & F.col("side").isin("buy", "sell")
        & (F.col("ts") <= F.col("ingested_at") + F.expr(MAX_CLOCK_SKEW)))    # not from the future
    good = (df.filter(ok).dropDuplicates(TRADE_KEY)
            .drop("payload", "kafka_partition", "kafka_offset"))
    return good, df.filter(~ok).select(*BRONZE_META)


def parse_quotes(bronze: DataFrame) -> tuple[DataFrame, DataFrame]:
    df = _parse(bronze, QUOTE_DDL).withColumn("quote_date", F.to_date("ts"))
    ok = null_safe(
        F.col("venue").isNotNull() & F.col("symbol").isNotNull() & F.col("seq").isNotNull()
        & (F.col("bid") > 0) & (F.col("ask") > 0)
        & (F.col("bid") <= F.col("ask"))                              # crossed quotes are bad
        & (F.col("ts") <= F.col("ingested_at") + F.expr(MAX_CLOCK_SKEW)))
    good = (df.filter(ok).dropDuplicates(QUOTE_KEY)
            .drop("payload", "kafka_partition", "kafka_offset"))
    return good, df.filter(~ok).select(*BRONZE_META)


def _date_list(dates: list[date]) -> str:
    return ", ".join(f"DATE'{d.isoformat()}'" for d in dates)


def insert_new(spark: SparkSession, df: DataFrame, path: str, key: list[str],
               partition_col: str, dates: list[date]) -> None:
    """Insert rows whose key is not in Silver yet; duplicates and replays add nothing."""
    if not DeltaTable.isDeltaTable(spark, path):
        df.write.format("delta").partitionBy(partition_col).save(path)
        return
    on = " AND ".join(f"t.{k} = s.{k}" for k in key)
    # A literal partition filter lets Delta skip files. Joining on the column alone does not.
    on += f" AND t.{partition_col} IN ({_date_list(dates)})"
    (DeltaTable.forPath(spark, path).alias("t").merge(df.alias("s"), on)
     .whenNotMatchedInsertAll().execute())


def rebuild_bars(spark: SparkSession, trades_path: str, bars_path: str, dates: list[date]) -> None:
    """Recompute 1-minute OHLCV for whole days. Overwriting a day is idempotent."""
    if not dates:
        return
    where = f"trade_date IN ({_date_list(dates)})"
    trades = spark.read.format("delta").load(trades_path).where(where)
    # min/max of a struct compares field by field: (ts, trade_id) gives a deterministic
    # first and last trade even when two trades share a timestamp.
    first = F.min(F.struct("ts", "trade_id", "price")).getField("price")
    last = F.max(F.struct("ts", "trade_id", "price")).getField("price")
    bars = (
        trades.groupBy("trade_date", "venue", "symbol", F.window("ts", "1 minute").alias("w"))
        .agg(first.alias("open"), F.max("price").alias("high"), F.min("price").alias("low"),
             last.alias("close"), F.sum("size").alias("volume"),
             (F.sum(F.col("price") * F.col("size")) / F.sum("size")).alias("vwap"),
             F.count("*").alias("trade_count"))
        .select("trade_date", "venue", "symbol", F.col("w.start").alias("bar_start"),
                "open", "high", "low", "close", "volume", "vwap", "trade_count")
    )
    writer = bars.write.format("delta").mode("overwrite")
    if DeltaTable.isDeltaTable(spark, bars_path):
        writer = writer.option("replaceWhere", where)
    else:
        writer = writer.partitionBy("trade_date")
    writer.save(bars_path)


def run(lake: str) -> None:
    spark = create_spark("ticks-to-silver")

    def process_trades(batch: DataFrame, batch_id: int) -> None:
        good, bad = parse_trades(batch)
        good.persist()
        write_quarantine(bad, f"{lake}/quarantine/trades/batch_id={batch_id}")
        dates = [r.trade_date for r in good.select("trade_date").distinct().collect()]
        if dates:
            insert_new(batch.sparkSession, good, f"{lake}/silver/trades", TRADE_KEY,
                       "trade_date", dates)
            rebuild_bars(batch.sparkSession, f"{lake}/silver/trades", f"{lake}/silver/bars_1m",
                         dates)
        good.unpersist()

    def process_quotes(batch: DataFrame, batch_id: int) -> None:
        good, bad = parse_quotes(batch)
        good.persist()
        write_quarantine(bad, f"{lake}/quarantine/quotes/batch_id={batch_id}")
        dates = [r.quote_date for r in good.select("quote_date").distinct().collect()]
        if dates:
            insert_new(batch.sparkSession, good, f"{lake}/silver/quotes", QUOTE_KEY,
                       "quote_date", dates)
        good.unpersist()

    try:
        for folder, process in (("quotes", process_quotes), ("trades", process_trades)):
            if (Path(lake) / "bronze" / folder).exists():
                run_available_now(read_bronze_stream(spark, lake, folder), process,
                                  f"{lake}/_checkpoints/silver_{folder}")
    finally:
        spark.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--lake-path", default="/data/lake")
    run(parser.parse_args().lake_path)
```

Pillar 7 builds bars with a streaming watermark, which drops trades that arrive after it. This
job trades latency for completeness: bars are only as fresh as the last micro-batch, but a late
trade always lands in the right bar. Know both designs and when each fits.

## Step 5: Airflow DAGs

| DAG | Schedule | Does |
|---|---|---|
| `refdata_and_ticks_microbatch` | Every 15 minutes, no catchup | CDC → Silver for the four reference tables, checks, ticks → Silver |
| `vendor_eod_daily` | `@daily`, catchup over the simulated period | Business-day check, wait for `_SUCCESS`, land, Silver versions, coverage and quarantine gates |
| `gold_dbt` | When `vendor_eod_daily` updates the prices dataset | Copy Silver to Postgres, `dbt build` |

Settings read at parse time come from environment variables, not `Variable.get()` at module
level, which would query the metadata database every time the scheduler parses the file.

### `airflow/dags/_jobs.py`

```python
"""Helpers shared by the DAGs. The file defines no DAG, so the scheduler only imports it."""
from __future__ import annotations

import os
import subprocess
import sys

LAKE = os.environ.get("LAKE_PATH", "/data/lake")
LANDING = os.environ.get("LANDING_PATH", "/data/landing")


def run_job(module: str, *args: str) -> None:
    """Run `python -m jobs.<module>` in a child process; Spark runs in local mode inside it."""
    result = subprocess.run(
        [sys.executable, "-m", f"jobs.{module}", *args],
        capture_output=True, text=True, check=False, cwd="/opt",
        env={**os.environ, "PYTHONPATH": "/opt"},
    )
    print(result.stdout[-10_000:])
    if result.returncode != 0:
        raise RuntimeError(f"jobs.{module} failed:\n{result.stderr[-10_000:]}")


def query_delta(sql: str, tables: dict[str, str]) -> list[tuple]:
    """Run DuckDB SQL over Delta tables, read through the Delta log by delta-rs.

    A read_parquet('**/*.parquet') glob would also read files that MERGE or OPTIMIZE have
    logically removed, returning stale and duplicate rows."""
    import duckdb
    from deltalake import DeltaTable

    con = duckdb.connect()
    for name, path in tables.items():
        con.register(name, DeltaTable(path).to_pyarrow_dataset())
    return con.execute(sql).fetchall()
```

### `airflow/dags/refdata_and_ticks.py`

```python
"""Every 15 minutes: apply security master changes and new ticks to Silver."""
from __future__ import annotations

from datetime import datetime, timedelta

from _jobs import LAKE, query_delta, run_job
from airflow.decorators import dag, task
from airflow.models.baseoperator import chain

REFDATA_TABLES = ["securities", "security_identifiers", "corporate_actions", "index_membership"]


@dag(
    dag_id="refdata_and_ticks_microbatch",
    schedule="*/15 * * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,                 # streaming-style: each run takes whatever has arrived
    max_active_runs=1,
    default_args={"owner": "data-platform", "retries": 2, "retry_delay": timedelta(minutes=2)},
    tags=["silver", "cdc", "ticks"],
)
def refdata_and_ticks() -> None:

    @task
    def cdc_table(table: str) -> None:
        run_job("cdc_to_silver", "--table", table, "--lake-path", LAKE)

    @task
    def verify_refdata() -> None:
        ids = f"{LAKE}/silver/security_identifiers"
        (dupes,) = query_delta(
            "SELECT COUNT(*) FROM (SELECT identifier_id FROM ids GROUP BY 1 HAVING COUNT(*) > 1)",
            {"ids": ids})[0]
        # The source has an EXCLUDE constraint, but CDC can deliver half of a two-row change
        # (close the old range, open the new one) in different micro-batches.
        (overlaps,) = query_delta("""
            SELECT COUNT(*) FROM ids a JOIN ids b
              ON a.id_type = b.id_type AND a.id_value = b.id_value
             AND a.identifier_id < b.identifier_id
             AND NOT a.is_deleted AND NOT b.is_deleted
             AND a.valid_from < COALESCE(b.valid_to, DATE '9999-12-31')
             AND b.valid_from < COALESCE(a.valid_to, DATE '9999-12-31')
        """, {"ids": ids})[0]
        if dupes or overlaps:
            raise ValueError(f"security_identifiers: {dupes} duplicate ids, {overlaps} overlaps")

    @task
    def ticks() -> None:
        run_job("ticks_to_silver", "--lake-path", LAKE)

    # Sequential: every Spark task starts a JVM, and a laptop has room for one or two.
    cdc = [cdc_table.override(task_id=f"cdc_{t}")(t) for t in REFDATA_TABLES]
    chain(*cdc, verify_refdata(), ticks())


refdata_and_ticks()
```

If an overlap is only half-applied, the next run usually fixes it. Run the check twice before
paging anyone, or quarantine the affected tickers instead of failing the whole run.

### `airflow/dags/vendor_eod_daily.py`

```python
"""Daily vendor end-of-day prices: wait for the delivery, land it, append Silver versions, gate.

The run for data interval D processes delivery_date=D. catchup=True with max_active_runs=1
replays deliveries in date order, which the version history depends on. end_date bounds the
simulated period; remove it when the feed is live.
"""
from __future__ import annotations

import glob
from datetime import date, datetime, timedelta
from pathlib import Path

from _jobs import LAKE, LANDING, query_delta, run_job
from airflow.datasets import Dataset
from airflow.decorators import dag, task
from airflow.exceptions import AirflowFailException

EOD_PRICES = Dataset("file:///data/lake/silver/eod_prices")
MIN_COVERAGE = 0.98          # share of listed securities that must have a price
MAX_QUARANTINE_RATE = 0.01   # share of delivered rows allowed into quarantine


@dag(
    dag_id="vendor_eod_daily",
    schedule="@daily",
    start_date=datetime(2024, 1, 1),
    end_date=datetime(2024, 6, 30),
    catchup=True,
    max_active_runs=1,
    default_args={
        "owner": "data-platform",
        "retries": 3,
        "retry_delay": timedelta(minutes=5),
        "retry_exponential_backoff": True,
        "max_retry_delay": timedelta(hours=1),
    },
    tags=["bronze", "silver", "vendor", "daily"],
)
def vendor_eod_daily() -> None:

    @task.short_circuit
    def is_business_day(ds: str | None = None) -> bool:
        # Weekdays only; a real feed needs the exchange calendar (an extension below)
        return date.fromisoformat(ds).weekday() < 5

    @task
    def refdata_ready() -> None:
        if not Path(f"{LAKE}/silver/security_identifiers/_delta_log").exists():
            raise AirflowFailException(
                "silver/security_identifiers missing: run refdata_and_ticks_microbatch first")

    # Reschedule mode frees the worker slot between pokes; poke mode holds it for six hours.
    @task.sensor(poke_interval=300, timeout=6 * 3600, mode="reschedule")
    def wait_for_delivery(ds: str | None = None) -> bool:
        return Path(f"{LANDING}/vendor_eod/delivery_date={ds}/_SUCCESS").exists()

    @task
    def land_to_bronze(ds: str | None = None) -> None:
        run_job("land_vendor_eod", "--delivery-date", ds,
                "--landing-path", LANDING, "--lake-path", LAKE)

    @task
    def silver_versions(ds: str | None = None) -> None:
        run_job("eod_prices_to_silver", "--delivery-date", ds, "--lake-path", LAKE)

    @task(outlets=[EOD_PRICES])
    def quality_gates(ds: str | None = None) -> None:
        """Block the Gold build when the delivery is incomplete or mostly rejected."""
        import duckdb

        ((active, priced),) = query_delta(f"""
            WITH active AS (
                SELECT COUNT(*) AS n FROM securities
                WHERE NOT is_deleted AND listed_on <= DATE '{ds}'
                  AND (delisted_on IS NULL OR delisted_on > DATE '{ds}')),
            priced AS (
                SELECT COUNT(DISTINCT security_id) AS n FROM prices
                WHERE price_date = DATE '{ds}')
            SELECT active.n, priced.n FROM active, priced
        """, {"securities": f"{LAKE}/silver/securities", "prices": f"{LAKE}/silver/eod_prices"})

        bronze_files = glob.glob(f"{LAKE}/bronze/vendor_eod/delivery_date={ds}/*.parquet")
        quarantine_files = glob.glob(f"{LAKE}/quarantine/vendor_eod/delivery_date={ds}/*.parquet")
        delivered = duckdb.sql(f"SELECT COUNT(*) FROM read_parquet({bronze_files})").fetchone()[0]
        quarantined = (duckdb.sql(f"SELECT COUNT(*) FROM read_parquet({quarantine_files})")
                       .fetchone()[0] if quarantine_files else 0)

        print(f"coverage={priced}/{active} quarantined={quarantined}/{delivered}")
        if priced < MIN_COVERAGE * active:
            raise ValueError(f"coverage {priced}/{active} below {MIN_COVERAGE:.0%}")
        if quarantined > MAX_QUARANTINE_RATE * delivered:
            raise ValueError(f"quarantined {quarantined}/{delivered} rows")

    (is_business_day() >> refdata_ready() >> wait_for_delivery()
     >> land_to_bronze() >> silver_versions() >> quality_gates())


vendor_eod_daily()
```

The coverage check reads the latest version of every row. A delivery that only re-sent
unchanged rows still passes, because the earlier version counts.

### `airflow/dags/gold_dbt.py`

```python
"""Gold: copy Silver into Postgres, then dbt build (models and tests, in dependency order)."""
from __future__ import annotations

import os
import subprocess
from datetime import datetime
from pathlib import Path

from _jobs import LAKE
from airflow.datasets import Dataset
from airflow.decorators import dag, task

EOD_PRICES = Dataset("file:///data/lake/silver/eod_prices")
DBT = "/opt/dbt-venv/bin/dbt"
DBT_PROJECT = "/opt/dbt"
SILVER_TABLES = ["securities", "security_identifiers", "corporate_actions",
                 "index_membership", "eod_prices"]


@dag(
    dag_id="gold_dbt",
    schedule=[EOD_PRICES],    # data-aware: several dataset updates before a run become one run
    start_date=datetime(2024, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"owner": "data-platform", "retries": 1},
    tags=["gold", "dbt"],
)
def gold_dbt() -> None:

    @task
    def load_silver_to_dw() -> None:
        """Full refresh inside one Postgres transaction: simple and idempotent at this size.
        At scale, copy only versions with recorded_at after the last load."""
        import duckdb
        from deltalake import DeltaTable

        con = duckdb.connect()
        con.execute("INSTALL postgres; LOAD postgres;")
        con.execute(f"ATTACH '{os.environ['DW_DSN']}' AS dw (TYPE postgres)")
        con.execute("CREATE SCHEMA IF NOT EXISTS dw.silver")
        for name in SILVER_TABLES:
            if not Path(f"{LAKE}/silver/{name}/_delta_log").exists():
                raise FileNotFoundError(f"silver/{name} is missing")
            con.register(f"src_{name}", DeltaTable(f"{LAKE}/silver/{name}").to_pyarrow_dataset())
        con.execute("BEGIN")
        for name in SILVER_TABLES:
            con.execute(f"DROP TABLE IF EXISTS dw.silver.{name}")
            con.execute(f"CREATE TABLE dw.silver.{name} AS SELECT * FROM src_{name}")
        con.execute("COMMIT")

    @task
    def dbt_build() -> None:
        # build = run + test in dependency order; a failing test stops its dependants
        for command in (["deps"], ["build"]):
            result = subprocess.run(
                [DBT, *command, "--project-dir", DBT_PROJECT, "--profiles-dir", DBT_PROJECT],
                capture_output=True, text=True, check=False)
            print(result.stdout[-20_000:])
            if result.returncode != 0:
                raise RuntimeError(f"dbt {command[0]} failed:\n{result.stdout[-5_000:]}")

    load_silver_to_dw() >> dbt_build()


gold_dbt()
```

Ticks stay in the lake. Copying every trade into Postgres would make the warehouse the bottleneck;
the research API reads them in place.

## Step 6: dbt (Gold)

### `dbt/dbt_project.yml`, `packages.yml`, `profiles.yml`

```yaml
# dbt_project.yml
name: research_platform
version: "1.0.0"
config-version: 2
profile: research_platform

model-paths: ["models"]
test-paths: ["tests"]

vars:
  universe_start: "2024-01-01"

models:
  research_platform:
    staging:
      +materialized: view
    marts:
      +materialized: table
```

```yaml
# packages.yml  (dbt_utils is a dbt package: `dbt deps` installs it, not pip)
packages:
  - package: dbt-labs/dbt_utils
    version: [">=1.1.0", "<2.0.0"]
```

```yaml
# profiles.yml  (no secrets in git: values come from the environment)
research_platform:
  target: dev
  outputs:
    dev:
      type: postgres
      host: "{{ env_var('DW_HOST', 'localhost') }}"
      port: "{{ env_var('DW_PORT', '5433') | int }}"
      user: "{{ env_var('DW_USER', 'dw_user') }}"
      password: "{{ env_var('DW_PASSWORD', 'dw_password') }}"
      dbname: data_warehouse
      schema: analytics
      threads: 4
```

### `dbt/models/staging/_sources.yml`

```yaml
version: 2

sources:
  - name: silver
    description: "Silver Delta tables copied into Postgres by gold_dbt.load_silver_to_dw"
    schema: silver
    tables:
      - name: securities
      - name: security_identifiers
      - name: corporate_actions
      - name: index_membership
      - name: eod_prices
        description: "Append-only price versions"
        loaded_at_field: recorded_at
        freshness:                       # Friday's prices are still current on Monday morning
          warn_after: { count: 30, period: hour }
          error_after: { count: 78, period: hour }
```

### Staging models

```sql
-- models/staging/stg_securities.sql
SELECT security_id, name, exchange, currency, listed_on, delisted_on, delist_reason
FROM {{ source('silver', 'securities') }}
WHERE NOT is_deleted
```

```sql
-- models/staging/stg_ticker_history.sql
SELECT identifier_id, security_id, id_value AS ticker, valid_from, valid_to
FROM {{ source('silver', 'security_identifiers') }}
WHERE id_type = 'TICKER' AND NOT is_deleted
```

```sql
-- models/staging/stg_corporate_actions.sql
SELECT security_id, ex_date, action_type, ratio, cash_amount, announced_at
FROM {{ source('silver', 'corporate_actions') }}
WHERE NOT is_deleted
```

```sql
-- models/staging/stg_index_membership.sql
SELECT membership_id, index_code, security_id, valid_from, valid_to
FROM {{ source('silver', 'index_membership') }}
WHERE NOT is_deleted
```

```sql
-- models/staging/stg_eod_price_versions.sql
-- Every version. Validation already happened in Silver; repeating filters here would hide
-- data problems instead of failing tests.
SELECT security_id, price_date, open, high, low, close, volume,
       row_hash, available_at, recorded_at, vendor_ticker, _vendor_file AS vendor_file
FROM {{ source('silver', 'eod_prices') }}
```

### `models/marts/reference/dim_date.sql`

```sql
-- Weekdays stand in for the exchange calendar; see the extensions for exchange_calendars.
SELECT d::date                                AS date_actual,
       EXTRACT(ISODOW FROM d) < 6             AS is_trading_day,
       EXTRACT(YEAR FROM d)::int              AS year,
       EXTRACT(MONTH FROM d)::int             AS month
FROM generate_series(DATE '2020-01-01', DATE '2026-12-31', INTERVAL '1 day') AS d
```

### `models/marts/reference/dim_security.sql`

```sql
SELECT s.security_id,
       s.name,
       s.exchange,
       s.currency,
       s.listed_on,
       s.delisted_on,
       s.delist_reason,
       t.ticker            AS last_ticker   -- the current ticker, or the final one if delisted
FROM {{ ref('stg_securities') }} s
LEFT JOIN LATERAL (
    SELECT ticker FROM {{ ref('stg_ticker_history') }} h
    WHERE h.security_id = s.security_id
    ORDER BY h.valid_from DESC
    LIMIT 1
) t ON TRUE
```

### `models/marts/prices/fct_eod_prices.sql`

```sql
-- Latest known version per (security_id, price_date): right for dashboards and today's
-- production view, wrong for backtests, which must read Silver through the research API.
{{
    config(
        materialized = 'incremental',
        unique_key = ['security_id', 'price_date'],
        incremental_strategy = 'merge',
    )
}}

WITH changed_keys AS (
    -- Keys that received any version since the last run...
    SELECT DISTINCT security_id, price_date
    FROM {{ ref('stg_eod_price_versions') }}
    {% if is_incremental() %}
    WHERE recorded_at >= (SELECT MAX(recorded_at) FROM {{ this }})
    {% endif %}
),
ranked AS (
    -- ...ranked over ALL their versions. Ranking only the new versions would let a late fix
    -- of an old publication override a newer vendor restatement.
    SELECT v.*,
           ROW_NUMBER() OVER (PARTITION BY v.security_id, v.price_date
                              ORDER BY v.available_at DESC, v.recorded_at DESC) AS rn,
           COUNT(*) OVER (PARTITION BY v.security_id, v.price_date)            AS version_count
    FROM {{ ref('stg_eod_price_versions') }} v
    JOIN changed_keys k USING (security_id, price_date)
)
SELECT security_id, price_date, open, high, low, close, volume,
       available_at, recorded_at, version_count, vendor_ticker
FROM ranked
WHERE rn = 1
```

### `models/marts/prices/fct_daily_returns.sql`

```sql
-- Total return from raw prices:  r = (close + dividend) * split_ratio / prev_close - 1
-- split_ratio = new shares per old share. Actions are matched to (prev_date, price_date], so an
-- ex-date on a non-trading day still lands on the next return. Assumes a dividend on a split
-- day is quoted per post-split share.
-- A table, not incremental: a correction to day d changes the returns of d and the next day.
{{ config(materialized='table') }}

WITH prices AS (
    SELECT security_id, price_date, close,
           LAG(close)      OVER w AS prev_close,
           LAG(price_date) OVER w AS prev_date
    FROM {{ ref('fct_eod_prices') }}
    WINDOW w AS (PARTITION BY security_id ORDER BY price_date)
),
actions AS (
    SELECT * FROM {{ ref('stg_corporate_actions') }}
),
with_actions AS (
    SELECT p.security_id, p.price_date, p.close, p.prev_close,
           COALESCE(EXP(SUM(LN(a.ratio)) FILTER (WHERE a.action_type = 'SPLIT')), 1) AS split_ratio,
           COALESCE(SUM(a.cash_amount) FILTER (WHERE a.action_type = 'CASH_DIV'), 0) AS dividend
    FROM prices p
    LEFT JOIN actions a
           ON a.security_id = p.security_id
          AND a.ex_date >  p.prev_date
          AND a.ex_date <= p.price_date
    WHERE p.prev_close IS NOT NULL
    GROUP BY p.security_id, p.price_date, p.close, p.prev_close
),
price_returns AS (
    SELECT security_id, price_date,
           (close + dividend) * split_ratio / prev_close - 1 AS total_return,
           split_ratio, dividend,
           'price'::text AS return_type
    FROM with_actions
),
delisting_returns AS (
    -- The final return of a delisted security: cash received against the last close.
    -- Without this row a bankruptcy simply disappears from every backtest.
    SELECT a.security_id,
           a.ex_date                                        AS price_date,
           COALESCE(a.cash_amount / last.close - 1, 0)      AS total_return,
           1::numeric                                       AS split_ratio,
           0::numeric                                       AS dividend,
           'delisting'::text                                AS return_type
    FROM actions a
    JOIN LATERAL (
        SELECT p.close FROM {{ ref('fct_eod_prices') }} p
        WHERE p.security_id = a.security_id AND p.price_date < a.ex_date
        ORDER BY p.price_date DESC
        LIMIT 1
    ) last ON TRUE
    WHERE a.action_type = 'DELIST'
)
SELECT * FROM price_returns
UNION ALL
SELECT * FROM delisting_returns
```

### `models/marts/universe/fct_universe_daily.sql`

```sql
-- Index members on every trading day, including names that later delisted.
SELECT d.date_actual AS as_of_date,
       m.index_code,
       m.security_id,
       s.delisted_on
FROM {{ ref('dim_date') }} d
JOIN {{ ref('stg_index_membership') }} m
  ON d.date_actual >= m.valid_from
 AND (m.valid_to IS NULL OR d.date_actual < m.valid_to)
JOIN {{ ref('stg_securities') }} s USING (security_id)
WHERE d.is_trading_day
  AND d.date_actual BETWEEN DATE '{{ var("universe_start") }}' AND CURRENT_DATE
```

### `models/marts/schema.yml`

```yaml
version: 2

models:
  - name: dim_security
    columns:
      - name: security_id
        tests: [unique, not_null]

  - name: fct_eod_prices
    tests:
      - dbt_utils.unique_combination_of_columns:
          combination_of_columns: [security_id, price_date]
    columns:
      - name: security_id
        tests:
          - not_null
          - relationships: { to: ref('dim_security'), field: security_id }
      - name: close
        tests:
          - not_null
          - dbt_utils.expression_is_true: { expression: "> 0" }

  - name: fct_daily_returns
    tests:
      - dbt_utils.unique_combination_of_columns:
          combination_of_columns: [security_id, price_date]
    columns:
      - name: total_return
        tests:
          - not_null
          - dbt_utils.expression_is_true: { expression: ">= -1" }
      - name: return_type
        tests:
          - accepted_values: { values: ['price', 'delisting'] }

  - name: fct_universe_daily
    tests:
      - dbt_utils.unique_combination_of_columns:
          combination_of_columns: [as_of_date, index_code, security_id]
```

### Singular tests (`dbt/tests/`)

Each test returns the rows that break a rule; any row fails the build.

```sql
-- tests/assert_returns_explained.sql
-- A daily move beyond 40% is almost always a data error: a missing split record, a bad
-- vendor row, or a ticker mapped to the wrong security.
SELECT * FROM {{ ref('fct_daily_returns') }}
WHERE return_type = 'price' AND ABS(total_return) > 0.4
```

```sql
-- tests/assert_no_overlapping_ticker_ranges.sql
-- Postgres enforces this with EXCLUDE; check again after CDC in case Silver drifted.
SELECT a.ticker, a.security_id, b.security_id AS other_security_id
FROM {{ ref('stg_ticker_history') }} a
JOIN {{ ref('stg_ticker_history') }} b
  ON a.ticker = b.ticker
 AND a.identifier_id < b.identifier_id
 AND daterange(a.valid_from, a.valid_to) && daterange(b.valid_from, b.valid_to)
```

```sql
-- tests/assert_universe_keeps_delisted.sql
-- Survivorship check: the seed data has delisted index members, so a universe without any
-- was built from today's membership.
SELECT 'no delisted securities in the universe' AS problem
WHERE NOT EXISTS (
    SELECT 1 FROM {{ ref('fct_universe_daily') }} WHERE delisted_on IS NOT NULL
)
```

```sql
-- tests/assert_no_membership_after_delisting.sql
SELECT * FROM {{ ref('fct_universe_daily') }}
WHERE delisted_on IS NOT NULL AND as_of_date >= delisted_on
```

```sql
-- tests/assert_no_prices_after_delisting.sql
SELECT p.security_id, p.price_date, s.delisted_on
FROM {{ ref('fct_eod_prices') }} p
JOIN {{ ref('dim_security') }} s USING (security_id)
WHERE s.delisted_on IS NOT NULL AND p.price_date >= s.delisted_on
```

```sql
-- tests/assert_actions_announced_before_ex_date.sql
-- An action announced after its ex-date means the announcement time is wrong, and every
-- as-of query that filters on announced_at would use it too early or too late.
SELECT * FROM {{ ref('stg_corporate_actions') }}
WHERE (announced_at AT TIME ZONE 'UTC')::date > ex_date
```

## Step 7: Research API (DuckDB over Delta)

Researchers do not query Gold for backtests. They use a small API that reads the Silver Delta
tables through the Delta log (delta-rs), pins a version of every table, and applies the
point-in-time rules in one place.

### `analytics/research_api.py`

```python
"""Point-in-time research reads over the Silver Delta tables.

The constructor pins the Delta version of every table and a knowledge cutoff. manifest()
returns both, and from_manifest() rebuilds the same snapshot, so a backtest can be rerun later
against exactly the same data even after new corrections arrive.

    data = ResearchData("/data/lake")
    sid = data.resolve_ticker("ACME", date(2024, 3, 1))
    prices = data.daily_prices([sid], date(2024, 1, 1), date(2024, 6, 30),
                               as_of=datetime(2024, 6, 30, tzinfo=timezone.utc))
    json.dump(data.manifest(), open("backtest_manifest.json", "w"))
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Literal

import duckdb
import pandas as pd
from deltalake import DeltaTable

TABLES = ("securities", "security_identifiers", "corporate_actions", "index_membership",
          "eod_prices", "trades", "quotes", "bars_1m")


class ResearchData:
    def __init__(self, lake_path: str, versions: dict[str, int] | None = None,
                 knowledge_cutoff: datetime | None = None) -> None:
        self._lake = Path(lake_path)
        self.cutoff = knowledge_cutoff or datetime.now(timezone.utc)
        self.versions: dict[str, int] = {}
        self._con = duckdb.connect()
        self._con.execute("SET TimeZone = 'UTC'")   # CAST(timestamptz AS DATE) must mean UTC
        for name in TABLES:
            path = self._lake / "silver" / name
            if not (path / "_delta_log").exists():
                if versions and name in versions:
                    raise FileNotFoundError(f"manifest pins {name}, but {path} is missing")
                continue
            table = DeltaTable(str(path), version=(versions or {}).get(name))
            self.versions[name] = table.version()
            self._con.register(name, table.to_pyarrow_dataset())

    # ── Reproducibility ────────────────────────────────────────────────────

    def manifest(self) -> dict[str, Any]:
        return {"lake_path": str(self._lake),
                "knowledge_cutoff": self.cutoff.isoformat(),
                "table_versions": dict(self.versions)}

    @classmethod
    def from_manifest(cls, manifest: dict[str, Any]) -> ResearchData:
        return cls(manifest["lake_path"], manifest["table_versions"],
                   datetime.fromisoformat(manifest["knowledge_cutoff"]))

    def _df(self, sql: str, **params: Any) -> pd.DataFrame:
        return self._con.execute(sql, params).df()

    # ── Reference data ─────────────────────────────────────────────────────

    def resolve_ticker(self, ticker: str, on: date) -> int | None:
        """The security that carried `ticker` on `on`, not the one that carries it today."""
        rows = self._con.execute("""
            SELECT security_id FROM security_identifiers
            WHERE id_type = 'TICKER' AND id_value = $ticker AND NOT is_deleted
              AND valid_from <= $on AND (valid_to IS NULL OR $on < valid_to)
        """, {"ticker": ticker, "on": on}).fetchall()
        if len(rows) > 1:
            raise LookupError(f"{ticker} maps to {len(rows)} securities on {on}")
        return rows[0][0] if rows else None

    def universe(self, index_code: str, on: date) -> list[int]:
        """Members on `on`, including securities that delisted later."""
        rows = self._con.execute("""
            SELECT security_id FROM index_membership
            WHERE index_code = $code AND NOT is_deleted
              AND valid_from <= $on AND (valid_to IS NULL OR $on < valid_to)
            ORDER BY 1
        """, {"code": index_code, "on": on}).fetchall()
        return [r[0] for r in rows]

    # ── Prices ─────────────────────────────────────────────────────────────

    def daily_prices(self, security_ids: list[int], start: date, end: date, as_of: datetime,
                     mode: Literal["computable", "recorded"] = "computable") -> pd.DataFrame:
        """Raw daily prices, one version per (security_id, price_date), as known at `as_of`.

        computable  available_at <= as_of AND recorded_at <= cutoff. What could be known at
                    as_of, including later fixes of our own bugs. Use for backtests.
        recorded    recorded_at <= as_of. What production actually held. Use for audits.
        """
        if mode == "computable":
            known, order = ("available_at <= $as_of AND recorded_at <= $cutoff",
                            "available_at DESC, recorded_at DESC")
        else:
            known, order = "recorded_at <= $as_of", "recorded_at DESC"
        params: dict[str, Any] = {"ids": security_ids, "start": start, "end": end, "as_of": as_of}
        if mode == "computable":
            params["cutoff"] = self.cutoff
        return self._df(f"""
            SELECT security_id, price_date, open, high, low, close, volume,
                   available_at, recorded_at
            FROM eod_prices
            WHERE list_contains($ids, security_id)
              AND price_date BETWEEN $start AND $end
              AND {known}
            QUALIFY ROW_NUMBER() OVER (PARTITION BY security_id, price_date ORDER BY {order}) = 1
            ORDER BY security_id, price_date
        """, **params)

    def split_adjusted_closes(self, security_ids: list[int], start: date, end: date,
                              as_of: datetime) -> pd.DataFrame:
        """Closes divided by every split with ex_date after the price date and announced by
        as_of. Today's adjusted series would rescale old prices with splits nobody knew of."""
        prices = self.daily_prices(security_ids, start, end, as_of)
        self._con.register("_pit_prices", prices)
        try:
            return self._df("""
                SELECT p.security_id, p.price_date, p.close AS close_raw,
                       p.close * COALESCE(EXP(SUM(LN(1.0 / a.ratio))), 1) AS close_split_adj
                FROM _pit_prices p
                LEFT JOIN corporate_actions a
                       ON a.security_id = p.security_id
                      AND a.action_type = 'SPLIT' AND NOT a.is_deleted
                      AND a.ex_date > p.price_date
                      AND a.ex_date <= CAST($as_of AS DATE)
                      AND a.announced_at <= $as_of
                GROUP BY p.security_id, p.price_date, p.close
                ORDER BY 1, 2
            """, as_of=as_of)
        finally:
            self._con.unregister("_pit_prices")

    # ── Market data ────────────────────────────────────────────────────────

    def trades_with_quotes(self, symbol: str, trade_date: date) -> pd.DataFrame:
        """Each trade with the last quote strictly before it, and its effective spread.

        Strict `>`: a quote stamped at the trade's own time may already reflect the trade.
        """
        return self._df("""
            WITH t AS (SELECT * FROM trades WHERE symbol = $symbol AND trade_date = $d),
                 q AS (SELECT * FROM quotes WHERE symbol = $symbol
                         AND quote_date BETWEEN CAST($d AS DATE) - 1 AND $d)
            SELECT t.ts, t.trade_id, t.side, t.price, t.size,
                   q.ts AS quote_ts, q.bid, q.ask,
                   (q.bid + q.ask) / 2                                AS mid,
                   date_diff('millisecond', q.ts, t.ts)               AS quote_age_ms,
                   CASE t.side WHEN 'buy' THEN 1 ELSE -1 END
                     * 2 * (t.price - (q.bid + q.ask) / 2) / ((q.bid + q.ask) / 2) * 1e4
                                                                      AS effective_spread_bps
            FROM t ASOF LEFT JOIN q
              ON t.venue = q.venue AND t.symbol = q.symbol AND t.ts > q.ts
            ORDER BY t.ts, t.trade_id
        """, symbol=symbol, d=trade_date)

    def bars(self, symbol: str, trade_date: date) -> pd.DataFrame:
        return self._df("""
            SELECT * FROM bars_1m WHERE symbol = $symbol AND trade_date = $d ORDER BY bar_start
        """, symbol=symbol, d=trade_date)

    def close(self) -> None:
        self._con.close()

    def __enter__(self) -> ResearchData:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
```

### `analytics/demo.py`

```python
"""python -m analytics.demo: the planted scenarios through the research API."""
import json
from datetime import date, datetime, timezone

from analytics.research_api import ResearchData

UTC = timezone.utc

with ResearchData("./data/lake") as data:
    print("ACME on 2024-03-01  →", data.resolve_ticker("ACME", date(2024, 3, 1)))
    print("ACMX on 2024-04-15  →", data.resolve_ticker("ACMX", date(2024, 4, 15)))
    print("OLDCO on 2024-02-15 →", data.resolve_ticker("OLDCO", date(2024, 2, 15)))
    print("OLDCO on 2024-05-15 →", data.resolve_ticker("OLDCO", date(2024, 5, 15)))
    print("2 in TOP100 on 2024-02-01:", 2 in data.universe("TOP100", date(2024, 2, 1)))

    # The split of security 4 on 2024-03-15, seen before and after it was announced
    for as_of in (datetime(2024, 2, 1, tzinfo=UTC), datetime(2024, 6, 30, tzinfo=UTC)):
        df = data.split_adjusted_closes([4], date(2024, 1, 2), date(2024, 1, 5), as_of)
        print(f"security 4, as of {as_of.date()}:\n{df.to_string(index=False)}")

    print(json.dumps(data.manifest(), indent=2))
```

Before 2024-02-15 the adjusted and raw closes match, because nobody knew about the split yet.
On 2024-06-30 the January closes are halved.

## Step 8: Tests

Unit tests call the real job functions on a local SparkSession, or the real API on Delta tables
written with delta-rs. A test against a pandas re-implementation of the job passes even when the
job is wrong.

### `tests/conftest.py`

```python
import os
import time

import pytest

# PySpark converts collected timestamps to naive datetimes in the Python process's local zone.
# Pin it, or assertions on timestamps pass on one laptop and fail in CI.
os.environ["TZ"] = "UTC"
time.tzset()


@pytest.fixture(scope="session")
def spark():
    from jobs.common.spark import create_spark
    session = create_spark("tests")
    yield session
    session.stop()
```

### `tests/unit/test_cdc_to_silver.py`

```python
import json
from datetime import date, datetime, timezone

from jobs.cdc_to_silver import TABLES, merge_cdc, parse_cdc
from jobs.common.bronze import BRONZE_SCHEMA

SPEC = TABLES["securities"]
INGESTED = datetime(2024, 1, 15, 12, tzinfo=timezone.utc)


def bronze(spark, events):
    """events: (op, lsn, kafka_offset, row dict or None, error or None)"""
    return spark.createDataFrame(
        [("refdata.public.securities", 0, offset, None, 0, op, lsn, 1_705_320_000_000,
          json.dumps(row) if row is not None else None, error, INGESTED, INGESTED.date())
         for op, lsn, offset, row, error in events],
        BRONZE_SCHEMA)


def security(name, **overrides):
    # Debezium JSON encoding: DATE as days since epoch, TIMESTAMPTZ as an ISO string
    return {"security_id": 1, "name": name, "asset_class": "equity", "exchange": "XNAS",
            "currency": "USD", "listed_on": 18263, "delisted_on": None, "delist_reason": None,
            "updated_at": "2024-01-15T10:00:00Z", **overrides}


def silver(spark, path):
    return {r.security_id: r for r in spark.read.format("delta").load(path).collect()}


def test_debezium_encodings_are_converted(spark):
    rows, rejects = parse_cdc(bronze(spark, [("r", 10, 0, security("Acme"), None)]), SPEC)
    row = rows.collect()[0]
    assert row.listed_on == date(2020, 1, 2)
    assert row.updated_at == datetime(2024, 1, 15, 10)
    assert not row.is_deleted and rejects.count() == 0


def test_newest_lsn_wins_regardless_of_arrival_order(spark, tmp_path):
    path = str(tmp_path / "silver")
    rows, _ = parse_cdc(bronze(spark, [
        ("u", 30, 5, security("Acme v3"), None),
        ("c", 10, 6, security("Acme v1"), None),
        ("u", 20, 7, security("Acme v2"), None),
    ]), SPEC)
    merge_cdc(spark, rows, SPEC, path)
    assert silver(spark, path)[1].name == "Acme v3"


def test_delete_is_a_marker_and_a_late_replay_cannot_resurrect_it(spark, tmp_path):
    path = str(tmp_path / "silver")
    insert, _ = parse_cdc(bronze(spark, [("c", 10, 0, security("Acme"), None)]), SPEC)
    delete, _ = parse_cdc(bronze(spark, [("d", 20, 1, {"security_id": 1}, None)]), SPEC)
    merge_cdc(spark, insert, SPEC, path)
    merge_cdc(spark, delete, SPEC, path)
    merge_cdc(spark, insert, SPEC, path)               # replay of the older event
    row = silver(spark, path)[1]
    assert row.is_deleted and row._source_lsn == 20
    assert row.name == "Acme"                           # last known values kept for history


def test_unreadable_events_are_quarantined_not_dropped(spark):
    rows, rejects = parse_cdc(bronze(spark, [
        ("c", 10, 0, None, "JSONDecodeError: Expecting value"),
        ("c", 11, 1, {"name": "no primary key"}, None),
    ]), SPEC)
    assert rows.count() == 0 and rejects.count() == 2
```

### `tests/unit/test_eod_prices.py`

```python
from datetime import date, datetime, timedelta, timezone

from jobs.eod_prices_to_silver import latest_versions, process_delivery

PUBLISHED = datetime(2024, 1, 15, 22, tzinfo=timezone.utc)
IDS_DDL = ("identifier_id BIGINT, security_id BIGINT, id_type STRING, id_value STRING, "
           "valid_from DATE, valid_to DATE, is_deleted BOOLEAN")
BRONZE_DDL = ("ticker STRING, price_date STRING, open STRING, high STRING, low STRING, "
              "close STRING, volume STRING, _vendor_file STRING, _file_seq INT, "
              "_row_number INT, _delivery_date STRING, available_at TIMESTAMP")


def identifiers(spark):
    return spark.createDataFrame([
        (1, 1, "TICKER", "ACME", date(2020, 1, 2), date(2024, 4, 1), False),
        (2, 1, "TICKER", "ACMX", date(2024, 4, 1), None, False),
        (3, 2, "TICKER", "OLDCO", date(2020, 1, 2), date(2024, 3, 1), False),
        (4, 3, "TICKER", "OLDCO", date(2024, 5, 1), None, False),
    ], IDS_DDL)


def delivery(spark, rows, published=PUBLISHED, delivery_date="2024-01-15", file="prices.csv"):
    """rows: (ticker, price_date, close); open/high/low fixed at 10/11/9."""
    return spark.createDataFrame(
        [(t, d, "10", "11", "9", c, "1000", file, 0, i + 1, delivery_date, published)
         for i, (t, d, c) in enumerate(rows)], BRONZE_DDL)


def run(spark, tmp_path, bronze):
    silver, quarantine = str(tmp_path / "silver"), str(tmp_path / "quarantine")
    process_delivery(spark, bronze, identifiers(spark), silver, quarantine)
    return silver, quarantine


def test_tickers_resolve_with_the_rows_own_date(spark, tmp_path):
    silver, _ = run(spark, tmp_path, delivery(spark, [
        ("ACME", "2024-03-28", "10"), ("ACMX", "2024-04-02", "10"),
        ("OLDCO", "2024-02-15", "10"), ("OLDCO", "2024-05-15", "10"),
    ]))
    got = {(r.vendor_ticker, r.price_date.isoformat()): r.security_id
           for r in spark.read.format("delta").load(silver).collect()}
    assert got == {("ACME", "2024-03-28"): 1, ("ACMX", "2024-04-02"): 1,
                   ("OLDCO", "2024-02-15"): 2, ("OLDCO", "2024-05-15"): 3}


def test_stale_ticker_unknown_ticker_and_bad_price_are_quarantined(spark, tmp_path):
    _, quarantine = run(spark, tmp_path, delivery(spark, [
        ("ACME", "2024-04-02", "10"),      # ACME stopped existing on 2024-04-01
        ("ZZZZ", "2024-04-02", "10"),
        ("ACMX", "2024-04-02", "-1"),
    ]))
    reasons = sorted(r._reject_reason for r in spark.read.parquet(quarantine).collect())
    assert reasons == ["non_positive_price", "unmapped_ticker", "unmapped_ticker"]


def test_correction_is_a_new_version_and_replays_add_nothing(spark, tmp_path):
    silver, quarantine = str(tmp_path / "silver"), str(tmp_path / "quarantine")
    ids = identifiers(spark)
    original = delivery(spark, [("ACME", "2024-01-15", "10")])
    correction = delivery(spark, [("ACME", "2024-01-15", "10.2")],
                          published=PUBLISHED + timedelta(days=3),
                          delivery_date="2024-01-18", file="corrections.csv")
    for bronze in (original, original, correction, correction, original):
        process_delivery(spark, bronze, ids, silver, quarantine)

    versions = spark.read.format("delta").load(silver)
    assert versions.count() == 2
    assert float(latest_versions(versions).collect()[0].close) == 10.2


def test_unchanged_resend_adds_no_version(spark, tmp_path):
    silver, quarantine = str(tmp_path / "silver"), str(tmp_path / "quarantine")
    ids = identifiers(spark)
    first = delivery(spark, [("ACME", "2024-01-15", "10")])
    process_delivery(spark, first, ids, silver, quarantine)
    process_delivery(spark, delivery(spark, [("ACME", "2024-01-15", "10")],
                                     published=PUBLISHED + timedelta(days=1)),
                     ids, silver, quarantine)
    assert spark.read.format("delta").load(silver).count() == 1
```

### `tests/unit/test_ticks.py`

```python
import json
from datetime import date, datetime, timedelta, timezone

from jobs.common.bronze import BRONZE_SCHEMA
from jobs.ticks_to_silver import TRADE_KEY, insert_new, parse_trades, rebuild_bars

UTC = timezone.utc
T0 = datetime(2024, 1, 15, 14, 30, tzinfo=UTC)
DAY = date(2024, 1, 15)


def us(dt: datetime) -> int:
    return int(dt.timestamp() * 1_000_000)


def trade(trade_id, at, price, size=100, side="buy"):
    return {"venue": "SIM", "symbol": "T0005", "trade_id": trade_id, "ts_us": us(at),
            "price": price, "size": size, "side": side}


def bronze(spark, messages, ingested=datetime(2024, 1, 15, 15, tzinfo=UTC)):
    return spark.createDataFrame(
        [("md.trades", 0, i, "T0005", 0, None, None, None,
          json.dumps(m) if isinstance(m, dict) else m, None, ingested, ingested.date())
         for i, m in enumerate(messages)], BRONZE_SCHEMA)


def test_duplicates_dropped_and_bad_ticks_quarantined(spark):
    good, bad = parse_trades(bronze(spark, [
        trade("a", T0, 10.0), trade("a", T0, 10.0),      # venue resend
        trade("b", T0, 0.0),                              # zero price
        {**trade("c", T0, 10.0), "price": None},          # NULL must not vanish
        "not json",
    ]))
    assert [r.trade_id for r in good.collect()] == ["a"]
    assert bad.count() == 3


def test_bars_follow_event_time_and_late_trades_rebuild_their_day(spark, tmp_path):
    trades, bars = str(tmp_path / "trades"), str(tmp_path / "bars")
    good, _ = parse_trades(bronze(spark, [
        trade("1", T0, 10.0),
        trade("3", T0 + timedelta(seconds=30), 12.0),
        trade("2", T0 + timedelta(seconds=10), 9.0),     # arrives out of order
    ]))
    insert_new(spark, good, trades, TRADE_KEY, "trade_date", [DAY])
    rebuild_bars(spark, trades, bars, [DAY])
    bar = spark.read.format("delta").load(bars).collect()[0]
    assert (bar.open, bar.high, bar.low, bar.close, bar.trade_count) == (10.0, 12.0, 9.0, 12.0, 3)

    # A trade from that minute arrives the next morning
    late, _ = parse_trades(bronze(spark, [trade("4", T0 + timedelta(seconds=50), 11.0)],
                                  ingested=datetime(2024, 1, 16, 9, tzinfo=UTC)))
    insert_new(spark, late, trades, TRADE_KEY, "trade_date", [DAY])
    rebuild_bars(spark, trades, bars, [DAY])
    bar = spark.read.format("delta").load(bars).collect()[0]
    assert bar.close == 11.0 and bar.trade_count == 4
```

### `tests/unit/test_research_api.py`

No Spark: the tables are written with delta-rs, so these tests run in a second.

```python
import json
from datetime import date, datetime, timedelta, timezone

import pyarrow as pa
import pytest
from deltalake import write_deltalake

from analytics.research_api import ResearchData

UTC = timezone.utc
D = date(2024, 1, 15)
PUBLISHED = datetime(2024, 1, 15, 22, tzinfo=UTC)
CORRECTED = datetime(2024, 1, 18, 22, tzinfo=UTC)
TS = pa.timestamp("us", tz="UTC")

PRICES = pa.schema([("security_id", pa.int64()), ("price_date", pa.date32()),
                    ("open", pa.float64()), ("high", pa.float64()), ("low", pa.float64()),
                    ("close", pa.float64()), ("volume", pa.int64()),
                    ("available_at", TS), ("recorded_at", TS)])
IDENTIFIERS = pa.schema([("identifier_id", pa.int64()), ("security_id", pa.int64()),
                         ("id_type", pa.string()), ("id_value", pa.string()),
                         ("valid_from", pa.date32()), ("valid_to", pa.date32()),
                         ("is_deleted", pa.bool_())])
TRADES = pa.schema([("venue", pa.string()), ("symbol", pa.string()), ("trade_id", pa.string()),
                    ("ts", TS), ("trade_date", pa.date32()), ("price", pa.float64()),
                    ("size", pa.float64()), ("side", pa.string())])
QUOTES = pa.schema([("venue", pa.string()), ("symbol", pa.string()), ("seq", pa.int64()),
                    ("ts", TS), ("quote_date", pa.date32()), ("bid", pa.float64()),
                    ("ask", pa.float64())])


def write(lake, name, rows, schema):
    write_deltalake(str(lake / "silver" / name), pa.Table.from_pylist(rows, schema=schema),
                    mode="append")


def price(close, available_at, recorded_at):
    return {"security_id": 1, "price_date": D, "open": close, "high": close, "low": close,
            "close": close, "volume": 1000, "available_at": available_at,
            "recorded_at": recorded_at}


def close_as_of(data, as_of, mode="computable"):
    df = data.daily_prices([1], D, D, as_of, mode=mode)
    return None if df.empty else float(df.close.iloc[0])


@pytest.fixture
def lake(tmp_path):
    write(tmp_path, "eod_prices", [
        price(10.0, PUBLISHED, PUBLISHED + timedelta(minutes=30)),
        price(10.2, CORRECTED, CORRECTED + timedelta(minutes=30)),     # vendor restatement
    ], PRICES)
    return tmp_path


def test_backtest_sees_only_what_was_published(lake):
    data = ResearchData(str(lake))
    assert close_as_of(data, datetime(2024, 1, 15, 21, tzinfo=UTC)) is None   # before 22:00
    assert close_as_of(data, datetime(2024, 1, 16, tzinfo=UTC)) == 10.0
    assert close_as_of(data, datetime(2024, 1, 19, tzinfo=UTC)) == 10.2


def test_our_own_fix_differs_between_computable_and_recorded(lake):
    # A parser fix replayed on 1 Feb: same available_at, later recorded_at
    write(lake, "eod_prices", [price(10.25, CORRECTED, datetime(2024, 2, 1, tzinfo=UTC))], PRICES)
    data = ResearchData(str(lake))
    as_of = datetime(2024, 1, 19, tzinfo=UTC)
    assert close_as_of(data, as_of) == 10.25                     # knowable then
    assert close_as_of(data, as_of, mode="recorded") == 10.2     # what production held


def test_manifest_reproduces_a_backtest_after_new_data(lake):
    data = ResearchData(str(lake), knowledge_cutoff=datetime(2024, 1, 31, tzinfo=UTC))
    manifest = json.loads(json.dumps(data.manifest()))          # survives a JSON round trip
    write(lake, "eod_prices", [price(99.0, CORRECTED, datetime(2024, 2, 1, tzinfo=UTC))], PRICES)

    again = ResearchData.from_manifest(manifest)
    assert close_as_of(again, datetime(2024, 6, 1, tzinfo=UTC)) == 10.2
    assert again.manifest() == manifest


def test_reused_ticker_resolves_by_date(tmp_path):
    write(tmp_path, "security_identifiers", [
        {"identifier_id": 3, "security_id": 2, "id_type": "TICKER", "id_value": "OLDCO",
         "valid_from": date(2020, 1, 2), "valid_to": date(2024, 3, 1), "is_deleted": False},
        {"identifier_id": 4, "security_id": 3, "id_type": "TICKER", "id_value": "OLDCO",
         "valid_from": date(2024, 5, 1), "valid_to": None, "is_deleted": False},
    ], IDENTIFIERS)
    data = ResearchData(str(tmp_path))
    assert data.resolve_ticker("OLDCO", date(2024, 2, 15)) == 2
    assert data.resolve_ticker("OLDCO", date(2024, 4, 1)) is None
    assert data.resolve_ticker("OLDCO", date(2024, 5, 15)) == 3


def test_trade_uses_the_last_quote_strictly_before_it(tmp_path):
    t = datetime(2024, 1, 15, 14, 30, tzinfo=UTC)
    write(tmp_path, "quotes", [
        {"venue": "SIM", "symbol": "T0005", "seq": 1, "ts": t - timedelta(seconds=1),
         "quote_date": D, "bid": 9.9, "ask": 10.1},
        {"venue": "SIM", "symbol": "T0005", "seq": 2, "ts": t,             # same instant
         "quote_date": D, "bid": 10.4, "ask": 10.6},
    ], QUOTES)
    write(tmp_path, "trades", [
        {"venue": "SIM", "symbol": "T0005", "trade_id": "x", "ts": t, "trade_date": D,
         "price": 10.1, "size": 100.0, "side": "buy"},
    ], TRADES)
    df = ResearchData(str(tmp_path)).trades_with_quotes("T0005", D)
    assert df.bid.iloc[0] == 9.9
    assert round(df.effective_spread_bps.iloc[0]) == 200
```

### `tests/integration/test_platform.py`

Run after the full stack has processed the simulated period (`make demo-run`, step 10). These
are the acceptance tests for the planted scenarios.

```python
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import psycopg2
import pytest

from analytics.research_api import ResearchData

LAKE = Path(os.getenv("LAKE_PATH", "./data/lake"))
DW = os.getenv("DW_URL", "postgresql://dw_user:dw_password@localhost:5433/data_warehouse")

pytestmark = pytest.mark.skipif(not (LAKE / "silver" / "eod_prices").exists(),
                                reason="run `make demo-run` first")


def query(sql, *params):
    with psycopg2.connect(DW) as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def test_ticker_change_keeps_one_history():
    # 10 business days from 2024-03-25 to 2024-04-05, minus 2024-04-02 (stale ACME, quarantined)
    [(n,)] = query("""SELECT COUNT(*) FROM analytics.fct_eod_prices
                     WHERE security_id = 1 AND price_date BETWEEN '2024-03-25' AND '2024-04-05'""")
    assert n == 9


def test_split_day_return_is_ordinary():
    [(r,)] = query("""SELECT total_return FROM analytics.fct_daily_returns
                     WHERE security_id = 4 AND price_date = '2024-03-15'""")
    assert abs(r) < 0.2


def test_bankruptcy_has_a_minus_100_percent_delisting_return():
    [(r,)] = query("""SELECT total_return FROM analytics.fct_daily_returns
                     WHERE security_id = 2 AND return_type = 'delisting'""")
    assert r == -1


def test_universe_includes_the_bankrupt_member_only_before_delisting():
    before = query("""SELECT 1 FROM analytics.fct_universe_daily
                      WHERE security_id = 2 AND as_of_date = '2024-02-01'""")
    after = query("""SELECT 1 FROM analytics.fct_universe_daily
                     WHERE security_id = 2 AND as_of_date = '2024-03-04'""")
    assert before and not after


def test_corrections_exist_and_backtests_can_see_the_original():
    data = ResearchData(str(LAKE))
    v = data._df("""SELECT security_id, price_date, MIN(available_at) AS first_published
                    FROM eod_prices GROUP BY 1, 2 HAVING COUNT(*) > 1 LIMIT 1""")
    assert not v.empty, "no corrected prices found"
    sid, first = int(v.security_id[0]), v.first_published[0]
    d = pd.Timestamp(v.price_date[0]).date()
    early = data.daily_prices([sid], d, d, as_of=first.to_pydatetime())
    late = data.daily_prices([sid], d, d, as_of=datetime.now(timezone.utc))
    assert float(early.close[0]) != float(late.close[0])
```

## Step 9: CI

### `.github/workflows/ci.yml`

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  python:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4          # PySpark needs a JVM
        with: { distribution: temurin, java-version: "17" }
      - uses: astral-sh/setup-uv@v3
      - run: uv sync                         # installs the dev dependency group by default
      - name: Lint
        run: uv run ruff check .
      - name: Type check
        run: uv run mypy jobs/ streaming/ analytics/ tools/
      - name: Unit tests (Spark local mode, delta-rs; no Docker)
        run: uv run pytest tests/unit

  dbt:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install "dbt-postgres==1.8.*"
      - name: dbt deps and parse (compiles every model and test; needs no database)
        working-directory: dbt/
        run: |
          dbt deps
          dbt parse --profiles-dir .
```

`dbt parse` catches broken Jinja, missing refs, and bad YAML. Running models and tests needs a
database. The next step up is a CI job with a Postgres service container, a small seed of Silver
tables, and `dbt build --select state:modified+` against a saved manifest (slim CI, Pillar 12).

## Step 10: Makefile, project files, and running it

### Run order

```bash
cp .env.example .env                  # then set AIRFLOW_FERNET_KEY
make up                               # Postgres x2, Kafka, Connect, Airflow
make register-connector               # Debezium snapshots the security master into Kafka
make consumer                         # terminal 2: Kafka → Bronze, keep it running
make simulate-ticks                   # terminal 3, optional: ten minutes of trades and quotes
make vendor-files                     # writes ~125 deliveries to data/landing/
make demo-run                         # refdata + ticks → Silver, backfill prices, Gold
make test-integration                 # the acceptance tests in step 8
uv run python -m analytics.demo
```

`make demo-run` runs the jobs directly, without the scheduler, which is quicker for the six-month
backfill. To see the DAGs do the same work, unpause them in the Airflow UI at
http://localhost:8080 instead.

### `Makefile`

```makefile
.PHONY: help up down register-connector connector-status consumer simulate-ticks vendor-files \
        silver-refdata silver-ticks backfill-eod gold demo-run test test-unit test-integration \
        lint monitor-lag freshness dbt-freshness clean

EXEC := docker exec dp_airflow
REFDATA_TABLES := securities security_identifiers corporate_actions index_membership

help:                ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

up:                  ## Start the stack
	mkdir -p data/lake data/landing
	docker compose up -d --build
	@echo "Airflow: http://localhost:8080 (admin/admin)"

down:                ## Stop the stack and delete its volumes (the lake on disk stays)
	docker compose down -v

register-connector:  ## Register the Debezium connector
	curl -s -X POST http://localhost:8083/connectors -H "Content-Type: application/json" \
	  -d @infrastructure/kafka/connectors/debezium-refdata.json | python3 -m json.tool

connector-status:    ## Debezium connector and task state
	curl -s http://localhost:8083/connectors/refdata-cdc/status | python3 -m json.tool

consumer:            ## Kafka → Bronze (foreground)
	LAKE_PATH=./data/lake uv run python streaming/kafka_to_bronze.py

simulate-ticks:      ## Publish ten minutes of simulated trades and quotes
	uv run python tools/tick_simulator.py --seconds 600

vendor-files:        ## Write the simulated vendor deliveries
	uv run python tools/generate_vendor_files.py --out ./data/landing

silver-refdata:      ## CDC Bronze → Silver for the four reference tables
	for t in $(REFDATA_TABLES); do $(EXEC) python -m jobs.cdc_to_silver --table $$t || exit 1; done

silver-ticks:        ## Trades and quotes → Silver, rebuild bars
	$(EXEC) python -m jobs.ticks_to_silver

backfill-eod:        ## Land and process every delivery in the simulated period, in order
	$(EXEC) python -m jobs.land_vendor_eod --start 2024-01-01 --end 2024-06-30
	$(EXEC) python -m jobs.eod_prices_to_silver --start 2024-01-01 --end 2024-06-30

gold:                ## Silver → Postgres → dbt build, through the gold_dbt DAG in one process
	$(EXEC) airflow dags test gold_dbt 2024-06-30

demo-run: silver-refdata silver-ticks backfill-eod gold  ## Everything after the consumer has run

test: test-unit test-integration

test-unit:           ## Unit tests (no Docker)
	uv run pytest tests/unit

test-integration:    ## Acceptance tests against the running stack
	LAKE_PATH=./data/lake uv run pytest tests/integration

lint:                ## Ruff and mypy
	uv run ruff check . && uv run mypy jobs/ streaming/ analytics/ tools/

monitor-lag:         ## Consumer lag every 30 seconds
	uv run python monitoring/consumer_lag.py

freshness:           ## Freshness checks; exit code 1 means page
	LAKE_PATH=./data/lake uv run python monitoring/freshness.py

dbt-freshness:       ## dbt source freshness against the warehouse
	$(EXEC) /opt/dbt-venv/bin/dbt source freshness --project-dir /opt/dbt --profiles-dir /opt/dbt

clean:               ## Remove caches (not the lake)
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .mypy_cache .ruff_cache .pytest_cache
```

### `pyproject.toml`

```toml
[project]
name = "research-data-platform"
version = "1.0.0"
requires-python = ">=3.11,<3.12"     # PySpark 3.5 is not reliable on 3.12
dependencies = [
    "pyspark==3.5.*",
    "delta-spark==3.2.*",
    "deltalake>=0.18",
    "duckdb>=1.0",
    "pandas>=2.0",
    "pyarrow>=16",
    "confluent-kafka>=2.4",
    "psycopg2-binary>=2.9",
]

[project.optional-dependencies]
crypto = ["cryptofeed>=2.4"]

[dependency-groups]
dev = ["pytest>=8", "ruff>=0.6", "mypy>=1.10"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.mypy]
python_version = "3.11"
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = "-v --tb=short"
```

Airflow and dbt are not host dependencies. They live in the Airflow image, which keeps the host
environment small and avoids Airflow's dependency pins.

### `.env.example`

```bash
# Copy to .env. Never commit .env.
AIRFLOW_FERNET_KEY=            # python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Host-side tools
KAFKA_BROKERS=localhost:9092
LAKE_PATH=./data/lake
DW_URL=postgresql://dw_user:dw_password@localhost:5433/data_warehouse
```

## Step 11: Monitoring

### `monitoring/consumer_lag.py`

```python
"""Log Kafka consumer lag per partition every 30 seconds; ERROR above the threshold."""
from __future__ import annotations

import logging
import os
import time

from confluent_kafka import Consumer, TopicPartition

logger = logging.getLogger(__name__)
BROKERS = os.getenv("KAFKA_BROKERS", "localhost:9092")
GROUP = "bronze-writer-v1"
TOPICS = ["refdata.public.securities", "refdata.public.security_identifiers",
          "refdata.public.corporate_actions", "refdata.public.index_membership",
          "md.trades", "md.quotes"]
LAG_ALERT = 10_000


def lag_by_partition() -> dict[str, int]:
    # A consumer with the group's id can read the group's committed offsets without joining it.
    consumer = Consumer({"bootstrap.servers": BROKERS, "group.id": GROUP,
                         "enable.auto.commit": False})
    try:
        lag: dict[str, int] = {}
        metadata = consumer.list_topics(timeout=10)
        for topic in TOPICS:
            if topic not in metadata.topics:
                continue
            partitions = [TopicPartition(topic, p) for p in metadata.topics[topic].partitions]
            for tp in consumer.committed(partitions, timeout=10):
                _, high = consumer.get_watermark_offsets(tp, timeout=10)
                committed = tp.offset if tp.offset >= 0 else 0
                lag[f"{topic}[{tp.partition}]"] = high - committed
        return lag
    finally:
        consumer.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    while True:
        try:
            for key, value in lag_by_partition().items():
                (logger.error if value > LAG_ALERT else logger.info)(
                    "lag partition=%s lag=%d", key, value)
        except Exception as e:                # the monitor must not die on a broker blip
            logger.warning("lag_check_failed: %s", e)
        time.sleep(30)
```

Lag on one `md.trades` partition with the others near zero means a hot symbol, because the topic
is keyed by symbol (Pillar 7).

### `monitoring/freshness.py`

```python
"""Freshness checks, run every 15 minutes. Exit code 1 means page; warnings only log."""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb
from deltalake import DeltaTable

LAKE = Path(os.getenv("LAKE_PATH", "./data/lake"))

# (table, timestamp column, maximum age, page?)
CHECKS = [
    ("eod_prices", "recorded_at", timedelta(hours=30), True),     # one missed delivery pages
    ("security_identifiers", "_silver_at", timedelta(hours=2), True),
    ("trades", "ts", timedelta(minutes=30), False),               # quiet market or dead feed?
]


def newest(table: str, column: str) -> datetime | None:
    path = LAKE / "silver" / table
    if not (path / "_delta_log").exists():
        return None
    con = duckdb.connect()
    con.register("t", DeltaTable(str(path)).to_pyarrow_dataset())
    return con.execute(f"SELECT MAX({column}) FROM t").fetchone()[0]


def main() -> int:
    now, failed = datetime.now(timezone.utc), False
    for table, column, max_age, page in CHECKS:
        latest = newest(table, column)
        age = now - latest if latest else None
        ok = age is not None and age <= max_age
        level = "OK" if ok else ("PAGE" if page else "WARN")
        print(f"{level:4} {table}.{column} newest={latest} age={age} limit={max_age}")
        failed |= (not ok) and page
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
```

The 30-hour limit pages on Sunday morning even when Friday's delivery was fine, and the
simulated feed stops in June, so it pages 30 hours after the backfill. A production check
compares against the expected delivery time from the exchange calendar instead.

## Acceptance checklist

### Reference data and CDC
- [ ] Debezium snapshots all four tables, then streams inserts, updates, and deletes
- [ ] Inserting an overlapping ticker range in Postgres fails on the `EXCLUDE` constraint
- [ ] Changing a ticker in Postgres reaches `silver/security_identifiers` within one micro-batch run
- [ ] Deleting a source row sets `is_deleted = true` in Silver; replaying old Bronze files does not bring it back
- [ ] Silver keeps the latest event per key by `lsn`, not `updated_at`
- [ ] A malformed CDC message lands in `quarantine/`, not in Silver and not nowhere

### Vendor prices
- [ ] Every delivery waits for `_SUCCESS`; a missing delivery makes the sensor time out, not the pipeline guess
- [ ] Rerunning any day leaves Bronze, Silver, and quarantine unchanged
- [ ] `ACME` and `ACMX` form one history; `OLDCO` maps to security 2 or 3 depending on the date
- [ ] The stale `ACME` row on 2024-04-02, the negative close, and `ZZZZ` are quarantined with reasons
- [ ] Corrections add versions; `fct_eod_prices` shows the corrected value, the research API shows the original before its `available_at`
- [ ] The coverage and quarantine-rate gates fail the run when you delete half of a delivery file

### Returns and universe
- [ ] The split day for security 4 has an ordinary return; deleting the split record fails `assert_returns_explained`
- [ ] Security 2 has a -100% delisting return; securities 40, 80, ... have 0%
- [ ] The `TOP100` universe on 2024-02-01 includes security 2; on 2024-03-04 it does not
- [ ] No prices or memberships after a delisting date

### Market data
- [ ] Duplicate trades are dropped; zero prices and crossed quotes are quarantined
- [ ] A late trade changes its own minute bar after the next `ticks_to_silver` run
- [ ] `trades_with_quotes` never uses a quote stamped at or after the trade

### Reproducibility and operations
- [ ] A manifest saved today returns the same prices after you append a new correction
- [ ] `make test-unit` passes with no Docker running; CI runs it on every push
- [ ] `make monitor-lag` shows per-partition lag; stopping the consumer makes it grow
- [ ] `make freshness` exits 1 when you stop loading prices for more than 30 hours
- [ ] `make up` starts the stack from a clean checkout (with `.env` holding `AIRFLOW_FERNET_KEY`)

## Common challenges and approaches

| Challenge | Approach |
|---|---|
| Kafka Connect cannot reach the broker ("Connection to node -1 (localhost/127.0.0.1:9092)") | The broker advertised `localhost`, which inside a container means the container itself. Advertise `kafka:29092` to containers and `localhost:9092` to the host |
| Debezium connector keeps restarting | Check `wal_level=logical`, that the publication exists (`\dRp` in psql), and `GET /connectors/refdata-cdc/status` for the stack trace |
| Prices in Bronze CDC look like `"AeJA"` | Debezium's default `decimal.handling.mode=precise` encodes `NUMERIC` as base64 bytes. Set it to `string` and cast in Silver |
| `listed_on` arrives as `18263` | Debezium encodes `DATE` as days since 1970-01-01. Convert with `date_from_unix_date` |
| `ClassNotFoundException: delta.DefaultSource` | You ran the job with `spark-submit`, so `configure_spark_with_delta_pip` came too late. Run `python -m jobs.<name>`, or pass `--packages io.delta:delta-spark_2.12:3.2.0` to `spark-submit` |
| `Illegal Parquet type: INT64 (TIMESTAMP(NANOS,true))` | pandas wrote nanosecond timestamps. Write with `coerce_timestamps="us"` |
| Rows vanish between validation and quarantine | `filter(cond)` and `filter(~cond)` both drop rows where `cond` is NULL. Wrap conditions in `coalesce(cond, false)` |
| `trade_date` differs between laptop and CI | Session time zone. Set `spark.sql.session.timeZone=UTC`, and pin `TZ=UTC` in tests |
| Streaming job reprocesses nothing after you changed its logic | The checkpoint marks the old files as done. Delete `_checkpoints/<job>` and rerun; the idempotent merges make the full replay safe |
| Streaming job fails on a half-written Bronze file | Write to a hidden temp name (`.name.tmp`) and rename. Spark ignores names starting with `.` or `_` |
| delta-rs or DuckDB cannot read a table Spark wrote | The table uses a feature the reader lacks (deletion vectors, for example). Check `DESCRIBE DETAIL` for reader features and keep them off, or upgrade `deltalake` |
| DuckDB shows duplicate or stale Silver rows | You globbed `*.parquet` under a Delta table. Read through the Delta log (`DeltaTable(...).to_pyarrow_dataset()` or `delta_scan`) |
| Every vendor row is `unmapped_ticker` | `silver/security_identifiers` is empty or stale: run `make silver-refdata` before the backfill, and check that the consumer landed the CDC snapshot |
| A month of returns at -50% | A split is missing from `corporate_actions`, or the ex-date is wrong. `assert_returns_explained` fails the build; fix the action, then rebuild Gold |
| Backtest results change when rerun next week | It read the latest versions. Use `ResearchData.from_manifest` with a pinned cutoff and table versions |
| Delta `MERGE` rewrites the whole trades table | The merge condition needs literal partition values (`t.trade_date IN (...)`); a join on the column alone does not prune files |
| Airflow sees an empty lake while the host consumer writes files | Bind-mount `./data/lake:/data/lake`; a named Docker volume is a different directory |
| `pip install dbt-utils` does nothing useful | `dbt_utils` is a dbt package. List it in `packages.yml` and run `dbt deps` |
| Laptop runs out of memory during the DAG runs | Each Spark task starts a JVM. Keep `max_active_tasks_per_dag` low and chain Spark tasks |

## In the interview

| Question you will get | Where this project answers it |
|---|---|
| "How do you make a backtest free of look-ahead bias?" | `available_at` on every version, `announced_at` on corporate actions, the strict as-of join, and `split_adjusted_closes` as of a date |
| "A vendor restates last week's prices. What happens?" | A new version with a later `available_at`; Gold shows the new value; backtests before the restatement still see the old one |
| "What is survivorship bias and how do you prevent it?" | Membership with date ranges, delisted securities kept, delisting returns, and two dbt tests |
| "A ticker changed. How does history survive?" | Internal `security_id`, identifiers with validity ranges, the `EXCLUDE` constraint, resolution by the row's own date |
| "How do you make the pipeline idempotent?" | Offset-named Bronze files, partition replace for landing, LSN-guarded `MERGE`, insert-only versions, `replaceWhere` for bars |
| "How would you reproduce a backtest from a year ago?" | The manifest: Delta versions plus knowledge cutoff. Mention Delta log retention and `VACUUM`, which can delete the files an old version needs |
| "What would you change at 100x the data?" | Partition and cluster `eod_prices` by date and `security_id`, incremental warehouse loads keyed on `recorded_at`, ticks in ClickHouse or kdb+-style stores, per-tenant quotas (Pillar 11 sections 9 to 11) |

Run it before you show it, and say which parts you ran.

## Extensions

1. **Exchange calendars.** Replace the weekday rule with
   [`exchange_calendars`](https://github.com/gerrymanoim/exchange_calendars) in the generator,
   `dim_date`, the Airflow business-day check, and the freshness limits.
2. **Bitemporal identifiers.** Give the Silver mapping tables `recorded_at` versions like
   `eod_prices`, so you can answer "which mapping did we use on 2024-02-15?" after a correction.
3. **Second vendor.** Add a second price feed, reconcile it against the first with a tolerance,
   and record which source won each disagreement.
4. **Iceberg instead of Delta.** Rebuild Silver on Apache Iceberg and compare the snapshot-pinning
   API with Delta versions (Pillar 10).
5. **Schema Registry and Avro.** Move `md.trades` to Avro with BACKWARD compatibility and break
   it on purpose (Pillar 7).
6. **A tick store.** Load `trades` and `quotes` into QuestDB or ClickHouse and compare as-of join
   speed with DuckDB (Pillar 4).
7. **Feature store.** Compute a momentum feature from `fct_daily_returns` as computable at each
   date, store it with `available_at`, and backtest it through the manifest (Pillar 11 section 10).
8. **Real crypto symbols.** Map venue symbols from `cryptofeed_producer.py` to `security_id`
   with validity ranges, as for tickers.

## Open-source projects to study

Read how these projects handle the same problems, then compare their choices with yours.

| Project | What to look at |
|---|---|
| [microsoft/qlib](https://github.com/microsoft/qlib) | Data collectors, its binary storage format, the point-in-time database for fundamentals, and the expression engine for features |
| [man-group/ArcticDB](https://github.com/man-group/ArcticDB) | Versioned dataframe storage on S3 or LMDB: how it snapshots and reads "as of" a version, the same idea as the manifest here |
| [bmoscon/cryptofeed](https://github.com/bmoscon/cryptofeed) | Normalizing many exchange feeds into one schema, and its backends for Kafka, Redis, Postgres, and QuestDB |
| [nautechsystems/nautilus_trader](https://github.com/nautechsystems/nautilus_trader) | The Parquet data catalog and how tick and order-book data are typed and stored |
| [QuantConnect/Lean](https://github.com/QuantConnect/Lean) | Data formats, factor files for splits and dividends, and map files for ticker changes |
| [OpenBB-finance/OpenBB](https://github.com/OpenBB-finance/OpenBB) | Provider abstraction: one interface over many data vendors |
| [questdb/questdb](https://github.com/questdb/questdb) | A time-series database with `ASOF JOIN` and `SAMPLE BY` for bars |
| [josephmachado/data_engineering_best_practices](https://github.com/josephmachado/data_engineering_best_practices) | Idempotency, tests, CI/CD, and data quality checks in a small project; check this capstone against it |
