# Chapter 8 — System Design for Trading Infrastructure

> **Scope:** trading-technology roles only (ticker plants, gateways, low latency). For a data-platform/ETL role, use [`worldquant-prep/week-03-ingestion-correctness.md`](../../../worldquant-prep/week-03-ingestion-correctness.md) and [`worldquant-prep/general-system-design.md`](../../../worldquant-prep/general-system-design.md) instead; from this chapter only §2 (the sequenced log) and §5 (tick data store) transfer.

**Not in the course outline.** This chapter was added for **senior/lead software engineer** loops, where the design round often decides the level you're offered. It's original material written from general industry knowledge.

Reference code is in [`ch08_systems.py`](ch08_systems.py) and tests in [`test_ch08.py`](test_ch08.py). The code is the testable *core* of each design: the part an interviewer asks you to write after the whiteboard.

```bash
uv run pytest chapters/08-system-design -v
```

Related material in the sibling folder: [`../../../worldquant-prep/week-03-ingestion-correctness.md`](../../../worldquant-prep/week-03-ingestion-correctness.md) (bitemporal data, vendor ingestion) and [`../../../worldquant-prep/week-04-distributed-global.md`](../../../worldquant-prep/week-04-distributed-global.md) (research compute, multi-region). This chapter doesn't repeat them. It covers the *real-time* side: market data, orders, risk, positions.

---

## 1. How the design round differs at a trading firm

At a web company the design round is mostly about scale: users, QPS, sharding. At a trading firm, scale is usually *smaller* (one exchange, thousands of symbols, a few hundred strategies), but the bar on four other things is much higher:

| Property | What they're listening for |
|---|---|
| **Correctness** | Exactly which state is authoritative, and how you prove two copies agree. A wrong position is worse than a slow one. |
| **Determinism** | Can you replay yesterday and get the same outputs, bit for bit? This is how incidents get debugged and how backtests are trusted. |
| **Latency, and its tail** | Where the microseconds go on the hot path, and what you keep *off* it. p99.9 matters more than the mean. |
| **Failure behavior** | What happens on a gap, a disconnect, a crashed process, a bad deploy, a runaway strategy. "Fail safe" usually means *stop trading*, not *keep going*. |

The interviewer is usually an engineer who has run these systems. Generic answers ("add Kafka, add a cache, use microservices") lose points. Precise answers about **sequence numbers, ownership of state and failure modes** win them.

### A structure for 45–60 minutes

1. **Clarify (5 min).** Who are the users (strategies, traders, risk, ops)? What latency budget? Which markets and protocols? What volume, at the **peak**, not the average? What's authoritative? What happens if it's down for a minute?
2. **Numbers (3 min).** Messages per second, bytes per message, storage per day, latency budget per hop. Write them down; refer back to them.
3. **Interfaces and events (5 min).** The messages that flow between components. Name the sequence numbers and ids.
4. **Components and data flow (10 min).** Draw boxes. For each, say what state it owns.
5. **The hot path in detail (10 min).** Where threads are, what's in memory, what's allocated, what's logged.
6. **Failure modes (10 min).** Walk the table: crash, gap, slow consumer, bad input, bad deploy, clock problems.
7. **Evolution (5 min).** What you'd build first, what you'd measure, and what you'd change at 10× volume.

### Numbers worth knowing (orders of magnitude, not facts to quote)

| Thing | Rough magnitude |
|---|---|
| L1 / L2 / L3 cache / DRAM access | ~1 / ~4 / ~15 / ~80–100 ns |
| A syscall; a context switch | ~100 ns–1 µs; a few µs |
| Kernel UDP/TCP send/receive | several µs; kernel bypass gets it near ~1 µs |
| Same-rack network hop | a few µs |
| Software tick-to-trade (feed in → order out) at a fast shop | single-digit to tens of µs; FPGA paths are sub-µs |
| Chicago ↔ New Jersey one way | ~4 ms by microwave, ~6.5 ms by fiber |
| Market data peak (US equity feeds) | millions of messages/s; US options (OPRA) tens of millions/s |
| Raw tick capture, a large market, per day | order of terabytes (compresses well) |
| A Python function call | ~50–100 ns; a dict lookup ~20–50 ns |

The point isn't the exact values. It's showing that you **budget latency by hop** and know which costs dominate.

---

## 2. The pattern behind most of these systems: a sequenced log

Many trading systems (exchanges, OMSs, risk engines) are built the same way:

```
 inputs ──► SEQUENCER ──► durable, ordered log ──► deterministic state machine(s) ──► outputs
 (orders,    (assigns one    (disk + replicated     (single-threaded; the only        (fills, acks,
  cancels,    total order)    to a backup)           input is the log)                 market data)
  md)
```

This is the **state machine replication** idea, popularized in trading by the LMAX architecture. Why it's so common:

- **Determinism:** the engine's state is a pure function of the log prefix. A backup that replays the same log has the same state, so failover is "promote the backup, it's already at seq N".
- **Debuggability:** an incident is reproduced by replaying the log up to the bad seq, on a laptop.
- **Speed:** a single thread with everything in memory and no locks is extremely fast. Throughput comes from **sharding by instrument**, not from multithreading one book.
- **Recovery:** snapshot periodically (state + the seq it reflects), then replay only the tail.

`MatchingEngine` in the reference code is this pattern around Chapter 7's `OrderBook`. The rules it enforces are what the interviewer wants to hear:

| Rule | Why | Test |
|---|---|---|
| The log is the only input: no clock reads, no randomness, no I/O inside `apply` | Otherwise replicas diverge | `test_replay_is_deterministic` |
| A bad command produces a deterministic **reject output**, never an exception | One malformed message would otherwise crash *every* replica at the same seq | `test_bad_command_is_a_deterministic_reject` |
| `seq <= last_seq` is ignored | Redelivery after reconnect is normal | `test_duplicate_delivery_is_ignored` |
| `seq > last_seq + 1` raises | A gap means lost input: recover, never guess | `test_gap_raises_instead_of_guessing` |
| A snapshot records state **and** its seq, and is a deep copy | Snapshot + tail must equal a full replay | `test_snapshot_plus_tail_equals_full_replay` |

**Where time comes from:** if the engine needs time (order expiry, auction start), the sequencer stamps it *into the event*. The engine reads `event.timestamp`, never the wall clock. Same for anything random.

**Trade-offs to state:** the sequencer is a single point of ordering, so it must be very fast and highly available (primary/backup with the log replicated before it's acknowledged). Durability costs latency: an `fsync` per message is too slow, so systems batch writes, replicate to a backup's memory, or both. Say which guarantee you're giving: "acknowledged means it's in two machines' memory" is a legitimate, common choice.

---

## 3. Design A: a market data ticker plant

**Prompt:** "Design the system that takes exchange market data and delivers it to 200 strategies on 50 servers."

### Requirements to clarify

- Which feeds and protocols (binary multicast, ITCH-style)? Full depth (L3) or top of book?
- Do consumers want **raw** exchange messages, a **normalized** format, or **built books**?
- Latency budget for the fastest strategy vs the rest? (Often two tiers: in-process for the fastest, a network fan-out for everything else.)
- Must everything be recorded for replay and research? (Almost always yes.)

### Architecture

```
Exchange A-line ─┐                    ┌─► book builder ─► shared memory ring ─► co-located strategies
                 ├─► feed handler ────┤      (per symbol shard)
Exchange B-line ─┘   (arbitrate A/B,  ├─► normalizer ─► internal multicast ─► other servers / strategies
   ▲                  seq/gap check,  │
   │ retransmit /     decode)         └─► recorder ─► raw capture files (pcap + hardware timestamps)
   └ snapshot channel                                     └─► nightly normalize ─► tick store (Design C)
```

Key decisions:

- **A/B line arbitration:** exchanges publish identical multicast streams on two paths. Take whichever copy of each seq arrives first. That's Chapter 4's `SequenceTracker` with duplicates expected.
- **Gap handling:** if both lines miss a seq, request a retransmission, or, if the gap is large or the retransmit server is slow, **mark the affected books stale** and rebuild from the snapshot channel. Never publish a book you know is wrong. Downstream consumers must see a "stale/recovering" flag, and strategies should stop quoting those symbols.
- **Shard by symbol:** each book builder thread owns a set of symbols, so there's no locking. A hot symbol may need its own core.
- **Distribution:** in-machine, a shared-memory ring buffer (the single-producer, many-reader version of Chapter 3's ring buffer) is the fastest. Across machines, internal multicast scales to many consumers without the publisher doing per-consumer work.
- **Slow consumers:** a publisher must never block on its slowest reader. Options: readers detect they've been lapped (their seq is behind the ring's oldest) and resync from a snapshot; or a separate **conflating** tier for slow consumers (UIs, risk) that only sends the latest state per symbol every N ms.
- **Recording:** capture raw packets with hardware timestamps *before* any processing. Your own decoding bugs are then replayable and fixable after the fact.

### Failure modes table (say this out loud)

| Failure | Detection | Response |
|---|---|---|
| Packet loss on one line | seq gap filled by the other line | nothing; count it |
| Loss on both lines | seq gap persists past a short timeout | retransmit request; mark the books stale; rebuild from snapshot if needed |
| Feed handler crash | heartbeat missing | hot standby handler already consuming; consumers switch by seq |
| Exchange sequence reset (new session) | session id changes | new tracker, rebuild books, not a giant "gap" |
| Consumer lapped by the ring | reader seq < oldest seq | reader resyncs from snapshot; alert if it repeats |
| Bad decode (spec change) | parse errors, impossible values, crossed books | fail closed for that feed; replay from the capture after the fix |
| Clock problems | PTP offset alarms | timestamps flagged; never used for *ordering* within a feed (sequence numbers are) |

---

## 4. Design B: an order gateway with pre-trade risk

**Prompt:** "Strategies send orders to several exchanges. Design the path from a strategy's decision to the exchange, including risk checks."

### Architecture

```
strategy ─► risk gateway ─────────────► exchange session (FIX / binary, one per exchange account)
   ▲         (checks, throttles,               │
   │          kill switch, ids)                ▼
   └──────── execution reports ◄───── acks, fills, rejects, cancels
                    │
                    ├─► OMS / position service (Design D)
                    └─► audit log (every message, both directions, timestamped)

exchange drop copy ────────────────────────────► independent position check (reconciliation)
```

### Pre-trade risk checks (`PreTradeRisk`)

Regulators require them for anyone with market access (e.g. SEC Rule 15c3-5 in the US). The reference orders them deliberately:

1. **Kill switch.** Once tripped, reject everything. Only a named human resets it (`reset(operator)`), because an automatic reset would re-enable the bug that tripped it.
2. **Rate limit** (`TokenBucket`): orders per second with a burst allowance. It protects the exchange session (exchanges throttle too, and penalize you) and catches runaway loops.
3. **Per-order checks:** max quantity, max notional, and a **price band** around a reference price (fat-finger protection).
4. **Worst-case position:** current position **plus every open order on the same side filling**. Checking only the current position lets a strategy send 100 orders that are each fine alone.

Then two behaviors that separate senior answers:

- **Reject storms trip the kill switch** (`max_rejects_before_kill`). A strategy whose orders keep getting rejected is broken; stop it before it finds an order that *isn't* rejected. Rate-limit rejects count too: a strategy that keeps hitting the throttle is treated as runaway. That's a policy choice; some firms count only per-order and position rejects.
- **Killing returns the ids to cancel.** "Stop sending" and "pull everything resting" are two different actions, and you need both.
- **A cancel releases the reservation, but not the position.** A fill can cross the cancel on the wire, so `on_fill` still applies fills to a cancelled order, up to the quantity it had left when cancelled (Chapter 7 §5's late-fill rule). That's also why the reference never reuses an order id.

The checks must be **fast and on the hot path** (they're arithmetic on in-memory state), and their limits come from **configuration that is version-controlled, reviewed and audited**, because a wrong limit is as dangerous as a wrong line of code.

### Other gateway decisions

- **Order ids:** the gateway assigns unique client order ids so the strategy can't collide with another strategy. Map them back on execution reports.
- **Exchange session state:** FIX sessions have their own sequence numbers, heartbeats and resend requests. On reconnect, you resync and may receive duplicate execution reports: dedupe by exec id (Chapter 7's OMS).
- **Cancel-on-disconnect:** most exchanges can automatically cancel your resting orders if your session drops. Usually you want it on: orders you can't see are risk you can't manage.
- **Drop copy:** an independent feed of your fills straight from the exchange. Comparing it with what the OMS believes (`reconcile`) catches lost or duplicated execution reports.
- **Throttling vs queuing:** if the strategy exceeds the rate, *reject* rather than queue. A queued order is executed late, at a price the strategy no longer wants.

---

## 5. Design C: a tick data store

**Prompt:** "Researchers need to query five years of tick data across all symbols. Design storage and access."

The point-in-time and correction details are in [`week-03-ingestion-correctness.md`](../../../worldquant-prep/week-03-ingestion-correctness.md). The core shape:

```
raw capture (immutable, never edited) ─► normalize (versioned code) ─► columnar files ─► query layer
   pcap / vendor files                    trades, quotes, book events    Parquet/Arrow,     python/SQL API,
                                                                          partitioned by     as-of joins
                                                                          date / symbol
```

- **Keep raw data forever, immutable.** Normalized data is a *derived* product: when the normalizer has a bug, you fix it and re-derive. Version the normalizer and record which version produced each partition.
- **Columnar, partitioned by date then symbol**, sorted by timestamp within a partition. Most queries are "these symbols, this date range, these columns". Compression on sorted timestamps and repeated symbols is very high.
- **The query people actually run is an as-of join** (the latest quote at or before each trade), so support it natively. Column stores built for this (kdb+/q is the classic in finance; also ClickHouse, DuckDB on Parquet, Arrow-based in-house systems) are worth naming.
- **Corrections:** exchanges and vendors restate data. Either overwrite with versioning (and let backtests pin a version) or store bitemporally. Reproducible research needs "the data as it was known on date D".
- **Access pattern split:** researchers scanning years of data want throughput (wide scans, many cores); intraday tools want the last few minutes with low latency. Usually that's two systems, with today's data in memory and history on disk/object storage.

---

## 6. Design D: real-time positions and P&L

**Prompt:** "Traders and risk managers need live positions and P&L across all strategies and accounts. Design it."

- **The source of truth is fills**, not orders and not snapshots. Position = sum of fills. Everything else is derived and can be rebuilt.
- **Ingest fills from two independent sources:** the gateway's execution reports and the exchange/broker's drop copy. Dedupe by `(venue, exec_id)`; apply idempotently (Chapter 6 blotter, Chapter 7 OMS).
- **Mark-to-market** with a market data snapshot. Say which price (mid, last, bid for longs?) and how stale it may be. Show staleness on the screen.
- **Fan-out:** a UI showing 10,000 positions doesn't need every tick. Compute centrally, publish **conflated** updates (latest value per key every 250 ms).
- **Aggregation hierarchy:** strategy → desk → firm, with limits at each level. A firm-level limit breach should be able to kill every strategy, which connects back to Design B's kill switch.
- **Reconciliation** (`reconcile`): at start and end of day, compare positions with the clearing broker's. **A position missing on one side is the most important break**, because it's a position you don't know you have. The reference treats a missing key as 0 so it always shows up.
- **Consistency:** say what's authoritative (the fill ledger) and what's eventually consistent (dashboards). It's fine for a UI to be 1 s behind; it's not fine for the risk check in the gateway to be using a different position than the ledger without bounds.

---

## 7. Low-latency concepts, in any language

You may be interviewing for a Python, Java or C++ team, but low-latency questions come up in all of them. You need to explain these, not implement them. For small simulations of TLB hits, false sharing, NUMA placement cost and an observer bus, see [`systems_examples.py`](systems_examples.py) (tests in `test_systems_examples.py`).

| Concept | One-line explanation |
|---|---|
| **Cache lines and locality** | Memory moves in 64-byte lines; flat arrays beat pointer-chasing (Chapter 3). |
| **False sharing** | Two threads writing different variables on the *same* cache line make the line bounce between cores. Pad hot per-thread counters to separate lines. |
| **NUMA** | On multi-socket machines, memory attached to the other socket is slower. Keep a thread and its memory on the same node. |
| **CPU pinning / isolated cores** | Pin hot threads to cores the OS scheduler doesn't use (`isolcpus`, `taskset`), so they're never preempted or migrated. |
| **Busy polling** | Spin on a queue or socket instead of sleeping. It burns a core but avoids wake-up latency (µs). |
| **Kernel bypass** | Read packets from the NIC in user space (Solarflare/OpenOnload, ef_vi, DPDK), skipping the kernel network stack. |
| **Multicast UDP** | One packet reaches many subscribers; no retransmission, hence sequence numbers and gap recovery. |
| **Nagle's algorithm** | TCP batches small writes by default. Set `TCP_NODELAY` on order sessions. |
| **No allocation on the hot path** | Preallocate object pools and ring buffers. In C++, `malloc` is slow and unpredictable; in Java, allocation causes GC pauses. |
| **GC pauses (JVM)** | Low-latency Java either allocates nothing in steady state or uses a low-pause collector (ZGC, Shenandoah), and is tested for pause times. |
| **Warm-up** | First executions are slow (cold caches, JIT, lazy loading). Systems send dummy traffic or warm paths before the open. |
| **Branch prediction** | Predictable branches are almost free; random ones cost ~10–20 cycles. Hot loops are written to be branch-light. |
| **Lock-free SPSC queue** | A ring buffer where one thread writes the tail and one reads the head, using atomics with acquire/release ordering (Chapter 3). |
| **Timestamps** | Use NIC hardware timestamps or the CPU timestamp counter; PTP keeps machines aligned to sub-µs; never order events across machines by clock alone. |

**Where Python fits:** research, tooling, orchestration, risk and monitoring, and often the strategy *logic* on slower timescales, calling C++/Rust for the hot parts. A senior answer says so plainly rather than pretending Python is on a microsecond path.

### Measuring latency correctly (`LatencyHistogram`)

- **Report percentiles, never just the mean.** `test_mean_hides_the_tail` makes the point: 1% of requests at 5 ms barely moves the median but owns p99.5.
- **Histograms, not raw samples.** The log-linear buckets keep relative error ≤ 1/128 in fixed memory, and histograms from many hosts merge by adding counts (`merge`). This is how HdrHistogram works.
- **Coordinated omission:** a load generator that waits for each response before sending the next one stops sending exactly when the system stalls, so the stall is under-sampled. Fix it by sending on a fixed schedule and measuring from the *intended* send time.
- **Measure at the wire.** For tick-to-trade, the honest number is the time between the market data packet arriving on the NIC and your order packet leaving it, captured by a network tap, not timestamps inside your own code.

---

## 8. Exercises

1. **Primary/backup engine.** Run two `MatchingEngine`s fed from one `Sequencer`. Kill the primary after a random seq, promote the backup, continue, and assert the final state equals a single uninterrupted engine's.
2. **Sequencer timestamps.** Add a `timestamp` to `Sequenced` and order expiry (GTD orders) to the engine. Prove replay is still deterministic, and show how it breaks if the engine calls `time.time()` instead.
3. **Snapshot cadence.** Snapshot every N events. Measure recovery time vs N, and state the trade-off (snapshot cost vs replay length).
4. **Multi-symbol sharding.** Route commands by symbol to K engines. What happens to the guarantee "one total order" across symbols? When does a strategy need cross-symbol ordering?
5. **Risk under concurrency.** Two gateway threads share one `PreTradeRisk`. Show the race that lets both orders pass a worst-case position check, then fix it. Discuss whether risk should be per-thread with pre-allocated limit slices instead.
6. **Firm-level kill.** Build a hierarchy: strategy limits → desk limits → firm limit. A breach at any level kills everything under it and returns every open order id to cancel.
7. **Conflating publisher.** Given a stream of `(symbol, price)` updates and a consumer that reads every 250 ms, deliver only the latest value per symbol. Bound memory by the number of symbols, not updates.
8. **Coordinated omission demo.** Simulate a server with a 1 s stall. Measure with a closed-loop client and an open-loop client into two `LatencyHistogram`s and compare p99.

## 9. Mock interviews (pick one, 50 min each)

**A. Ticker plant.** "Design market data distribution for 200 strategies." Push-backs to expect: *What if both A and B lines drop the same packet? What does a strategy see during recovery? A UI consumer is slow; what happens to the fast ones? How do you test a feed handler before an exchange changes its protocol? How do you replay last Tuesday's 10:31 incident?*

**B. Order gateway.** "Design the order path with risk." Push-backs: *A strategy sends 10,000 orders in a second; what stops it, and in what order? Your risk process crashes; do orders still go out? (They must not.) Where does the position used by the risk check come from, and how stale can it be? The exchange disconnects with 300 resting orders; what now? How do you change a limit at 10:00 during trading, safely?*

**C. Matching engine / exchange.** "Design an exchange's matching core." Push-backs: *How do you fail over without losing or duplicating a fill? How do you make the engine deterministic? Where does time come from? How do you shard? How would a regulator reconstruct the book at 14:02:03.123456?*

**Self-grade:** numbers written down ☐ · authoritative state named for every component ☐ · sequence numbers and gap handling ☐ · failure-mode table walked ☐ · latency budget by hop ☐ · what's kept *off* the hot path ☐ · how it's tested and replayed ☐ · how it's deployed and changed safely (Chapter 9) ☐.

## 10. Go deeper

- Martin Thompson et al., the LMAX Disruptor paper and Martin Fowler's article "The LMAX Architecture".
- Martin Kleppmann, *Designing Data-Intensive Applications*: logs, replication, exactly-once vs idempotency.
- Carl Cook, "When a Microsecond Is an Eternity" (CppCon 2017).
- Gil Tene, "How NOT to Measure Latency" (coordinated omission), and the HdrHistogram project.
- Jane Street's "Signals and Threads" podcast episodes on market data, the exchange, and testing.
- An exchange's published market data spec (e.g. NASDAQ TotalView-ITCH 5.0, MoldUDP64) and its retransmission/snapshot procedures.
