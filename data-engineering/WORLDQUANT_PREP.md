# Preparing for the WorldQuant Senior Software Engineer role

Posting: <https://job-boards.greenhouse.io/worldquant/jobs/4672066006> (Hanoi or Ho Chi Minh City).

The role is on a data platform team. You would "design, build, and operate large-scale data and ETL systems that power the firm's research and investment workflows", with high autonomy: owning systems end to end, making architectural calls, explaining trade-offs to stakeholders, and mentoring through code review. The posting does not mention trading systems or low latency. It asks for depth in one language (Python is the natural choice, and it is the first "nice to have"), system design, ETL with batch and streaming, relational and columnar databases, API design, incident response, and openness to AI coding agents.

This course covers the data engineering half. The [Quant SWE course](../quant-swe-course/README.md) in this repository covers the language, algorithms, API, observability, and leadership half. Use both.

## Requirement by requirement

| Posting line | Where to study it | What you should be able to do in the interview |
|---|---|---|
| Design, develop, and own backend services and data pipelines at scale | Pillars 5, 6, 8, 9, 11 | Draw an ingestion-to-serving design for vendor data and defend every hop's idempotency |
| Schema design, query optimization, data modeling | Pillars 1, 2, 3, 4; Pillar 11 sections 5 and 7 | Design a bitemporal prices table and a security master; read an `EXPLAIN (ANALYZE, BUFFERS)` plan and fix the query |
| APIs, messaging systems, integration layers | Pillar 7; Pillar 12 section 6; Quant SWE 18, 28 | Choose REST, gRPC, Kafka, or an export job for a given consumer, and design cursor pagination with `as_of` |
| Drive technical decisions, evaluate trade-offs, define system boundaries | Pillar 10; Pillar 11 trade-off tables; Quant SWE 26, 31 | Argue Delta vs Iceberg, ClickHouse vs Postgres, batch vs stream, with the conditions that would change your answer |
| Take ambiguous requirements and break them down | Pillar 11 section 1 (clarifying questions) | Spend the first five minutes of a design round on numbers, consumers, and correctness requirements before drawing |
| Diagnose and resolve complex production issues | Pillar 3; Pillar 12 sections 3 and 4; Quant SWE 10, 29, p20, p22, p23 | Talk through the four scenarios in Pillar 12 section 3 without notes |
| Improve testing, CI/CD, observability, documentation | Pillar 12 sections 1, 2, 5; capstone steps 8, 9, 11; Quant SWE 08, 29, 32 | Describe the three levels of data tests and a merge-request pipeline with dbt slim CI |
| 8+ years; strong programming proficiency and language internals | Quant SWE 04, 06, 12, 10 | Explain the GIL and when threads, processes, or asyncio help; profile a slow function; explain memory growth |
| System design: event-driven, service decomposition, partitioning, caching | Pillar 11; Pillar 7; Quant SWE 19, 26, 31 | Design the market data pipeline and the job scheduler in Pillar 11 in 40 minutes each |
| Data engineering: ETL/ELT, batch and streaming, large-scale processing | Pillars 5 to 9 | Explain at-least-once plus idempotent writes, watermarks, CDC with deletes, small files, skew |
| Relational databases and columnar stores; strong SQL | Pillars 1 to 4; MySQL vs PostgreSQL | Write window-function and as-of queries on a whiteboard; explain MVCC in both PostgreSQL and InnoDB |
| Data structures, algorithms, design patterns | Quant SWE 05, 24 | Solve medium algorithm problems in Python in 30 to 40 minutes, talking while you code |
| REST/gRPC API design | Pillar 12 section 6; Quant SWE 28, p21 | Write a resource-oriented endpoint and a `.proto` file; explain idempotency keys, versioning, deadlines |
| Incident response, root-cause analysis, post-mortems | Pillar 12 sections 3 and 4; Quant SWE 27 | Tell one real incident story in the post-mortem structure |
| AI-agent readiness | Pillar 12 section 7; Quant SWE 32 | Describe concretely how you use agents today and the guardrails you keep |
| Nice: Python internals, asyncio, profiling, FastAPI, SQLAlchemy, pytest, mypy | Quant SWE 06, 10, 12, 28, 32; Pillar 12 | Same as above, plus a FastAPI service with typed models and tests |
| Nice: OpenTelemetry, Grafana, ELK | Pillar 12 section 1; Quant SWE 29 | Propagate a trace through Kafka; explain what you would put on a pipeline dashboard |
| Nice: Docker, GitLab CI/Jenkins, Ansible/Terraform | Pillar 12 section 5; capstone step 1 | Read and explain a multi-stage Dockerfile and a small Terraform resource |
| Nice: Kafka, Redis | Pillar 7; Pillar 12 section 6; Quant SWE 18, 31 | Consumer groups, lag, rebalances, DLQs; cache-aside with invalidation on corrections |
| Nice: Airflow | Pillar 5 | Data intervals, idempotent tasks, backfills, sensors in reschedule mode, Airflow 2 vs 3 differences |
| Nice: Scala for Spark, C++, Rust | Pillar 6 (Spark concepts only) | Not covered. Be honest; show that you know where they would help |
| Nice: React/TypeScript | Not covered | Out of scope |
| Nice: team leadership, sprints, code review, mentoring | Quant SWE 09, 27 | Two stories: a review that changed a design, and someone you helped grow |
| Nice: financial services background | Pillar 11 sections 5 to 7; capstone; Quant SWE 01, 02, 16 | Explain look-ahead bias, survivorship bias, corporate-action adjustment, and point-in-time joins, using the capstone's planted scenarios as examples |

### Platform design topics

The posting does not name these three topics. They extend its system design and ETL lines to a data platform shared by many research teams.

| Topic | Where to study it | What you should be able to do in the interview |
|---|---|---|
| Multi-tenant ingestion with validation, quarantine, and replay | Pillar 11 section 9 | Explain which gates block and which warn, who owns a quarantined row, and how you replay a year-old batch with new parser code |
| Feature and time-series store with point-in-time reads and reproducible backtests | Pillar 11 sections 5 and 10 | Write the as-of query with `available_at` and `recorded_at`, explain as recorded vs as computable, and list what a backtest manifest pins |
| Compute isolation, fair scheduling, observability, graceful degradation | Pillar 11 section 11; Pillar 12 sections 1 and 2 | Name the workload classes, show how a 200-job burst cannot delay production, and give your degradation order |

## What the loop probably looks like

The real rounds are not public, so ask the recruiter which rounds there are and whether an online coding test comes first. Prepare for these until you know more:

1. An online or live coding test: algorithms and data structures in Python, possibly SQL.
2. A Python depth round: internals, concurrency, performance, testing, typing.
3. A data and SQL round: schema design, query writing, query plans, indexes, transactions.
4. A system design round: most likely a data ingestion or processing system for research (Pillar 11, section 2 is the closest).
5. A behavioral or hiring-manager round: ownership, ambiguity, incidents, trade-offs explained to non-engineers, mentoring.

The application form asks whether you use WorldQuant BRAIN, the firm's public alpha research platform. An evening on BRAIN, building and simulating a few simple alphas, shows interest and teaches you what researchers on the other side of your pipelines need: clean point-in-time data, wide coverage, and fast simulation.

## Three-week plan

Two to three focused hours a day. If you have more time, follow the full schedule in [README.md](README.md) and use this as the final three weeks.

| Day | Data engineering (this course) | Software engineering (Quant SWE course) |
|---|---|---|
| 1 | Pillar 1: window functions, NULL traps; do the four exercises | 05 algorithms: two medium problems |
| 2 | Pillar 2: MVCC, index types, locks | 06 Python internals |
| 3 | Pillar 3: plans, statistics, the six slow-query patterns | 04 cost model; one algorithm problem |
| 4 | Pillar 4 including section 8 (ClickHouse, as-of joins) | 12 concurrency: threads, processes, asyncio |
| 5 | MySQL vs PostgreSQL: section 18 cheat sheet and sections 6, 7 | 10 debugging and profiling |
| 6 | Pillar 5: Airflow intervals, idempotency, dbt incremental models | Two algorithm problems, timed |
| 7 | Review: answer every Interview Q&A in Pillars 1 to 5 aloud | Rest or catch up |
| 8 | Pillar 7: Kafka semantics, lag, DLQ | 18 messaging and streams |
| 9 | Pillar 6: shuffles, skew, broadcast, Polars | 30 batch at scale |
| 10 | Pillar 8: Delta, CDC with deletes, quality gates | 17 reliable pipelines |
| 11 | Pillar 11 sections 1 to 3: framework, ETL design, market data design | 26 system design round |
| 12 | Pillar 11 sections 4 to 7: scheduler, financial warehouse, reference data | 16 time and correctness |
| 13 | Pillar 11 sections 9 to 11: multi-tenant ingestion, feature store, shared compute | Two algorithm problems, timed |
| 14 | Mock design round: Pillar 11 problem 1 or 4, timed, out loud | Rest or catch up |
| 15 | Pillar 12 sections 1 to 3: observability, SLOs, incidents | 29 observability |
| 16 | Pillar 12 sections 4 to 6: post-mortems, CI/CD, data APIs | 28 API design; 32 shipping software |
| 17 | Pillar 10: Delta vs Iceberg, in 60 seconds and the Q&A; then Interview Q&A in Pillars 6 to 8 and 11 | 31 caching and services |
| 18 | Write your story bank (below) and rehearse each story in two minutes | 27 leading as senior |
| 19 | Mock design round: Pillar 11 problem 2 or problem 4; mock incident: a Pillar 12 scenario | Two algorithm problems, timed |
| 20 | Weakest three topics from your notes | Weakest topic from your notes |
| 21 | Light review of every "In 60 seconds" block; prepare questions for them | Rest |

## Story bank

Prepare one real story for each line below. Use the same shape for all of them: the situation in two sentences, what you decided and why, what happened, and what you would do differently. Keep numbers in every story (rows per day, latency, hours saved, people affected).

| Posting line | Story to prepare |
|---|---|
| "Own critical systems end-to-end" | A system you built and then ran in production for months: what broke, what you changed |
| "Take ambiguous requirements and break them down" | A vague request you turned into a scoped plan; what you asked, what you cut |
| "Drive technical decisions, evaluate trade-offs" | A tool or design choice you made against an alternative someone else preferred, and how you decided |
| "Diagnose and resolve complex production issues" | Your hardest incident, told as a post-mortem: detection, containment, cause, fix, prevention |
| "Articulating technical trade-offs to stakeholders" | A time you explained a delay, a risk, or a cost to a non-engineer and changed their decision |
| "Mentoring others through code review" | A review where you taught something that stuck, and one where you were wrong |
| "Improve engineering practices" | A testing, CI, or observability change you introduced and what it caught afterwards |
| "AI coding agents as a force multiplier" | How you use agents now, one thing they did well, one mistake you caught in review |

## Questions to ask them

- Which datasets does the team own today, and who are the main consumers: researchers, production signals, or both?
- What is the stack for storage and processing (warehouse, lake format, Spark or not, Kafka or not), and what are you planning to change?
- How do you handle point-in-time correctness and corrections from vendors?
- What does on-call look like, and what was the last significant data incident?
- How does the Vietnam team split ownership with teams in other offices?
- How does the team use AI coding agents today, and what rules do you have around production access?
- What would you expect me to have shipped or owned after six months?

## Gaps to be honest about

- Scala, C++, Rust, React, and TypeScript are not covered by either course. If one comes up, say what you know and how you would ramp up.
- SQLAlchemy's ORM (sessions, loading strategies) is covered only lightly. If the recruiter says the team uses it heavily, work through the SQLAlchemy 2.0 tutorial and the N+1 problem in Pillar 3.
- The capstone's unit tests have been run, but the full Docker stack has not. If you show it, run it first and be ready to say which parts you ran. Its "In the interview" section maps likely questions to the parts of the project that answer them.
