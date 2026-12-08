# Programming for Quantitative Developers — The Big Picture

A beginner's map of the topics in the public outline of Tradermath's *Programming for Quantitative Developers* (33 lessons, 7 sections). This is **original explanatory material** written from general industry knowledge and the public lesson titles. It is **not** the course's premium text. Use it to get oriented fast, then go deeper with the sources in [Further reading](#further-reading).

How to use this file:

1. Read **Part 0** (domain primer) first. Everything else assumes those words.
2. Skim each section's "Big idea" lines to see the whole shape in ~20 minutes.
3. Then go lesson by lesson: understand the idea, type the mini example, try the "Practice" prompt.
4. **The main path is [`../chapters/`](../chapters/README.md)**: full chapters per section, plus Chapters 8 (system design), 9 (production and leadership), and 10 (lead/senior SWE platform & LLD), which were added for senior/lead software engineer loops and aren't in the course outline. This file is a summary and revision sheet.
5. Detailed exercises and tested solutions also live in this repo: [`../practice/README.md`](../practice/README.md), [`../practice/tradermath_free.py`](../practice/tradermath_free.py).

---

## Part 0 — Domain primer: what a quant firm is and what you'd build

### Who are these firms?

| Type | What they do | Examples of the style |
|---|---|---|
| **Market maker / prop trading** | Continuously quote buy and sell prices, earn the spread, manage inventory risk. Trade their own money. | Jane Street, Optiver, IMC, Citadel Securities, HRT, Jump |
| **Quant hedge fund** | Use statistical models to predict returns over minutes to months and run portfolios. | Two Sigma, D. E. Shaw, Renaissance, Citadel (fund side) |
| **Bank e-trading desk** | Electronic market-making and execution for clients. | Big banks' FX, rates, and equities desks |

### The roles

- **Quant researcher (QR):** finds signals. Statistics, ML, backtests.
- **Quant trader (QT):** runs strategies, makes risk decisions. Fast mental math and probability.
- **Quant developer / SWE (you):** builds everything the others rely on: market data handlers, order books, execution and order management systems, backtesters, risk systems, research libraries. It splits into **low-latency** (C++, hardware, nanoseconds) and **research/platform** (Python, data, correctness, scale). This course is the Python-leaning path.

### Market vocabulary you'll need in lesson 1

- **Order:** an instruction to buy or sell a quantity at some price. A **limit order** says "buy 100 at no more than 50.10". A **market order** says "buy 100 at whatever price it takes".
- **Bid / ask (offer):** the best price someone will buy at and the best price someone will sell at. **Spread** = ask − bid. **Mid** = (bid + ask) / 2.
- **Order book:** all resting limit orders, grouped by price level, for one instrument.
- **Tick:** the minimum price increment (e.g. $0.01). Prices are often stored as **integer ticks** so float errors can't creep in.
- **Lot / quantity / size:** how many units.
- **Fill / execution / trade:** when a buy order and a sell order match. A **partial fill** matches only part of the quantity.
- **Aggressive / passive:** the incoming order that crosses the spread is the aggressor, or "taker". The resting order it hits is passive, the "maker". Trades print at the **passive** order's price.
- **Price-time priority (FIFO):** better price first. At the same price, whoever arrived first fills first.
- **Position:** how much you currently hold. Positive means long, negative means short.
- **P&L (profit and loss):** **realized** P&L is locked in by closing trades. **Unrealized** (mark-to-market) P&L is what open positions would be worth at current prices.
- **Market data feed:** a stream of messages from the exchange (add order, cancel, trade...). They carry **sequence numbers**, so you can detect **gaps** (missed messages) and duplicates.
- **OMS (order management system):** tracks your own orders' lifecycle: new → acknowledged → partially filled → filled / cancelled / rejected.
- **Backtest:** replaying historical data to simulate how a strategy would have done. The biggest sin is **lookahead bias**, which means using information that wasn't available yet at decision time.
- **Basis points (bps):** 1 bp = 0.01% = 0.0001.
- **VWAP:** volume-weighted average price, Σ(price·qty)/Σqty.

### What the interviews test (big picture)

1. **Online assessment (OA):** timed, auto-graded algorithm problems.
2. **Live coding:** the same kind of problem, but someone watches and then adds requirements.
3. **Take-home / project:** a small system, judged on structure, tests, and readability.
4. **Onsite:** algorithms, system design (often an order book or market data system), language internals, concurrency, and sometimes probability.

The course's seven sections map onto exactly this: **process → clean code → hand-built data structures → messy data → algorithms → quant Python → order books.**

---

## Section 1 — How firms actually test developers

**Big idea:** know the funnel and what each stage rewards, so you prepare for what's actually graded rather than for a generic coding interview.

### L1. The Online Assessment Funnel
- **Idea:** The OA is a filter that cuts most applicants before a human ever looks. Formats differ: pure coding (2–4 problems, 60–120 min), mixed batteries (coding plus multiple-choice questions on language, OS, and probability, sometimes games), or take-homes.
- **What matters:** solving the problem *within the complexity bound*. A correct O(n²) solution often times out on the hidden large tests.
- **Prepare:** practice on HackerRank/CodeSignal-style platforms under a timer. Know your language's standard library cold (Python: `collections`, `heapq`, `bisect`, `itertools`).
- **Practice:** do 2 medium problems in 60 min with no IDE autocomplete.

### L2. What the Graders Actually Check
- **Idea:** Auto-graders run hidden tests. They're usually heavy on **edge cases** (empty input, one element, duplicates, ties, max size, negative numbers) and on **exact output format**.
- **Habit:** before coding, write down 5 edge cases from the statement. Read for words like "strictly", "inclusive", "if tied, return the smaller id", "return None when empty".
- **Trap:** `int("+5")` succeeds in Python, but a spec might say `+5` is invalid. Parse what the spec says, not what the language happens to accept.

### L3. The Take-Home Assignment
- **Idea:** You're graded like a colleague would be: does it run with one command, does it have tests, is it readable, does the README explain the design and trade-offs?
- **Typical tasks:** a market data parser, a small order book, a P&L/blotter calculator, a log processor.
- **Checklist:** clear module layout · `README` (how to run, assumptions, trade-offs, what you'd do with more time) · unit tests on edge cases · input validation · no premature optimization, but know where the hot path is.

### L4. Defending a Project You Built
- **Idea:** A follow-up interview digs into your take-home or a past project: *why this data structure? what breaks at 100× the load? what would you change?*
- **Prepare** a 2-minute walkthrough: the problem, the core invariant ("every live order is in both the price level and the id index"), one design you rejected and why, one bottleneck you measured.

### L5. The Extension Round
- **Idea:** "Now add X." Examples: add expiry to your cache, add order amends to your book, make it thread-safe, support multiple symbols. This tests whether your design was **extensible**, and whether you can change it **without breaking the old behavior**.
- **Habit:** ask clarifying questions first (what clock? what happens at exactly the expiry time?). Then add tests that pin the old behavior before you change anything.

---

## Section 2 — Warm-up: code that gets read

**Big idea:** in trading, code is read and audited far more often than it's written, and a bug costs real money. Clarity is a correctness feature.

### L6. Writing Code Someone Else Will Read
- Put **units** in names: `price_ticks`, `qty_lots`, `latency_us`, `cost_bps`.
- Prefer small pure functions, explicit types (type hints, dataclasses), and no hidden global state. Beware the mutable default `def f(x=[])`.
- Comments explain *why* and *invariants*, not *what*.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Fill:
    order_id: int
    price_ticks: int   # integer ticks, never float
    qty: int           # always > 0; side carries the sign
    side: str          # "B" or "S"
```

### L7. The Shape of a Good Solution
- A good interview solution has: a **narrow interface** (a few public methods), **one source of truth** per fact, **explicit invariants**, and **stated complexity**.
- Structure to follow: clarify → brute force (say it out loud) → optimize → code → test with examples and edge cases → state complexity.

---

## Section 3 — Data structures you implement, not import

**Big idea:** quant interviews ask you to *build* these, because they're the guts of trading systems (queues for messages, hash maps for order ids, heaps for best price, caches for reference data).

### L8. Arrays, Nodes and the Cost of a Pointer
- **Idea:** contiguous arrays are cache-friendly. Linked nodes cost a pointer hop and often a cache miss for every element. This is why low-latency systems love **ring buffers** (fixed array, head/tail indices wrapping modulo capacity) for passing messages.
- **Mini ring buffer:**

```python
class RingBuffer:
    def __init__(self, capacity: int):
        self.buf = [None] * capacity
        self.head = 0      # index of oldest item
        self.size = 0

    def push(self, x) -> bool:
        if self.size == len(self.buf):
            return False                       # full
        self.buf[(self.head + self.size) % len(self.buf)] = x
        self.size += 1
        return True

    def pop(self):
        if self.size == 0:
            return None                        # empty
        x, self.buf[self.head] = self.buf[self.head], None
        self.head = (self.head + 1) % len(self.buf)
        self.size -= 1
        return x
```
- **Know:** dynamic array amortized O(1) append (geometric growth; CPython grows lists by about 1.125× plus a constant, not 2×); Python lists hold *references*, not inline values.

### L9. Hash Maps From the Inside
- **Idea:** hash → bucket index. Collisions are handled by **chaining** (a list per bucket) or **open addressing** (probe to the next slot; deletions need **tombstones**). Resize when the **load factor** (n / buckets) passes a threshold, giving amortized O(1).
- **Know:** expected O(1), worst case O(n) under adversarial collisions. Python's `dict` uses open addressing and keeps insertion order.
- **Practice:** implement `put/get/delete` with linear probing and tombstones. Test delete-then-reinsert.

### L10. Heaps and Priority Queues
- **Idea:** a binary heap in an array, where the children of `i` are `2i+1` and `2i+2`. push/pop is O(log n), peek is O(1). `heapq` is a min-heap, so use negative keys (or tuples) for a max-heap.
- **Trading use:** best bid = max-heap of prices, best ask = min-heap. With cancels, use **lazy deletion**: leave stale entries in the heap and skip them when they surface at the top.

```python
import heapq
bids, live = [], {}             # max-heap via negated prices
def add(oid, price): live[oid] = price; heapq.heappush(bids, (-price, oid))
def cancel(oid): live.pop(oid, None)
def best_bid():
    while bids and bids[0][1] not in live:   # lazily drop cancelled
        heapq.heappop(bids)
    return -bids[0][0] if bids else None
```
- **Also know:** top-k with a size-k heap (O(n log k)), merging k sorted streams, task schedulers, decrease-key via an index map.

### L11. Caches: LRU, LFU, and What They Are Really Testing
- **LRU** (evict least recently used): hash map + doubly linked list, or `OrderedDict` with `move_to_end` / `popitem(last=False)`. All ops O(1).
- **LFU** (evict least frequently used, ties broken by LRU): key→(value, freq), freq→OrderedDict of keys, plus a tracked `min_freq`.
- **What they really test:** keeping two structures **consistent** under every operation (get, update, insert, evict), and handling the extension ("add TTL", "peek at the next victim").

```python
from collections import OrderedDict
class LRU:
    def __init__(self, cap): self.cap, self.d = cap, OrderedDict()
    def get(self, k):
        if k not in self.d: return -1
        self.d.move_to_end(k); return self.d[k]
    def put(self, k, v):
        if k in self.d: self.d.move_to_end(k)
        elif len(self.d) >= self.cap: self.d.popitem(last=False)
        self.d[k] = v
```

---

## Section 4 — Parsing and data hygiene

**Big idea:** real market data is messy: split across network packets, duplicated, out of order, with gaps. Much of a quant dev's job is turning garbage into a trustworthy stream.

### L12. Parsing a Message Stream
- **Idea:** network reads don't line up with message boundaries. One read can hold half a message or five messages. Binary protocols use **framing**, typically a length prefix: `[4-byte length][payload]`. Text protocols like **FIX** use `tag=value` pairs separated by SOH (`\x01`).
- **Pattern:** keep a buffer, append each chunk, and emit as many complete messages as are available. Keep the remainder for next time.

```python
import struct
class Framer:
    def __init__(self): self.buf = bytearray()
    def feed(self, chunk: bytes) -> list[bytes]:
        self.buf += chunk
        out = []
        while len(self.buf) >= 4:
            (n,) = struct.unpack(">I", self.buf[:4])   # big-endian uint32
            if len(self.buf) < 4 + n: break
            out.append(bytes(self.buf[4:4+n])); del self.buf[:4+n]
        return out
```
- **Know:** `struct` formats, endianness, a maximum message size (reject absurd lengths), what to do at EOF with a partial message.
- **Real-world specs to skim:** NASDAQ ITCH 5.0 (binary market data), FIX 4.4 (orders).

### L13. Cleaning a Feed You Did Not Write
- **Problems:** duplicate messages, sequence **gaps**, out-of-order arrival, corrupt records, stale quotes, bad ticks (a price of 0, or 100× the last price).
- **Tools:** track the expected next sequence number per session/channel. Classify each message as new, duplicate, gap, or out-of-order. Send bad records to an error channel instead of silently dropping them.
- **Domain trap:** forward-filling a missing *price* can be reasonable, if you mark it stale. Forward-filling *volume* or *trades* invents activity that never happened.

### L14. Replaying a Log in Order
- **Idea:** backtests and incident investigations replay recorded events. Several sorted sources (exchange feeds, your order acks) must be **merged deterministically**, using `heapq.merge` with a tie-break key such as `(timestamp, source_priority, seq)`.
- **Key properties:** deterministic (same input, same output, every time), **idempotent** (replaying a duplicate fill doesn't double-count it), and explicit about late events.
- **Know:** timestamps from different machines aren't perfectly comparable (clock skew). Sequence numbers are the order of truth within a stream.

---

## Section 5 — Algorithms under a complexity bound

**Big idea:** the input constraints tell you which algorithm is intended. Then a handful of patterns cover most problems.

### L15. Reading the Constraints
Rough guide for Python, assuming about 10⁷ simple operations per second (same as [Chapter 5 §1](../chapters/05-algorithms/README.md#1-reading-the-constraints-lesson-15)):

| n up to | Target complexity | Typical technique |
|---|---|---|
| 10 | O(n!) | permutations, backtracking |
| 20–25 | O(2ⁿ · n) | subsets, bitmask DP |
| 300–500 | O(n³) | interval DP, Floyd–Warshall |
| 3·10³–10⁴ | O(n²) | pairwise DP |
| 10⁵–10⁶ | O(n log n) / O(n) | sort, heap, two pointers, prefix sums, hashing |
| 10⁹+ (values) | O(log n) / O(√n) | binary search on the answer, math |

### L16. Windows, Prefixes and Monotonic Stacks
- **Sliding window / two pointers:** longest or shortest subarray meeting a condition (works when the elements are non-negative). Rolling sums and means over prices.
- **Prefix sums + hash map:** count subarrays summing to k (works with negatives): `count += seen[prefix - k]`.
- **Monotonic stack:** next greater element, stock span, largest rectangle. **Monotonic deque:** sliding-window max/min in O(n).

```python
def subarrays_sum_k(nums, k):
    seen, pre, count = {0: 1}, 0, 0
    for x in nums:
        pre += x
        count += seen.get(pre - k, 0)
        seen[pre] = seen.get(pre, 0) + 1
    return count
```

### L17. Intervals and Sweep Lines
- **Merge intervals:** sort by start, then extend or append.
- **Max overlap / meeting rooms:** turn each interval into events (+1 at start, −1 at end), sort, and sweep. Decide whether intervals are **closed or half-open**, because that settles whether an end and a start at the same time overlap.
- **Trading use:** overlapping trading sessions, max concurrent open orders, time-in-force windows.

### L18. Graphs, Trees and Search
- **BFS** for shortest path in hops; **DFS** for connectivity and cycles; **topological sort** for dependencies; **Dijkstra** for weighted shortest paths; **union-find** for grouping.
- **Classic quant one: currency arbitrage.** Rates form a graph. A loop whose product of rates is > 1 is profit. Taking edge weights of `-log(rate)` turns it into **negative-cycle detection** (Bellman–Ford).
- **Deadlock detection:** a cycle in the "wait-for" graph.

### L19. Dynamic Programming: The State You Carry
- **Recipe:** define the state (what you need to remember), the transition, the base case, and the answer. Then decide top-down (memoized) or bottom-up.
- **Classics:** knapsack, edit distance, longest increasing subsequence, coin change, and **stock buy/sell with k transactions or a cooldown** (very common at these firms).
- **Probability DP:** "probability a running sum of die rolls ever hits exactly t": `p[t] = (p[t-1]+…+p[t-6])/6`, with `p[0]=1`. It tends to 1/3.5 = 2/7.

### L20. Talking Through Complexity in a Live Round
- Say the time **and** space complexity, and what *n* means. Mention hidden costs: sorting, copying slices (`a[1:]` is O(n)), string concatenation in loops, `list.pop(0)` (O(n), so use `deque`), and that dict operations are *expected* O(1).
- Separate **amortized** cost from worst case (list append, hash map resize).

---

## Section 6 — Quant Python that survives review

**Big idea:** the Python a quant firm wants is correct with numbers and time, vectorized where it matters, and honest about what CPython actually does.

### L21. Vectorising Without Losing the Plot
- **Idea:** replace Python loops with NumPy/pandas array operations, which run in C and are often 10–100× faster. But keep the **exact semantics** of the loop: NaN handling, ties in ranking, window alignment, and the shape of the output.
- **Know:** broadcasting, boolean masks, `np.cumsum`, `np.where`, `rolling().mean()`, `groupby().transform()`, `rank(method=...)`, `shift()`. Avoid `df.apply` with Python lambdas on hot paths.

```python
import numpy as np, pandas as pd
prices = pd.Series([100, 101, 99, 102.0])
returns = prices.pct_change()                   # first value is NaN
log_ret = np.log(prices).diff()
zscore = (prices - prices.rolling(3).mean().shift(1)) / prices.rolling(3).std().shift(1)
# .shift(1): use only *past* data at each time, so no lookahead
```

### L22. Time Series Alignment and Lookahead
- **Lookahead bias** is the #1 backtest bug: using data at time t that only became known after t. Examples: using today's close to trade at today's open, joining on an event's *period* date rather than its *publication* date, and **survivorship bias** (testing only stocks that still exist today).
- **Tools:** `pd.merge_asof(direction="backward")` to attach the latest *known* quote to each trade, with a staleness `tolerance`. Use `shift()` to lag features.
- **Corporate actions:** splits and dividends make raw price history discontinuous. Adjust it.
- **ML angle:** when labels look forward in time, train/test splits must **purge** overlapping samples (see López de Prado).

```python
trades = pd.DataFrame({"t": pd.to_datetime(["2024-01-02 09:30:01", "2024-01-02 09:30:05"]), "px": [100.1, 100.3]})
quotes = pd.DataFrame({"t": pd.to_datetime(["2024-01-02 09:30:00", "2024-01-02 09:30:04"]), "mid": [100.0, 100.2]})
pd.merge_asof(trades, quotes, on="t", direction="backward",
              tolerance=pd.Timedelta("2s"))      # mid = 100.0, 100.2
```

### L23. A Trade Blotter, End to End
- **Blotter:** the log of all your trades. From it you compute positions, average cost, and realized and unrealized P&L.
- **Average-cost rules (signed qty: buy > 0, sell < 0):**
  - Adding to a position in the same direction: blend the average price.
  - Reducing it: realize `(fill_px − avg_px) × closed_qty × sign(position)`. The average price stays the same.
  - Flipping through zero: close the old position fully, then open the remainder at the fill price.
- **Others to know:** FIFO lot accounting (often used for tax), fees and commissions, multiple symbols, marking to market.

```python
class Position:
    def __init__(self): self.qty, self.avg, self.realized = 0, 0.0, 0.0
    def fill(self, q, px):
        if self.qty == 0 or (self.qty > 0) == (q > 0):          # open / add
            self.avg = (self.avg * abs(self.qty) + px * abs(q)) / (abs(self.qty) + abs(q))
            self.qty += q; return
        closed = min(abs(q), abs(self.qty))
        self.realized += (px - self.avg) * closed * (1 if self.qty > 0 else -1)
        self.qty += q
        if self.qty == 0: self.avg = 0.0
        elif (self.qty > 0) != (self.qty - q > 0): self.avg = px  # flipped side
```

### L24. Monte Carlo That Converges
*Senior/lead SWE track: skim-only.*
- **Idea:** estimate a value (an option price, a risk number) by averaging many random simulations. The error shrinks like **1/√N**: 4× the paths buys 2× the accuracy. Always report the **standard error** and a confidence interval.
- **Classic:** a European call under geometric Brownian motion, compared against the **Black–Scholes** closed form as a sanity check.
- **Variance reduction:** antithetic variates (pair Z with −Z), control variates, and **seeding** for reproducibility (`np.random.default_rng(seed)`).
- **Traps:** path-dependent options (barriers, Asians) need time steps, and a discretely monitored barrier is not the same as a continuous one. Correlated samples (like antithetic pairs) aren't independent, so compute the error over the pair averages.

```python
import numpy as np
def mc_call(S0, K, r, sigma, T, n, seed=0):
    z = np.random.default_rng(seed).standard_normal(n)
    ST = S0 * np.exp((r - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * z)
    pay = np.exp(-r * T) * np.maximum(ST - K, 0)
    return pay.mean(), pay.std(ddof=1) / np.sqrt(n)   # price, std error
```

### L25. Numbers That Do Not Lie
- **Floats are binary:** `0.1 + 0.2 != 0.3`. Never compare money with `==` on floats. Use **integer ticks/cents** or `decimal.Decimal`. Compare floats with `math.isclose`.
- **Catastrophic cancellation:** subtracting nearly equal big numbers loses precision. That's why the naive variance formula `E[x²] − E[x]²` is bad and **Welford's algorithm** is used instead.
- **Linear algebra:** solve least squares with `np.linalg.lstsq` (QR/SVD), not `inv(X.T @ X)`, which squares the condition number.
- **Also:** overflow in `exp` (compute in log space, using the log-sum-exp trick), `NaN` propagation, integer vs float division, and rounding only at the output.

```python
def welford(xs):
    n, mean, m2 = 0, 0.0, 0.0
    for x in xs:
        n += 1; d = x - mean; mean += d / n; m2 += d * (x - mean)
    return mean, m2 / (n - 1)      # sample variance
```

### L26. What CPython Does With Your Objects
- **Everything is an object** on the heap, with a reference count. Names are references, and assignment never copies. Know: `is` vs `==`, mutable vs immutable, shallow vs deep copy, and why `[[0]*3]*3` is a bug.
- **Memory:** `sys.getsizeof`, `__slots__` to shrink per-object overhead (it matters when you hold millions of orders), small-int caching (−5..256, an implementation detail, so never rely on it).
- **Iteration protocol:** `iter()` / `__next__` / `StopIteration`; generators for streaming data.
- **Garbage collection:** refcounting plus a cycle collector.
- **Interview favourites:** mutable default arguments, closures capturing loop variables late, dict ordering (insertion order since 3.7).

### L27. Threads, Processes and the GIL
- **GIL:** in standard CPython only one thread runs Python bytecode at a time. **Threads** help with I/O-bound work (network, disk). **Processes** (`multiprocessing`, `ProcessPoolExecutor`) help with CPU-bound work, at the cost of pickling and startup. An optional free-threaded (no-GIL) build exists: experimental in 3.13, officially supported since 3.14 (PEP 779), but not the default.
- **The GIL ≠ thread safety for your logic:** `if k not in d: d[k] = ...` is a check-then-act race. `counter += 1` is not atomic as an operation.
- **Primitives:** `Lock`, `RLock`, `Condition`, `Semaphore`, `Event`, `queue.Queue` (the producer/consumer workhorse). See [`sync-primitives.md`](sync-primitives.md).
- **Classic tasks:** producer/consumer with clean shutdown, thread-safe counters, deadlock avoidance (always acquire locks in a fixed global order).

### L28. asyncio and the Event Loop
- **Idea:** one thread runs many coroutines cooperatively. Each `await` is a point where another task *may* run. It's great for many network connections (feeds, exchange sessions).
- **Rules:** never block the loop (no `time.sleep` and no heavy CPU work; use `await asyncio.sleep` or `run_in_executor`). Handle cancellation with `try/finally`. Use `asyncio.Queue` for backpressure and `gather`/`TaskGroup` for concurrency.

```python
import asyncio
async def producer(q):
    for i in range(3): await q.put(i)
    await q.put(None)                      # end-of-stream sentinel
async def consumer(q):
    while (x := await q.get()) is not None: print("got", x)
async def main():
    q = asyncio.Queue(maxsize=2)           # bounded, gives backpressure
    await asyncio.gather(producer(q), consumer(q))
asyncio.run(main())
```

### L29. Streaming Statistics in Constant Time
- **Idea:** market data never stops, so stats must update in O(1) per tick: running mean/variance (Welford), **rolling window** sum/mean (add the new value, subtract the one that leaves, via a ring buffer), **EWMA** (`m = α·x + (1−α)·m`), rolling max/min (monotonic deque), rolling median (two heaps), and **reservoir sampling** for a uniform sample from an unbounded stream.

```python
from collections import deque
class RollingMean:
    def __init__(self, w): self.w, self.q, self.s = w, deque(), 0.0
    def update(self, x):
        self.q.append(x); self.s += x
        if len(self.q) > self.w: self.s -= self.q.popleft()
        return self.s / len(self.q)
```

---

## Section 7 — Order books and matching

**Big idea:** the signature quant-dev problem. If you can build a correct, efficient limit order book with cancels and amends, and explain it, you've covered the most commonly asked domain question.

> **Deep dive:** [chapters/07-order-books/README.md](../chapters/07-order-books/README.md)

### L30. What an Order Book Really Is
- Two sides: **bids** (buy orders, best = highest price) and **asks** (sell orders, best = lowest). Each **price level** holds a FIFO queue of orders.
- **Views of a book:** L1 = best bid/ask only; L2 = aggregated quantity per price level; L3 = every individual order.
- **Data structure choice:**
  - price → level: a sorted map (`sortedcontainers.SortedDict`), heaps with lazy deletion, or, when prices sit in a narrow tick range, an **array indexed by tick**
  - each level: a FIFO (`deque` or `OrderedDict` keyed by order id)
  - **order id → (side, price)** index, so cancels are O(1)
- **Core invariant:** every live order is in exactly one level and in the id index. No empty levels are left behind.

### L31. Price-Time Priority in Code
- An incoming order **matches** against the opposite side while it crosses (buy price ≥ best ask, or sell price ≤ best bid). It trades at the **resting** order's price, oldest first at each level, producing fills. Any remainder **rests** (for a limit order) or is cancelled (for a market order or IOC).

```python
from collections import OrderedDict
class Book:
    def __init__(self):
        self.asks = {}   # price -> OrderedDict[order_id, qty]   (bids symmetric)
    def buy(self, qty, limit):
        fills = []
        while qty and self.asks:
            best = min(self.asks)                # O(L); use a sorted map in real code
            if best > limit: break
            level = self.asks[best]
            oid, rest = next(iter(level.items()))
            take = min(qty, rest)
            fills.append((oid, best, take)); qty -= take
            if take == rest: del level[oid]
            else: level[oid] = rest - take
            if not level: del self.asks[best]
        return fills, qty                         # remainder could rest as a bid
```

### L32. Cancels, Amends and the State Machine
- **Cancel:** look up the id → find its level → remove it → delete the level if it's empty → remove it from the index.
- **Amend rules (typical exchange convention):** *reducing* quantity at the same price **keeps** time priority. *Increasing* quantity or *changing price* **loses** priority, meaning cancel-and-reinsert at the back.
- **Order states:** `NEW → (ACKED) → PARTIALLY_FILLED → FILLED`, or `→ CANCELLED / REJECTED`. Terminal states are final. Cancelling a filled or unknown order is an error or a no-op, as the spec defines.
- **Test sequence:** add → partial fill → amend down → amend up → cancel, then assert the invariants after every step.

### L33. Designing the Objects: an OMS and an Auction
- **OMS:** owns *your* orders' lifecycle and talks to the exchange. Concerns: unique client order ids, state transitions, reject overfills, late fills arriving after a cancel request, idempotent handling of duplicate execution reports, and pre-trade **risk checks** (max order size, position limits, fat-finger price bands). Keep it separate from the **position/P&L ledger**.
- **Auction (opening/closing cross):** collect orders without matching, then find the single **clearing price** that maximizes executed volume (tie-breaks: minimize imbalance, then closest to a reference price). Allocate at that price by price-time (or pro-rata, a different policy).
- **Design interview skills:** clear classes (`Order`, `Fill`, `OrderBook`, `MatchingEngine`, `OMS`, `RiskCheck`), events in and events out, determinism, and testability.

```python
def clearing_price(bids, asks):
    """bids/asks: list of (price, qty). Return (price, volume) maximizing volume.
    Simplified: on a volume tie it keeps the lowest price. The tie-breaks above
    (imbalance, then reference price) are in chapters/07-order-books/orderbook.py."""
    best = (None, 0)
    for p in sorted({p for p, _ in bids + asks}):
        demand = sum(q for bp, q in bids if bp >= p)
        supply = sum(q for ap, q in asks if ap <= p)
        if min(demand, supply) > best[1]: best = (p, min(demand, supply))
    return best
```

---

## Glossary (quick lookup)

| Term | Meaning |
|---|---|
| Aggressor / taker | The incoming order that crosses the spread and trades immediately |
| Maker / passive | A resting order that provides liquidity |
| IOC / FOK | Immediate-or-cancel (fill what you can now, cancel the rest) / Fill-or-kill (all or nothing) |
| GTC / Day | Time in force: good-till-cancelled / expires at end of day |
| Tick size | Minimum price increment |
| Notional | price × quantity (money value) |
| Inventory | A market maker's current position, a source of risk |
| Adverse selection | Being filled mostly when the price is about to move against you |
| Slippage | Difference between the expected price and the actual fill price |
| Mark-to-market | Valuing open positions at current prices |
| Sharpe ratio | Mean excess return / std of returns (often annualized ×√252 for daily) |
| Drawdown | Peak-to-trough fall in equity |
| Latency | Time from event to reaction; tick-to-trade |
| Co-location | Servers physically in the exchange's data center |
| ITCH / OUCH / FIX | Market data protocol / order entry protocol (NASDAQ) / industry-standard order protocol |
| Sequence gap | Missing message numbers in a feed, so you need a recovery/snapshot |
| Survivorship bias | Backtesting only on assets that survived to today |
| Lookahead bias | Using information not yet available at decision time |

---

## Suggested 4-week plan

| Week | Focus | Do |
|---|---|---|
| 1 | Sections 1–3 | Implement ring buffer, hash map, heap, LRU/LFU from scratch with tests. 2 LeetCode mediums/day. |
| 2 | Sections 4–5 | Framer + feed cleaner + k-way merge. Pattern drills: windows, prefix sums, intervals, graphs, DP. |
| 3 | Section 6 | NumPy/pandas fluency, merge_asof, blotter, Monte Carlo vs Black–Scholes, Welford, threads/asyncio. |
| 4 | Section 7 + mocks | Full order book with cancel/amend + OMS. Timed mock OAs; explain designs aloud. |

**Senior/lead software engineer variant** (one timed coding problem a day throughout):

| Week | Focus | Do |
|---|---|---|
| 1 | Chapters 7, 3 | Order book built blind + extensions; LRU/LFU/heap from scratch. Start the story bank (Chapter 9 §5). |
| 2 | Chapters 4, 8 | Feed framing/gaps/replay; system design mocks A and B out loud, with the failure-mode tables. |
| 3 | Chapters 8, 9 | Design mock C; Knight postmortem; code-review drills; finish 5–6 story evidence sheets. |
| 4 | Chapters 2, 5, 6 + mocks | Algorithm patterns; Chapter 6 §2–3, §5–9; full mock loops (coding + design + behavioral) with a friend. |

---

## Further reading

**Market structure (read first as a newcomer)**
- Larry Harris, *Trading and Exchanges: Market Microstructure for Practitioners*: the standard reference on orders, books, and who trades.
- Michael Lewis, *Flash Boys*: a popular, opinionated, but readable intro to electronic trading.
- Bouchaud, Bonart, Donier, Gould, *Trades, Quotes and Prices*: order books, more quantitative.
- NASDAQ TotalView-ITCH 5.0 spec, and the FIX protocol (fixtrading.org): real message formats.

**Interview algorithms**
- NeetCode 150 / LeetCode "Top Interview" lists; *Elements of Programming Interviews in Python*.
- Tradermath's own free problems: summarized in [`../practice/README.md`](../practice/README.md), solved in [`../practice/tradermath_free.py`](../practice/tradermath_free.py).

**Python depth**
- Luciano Ramalho, *Fluent Python* (2nd ed.): data model, iterators, concurrency.
- Gorelick & Ozsvald, *High Performance Python*: profiling, NumPy, multiprocessing.
- Python docs: `asyncio`, `threading`, `collections`, `heapq`, `decimal`; "Floating Point Arithmetic: Issues and Limitations".
- Wes McKinney, *Python for Data Analysis*: pandas time series.

**Quant numerics and research**
- Paul Glasserman, *Monte Carlo Methods in Financial Engineering*.
- John Hull, *Options, Futures, and Other Derivatives*: Black–Scholes basics.
- Marcos López de Prado, *Advances in Financial Machine Learning*: lookahead, purging, backtest overfitting.
- David Goldberg, "What Every Computer Scientist Should Know About Floating-Point Arithmetic".

**System design and production (senior/lead track)**
- Martin Kleppmann, *Designing Data-Intensive Applications*: logs, replication, idempotency.
- Martin Fowler, "The LMAX Architecture", and the LMAX Disruptor paper.
- Gil Tene, "How NOT to Measure Latency" (coordinated omission).
- SEC order on Knight Capital (2013, Rule 15c3-5): the standard trading-incident case study.
- Google, *Site Reliability Engineering*: the chapters on incident management and postmortems.

**Industry blogs/talks**
- Jane Street tech blog and "Signals and Threads" podcast; Optiver/IMC/HRT engineering blogs.
- CppCon trading-systems talks (e.g. Carl Cook, "When a Microsecond Is an Eternity"), useful context even for Python devs.
