# Platform breadth: columnar stores, Spark, CI/CD and containers, observability, AI-agent workflow

[Guide index](guide.md) · [Senior plan](senior-plan.md) · [Week 1 storage](week-01-storage-lakehouse.md) · [Backend foundations](backend-data-foundations.md) · [Senior loop drills](senior-loop-drills.md)

The job description lists these areas as requirements or strong nice-to-haves: analytical/columnar stores, batch and streaming processing, CI/CD, containers and infrastructure-as-code, observability and tracing, and working with AI coding agents. Interviewers rarely give each one a full round. They come up as follow-ups ("how would you deploy that?", "how would you know it's broken?", "why not just use Postgres?"). Each section here gives you enough to answer the follow-up with specifics and to recognize when you are out of your depth.

**Status:** explanations and configuration sketches. Engine behaviour is version-dependent; check the documentation for the version you name. Nothing here is a tested deployment.

**Deeper local courses:** [analytical stores (row vs columnar, DuckDB, Parquet)](../../data-engineering/04-analytical-stores/README.md), [batch processing (Spark architecture and optimization)](../../data-engineering/06-batch-processing/README.md), [streaming (Kafka, delivery semantics)](../../data-engineering/07-streaming-data/README.md), [large-scale processing (Delta, CDC)](../../data-engineering/08-large-scale-processing/README.md), [profiling](../../python-mastery/03-performance-profiling/README.md), and [packaging with uv](../../python-mastery/04-packaging/README.md). This chapter is the interview-sized summary; go to those for hands-on depth.

## In 60 seconds

- **Columnar stores** win on wide scans and aggregations over few columns; they lose on point updates and high-concurrency single-row reads. PostgreSQL stays the system of record; analytics move to a columnar engine or to Parquet/Iceberg once scans dominate.
- **ClickHouse `ORDER BY` is the main physical design decision:** it sets the sparse primary index and the sort order; `ReplacingMergeTree` deduplicates *eventually*, at merge time, not on insert.
- **Spark performance is mostly about shuffles:** wide transformations repartition data across the network; skew makes one task run for hours; broadcast the small side of a join; avoid row-at-a-time Python UDFs.
- **Streaming correctness** needs event-time watermarks, checkpointed state, and idempotent or transactional sinks. "Exactly once" holds only for a named sink protocol.
- **CI/CD for data** adds contract tests, migrations tested against real databases, and data-quality gates to the usual lint/type/test/build/scan stages.
- **Containers:** pin the base image and dependencies, run as non-root, use exec-form `CMD` so signals reach Python, and set memory limits that the application knows about.
- **Observability for pipelines** means content SLIs (freshness of data, completeness, quarantine rate) as well as service SLIs (latency, errors). Propagate trace context through Kafka headers.
- **AI agents:** treat their output as untrusted code from a fast junior engineer: small diffs, tests first, human review, no secrets or licensed data in prompts. Have one concrete story of using one well and one of catching it being wrong.

**Do not confuse**

| Pair | Difference |
|---|---|
| Row store vs column store | Stores whole rows together (fast point reads/updates) vs stores each column together (fast scans, high compression) |
| ClickHouse primary key vs uniqueness | A sparse index over the sort order vs a constraint; ClickHouse does not enforce uniqueness |
| Narrow vs wide transformation | Each output partition depends on one input partition (`map`, `filter`) vs on many (`groupBy`, `join`), which needs a shuffle |
| Watermark vs window | How late an event may arrive before state is dropped vs the time range an aggregate covers |
| Continuous delivery vs continuous deployment | Every change *can* be released by a button press vs every passing change *is* released automatically |
| Process SLI vs content SLI | "The job finished" vs "the published data covers the expected session and passed its gates" |
| Agent-generated vs agent-reviewed | The agent wrote it, so a human must review it vs the agent reviewed it, which is a hint, not an approval |

**Priority:** Must: Sections 1, 4, 5 · Should: 2, 3

> **Say this in the interview:** "I'd keep PostgreSQL as the system of record and publish immutable columnar snapshots for research scans. That gives one place for constraints and transactions, and a read path that scales with scan volume, not with write load."

## 1. Analytical and columnar stores

### Why columnar is fast for analytics

A query such as "average daily volume per sector over 10 years" reads two or three columns of billions of rows. A column store:

- reads only those columns from disk;
- compresses each column well, because similar values sit together (dictionary, run-length, delta and frame-of-reference encodings);
- executes vectorized, processing batches of values per CPU instruction rather than one row at a time;
- skips blocks using min/max statistics (zone maps) when the data is sorted or clustered on the filter column.

The cost: updating one row means rewriting or marking compressed blocks, and fetching one full row touches every column file. That is why OLTP stays in a row store.

### Choosing an engine

| Engine | Strength | Watch out for |
|---|---|---|
| PostgreSQL | Transactions, constraints, point reads, moderate analytics with good indexes | Full scans of billions of rows; analytical load competing with OLTP writes |
| DuckDB | In-process analytics over Parquet/Arrow, excellent for a single machine and notebooks | Not a shared multi-writer server |
| ClickHouse | High-throughput inserts and fast aggregations on a server/cluster | No enforced uniqueness; eventual deduplication; updates and deletes are expensive mutations; joins need care |
| Cloud warehouse (Snowflake, BigQuery, Redshift) | Managed scaling and separation of storage from compute | Cost per scan; vendor-specific clustering and partitioning |
| Lakehouse (Parquet + Iceberg/Delta, queried by Spark/Trino/DuckDB) | Open format, many engines, snapshots and time travel | Small files, compaction and catalog operations are yours to run; see [Week 1](week-01-storage-lakehouse.md) |

### ClickHouse specifics interviewers probe

- **`ORDER BY` (sorting key) is the main design decision.** In `MergeTree` tables it defines the sort order within each part and the sparse primary index (one mark per granule, 8,192 rows by default). Lead with the columns most queries filter on; among those, lower-cardinality columns first usually prune and compress better. For "one instrument over time" queries, `ORDER BY (instrument_id, event_date, event_time)` is a reasonable start; for "all instruments on one day", put the date first. You get one sort order per table, so a second dominant query shape needs a projection or a second table.
- **`PARTITION BY` is for data management** (dropping or moving old months), not for speed. Too many partitions means too many parts and slow merges; monthly partitions are a common default.
- **Deduplication is eventual.** `ReplacingMergeTree(version)` keeps the latest version per sorting key only when parts merge. Until then, queries can see duplicates; `FINAL` or `argMax` aggregation forces the correct answer at query cost. Do not promise read-your-latest-write uniqueness.
- **Mutations** (`ALTER TABLE ... UPDATE/DELETE`) rewrite whole parts asynchronously. Model corrections as new rows with a version, not as updates; this matches the append-only revision model in [Week 3](week-03-ingestion-correctness.md).
- **Materialized views** in ClickHouse are insert triggers that write to a target table, not periodically refreshed snapshots. They see only newly inserted blocks.

### When does PostgreSQL stop being enough?

There is no row-count threshold. Move a workload when measurements show it: analytical queries scanning most of a large table, buffer cache churn hurting OLTP latency, `EXPLAIN (ANALYZE, BUFFERS)` dominated by sequential reads you cannot index away, or replicas falling behind under analytical load. First try partitioning, BRIN indexes on naturally ordered time columns, and a read replica for analytics.

## 2. Spark: batch and streaming

### The execution model in four sentences

A job is a DAG of stages; stage boundaries are shuffles. Each stage runs one task per partition. Narrow transformations (`select`, `filter`, `withColumn`) stay within a stage; wide ones (`groupBy`, `join`, `distinct`, `repartition`) write shuffle files and read them over the network. Almost every Spark performance conversation is about the number, size and balance of partitions around shuffles.

### Common problems and fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| One task runs for an hour, the rest take seconds | Key skew (one hot instrument, a `NULL` join key) | Adaptive query execution's skew-join handling (Spark 3+); salt the hot key; filter or handle `NULL` keys separately |
| Many tiny output files | Too many partitions at write time | Coalesce or repartition by the table's partition columns before writing; compact afterwards |
| Executors spill or die with OOM | Partitions too large, wide rows, or a broadcast that is not small | More shuffle partitions (or let AQE coalesce), check broadcast size, avoid `collect()` |
| Join is slow | Shuffle of two large sides | Broadcast the small side; pre-partition or bucket both sides on the join key if the join repeats |
| Python code is slow | Row-at-a-time Python UDFs serialize each row to a Python worker | Built-in functions first; then Arrow-based pandas UDFs; a native implementation for hot paths |
| Reading is slow | No partition pruning or predicate pushdown | Filter on partition columns; check the physical plan for pushed filters |

A rough starting point for partition size is a few hundred MB of input per task; measure with the Spark UI rather than trusting a number.

### Structured Streaming

- **Micro-batches by default:** each trigger reads new offsets, processes them, and commits progress to a **checkpoint** (offsets plus state). Restarting from the checkpoint resumes where it stopped. Changing the query in incompatible ways can invalidate the checkpoint.
- **Watermarks** (`withWatermark("event_time", "10 minutes")`) bound how long state is kept for late events. Without one, aggregation state grows without limit.
- **End-to-end exactly-once** requires a replayable source (Kafka), the checkpoint, and an idempotent or transactional sink (Delta/Iceberg commits, or upserts keyed by a stable event ID). A plain JDBC insert sink gives at-least-once.

### Batch or streaming?

| Question | Batch fits | Streaming fits |
|---|---|---|
| How fresh must results be? | Hours; daily research releases | Seconds to minutes |
| Are inputs complete at a known time? | Vendor files land daily | Continuous event feeds |
| How are corrections handled? | Reprocess the affected partition | Late-event handling plus a batch backfill path anyway |
| Operational cost | Lower; easy to rerun | Always-on state, checkpoints, watermark tuning |

Most research data platforms are batch-first with a streaming path only where freshness pays for it. Even then you still need the batch path for backfills.

## 3. CI/CD, containers, and infrastructure as code

### A pipeline for a data service

```yaml
# sketch: GitLab CI; stage names and images are illustrative
stages: [check, test, build, deploy]

check:
  stage: check
  script:
    - uv sync --locked
    - uv run ruff check . && uv run ruff format --check .
    - uv run mypy src

unit:
  stage: test
  script: [uv run pytest tests/unit -q]

integration:
  stage: test
  services: [postgres:17]          # a real database: transactions, constraints, migrations
  script:
    - uv run alembic upgrade head   # migrations must apply cleanly to an empty database
    - uv run pytest tests/integration -q

build:
  stage: build
  script:
    - docker build -t $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA .
    - docker push $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA
    # plus a dependency/image vulnerability scan

deploy_staging:
  stage: deploy
  environment: staging
  script: [./deploy.sh staging $CI_COMMIT_SHA]

deploy_prod:
  stage: deploy
  environment: production
  when: manual                      # continuous delivery: a person presses the button
  script: [./deploy.sh production $CI_COMMIT_SHA]
```

What to say about it:

- **The artifact is built once** and promoted by digest through environments. Rebuilding per environment means production runs something that was never tested.
- **Test pyramid for data code:** many unit tests on pure transforms; contract tests on schemas and APIs; fewer integration tests against real PostgreSQL/Kafka (containers in CI); data-quality checks on fixture datasets that include duplicates, late corrections and missing sessions.
- **Migrations use expand/contract:** add the new column or table, deploy code that writes both, backfill, switch reads, then remove the old path in a later release. Every step must work with both the previous and the next application version, because deploys are not instantaneous.
- **Pipelines-as-code for DAGs too:** Airflow DAGs get the same lint, import and unit tests; a DAG that fails to import breaks the scheduler for everyone.

### Docker for Python services

```dockerfile
# sketch: multi-stage build with uv; pin versions and digests in a real build
FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project   # dependency layer caches across code changes
COPY src ./src
RUN uv sync --locked --no-dev

FROM python:3.12-slim
RUN useradd --create-home app
WORKDIR /app
COPY --from=build /app /app
USER app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
CMD ["python", "-m", "service"]                       # exec form: Python is PID 1 and receives SIGTERM
```

- **Signals:** shell-form `CMD python ...` runs under `/bin/sh`, which may not forward `SIGTERM`; graceful shutdown then never runs and the container is killed after the grace period. Use exec form, and handle `SIGTERM` by stopping admission and draining (see [backend foundations, Linux and observability](backend-data-foundations.md#6-linux-observability-and-delivery)). Use a small init such as `tini` if the process spawns children.
- **Memory limits:** the container's cgroup limit is not visible to libraries that size pools from total host memory. Size worker counts and batch sizes from the limit, and watch for the OOM killer (exit code 137).
- **Reproducibility:** lockfile, pinned base image digest, no `latest` tags, no secrets baked into layers (they persist in image history).

### Infrastructure as code

- **Terraform** declares desired infrastructure; `plan` shows the diff, `apply` makes it. State must be remote, locked and access-controlled; drift between state and reality is a real operational problem. Review plans the way you review code: a `destroy` in a plan is a red flag.
- **Ansible** pushes configuration to existing machines with idempotent tasks: running the same playbook twice should change nothing the second time.
- **Kubernetes manifests or Helm charts** describe deployments; see [Week 4](week-04-distributed-global.md) for why requests and limits are not a memory guarantee.

## 4. Observability for data pipelines

### Signals and what each answers

| Signal | Answers | Data-pipeline example |
|---|---|---|
| Metrics | Is something wrong, and how much? | Rows published, quarantine rate, consumer lag, task duration, freshness |
| Logs (structured) | What happened in this run? | JSON lines with `run_id`, `dataset`, `release_id`, `logical_date`, `input_object` |
| Traces | Where did the time go across services? | API request → query planner → storage reads; ingestion → Kafka → consumer → sink |

For request/response services use **RED** (rate, errors, duration). For resources use **USE** (utilization, saturation, errors). For data products add **content SLIs**:

- **Freshness:** `now − max(session_date)` of the latest *published* release against the trading calendar, not time since the task last succeeded. (The [incident drill](senior-loop-drills.md#3-incident-root-cause-from-evidence) shows why.)
- **Completeness:** rows or instruments received versus expected for the session, per vendor.
- **Correctness proxies:** quarantine and rejection rates, duplicate-input detections, cross-vendor disagreement rates.
- **Correction lag:** time from a vendor correction arriving to a release containing it.

Turn the important ones into **SLOs** with an error budget ("EU prices published by 06:00 UTC on 99% of trading days per quarter"), and page on SLO burn, not on every task retry.

### OpenTelemetry in a pipeline

- **Context propagation:** HTTP services pass W3C `traceparent` headers automatically with instrumentation. Across Kafka, inject the trace context into message headers on produce and extract it on consume, so one trace follows a record from API to sink.
- **Batch work:** a batch consumer processes messages from many traces. Create one span for the batch and add **span links** to the producing spans instead of forcing a single parent.
- **Sampling:** head sampling is cheap but may drop the interesting trace; tail sampling (in the collector) can keep all errors and slow traces.
- **Cardinality:** labels such as `instrument_id` or `event_id` on metrics explode the time-series count. Keep high-cardinality identifiers in logs and trace attributes, not metric labels.
- **Correlation:** put `trace_id` and `run_id` in every log line so a metric alert leads to the right logs and traces.

## 5. Working with AI coding agents

The job description lists "AI-agent readiness": using AI as a force multiplier for code generation, review, debugging and documentation. Expect at least one question about it, in a behavioural round or as a follow-up. Answer from your own practice, and be concrete.

### A workflow you can defend

1. **Specify before generating:** a clear task, the interface, constraints, and the tests that define done. Agents do best with a narrow, checkable goal.
2. **Tests are the contract:** write or review the tests first; let the agent implement against them; run them yourself.
3. **Small diffs:** ask for changes you can review in minutes. A 2,000-line agent diff is the same review problem as a 2,000-line human diff, and usually worse.
4. **Review more strictly than human code:** check for invented APIs and flags, plausible-looking but wrong edge-case handling, silently broadened exception handling, dependency additions, and tests that assert the implementation rather than the requirement.
5. **Boundaries:** no secrets, credentials, licensed vendor data or confidential architecture in prompts unless the tool is approved for it; least-privilege tool access; a human approves anything destructive (migrations, deletes, deploys).
6. **Team level:** a repository conventions file the agent reads (coding standards, test commands, forbidden patterns), CI as the safety net that does not care who wrote the code, and clear ownership: the engineer who merges owns the change.

### Where it helps most in data-platform work

- Boilerplate and scaffolding: pipeline templates, API clients, migration skeletons, CI configuration.
- Test generation, especially edge cases you then curate: empty inputs, duplicates, time zones, DST boundaries.
- Reading unfamiliar code and logs quickly during debugging, with you verifying each claim against the source.
- First drafts of documentation, runbooks and postmortem timelines.

### Where to be careful

- Point-in-time logic, concurrency, and anything with money or entitlement implications: agents produce code that passes happy-path tests and gets time semantics subtly wrong.
- Performance claims: measure; do not accept "this is faster" without a benchmark.
- SQL that "works" on a small fixture but changes semantics with `NULL`s, ties or duplicate keys.

### Interview questions and answer cues

| Question | What a defensible answer includes |
|---|---|
| How do you use AI tools in your work today? | Specific tools and tasks; what you delegate and what you never do; one measured or concrete effect |
| Tell me about a time an AI tool got something wrong. | How you caught it (a test, review, a production signal), what it would have broken, what you changed in your workflow |
| How would you introduce agents to a team? | Start with low-risk tasks, conventions file, CI gates, review norms, data-handling rules, measure review load and defect rates |
| How do you review a large AI-generated PR? | Ask for it to be split; review the tests first; run it; check dependencies and error handling; same bar as a human PR |
| Does this make code review less important? | No: more code arrives faster, so review and automated checks matter more |

Do not overclaim. "I use an agent for scaffolding and test generation and review every line" is a better answer than an unverifiable productivity percentage.

## 6. Checkpoint

You are ready for these follow-ups when you can:

- explain, with an example query, why a columnar store beats PostgreSQL for one workload and loses for another, and describe a ClickHouse table's `ORDER BY` choice;
- diagnose a skewed Spark join from its symptoms and name two fixes;
- state what end-to-end exactly-once requires for one specific streaming sink;
- sketch a CI pipeline for a data service and an expand/contract migration;
- name three content SLIs for a dataset and explain how trace context crosses Kafka;
- tell one true story each about using an AI coding agent well and catching it being wrong.

Primary references: [ClickHouse MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree), [ClickHouse ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree), [Spark SQL performance tuning](https://spark.apache.org/docs/latest/sql-performance-tuning.html), [Structured Streaming guide](https://spark.apache.org/docs/latest/streaming/index.html), [Docker build best practices](https://docs.docker.com/build/building/best-practices/), [Terraform state](https://developer.hashicorp.com/terraform/language/state), [OpenTelemetry concepts](https://opentelemetry.io/docs/concepts/), [Google SRE book: service level objectives](https://sre.google/sre-book/service-level-objectives/), [RFC 9457 problem details](https://www.rfc-editor.org/rfc/rfc9457).
