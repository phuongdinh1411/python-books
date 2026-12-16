# Practice repositories on GitHub

Repositories with exercises and reference projects, ordered by how much they add to this course rather than by stars. Star and fork counts were taken when the list was compiled and will have moved since. The starting point for the search was [shiningflash/data-engineering-practice-problems](https://github.com/shiningflash/data-engineering-practice-problems) (14 stars), which has broken-data scenarios worth doing after the basics.

## If you only do five

1. [danielbeach/data-engineering-practice](https://github.com/danielbeach/data-engineering-practice): do all 10 exercises. A local copy is already in this repository at [`../data-engineering-practice/`](../data-engineering-practice/README.md).
2. [DataTalksClub/data-engineering-zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp): the homework for modules 2 to 7 (orchestration, BigQuery, dbt, Spark, Kafka). The community Slack is active.
3. [josephmachado/efficient_data_processing_spark](https://github.com/josephmachado/efficient_data_processing_spark): the Spark optimization notebooks, alongside Pillar 6.
4. [delta-io/delta-examples](https://github.com/delta-io/delta-examples): runnable reference code while you work through Pillars 8 and 10.
5. [NUKnightLab/sql-mysteries](https://github.com/NUKnightLab/sql-mysteries): a checkpoint after Pillar 1.

## Core practice

### danielbeach/data-engineering-practice (3k stars, 905 forks)

Ten exercises with real data files and Docker environments. They cover Pillars 1, 4, and 6, and the Great Expectations exercise previews Pillar 8.

| Exercise | What it tests |
|----------|---------------|
| 1: Download files over HTTP | Python `requests`, file I/O |
| 2: Web scraping with pandas | `BeautifulSoup`, cumulative statistics |
| 3: Boto3 and S3 | AWS SDK, S3 downloads |
| 4: JSON to CSV across ragged directories | File traversal, type conversion |
| 5: Data modeling in Postgres | Schema design, indexes, Python with psycopg2 |
| 6: PySpark ingestion and aggregation | Spark DataFrames, group-by |
| 7: PySpark built-in functions | `pyspark.sql.functions` patterns |
| 8: DuckDB analytics and transforms | DuckDB queries on files |
| 9: Polars lazy computation | Lazy evaluation, streaming |
| 10: Data quality with Great Expectations | Checkpoints that catch silent bugs |

### DataTalksClub/data-engineering-zoomcamp (47k stars, 9.1k forks)

A free nine-week course with videos, homework, and cohorts, using the NYC Taxi dataset throughout. It adds a cloud view (BigQuery, GCP) and Terraform, which this course covers only briefly in Pillar 12.

| Module | Topic |
|--------|-------|
| 01 | Docker, Terraform, GCP setup |
| 02 | Workflow orchestration (Airflow or Kestra) |
| 03 | Data warehouse (BigQuery) |
| 04 | Analytics engineering (dbt) |
| 05 | Data platforms |
| 06 | Batch processing (Spark) |
| 07 | Streaming (Kafka and Flink) |

### andkret/Cookbook (15.6k stars, 2.8k forks)

*The Data Engineering Cookbook*, a free PDF with code examples. Its sections cover fundamentals, advanced skills, platforms and tools, stream processing, visualization, and machine learning. The "Platform & Tools" section is useful reading before Pillar 11's design rounds.

### ssp-data/practical-data-engineering (833 stars, about 200 forks)

A real-estate project that scrapes listings, stores them in Delta Lake, transforms them with dbt, and serves them through Trino. Same medallion idea as the capstone with a different stack, so it is a good comparison for Pillar 9.

### alanchn31/Data-Engineering-Projects (1.1k stars, about 300 forks)

Self-contained projects, each with Docker Compose: Airflow with Postgres, Spark with S3, Kafka with Cassandra, Redshift. Use it for alternative pipeline patterns in Pillars 5 and 7.

## Supplements for specific pillars

| Repo | Stars | What it has | Use with |
|------|-------|-------------|----------|
| [josephmachado/beginner_de_project](https://github.com/josephmachado/beginner_de_project) | 621 | A small, tested batch project (Airflow, Spark, Delta Lake) by the author of the *Start Data Engineering* blog | Pillar 9, as a simpler reference |
| [josephmachado/efficient_data_processing_spark](https://github.com/josephmachado/efficient_data_processing_spark) | 397 | Course code on broadcast joins, partitioning, caching, skew, and the Catalyst optimizer | Pillar 6 |
| [josephmachado/data_engineering_best_practices](https://github.com/josephmachado/data_engineering_best_practices) | 228 | Idempotency, tests, CI/CD, data quality checks, logging, and alerting in one sample project | Pillars 5 and 12, capstone |
| [NUKnightLab/sql-mysteries](https://github.com/NUKnightLab/sql-mysteries) | 2.3k | A murder mystery solved with joins, subqueries, and aggregation | Pillar 1 |
| [dbt-labs/jaffle-shop-classic](https://github.com/dbt-labs/jaffle-shop-classic) | 543 | dbt's tutorial project: staging and mart models, schema tests, seeds | Pillar 5 |
| [databricks/devrel](https://github.com/databricks/devrel) | 736 | Databricks Tech Talk notebooks on Delta Lake internals, Structured Streaming, Unity Catalog, and Photon | Pillars 6, 8, 10 |
| [delta-io/delta-examples](https://github.com/delta-io/delta-examples) | 242 | Official examples for MERGE, time travel, schema evolution, Change Data Feed, Z-ORDER, and delta-rs | Pillars 8, 10 |
| [datastacktv/data-engineer-roadmap](https://github.com/datastacktv/data-engineer-roadmap) | 12.8k | A visual map of data engineering tools | Self-assessment against the posting |

## Worth bookmarking

| Repo | Stars | What it has | Use with |
|------|-------|-------------|----------|
| [subhamkharwal/pyspark-zero-to-hero](https://github.com/subhamkharwal/pyspark-zero-to-hero) | 171 | PySpark from basics to advanced, with a YouTube series | Pillar 6 drills |
| [mrn-aglic/pyspark-playground](https://github.com/mrn-aglic/pyspark-playground) | 93 | DataFrame patterns, joins, UDFs | Pillar 6 syntax lookups |
| [subhamkharwal/ease-with-apache-spark](https://github.com/subhamkharwal/ease-with-apache-spark) | 56 | Short Spark tips and edge cases | Pillar 6 |
| [josephmachado/socialetl](https://github.com/josephmachado/socialetl) | 54 | Fan-out, retry, and idempotency patterns in code | Pillars 5, 11 |
| [airbytehq/quickstarts](https://github.com/airbytehq/quickstarts) | 214 | Airbyte, dbt, and BI templates | A managed ingestion layer for the capstone |
| [kislerdm/data-engineering-interviews](https://github.com/kislerdm/data-engineering-interviews) | 67 | Interview questions for data engineering roles | Interview drills |
| [datadriven-io/data-engineering-interview-handbook](https://github.com/datadriven-io/data-engineering-interview-handbook) | 24 | Airflow, SQL, Kafka, and Spark questions | Interview drills |
