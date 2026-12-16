# Job match: WorldQuant Senior Software Engineer (Hanoi or Ho Chi Minh City)

Posting: <https://job-boards.greenhouse.io/worldquant/jobs/4672066006>, reviewed against the course in December 2026.

The role is on a data platform team. You would design, build, and run large-scale data and ETL systems that feed the firm's research and investment work, with a lot of autonomy and with mentoring through code review. The posting does not mention trading systems, matching engines, or low latency. Before this review the course was built for a research and trading-technology loop, so it covered the posting's systems and Python requirements well. It had no lessons on API design, observability, CI/CD, caching, Spark-scale processing, or AI coding agents. Track 4 and problems 21 to 23 fill those gaps.

## Requirement by requirement

| Posting line | Where the course covers it | Coverage |
|---|---|---|
| 8+ years, senior autonomy, ownership end to end | 27 leading as senior, 26 system design round, p19, p20 | Full |
| Mastery of one language and its internals (Python) | 04 cost model, 06 internals, 12 concurrency, 10 profiling, p02, p03, p07, p08 | Full |
| Distributed, scalable, fault-tolerant design | 19 distributed systems, 25 research compute, 26 system design, p14, p18, p19 | Full |
| Event-driven architecture, service decomposition | 18 messaging, 31 caching and services (events, commands, sagas, service boundaries) | Full after this review |
| Data partitioning | 15 columnar storage, 19 sharding, 31 partitioning as a design tool, p11 | Full |
| Caching strategies | 31 caching and services, p07 bounded caches, 24 LRU cache | Full after this review |
| ETL/ELT pipelines, batch and streaming, large-scale processing | 17 reliable pipelines, 18 streams, 30 batch at scale (Spark, skew, ELT, CDC, schema evolution), p10, p23 | Full after this review |
| Relational databases, SQL, query optimization | 14 databases (plans, index types, MVCC, isolation, MySQL InnoDB differences, live schema changes, window functions), p09 | Full |
| Analytical and columnar stores | 15 columnar storage, 07 Polars and DuckDB, 30 star schema | Full |
| Schema design and data modelling | 14 schema choices and normalization, 30 star schema, grain, slowly changing dimensions | Full after this review |
| Data structures, algorithms, design patterns, architecture | 04, 05 algorithms, 24 low-level design, 09 clean code | Full |
| REST and gRPC API design | 28 API design, p21 | Full after this review |
| Messaging systems and integration layers | 18 messaging, 17 outbox, 30 CDC, 31 events | Full |
| Incident response, root cause analysis, post-mortems | 27 leading an incident, 29 root-cause analysis and reviews, p20, p22 | Full after this review |
| Testing, CI/CD, observability, documentation | 08 testing, 29 observability, 32 shipping software, 28 contract-first docs | Full after this review |
| AI-agent readiness | 32 working with AI coding agents (guardrails, review, sandboxing, measuring) | Covered at interview depth |
| Nice: asyncio, threading, multiprocessing, profiling | 12, 10, p06, p08 | Full |
| Nice: FastAPI, SQLAlchemy, pytest, mypy, packaging | 28 FastAPI service, 32 mypy, uv, lock files, pytest in CI, 14 talking to the database from code | FastAPI, pytest, mypy, packaging full; SQLAlchemy light (module 14 covers the N+1 query pattern and database access from code, not the ORM itself) |
| Nice: metrics, structured logging, OpenTelemetry, Grafana, ELK | 29 observability, 09 log lines | Full after this review |
| Nice: Docker, GitLab CI or Jenkins, Ansible, Terraform | 32 container image, CI pipeline, infrastructure as code; 11 containers and limits | Interview depth |
| Nice: C++, Scala and Spark, Rust | 30 PySpark and the Spark execution model | Spark concepts only; no Scala, C++, or Rust |
| Nice: leading a team, sprints, code review, mentoring | 27 leading as senior, 09 code review | Full |
| Nice: Kafka, Redis | 18 Kafka, 31 Redis caching, p18 Redis limiter | Full |
| Nice: Airflow or similar orchestration | 17 pipelines as graphs, partial reruns, backfills | Concepts covered; no Airflow-specific API |
| Nice: React and TypeScript | none | Out of scope |
| Nice: quantitative finance background | 01, 02, 16, p04, p12 | Enough for a platform role |

## What to put less weight on for this role

Modules 20 to 23 (order book, matching engine, sequenced replay, low latency) and problems p13, p15, and p16 target trading-technology rounds. This posting is for a data platform team, so treat them as optional: read 22 for the replay and snapshot ideas, which apply to any event log, and skip the rest if time is short. Module 23's tail-latency and fan-out sections are still worth reading, because p22 builds on them.

## Gaps that remain

- SQLAlchemy: the course teaches the SQL, the transaction rules, and the N+1 pattern underneath it, not the ORM's sessions and loading options. If the recruiter says the team uses it heavily, spend an evening on the SQLAlchemy 2.0 tutorial and the N+1 query problem.
- Airflow specifics: the course teaches task graphs, idempotent tasks per logical date, sensors, and backfills, which map directly onto Airflow DAGs, but not its operators or configuration.
- Scala, C++, Rust, React, and TypeScript are not covered.
- The real interview rounds are not public. Ask the recruiter which rounds the loop has, and whether there is an online coding test, before you set your plan.
