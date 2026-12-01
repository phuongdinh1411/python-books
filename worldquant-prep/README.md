# Senior/Lead Python & Data Platform — Detailed Preparation Guide

This guide merges the supplied **WorldQuant Senior/Lead Software Engineer (Python & Data Platform) — 6-Week Mastery Roadmap** with the existing preparation in [`cses_analyses/worldquant`](https://github.com/phuongdinh1411/cses-analyses/tree/main/worldquant). It combines detailed engineering knowledge, backend foundations, algorithm practice, and leadership preparation across two repositories.

**Scope:** preparation for a Python/data-platform role in quantitative research. The source roadmap is a planning input, **not evidence of WorldQuant's internal architecture, scale, interview questions, or hiring criteria**. Confirm the actual job description and interview format with the recruiter. The workloads, SLAs, and budgets below are explicit practice assumptions, not company facts.

The original file at `/Users/I757614/Downloads/worldquant_senior_lead_swe_roadmap.md` is unchanged.

## One curriculum, two routes

- **Six-week platform sprint:** use the weekly chapters below if Python/backend/SQL fundamentals are already comfortable. Follow the matching [CSES companion schedule](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/worldquant_study_plan.md#six-week-platform-sprint) for algorithms and design prompts.
- **Eight-week foundation route:** follow the [root eight-week route](../README.md#eight-week-route) and the [matching CSES schedule](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/worldquant_study_plan.md#unified-8-week-schedule) if API, SQL, or operational basics need work. Use the platform chapters as depth checkpoints, not six additional weeks of mandatory work.

This repository owns the engineering explanations and runnable reference examples. CSES owns its fourteen problem analyses, pattern guides, design exercises, historical job research, and question bank. Keep one mistake/evidence log; do not maintain two competing daily schedules.

### Integrated foundation-route checkpoints

| Foundation week | Main work | Platform depth checkpoint | CSES practice focus |
|---|---|---|---|
| 1 | Python internals/concurrency | Week 2 bounded queues, memory, typing | Arrays, hashing, pair counting |
| 2 | FastAPI/SQLAlchemy/pytest | [Backend ownership and tests](backend-data-foundations.md#2-fastapi-and-async-sqlalchemy-define-ownership) | Monotonic deque and rolling rank |
| 3 | PostgreSQL and SQL | Week 1 storage/layout; [SQL correctness](backend-data-foundations.md#3-postgresql-correctness-before-index-slogans) | Binary search, heaps, constrained top-k |
| 4 | Kafka and idempotent ingestion | Week 3 crash windows and availability | Graphs and DAGs |
| 5 | Airflow, quality gates, backfills | Week 3 release manifests; [orchestration](backend-data-foundations.md#4-kafka-outbox-and-airflow-three-different-boundaries) | DP plus constraint sweeps |
| 6 | Financial data/platform design | Week 4 fairness, reproducibility, recovery | EWMA, ranks, correlation, IC |
| 7 | Network/security and module design | [Threat boundaries](backend-data-foundations.md#5-networksecurity-and-low-level-design); Week 5 limiter/cache | Fenwick/segment tree; cycles |
| 8 | Mocks and leadership | Week 6 narratives and final loop | Timed mixed sets and mistake review |

The eight-week route gives foundations more space; it is not a promise to complete every advanced lab. Match emphasis to the current role: lakehouse/catalog depth matters more for platform work; API/SQL depth may matter more for backend work.

## What to study: six-week platform sprint

| Week | Detailed guide | Main question you should be able to answer | Deliverable |
|---|---|---|---|
| 1 | [Storage and lakehouse internals](week-01-storage-lakehouse.md) | Why does this layout make these two query patterns fast? | Layout benchmark and storage decision memo |
| 2 | [Python performance and memory](week-02-python-performance.md) | Where are the copies, allocations, and bottlenecks? | Bounded-memory pipeline and profiling report |
| 3 | [Ingestion and point-in-time correctness](week-03-ingestion-correctness.md) | What could a researcher actually have known at this cutoff? | Bitemporal model, ingestion design, failure tests |
| 4 | [Distributed compute and multi-region](week-04-distributed-global.md) | How do we preserve fairness, reproducibility, and safe failover? | Scheduler and replication design with recovery plan |
| 5 | [Coding patterns and reference solutions](week-05-coding.md) | Can you implement an invariant and defend its complexity? | Timed solutions and edge-case tests |
| 6 | [Technical leadership and interview loop](week-06-leadership.md) | Can you explain your decisions, impact, and lessons with evidence? | Two architecture narratives, five stories, final mock loop |

### Knowledge merged from the companion preparation

- [Backend, SQL, orchestration, and operational foundations](backend-data-foundations.md): request/session ownership, integration tests, availability-aware SQL, indexes/MVCC, outbox, Airflow intervals, API threats, Linux/observability, and conditional AI preparation.
- [CSES algorithms and quant-research coding](quant-research-coding.md): all fourteen problem links, rolling-window invariants, numerical stability, daily versus pooled IC, rank/EWMA contracts, and simplified portfolio optimization.
- [CSES research, question bank, and tracker](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/worldquant_senior_swe_prep.md): preserved historical material; verify current requirements separately.

[Sources and technical qualifications](SOURCES.md) map important platform claims to primary documentation and record the merge boundaries. Each weekly guide also cites its relevant sources next to the material.

## The central mental model

Follow one record through the entire platform:

```text
vendor event / file
  -> durable raw receipt + provenance
  -> normalization + identity resolution
  -> validation / quarantine
  -> versioned, point-in-time-safe publication
  -> immutable snapshot + entitled query interface
  -> bounded-memory computation
  -> reproducible research output + lineage
```

At every arrow, ask:

1. Who owns the data, and who is allowed to read it?
2. What happens if the process dies before or after the write?
3. What time does this timestamp represent?
4. Which buffers and intermediate states can grow without bound?
5. How does a consumer select a stable version?
6. How do we detect wrong results, not only failed requests?

A strong explanation joins these questions. Fast ingestion that leaks future corrections into a backtest is not a correct research platform. A correct query API that lets one job exhaust an entire shared cluster is not a usable platform.

## Make the schedule realistic

The source activity table totals **10 hours/week**, not 8. Its Week 5 suggestion of 2–3 full problems per day also exceeds the allocated 2.5 coding hours. Use the following as a sustainable baseline:

| Activity | Total hours | Practice | Reading/review |
|---|---:|---:|---:|
| Storage/Python lab | 3.0 | 2.0 | 1.0 |
| System design | 3.0 | 2.0 | 1.0 |
| Coding | 2.5 | 2.0 | 0.5 |
| Leadership | 1.5 | 1.0 | 0.5 |
| **Total** | **10.0** | **7.0** | **3.0** |

Use the same **10-hour baseline for either route**: substitute the current week's foundation lab for storage/Python work when appropriate. For an 8-hour week, reduce lab scale and optional reading, not correctness tests. Aim for **2–3 full problems per week across both repositories**, plus brief invariant-recall drills. Timed mixed sets count toward this total. The older CSES 1–2-problems-daily rhythm is an optional higher-time-budget plan, not the default.

Six weeks is a preparation sprint, not a promise of mastery. The chapters contain more material than can all be implemented in 60 hours. Prioritize:

- **Must:** point-in-time correctness, idempotency, bounded memory, SQL/layout reasoning, algorithm invariants, failure recovery, and honest architecture stories.
- **Should:** Iceberg/Delta mechanics, profiling, task orchestration, caching, fair-share scheduling, schema contracts, and publication gates.
- **Later:** tuning several distributed frameworks, operating a real multi-region catalog, custom Flight services, and advanced free-threaded-extension work.

## How to use each chapter

1. Read the mental model and vocabulary before opening library documentation.
2. Work through the example; explain what each assumption permits and excludes.
3. Do the smallest lab that can falsify your hypothesis.
4. Record input shape, versions, hardware, correctness checks, and measured results.
5. Answer the interview questions without reading the answer cues.
6. Write a one-page decision memo: requirements, alternatives, chosen design, failure modes, and what would change your mind.

Treat code blocks according to their labels:

- **Runnable:** self-contained standard-library examples. The documentation test harness executes these blocks.
- **SQL/architecture sketch:** demonstrates a model or configuration; requires the stated engine, catalog, schemas, or surrounding system. It is not a tested deployment.
- **Lab procedure:** instructions for an experiment, not a claim that the experiment has already run.

Python examples target **Python 3.12+**. Free-threading discussion concerns optional builds from 3.13 onward. Third-party SQL, Arrow, Iceberg, and Kubernetes examples need compatible versions; pin and record those versions before using them. No production benchmark or cluster deployment is claimed here.

## Shared lab data contract

Use one synthetic schema throughout the storage, Python, and ingestion labs:

| Field | Meaning | Important constraint |
|---|---|---|
| `instrument_id` | Stable internal instrument identity | A ticker alone is not a durable identity |
| `event_time` | Exchange/source event time | UTC timestamp with recorded source precision |
| `session_date` | Trading-session date | Derived with an exchange calendar, not blindly UTC date |
| `vendor_id` | Source identifier | Entitlements can differ by vendor |
| `source_event_id` | Source-defined identity | State its uniqueness scope |
| `revision_id` | Correction/version identity | Retransmission and correction are different operations |
| `received_at` | Receipt at the ingestion boundary | Never replace it with a historical timestamp on backfill |
| `available_at` | First approved visibility to the target consumer | Captures publication delay and access policy |
| `price_units` | Integer scaled price | Store the scale/currency; do not invent universal tick sizes |
| `quantity` | Trade size | Define handling of corrections, cancels, and zero quantities |
| `schema_version` | Contract/parser version | Retain compatibility and migration policy |
| `raw_object_id` | Immutable raw input identity | Links to checksum and ingestion run |

Generate hot and cold instruments, duplicates, out-of-order events, corrections, and missing sessions. Uniform random data alone hides the skew and compressibility that matter in production.

Use synthetic data only. Do not put licensed vendor data, access tokens, or confidential architecture details into a public repository.

## Evidence to collect

| Topic | Useful evidence | Weak substitute |
|---|---|---|
| Storage | Actual files/row groups scanned, latency distribution, compression, maintenance cost | “Parquet is fast” |
| Python | Peak cgroup memory, RSS/PSS interpretation, allocation flame graph, throughput | A single `timeit` on a tiny array |
| Correctness | Restatement/cutoff fixtures, crash-window tests, lineage | “Exactly once” without a sink protocol |
| Distributed systems | Admission decisions, failure recovery, duplicate-attempt behavior | A Kubernetes diagram alone |
| Leadership | Baseline, timeframe, measured impact, personal contribution | Invented or unexplained percentages |

## Run the documentation examples

From the repository root:

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_worldquant_prep_examples.py' -v
```

The harness executes the ten labeled Python examples directly from these guides and adds six extended algorithm checks, plus four structure/link/inventory checks. It uses only the standard library. The storage, 10 GB/2 GiB, and distributed deployment labs are separate, unexecuted exercises—not results established by this harness.

## Existing deep-dive material in this repository

- [Data Engineering](../data-engineering/README.md): SQL, query optimization, streaming, and platform design.
- [Python Mastery](../python-mastery/README.md): internals, concurrency, typing, and testing.
- [High Performance Python](../high-performance-python/README.md): measurement, columnar execution, and memory.
- [Fluent Python](../fluent-python/README.md): protocols, iterators, concurrency, and API design.
- [Queues](../queues/README.md): delivery guarantees, acknowledgement, retries, and idempotency.
- [Network & Security](../network-security/README.md): transport, authentication, and threat boundaries.

The broader eight-week route and this six-week sprint are now coordinated alternatives within the same curriculum. The CSES [long-term study guide](https://github.com/phuongdinh1411/cses-analyses/blob/main/quick_reference/study_guide.md) remains a reference for deeper DSA study, not an additional sprint requirement.

## Readiness scorecard

Score each dimension from 0 to 3:

- **0:** cannot explain it.
- **1:** can name tools, but cannot trace behavior.
- **2:** can derive the design and test important edge cases.
- **3:** can defend alternatives, operational cost, and recovery using evidence.

Assess storage, Python/memory, temporal correctness, ingestion/replay, distributed scheduling, replication, coding, and leadership separately. A useful final target is no zeroes, at least 2 in every must-have area, and 3 in your strongest two architecture areas. This is a self-assessment rubric, not an employer's scoring scheme.
