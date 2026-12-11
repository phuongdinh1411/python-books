# Senior Plan: Five Weeks at 10–12 Hours for a Working Engineer

[Guide index](guide.md) · [Short paths](minimal-path.md) · [First-round coding](first-round-coding.md) · [Senior loop drills](senior-loop-drills.md) · [Platform breadth](platform-breadth.md) · [Practice log](interview-practice.md#progress-tracker)

Use this plan if you are preparing for a senior data-platform/ETL software-engineering role, you have a full-time job, and you have 8+ years of experience; the [decision tree](../README.md#2-pick-one-plan) sends you here for that case. The six- and eight-week routes in the [guide index](guide.md#one-curriculum-two-routes) are for 20 hours a week; the [short paths](minimal-path.md) are for when the interview is under three weeks away. A worked company mapping: [WorldQuant overlay](../overlays/worldquant/README.md).

The plan follows the job description's emphasis: data and ETL systems, schema design and SQL, APIs, system design, production debugging, engineering practice, and leadership with AI tooling. Trading-infrastructure material in [`tradermath/`](../../tradermath/README.md) is optional for this role; take only what the [tradermath data-platform order](../../tradermath/chapters/README.md#which-order-to-study-in) lists.

## In 60 seconds

- **About 55 hours over five weeks**, 10–12 a week: weekday evenings of about an hour, plus one 4–5-hour weekend block.
- **Coding stays at about a third of the time** until you can pass two mediums in 45 minutes. The first round is reported to be a timed coding screen; ask the recruiter, but don't assume a waiver.
- **One design topic a week, each tied to the JD:** point-in-time data modeling, ingestion and incidents, APIs and storage engines, distributed processing and observability, then mocks.
- **Leadership runs throughout:** one or two true stories a week, so you have seven by Week 5 without a last-minute rush.
- **Cut order** if a week slips: optional reading → variations → stretch problems. Never cut timed coding or the weekly mock.

**Priority:** Must: every row marked ★ · Should: everything else

> **Say this in the interview:** "Most of my work is making data trustworthy at scale: clear identity and time semantics, idempotent ingestion, gates on content rather than on task status, and APIs that let people reproduce what they ran."

## Weekly shape

| Block | Hours | When | What |
|---|---:|---|---|
| Timed coding | 4.0 | 4 weekday evenings | About 2 problems an evening from the [core 75](first-round-coding.md#4-the-core-75-and-the-stretch-set); re-solves count |
| Fundamentals | 1.0 | 10 minutes a day | [Rapid-fire deck](rapid-fire-fundamentals.md), one section a week |
| Design and drills | 3.5 | Weekend block | The week's design chapter and one [senior loop drill](senior-loop-drills.md), timed |
| SQL, Python, breadth | 1.5 | One weekday evening | The week's SQL drills or [platform breadth](platform-breadth.md) section |
| Leadership | 1.0 | Weekend block | One or two stories in [Week 6](week-06-leadership.md) format |
| Mock and mistakes | 1.0 | End of weekend block | A timed mock or simulation; update the [mistake log](interview-practice.md#mistake-and-evidence-log) |
| **Total** | **12.0** | | Drop to 10 by halving the breadth block and taking two problems fewer |

## Day 0 (one hour, before Week 1)

- ★ Ask the recruiter the [recruiter questions](interview-practice.md#recruiter-questions): rounds, coding platform and language, whether there is an online test, durations, and what separates senior from lead for this team.
- Read the job description again and mark every line where you have a real example. The lines with no example are your study priorities.
- Draft the resume bullets from the [application kit](application-kit.md#2-resume-for-a-seniorlead-data-platform-role).

## Week 1: Identity, time, and SQL

| Block | Work |
|---|---|
| ★ Coding | Rows 1, 2, 3 of the core 75 (hashing, two pointers, sliding window): the first three problems of each |
| Fundamentals | [Rapid-fire Section 1](rapid-fire-fundamentals.md#1-data-structures-and-complexity) |
| ★ Design | [Week 3](week-03-ingestion-correctness.md) *In 60 seconds* and [Prompt A, the bitemporal research store](week-03-ingestion-correctness.md#3-prompt-a-bitemporal-feature-and-research-store); then [drill 1, data modeling](senior-loop-drills.md#1-data-modeling-from-a-brief), timed |
| ★ SQL | [SQL drills](sql-drills.md) 1, 2, 3 |
| Leadership | The [90-second pitch](behavioral-starter.md#1-tell-me-about-yourself-90-seconds); one [architecture deep-dive](week-06-leadership.md#2-two-architecture-deep-dives) evidence sheet |
| Mock | Re-do drill 1's first variation from a blank page, 30 minutes |

**Exit check:** you can explain why `(ticker, date)` is a bad key and write a point-in-time query from memory.

## Week 2: Ingestion, correctness under failure, and incidents

| Block | Work |
|---|---|
| ★ Coding | Rows 4, 5, 9 (stacks, binary search, heaps); build the [order book](week-05-coding.md#9-limit-order-book-price-time-priority) once as a live-coding warm-up |
| Fundamentals | [Rapid-fire Section 2](rapid-fire-fundamentals.md#2-python-language) |
| ★ Design | [Week 3 Prompt B, multi-vendor ingestion](week-03-ingestion-correctness.md#4-prompt-b-multi-vendor-ingestion-and-quality-platform), focusing on [crash windows](week-03-ingestion-correctness.md#idempotency-and-the-crash-windows); then [drill 3, incident root cause](senior-loop-drills.md#3-incident-root-cause-from-evidence), timed |
| ★ SQL / backend | [PostgreSQL correctness](backend-data-foundations.md#3-postgresql-correctness-before-index-slogans) and [outbox and Airflow](backend-data-foundations.md#4-kafka-outbox-and-airflow-three-different-boundaries); SQL drills 4, 5, 6 |
| Leadership | Story 2 (incident) and Story 6 (a wrong call) from [Week 6](week-06-leadership.md) |
| Mock | Explain the Kafka-to-PostgreSQL sink crash windows aloud in 10 minutes, recorded; then [debugging lab 4, duplicate rows](debugging-labs/README.md), 40 minutes |

**Exit check:** you can say where duplicates come from in an at-least-once pipeline and which table constraint stops them, and you can run an incident's first 10 minutes without touching code.

## Week 3: APIs, Python depth, and storage engines

| Block | Work |
|---|---|
| ★ Coding | Rows 6, 7, 10 (linked lists, trees, intervals); start one hard a week from the stretch column |
| Fundamentals | [Rapid-fire Section 3](rapid-fire-fundamentals.md#3-concurrency-and-memory) |
| ★ Design | [Request and session ownership](backend-data-foundations.md#2-fastapi-and-async-sqlalchemy-define-ownership); then [drill 2, API design](senior-loop-drills.md#2-api-design-with-versioning), timed |
| Python / breadth | [Week 2](week-02-python-performance.md) *In 60 seconds* plus its concurrency and memory sections; [columnar stores](platform-breadth.md#1-analytical-and-columnar-stores) |
| ★ SQL | SQL drills 7, 8; [debugging lab 1, slow query](debugging-labs/README.md), plus one `EXPLAIN (ANALYZE, BUFFERS)` reading exercise on a local PostgreSQL |
| Leadership | Story 1 (influence without authority) and Story 4 (raising the bar, mentoring) |
| Mock | A 45-minute live-coding simulation using the [first-round protocol](first-round-coding.md#7-simulations) |

**Exit check:** you can defend keyset over offset pagination, state your API versioning policy in two sentences, and say when PostgreSQL stops being the right analytics engine.

## Week 4: Distributed processing, operations, and ambiguity

| Block | Work |
|---|---|
| ★ Coding | Rows 11, 12, 16 (graphs, topological sort, 1-D DP); one assessment simulation (two unseen problems, 90 minutes) |
| Fundamentals | [Rapid-fire Sections 4 and 6](rapid-fire-fundamentals.md#6-databases-and-distributed-systems) |
| ★ Design | [General system design framework](general-system-design.md#1-the-45-minute-framework) and [prompt B, job scheduler](general-system-design.md#b-distributed-job-scheduler) or [prompt D, metrics pipeline](general-system-design.md#d-metrics-and-log-pipeline); then [drill 4, ambiguous requirements](senior-loop-drills.md#4-ambiguous-requirements-to-a-delivery-plan) |
| Breadth | [Spark](platform-breadth.md#2-spark-batch-and-streaming), [CI/CD and containers](platform-breadth.md#3-cicd-containers-and-infrastructure-as-code), [observability](platform-breadth.md#4-observability-for-data-pipelines) |
| ★ Leadership | [AI-agent workflow](platform-breadth.md#5-working-with-ai-coding-agents): write your two true stories; Story 3 (build vs buy), Story 5 (cross-timezone), Story 7 (leading people) |
| Mock | [Code-review drills](code-review-drills.md) 1 and 2, timed; [debugging labs 2 and 3](debugging-labs/README.md) (event loop, memory), 30 minutes each |

**Exit check:** seven stories drafted; you can explain a Spark skew fix, a content-based freshness SLI, and how you review agent-written code.

## Week 5: Mocks and re-solves

| Block | Work |
|---|---|
| ★ Coding | Re-solve every logged failure; rows 13 and 17 if time remains; one more assessment simulation |
| Fundamentals | Re-run the rapid-fire items you missed |
| ★ Mocks | The [final mock loop](week-06-leadership.md#12-final-mock-loop): system design (use the ingestion or research-store prompt), live coding, architecture and leadership, ideally with another engineer |
| Review | Code-review drills 3 and 4; re-do the drill variation you scored lowest on |
| Application | "Why this company" from the [application kit](application-kit.md#4-why-this-company-and-why-this-role) and your [overlay](../overlays/README.md); three [questions to ask](week-06-leadership.md#13-questions-to-ask-engineering-leads) |
| Final day | The [night-before sheet](minimal-path.md#5-the-night-before-sheet); stop studying |

## Coverage against a senior data-platform job description

| JD item | Where it is practised |
|---|---|
| Large-scale data and ETL, batch and streaming | [Week 3](week-03-ingestion-correctness.md), [Spark section](platform-breadth.md#2-spark-batch-and-streaming), [outbox and Airflow](backend-data-foundations.md#4-kafka-outbox-and-airflow-three-different-boundaries) |
| Schema design, data modeling, query optimization | [Drill 1](senior-loop-drills.md#1-data-modeling-from-a-brief), [SQL drills](sql-drills.md), [PostgreSQL section](backend-data-foundations.md#3-postgresql-correctness-before-index-slogans), [columnar stores](platform-breadth.md#1-analytical-and-columnar-stores) |
| APIs, messaging, integration layers | [Drill 2](senior-loop-drills.md#2-api-design-with-versioning), [backend foundations](backend-data-foundations.md), [queues guide](../../queues/README.md) |
| System design: distributed, fault-tolerant | [General system design](general-system-design.md), [Week 4](week-04-distributed-global.md) |
| Technical decisions and trade-offs | [Drill 4](senior-loop-drills.md#4-ambiguous-requirements-to-a-delivery-plan), Week 6 Story 3 and [RFC defense](week-06-leadership.md#11-defending-an-rfc-under-pressure) |
| Production issues and root cause | [Drill 3](senior-loop-drills.md#3-incident-root-cause-from-evidence), [debugging labs](debugging-labs/README.md), Week 6 Story 2 |
| Testing, CI/CD, observability, documentation | [Platform breadth sections 3–4](platform-breadth.md#3-cicd-containers-and-infrastructure-as-code), [code-review drills](code-review-drills.md) |
| Data structures, algorithms, language depth | [First-round coding](first-round-coding.md), [rapid-fire fundamentals](rapid-fire-fundamentals.md), [Python craft drills](python-craft-drills.md), [Week 2](week-02-python-performance.md) |
| AI-agent readiness | [Platform breadth section 5](platform-breadth.md#5-working-with-ai-coding-agents) |
| Mentoring and leadership | [Week 6](week-06-leadership.md), [behavioural starter](behavioral-starter.md) |

Not covered here, by design: C++, Scala and Rust depth; front-end frameworks. If the recruiter says the team needs one of them, budget it separately rather than squeezing it into this plan.
