# Interview Practice, Checklists, and Progress Tracking

[Guide index](guide.md) · [Coding exercises](coding-exercises.md) · [Backend foundations](backend-data-foundations.md) · [Leadership guide](week-06-leadership.md)

This is the local practice hub for either route. Questions are generic Python/backend/data-platform practice, not known interview questions; confirm the current role, rounds, allowed language/tools, and duration with the recruiter using the questions below.

Use one 20-hour weekly budget, as set out in the [guide index](guide.md#make-the-schedule-realistic): 8 coding (6 timed pattern reps, 2 deep exercises), 1.5 rapid-fire fundamentals, 4 lab, 3.5 design, 2 leadership/application, and 1 simulations/mistake review. Mocks replace scheduled work; they do not add a second curriculum.

## Recruiter questions

1. Is the role backend/API delivery, research data infrastructure, distributed computation, or a mixture?
2. What language and runtime versions are expected? Are frameworks required or optional?
3. Which rounds cover coding, SQL, systems, domain knowledge, and leadership?
4. Are online-test tools or external libraries allowed? What are the actual durations?
5. What scope distinguishes senior from lead: design ownership, mentoring, incident responsibility, delivery, or people management?

Record the answers and date. Reprioritize the schedule from current evidence, not an old company-labeled problem list.

## Technical question bank

Answer aloud, then demonstrate a counterexample or small experiment. The answer cue is a checklist, not a script to memorize.

| Question | What a defensible answer includes | Local reading |
|---|---|---|
| Where does async improve a pipeline, and where does it fail? | Cooperative I/O, blocking calls, GIL/native-kernel boundaries, task/queue limits, cancellation and cleanup | [Python performance](week-02-python-performance.md) |
| Why can an Arrow/Polars pipeline still exceed memory? | Decoding/casts/intermediates, native allocations, queued work, aggregation cardinality, cgroup measurements | [Memory model](week-02-python-performance.md) |
| How do you own an async SQLAlchemy session? | Request/task lifetime, transactions, rollback, cross-tenant authorization, streaming-response lifetime, real DB tests | [Backend ownership](backend-data-foundations.md#2-fastapi-and-async-sqlalchemy-define-ownership) |
| Which PostgreSQL index would you choose? | Predicate/order/cardinality, measured plans, MVCC visibility, heap fetches, write cost, vacuum limits | [SQL foundations](backend-data-foundations.md#3-postgresql-correctness-before-index-slogans) |
| Why choose this Parquet/table layout? | Workload shape, partition cardinality, row-group statistics, actual scan bytes, skew, small-file maintenance | [Storage](week-01-storage-lakehouse.md) |
| Could this backtest see a future correction? | Event/receipt/availability time, revisions, cutoff, point-in-time universe/reference data, immutable release identity | [Temporal correctness](week-03-ingestion-correctness.md) |
| Does an outbox provide exactly-once Kafka delivery? | DB business/outbox atomicity, relay crash window, duplicates, sink idempotency and transaction scope | [Outbox/orchestration](backend-data-foundations.md#4-kafka-outbox-and-airflow-three-different-boundaries) |
| How do you make an Airflow backfill reproducible? | Logical intervals, pinned inputs/code, publication identity, bounded concurrency, quality gates, rerun contracts | [Orchestration](backend-data-foundations.md#4-kafka-outbox-and-airflow-three-different-boundaries) |
| Why is a Kubernetes/Ray request not a memory guarantee? | Admission accounting versus kernel enforcement, object store/worker heaps, OOM recovery, bounded application state | [Distributed resources](week-04-distributed-global.md) |
| How do you safely recover in another region? | Dependency-complete replicas, immutable references, catalog authority, fencing, lag/RPO/RTO, tested failover | [Global recovery](week-04-distributed-global.md) |
| What is wrong with pooling all dates for IC? | Daily population and universe, forward-label horizon, pooled versus date-level statistic, counterexample, undefined cases | [Statistical contracts](quant-research-coding.md) |
| How do you secure a vendor-fetch API? | Authorization, SSRF/DNS/redirect/egress controls, input limits, secret redaction, deadlines, adversarial tests | [Security](backend-data-foundations.md#5-networksecurity-and-low-level-design) |

### SQL drills

The [SQL drills](sql-drills.md) give tested solutions for the first four prompts below, with expected tables and traps; the last prompt needs a real PostgreSQL instance.

- Latest approved revision visible at a cutoff: specify identity and availability before choosing a window function. Test late corrections and ties ([drill 1](sql-drills.md#1-latest-revision-visible-at-a-cutoff)).
- Top-N instruments per session: use explicit ranking/tie policy and stable ordering; explain how filtering changes the ranked population ([drill 2](sql-drills.md#2-top-n-per-group-with-ties)).
- Running totals and moving averages: distinguish `ROWS` from time/range windows and handle duplicate timestamps intentionally ([drill 3](sql-drills.md#3-running-totals-rows-versus-the-default-frame)).
- Detect gaps/duplicates in vendor batches: define business identity, expected calendar, and source completeness rather than assuming contiguous integers ([drills 5 and 7](sql-drills.md#5-gaps-and-islands-consecutive-trading-days)).
- Diagnose a slow query: retain `EXPLAIN (ANALYZE, BUFFERS)` evidence, data shape, and write-side index cost; do not infer speed from index existence.

## System-design practice

Use a 40–45-minute practice framework: 5 minutes scope/contracts, 10 architecture/data flow, 15–20 one deep dive, 5 failures/security, 5 trade-offs and summary. This is a study format, not a claim about an employer's round.

| Prompt | Contract to defend | Deliverable / failure test |
|---|---|---|
| Market-data ingestion and publication | Duplicates, revisions, availability, schema/quality gates, entitlements | Trace a record; crash before/after sink commit and publication |
| Point-in-time research store | Cutoff semantics, revision identity, pinned releases, adjusted/reference data | Restatement and universe fixtures; query/lineage memo |
| Bounded research-job platform | Admission, hard isolation, fair share, skew, cancellation, retry fencing | Capacity arithmetic; one tenant must not starve all others |
| Multi-region research-data access | Object/table/catalog boundaries, dependency order, readable paths, write authority | Failover sequence with lag, missing objects, and split-brain cases |
| Reliable queue-backed API | Session/transaction ownership, idempotency key scope, duplicate attempts, deadlines | Crash-window table; distinguish delivery from business effect |
| Freshness/quality observability | Source completeness, publication lag, quarantine/correction rates, ownership | Investigate a stale release while tasks remain green ([worked incident drill](senior-loop-drills.md#3-incident-root-cause-from-evidence)) |
| Data model for vendor fundamentals | Internal identity, time-ranged identifiers, append-only revisions, cancels, DB-enforced constraints | [Drill 1](senior-loop-drills.md#1-data-modeling-from-a-brief): PIT query under ticker recycling and a cancel |
| Dataset access API | Resources, release pinning, keyset cursors, async exports, versioning and deprecation, gRPC evolution | [Drill 2](senior-loop-drills.md#2-api-design-with-versioning): pages stay consistent while a new release lands |
| "Make dataset onboarding faster" | Baseline, metric, thin slices, non-goals, team split, stakeholder updates | [Drill 4](senior-loop-drills.md#4-ambiguous-requirements-to-a-delivery-plan): one-page quarter plan |

The [local DE system-design course](../../data-engineering/11-system-design/README.md), [queue guide](../../queues/README.md), and Weeks 1–4 provide the design knowledge. Numbers such as input volume and latency are practice assumptions; state them and calculate rather than inventing company scale.

For general (non-data-platform) prompts such as market-data fan-out, a job scheduler, a rate limiter, a metrics pipeline, and alerting, use the [general system-design chapter](general-system-design.md#4-worked-prompts) and its building blocks.

### Low-level design drills

The [low-level design chapter](low-level-design-drills.md) gives a 40-minute class-design routine and tested references for an event bus, a job scheduler with retry policies, and pluggable validation rules. Practise these three without a reference:
- **Wallet/transfer service:** model immutable postings, currency/scaling, atomic transfer boundaries, idempotency keys, authorization, concurrency, and auditability. In-memory locks do not prove cross-process money-movement correctness.
- **Structured logging pipeline:** separate event schema, redaction, sinks, and backpressure/drop policy. Bound buffers, define shutdown behavior, and avoid recursive logging on sink failure.
- **LRU/TTL cache:** define expiry, eviction, time source, synchronization, ownership of mutable values, and actual per-operation complexity. Extend the [tested TTL reference](week-05-coding.md#7-lru-with-per-entry-ttl) only after writing the new contract.

## Leadership question bank

Prepare truthful STAR+L answers: situation, task, action, result, lesson. State personal contribution, timeframe, evidence, and uncertainty. Do not invent percentages or frame local practice as production experience.

1. Describe a decision where you rejected the more fashionable architecture. What constraints and measurements mattered?
2. Tell me about an incident. Who owned command, operations, and communication? What reduced recurrence?
3. How did you resolve a technical disagreement without hiding the trade-off?
4. When did you improve another engineer's ability to own a system rather than simply doing the work yourself?
5. Describe a delivery miss or wrong assumption. How did you detect it and change the plan?
6. How would you balance researcher speed, data correctness, platform cost, and entitlements?
7. What would change your mind about the architecture you are defending?

Use [Week 6](week-06-leadership.md) for incident roles, mentoring, decision memos, and final mock feedback, and the [behavioural starter](behavioral-starter.md) for the opening pitch, motivation questions, and short lead prompts (technical debt, delegation, estimation, disagreeing with your manager). Aim for two architecture narratives and at least five reusable stories, always including the wrong-call story and, for a lead role, the people-leadership story.

## Route checklists

Choose one route and one tracker. The coding items below are the week's deep exercises (about two a week; one in weeks with Python craft or code-review drills, which take the other deep-exercise hour), and the drill items follow the [drill schedule](guide.md#hands-on-drills-with-tested-answers); timed pattern reps follow the [first-round eight-week order](first-round-coding.md#5-eight-week-order), and the [application kit](application-kit.md#1-choose-the-role-and-the-timing) says when to apply.

### Six-week platform sprint

- [ ] Week 1: explain storage/layout trade-offs; select a measured SQL/layout experiment. Coding: pair counting and keyed frequency summaries. Drills: SQL 1–8.
- [ ] Week 2: bound queue/state growth and trace ownership/copies. Coding (one exercise): monotonic windows or rolling rank. Drills: Python craft 1–3, pandas/NumPy 6–7.
- [ ] Week 3: defend availability/revision/replay contracts and a crash-window test. Coding: DAG path, binary partition, or forbidden-pair sweep. Drills: pandas/NumPy 1–5 and 8.
- [ ] Week 4: defend fair admission, enforcement, reproducibility, and fenced recovery. Coding (one exercise): constrained top-k or permutation cycles. Drills: Python craft 4–6.
- [ ] Week 5: implement/test selected coding contracts and explain numerical error. Coding (one exercise): rank, EWMA, rolling correlation, or IC. Drills: code review 1–2.
- [ ] Week 6: finalize two architecture narratives, at least five stories (including the failure and people stories), and mock feedback. Re-solve failed exercises rather than adding a new tool stack. Drills: code review 3–4.

### Eight-week foundation route

- [ ] Week 1: Python internals/concurrency; bounded tasks/cleanup; one exercise: pair counting or frequency summaries. Drills: Python craft 1–3, pandas/NumPy 6–7.
- [ ] Week 2: API/session ownership and database integration tests; one exercise: windows or rolling rank. Drills: Python craft 4–6.
- [ ] Week 3: SQL/MVCC/measured plans plus storage depth; heaps/constrained top-k. Drills: SQL 1–8.
- [ ] Week 4: Kafka, idempotency, outbox crash windows; DAG dependencies or grid-path DP. Drills: pandas/NumPy 1–4.
- [ ] Week 5: Airflow intervals, quality/publication gates, backfills; binary partition or constraint sweep. Drills: pandas/NumPy 5 and 8.
- [ ] Week 6: point-in-time/platform design and numerical contracts; one exercise: rank/EWMA/correlation/IC. Drills: code review 1–2.
- [ ] Week 7: network/security, low-level ownership, limiter/cache; one exercise: permutation cycles or optional Fenwick follow-up. Drills: code review 3–4.
- [ ] Week 8: timed coding/design mocks, truthful leadership stories, and fixes from evidence. Redo every drill marked in the mistake log.

## Progress tracker

Enter six or eight rows according to your chosen route. Keep the detailed failure evidence in one log, not multiple counters of the same work.

| Route / week | Engineering evidence / tested contract | Pattern reps (count, hards, re-solves) | Deep exercises and oracle | Design decision / recovery test | Story / mock feedback | Next action |
|---|---|---|---|---|---|---|
| | | | | | | |

### Mistake and evidence log

| Date | Exercise / design | Contract missed | Failing counterexample | Fix and retest | Measurement / next review |
|---|---|---|---|---|---|
| | | | | | |

Record runtime/versions/input shape where relevant. A completed explanation, a passing local example, a measured lab, and real production ownership are different evidence categories. Leave unfinished labs explicitly marked unfinished.
