# Week 5: algorithmic fluency and systems primitives

[Guide index](guide.md) · [Previous: distributed systems](week-04-distributed-global.md) · [Next: leadership](week-06-leadership.md)

**Preparation checkpoint:** the local [algorithm/statistical guide](quant-research-coding.md) maps [fourteen self-contained exercises](coding-exercises.md) and adds rank, EWMA, correlation, and IC reasoning. Do about two deep exercises per week alongside the timed [first-round coding track](first-round-coding.md). The tests below certify their labeled reference examples, not implementations of the additional exercises.

## In 60 seconds

- **Routine:** clarify (4 min), state the invariant and an example (4), implement (15), test (7), then explain complexity and extensions (5).
- **Running median:** `lower` max-heap and `upper` min-heap; every lower ≤ every upper; `len(lower)` is equal to `len(upper)` or one more. Add `O(log N)`, median `O(1)`.
- **Out-of-order events:** reorder with a min-heap, advance `watermark = max_seen - allowed_disorder`, and only then evict from a deque. A watermark is a heuristic; the late-event policy must be explicit.
- **Kahn's algorithm:** a node is ready at indegree 0; emitting fewer nodes than exist means a cycle. The critical path is a lower bound on makespan, not a schedule.
- **Intervals:** use half-open `[start, end)`; sort, then merge when `start <= last_end`.
- **Token bucket:** refill `min(C, tokens + elapsed × R)` using a monotonic clock. It permits bursts up to C, and independent per-worker buckets multiply the global rate.
- **LRU + TTL:** recency decides eviction, age decides eligibility. Sweep expired entries before evicting a live LRU entry, and state the resulting `O(K)` write cost.
- **Limit order book:** price-time priority (best price, then earliest order); trades execute at the resting order's price; a heap of price levels, a FIFO queue per level, and a dict for O(1) cancel.

**Do not confuse**

| Pair | Difference |
|---|---|
| Append-only median vs sliding-window median | Insert-only heaps vs deletion via lazy-deletion maps with logical sizes, or an ordered multiset |
| Watermark vs completeness guarantee | Declared event-time progress vs proof that no earlier event can arrive (it is not) |
| Topological order vs schedule | Dependency-respecting sequence vs resource-constrained makespan |
| Token bucket vs sliding-window limiter | Bursts up to capacity C vs at most K requests in any window |
| `time.time()` vs `time.monotonic()` | Wall clock that can jump vs a clock that never goes backwards; use it for elapsed time |
| Maker price vs taker limit | The resting order's price, at which the trade executes, vs the incoming order's worst acceptable price |

**Priority:** Must: Sections 1, 2, 4, 6, 7, 9 · Should: 3, 5, 8 · Later: the sliding median and distributed limiter follow-ups

> **Say this in the interview:** "Before coding I state the contract and the invariant (two heaps whose sizes differ by at most one), and then I test every prefix against a sorted-list oracle."

## 1. The 35-minute coding routine

| Minutes | Action |
|---|---|
| 0–4 | Clarify inputs, contract, scale, mutation, ordering, and failure behavior |
| 4–8 | State invariant, choose data structure, work a small example |
| 8–23 | Implement a minimal correct solution with named helpers and types |
| 23–30 | Test boundaries and counterexamples; correct mistakes |
| 30–35 | Explain time/space complexity and production extensions |

Do not begin with "I will use a heap" before clarifying append-only versus sliding-window, integer versus floating values, and whether late events require corrections.

The reference solutions below are executable teaching implementations, not production services. Their inline assertions are smoke tests; the documentation harness adds randomized, edge-case, and concurrency checks for each one, and Section 10 lists the tests to write for your own versions.

## 2. Running median: two heaps

### Invariant

- `lower` is a max heap, represented by negated integers.
- `upper` is a min heap.
- Every lower value is at most every upper value.
- `len(lower)` equals `len(upper)` or exceeds it by one.

The median is the maximum lower value for odd count; for even count it is the mean of the two boundary values.

### Runnable reference solution

It accepts integer observations and returns an exact `Fraction`, avoiding floating-point rounding on very large integers.

```python
# runnable
import heapq
from fractions import Fraction

class RunningMedian:
    def __init__(self) -> None:
        self.lower: list[int] = []
        self.upper: list[int] = []

    def add(self, value: int) -> None:
        if not self.lower or value <= -self.lower[0]:
            heapq.heappush(self.lower, -value)
        else:
            heapq.heappush(self.upper, value)
        if len(self.lower) > len(self.upper) + 1:
            heapq.heappush(self.upper, -heapq.heappop(self.lower))
        elif len(self.upper) > len(self.lower):
            heapq.heappush(self.lower, -heapq.heappop(self.upper))

    def median(self) -> Fraction:
        if not self.lower:
            raise ValueError("empty stream")
        if len(self.lower) > len(self.upper):
            return Fraction(-self.lower[0])
        return Fraction(-self.lower[0] + self.upper[0], 2)

median = RunningMedian()
for value, expected in [(5, 5), (1, 3), (9, 5), (5, 5)]:
    median.add(value)
    assert median.median() == expected
```

**Complexity:** add `O(log N)`, median `O(1)` boundary lookup, storage `O(N)` for N observations; arithmetic cost additionally depends on integer bit length.

### Follow-up: sliding median

An append-only median is not a fixed-window median. Eviction requires deleting old observations. Common solutions use lazy deletion maps plus **logical heap sizes**, or an ordered multiset/tree.

Lazy deletion can leave buried stale entries, allowing physical storage to grow beyond the window size. If you claim `O(K)` space for a K-sized window, provide rebuilding/compaction or another bounded representation. Duplicates and moving values between heaps are frequent sources of incorrect counts.

**Tests:** empty query, negatives, duplicates, increasing/decreasing input, huge integers, odd/even transitions. Compare each prefix against a sorted-list oracle.

## 3. Time-window VWAP and out-of-order events

For a chosen interval, `VWAP = sum(price × quantity) / sum(quantity)`. Empty windows have no VWAP. Define whether cancels/corrections remove or replace prior trades and whether prices use fixed-scale units or decimals.

The reference below uses `(start, end]`: a window labelled by its end time includes a trade exactly at the end and excludes one exactly at the start. That differs from the half-open `[start, end)` convention used for sessions in Section 5; either is fine if you say which one you chose and test the boundary.

### Ordering and watermarks

A deque supports efficient eviction **after events are in event-time order**. It does not repair arbitrary arrival order.

A bounded-disorder design can use:

1. A min-heap reorder buffer keyed by event time plus stable tie-breaker.
2. A watermark representing declared event-time progress.
3. An ordered deque of finalized trades inside `(watermark - width, watermark]`.
4. Incremental notional/quantity totals.
5. A defined late-event policy: reject/quarantine, revise prior results, or maintain allowed-lateness state.

For practice, use `watermark = max_seen_event_time - allowed_disorder`. This is a heuristic bound, not proof that no earlier event will arrive. Flink defines watermarks as progress signals and supports lateness policies; multi-input operators commonly advance at the minimum input watermark. Idle inputs and malicious/faulty future timestamps require special handling. [Source: Flink event time](https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/).

### Runnable: reorder policy and exact window oracle

This reference handles one stream with integer timestamps and positive quantities. It produces events in order and returns too-late events separately. It buffers all returned results for test readability, so it is not a bounded-memory production consumer. EOF flushing is valid only because the input is finite and complete.

```python
# runnable
import heapq
from fractions import Fraction

Trade = tuple[int, int, int]  # timestamp, price_units, quantity

def reorder(
    arrivals: list[Trade], allowed_disorder: int
) -> tuple[list[Trade], list[Trade]]:
    if allowed_disorder < 0:
        raise ValueError("negative disorder")
    pending: list[tuple[int, int, Trade]] = []
    ordered: list[Trade] = []
    late: list[Trade] = []
    watermark = float("-inf")
    max_seen = float("-inf")
    for sequence, trade in enumerate(arrivals):
        timestamp, _, quantity = trade
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        if timestamp <= watermark:
            late.append(trade)
            continue
        heapq.heappush(pending, (timestamp, sequence, trade))
        max_seen = max(max_seen, timestamp)
        watermark = max_seen - allowed_disorder
        while pending and pending[0][0] <= watermark:
            ordered.append(heapq.heappop(pending)[2])
    while pending:  # Explicit finite-input end, not a live-stream timer.
        ordered.append(heapq.heappop(pending)[2])
    return ordered, late

def vwap(trades: list[Trade], start: int, end: int) -> Fraction | None:
    if start >= end:
        raise ValueError("invalid interval")
    selected = [trade for trade in trades if start < trade[0] <= end]
    if any(quantity <= 0 for _, _, quantity in selected):
        raise ValueError("quantity must be positive")
    quantity = sum(q for _, _, q in selected)
    return None if quantity == 0 else Fraction(
        sum(price * q for _, price, q in selected), quantity
    )

ordered, late = reorder([(10, 100, 2), (12, 110, 1), (11, 90, 1), (8, 1, 1)], 2)
assert [t for t, _, _ in ordered] == [10, 11, 12]
assert late == [(8, 1, 1)]
assert vwap(ordered, 9, 12) == 100
assert vwap(ordered, 12, 13) is None
```

**Complexity:** reorder `O(N log N)` worst case and `O(N)` total storage in this finite oracle; a live implementation uses `O(B)` reorder state for B buffered records plus active-window state. A timestamp-disorder bound alone does not bound B without a throughput/cardinality cap. The window oracle is `O(N)` per query; a live ordered deque can update totals with amortized `O(1)` insertion/eviction after reordering.

### EWMA

For ordered observations and fixed smoothing, `m_t = alpha*x_t + (1-alpha)*m_(t-1)`. Specify initialization and `0 < alpha <= 1`.

For irregular event times, a time-decay form can use `alpha(dt) = 1 - exp(-dt/tau)`, with positive `tau`. Define same-timestamp behavior. Reordering matters: applying updates in arrival order produces a different sequence. A value correction to a known observation i is cheap for a fixed-alpha mean: the mean is linear in its inputs, so add `alpha*(1-alpha)**(t-i)*(x_new - x_old)`. A late *insertion* shifts every later weight, and time-decay alpha or a variance term changes them too, so those need replay from a checkpoint or a specifically defined approximate policy.

**Tests:** exact window boundaries, equal timestamps, idle partitions, extreme future timestamps, zero quantity, trade cancels, late events, and watermark advancement without new events.

## 4. DAG execution: topological order and critical path

### Kahn's algorithm

Maintain indegrees and a ready queue. Remove ready nodes, decrement successor indegrees, and enqueue newly ready successors. If fewer than all nodes are removed, a cycle exists.

A topological order is not a full scheduler: dependencies complete before tasks become runnable, and resource constraints govern dispatch.

### Runnable: deterministic topological order and ideal finish times

`dependencies[node]` contains prerequisite node names. Unknown prerequisites and duplicate edges are rejected. Critical-path times assume unlimited workers, known nonnegative durations, and no transfer/setup cost.

```python
# runnable
import heapq
import math
from collections.abc import Mapping, Sequence

def topological_order(dependencies: Mapping[str, Sequence[str]]) -> list[str]:
    children: dict[str, list[str]] = {node: [] for node in dependencies}
    indegree: dict[str, int] = {}
    for node, parents in dependencies.items():
        if len(set(parents)) != len(parents):
            raise ValueError("duplicate dependency")
        indegree[node] = len(parents)
        for parent in parents:
            if parent not in dependencies:
                raise ValueError(f"unknown prerequisite: {parent}")
            children[parent].append(node)
    ready = [node for node, degree in indegree.items() if degree == 0]
    heapq.heapify(ready)
    result: list[str] = []
    while ready:
        node = heapq.heappop(ready)
        result.append(node)
        for child in children[node]:
            indegree[child] -= 1
            if indegree[child] == 0:
                heapq.heappush(ready, child)
    if len(result) != len(dependencies):
        raise ValueError("cycle detected")
    return result

def finish_times(
    dependencies: Mapping[str, Sequence[str]], durations: Mapping[str, float]
) -> dict[str, float]:
    if set(durations) != set(dependencies):
        raise ValueError("duration keys must match nodes")
    if any(not math.isfinite(d) or d < 0 for d in durations.values()):
        raise ValueError("invalid duration")
    finish: dict[str, float] = {}
    for node in topological_order(dependencies):
        start = max((finish[p] for p in dependencies[node]), default=0.0)
        finish[node] = start + durations[node]
    return finish

dag = {"raw": [], "clean": ["raw"], "reference": [], "feature": ["clean", "reference"]}
order = topological_order(dag)
assert order.index("raw") < order.index("clean") < order.index("feature")
assert finish_times(dag, {"raw": 2, "clean": 3, "reference": 4, "feature": 5})["feature"] == 10
assert topological_order({}) == []
```

**Complexity:** a deque-based Kahn implementation is `O(V + E)`. This lexical heap variant is `O(E + V log V)` plus edge-validation overhead; it trades a small extra cost for deterministic ready-node selection. Storage is `O(V + E)`.

For a fixed worker count, the critical path is a lower bound, not an attainable guarantee. List scheduling, resource needs, locality, and task-duration estimates affect makespan. General resource-constrained DAG scheduling is harder than topological sorting.

**Production follow-up:** durable task states, atomic ready claims, duplicate attempts, retries, cancellation, descendant failure policy, and idempotent outputs. Test self-cycles, disconnected cycles, empty graphs, missing nodes, and diamonds.

## 5. Intervals: clarify the endpoint convention

Choose half-open intervals `[start, end)` for sessions/validity ranges unless the prompt specifies otherwise. Touching intervals can be merged when representing their union, but you may need to preserve their separate labels or market semantics.

### Runnable reference solution

This function merges touching intervals, rejects reversed intervals, drops empty intervals, and does not mutate the input.

```python
# runnable
from collections.abc import Iterable

Interval = tuple[int, int]

def merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    rows = list(intervals)
    if any(start > end for start, end in rows):
        raise ValueError("reversed interval")
    rows = sorted((start, end) for start, end in rows if start < end)
    merged: list[Interval] = []
    for start, end in rows:
        if not merged or start > merged[-1][1]:
            merged.append((start, end))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
    return merged

assert merge_intervals([(5, 8), (1, 3), (3, 6), (9, 9)]) == [(1, 8)]
assert merge_intervals([]) == []
assert merge_intervals([(1, 2), (4, 5)]) == [(1, 2), (4, 5)]
```

**Complexity:** `O(N log N)` sort and `O(N)` scan/storage. Already-sorted input can be merged incrementally in `O(N)` time.

For exchange sessions, normalize timestamps while retaining exchange calendar/timezone context. A local daylight-saving transition is not fixed-duration UTC arithmetic. Do not merge records with incompatible labels, entitlements, or corporate-action semantics solely because their times overlap.

**Follow-ups:** intersect two sorted interval lists in `O(N + M)`, subtract halt intervals from trading sessions, and detect overlaps with an endpoint sweep.

## 6. Token bucket: monotonic time and short critical sections

A bucket has capacity C and refill rate R tokens/second. At time `now`, refill to `min(C, tokens + (now-last)*R)`, then consume if enough tokens exist.

A token bucket permits bursts up to C; it is not a strict "at most K in every sliding second" limiter. Clarify whether limits are global, per-vendor, per-user, or shared across processes.

### Runnable: thread-safe core with async adapter

The adapter sleeps outside the lock and retries on wake-up. It is not FIFO-fair and does not coordinate limits across multiple processes. The injected clock enables deterministic tests; a real clock must be monotonic.

```python
# runnable
import asyncio
import math
import threading
import time
from collections.abc import Callable

class TokenBucket:
    def __init__(
        self, capacity: float, rate: float, clock: Callable[[], float] = time.monotonic
    ) -> None:
        if not all(math.isfinite(x) and x > 0 for x in (capacity, rate)):
            raise ValueError("capacity and rate must be finite and positive")
        self.capacity = capacity
        self.rate = rate
        self.clock = clock
        self.tokens = capacity
        self.last = clock()
        self.lock = threading.Lock()

    def try_acquire(self, amount: float = 1.0) -> tuple[bool, float]:
        if not math.isfinite(amount) or not 0 < amount <= self.capacity:
            raise ValueError("invalid token amount")
        with self.lock:
            now = self.clock()
            elapsed = max(0.0, now - self.last)
            self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
            self.last = max(self.last, now)
            if self.tokens >= amount:
                self.tokens -= amount
                return True, 0.0
            return False, (amount - self.tokens) / self.rate

    async def acquire(self, amount: float = 1.0) -> None:
        while True:
            acquired, delay = self.try_acquire(amount)
            if acquired:
                return
            await asyncio.sleep(delay)

now = [0.0]
bucket = TokenBucket(2, 1, lambda: now[0])
assert bucket.try_acquire() == (True, 0.0)
assert bucket.try_acquire() == (True, 0.0)
assert bucket.try_acquire() == (False, 1.0)
now[0] = 0.5
assert bucket.try_acquire() == (False, 0.5)
now[0] = 1.0
assert bucket.try_acquire() == (True, 0.0)

async def test_adapter() -> None:
    async with asyncio.timeout(1):
        await TokenBucket(1, 1).acquire()

asyncio.run(test_adapter())
```

**Complexity:** core operation `O(1)` time/state excluding lock contention. Async waiting can retry many times under contention; there is no bounded fairness/latency claim.

For a distributed limiter, use a shared authoritative token state/atomic operation or an explicitly approximate lease allocation. Independent per-worker buckets multiply the effective global rate. Retry-after instructions, backoff, vendor concurrency limits, and request-cost weights may be separate policies.

## 7. LRU with per-entry TTL

LRU answers "what was least recently used?" TTL answers "is this still eligible?" They are separate conditions. Use a monotonic clock for in-process expiry; wall-clock jumps should not extend or prematurely terminate relative TTLs.

### Runnable: simple correct locking before optimization

This implementation sweeps expired entries on every put so an expired MRU entry cannot force eviction of a live LRU entry. That makes writes `O(K)`, not `O(1)`, for capacity K. Production implementations can use an expiry heap/timing wheel with versioned stale-entry handling.

```python
# runnable
import math
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Generic, Hashable, TypeVar

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")

class TTLCache(Generic[K, V]):
    def __init__(
        self, capacity: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.clock = clock
        self.rows: OrderedDict[K, tuple[V, float]] = OrderedDict()
        self.lock = threading.Lock()

    def get(self, key: K) -> V:
        with self.lock:
            value, expires = self.rows[key]
            if self.clock() >= expires:
                del self.rows[key]
                raise KeyError(key)
            self.rows.move_to_end(key)
            return value

    def put(self, key: K, value: V, ttl: float) -> None:
        if not math.isfinite(ttl) or ttl <= 0:
            raise ValueError("ttl must be finite and positive")
        with self.lock:
            now = self.clock()
            expired = [k for k, (_, expires) in self.rows.items() if expires <= now]
            for stale in expired:
                del self.rows[stale]
            self.rows[key] = (value, now + ttl)
            self.rows.move_to_end(key)
            while len(self.rows) > self.capacity:
                self.rows.popitem(last=False)

now = [0.0]
cache: TTLCache[str, int] = TTLCache(2, lambda: now[0])
cache.put("a", 1, 10)
cache.put("b", 2, 1)
now[0] = 2
cache.put("c", 3, 10)
assert cache.get("a") == 1  # Expired b was removed before live a was evicted.
assert cache.get("c") == 3
now[0] = 12
try:
    cache.get("c")
except KeyError:
    pass
else:
    raise AssertionError("exact TTL boundary must expire")
```

**Complexity:** average `get O(1)`, `put O(K)`, storage `O(K)`. Assumes ordinary hash-table behavior; adversarial collisions can degrade lookup. Expired entries not accessed can remain until a put, but capacity remains bounded. Cached mutable values require their own ownership contract.

**Follow-ups:** byte-size capacity rather than entry count, single-flight loaders, eviction callbacks outside locks, cache metrics, and authorization/version-aware keys. Do not hold this lock while executing a user loader or remote request.

## 8. Producer-consumer shutdown

A graceful shutdown protocol must specify:

1. Stop or fence new producers.
2. Decide whether queued work drains or is discarded/replayed.
3. Signal each consumer or use a queue shutdown API appropriate to the runtime.
4. Acknowledge an item only after the chosen completion boundary.
5. Await workers with a deadline and clean up resources.
6. Preserve retryable work if forced termination happens.

`asyncio.Queue.task_done()` is local queue bookkeeping, not durable vendor acknowledgement. A sentinel is not automatically a correct cross-process identity token: pickling does not preserve identity of a plain `object()` instance. Use a tagged payload/enum or a value with an unambiguous domain.

Python 3.13 added queue shutdown APIs; check the exact `queue.Queue` versus `asyncio.Queue` contract and immediate-shutdown semantics before using them. On the 3.12 baseline, use explicit task/sentinel protocols. [Sources: thread queues](https://docs.python.org/3/library/queue.html), [async queues](https://docs.python.org/3/library/asyncio-queue.html).

## 9. Limit order book: price-time priority

A limit order book holds resting buy orders (bids) and sell orders (asks). An incoming order that crosses the best opposite price trades immediately; whatever is left rests on the book. Candidates report this as a live-coding prompt, so practise it until the contract and code take under 35 minutes.

### Contract

- An order has an ID, a side (`"B"` or `"S"`), an integer price in ticks, and a positive integer quantity. Reject a duplicate *live* ID.
- **Price-time priority:** the best price trades first (highest bid, lowest ask); within one price, the earliest resting order trades first.
- **The trade price is the resting (maker) order's price,** not the incoming order's limit.
- A partial fill reduces the resting quantity and keeps its queue position; a fully filled order leaves the book.
- `cancel` removes a live order and reports whether it existed. A cancelled ID may be reused, but the new order joins the back of the queue.

### Choosing the structures

| Need | Structure | Cost |
|---|---|---|
| Best price per side | Heap of prices, discarding empty levels lazily | O(log L) to add a new level; amortized O(1) best-price lookup |
| First-in, first-out within a price | One `deque` per price level | O(1) append and front removal |
| Cancel by ID | Dict from ID to resting state; stale queue entries skipped later | O(1) now, plus deferred cleanup |
| Depth at a price | Running volume per level | O(1) |

Each queue entry carries a sequence number, so a reused ID is never mistaken for the cancelled order that used it before.

### Runnable reference solution

```python
# runnable
import heapq
from collections import deque
from dataclasses import dataclass

Fill = tuple[str, str, int, int]  # taker_id, maker_id, price, quantity


@dataclass
class Resting:
    side: str
    price: int
    remaining: int
    sequence: int


class OrderBook:
    def __init__(self) -> None:
        self.orders: dict[str, Resting] = {}
        self.queues: dict[str, dict[int, deque[tuple[int, str]]]] = {"B": {}, "S": {}}
        self.volume: dict[str, dict[int, int]] = {"B": {}, "S": {}}
        self.heaps: dict[str, list[int]] = {"B": [], "S": []}  # Bid prices are negated.
        self.in_heap: dict[str, set[int]] = {"B": set(), "S": set()}
        self.sequence = 0

    def best(self, side: str) -> int | None:
        heap = self.heaps[side]
        while heap:
            price = -heap[0] if side == "B" else heap[0]
            if price in self.volume[side]:
                return price
            heapq.heappop(heap)  # Empty level: discard lazily.
            self.in_heap[side].discard(price)
        return None

    def add(self, order_id: str, side: str, price: int, quantity: int) -> list[Fill]:
        if side not in ("B", "S"):
            raise ValueError("side must be 'B' or 'S'")
        if type(price) is not int or type(quantity) is not int or quantity <= 0:
            raise ValueError("price must be an int and quantity a positive int")
        if order_id in self.orders:
            raise ValueError("duplicate live order id")
        other = "S" if side == "B" else "B"
        fills: list[Fill] = []
        while quantity:
            best = self.best(other)
            if best is None or (best > price if side == "B" else best < price):
                break
            queue = self.queues[other][best]
            sequence, maker_id = queue[0]
            maker = self.orders.get(maker_id)
            if maker is None or maker.sequence != sequence:
                queue.popleft()  # Cancelled earlier; skipped when it reaches the front.
                continue
            traded = min(quantity, maker.remaining)
            fills.append((order_id, maker_id, best, traded))
            quantity -= traded
            maker.remaining -= traded
            if maker.remaining == 0:
                queue.popleft()
                del self.orders[maker_id]
            self._reduce(other, best, traded)
        if quantity:
            self._rest(order_id, side, price, quantity)
        return fills

    def cancel(self, order_id: str) -> bool:
        order = self.orders.pop(order_id, None)
        if order is None:
            return False
        self._reduce(order.side, order.price, order.remaining)
        return True

    def _rest(self, order_id: str, side: str, price: int, quantity: int) -> None:
        self.sequence += 1
        self.orders[order_id] = Resting(side, price, quantity, self.sequence)
        if price not in self.volume[side]:
            self.queues[side][price] = deque()
            self.volume[side][price] = 0
            if price not in self.in_heap[side]:
                heapq.heappush(self.heaps[side], -price if side == "B" else price)
                self.in_heap[side].add(price)
        self.queues[side][price].append((self.sequence, order_id))
        self.volume[side][price] += quantity

    def _reduce(self, side: str, price: int, quantity: int) -> None:
        self.volume[side][price] -= quantity
        if self.volume[side][price] == 0:
            del self.volume[side][price]
            del self.queues[side][price]


book = OrderBook()
assert book.add("s1", "S", 101, 5) == []
assert book.add("s2", "S", 101, 3) == []
assert book.add("s3", "S", 102, 4) == []
assert book.add("b1", "B", 100, 2) == []
assert (book.best("B"), book.best("S")) == (100, 101)
# A crossing buy fills at resting prices: best price first, then time priority.
assert book.add("b2", "B", 102, 10) == [
    ("b2", "s1", 101, 5), ("b2", "s2", 101, 3), ("b2", "s3", 102, 2)
]
assert book.volume["S"] == {102: 2}
assert book.cancel("s3") and not book.cancel("s3")
assert book.best("S") is None and book.best("B") == 100
# A cancelled-then-reused id must not inherit its old queue position.
book.add("y", "S", 105, 1)
book.add("x", "S", 105, 1)
book.cancel("x")
book.add("x", "S", 105, 1)
assert book.add("t", "B", 105, 3) == [("t", "y", 105, 1), ("t", "x", 105, 1)]
assert book.best("B") == 105 and book.volume["B"][105] == 1
```

**Complexity:** an add costs O(F + S) for F fills and S stale cancelled entries skipped, plus O(log L) for each of L price levels it creates and for each level it empties (the lazy `heappop` in `best()`); each heap push is popped at most once, so the pops amortize against level creation, and each stale entry is skipped only once. A cancel is O(1) plus that deferred cleanup. Stale entries stay in a level's queue until they reach the front or the level empties, so heavy cancel churn at a busy price retains memory. Production books typically use an intrusive doubly linked list per level for O(1) removal.

**Follow-ups:** market and immediate-or-cancel orders; amends (reducing quantity usually keeps priority, while a price change or quantity increase usually loses it, so state your rule); self-trade prevention; top-N depth snapshots; a trade/event stream for downstream consumers; and deterministic replay from an event log.

**Tests:** compare every add and cancel with a brute-force book that scans all resting orders; the documentation harness does this over random sequences. Include crossing at an equal price, sweeping several levels, partial fills, cancelling filled or unknown IDs, and ID reuse.

## 10. Practice plan and tests

Do about two deep exercises this week alongside the [first-round pattern reps](first-round-coding.md); the mocks below replace reps rather than adding to them. Use the simulation hour for the first two [code-review drills](code-review-drills.md), and the [Python craft drills](python-craft-drills.md) for smaller building blocks such as retries and atomic writes.

| Mock | Prompt | Main invariant |
|---|---|---|
| A | Running median, then fixed-window follow-up | Heap ordering and logical sizes |
| B | DAG order plus duration lower bound | Only zero-indegree nodes are ready |
| C | Token bucket or TTL/LRU | Atomic state transition and monotonic time |
| D | Limit order book with cancel | Price-time priority; trades at the resting price |
| E, optional | Event-time VWAP | Reorder before deque eviction; explicit late policy |

Test beyond the examples:

- Compare random median prefixes with `sorted()` and `Fraction`.
- Check topological position for every edge; include cycles/missing nodes.
- Verify interval union against a small discrete-point oracle.
- Use a fake clock for refill and exact TTL boundaries; never rely on sleeps for most unit tests.
- Use barriers/multiple threads to test atomic bucket/cache operations.
- Test async cancellation while waiting for tokens and failure during queue processing.
- Compare accepted reordered events/window totals with an independent batch oracle.

Static annotations are not runtime input validation. Decide what the API rejects, what the caller guarantees, and how errors are represented. A full typed interface should also be checked with a selected static checker; executing assertions alone does not establish checker acceptance.

## 11. Interview questions and answer cues

Answer aloud first, then open the cue.

1. **Why two heaps rather than sorting every time?**
   <details><summary>Answer cue</summary>

   Maintain order boundaries with logarithmic updates, while sorted-prefix recomputation is more expensive.

   </details>

2. **Can a deque process out-of-order ticks directly?**
   <details><summary>Answer cue</summary>

   Not if eviction assumes sorted timestamps; add reordering or a different state structure.

   </details>

3. **Does topological sort minimize completion time?**
   <details><summary>Answer cue</summary>

   No; it gives dependency order, while resource-constrained scheduling is a separate problem.

   </details>

4. **Can TTL/LRU have constant-time writes?**
   <details><summary>Answer cue</summary>

   Not with the full expiry sweep shown; explain a heap/timing-wheel alternative and stale-entry bounds.

   </details>

5. **Why not use `time.time()` in the limiter?**
   <details><summary>Answer cue</summary>

   Relative refill should not depend on wall-clock adjustments.

   </details>

6. **Is a thread lock safe inside an async program?**
   <details><summary>Answer cue</summary>

   Only very short non-awaiting critical sections avoid substantial event-loop blocking; never hold it across an await or blocking I/O.

   </details>

7. **An incoming buy at 102 meets asks at 101 and 102. At what prices does it trade, and in what order?**
   <details><summary>Answer cue</summary>

   It fills the 101 level first, oldest order first, then the 102 level; each fill executes at the resting order's price, so the buyer gets 101 where available. Any unfilled remainder rests as a bid at 102.

   </details>

## 12. Exit checklist

- [ ] State the contract and invariant before implementing.
- [ ] Give complexity for the code actually written, including expiry/deletion policies.
- [ ] Test duplicates, boundaries, empty input, and invalid input.
- [ ] Distinguish finite oracles from bounded live-stream implementations.
- [ ] Finish timed problems while explaining trade-offs aloud.
- [ ] Build the order book from a blank editor in under 35 minutes, including cancel and a reused-ID test.
