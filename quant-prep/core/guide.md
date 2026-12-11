# Core Guide — Senior/Lead Python & Data Platform Preparation

[Prep start page](../README.md) · [Senior plan](senior-plan.md) · [Short paths](minimal-path.md) · [Overlays](../overlays/README.md)

The company-neutral core of `quant-prep/`: engineering knowledge, backend foundations, coding exercises, design prompts, leadership practice, and progress tracking for senior/lead Python and data-platform loops at quant firms. Nothing here depends on one employer; company-specific material lives in [overlays](../overlays/README.md).

**Scope:** preparation for a Python/data-platform role in quantitative research. It is **not evidence of any firm's internal architecture, scale, interview questions, or hiring criteria**. Confirm the actual job description and interview format with the recruiter. The workloads, SLAs, and budgets below are explicit practice assumptions, not company facts.

> **Not sure which plan to follow?** Use the [decision tree](../README.md#2-pick-one-plan) on the start page; it picks exactly one. A working engineer with 10–12 hours a week for a data-platform role gets the [senior plan](senior-plan.md), which adds the [senior loop drills](senior-loop-drills.md) and [platform breadth](platform-breadth.md) and maps typical job-description lines to practice. The routes below are for candidates with 20 hours a week. [`tradermath/`](../../tradermath/README.md) and [`algomonster-quant-course/`](../algomonster-quant-course/README.md) are optional appendices focused on trading technology.

## One curriculum, two routes

- **Six-week platform sprint:** use the weekly chapters below if Python/backend/SQL fundamentals are already comfortable. Its [local checklist](interview-practice.md#six-week-platform-sprint) supplies matched coding and design practice.
- **Eight-week foundation route:** follow the [root eight-week route](../../README.md#eight-week-route) and [local foundation checklist](interview-practice.md#eight-week-foundation-route) if API, SQL, or operational basics need work. Use the platform chapters as depth checkpoints, not six additional weeks of mandatory work.

Both routes use the same [first-round coding track](first-round-coding.md), [deep coding exercises](coding-exercises.md), [question bank/design prompts](interview-practice.md), and [progress tracker](interview-practice.md#progress-tracker). Choose one route and keep one mistake/evidence log.

**Short on time, or the role is a general senior/lead SWE position rather than a data-platform one?** Start with [short paths](minimal-path.md): role triage, a 40-hour two-week crunch, a four-week plan, a cut list, and a night-before sheet.

### Integrated foundation-route checkpoints

| Foundation week | Main work | Platform depth checkpoint | Local coding practice focus |
|---|---|---|---|
| 1 | Python internals/concurrency | Week 2 bounded queues, memory, typing | Pair counting and frequency summaries |
| 2 | FastAPI/SQLAlchemy/pytest | [Backend ownership and tests](backend-data-foundations.md#2-fastapi-and-async-sqlalchemy-define-ownership) | Monotonic deque and rolling rank |
| 3 | PostgreSQL and SQL | Week 1 storage/layout; [SQL correctness](backend-data-foundations.md#3-postgresql-correctness-before-index-slogans) | Heaps and constrained top-k |
| 4 | Kafka and idempotent ingestion | Week 3 crash windows and availability | DAG dependencies and grid-path DP |
| 5 | Airflow, quality gates, backfills | Week 3 release manifests; [orchestration](backend-data-foundations.md#4-kafka-outbox-and-airflow-three-different-boundaries) | Binary partition and constraint sweep |
| 6 | Financial data/platform design | Week 4 fairness, reproducibility, recovery | EWMA, ranks, correlation, IC |
| 7 | Network/security and module design | [Threat boundaries](backend-data-foundations.md#5-networksecurity-and-low-level-design); Week 5 limiter/cache | Permutation cycles; optional Fenwick follow-up |
| 8 | Mocks and leadership | Week 6 narratives and final loop | Timed mixed sets and mistake review |

The last column lists the deep exercises; timed pattern reps follow the [first-round eight-week order](first-round-coding.md#5-eight-week-order), which uses the same weeks. The eight-week route gives foundations more space; it is not a promise to complete every advanced lab. Match emphasis to the current role: lakehouse/catalog depth matters more for platform work; API/SQL depth may matter more for backend work.

## What to study: six-week platform sprint

| Week | Detailed guide | Main question you should be able to answer | Deliverable |
|---|---|---|---|
| 1 | [Storage and lakehouse internals](week-01-storage-lakehouse.md) | Why does this layout make these two query patterns fast? | Layout benchmark and storage decision memo |
| 2 | [Python performance and memory](week-02-python-performance.md) | Where are the copies, allocations, and bottlenecks? | Bounded-memory pipeline and profiling report |
| 3 | [Ingestion and point-in-time correctness](week-03-ingestion-correctness.md) | What could a researcher actually have known at this cutoff? | Bitemporal model, ingestion design, failure tests |
| 4 | [Distributed compute and multi-region](week-04-distributed-global.md) | How do we preserve fairness, reproducibility, and safe failover? | Scheduler and replication design with recovery plan |
| 5 | [Coding patterns and reference solutions](week-05-coding.md) | Can you implement an invariant and defend its complexity? | Timed solutions, the order book, and edge-case tests |
| 6 | [Technical leadership and interview loop](week-06-leadership.md) | Can you explain your decisions, impact, and lessons with evidence? | Two architecture narratives, five or more stories (including a failure story), final mock loop |

### Supporting knowledge and practice

- [Backend, SQL, orchestration, and operational foundations](backend-data-foundations.md): request/session ownership, integration tests, availability-aware SQL, indexes/MVCC, outbox, Airflow intervals, API threats, Linux/observability, and conditional AI preparation.
- [Algorithms and quant-research coding](quant-research-coding.md): rolling-window invariants, numerical stability, daily versus pooled IC, rank/EWMA contracts, and simplified portfolio optimization.
- [Quant coding question bank](quant-coding-interview-questions.md): 20 original questions on the topics public prep lists cover (stream median, LRU, order book, monotonic deque, Floyd, LIS, SPSC ring buffer, false sharing, memory ordering), with answers and links to the tested local implementations.
- [Python quant question bank](python-quant-interview-questions.md): 20 original questions on language semantics, NumPy/pandas internals (pandas 3 Copy-on-Write and `str` dtype), the GIL, asyncio, Numba, and memory/performance diagnosis.
- [AlgoMonster Quant SWE course, in Python](../algomonster-quant-course/README.md): the full [Quant SWE course](https://algo.monster/courses/quant/quant_course_introduction) (C++ on the site) in 10 module folders. It includes the 11 free lessons ported to Python, the 55 paywalled lessons reconstructed from their titles (marked as such), and all 48 problem sets solved in tested Python: data structures and allocators, concurrency, CPU/OS simulators, networking and market data, latency stats, trading systems and risk, and exact numerics. Every lesson has a C++ -> Python section, runnable models, and a self-check.
- [Quantt resources index](quantt-index.md): links to all 347 Quantt resource articles, grouped by topic, most relevant first. Third-party material on the source site; unverified.
- [Fourteen local coding exercises](coding-exercises.md): complete practice contracts, examples, solution reasoning, complexity, and proposed oracles; implementations are your exercises, not claimed tested code.
- [Interview practice and tracking](interview-practice.md): recruiter questions, technical/SQL/design/leadership prompts, both route checklists, and one progress/mistake log.
- [General system design](general-system-design.md): a 45-minute framework, estimation numbers, building blocks (load balancing, caching, replication, sharding, a tested consistent-hashing ring, queues, coordination, overload), and five worked prompts: market-data fan-out, a job scheduler, a rate limiter, a metrics pipeline, and alerting.
- [Low-level design drills](low-level-design-drills.md): a class-design routine, SOLID in interview terms, and three tested designs (event bus, job scheduler with retry policies, pluggable validation rules), plus prompts to practise without a reference.
- [Senior loop drills](senior-loop-drills.md): four timed rounds the job description implies, each with a rubric and reference answer: data modeling from a brief (tested SQLite schema), API design with versioning (tested signed keyset cursor), incident root cause from logs and metrics (tested publication gate), and turning an ambiguous request into a delivery plan.
- [Platform breadth](platform-breadth.md): columnar/analytical stores and ClickHouse, Spark batch and streaming, CI/CD, Docker and infrastructure as code, observability and OpenTelemetry for pipelines, and a working method for AI coding agents.

### First round and application

- [First-round coding track](first-round-coding.md): reported assessment and live-coding formats, 75 core problems across 24 patterns with a stretch set, an eight-week order, a Python toolkit for timed rounds, and simulation protocols.
- [Rapid-fire fundamentals](rapid-fire-fundamentals.md): hidden-answer drills on hashing, heaps, sorting, complexity, Python internals, concurrency, operating systems, networking, databases and distributed systems, and probability/estimation, plus the order for the deeper pillar question banks.
- [Behavioural starter](behavioral-starter.md): the 90-second "tell me about yourself" pitch, motivation and self-assessment questions, and answer skeletons for common senior/lead prompts.
- [Application kit](application-kit.md): role and timing, a defensible resume, recruiters and referrals, and a "why this company" answer built from public facts.

### Hands-on drills with tested answers

- [SQL drills](sql-drills.md): eight time-series queries (latest revision at a cutoff, top N with ties, running totals, bars, gaps and islands, as-of join, day-over-day change, sessionization), each checked in SQLite against its expected table and a randomized Python oracle.
- [pandas and NumPy drills](pandas-numpy-drills.md): grouped returns, rows-versus-time windows, cross-sectional ranks, `merge_asof`, bars, vectorizing loops, memory, and silent-correctness traps.
- [Python craft drills](python-craft-drills.md): a retry decorator, an atomic-write context manager, a streaming generator pipeline, a validating descriptor, a `Money` value object, and a sequence-protocol `TimeSeries`.
- [Code-review drills](code-review-drills.md): four realistic pull requests with planted bugs, answer keys ranked by severity, and tested fixes.
- [Debugging labs](debugging-labs/README.md): four broken programs with production-style tickets (a slow query, a blocked event loop, memory growth, duplicate rows after retries). Each check fails until you fix the root cause and also rejects the common half-fix; reference fixes explain the diagnosis.

| Drill set | Six-week sprint week | Foundation week | Time comes from |
|---|---:|---:|---|
| SQL drills 1–8 | 1 | 3 | Lab hours |
| Python craft 1–3 | 2 | 1 | One deep-exercise hour |
| pandas/NumPy 6–7 (vectorizing, memory) | 2 | 1 | Lab hours |
| pandas/NumPy 1–5 and 8 (groups, time, joins) | 3 | 4–5 | Lab hours |
| Python craft 4–6 | 4 | 2 | One deep-exercise hour |
| Code review 1–2 | 5 | 6 | One deep-exercise hour |
| Code review 3–4 | 6 | 7 | One deep-exercise hour |

Each drill set fits in one to two hours. A Python craft or code-review set replaces one of that week's two deep exercises, and the [route checklists](interview-practice.md#route-checklists) list only one exercise in those weeks; if a set runs to two hours, it replaces both. The simulation hour stays free for simulations and re-solves. Redo any drill you missed three days later, and log it in the [mistake log](interview-practice.md#mistake-and-evidence-log).

[Sources and technical qualifications](SOURCES.md) map important claims to primary documentation and distinguish historical inputs from current evidence. Each weekly guide also cites its relevant sources next to the material.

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

The roadmap these chapters started from ([provenance](../overlays/worldquant/README.md#5-provenance)) budgets 10 hours a week and leaves coding at 2.5 hours, too little for a reported first round of timed algorithm problems. This guide therefore plans **20 hours a week** for either route:

| Activity | Hours/week | What it covers |
|---|---:|---|
| Coding: timed pattern reps | 6.0 | About 10 problems from the [first-round track](first-round-coding.md) |
| Coding: deep exercises | 2.0 | About 2 [local exercises](coding-exercises.md) with oracles or the Week 5 references; a scheduled Python craft or code-review drill set replaces one of them |
| Rapid-fire fundamentals | 1.5 | 10–15 minutes a day from the [fundamentals deck](rapid-fire-fundamentals.md) |
| Platform or foundation lab | 4.0 | The week's chapter and its smallest falsifying lab, including the scheduled SQL or pandas/NumPy drills |
| System design | 3.5 | Prompts, capacity math, and failure walkthroughs |
| Leadership and application | 2.0 | Stories, architecture sheets, and the [application kit](application-kit.md) |
| Simulations and mistake review | 1.0 | Timed simulations and re-solves of logged failures |
| **Total** | **20.0** | |

On the foundation route, the platform/foundation lab hours follow that week's foundation topic. Simulations replace pattern reps in the weeks that schedule them; they do not add hours. If a week shrinks, cut lab scale and optional reading first, never the coding reps or correctness tests.

Even 120–160 hours (six or eight weeks) is a preparation plan, not a promise of an offer. The chapters contain more than anyone can implement in that time. Prioritize:

- **Must:** first-round coding volume and timed practice, point-in-time correctness, idempotency, bounded memory, SQL/layout reasoning, algorithm invariants, failure recovery, and honest architecture stories.
- **Should:** Iceberg/Delta mechanics, profiling, task orchestration, caching, fair-share scheduling, schema contracts, and publication gates.
- **Later:** tuning several distributed frameworks, operating a real multi-region catalog, custom Flight services, and advanced free-threaded-extension work.

## How to use each chapter

1. Start with the chapter's *In 60 seconds* summary and *Do not confuse* table, then read the mental model and vocabulary before opening library documentation. Reread the summaries for spaced recall.
2. Work through the example; explain what each assumption permits and excludes.
3. Do the smallest lab that can falsify your hypothesis.
4. Record input shape, versions, hardware, correctness checks, and measured results.
5. Answer the interview questions aloud before opening the hidden answer cues.
6. Write a one-page decision memo: requirements, alternatives, chosen design, failure modes, and what would change your mind.

Treat code blocks according to their labels:

- **Runnable:** self-contained standard-library examples. The documentation test harness executes these blocks.
- **Drill solutions:** SQL queries marked `-- drill:` run in SQLite against the practice tables; pandas/NumPy blocks marked `# solution` run after the shared `# setup` block. The harness executes both.
- **Review snippets:** blocks marked `# review:` contain deliberate bugs. The harness only checks that they compile.
- **SQL/architecture sketch:** demonstrates a model or configuration; requires the stated engine, catalog, schemas, or surrounding system. It is not a tested deployment.
- **Lab procedure:** instructions for an experiment, not a claim that the experiment has already run.

## Environment and version matrix

| Area | Baseline | Notes |
|---|---|---|
| Python runtime for runnable examples | **Python 3.12+** | The documentation harness and code snippets assume standard-library behavior on 3.12+ |
| pandas/NumPy drills | **pandas 3.1, NumPy 2.5** | Minimum versions in `pyproject.toml`, exact versions pinned in the committed `uv.lock`; pandas 3 enables Copy-on-Write and a default string dtype |
| SQL drills | **SQLite 3.28+** (window functions and `WINDOW` clause) | The queries also run in PostgreSQL; the harness uses the standard library's `sqlite3` |
| Free-threading discussion | Optional Python builds from **3.13+** | Experimental in 3.13, officially supported but still optional in 3.14; extension support varies, and the default CPython build keeps the GIL |
| SQL/Arrow/Iceberg/Kubernetes labs | Pin compatible engine/library versions | Many references use `stable`/`latest` docs; record exact versions used when reproducing experiments |
| Lab claims | Proposed exercises and sketches | No production benchmark or cluster deployment is claimed without explicit measured evidence |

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

From the repository root, `make test-prep` runs this harness together with the debugging-lab, inventory, AlgoMonster and tradermath suites. To run only this one:

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_quant_prep_examples.py' -v
```

The harness runs:

- the eleven labeled Python examples from the weekly guides, plus seven extended algorithm checks (including a randomized order-book oracle);
- the ten craft and code-review reference solutions, the consistent-hashing ring, the three low-level design references, the three senior-loop drill references, and the eight pandas/NumPy solutions;
- the eight SQL drills, against their expected tables and against randomized plain-Python oracles;
- a compile check of the four review snippets, plus six structure/link/inventory/standalone checks.

Only the pandas/NumPy drills need more than the standard library. They use the project's pinned dependencies and are skipped if those are absent. The storage, 10 GB/2 GiB, and distributed deployment labs are separate, unexecuted exercises, not results established by this harness.

A second harness checks the [debugging labs](debugging-labs/README.md): every broken lab must fail its checks and every reference solution must pass.

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_debugging_labs.py' -v
```

## Existing deep-dive material in this repository

- [Data Engineering](../../data-engineering/README.md): SQL, query optimization, streaming, and platform design.
- [Python Mastery](../../python-mastery/README.md): internals, concurrency, typing, and testing.
- [High Performance Python](../../high-performance-python/README.md): measurement, columnar execution, and memory.
- [Fluent Python](../../fluent-python/README.md): protocols, iterators, concurrency, and API design.
- [Queues](../../queues/README.md): delivery guarantees, acknowledgement, retries, and idempotency.
- [Network & Security](../../network-security/README.md): transport, authentication, and threat boundaries.

The broader eight-week route and this six-week sprint are alternatives within this repository. Use the [local exercise solution guides](coding-exercises.md) for algorithm depth and the [practice hub](interview-practice.md) for review; do not add another mandatory curriculum.

## Readiness scorecard

Score each dimension from 0 to 3:

- **0:** cannot explain it.
- **1:** can name tools, but cannot trace behavior.
- **2:** can derive the design and test important edge cases.
- **3:** can defend alternatives, operational cost, and recovery using evidence.

Assess storage, Python/memory, temporal correctness, ingestion/replay, distributed scheduling, replication, coding, and leadership separately. A useful final target is no zeroes, at least 2 in every must-have area, and 3 in your strongest two architecture areas. This is a self-assessment rubric, not an employer's scoring scheme.
