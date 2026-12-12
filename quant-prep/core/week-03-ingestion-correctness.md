# Week 3: financial data ingestion and point-in-time correctness

[Guide index](guide.md) · [Previous: Python](week-02-python-performance.md) · [Next: distributed systems](week-04-distributed-global.md)

**Preparation checkpoint:** the [backend foundation chapter](backend-data-foundations.md) adds availability-aware PostgreSQL, request idempotency, outbox crash windows, and Airflow interval/backfill contracts. Use those with this chapter in foundation Weeks 4–5. Local DAG and constraint-sweep exercises are linked in the [coding guide](quant-research-coding.md#2-fourteen-local-exercises).

## In 60 seconds

- **Four different questions:** what we believe now, what we believed then, what a researcher could have seen then, and which exact release produced a result. Backtests need the third; reproducibility needs the fourth.
- **Knowledge time is approval-visible time, not receipt time:** a file received at 09:00 but approved at 09:20 is invisible to a 09:10 backtest. A July backfill never fabricates May availability.
- **Restatement rule:** original 1.20 available May 1, restated 0.90 available June 10. A May 15 cutoff sees 1.20; a June 15 cutoff sees 0.90.
- **Receipt is not publication:** a fact passes through durable raw receipt, validation, normalization and revision reconciliation, a candidate, an approval gate, and a release manifest before anyone is notified.
- **Idempotency key = one logical operation:** walk every crash window between receipt, sink commit, acknowledgement, and publication. Kafka exactly-once stops at Kafka's boundary.
- **Deterministic gates before statistics:** a 100× price shift is quarantined while consumers stay on the last approved release, with explicit staleness.
- **Capacity anchor:** 100M ticks × 80 B = 8 GB/day ≈ 2 TB/year raw; ~4,300 ticks/s across a 6.5-hour session. Research scans (100 jobs × 50 GB in 5 min ≈ 16.7 GB/s) can dwarf ingestion.

**Do not confuse**

| Pair | Difference |
|---|---|
| Event time vs availability time | When it happened at the source vs when an approved fact became queryable for this consumer |
| As-known vs latest-corrected | What was knowable at the cutoff vs today's best belief about the past |
| Snapshot/time travel vs point-in-time correctness | A physical table version vs a semantic policy over validity, availability, and universe |
| Retransmission vs correction | The same revision again (deduplicate; a different payload is a source conflict) vs a new revision that supersedes |
| DLQ vs quarantine | Individual messages that failed processing vs processable data that is unsafe to publish |

**Priority:** Must: Sections 1, 2, 3, 4, 6 · Should: 5, 7, 8 · Later: reconstructing historical source availability from vendor release history

> **Say this in the interview:** "A backtest may only see a fact that was approved and visible to that consumer by the cutoff, and every run pins one release manifest so it can be reproduced."

## 1. Correctness starts with the question

A research query can ask several different things:

- What do we **currently believe** happened on a historical date?
- What did the platform **believe at a past time**?
- What information was **available to a particular researcher/strategy** at that time?
- Which exact dataset release and code produced this result?

These are not equivalent. A backtest usually needs the third question and reproducibility needs the fourth. A snapshot alone does not define who could see a fact, whether it had been approved, or when its vendor released it.

## 2. Vocabulary: more than two timestamps

| Time | Meaning | Common mistake |
|---|---|---|
| Economic valid time | Period when a fact applies in the business domain | Treating a quarterly period end as publication time |
| Event time | When an event occurred at the source | Assuming events arrive in timestamp order |
| Source publication time | When the source released the information | Equating it to a vendor's later delivery |
| Vendor receipt / platform receipt | When a delivery boundary received the bytes | Backdating receipt during a historical backfill |
| System/transaction time | When the system recorded a version as current | Confusing it with economic validity |
| Consumer availability time | When the approved fact was queryable under the target policy | Ignoring quarantine, publication, or entitlement delays |

A simple bitemporal model uses **valid time** and **system time**. Market-data systems often also need event, source-publication, and consumer-availability timestamps. Record the distinctions even if one interface exposes only two dimensions.

The roadmap's `knowledge_time = ingestion time` is a useful starting convention, but not always sufficient. If a file arrived at 09:00 and cleared validation at 09:20, a 09:10 backtest must not see it merely because receipt preceded the cutoff.

Do not assert perfect clock truth. Preserve source precision/timezone, timestamp provenance, clock synchronization policy, and tie-breaking identifiers.

## 3. Prompt A: bitemporal feature and research store

### Clarify requirements first

Ask about:

1. Data families: ticks, fundamentals, macroeconomic releases, corporate actions, derived features.
2. Cutoff semantics: exchange event time, vendor publication, platform availability, or a specific strategy's access.
3. Corrections: append-only versions, cancels, restatements, and deletion requirements.
4. Query shape: one instrument over years, a daily universe, or feature joins across many datasets.
5. Reproducibility: exact historical releases, code version, model configuration, and calendars.
6. Volume/latency: both ingestion and historical query concurrency.
7. Entitlements: dataset, region, user/group, derived-data redistribution restrictions.

### Two useful representations

**Append-only observations:** retain each source revision with its first availability time. A query filters eligible observations, then selects the winning revision under a documented source-resolution policy.

**Explicit intervals:** represent facts using half-open intervals:

```text
valid_from <= economic_time < valid_to
system_from <= system_cutoff < system_to
```

A current interval can have a null/open end, with explicit query handling. Transactionally close the old system interval and insert the new version. When valid intervals overlap or split after a correction, interval maintenance is more involved than updating a single timestamp.

For quarterly fundamentals, a stable key might be `(instrument_id, metric, fiscal_period, source)`. For a trade, it might use a venue/source event identity. There is no universal "dedup by symbol and timestamp" rule: several legitimate trades can share a timestamp.

### Restatement example

```text
Fiscal period end: 2025-03-31
Original earnings: 1.20, available 2025-05-01 08:00Z
Restatement:       0.90, available 2025-06-10 08:00Z
```

- A query with cutoff May 15 sees 1.20.
- A query with cutoff June 15 sees 0.90.
- A latest-corrected historical report also sees 0.90, but is a different query contract.
- A backfill received in July must not fabricate May platform availability. An explicitly separate historical-source-availability reconstruction can use documented release history; name that policy and its evidence.

### Runnable: select an eligible revision

This is an append-only **single-key, single-source** reference model. It does not implement overlapping valid intervals, deletion, vendor arbitration, or tenant permissions.

```python
# runnable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

@dataclass(frozen=True)
class Observation:
    period_end: str
    available_at: datetime
    revision: int
    value: Decimal

def utc(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))

def value_as_known(
    rows: list[Observation], period_end: str, cutoff: datetime
) -> Decimal | None:
    if cutoff.tzinfo is None or cutoff.utcoffset() is None:
        raise ValueError("cutoff must be timezone-aware")
    eligible = [
        row for row in rows
        if row.period_end == period_end and row.available_at <= cutoff
    ]
    winner = max(
        eligible, key=lambda row: (row.revision, row.available_at), default=None
    )
    return None if winner is None else winner.value

rows = [
    Observation("2025-03-31", utc("2025-05-01T08:00:00Z"), 1, Decimal("1.20")),
    Observation("2025-03-31", utc("2025-06-10T08:00:00Z"), 2, Decimal("0.90")),
]
assert value_as_known(rows, "2025-03-31", utc("2025-04-30T00:00:00Z")) is None
assert value_as_known(rows, "2025-03-31", utc("2025-05-15T00:00:00Z")) == Decimal("1.20")
assert value_as_known(rows, "2025-03-31", utc("2025-06-15T00:00:00Z")) == Decimal("0.90")

# A late retransmission of revision 1 must not beat revision 2.
rows.append(Observation("2025-03-31", utc("2025-07-01T08:00:00Z"), 1, Decimal("1.20")))
assert value_as_known(rows, "2025-03-31", utc("2025-07-15T00:00:00Z")) == Decimal("0.90")
```

The winner is the highest validated revision among eligible rows; `available_at` only breaks ties. Ordering by arrival first would let a late retransmission of an older revision win, which the last assertion guards against. This assumes the source's revision numbers are trustworthy; without them, you need a deterministic source policy.

**Cancels are not deletions.** When a vendor cancels a record, append a tombstone revision (`is_cancel = 1`, no value) rather than deleting rows or writing `NULL` into the old one. A cutoff after the cancel then sees nothing (or the previous fact, for valid-time data), and a cutoff before it still reproduces the original. Also keep a cancel apart from a *delisting*, which is a new fact with its own effective date. [Senior loop drill 1](senior-loop-drills.md#1-data-modeling-from-a-brief) has a tested schema with cancels, and `BitemporalStore.retract` in [tradermath Chapter 10](../tradermath/chapters/10-lead-swe-quant-platform/README.md) shows the valid-time version.

### SQL sketch: availability-aware feature join

```sql
-- SQL sketch: window-function-capable engine; tables must be supplied.
-- decision_id is unique; observation_id is a stable deterministic tie-breaker.
WITH candidates AS (
    SELECT d.decision_id, f.value,
           row_number() OVER (
               PARTITION BY d.decision_id
               ORDER BY f.revision_id DESC, f.available_at DESC,
                        f.observation_id DESC
           ) AS rank
    FROM decisions d
    LEFT JOIN feature_observations f
      ON f.instrument_id = d.instrument_id
     AND f.metric = d.metric
     AND f.valid_from <= d.economic_time
     AND (f.valid_to IS NULL OR d.economic_time < f.valid_to)
     AND f.available_at <= d.knowledge_cutoff
)
SELECT decision_id, value
FROM candidates
WHERE rank = 1;
```

This illustrates eligible-candidate selection, not a universal full bitemporal query. An explicit system-interval representation additionally filters `system_from/system_to`; fiscal-period selection and source precedence must be modeled separately.

At billions of rows, a broad candidate join can explode. Consider pruning by metric/universe/date, instrument-local sorting, prepared point-in-time views, interval indexing in suitable engines, and incremental materialization. A one-dimensional `ASOF JOIN` does not automatically solve two temporal dimensions plus source precedence. See [DuckDB ASOF joins](https://duckdb.org/docs/stable/guides/sql_features/asof_join.html), and practise the one-dimensional case in [SQL drill 6](sql-drills.md#6-as-of-join-the-latest-quote-at-or-before-each-trade) and [pandas drill 4](pandas-numpy-drills.md#4-as-of-join-trades-to-quotes-without-look-ahead).

### Corporate actions and universe leakage

- Keep raw prices and versioned corporate-action facts.
- Derive adjustment factors using the facts eligible under the chosen cutoff policy.
- Distinguish ex-date, announcement date, effective date, and platform availability.
- Handle ticker changes and delistings through time-aware instrument/reference data.
- Build universes as known at the decision time; using today's surviving instruments introduces survivorship bias.
- Version exchange calendars and timezone mappings when changes affect results.

Applying today's fully adjusted historical series to every old decision can leak future actions. The correct adjustment policy also depends on the research question; explain it rather than declaring one adjustment scheme universally correct.

### Architecture sketch

```text
immutable raw + source provenance
  -> normalized observations and reference-data versions
  -> quality-approved release
  -> versioned temporal store / prepared PIT projections
  -> query service enforcing cutoff + entitlement + budget
  -> experiment manifest with release IDs and code/configuration
```

For multi-table consistency, publish a **release manifest** mapping dataset names to immutable versions. Resolve it once per experiment. One table's snapshot isolation does not atomically coordinate all related tables.

## 4. Prompt B: multi-vendor ingestion and quality platform

### Separate durable receipt from approved publication

```text
stream/file arrival
  -> receipt ledger + immutable raw bytes/checksum
  -> schema/parser validation
  -> normalize identity, units, timestamps
  -> dedup/revision reconciliation
  -> deterministic checks + statistical checks
  -> candidate dataset version
  -> approval/publication gate
  -> downstream release notification
```

Maintain provenance across stages: source, object identity, checksum, parser version, schema version, run ID, record identity, and candidate/release ID.

### Kafka and ordering

Kafka ordering is per partition, not globally across a topic. Choose the partition key based on the required ordering domain, volume skew, and rebalance behavior. A hot instrument can overwhelm a partition; sharding it requires a downstream ordering/reconciliation plan.

Retention must support outage/replay requirements. Consumer lag can represent intentional backfill, overloaded processing, or an unhealthy dependency; alert against workload-specific expectations.

Transactional consume-transform-produce can provide Kafka-scoped exactly-once processing. Name the parts:

- **Idempotent producer:** the broker assigns a producer ID, and per-partition sequence numbers let it discard retried duplicates. This also keeps per-partition order under retries; without idempotence that requires `max.in.flight.requests.per.connection=1`.
- **`transactional.id`:** a stable identity across restarts. Each new session bumps an epoch, and the broker fences a zombie producer still using the old epoch.
- **`sendOffsetsToTransaction`:** commits the consumed offsets in the same transaction as the output records, so input progress and output commit or abort together.
- **`isolation.level=read_committed`:** downstream consumers skip records from aborted or still-open transactions. The default `read_uncommitted` sees them.

This covers Kafka-to-Kafka only. It does not make an arbitrary HTTP call or object-store write exactly once. External sinks need coordinated transactions or idempotent/deduplicated publication. See [Kafka design](https://kafka.apache.org/documentation/#design).

### Idempotency and the crash windows

An idempotency key identifies a **logical operation**. For file processing, include immutable vendor delivery identity/checksum and transformation version. For records, use the vendor's validated identity/revision scope. A checksum alone cannot describe every business operation.

| Failure point | Risk | Required behavior |
|---|---|---|
| Before raw receipt is durable | Lost input if source is acknowledged | Do not acknowledge yet; replay |
| After durable receipt, before normalization | Repeated work | Resume/reprocess from receipt ledger |
| After sink write, before source acknowledgement | Duplicate delivery/output | Idempotent sink or committed-run deduplication |
| After source acknowledgement, before durable sink commit | Missing output | Avoid this ordering or coordinate transactionally |
| After candidate write, before publication | Orphan candidate | Reconcile candidate state; no premature notification |
| After publication, before notification | Missed wake-up | Transactional outbox or consumers that reconcile release state |

If duplicate delivery carries a different payload for the same supposed immutable event/revision ID, treat it as a source conflict. Silently dropping it hides a data-quality problem.

### Backfill design

Backfills should have their own resource limits, run identifiers, schema/parser versions, and release plans. They should not starve current ingestion or silently replace current data.

1. Identify the exact source range and expected completeness.
2. Reuse the normalized/validation path where semantics match.
3. Preserve historical event time but record actual new receipt/availability.
4. Write a candidate version and reconcile corrections/duplicates.
5. Validate against expected counts and affected partitions.
6. Publish an explicit release, with rollback and lineage.

Replayability requires retained raw data, parser versions/dependencies, calendars, identity mappings, and a documented correction policy. Kafka offsets alone are not enough.

### DLQ versus quarantine

- **DLQ:** failed messages with error class, payload reference, retry count, and diagnostic context. Requires owner, retention, redrive policy, and metrics.
- **Quarantine:** data that is structurally processable but unsafe to publish, such as a whole vendor file with suspicious price scaling.
- **Transient retry:** dependency/transport failures with bounded attempts, backoff, and jitter.
- **Permanent rejection:** contract violations that retries cannot repair.

Do not turn the DLQ into an unmonitored graveyard or auto-redrive malformed data forever.

## 5. Data quality: deterministic gates before statistics

### Deterministic checks

- Schema compatibility, required fields, enum/unit validity.
- Identity uniqueness under the defined revision scope.
- Referential integrity to a versioned instrument master.
- Timestamp precision, timezone, and session-calendar interpretation.
- File checksum, source range, row-count/trailer reconciliation.
- Domain rules appropriate to the instrument: negative prices are not universally impossible.
- Trade cancel/correction conservation and source sequence gaps.

### Statistical checks

Track null rates, instrument coverage, volume, delay distributions, value changes, and cross-vendor discrepancies. Use historical baselines conditioned on session/calendar, instrument class, and vendor. A holiday or a genuine market shock is not automatically corruption.

Use robust statistics where appropriate, such as median/MAD, but define minimum sample size and behavior when MAD is zero. Record multiple-testing/false-positive concerns. A quality threshold is a policy, not a fact discovered by the formula alone.

### Publication circuit breaker

For a vendor file whose prices suddenly shift by 100×:

1. Retain the raw file and receipt identity.
2. Mark the candidate failed/quarantined with the suspected unit issue.
3. Keep consumers on the last approved release, with explicit staleness metadata.
4. Alert the owning team; include affected instruments and candidate diagnostics.
5. Correct parser/contract only after confirmation; rerun and revalidate.
6. Publish the approved replacement and notify affected consumers.

If some rows can be accepted independently, define that contract in advance. Partial publication must not pretend the dataset is complete. For coordinated features, publish a release manifest only when all required components meet policy.

## 6. Capacity estimation: show the assumptions

Practice workload: 100M ticks per trading day, 80 raw bytes/tick, 252 trading days/year, 10 years. Decimal GB/TB below; these are not measured Parquet sizes.

```text
daily raw payload:     100,000,000 × 80 = 8 GB
annual raw payload:    8 × 252 = 2.016 TB
10-year raw payload:   20.16 TB
calendar-day variant:  8 × 365 × 10 = 29.2 TB
24-hour average:       100M / 86,400 ≈ 1,157 ticks/s
6.5-hour session:      100M / 23,400 ≈ 4,274 ticks/s
10× session peak:      ≈ 42,735 ticks/s ≈ 3.42 MB/s raw payload
```

At an assumed 0.35 compressed/raw ratio, 10-year compressed base data would be 7.056 TB. Add raw retention, revisions, snapshots, indexes/projections, metadata, intermediate outputs, and regional replicas separately. Compression depends on schema, order, codec, and data entropy.

For a 100× session burst, raw payload is about 34.2 MB/s. Add protocol/envelope overhead and retry/recovery traffic. A nightly 8 GB file delivered in five minutes needs about 26.7 MB/s before overhead, which is larger than the 10× streaming peak above.

Storage growth alone does not size research compute. If 100 jobs each scan 50 GB in five minutes, aggregate scan demand is about 16.7 GB/s before cache effects. That can dominate ingestion bandwidth.

Estimate required partitions/workers using measured sustainable per-worker throughput, skew, headroom, and recovery rate. Backlog drains only when processing capacity exceeds continuing arrival rate.

## 7. SLIs and operational contracts

| SLI | Definition to specify |
|---|---|
| Freshness | Eligible source event/publication to approved consumer visibility |
| Completeness | Expected source range/coverage present by the deadline |
| Correctness | Contract violations and reconciliation failures |
| Query latency | p50/p95/p99 for a named workload and concurrency |
| Recovery | Time to restore service and drain backlog after failure |
| Availability | Successful eligible requests over a defined window |

Avoid a generic "99.9% platform uptime" when approved data is stale or wrong. Define stale-read policy, degraded-mode signals, alert owners, and incident thresholds.

## 8. Labs and mocks

### Lab A: temporal fixtures

Create at least eight tests:

- Fact absent before first availability.
- Original value visible before restatement; corrected value after it.
- Exact boundary behavior at a cutoff.
- Backfill does not rewrite old platform availability.
- Same timestamp with two legitimate trades is not deduplicated.
- Cancel/correction is reconciled under its source semantics.
- Delisted instrument remains in the historical universe.
- Multi-table experiment pins one release manifest.

### Lab B: ingestion fault injection

Use synthetic files and a local receipt ledger. Kill the process after raw write, after normalized write, and before/after publication. Rerun the same delivery; verify one logical approved result and preserved provenance. Then inject a 100× scaling error and prove it never appears in approved queries.

### Two 45-minute mocks

- 5 min: clarify data families, temporal semantics, workload, entitlements, and capacity.
- 10 min: draw durable receipt through publication to query.
- 20 min: deep dive into versions, join layout, idempotency, quality, and replay.
- 10 min: failures, staleness, backfills, observability, and trade-offs.

When asked Lambda versus Kappa, discuss whether batch and streaming paths share semantics, whether retained logs can support replay, and the operational cost of duplicate implementations. A log-only design is not always realistic for historical vendor files.

## 9. Interview questions and answer cues

Answer aloud first, then open the cue.

1. **Why can't I just filter `event_time <= decision_time`?**
   <details><summary>Answer cue</summary>

   A historical event can arrive or be corrected after the decision; availability must also qualify it.

   </details>

2. **Is the latest snapshot point-in-time safe?**
   <details><summary>Answer cue</summary>

   Only if the query applies the defined temporal/availability policy and all needed versions are retained.

   </details>

3. **How do you prevent duplicate outputs after a crash?**
   <details><summary>Answer cue</summary>

   Describe the sink's idempotency/transaction protocol and acknowledgement ordering concretely.

   </details>

4. **Can you reject all extreme price changes?**
   <details><summary>Answer cue</summary>

   No; separate unit/contract errors from legitimate moves using instrument-aware checks and review policy.

   </details>

5. **How do you reconcile vendors?**
   <details><summary>Answer cue</summary>

   Preserve source facts; apply explicit source precedence/quality rules, version the arbitration policy, and retain conflicts.

   </details>

6. **How do you prove no look-ahead bias?**
   <details><summary>Answer cue</summary>

   Temporal fixtures, as-known universe/reference data, versioned adjustments, pinned releases, and lineage. No single SQL keyword proves it.

   </details>

## 10. Exit checklist

- [ ] Distinguish economic validity, event time, receipt, system time, and consumer availability.
- [ ] Trace a restatement without leaking it into earlier decisions.
- [ ] Explain snapshot versus semantic point-in-time correctness.
- [ ] Trace every acknowledgement/commit crash window.
- [ ] Quarantine a bad delivery while exposing staleness honestly.
- [ ] Defend capacity estimates and the assumptions behind them.
