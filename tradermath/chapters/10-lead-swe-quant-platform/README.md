# Chapter 10 — Lead and Senior SWE: Quant Platform, Low-Level Design and Architecture Leadership

**Not in the course outline.** This chapter was added for **lead/senior software engineer** loops in non-quant roles: platform, risk/P&L, data and reference infrastructure, research systems, and trading infrastructure.

Chapter 8 covers the low-latency execution path (ticker plants, gateways, matching engines). Python-heavy senior/lead rounds at quant funds and prop firms spend just as much time on **risk/P&L aggregation, security masters, incremental computation engines, production Python internals, and leading engineering teams that work alongside quants.**

Reference code is in [`ch10_lead_swe.py`](ch10_lead_swe.py) and tests in [`test_ch10.py`](test_ch10.py).

```bash
uv run pytest chapters/10-lead-swe-quant-platform -v
```

---

## 1. System design E: real-time risk and P&L aggregation at scale

Chapter 8 §6 sketched positions and P&L in ten bullets. In a lead SWE interview, this is often a **full 60-minute design round**.

**Prompt:** *"Design the firm-wide intraday Risk & P&L platform serving 150 traders/risk managers across 50 strategies, 20,000 instruments, and 100k fills/day, with live market ticks and options/derivatives Greeks."*

### What interviewers test at lead level

1. **Two clocks, two cadences:** fills arrive in bursts (source of truth for positions), market data arrives continuously (millions of ticks/s), and risk/Greeks models are CPU-heavy. You cannot recompute the whole portfolio on every tick.
2. **Consistency boundaries:** state plainly what is **authoritative** (the fill ledger), what is **strictly real-time** (pre-trade risk inside the gateway), and what is **eventually consistent / conflated** (desk & firm P&L dashboards, 250 ms–1 s refresh).
3. **Partial failures:** what happens when the options pricer crashes, one exchange's market data feed goes stale, or a drop copy lags? **Never show a plausible-looking wrong number.** Tag affected rows as `STALE` / `UNPRICED` and bubble the flag up the aggregation tree (strategy → desk → firm).

### Architecture

```
gateways (exec reports) ─┐
                         ├─► fill ledger (idempotent by (venue, exec_id))
exchange drop copies ────┘         │
                                   ▼
market data (L1 / curves) ─► pricing & risk workers (sharded by underlying / book)
                                   │   ▲
                                   │   └─ reactive dependency graph (spot/vol -> Greeks)
                                   ▼
                          aggregation tree (position -> strategy -> desk -> firm)
                                   │
                    ┌──────────────┴───────────────┐
                    ▼                              ▼
         conflating fan-out (250 ms)       breach / alert engine
         snapshot + delta to UIs           (desk/firm limits -> kill switch)
```

### Key design choices to call out

- **Snapshot + delta protocol for UIs:** when a trader opens the screen, serve a snapshot tagged with `seq = N`, then stream conflated deltas with `seq > N`. If the client falls behind or reconnects, re-snapshot rather than buffering unbounded history.
- **Conflation (`ConflatingMailbox`):** bound fan-out memory by *dirty keys*, not tick rate. A fast publisher never blocks on a slow browser tab.
- **Sharding & stragglers:** shard pricing by underlying/instrument so one hot options chain doesn't starve cash equities. Keep a separate pool for slow exotic pricers so fast delta/PnL updates aren't head-of-line blocked.
- **Start of day (SOD) and corporate actions:** intraday positions = `SOD official position (from clearing/accounting) + intraday fills`. Never reconstruct today's position by replaying 5 years of history at 9:29 a.m.
- **Reconciliation loop:** continuously compare gateway fills vs exchange drop copy intraday (alerts within seconds on missing/duplicate fills), and compare EOD positions vs clearing broker before next day's open.

---

## 2. System design F: security master, symbology, and bitemporal data

**Prompt:** *"Design the reference data / security master service used by both live trading and 10 years of historical backtests."*

Almost every quant SWE encounters this in their first month, and interviewers love it because it exposes whether you understand **point-in-time correctness** outside a toy `merge_asof`.

### Why symbology is harder than it looks

- **Tickers are not primary keys.** Tickers change (`FB` → `META`), get recycled after delistings, and collide across exchanges.
- **Multiple external IDs:** FIGI, ISIN, CUSIP, SEDOL, Reuters RIC, Bloomberg ticker, exchange-native numeric ID. Each vendor speaks a different dialect.
- **Internal immutable ID:** mint an internal `instrument_id` (UUID or int64) that never changes. External identifiers live in a time-ranged mapping table `(external_scheme, external_id, valid_from, valid_to) -> instrument_id`.

### Bitemporal model (`BitemporalStore`)

Every reference fact (ticker mapping, split factor, index membership, sector classification, vendor fundamental) has **two timestamps**:

| Axis | Meaning | Example |
|---|---|---|
| **`valid_time`** (business/effective time) | When the fact was true in the market | Q4 earnings apply to `2024-12-31`; split effective `2024-06-10` |
| **`known_time`** (system/assertion time) | When *we* received or restated the fact | Earnings published `2025-02-04`; vendor corrected a typo on `2025-02-12` |

Why both are mandatory:

- **Live trading** asks: `valid_at = now, as_of = now`.
- **Reproducible backtest** asks: `valid_at = t, as_of = t` (strictly what was known on date `t`, so zero lookahead).
- **Research / accounting audit** asks: `valid_at = t, as_of = today` (best current truth about date `t`, including restatements).
- **Append-only invariant:** never `UPDATE` a historical row in place. Appending a restatement with a newer `known_at` guarantees old backtests remain bit-for-bit reproducible.
- **Retraction vs delisting:** vendors send both, and pipelines often treat them alike. A *delisting* is a new fact with its own effective date (`put(..., valid_from=d, value="DELISTED")`). A *retraction* (vendor cancel) says an earlier assertion never should have existed: `retract(key, valid_from, known_at)` appends a tombstone, so later queries fall back to the previous fact while `as_of < known_at` queries still see the original. Turning a cancel into `value = None` or a hard `DELETE` breaks one of those two guarantees.

### Operational controls

- **Multi-vendor golden copy:** ingest primary + secondary feeds (e.g., exchange reference file + vendor). Diff before promoting to production; quarantine unexplained corporate-action changes (e.g., a 10:1 split appearing on only one feed) for human sign-off before market open.
- **Pre-open freeze:** publish an immutable versioned SOD security-master snapshot (`sm_version = 2026-04-14.1`) that every live process loads at startup. Intraday emergency patches bump the version and audit every consumer's loaded version.

---

## 3. Multi-part LLD beyond order books

Order books (Chapter 7) are the #1 quant LLD round. Two other archetypes show up constantly for senior/lead SWEs:

### A. Reactive / incremental dependency DAG (`ReactiveDAG`)

Used in live pricing engines, Greeks/risk trees, and derived market-data calculators.

**Core requirements interviewers probe:**
1. **Incremental propagation:** updating `spot` recomputes only downstream nodes, never unrelated subgraphs.
2. **Glitch freedom:** in a diamond `A -> B`, `A -> C`, `(B, C) -> D`, changing `A` must evaluate `D` **once** after *both* `B` and `C` have updated, never twice with `(new_B, old_C)`. Solution: discover the affected subgraph, then evaluate in **topological order** (Kahn's algorithm).
3. **Batch updates:** `set_inputs({"spot": 110, "vol": 0.25})` triggers a single pass over the union of affected subgraphs.
4. **Cycle rejection & atomic rewiring:** adding or changing a node's dependencies must check reachability *before* mutating the graph.
5. **Atomic failure:** if a node function raises mid-update, roll back every value (and any rewiring) so the graph is never half-updated. The reference snapshots the affected nodes' values before evaluating. Inputs that are NumPy arrays need explicit change detection (`equals=`), because `old != new` is elementwise and has no single truth value.
6. **Extensions to expect:**
   - **Cutoff / early stop:** if a node recomputes to the *same* value (e.g., a deep OTM option's intrinsic value stays `0.0`), don't propagate further down that branch.
   - **Error isolation:** if one pricer raises `ZeroDivisionError`, mark downstream nodes stale/errored without crashing sibling branches.
   - **Async / parallel levels:** nodes in the same topological wave with no inter-dependencies can execute concurrently.

### B. Slow-consumer fan-out policies (`ConflatingMailbox`)

Whenever a system fans out from fast producers to heterogeneous consumers, state the four explicit policies and when each is right:

| Policy | Behavior at capacity | When to use |
|---|---|---|
| **Block / backpressure** | Producer waits (`Queue(maxsize=N)`) | Internal batch/ETL pipelines; **never** on live market data fan-out |
| **Conflate by key** | Overwrite pending value per key (`ConflatingMailbox`) | Live L1 quotes, UI dashboards, risk/PnL snapshots (only latest state matters) |
| **Drop oldest + signal gap** | Ring buffer overwrites; reader detects `seq` jump | Telemetry, or readers capable of snapshot-resync |
| **Disconnect slow consumer** | Close socket / evict subscriber | Exchange/ticker-plant publishers protecting healthy subscribers |

---

## 4. Production Python and systems depth (what sets senior/lead candidates apart)

Beyond basic `threading`/`asyncio` (Chapter 6), senior/lead SWE loops at Python-heavy quant firms dig into:

### Serialization and IPC

- **`pickle` pitfalls:** slow, unsafe across untrusted boundaries, fragile across code versions, copies memory on every IPC hop.
- **Zero-copy IPC on one host:** `multiprocessing.shared_memory.SharedMemory` + `memoryview` / NumPy `frombuffer` / Apache Arrow IPC lets 32 worker processes read a 10 GB feature matrix with zero serialization and one copy in RAM.
- **Cross-service wire formats:**
  - **SBE / FlatBuffers / Cap'n Proto:** zero-copy decode for low-latency binary streams.
  - **Protobuf / Avro:** schema-evolved RPCs and durable event logs (backwards-compatible field evolution matters for replay!).
  - **Arrow / Parquet:** columnar exchange between Python, DuckDB, ClickHouse, and C++/Rust extensions.

### Operating long-running Python services

| Problem | Tool / Practice |
|---|---|
| CPU hotspots / GIL contention in prod | `py-spy` (sampling profiler, attaches to live PID with negligible overhead) |
| Memory leaks / fragmentation | `memray` (tracks C + Python allocations), `tracemalloc` (stdlib snapshots) |
| GC pause spikes on latency-sensitive Python | Pre-warm & call `gc.freeze()` after startup so long-lived objects aren't scanned every Gen-2 collection (or disable cyclic GC on short-lived workers with no reference cycles) |
| Hot-path logging overhead | Never format strings eagerly; pass structured fields to an async/ring-buffer writer off the critical path |
| Dependency & numeric reproducibility | Pin exact wheel hashes (`uv.lock`), record `git_sha` + `data_version` + `numpy/blas` version on every backtest/prod artifact |

### Storage and transactional correctness in OMS / post-trade ledgers

- **Idempotency keys in SQL:** enforce `UNIQUE (venue, exec_id)` at the database layer so retries and reconnects cannot double-book fills even across process restarts.
- **Transactional outbox:** when updating an order/position table *and* publishing an event to Kafka/NATS, write both in one DB transaction (state row + outbox row) and relay the outbox asynchronously. Eliminates the "DB committed, publish failed" split-brain.
- **Optimistic concurrency:** `UPDATE orders SET state = ?, version = version + 1 WHERE id = ? AND version = ?` prevents two concurrent gateway workers from clobbering each other's state transitions.

---

## 5. Lead-level engineering scenarios

### A. Zero-downtime migration of a live trading or risk system

A classic lead question: *"We have a 10-year-old monolith calculating firm risk. How do you migrate it to your new service without halting trading?"*

1. **Freeze & characterize the contract:** capture real inputs and outputs from production first (don't trust documentation over live behavior).
2. **Shadow / dark-launch:** feed the exact same production fills and ticks to the new service in read-only mode (no alerts/orders acted upon).
3. **Automated continuous diffing:** compare old vs new outputs on every tick/EOD run. Categorize diffs: *bug in new* (fix), *bug in old* (document & get desk sign-off), *expected rounding* (define tolerance).
4. **Strangler cutover by blast radius:** migrate one low-risk desk/strategy/asset class first, keep instant rollback to the old path, expand only after N clean trading days.
5. **Decommission:** delete the old path and feature flags promptly (Knight Capital lesson).

### B. The quant–SWE interface: building paved roads

At quant firms, researchers write exploratory Python/notebooks fast; SWEs own production reliability. Weak leads become either **ticket-takers** (rewriting every notebook by hand) or **gatekeepers** (saying "no" with heavy process). Strong leads build **paved roads**:

- **Shared typed SDKs** where point-in-time joins, universe filtering, and corporate-action adjustments are the default, so lookahead bias is *hard* to introduce accidentally.
- **Backtest-to-prod parity:** the same feature/signal code runs in historical simulation and live trading via an identical event/data interface.
- **Self-serve guardrails:** automated CI checks for causality (perturbing future inputs), determinism, memory/latency budgets, and shadow-mode dry runs before any alpha goes live.
- **Speak the desk's language:** frame tech debt in terms of *research iteration speed*, *execution slippage*, or *operational risk*, not abstract cleanliness.

---

## 6. RFC critique drill (30 min timed practice)

Lead-level loops often hand you a flawed 1-page design doc and ask: *"What's wrong with this, ranked by severity?"* Read the proposal below and list the bugs **before** checking the answer key.

> **RFC: Intraday Position & Risk Service v2**
> 1. Each strategy publishes its own fills to Kafka topic `fills` partitioned randomly across 16 partitions.
> 2. A Python consumer group of 16 workers reads `fills`, updates `positions` in Postgres using `SET qty = qty + delta`, and calls `redis.set(f"pos:{sym}", new_qty)` before committing the Kafka offset.
> 3. Every second, a background thread queries `SELECT * FROM positions`, joins with the latest tick from Bloomberg via `datetime.now()`, prices all options with a Python Black–Scholes loop inside the asyncio event loop, and pushes the full JSON table to 120 trader browsers over WebSockets.
> 4. When a desk breaches its risk limit, the service updates `limits.halted = true` in Postgres; gateways poll Postgres every 10 seconds to check the flag.

<details>
<summary>Answer key (check after your 30-min critique)</summary>

Ranked highest-impact first:
1. **Silent double-counting & wrong positions (P0):** Random partitioning breaks per-symbol/per-account ordering, and `qty = qty + delta` with no `exec_id` idempotency key double-counts every Kafka redelivery/rebalance. Partition by `(account, symbol)` and store an append-only deduplicated fill log (`UNIQUE (venue, exec_id)`).
2. **Kill switch takes up to 10 seconds and fails open on DB outage (P0):** A runaway strategy can send 100,000 orders in 10 s. Kill switches must be push-based, sub-millisecond, in-memory on the gateway, and fail closed.
3. **Dual-write inconsistency (P1):** Writing Postgres + Redis without an outbox/single source of truth diverges on crash or concurrent updates, and updating Redis before commit leaks uncommitted/replayed state.
4. **No independent drop-copy / reconciliation (P1):** Trusting only self-reported strategy fills misses exchange-side fills, partial disconnects, and strategy crashes.
5. **Event-loop starvation & head-of-line blocking (P1):** Running a CPU-bound options pricing loop + synchronous DB query inside an `asyncio` event loop freezes all WebSockets and heartbeats. Offload pricing to worker processes/C++/NumPy and separate ingestion from UI fan-out.
6. **Wall-clock join & un-conflated full-table broadcast (P2):** `datetime.now()` breaks replayability and ignores stale quotes (no staleness flag). Pushing the entire JSON table every second to 120 slow browsers causes backpressure/OOM; use snapshot + conflated deltas.

</details>

---

## 7. Exercises

1. **Value-cutoff optimization:** extend `ReactiveDAG` so if a computed node evaluates to the same value as before (`==`), its downstream children are *not* scheduled unless another parent changed. Test on `max(spot - 100, 0)` moving `spot` from `80` to `85`.
2. **Error isolation in `ReactiveDAG`:** instead of rolling back the whole update, record a sentinel `ErrorValue(exc)` on the failing node and its descendants without aborting unrelated branches.
3. **Fast `BitemporalStore`:** replace the linear scan in `get()` with `bisect` over `known_at` (or an index by `valid_from`) and benchmark 100k restatements.
4. **Zero-copy IPC benchmark:** pass a 100 MB NumPy array to 4 worker processes via `ProcessPoolExecutor` (pickled) vs `multiprocessing.shared_memory.SharedMemory`, and measure wall time and peak RSS.
5. **Write an RFC:** draft a 1-page migration plan for replacing a legacy EOD P&L batch job with an intraday streaming P&L service (shadow diffing, tolerance rules, cutover criteria, rollback).

---

## 8. Mock interview (60 min, lead SWE bar)

- **0–30 min (System Design):** *"Design the firm's intraday Risk & P&L platform (Design E)."* Expect push-backs on: stale market data during an exchange halt, slow options pricers blocking cash equity PnL, drop-copy mismatch mid-day, and reconciling SOD positions.
- **30–50 min (Live LLD):** *"Implement the core incremental dependency graph that recalculates portfolio Greeks when one underlying spot moves, without redundant evaluations in a diamond graph. Now extend it to support batch updates of 50 spots at once."*
- **50–60 min (Leadership):** *"A head of research wants to put a new Python signal library live tomorrow by bypassing your staging/shadow suite because it's 'just a small feature change'. Walk me through that conversation."*
