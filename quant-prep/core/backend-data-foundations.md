# Backend, SQL, Orchestration, and Operational Foundations

[Guide index](guide.md) · [Local practice hub](interview-practice.md)

Backend/API delivery, PostgreSQL, Airflow, network/security, Linux, and role-dependent AI tooling complement the six-week platform sprint. This chapter integrates those foundations using this repository's existing courses. Choose the sections that close your gaps; they replace other work within your weekly budget, not silently add hours.

**Status:** explanations and proposed labs; the SQL is an untested PostgreSQL sketch and framework configuration is version-dependent. Scope/provenance notes are centralized in the [guide index](guide.md) and [sources](SOURCES.md).

## In 60 seconds

- **One practice service exercises everything:** an ingestion-run API, an entitled observations API, a validating worker, a rerun-safe orchestration job, and an audit trail.
- **Each request owns its session and transaction.** Authorize against tenant, vendor, and the release being served; release database connections before long network calls or streaming.
- **Idempotency lives in the database:** store `(tenant, key, request digest, result)` under a unique constraint, return the stored result on retry, and reject the same key with a different payload.
- **PostgreSQL isolation:** Read Committed takes a snapshot per statement; Repeatable Read is snapshot isolation and still allows write skew; Serializable aborts anomalies with SQLSTATE `40001`, so the application retries the whole transaction.
- **Outbox:** the business rows and the outbox row commit together; the relay can publish twice, so consumers deduplicate by event ID, and it must not poll `id > last_id`, because IDs commit out of order.
- **Airflow schedules runs, not rows:** pass object references through XCom and pin inputs. In Airflow 3, a bare cron string has no real data interval and catchup is off by default; ask for interval semantics explicitly, and remember that `catchup=False` does not forbid backfills.
- **TLS protects the channel; authorization decides access.** Defend SQL injection, IDOR, SSRF, and JWT misuse with tests, not tool names.

**Do not confuse**

| Pair | Difference |
|---|---|
| Authentication vs authorization | Who the caller is vs which tenant, rows, and releases they may read |
| Kafka producer idempotence vs business idempotency | Deduplicates retried sends within a producer session vs one logical effect across application restarts |
| Logical date/data interval vs actual run time | Which data the run covers vs when the task happened to execute; in Airflow 3 a manual or asset-triggered run may have no logical date at all |
| `catchup=False` vs "no backfills" | Stops automatic historical scheduling vs manual or explicit backfills remain possible |
| TLS vs mTLS | The server is authenticated vs both peers are authenticated; neither grants dataset access |

**Priority:** Must — Sections 2, 3, 4 · Should — 1, 5, 6, 7 (Section 7's AI material is a JD requirement for the Senior SWE role; see [platform breadth](platform-breadth.md#5-working-with-ai-coding-agents))

> **Say this in the interview:** "Delivery is at-least-once, so I make the effect idempotent: the outbox row commits with the business row, and consumers deduplicate by a stable event ID."

## 1. One practice service, not six disconnected demos

Extend the [shared synthetic data contract](guide.md#shared-lab-data-contract) with a small research-data service:

- `POST /ingestion-runs`: accepts a source-object identity, checksum, parser version, and idempotency key; returns a run identity.
- `GET /observations`: accepts instrument, time range, approved release identity, and page cursor; checks tenant/vendor entitlements.
- A worker validates raw inputs, records revisions, and publishes a release only after quality gates pass.
- An orchestration job reprocesses a pinned historical input range without pretending it was available in the past.
- An audit trail records who requested a run, what inputs/code it used, and which publication it produced.

Start with PostgreSQL and a local worker. Introduce Kafka, object storage, or distributed compute only when a measured requirement justifies the extra failure modes. The same service provides SQL, API, ingestion, security, and incident interview examples.

## 2. FastAPI and async SQLAlchemy: define ownership

Read [FastAPI](../../python-mastery/05-fastapi-flask/README.md), [SQLAlchemy](../../python-mastery/06-sqlalchemy/README.md), [pytest](../../python-mastery/07-pytest/README.md), and [typing](../../python-mastery/08-mypy-type-annotations/README.md).

### Request and transaction lifetimes

1. Parse input into a typed boundary model and validate ranges, units, sizes, and identifiers. Type hints alone do not validate untrusted JSON.
2. Authenticate the caller, then authorize the requested tenant, instrument, vendor, and release. A valid token does not grant access to every row.
3. Acquire a request-scoped session. An `AsyncSession` is mutable transaction state: do not share one session among concurrently running tasks.
4. Begin the transaction around the business operation; commit only when all database invariants hold. Closing a session is not a substitute for an explicit commit policy.
5. Release database connections before long network calls or streaming a large response. A slow client must not monopolize a pool connection. The usual trap: a session from a `yield` dependency is cleaned up when the dependency exits, which can be after a `StreamingResponse` has finished sending, so the connection is held for the whole stream. Load what the response needs, commit, and close before returning the stream, or open a separately scoped session inside the generator. Check your FastAPI version's documented dependency-exit timing rather than assuming it.
6. Use explicit response models. ORM serialization can trigger implicit loads, expose private fields, or perform I/O at an unexpected point. Under `AsyncSession`, an implicit lazy load raises (`MissingGreenlet`) instead of quietly querying, so load relationships eagerly; create the session with `expire_on_commit=False` so attributes stay readable after commit without another round trip.

`async def` does not make synchronous database calls or expensive Python transforms nonblocking. Use async-native I/O, bounded offloading for blocking libraries, and an appropriate CPU execution boundary. Connect this to [Week 2's memory/concurrency cost model](week-02-python-performance.md).

### Reads, pagination, and retry contracts

- Prevent N+1 queries by deciding which relationships to load (`selectinload` is one option); count queries in tests.
- Use keyset pagination with a total order such as `(event_time, source_event_id, revision_id)`. Pin the release and filters in the cursor; mutable data can otherwise cause skips or duplicates between pages.
- Treat an opaque cursor as untrusted input. Validate/sign it as appropriate; a signed cursor still needs current authorization checks.
- For a repeated ingestion request, persist `(tenant, idempotency_key, request_digest, status, result)` under a unique constraint. Reject the same key with a different payload.
- If the first request commits but the response is lost, return its existing result on retry. Concurrent duplicate requests need database arbitration, not a check-then-insert race.
- A timeout does not prove the operation did not happen. Retry only with a safe/idempotent operation contract and a bounded deadline/backoff policy.

### Test the failure boundary

A proposed integration suite should cover missing/expired credentials, cross-tenant reads, invalid time ranges, cursor tampering, empty results, duplicate requests, concurrent duplicates, rollback on failure, lost-response retry, and cancellation cleanup. Use a real test database for transaction and isolation behavior; mocks cannot prove those properties.

A fixture's final `rollback()` does not undo commits already made by application code. For commit-capable integration tests, select and verify an isolation strategy: disposable databases/schemas, deterministic cleanup, or an externally managed transaction with correctly configured savepoints. Pin the SQLAlchemy and test-plugin versions.

**Interview cue:** “Each request owns its session, the database arbitrates duplicate identities, and authorization is checked against the data version being served.”

## 3. PostgreSQL: correctness before index slogans

Read [SQL fundamentals](../../data-engineering/01-sql-fundamentals/README.md), [PostgreSQL](../../data-engineering/02-postgresql-deep-dive/README.md), and [query optimization](../../data-engineering/03-query-optimization/README.md).

### SQL exercises to connect to temporal correctness

Practice joins without multiplying rows accidentally; deterministic `ROW_NUMBER()` deduplication; `LAG()` with an explicit calendar/gap policy; top-k aggregates; and rolling windows with explicit `ROWS` versus `RANGE` frames. In financial data, “previous row” is not necessarily “previous trading session.” Null and zero are different facts. The [SQL drills](sql-drills.md) give tested solutions to each of these patterns on small market-data tables.

For a tiny availability-aware query, suppose `observation_revisions` contains immutable revisions, a `logical_observation_id`, `instrument_id`, `event_time`, `available_at`, `revision_seq`, and `price_units`. The logical identity is scoped per instrument; revision sequences are unique within that identity.

```sql
-- sketch: PostgreSQL; named parameters supplied by the application.
-- This model treats later approved revisions as superseding earlier ones.
WITH eligible AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY instrument_id, logical_observation_id
        ORDER BY available_at DESC, revision_seq DESC
    ) AS choice
    FROM observation_revisions
    WHERE instrument_id = :instrument_id
      AND event_time >= :start_time AND event_time < :end_time
      AND available_at <= :knowledge_cutoff
)
SELECT logical_observation_id, event_time, price_units
FROM eligible
WHERE choice = 1
ORDER BY event_time, logical_observation_id;
```

This is a small teaching model, not complete bitemporal SQL: it assumes immutable observation event times and append-only superseding revisions. Cancellations, changed event timestamps, valid-time intervals, release membership, vendor conflicts, and entitlements need additional modeling. A backfill must retain its real approved visibility time. See [Week 3](week-03-ingestion-correctness.md).

### Index and MVCC reasoning

- A multicolumn B-tree's column order should follow actual predicates and ordering. Equality prefixes and range conditions interact; choose from plans, not a universal recipe.
- `INCLUDE` can support an index-only scan, but PostgreSQL must also establish tuple visibility. A covering index does not guarantee no heap reads; write-heavy tables and visibility-map state matter.
- Expression indexes can support a function predicate. A half-open timestamp range is often preferable to applying `DATE()` to each row, but “functions always prevent indexes” is false.
- Partial indexes help only when the query predicate can imply the index condition. Parameterized plans may complicate that implication.
- Ordinary `VACUUM` makes dead-tuple space reusable; it generally does not return the whole relation's space to the OS. `ANALYZE` updates statistics. Long-lived snapshots can prevent cleanup.
- Read Committed takes a new snapshot for each statement, so two reads in one transaction can disagree. Repeatable Read keeps the snapshot from the transaction's first statement; updating a row that a concurrent transaction changed and committed since then fails with SQLSTATE `40001`.
- Repeatable Read is snapshot isolation and still permits **write skew**: two transactions each check an invariant (for example "at least one approver remains"), then update different rows, and together they break it. Serializable detects such anomalies and aborts one transaction with `40001`. Retry the whole transaction with a bound, not just the failed statement, and keep side effects outside it until commit.
- For job claims, `SELECT ... FOR UPDATE SKIP LOCKED` lets workers take different queued rows without blocking each other, and a conditional `UPDATE ... WHERE state = 'QUEUED' RETURNING id` makes a single claim atomic. Neither detects a crashed worker; pair claims with leases and fenced attempts, as in [Week 4](week-04-distributed-global.md).
- Modern PostgreSQL can fold eligible nonrecursive, side-effect-free CTEs into their parent query. Multiple references and explicit `MATERIALIZED`/`NOT MATERIALIZED` affect behavior; not all CTEs are automatically inlined.
- `EXPLAIN (ANALYZE, BUFFERS)` executes the statement. Use safe test data; for writes consider a rollback transaction and still account for nontransactional side effects.

**Proposed lab:** generate skewed synthetic revisions, establish expected results from an independent oracle, compare two index orders, and record plans, rows examined, buffers, p50/p95 latency, insert cost, and storage. Repeat before/after statistics updates and with a long-running reader. Do not call a query optimized merely because it has an Index Scan.

## 4. Kafka, outbox, and Airflow: three different boundaries

Read [streaming](../../data-engineering/07-streaming-data/README.md), [queues](../../queues/README.md), [ETL/ELT](../../data-engineering/05-etl-elt-pipelines/README.md), and [Week 3 ingestion](week-03-ingestion-correctness.md).

### Queue delivery is not business-effect uniqueness

- Partition-local offsets identify consumption positions, not globally unique business events.
- Same-key partitioning preserves order within the chosen partition under the producer/application ordering policy. Changing partition counts, concurrent producers, or replay paths needs explicit analysis.
- Kafka producer idempotence protects retried sends in its supported scope, not arbitrary resubmissions from a restarted application.
- Kafka transactions can coordinate output records and input offsets in Kafka. An external PostgreSQL/object-store effect is not automatically inside that transaction.
- Commit consumer offsets only after the effect is durable (at-least-once). Committing first turns a crash into silent loss (at-most-once). On a rebalance, commit processed offsets when partitions are revoked (for example in a rebalance listener), or accept that the uncommitted tail is replayed to the new owner; idempotent effects make that replay safe.
- `auto.offset.reset=earliest` applies when there is no valid committed offset (including an out-of-range one); it does not rewind every existing group. “Earliest” means the earliest retained data, not all history.

For an outbox, commit business rows **and the outbox row in one database transaction**. A relay later publishes to Kafka and marks progress. A crash after publishing but before marking can cause duplicate publication, so downstream consumers still need stable event identities and idempotency. The database commit is atomic; database commit plus Kafka publish is not one ordinary atomic operation.

The relay has its own trap. Polling `WHERE id > last_id ORDER BY id` can skip rows permanently: sequence values are assigned when a row is inserted, not when its transaction commits, so ID 101 can become visible before ID 100. A relay that has already advanced past 101 never sees 100. Safe options: change-data capture from the write-ahead log (logical decoding, Debezium), which follows commit order; a published flag claimed with `SELECT ... FOR UPDATE SKIP LOCKED`; or a lag window that only reads rows older than the longest expected transaction, which narrows the gap rather than closing it.

### Airflow schedules runs, not row streaming

An orchestrator coordinates work; it is not the transport for every tick. A scheduled run's logical date/data interval is different from when its task actually starts. Make the input interval explicit, pin inputs, and write rerun-safe tasks.

**Airflow 3 changed the defaults** ([3.0 release notes](https://airflow.apache.org/docs/apache-airflow/stable/release_notes.html)):

- `create_cron_data_intervals` now defaults to `False`, so a bare cron string uses `CronTriggerTimetable`: the run fires at the cron time, and its data interval is zero-length. For Airflow 2's interval semantics (the run after Monday covers Monday), pass `CronDataIntervalTimetable` explicitly or set `create_cron_data_intervals=True`. Flipping that setting after Airflow 3 runs exist skips one scheduled run per DAG.
- `catchup_by_default` now defaults to `False`. Airflow 2 defaulted to `True`, so an un-annotated DAG would backfill every missed interval.
- Manual and asset-triggered runs can have `logical_date=None`. A task that derives its input window from `ds` or the logical date must handle that case or refuse to run, rather than guess.

In an interview, say which version you mean. "The run covers its data interval" is Airflow 2's default, and an explicit choice in Airflow 3.

- Pass object identities/manifests through XCom rather than large row lists. Persist bulk data in the selected data plane.
- `catchup=False` changes automatic historical scheduling; it is not a prohibition on backfills or manual historical runs.
- `depends_on_past` concerns the preceding task instance, not a general cross-DAG dependency or a universal check that all upstream data is correct.
- Use timezone-aware dates and an explicit trading-calendar policy. A daily cron schedule alone does not encode exchange sessions or publication holidays.
- Retry deterministic tasks against the same pinned inputs. Stage output, validate it, then publish under a fenced attempt/release identity.
- Bound backfill concurrency so historical work does not starve fresh ingestion. Monitor freshness and correction lag separately.
- Airflow import paths and backfill interfaces differ by major version; use documentation for the installed release rather than copying an unpinned decorator snippet.

**Proposed crash lab:** inject failure before the sink transaction, after commit/before acknowledgement, after outbox publish/before relay progress, during validation, and during release publication. Retry each run; compare logical output and audit history with the intended contract.

## 5. Network/security and low-level design

Read [protocols](../../network-security/01-protocols/README.md), [API design](../../network-security/02-api-design/README.md), and [secure communication](../../network-security/03-secure-communication/README.md).

Trace DNS → connection establishment → TLS certificate verification → request authentication → authorization → data access → audit. TLS protects the channel; it does not prove a caller is entitled to a dataset. mTLS authenticates peer identities; services still need an authorization policy.

| Threat/failure | Boundary to defend | Evidence to produce |
|---|---|---|
| SQL injection | Parameterized values; allowlisted dynamic identifiers | Malicious-input integration tests |
| IDOR/cross-tenant read | Object/row-level authorization, not only login | Tenant A cannot fetch B's object/cursor |
| SSRF in a vendor fetcher | Destination allowlist, DNS/address validation, redirect policy, network egress controls | Private/link-local destination and redirect rejection |
| JWT misuse | Algorithm allowlist; issuer, audience, expiry, required claims; key rotation | Wrong issuer/audience, stale key, expired token tests |
| Resource exhaustion | Bounded response size, queue/admission limits, per-tenant budgets | Slow client and oversized request tests |
| Retry storm | End-to-end deadline, capped exponential backoff with jitter, circuit breaking | Dependency-failure/load test |
| Secret leakage | Secret store, least privilege, redaction, rotation | Audit logs contain no tokens or vendor secrets |

A circuit breaker needs an explicit concurrency contract: one or a bounded number of half-open probes, classified failures, and protection against an older successful request closing a newly opened breaker. A three-state sketch without synchronization is not production-ready.

For low-level design, separate policy (authorization, retry, quality gates) from mechanisms (HTTP client, database repository, clock, queue). Keep invariant-owning state behind a small interface. Practice the local [wallet, logging, and cache design drills](interview-practice.md#low-level-design-drills). For tested local token-bucket/TTL contracts, use [Week 5](week-05-coding.md).

## 6. Linux, observability, and delivery

An operations explanation should connect symptoms to a hypothesis and a safe measurement:

- CPU saturation versus I/O wait: inspect process/thread activity and profiling evidence before adding workers.
- RSS, allocator/native memory, page cache, and cgroup usage are different quantities. Follow [Week 2](week-02-python-performance.md) before claiming a leak.
- File-descriptor exhaustion, connection pools, disk fullness, permissions, and stuck child processes can break an otherwise healthy application.
- Graceful shutdown stops admission, drains or checkpoints bounded work, closes connections, and respects a deadline. SIGKILL cannot run cleanup.
- A container shares the host kernel; requests/limits, namespaces, and cgroups are not equivalent to a dedicated VM. See [Week 4 isolation](week-04-distributed-global.md).
- CI should check formatting/types/tests, build a pinned artifact, scan dependencies, and exercise migrations. Use expand/contract migrations and a rollback/roll-forward plan compatible with both old and new application versions.

Track request latency/error rates and pool pressure, but also publication freshness, rejected/quarantined data, revision lag, duplicate attempts, and entitlement violations. Avoid unbounded-cardinality metric labels such as raw event IDs. Trace IDs join logs and traces; they are not authorization credentials.

**Proposed incident drill:** an ingestion release is late but all tasks are green. Investigate source completeness, quarantine counts, scheduler lag, publication gates, and consumers' chosen release. State who can publish/revoke, how affected researchers are notified, and how corrected outputs are distinguished. Use [Week 6's incident roles and stories](week-06-leadership.md).

## 7. Role-dependent AI tooling and finance awareness

Only allocate substantial AI/LLM *systems* preparation (building LLM features, evaluation pipelines) if the role asks for it. Working *alongside* AI coding agents is different: the Senior SWE job description lists it explicitly, so prepare the workflow and two true stories in [platform breadth, Section 5](platform-breadth.md#5-working-with-ai-coding-agents). Be able to explain a safe workflow: permitted synthetic inputs, least-privilege tools, human review for deployment/destructive actions, deterministic tests, secret/vendor-data boundaries, dependency verification, and an evaluation set for correctness. Model output is untrusted; generated code and retrieved instructions must not bypass those boundaries.

For finance-aware engineering, explain alpha as a proposed signal, OHLCV and session calendars, look-ahead/survivorship bias, revisions, transaction costs, and the difference between research simulation and trade execution. Sharpe ratio and drawdown need return frequency, annualization, risk-free/cost assumptions, and an observation window. VaR is a model/quantile estimate, not a guaranteed maximum loss. You do not need to invent trading experience or profitable alphas. Use the [quant-coding companion](quant-research-coding.md) for concrete statistical contracts.

## 8. Checkpoint and primary reading

You are ready for this foundation layer when you can demonstrate:

- A request/session/transaction boundary with ownership and cross-tenant tests.
- SQL results that stay correct under late revisions, and an index chosen from measured plans.
- A sink/outbox crash protocol with scoped guarantees.
- An interval-based, rerun-safe orchestration design with pinned inputs and bounded backfills.
- A threat model and a failure diagnosis, not just a list of tools.

Recommended primary references (not all newly retrieved): [SQLAlchemy async sessions](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html), [FastAPI testing](https://fastapi.tiangolo.com/tutorial/testing/), [PostgreSQL transaction isolation](https://www.postgresql.org/docs/current/transaction-iso.html), [CTEs](https://www.postgresql.org/docs/current/queries-with.html), [index-only scans](https://www.postgresql.org/docs/current/indexes-index-only-scans.html), [Airflow concepts](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/index.html), [OWASP API security](https://owasp.org/www-project-api-security/), and [OpenTelemetry concepts](https://opentelemetry.io/docs/concepts/).
