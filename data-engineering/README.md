# Data engineering

A self-study course on the data skills a senior software engineer on a data platform team is expected to have: SQL and PostgreSQL internals, query optimization, columnar and time-series stores, ETL/ELT with Airflow and dbt, Spark and Polars batch processing, Kafka streaming, Delta Lake and Iceberg, system design, and running all of it in production.

It is written against the [WorldQuant Senior Software Engineer posting](https://job-boards.greenhouse.io/worldquant/jobs/4672066006) (data platform team, Hanoi or Ho Chi Minh City). [WORLDQUANT_PREP.md](WORLDQUANT_PREP.md) maps each line of that posting to the pillars that cover it, with a three-week plan and a story bank. The software engineering half of the posting (Python internals, algorithms, API design, leadership) is in the [Quant SWE course](../quant-swe-course/README.md) in this repository.

## What you will build

| Deliverable | Skills it shows |
|-------------|-----------------|
| SQL analytics portfolio (cohorts, funnels, RFM, retention) | Window functions, CTEs, NULL handling |
| PostgreSQL schema with indexes and partitioning, tuned from real plans | MVCC, index design, `EXPLAIN (ANALYZE, BUFFERS)` |
| Trades-to-quotes as-of join in DuckDB, Polars, and PostgreSQL | Time-series joins without look-ahead |
| Airflow and dbt ELT pipeline with incremental models | Orchestration, idempotency, data modeling |
| PySpark batch job reading and writing Delta Lake | Distributed processing, skew, small files |
| Kafka producer and consumer with idempotent upserts | At-least-once delivery, lag, DLQs |
| Capstone: research data platform for a security master, vendor prices, and ticks | All pillars combined, plus point-in-time correctness |
| Instrumented pipeline, a game-day incident, and its post-mortem | Observability, SLOs, incident response |

## Where to start

| Your background | Path |
|-----------------|------|
| New to data engineering | Pillars 1 to 8 in order, then the capstone, then 11 and 12 |
| Know SQL, new to pipelines | Skim 3, then 4, 5, 6, 7, 8, 11, 12 |
| Know Spark, weak on SQL and databases | 1, 2, 3, MySQL vs PostgreSQL, then the capstone |
| Interviewing soon | Follow the three-week plan in [WORLDQUANT_PREP.md](WORLDQUANT_PREP.md); read the capstone's design without building it |

## Pillars

| # | Pillar | Folder | Effort |
|---|--------|--------|--------|
| 1 | SQL fundamentals and advanced SQL | [`01-sql-fundamentals/`](01-sql-fundamentals/README.md) | 2 weeks |
| 2 | PostgreSQL deep dive | [`02-postgresql-deep-dive/`](02-postgresql-deep-dive/README.md) | 2 weeks |
| 3 | Query optimization | [`03-query-optimization/`](03-query-optimization/README.md) | 1 week |
| 4 | Analytical, columnar, and time-series stores | [`04-analytical-stores/`](04-analytical-stores/README.md) | 1 week |
| 5 | ETL/ELT pipelines (Airflow, dbt) | [`05-etl-elt-pipelines/`](05-etl-elt-pipelines/README.md) | 2 weeks |
| 6 | Batch processing (Spark, Polars) | [`06-batch-processing/`](06-batch-processing/README.md) | 2 weeks |
| 7 | Streaming data (Kafka, Spark Structured Streaming) | [`07-streaming-data/`](07-streaming-data/README.md) | 2 weeks |
| 8 | Large-scale processing (Delta Lake, CDC, data quality) | [`08-large-scale-processing/`](08-large-scale-processing/README.md) | 1 week |
| 9 | Capstone: end-to-end data platform | [`09-capstone/`](09-capstone/README.md) | 2 weeks |
| 10 | Delta Lake vs Apache Iceberg | [`10-databricks-vs-iceberg/`](10-databricks-vs-iceberg/README.md) | 1 week |
| 11 | System design for data engineers, including reference data | [`11-system-design/`](11-system-design/README.md) | 1 week |
| 12 | Running a data platform in production | [`12-production-operations/`](12-production-operations/README.md) | 1 week |

Supplementary: [MySQL vs PostgreSQL](mysql-vs-postgresql/README.md), a side-by-side comparison with a migration guide and an interview cheat sheet.

Supplementary: [PostgreSQL internals](postgresql-internals/README.md), read after pillars 2 and 3: buffers and the page cache, HOT updates and fillfactor, WAL and checkpoints, transaction ID wraparound, autovacuum thresholds, lock queues and deadlocks, generic plans, and point-in-time recovery.

Total: about 18 weeks part-time at 2 to 3 hours a day.

Every pillar has the same shape: an "In 60 seconds" summary with a "Do not confuse" table, worked sections with runnable code, exercises, ten or more interview questions with hidden answers, and a table of common problems and fixes.

## Schedule

| Weeks | Pillar |
|-------|--------|
| 1-2 | 1: SQL fundamentals and advanced SQL |
| 3-4 | 2: PostgreSQL deep dive |
| 5 | 3: Query optimization |
| 6 | 4: Analytical, columnar, and time-series stores |
| 7-8 | 5: ETL/ELT pipelines |
| 9-10 | 6: Batch processing |
| 11-12 | 7: Streaming data |
| 13 | 8: Large-scale processing |
| 14-15 | 9: Capstone |
| 16 | 10: Delta Lake vs Apache Iceberg |
| 17 | 11: System design |
| 18 | 12: Production operations |

## Progress tracker

- [ ] 01 SQL fundamentals and advanced SQL
- [ ] 02 PostgreSQL deep dive
- [ ] 03 Query optimization
- [ ] 04 Analytical, columnar, and time-series stores
- [ ] 05 ETL/ELT pipelines
- [ ] 06 Batch processing
- [ ] 07 Streaming data
- [ ] 08 Large-scale processing
- [ ] 09 Capstone
- [ ] 10 Delta Lake vs Apache Iceberg
- [ ] 11 System design for data engineers
- [ ] 12 Running a data platform in production

## Problems that come up in every interview

Each pillar has its own table of common problems. These are the ones worth knowing cold, with where to read more.

| Problem | Pillar | Approach |
|---------|--------|----------|
| Duplicates after a pipeline re-run | 5, 9 | Upsert on the natural key (`INSERT ... ON CONFLICT DO UPDATE`, `MERGE`) or overwrite the partition; never a blind append |
| Look-ahead bias in a backtest | 4, 11 | Bitemporal tables (`valid_date` plus `system_start`/`system_end`); as-of joins on publication time, not period time |
| Survivorship bias | 11 | Keep delisted securities and their final returns; store universe membership with date ranges |
| Ticker changed and history split in two | 11 | Key history by an internal security ID; map external identifiers with validity ranges |
| Upstream schema change breaks the pipeline | 7, 8 | Bronze stores raw data; Silver enforces the schema and quarantines bad rows; Schema Registry checks compatibility |
| `col = NULL` returns nothing; `NOT IN` returns nothing | 1 | `IS NULL`; `NOT EXISTS` instead of `NOT IN` when the subquery can return NULL |
| A function on an indexed column skips the index | 3 | Expression index, or rewrite as a range on the raw column |
| Stale statistics flip the plan | 2, 3 | `ANALYZE` after bulk loads; higher statistics target; `CREATE STATISTICS` for correlated columns |
| Kafka lag keeps growing | 7 | More consumers (up to the partition count), bigger batches, check per-partition lag for hot keys and poison messages |
| Duplicates after a consumer rebalance | 7 | Commit offsets only after the write; make the write idempotent |
| Hard deletes never reach downstream | 8, 9 | `updated_at` extraction cannot see deletes; use CDC and carry deletes as soft-delete markers |
| One Spark task runs for an hour | 6 | Skew: AQE skew join, salting, or handling hot keys separately |
| Thousands of small files | 4, 8 | Write fewer, larger files; compact with `OPTIMIZE` or `rewrite_data_files`; target 128 MB to 1 GB |
| Job succeeded, data is wrong | 12 | Data checks between layers that block publishing: row counts against expectation, uniqueness, freshness |
| Postgres runs out of connections | 2 | PgBouncer in transaction mode; keep `max_connections` modest |

## Free core resources

| Resource | Covers |
|----------|--------|
| [PostgreSQL documentation](https://www.postgresql.org/docs/current/) | SQL, indexes, internals |
| [use-the-index-luke.com](https://use-the-index-luke.com/) | Index internals and query optimization (the full text of *SQL Performance Explained*) |
| [pgexercises.com](https://pgexercises.com/) and [SQLZoo](https://sqlzoo.net/) | SQL practice |
| [*Learning Spark*, 2nd edition](https://www.databricks.com/resources/ebook/learning-spark-lightning-fast-data-analytics) | PySpark (free PDF from Databricks) |
| [*Kafka: The Definitive Guide*, 2nd edition](https://www.confluent.io/resources/kafka-the-definitive-guide-v2/) | Kafka (free PDF from Confluent) |
| [*Architecture Patterns with Python*](https://www.cosmicpython.com/) | Testable pipeline and service code |
| [Airflow](https://airflow.apache.org/docs/), [dbt](https://docs.getdbt.com/), [Delta Lake](https://docs.delta.io/), [Iceberg](https://iceberg.apache.org/docs/latest/), [DuckDB](https://duckdb.org/docs/), [ClickHouse](https://clickhouse.com/docs) docs | Tool references |
| [Google SRE book](https://sre.google/sre-book/table-of-contents/) | SLOs, alerting, post-mortems |

Paid books worth borrowing from a library or an O'Reilly trial: *Designing Data-Intensive Applications* (Kleppmann), *Fundamentals of Data Engineering* (Reis and Housley), *SQL Performance Explained* (Winand). *Apache Iceberg: The Definitive Guide* is free from the Iceberg site.

[GITHUB_RESOURCES.md](GITHUB_RESOURCES.md) lists practice repositories with exercises, mapped to pillars.

## Capstone

A research data platform of the kind a quant firm's data team runs:

- a PostgreSQL security master (identifiers with validity ranges, corporate actions, index membership) streamed into the lake with Debezium and Kafka
- vendor end-of-day price files landed by Airflow, mapped from ticker to `security_id` as of each row's date, and stored as append-only versions with `available_at` and `recorded_at`
- simulated trades and quotes (or real crypto feeds through cryptofeed), deduplicated, quarantined, and rolled into 1-minute bars that late trades can correct
- dbt Gold models for latest prices, total returns with delisting returns, and a point-in-time universe, with tests that catch missing splits and survivorship bias
- a DuckDB research API that reads "as computable" or "as recorded", as-of-joins trades to quotes, and pins table versions in a backtest manifest

The seed data plants a ticker change, a reused ticker, splits, dividends, a bankruptcy, vendor corrections, and bad ticks, and each one has an acceptance test. The unit tests (Spark, Delta, and the research API) pass; the full Docker stack has not been run end to end. See [09-capstone/README.md](09-capstone/README.md).

## Local setup

```bash
# Prerequisites: Docker, Python 3.11+, uv
curl -LsSf https://astral.sh/uv/install.sh | sh

cd data-engineering
uv init && uv add duckdb polars pandas pyarrow sqlalchemy psycopg2-binary \
    apache-airflow confluent-kafka delta-spark pyspark dbt-postgres \
    great-expectations pytest ruff mypy

# PostgreSQL for pillars 1-3
docker run -d --name de_postgres \
  -e POSTGRES_PASSWORD=pass -p 5432:5432 postgres:16

# Full capstone stack (pillars 5-9): build the project from 09-capstone/README.md, then
make up && make register-connector
```

## How the pieces fit

```
                    ┌─────────────────────────────────────────────┐
                    │                DATA SOURCES                 │
                    │  Vendor files · DB changes · APIs · Events  │
                    └────────────┬────────────────────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                  ▼
          STREAMING            BATCH           CHANGE CAPTURE
          (Kafka)         (Files, APIs, DB)    (Debezium → Kafka)
              │                  │                  │
              └──────────────────┼──────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     PROCESSING LAYER    │
                    │  Spark · dbt · Polars   │
                    └────────────┬────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                  ▼
          DATA LAKE         WAREHOUSE /          OLTP / REFERENCE
       (Parquet, Delta,    TIME SERIES           (PostgreSQL:
          Iceberg)      (Snowflake, ClickHouse,  security master,
                             DuckDB)             corporate actions)
              │                  │                  │
              └──────────────────┼──────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │      SERVING LAYER      │
                    │ SQL · APIs · Exports ·  │
                    │ Streams · Dashboards    │
                    └─────────────────────────┘

        Observability, data checks, lineage, and CI/CD cover every box (Pillar 12).
```
