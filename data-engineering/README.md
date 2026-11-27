# 🏗️ Data Engineering Mastery

> The data skills a Senior Software Engineer on a data-heavy team is expected to have:
> *SQL mastery · PostgreSQL internals · query optimization · columnar analytics ·
> ETL/ELT with Airflow + dbt · Spark batch · Kafka streaming · Delta Lake ·
> end-to-end capstone platform · Delta Lake vs Apache Iceberg*

---

## 🎯 What You Will Build

By the end of this course you will have built and can demo:

| Deliverable | Skills Demonstrated |
|-------------|--------------------|
| SQL analytics portfolio (cohorts, funnels, RFM, retention) | Advanced SQL, window functions |
| PostgreSQL-tuned schema with indexes + partitioning | DB internals, EXPLAIN ANALYZE |
| Airflow + dbt ELT pipeline with incremental models | Pipeline orchestration, data modeling |
| PySpark batch job reading/writing Delta Lake | Distributed processing, data lakes |
| Kafka producer + consumer with idempotent upsert | Streaming, at-least-once semantics |
| **Capstone blueprint**: Bronze → Silver → Gold data platform | All pillars combined |

---

## 🧭 Entry Points by Experience Level

| Your background | Start here |
|-----------------|------------|
| New to data engineering | Pillar 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → Capstone |
| Know SQL, new to pipelines | Pillar 3 (skim) → 4 → 5 → 6 → 7 |
| Know Spark, weak on SQL/DB | Pillar 1 → 2 → 3 → then Capstone |
| Interviewing soon | Pillars 1 → 2 → 3 → 7 → 5 → 11; read the Capstone's design, skip building it; Pillar 10 last |

---

## 🚨 Cross-Pillar Challenges & Canonical Approaches

Every pillar has its own `## ⚠️ Common Challenges & Approaches` table.
Here is the **master index** of the hardest, most interview-critical problems:

| Challenge | Pillar | Canonical Approach |
|-----------|--------|--------------------|
| **Duplicates after pipeline re-run** | 5, Capstone | `INSERT ... ON CONFLICT DO UPDATE` (upsert); never plain `INSERT` for idempotent loads |
| **Look-ahead bias in backtesting** | 11 | Bi-temporal table: `valid_time` + `system_time`; query with `WHERE system_start <= :as_of AND system_end > :as_of` |
| **Schema change from upstream breaks pipeline** | 8, Capstone | Bronze accepts raw (schema-on-read); Silver enforces + quarantines; never block ingestion on schema |
| **NULL trap — `col = NULL` returns nothing** | 1 | Use `IS NULL` / `IS NOT NULL`; `COALESCE` for defaults |
| **Function on indexed column defeats index** | 3 | Use functional index or rewrite query without wrapping the column |
| **Leading wildcard `LIKE '%...'` does full scan** | 3 | Add `pg_trgm` GIN index; or switch to full-text `tsvector`/`tsquery` |
| **Stale planner statistics → wrong query plan** | 2, 3 | Run `ANALYZE`; increase `default_statistics_target`; add `CREATE STATISTICS` for correlated columns |
| **Kafka consumer can't keep up (lag growing)** | 7 | Scale consumer instances (up to partition count); fetch bigger batches (`consume(num_messages=…)`; `max.poll.records` in the Java client); profile processing code |
| **Duplicate Kafka messages after rebalance** | 7 | `enable.auto.commit=false`; commit offset only after successful processing (at-least-once); make the write an idempotent upsert |
| **Hard deletes missing downstream** | 8, Capstone | `updated_at` batch extraction cannot see deletes; use CDC and carry `op = "d"` through as a soft-delete marker |
| **Spark data skew (one partition does all the work)** | 6 | Detect with `groupBy(spark_partition_id()).count()`; fix by salting the skewed key |
| **Too many small files in data lake** | 8 | Periodic `OPTIMIZE` / `rewrite_data_files`; target 128 MB–1 GB per file; Airflow maintenance DAG |
| **Delta table unreadable by Snowflake/Athena** | 10 | Enable UniForm on Delta 3.0+; or use Apache Iceberg natively |
| **Backpressure — fast producer overwhelms consumer** | 7, 11 | Kafka lag is natural backpressure; `maxOffsetsPerTrigger` in Spark Streaming; bounded queues |
| **Fan-out to many consumers** | 11 | Write to Kafka output topics; each consumer group gets its own independent offset |
| **Connection pool exhaustion** | 2 | PgBouncer in `transaction` mode; never raise `max_connections` without a pooler |
| **DLQ messages pile up unreprocessed** | 7 | Build DLQ replay consumer; alert on DLQ size; fix root cause then replay from timestamp |

---

## 🗺️ 11 Pillars

| # | Pillar | Folder | Effort |
|---|--------|--------|--------|
| 1 | SQL Fundamentals & Advanced SQL | `01-sql-fundamentals/` | 2 weeks |
| 2 | PostgreSQL Deep Dive | `02-postgresql-deep-dive/` | 2 weeks |
| 3 | Query Optimization | `03-query-optimization/` | 1 week |
| 4 | Analytical & Columnar Stores | `04-analytical-stores/` | 1 week |
| 5 | ETL / ELT Pipelines (Airflow, dbt) | `05-etl-elt-pipelines/` | 2 weeks |
| 6 | Batch Processing (Spark, Polars) | `06-batch-processing/` | 2 weeks |
| 7 | Streaming Data (Kafka, Flink) | `07-streaming-data/` | 2 weeks |
| 8 | Large-Scale Data Processing | `08-large-scale-processing/` | 1 week |
| 9 | 🏗️ Capstone — Full Data Platform | `09-capstone/` | 2 weeks |
| 10 | Delta Lake vs Apache Iceberg | `10-databricks-vs-iceberg/` | 1 week |
| 11 | 🏗️ System Design for Data Engineers | `11-system-design/` | 1 week |

**Supplementary Deep Dives:**

| Topic | Folder |
|-------|--------|
| 🔍 MySQL vs PostgreSQL — Deep Comparison | [`mysql-vs-postgresql/`](mysql-vs-postgresql/README.md) |

**Total: ~17 weeks part-time (2–3 hrs/day)**

---

## 📅 Master Schedule

```
Week 01–02 → 01 SQL Fundamentals & Advanced SQL
Week 03–04 → 02 PostgreSQL Deep Dive
Week 05    → 03 Query Optimization
Week 06    → 04 Analytical & Columnar Stores
Week 07–08 → 05 ETL/ELT Pipelines
Week 09–10 → 06 Batch Processing
Week 11–12 → 07 Streaming Data
Week 13    → 08 Large-Scale Data Processing
Week 14–15 → 09 Capstone Project
Week 16    → 10 Delta Lake vs Apache Iceberg
Week 17    → 11 System Design for Data Engineers
```

---

## ✅ Progress Tracker

- [ ] 01 SQL Fundamentals & Advanced SQL
- [ ] 02 PostgreSQL Deep Dive
- [ ] 03 Query Optimization
- [ ] 04 Analytical & Columnar Stores
- [ ] 05 ETL / ELT Pipelines
- [ ] 06 Batch Processing
- [ ] 07 Streaming Data
- [ ] 08 Large-Scale Data Processing
- [ ] 09 Capstone — End-to-End Data Platform
- [ ] 10 Delta Lake vs Apache Iceberg
- [ ] 11 System Design for Data Engineers

---

## 📚 Free Core Resources

| Resource | Covers | Link |
|----------|--------|------|
| PostgreSQL Official Docs | SQL, indexes, internals | https://www.postgresql.org/docs/current/ |
| [SQLZoo](https://sqlzoo.net/) | SQL from basics to advanced | https://sqlzoo.net/ |
| [Mode SQL Tutorial](https://mode.com/sql-tutorial/) | Analytics SQL | https://mode.com/sql-tutorial/ |
| [pgexercises.com](https://pgexercises.com/) | PostgreSQL exercises | https://pgexercises.com/ |
| [use-the-index-luke.com](https://use-the-index-luke.com/) | Index internals, query optimization (same author as *SQL Performance Explained*) | https://use-the-index-luke.com/ |
| [*Learning Spark 2nd Ed*](https://www.databricks.com/resources/ebook/learning-spark-lightning-fast-data-analytics) | PySpark end-to-end | Free PDF via Databricks |
| [*Kafka: The Definitive Guide 2nd Ed*](https://www.confluent.io/resources/kafka-the-definitive-guide-v2/) | Kafka deep dive | Free PDF via Confluent |
| [*Architecture Patterns with Python*](https://www.cosmicpython.com/) | ETL patterns, testing | https://www.cosmicpython.com/ |
| [*The Data Engineering Cookbook*](https://github.com/andkret/Cookbook) | ETL, pipelines, modern stack | Free PDF on GitHub |
| [Airflow Official Docs](https://airflow.apache.org/docs/) | Pipeline orchestration | https://airflow.apache.org/docs/ |
| [dbt Official Docs](https://docs.getdbt.com/) | ELT transformations | https://docs.getdbt.com/ |
| [Confluent Developer](https://developer.confluent.io/) | Kafka courses & tutorials | https://developer.confluent.io/ |
| [Delta Lake Docs](https://docs.delta.io/) | ACID data lakes | https://docs.delta.io/ |
| [DuckDB Docs](https://duckdb.org/docs/) | Local analytics | https://duckdb.org/docs/ |

> 💡 **Optional paid books** (excellent if available via library/O'Reilly trial):
> *Designing Data-Intensive Applications* (Kleppmann), *Fundamentals of Data Engineering* (Reis & Housley),
> *Learning SQL* (Beaulieu), *SQL Performance Explained* (Winand),
> *Apache Iceberg: The Definitive Guide* (free PDF at iceberg.apache.org)

---

## 🐙 Curated GitHub Practice Repos

> See **[GITHUB_RESOURCES.md](GITHUB_RESOURCES.md)** for the full research with star counts, gap analysis, and per-pillar mapping.

| Repo | ⭐ | Best For |
|------|----|---------|
| [danielbeach/data-engineering-practice](https://github.com/danielbeach/data-engineering-practice) | 3k | 10 hands-on exercises: PySpark, DuckDB, Polars, GE, Postgres |
| [DataTalksClub/data-engineering-zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp) | 47k | Free 9-week structured course (Airflow, BigQuery, dbt, Spark, Kafka) |
| [andkret/Cookbook](https://github.com/andkret/Cookbook) | 15.6k | The Data Engineering Cookbook — reference for system design |
| [datastacktv/data-engineer-roadmap](https://github.com/datastacktv/data-engineer-roadmap) | 12.8k | Visual roadmap — self-assessment against target role |
| [NUKnightLab/sql-mysteries](https://github.com/NUKnightLab/sql-mysteries) | 2.3k | SQL murder mystery — fun post-Pillar-1 checkpoint |
| [josephmachado/efficient_data_processing_spark](https://github.com/josephmachado/efficient_data_processing_spark) | 397 | Spark optimization exercises (broadcast, skew, Catalyst) |
| [delta-io/delta-examples](https://github.com/delta-io/delta-examples) | 242 | Runnable Delta Lake code for Pillars 8 & 10 |
| [dbt-labs/jaffle-shop-classic](https://github.com/dbt-labs/jaffle-shop-classic) | 543 | Official dbt reference project — compare your Pillar 5 setup |
| [ssp-data/practical-data-engineering](https://github.com/ssp-data/practical-data-engineering) | 833 | Alternative capstone (Delta Lake + dbt + Trino) |

---

## 🏗️ Capstone — End-to-End Data Platform

An e-commerce analytics platform that:
- Ingests raw orders/events from Kafka (streaming) **and** batch API pulls via Airflow
- Cleans and deduplicates into a Bronze/Silver/Gold Delta Lake
- Runs nightly PySpark batch jobs to aggregate data
- Runs dbt incremental models to build a star schema in PostgreSQL
- Orchestrates all jobs with Apache Airflow (TaskFlow API, retries, alerting)
- Serves ad-hoc analytics via DuckDB directly on Parquet files
- Includes unit tests, integration tests, and a CI workflow

See [09-capstone/README.md](09-capstone/README.md) for the full implementation.

---

## 🛠️ Local Dev Setup (All Pillars)

```bash
# Prerequisites: Docker, Python 3.11+, uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone and install
git clone <your-repo> && cd data-engineering
uv init && uv add duckdb polars pandas pyarrow sqlalchemy psycopg2-binary \
    apache-airflow confluent-kafka delta-spark pyspark dbt-postgres \
    great-expectations pytest ruff mypy

# Start PostgreSQL for SQL pillars 1–3
docker run -d --name de_postgres \
  -e POSTGRES_PASSWORD=pass -p 5432:5432 postgres:16

# Full capstone stack (pillars 5–9)
cd 09-capstone && docker-compose up -d
```

---

## 🔑 The Big Picture

```
                    ┌─────────────────────────────────────────────┐
                    │           DATA SOURCES                       │
                    │  Web events · DB changes · Files · APIs      │
                    └────────────┬────────────────────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                   ▼
         STREAMING           BATCH               MICRO-BATCH
         (Kafka)          (Files/DB)          (Spark Streaming)
              │                  │                   │
              └──────────────────┼───────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     PROCESSING LAYER     │
                    │  Spark · dbt · Polars    │
                    └────────────┬────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              ▼                  ▼                   ▼
         DATA LAKE          DATA WAREHOUSE       OLTP DB
         (Parquet/          (Snowflake/          (PostgreSQL)
          DeltaLake)         BigQuery/DuckDB)
              │                  │                   │
              └──────────────────┼───────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │    SERVING LAYER         │
                    │  SQL · APIs · Dashboards │
                    └─────────────────────────┘
```
