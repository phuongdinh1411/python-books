# 🔍 GitHub Resources for Data Engineering — Curated Research

> Researched by exploring GitHub search, topic pages, and individual repos.
> Sorted by **value to this course** (not just star count).
> Reference repo: [shiningflash/data-engineering-practice-problems](https://github.com/shiningflash/data-engineering-practice-problems) ⭐ 14

---

## ⭐ Tier 1 — Must-Use (Directly Complement This Course)

### 1. `danielbeach/data-engineering-practice` ⭐ 3k | 🍴 905
**→ [github.com/danielbeach/data-engineering-practice](https://github.com/danielbeach/data-engineering-practice)**

The closest match to what you already have — 10 hands-on exercises with real data files and Docker environments.

| Exercise | What It Tests |
|----------|--------------|
| 1 — Download files via HTTP | Python `requests`, file I/O |
| 2 — Web scraping + Pandas | `BeautifulSoup`, cumulative stats |
| 3 — Boto3 + S3 | AWS SDK, S3 download |
| 4 — JSON → CSV, ragged directories | File traversal, type conversion |
| 5 — Data modeling in Postgres | Schema design, indexes, Python + psycopg2 |
| 6 — PySpark ingestion + aggregation | Spark DataFrames, group-by |
| 7 — PySpark built-in functions | `pyspark.sql.functions` patterns |
| 8 — DuckDB analytics + transforms | DuckDB queries on files |
| 9 — Polars lazy computation | Lazy evaluation, streaming |
| 10 — Data Quality with Great Expectations | GE checkpoints, catching silent bugs |

**Gap it fills:** Pillars 1, 4, 6 — runnable exercises with Docker, real data files, GE validation.

---

### 2. `DataTalksClub/data-engineering-zoomcamp` ⭐ 47k | 🍴 9.1k
**→ [github.com/DataTalksClub/data-engineering-zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp)**

Free 9-week structured course with homework, videos, and cohorts. The closest thing to a university-grade DE curriculum online.

| Week/Module | Topic |
|-------------|-------|
| 01 | Docker + Terraform + GCP setup |
| 02 | Workflow orchestration (Airflow / Kestra) |
| 03 | Data warehouse (BigQuery) |
| 04 | Analytics engineering (dbt) |
| 05 | Data platforms |
| 06 | Batch processing (Spark) |
| 07 | Streaming (Kafka + Flink) |

**Gap it fills:** Pillars 5, 6, 7 — structured homework problems, real datasets (NYC Taxi), cloud-native perspective (BigQuery/GCP). Also great for Terraform/infra setup which this course doesn't cover.

---

### 3. `andkret/Cookbook` ⭐ 15.6k | 🍴 2.8k
**→ [github.com/andkret/Cookbook](https://github.com/andkret/Cookbook)**

The *Data Engineering Cookbook* — already listed in this course's resources but worth highlighting what's inside.

Sections include: Fundamentals, Advanced Skills, Platform & Tools, Stream Processing, Data Visualization, Machine Learning, Data Science. Free PDF + code examples.

**Gap it fills:** Reference during system design interviews. The "Platform & Tools" section maps directly to Pillar 11.

---

### 4. `ssp-data/practical-data-engineering` ⭐ 833 | 🍴 ~200
**→ [github.com/ssp-data/practical-data-engineering](https://github.com/ssp-data/practical-data-engineering)**

Real-estate end-to-end project: scrapes listings → stores in Delta Lake → dbt transforms → serves via Trino. Very similar in spirit to this course's capstone but with a different domain and stack.

**Gap it fills:** Pillar 9 (Capstone) alternative implementation — good to compare approaches.

---

### 5. `alanchn31/Data-Engineering-Projects` ⭐ 1.1k | 🍴 ~300
**→ [github.com/alanchn31/Data-Engineering-Projects](https://github.com/alanchn31/Data-Engineering-Projects)**

Collection of end-to-end DE projects with different stacks: Airflow + Postgres, Spark + S3, Kafka + Cassandra, Redshift, etc. Each project is self-contained with Docker Compose.

**Gap it fills:** Pillars 5, 7 — alternative pipeline patterns and additional Kafka/Cassandra exposure.

---

## ⭐ Tier 2 — High Value (Specific Pillar Supplements)

### 6. `josephmachado/beginner_de_project` ⭐ 621
**→ [github.com/josephmachado/beginner_de_project](https://github.com/josephmachado/beginner_de_project)**

Batch edition of a beginner DE project by the author of *Start Data Engineering* blog. Clean architecture with Airflow, Spark, and Delta Lake — well-documented and test-covered.

**Gap it fills:** Pillar 9 — a simpler, well-structured reference capstone.

---

### 7. `josephmachado/efficient_data_processing_spark` ⭐ 397
**→ [github.com/josephmachado/efficient_data_processing_spark](https://github.com/josephmachado/efficient_data_processing_spark)**

Code for a "Efficient Data Processing in Spark" course — covers broadcast joins, partitioning, caching, skew, Catalyst optimizer.

**Gap it fills:** Pillar 6 — Spark optimization exercises that go deeper than the course notes.

---

### 8. `josephmachado/data_engineering_best_practices` ⭐ 228
**→ [github.com/josephmachado/data_engineering_best_practices](https://github.com/josephmachado/data_engineering_best_practices)**

Sample project demonstrating: idempotency, testing, CI/CD, data quality checks, logging, alerting — the production-readiness checklist for a DE project.

**Gap it fills:** Pillar 5 & Capstone — directly maps to the "production-grade" checklist in the capstone README.

---

### 9. `NUKnightLab/sql-mysteries` ⭐ 2.3k
**→ [github.com/NUKnightLab/sql-mysteries](https://github.com/NUKnightLab/sql-mysteries)**

A murder-mystery puzzle solved entirely through SQL — great for making SQL practice fun and memorable. Covers JOINs, subqueries, aggregation in a narrative format.

**Gap it fills:** Pillar 1 — a memorable, motivating SQL exercise outside of dry drills.

---

### 10. `dbt-labs/jaffle-shop-classic` ⭐ 543
**→ [github.com/dbt-labs/jaffle-shop-classic](https://github.com/dbt-labs/jaffle-shop-classic)**

The official dbt tutorial project — the canonical "hello world" for dbt. Staging models, mart models, schema tests, seeds. Used in all official dbt Learn courses.

**Gap it fills:** Pillar 5 — the standard reference project to compare your dbt setup against.

---

### 11. `databricks/devrel` ⭐ 736
**→ [github.com/databricks/devrel](https://github.com/databricks/devrel)**

Notebooks and presentations from Databricks Tech Talks — covers Delta Lake internals, Structured Streaming, MLflow, Unity Catalog, Photon engine deep-dives.

**Gap it fills:** Pillars 6, 8, 10 — official Databricks deep-dives from the people who built Delta Lake.

---

### 12. `delta-io/delta-examples` ⭐ 242
**→ [github.com/delta-io/delta-examples](https://github.com/delta-io/delta-examples)**

Official Delta Lake code examples: MERGE, time travel, schema evolution, Change Data Feed, Z-ORDER, Python without Spark (delta-rs).

**Gap it fills:** Pillars 8, 10 — runnable code for every Delta Lake feature covered in the course notes.

---

### 13. `datastacktv/data-engineer-roadmap` ⭐ 12.8k
**→ [github.com/datastacktv/data-engineer-roadmap](https://github.com/datastacktv/data-engineer-roadmap)**

Visual roadmap of all technologies a data engineer should know. Good for identifying gaps and planning the order of learning.

**Gap it fills:** Self-assessment — compare against this course's coverage to identify what's missing for your target role.

---

## ⭐ Tier 3 — Situational (Worth Bookmarking)

| Repo | Stars | What It Covers | Best For |
|------|-------|----------------|----------|
| [subhamkharwal/pyspark-zero-to-hero](https://github.com/subhamkharwal/pyspark-zero-to-hero) | 171 | PySpark basics → advanced, YouTube series companion | Pillar 6 extra drills |
| [mrn-aglic/pyspark-playground](https://github.com/mrn-aglic/pyspark-playground) | 93 | PySpark DataFrame patterns, joins, UDFs | Pillar 6 reference |
| [josephmachado/socialetl](https://github.com/josephmachado/socialetl) | 54 | Pipeline design patterns: fan-out, retry, idempotency | Pillar 5, 11 |
| [airbytehq/quickstarts](https://github.com/airbytehq/quickstarts) | 214 | Airbyte + dbt + BI quickstart templates | Alternative ingestion layer |
| [subhamkharwal/ease-with-apache-spark](https://github.com/subhamkharwal/ease-with-apache-spark) | 56 | Daily Spark tips, edge cases, workarounds | Pillar 6 reference |
| [kislerdm/data-engineering-interviews](https://github.com/kislerdm/data-engineering-interviews) | 67 | Interview Q&A collection for DE roles | Interview prep |
| [datadriven-io/data-engineering-interview-handbook](https://github.com/datadriven-io/data-engineering-interview-handbook) | 24 | Airflow, SQL, Kafka, Spark interview questions | Interview prep |

---

## 📊 Summary: What This Course Is Missing vs What GitHub Has

| Gap | Best GitHub resource to fill it |
|-----|--------------------------------|
| **Runnable exercises with real data files** | `danielbeach/data-engineering-practice` |
| **Structured weekly homework + videos** | `DataTalksClub/data-engineering-zoomcamp` |
| **Cloud-native perspective (BigQuery, GCP, Terraform)** | `DataTalksClub/data-engineering-zoomcamp` |
| **Spark optimization exercises** | `josephmachado/efficient_data_processing_spark` |
| **Production-readiness checklist in code** | `josephmachado/data_engineering_best_practices` |
| **Fun SQL practice** | `NUKnightLab/sql-mysteries` |
| **Official dbt reference project** | `dbt-labs/jaffle-shop-classic` |
| **Delta Lake runnable code** | `delta-io/delta-examples` |
| **Alternative capstone to compare** | `ssp-data/practical-data-engineering` |
| **Interview Q&A bank** | `datadriven-io/data-engineering-interview-handbook` |

---

## 🏆 Top 5 to Add Right Now (Highest ROI)

1. **`danielbeach/data-engineering-practice`** — clone it, do all 10 exercises. The Docker + real data setup fills the "actually run it" gap in every pillar.
2. **`DataTalksClub/data-engineering-zoomcamp`** — follow the homework for Weeks 2–7 (Airflow, BigQuery, dbt, Spark, Kafka). It's free and the community Slack is active.
3. **`josephmachado/efficient_data_processing_spark`** — work through the Spark optimization notebooks alongside Pillar 6.
4. **`delta-io/delta-examples`** — use as a runnable reference when doing Pillars 8 and 10.
5. **`NUKnightLab/sql-mysteries`** — solve it after completing Pillar 1 as a fun checkpoint.
