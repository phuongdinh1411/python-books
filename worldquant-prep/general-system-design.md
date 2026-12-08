# General System Design — Building Blocks and Five Worked Prompts

[Guide index](README.md) · [Data-platform prompts](interview-practice.md#system-design-practice) · [Low-level design](low-level-design-drills.md) · [Rapid-fire distributed systems](rapid-fire-fundamentals.md#6-databases-and-distributed-systems)

The weekly chapters go deep on data-platform design: point-in-time stores, lakehouse layout, research compute. A general senior or lead software-engineering loop can just as easily ask you to design a scheduler, a rate limiter, or a fan-out service. This chapter covers the shared building blocks, gives numbers to estimate with, and works through five prompts that suit a trading-technology company without assuming anything about WorldQuant's internal systems.

## In 60 seconds

- **Run the same 45-minute shape every time:** requirements and numbers (5 min), API and data model (5), high-level design (10), one or two deep dives (15–20), failures and trade-offs (5).
- **Estimate before drawing:** 1 day ≈ 10⁵ seconds, so 1M requests/day ≈ 12/s average; plan for a 3–10× peak. A memory reference is ~100 ns, a datacenter round trip ~0.5 ms, and a cross-continent round trip ~100 ms.
- **Every component answers four questions:** what is its source of truth, how does it scale out, what happens when it fails, and what does a client see during that failure?
- **Partition for scale, replicate for availability:** shard by a key that spreads load and keeps related data together; replicate each shard, and say whether reads may be stale.
- **Delivery is at-least-once; make effects idempotent.** Retries, redelivery, and failover all create duplicates; a deduplication key or conditional write makes them harmless.
- **Make decisions out loud:** "I'll choose X because of requirement R; if R changes to R′, I would switch to Y." State the assumption, choose, and move on.

**Do not confuse**

| Pair | Difference |
|---|---|
| Latency vs throughput | Time for one request vs requests completed per second; queueing links them |
| Vertical vs horizontal scaling | A bigger machine (simple, has a ceiling) vs more machines (needs partitioning and coordination) |
| Replication vs partitioning | Copies of the same data for availability and read scale vs splitting data across nodes for write scale and capacity |
| Queue vs log/stream | Messages removed once acknowledged, competing consumers vs retained ordered records that many consumer groups replay independently |
| Strong vs eventual consistency | Every read sees the latest committed write vs replicas converge if writes stop; reads may be stale |
| Rate limiting vs load shedding | Enforcing a client's contract vs dropping work to protect the server when it is overloaded |
| Fail open vs fail closed | Allow requests when a dependency (such as the limiter) is down vs reject them; decide per risk |

**Priority:** Must — Sections 1, 2, 3, 6 · Should — Section 4, worked prompts A, B, C · Later — prompts D and E

> **Say this in the interview:** "Let me pin down the numbers and the one guarantee that matters most here, then I'll sketch the simplest design that meets them and spend most of our time on where it breaks."

## 1. The 45-minute framework

| Minutes | Step | What to produce |
|---|---|---|
| 0–5 | Requirements | Functional scope (3–5 features), explicit non-goals, the key guarantee (ordering, no loss, freshness), scale numbers |
| 5–10 | Interface and data | API calls or events, main entities and their keys, access patterns |
| 10–20 | High-level design | Boxes for clients, entry point, services, stores, queues; one request traced end to end |
| 20–38 | Deep dives | The one or two hardest parts: partitioning, consistency, hot keys, the critical algorithm |
| 38–45 | Failures and trade-offs | Node, zone, and dependency failures; overload; what you would change at 10× scale |

Habits that score well with senior interviewers:

- **Ask about the guarantee that matters,** not twenty questions. For a scheduler it is "can a job run twice?"; for market data it is "is per-instrument order required?"
- **Write numbers on the board** and use them to reject options ("20 GB/s of fan-out will not fit through one broker").
- **Start simple and evolve:** a single PostgreSQL instance with a queue table is a legitimate first answer; show the signal that forces you past it.
- **Let the interviewer steer the deep dive.** Offer two candidates ("ordering under failover, or hot-symbol fan-out?") and follow their choice.
- **Close with trade-offs:** what you optimized for, what you gave up, and what you would measure first in production.

## 2. Numbers to estimate with

Orders of magnitude only; measure the real hardware.

| Operation | Rough latency |
|---|---|
| L1 cache reference | 1 ns |
| Main-memory reference | 100 ns |
| Uncontended mutex lock/unlock | 20 ns |
| Read 1 MB sequentially from memory | 10–50 µs |
| Random 4 KiB read from NVMe SSD | 20–100 µs |
| Round trip within a datacenter | 0.1–0.5 ms |
| Read 1 MB sequentially from SSD | 0.2–1 ms |
| Disk seek (spinning disk) | 5–10 ms |
| Round trip London ↔ New York | ~70 ms |
| Round trip Europe ↔ Asia | 150–250 ms |

| Quantity | Rule of thumb |
|---|---|
| Seconds in a day | 86,400 ≈ 10⁵ |
| 1M events/day | ≈ 12/s average |
| 1 Gbit/s network link | ≈ 125 MB/s |
| One PostgreSQL primary | Thousands to tens of thousands of simple writes/s, depending on hardware and row size |
| One Kafka partition | Tens of MB/s; scale by partition count |
| One in-memory cache node | ~100,000 simple operations/s |
| Availability 99.9% / 99.99% | ~8.8 hours / ~53 minutes of downtime a year |

**Little's law:** concurrency = throughput × latency. At 2,000 requests/s and 50 ms each, about 100 requests are in flight, which sizes thread pools, connection pools, and queues.

**Worked example:** 50,000 instruments, an average of 10 quote updates/s each during the session, 100 bytes each: 500,000 messages/s, 50 MB/s. Fanning that out by unicast to 200 subscribers is 10 GB/s, so the design needs either multicast, tiered fan-out, or subscribers that take only the instruments they need.

## 3. Building blocks

### Load balancing

- **L4** (TCP/UDP) balancers route connections cheaply; **L7** (HTTP) balancers route individual requests by path or header and can retry and rate-limit.
- Algorithms: round robin, least connections or least outstanding requests (better with uneven request cost), and consistent hashing (to keep a key on the same backend for cache locality).
- Health checks remove dead backends; a "deep" health check that calls the database can remove *every* backend when the database blips, so keep liveness and readiness separate.

### Caching

- Place caches deliberately: client, CDN, service-local memory, and a shared cache (Redis/Memcached).
- **Cache-aside** is the default: read the cache, load on a miss, invalidate on write. Stale reads between the write and the invalidation are possible; bound them with a TTL.
- Protect the origin: single-flight loading on a miss, TTL jitter so keys do not expire together, and negative caching for keys that do not exist. The [code-review cache drill](code-review-drills.md#3-shared-reference-data-cache) implements single-flight.
- Hot keys: replicate them across cache nodes or keep a small local cache in front of the shared one.

### Replication

- **Single leader:** writes go to one node; followers replicate asynchronously (fast, can lose acknowledged writes on failover) or synchronously (safe, slower, needs a quorum to stay available).
- **Read your own writes:** route a user's reads to the leader for a short time after a write, or track replication position.
- **Multi-leader and leaderless** designs accept writes in several places and must resolve conflicts; avoid them unless writes must be local in several regions.
- **Failover needs fencing:** the old leader must be prevented from accepting writes, typically with an epoch or fencing token checked by storage ([Week 4](week-04-distributed-global.md#split-brain-prevention)).

### Partitioning (sharding)

- **By key range:** efficient range scans, but sequential keys such as timestamps create a hot partition.
- **By hash:** even spread, but range queries touch every shard.
- **Compound keys:** hash the entity (`instrument_id`), then order by time within it, which keeps one instrument's history together and spreads instruments.
- Hot keys still exist (a popular symbol at the open); split them with a key suffix and merge on read, or give them dedicated capacity.
- Cross-shard transactions are expensive; design so most operations touch one shard.

### Consistent hashing

With `hash(key) % N`, adding one node remaps almost every key. A hash ring with many virtual nodes per server moves only about 1/N of the keys, and only onto the new node.

```python
# runnable
import bisect
import hashlib
from collections import Counter


def _point(text: str) -> int:
    # A stable hash: Python's hash() is randomized per process for strings.
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


class HashRing:
    def __init__(self, nodes=(), vnodes: int = 100) -> None:
        if vnodes < 1:
            raise ValueError("vnodes must be positive")
        self.vnodes = vnodes
        self._points: list[int] = []
        self._owners: dict[int, str] = {}
        for node in nodes:
            self.add(node)

    def nodes(self) -> set[str]:
        return set(self._owners.values())

    def add(self, node: str) -> None:
        if node in self.nodes():
            raise ValueError(f"duplicate node: {node}")
        for i in range(self.vnodes):
            point = _point(f"{node}#{i}")
            if point in self._owners:  # A 64-bit collision; skip that virtual node.
                continue
            bisect.insort(self._points, point)
            self._owners[point] = node

    def remove(self, node: str) -> None:
        mine = {point for point, owner in self._owners.items() if owner == node}
        if not mine:
            raise KeyError(node)
        self._points = [point for point in self._points if point not in mine]
        for point in mine:
            del self._owners[point]

    def lookup(self, key: str) -> str:
        if not self._points:
            raise LookupError("empty ring")
        i = bisect.bisect_right(self._points, _point(key)) % len(self._points)
        return self._owners[self._points[i]]


keys = [f"instrument-{i}" for i in range(20_000)]
ring = HashRing([f"node-{i}" for i in range(10)])
before = {key: ring.lookup(key) for key in keys}
load = Counter(before.values())
assert len(load) == 10 and max(load.values()) < 1.25 * len(keys) / 10  # Virtual nodes even the load.

ring.add("node-10")
after = {key: ring.lookup(key) for key in keys}
moved = [key for key in keys if before[key] != after[key]]
assert all(after[key] == "node-10" for key in moved)  # Keys move only to the new node.
assert 0.05 < len(moved) / len(keys) < 0.15  # About 1/11 of the keys.

modulo_moved = sum(_point(key) % 10 != _point(key) % 11 for key in keys) / len(keys)
assert modulo_moved > 0.8  # hash % N remaps almost everything.

ring.remove("node-10")
assert {key: ring.lookup(key) for key in keys} == before
try:
    HashRing().lookup("x")
except LookupError:
    pass
else:
    raise AssertionError("lookup on an empty ring must fail")
```

**Complexity:** lookup O(log V) for V = nodes × vnodes points; add O(vnodes × V) with `insort` on a list, which is fine for membership changes that happen rarely. Replication places each key on the next R distinct nodes clockwise.

### Queues and streams

- A **work queue** (SQS, RabbitMQ, a PostgreSQL table with `SKIP LOCKED`) hands each message to one consumer, with visibility timeouts and a dead-letter queue.
- A **log** (Kafka, Kinesis) keeps ordered records per partition; consumers track offsets, can replay, and many independent groups can read the same data.
- Queues absorb bursts and decouple failure, but an unbounded queue only postpones overload. Bound it, monitor its age (not only its length), and shed or slow producers.

### Coordination

- Leader election and distributed locks need a consensus-backed store (etcd, ZooKeeper, a database row with a lease). A lock lease can expire while its holder is paused, so pass a **fencing token** that storage checks on every write.
- Do not build consensus yourself; know what Raft guarantees (one leader per term, majority commit, 2f + 1 nodes tolerate f failures) and use an implementation.

### Rate limiting and overload

- Token bucket (bursts up to capacity) and sliding-window counters (strict count per window) are the common algorithms; the [Week 5 token bucket](week-05-coding.md#6-token-bucket-monotonic-time-and-short-critical-sections) is tested.
- Protect servers separately from clients: bounded concurrency, deadlines propagated across calls, load shedding at the entry point, and circuit breakers on dependencies.
- Retries multiply load: cap attempts, use exponential backoff with jitter, and keep a retry budget (for example at most 10% extra requests).

### Observability

- RED for request services (rate, errors, duration) and USE for resources (utilization, saturation, errors).
- Alert on symptoms users feel, such as SLO burn rate, not on every cause.
- Structured logs with a trace ID; distributed tracing for cross-service latency; bounded label cardinality on metrics.

## 4. Worked prompts

Each prompt lists the questions worth asking, the numbers to compute, a reference design, and the deep dives an interviewer is likely to push. The numbers are practice assumptions; state yours.

### A. Real-time market-data distribution

**Prompt:** ingest quote and trade feeds from several exchanges and distribute normalized updates to hundreds of internal consumers: dashboards, risk monitors, and research recorders.

**Ask:** latency target (sub-millisecond, or tens of milliseconds?); must each consumer see every update, or can slow consumers receive only the latest state ("conflation")? Is per-instrument ordering required? Do late joiners need a snapshot?

**Numbers:** 500,000 messages/s peak, 100 bytes each = 50 MB/s in. 300 consumers, each subscribing to about 10% of instruments → ~1.5 GB/s total out, which means the distribution tier needs a dozen or more nodes at ~125 MB/s per 1 Gbit/s link (fewer on 10 Gbit/s).

**Design:**

```text
exchange feeds (UDP multicast, per-feed sequence numbers)
  -> feed handlers (one per feed and line, A/B redundant lines merged)
  -> normalizer: internal instrument IDs, integer prices, per-instrument sequence
  -> log partitioned by instrument (Kafka or similar) for durability and replay
  -> distribution nodes: subscription routing, conflation for slow clients
  -> consumers (snapshot on subscribe, then deltas)
```

**Deep dives:**

- **Gap detection:** feed handlers track exchange sequence numbers; on a gap, request retransmission or recover from a snapshot channel, and mark the instrument stale until recovered rather than silently publishing a hole.
- **Ordering:** partition by instrument so each instrument's updates stay ordered; global order across instruments is not needed and would not scale.
- **Late joiners:** a snapshot service keeps the latest state per instrument with its sequence number; the client applies deltas with a higher sequence.
- **Slow consumers:** bounded per-client buffers. Conflating clients keep only the latest value per instrument; lossless clients (recorders) read from the log at their own pace. Never let one slow client back-pressure the feed handler.
- **Failure:** redundant feed handlers on A/B lines; a distribution node failure makes clients reconnect elsewhere and resubscribe with their last sequence.

**Trade-off to state:** the durable log adds a few milliseconds; consumers that need lower latency subscribe directly to the normalizer's fast path and accept that replay comes from the log.

### B. Distributed job scheduler

**Prompt:** run millions of scheduled and on-demand jobs (data loads, reports, model refreshes) across a worker fleet, with retries and dependencies.

**Ask:** can a job run twice (almost always "it must be safe if it does")? Scheduling precision (seconds or minutes)? Job duration distribution? Priorities and per-team quotas? DAG dependencies?

**Numbers:** 5M job runs/day ≈ 58/s average, 10× at the top of the hour ≈ 600 dispatches/s, well within one PostgreSQL primary with indexed claims. Durations of seconds to hours make leases essential.

**Design:**

```text
API (create / cancel / status)  ->  job store (PostgreSQL): definitions, runs, attempts
timer service (leader-elected): due definitions -> new run rows in state QUEUED
workers: claim  UPDATE runs SET state='RUNNING', lease_until=now()+30s, attempt=attempt+1
                WHERE id = (SELECT id FROM runs WHERE state='QUEUED' AND run_at <= now()
                            ORDER BY priority, run_at LIMIT 1 FOR UPDATE SKIP LOCKED)
                RETURNING id, attempt
         heartbeat extends the lease; completion is a conditional update on (id, attempt)
reaper: expired leases -> QUEUED again (or FAILED after max attempts)
```

**Deep dives:**

- **Exactly-once is not available, so make effects idempotent:** the attempt number is a fencing token. A worker that lost its lease cannot complete the run because `WHERE id = ? AND attempt = ?` no longer matches; side effects use the run ID as an idempotency key.
- **Timer correctness:** only the elected leader creates runs, and the run row has a unique key `(definition_id, scheduled_time)`, so a failover that double-fires inserts nothing new.
- **Fairness:** per-team concurrency limits checked at claim time; priorities with aging so low priority does not starve.
- **Dependencies:** a run becomes QUEUED only when all upstream runs succeed (Kahn's algorithm from [Week 5](week-05-coding.md#4-dag-execution-topological-order-and-critical-path)).
- **Scale out:** past one database, shard runs by `hash(definition_id)`; each shard has its own claim queue.

**Trade-off to state:** a database-backed queue is simpler to reason about and to query than a message broker; switch when dispatch rate or table churn (vacuum pressure) shows up in measurements.

### C. Rate-limiting service for an API platform

**Prompt:** enforce per-client request limits (for example 100 requests/s, bursts to 200) across a fleet of 50 API servers.

**Ask:** how strict must the limit be: is 5% overshoot acceptable? Per client, per endpoint, or both? What happens if the limiter itself is down?

**Numbers:** 200,000 requests/s across the fleet; a central check adds one round trip (~0.5 ms) per request and 200,000 operations/s to the counter store, which a small sharded Redis cluster can serve.

**Design options:**

| Option | Accuracy | Latency/cost | Failure behaviour |
|---|---|---|---|
| Local bucket per server with limit/N | Poor when traffic is uneven across servers | Zero network calls | Independent |
| Central token bucket in Redis (atomic script per check) | Exact | One round trip per request | Limiter outage affects every request |
| Local buckets refilled by leases from a central allocator | Close; overshoot bounded by lease size | One call per lease, not per request | Degrades to local limits |

**Deep dives:** atomicity (the refill-and-take must be one atomic operation, such as a Lua script, not read-then-write); clock source (use the store's time or elapsed time, not each server's wall clock); hot clients (shard by client ID; a single very hot client stays on one shard, so use leases); response contract (429 with `Retry-After`); failure policy (fail open for internal read APIs, fail closed for expensive or abuse-prone operations).

**Trade-off to state:** exactness costs a round trip per request; leases trade a bounded overshoot for no per-request network call.

### D. Metrics and log pipeline

**Prompt:** collect metrics and logs from 5,000 hosts, keep them queryable for dashboards and incident investigation, and alert on them.

**Ask:** retention (high resolution for days, downsampled for a year?); query latency for dashboards; log volume; can data be sampled or dropped under overload?

**Numbers:** 5,000 hosts × 2,000 series × one point per 10 s = 1M points/s. Logs at 1 KB × 200 lines/s per host = 1 GB/s, which goes to object storage with an index, not a database.

**Design:** host agents batch and compress → a durable buffer (Kafka) → stream processors that aggregate and downsample → a time-series store (recent, high resolution) plus object storage (logs and old data) → query service and alert evaluator.

**Deep dives:** cardinality control (reject or aggregate labels such as user ID or request ID; cardinality, not point count, usually breaks time-series stores); backpressure and loss policy (agents buffer to local disk, drop debug logs before errors, and report what they dropped); downsampling keeps min/max/sum/count so averages stay correct; multi-tenant quotas so one service's log storm does not blind everyone during an incident.

### E. Alerting and notification service

**Prompt:** evaluate alert rules against incoming events and notify people by chat, e-mail, and paging, without spamming them.

**Ask:** latency from event to page; deduplication and grouping rules; escalation if nobody acknowledges; per-user preferences and quiet hours.

**Design:** rule evaluator (stateless, partitioned by rule) → alert state store (firing/resolved, with a fingerprint per alert) → notification queue → per-channel senders with retries → acknowledgement and escalation timers.

**Deep dives:** deduplication by alert fingerprint (rule + labels) so repeated evaluation does not re-page; grouping (one page for 200 hosts with the same failure); at-least-once delivery with an idempotency key per (alert, recipient, channel) for providers that support it; escalation timers in the durable job scheduler from prompt B; the alerting path must not depend on the systems it monitors, so run it separately.

## 5. Common ways to lose the round

- Drawing boxes before agreeing the requirements and numbers.
- Naming technologies instead of explaining their guarantees ("we'll use Kafka" without partition key, ordering, and retention).
- Claiming exactly-once delivery, or ignoring what happens when a node dies mid-operation.
- A single database, lock service, or leader with no failure story.
- Spending the whole interview on one component, with no time for failures and trade-offs.
- Endless hedging. "It depends" must be followed by "…and for these requirements I choose X."

## 6. Interview questions and answer cues

Answer aloud first, then open the cue.

1. **Why not `hash(key) % N` for sharding?**
   <details><summary>Answer cue</summary>

   Changing N remaps almost every key, causing a cache-miss storm or a massive data migration. Consistent hashing with virtual nodes moves about 1/N of the keys; range sharding with split/merge is the other common answer.

   </details>

2. **How do you handle a hot key?**
   <details><summary>Answer cue</summary>

   Measure it first; then replicate it in caches, add a local cache tier, split it with a key suffix and merge reads, or give it dedicated capacity. Rate-limit the client if the heat is abuse.

   </details>

3. **The leader database fails. What does a client see?**
   <details><summary>Answer cue</summary>

   Errors or timeouts for seconds to a minute while a follower is promoted; with asynchronous replication, recently acknowledged writes can be lost (state the RPO). Clients retry idempotent writes, and the old leader must be fenced so it cannot accept writes afterwards.

   </details>

4. **A downstream dependency gets slow. How do you stop it from taking your service down?**
   <details><summary>Answer cue</summary>

   Deadlines on every call, bounded concurrency to that dependency (bulkheads), a circuit breaker, a fallback or degraded response, and capped retries with jitter. Shed load at your entry point before queues fill.

   </details>

5. **How would you migrate a live service to a new database without downtime?**
   <details><summary>Answer cue</summary>

   Dual-write (or change-data capture) to the new store, backfill history, verify by reconciliation and shadow reads, switch reads gradually behind a flag, then stop writing to the old store. Keep rollback possible until the old store is retired.

   </details>

6. **What would you change at 10× the load?**
   <details><summary>Answer cue</summary>

   Name the first bottleneck from your numbers (usually the single write path, fan-out bandwidth, or a hot partition) and the specific change: shard it, add a cache tier, move from per-request to batched work. Do not redesign everything.

   </details>

## Sources

- Kleppmann, *Designing Data-Intensive Applications* (replication, partitioning, consistency, batch and stream processing).
- [Raft consensus](https://raft.github.io/) and the [Google SRE book](https://sre.google/sre-book/table-of-contents/) (overload handling, cascading failures, monitoring).
- Karger et al., "Consistent Hashing and Random Trees" (1997), the original consistent-hashing paper.
- AWS Architecture Blog: [exponential backoff and jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/).
- Latency figures are order-of-magnitude values adapted from widely circulated "numbers every programmer should know" tables; measure your own hardware.
