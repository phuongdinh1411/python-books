# Chapter 6 — Quant Python That Survives Review

Original teaching material for the topics in Section 6 of the course outline (lessons 21–29). It isn't the course's text.

Reference code is in [`ch06_quant.py`](ch06_quant.py) and tests in [`test_ch06.py`](test_ch06.py).

```bash
uv run pytest chapters/06-quant-python -v
```

This is the longest section because it covers two areas: **numerical/research Python** (lessons 21–25, 29) and **CPython runtime knowledge** (lessons 26–28).

> **Senior/lead track priorities:** study §2 (lookahead), §3 (blotter), §5 (numerics: money and floats), and §6–9 (CPython, threads, asyncio, streaming stats) properly. Skim §1 (vectorizing). **§4 (Monte Carlo) is skim-only**: know the 1/√n law and seeding, and skip the variance-reduction details unless the team does pricing.

---

## 1. Vectorising without losing the plot (lesson 21)

### Why it's faster

A Python loop pays interpreter overhead and creates an object for every element. NumPy runs one C loop over contiguous raw values. 10–100× speedups are typical.

### The rule: same contract, faster code

A vectorized rewrite is only correct if it matches the loop's **exact semantics**: NaN handling, ties, window alignment, output shape, and edge cases. The reference pairs a slow, obviously correct loop (`cross_sectional_rank_loop`) with a fast version (`cross_sectional_rank`), and the tests assert they're equal on random data with NaNs and ties. **Always keep the slow version as an oracle.**

Rank contract: `(# strictly smaller valid values) / (n_valid − 1)`. Ties share the low rank, so `[1, 1, 2] → [0, 0, 1]`. That's *not* pandas' default average rank (`[0.25, 0.25, 1]` after scaling). Using a library with different tie rules is a silent behavior change.

### Toolkit

| Need | NumPy / pandas |
|---|---|
| Elementwise conditional | `np.where(cond, a, b)` |
| Masks | `x[x > 0]`, `np.isnan`, `~` |
| Cumulative | `cumsum`, `cumprod`, `np.maximum.accumulate` (running max → drawdown) |
| Broadcasting | `(x - x.mean(axis=1, keepdims=True))` |
| Rolling | `s.rolling(w).mean()`, `.std(ddof=1)`, `.ewm(halflife=h).mean()` |
| Group ops | `df.groupby("sym")["px"].transform("mean")` |
| Lag / lead | `shift(1)` (past), `shift(-1)` (future: be careful) |
| Sorted search | `np.searchsorted` |

Anti-patterns: `df.iterrows()`, `df.apply(lambda row: ...)` on large frames, growing arrays in a loop (`np.append`), and chained assignment (`df[df.a > 0]["b"] = 1` doesn't do what you think).

### Drawdown in one line

```python
equity = pnl.cumsum()
drawdown = equity - np.maximum.accumulate(equity)   # <= 0; min() is the max drawdown
```

---

## 2. Time series alignment and lookahead (lesson 22)

**Lookahead bias** means using, at decision time t, information that only became available after t. It's the single most common reason a backtest looks brilliant and then loses money in production.

### Demonstration (`backtest_sign_strategy`)

The strategy holds +1 after an up move and −1 after a down move. Without `shift(1)`, the position at t is based on the return *ending at t*, which is the same return it earns. The P&L then becomes Σ|returns|, which is impossible in reality. `test_lookahead_inflates_backtest` shows it beating the honest version by more than 10×. **One missing `shift` makes a random walk look like a money machine.**

### Where lookahead hides

| Source | Example | Fix |
|---|---|---|
| Unlagged features | rolling stat includes today's value | `shift(1)` before rolling (`causal_zscore`) |
| Execution timing | signal from the close, filled at the same close | trade at the next open, or add latency |
| Joins | attach the *next* quote to a trade | `merge_asof(direction="backward")` (`attach_quotes`) |
| Stale joins | a 2-hour-old quote treated as current | `tolerance=` on `merge_asof` |
| Publication lag | quarterly earnings dated to the quarter end, published 6 weeks later | index by *publication* time |
| Survivorship | today's index members tested over 20 years | point-in-time universe membership |
| Corporate actions | split looks like a −50% crash | adjust history (`adjust_for_splits`) |
| Normalization | z-scoring with full-sample mean/std | expanding or rolling stats only |
| ML labels *(quant-only; skim)* | forward-return labels overlap the test period | purge + embargo samples near the split |

A test pattern worth stealing (`test_zscore_is_causal`): **change the future data and assert the past outputs don't change.** Any feature pipeline can be checked this way.

### Write down the timeline

For each signal, write: *observed at* → *decision at* → *order sent at* → *filled at* → *valued at*. Most lookahead bugs become obvious once the timeline is written out.

---

## 3. A trade blotter, end to end (lesson 23)

A **blotter** is the record of fills. From it you compute positions and P&L. `Blotter` implements **average-cost** accounting with signed quantities (buy > 0, sell < 0).

| Situation | Rule |
|---|---|
| Opening or adding (same sign) | new avg = (old avg·|old qty| + px·|q|) / (|old| + |q|) |
| Reducing | realize (px − avg)·closed·sign(old position); avg unchanged |
| Closing exactly | realize; avg resets to 0 |
| Flipping through zero | realize on the closed part; the remainder opens at **px** |

`unrealized = (mark − avg) · qty` (works for shorts too, since qty < 0), and `total = realized − fees + unrealized`.

**The conservation check** (`test_pnl_conservation`): for any fill sequence, realized + unrealized must equal the **cash-flow view**, i.e. −Σ(qty·price) + position·mark. It's an independent formula that catches nearly every average-cost bug. Use it in interviews when you need to self-check.

Things to mention:

- **Duplicates:** dedupe by `exec_id` (fills get resent). An exact resend is ignored, but the same id with *different* content raises, because that's corruption, not a resend (the same rule as Chapter 4's `replay_positions`).
- **Ordering:** process fills in *execution order per symbol*. Reordering changes realized P&L.
- **FIFO lots** (tax/regulatory) give different realized P&L than average cost but the same total. Implement it with a deque of lots (an exercise).
- **Rounding:** store exact values and round only for display.
- **Multi-currency:** convert at the fill-time FX rate for realized P&L, and at the current rate for marks.

---

## 4. Monte Carlo that converges (lesson 24)

> *Senior/lead track: skim-only. It's quant material; know the first paragraph and the reproducibility notes.*

Monte Carlo estimates an expectation by averaging simulated outcomes. The **standard error is σ/√n**, so 4× the paths buys 2× the precision (`test_error_shrinks_like_sqrt_n`). Always report the estimate with its SE, or a 95% interval of ±1.96·SE.

### European call under GBM (`mc_call`)

S_T = S·exp((r − σ²/2)T + σ√T·Z), payoff e^(−rT)·max(S_T − K, 0). Validate against Black–Scholes (`bs_call`): the estimate should sit within a few SEs of the exact price (`test_estimators_cover_black_scholes`).

### Variance reduction

| Method | Idea | Trap |
|---|---|---|
| **Antithetic** | pair each Z with −Z; average within pairs | the two halves are correlated, so compute the SE over the **n/2 pair averages**, not over n samples |
| **Control variate** | subtract β·(C − E[C]) for a correlated C with a known mean; here C = e^(−rT)S_T, E[C] = S | estimating β on the same sample adds a tiny bias; fine for large n |
| Importance sampling | sample more where the payoff is non-zero (deep OTM) | must reweight by the likelihood ratio |
| Quasi-random (Sobol) | low-discrepancy points, error closer to 1/n | the plain SE formula no longer applies |

### Reproducibility and correctness

- `np.random.default_rng(seed)`, passed in, not global state. Use independent streams per worker (`SeedSequence.spawn`).
- **Path-dependent payoffs** (barriers, Asians) need time steps. A barrier checked only at discrete steps underestimates crossings compared with a continuous barrier, and adding more steps converges slowly. A Brownian-bridge correction fixes it.
- Bootstrapping returns assumes independence. For autocorrelated series, use block bootstrap.

---

## 5. Numbers that don't lie (lesson 25)

### Floating point facts

- Floats are binary fractions: `0.1 + 0.2 != 0.3`. Compare with `math.isclose(a, b, rel_tol=..., abs_tol=...)`.
- About 15–16 significant decimal digits. `1e16 + 1 == 1e16`.
- **Money:** store **integer ticks or cents**, or `decimal.Decimal` with an explicit context. Never use `==` on float prices. Convert at the edges.
- NaN ≠ NaN, and NaN propagates through arithmetic. `max([nan, 1])` depends on the argument order!

### Catastrophic cancellation

Subtracting nearly equal large numbers destroys significant digits. The textbook variance `E[x²] − E[x]²` on prices around 10⁹ returns garbage, which `test_welford_beats_naive_on_large_mean` demonstrates (it gets the wrong answer for variance = 30). **Welford's algorithm** updates the mean and the sum of squared deviations incrementally and stays accurate. `Welford.merge` combines partial results exactly (Chan's formula), so you can compute statistics per chunk, per process or per day and then combine them.

### Other stable habits

- **log-sum-exp:** `log Σ eˣ = m + log Σ e^(x−m)` with m = max, which avoids overflow (`logsumexp`).
- **Least squares:** `np.linalg.lstsq` (SVD) rather than `inv(X.T @ X) @ X.T @ y`. Forming XᵀX squares the condition number and destroys precision with collinear features (`ols`).
- **Sums:** `math.fsum` for an exactly rounded float sum. `np.sum` uses pairwise summation, which is better than a naive loop.
- **Integer division:** `//` floors toward −∞. Python ints never overflow, but NumPy `int64` silently wraps.
- **Compounding:** sum log returns rather than multiplying many (1 + r) factors when that's numerically better, and know when each is correct (log returns add over time, simple returns add across assets).

---

## 6. What CPython does with your objects (lesson 26)

### The object model

- Every value is a heap object with a **type**, a **reference count**, and a value. A variable is a **name bound to an object**. Assignment binds; it never copies.
- `is` tests identity and `==` tests equality. Small ints (−5..256) and some strings are cached, but that's an **implementation detail**: never use `is` for value comparison.
- Mutable (list, dict, set, most objects) vs immutable (int, float, str, tuple, frozenset). Immutable objects are safe to share and hashable.
- **Shallow copy** (`list(x)`, `x.copy()`, `copy.copy`) copies the container but not its elements. `[[0] * 3] * 3` creates three references to *one* inner list.

### Memory

- **Refcounting** frees most objects immediately. A **cyclic GC** handles reference cycles (`gc` module).
- Per-object overhead is large: an empty object with a `__dict__` costs ~100+ bytes. `__slots__` removes the per-instance dict, saving roughly 40–60% for small objects. That matters when you hold millions of orders. For really large datasets, use columnar NumPy arrays instead of objects.
- `sys.getsizeof` reports only the shallow size of an object.

### Protocols

- **Iteration:** `for x in obj` calls `iter(obj)` once, then `next()` until `StopIteration`. Generators implement this lazily, which is ideal for streaming data.
- **Data model:** `__eq__`/`__hash__` (define both, or neither), `__lt__` (or `functools.total_ordering`) for sorting and heaps, and `__repr__` for debugging.
- **Closures capture variables, not values:** `[lambda: i for i in range(3)]` all return 2. Fix it with a default argument `lambda i=i: i`.
- **Mutable default arguments** are evaluated once, at definition time.

### Free-threading note

CPython has an optional **free-threaded** build without the GIL (PEP 703): experimental in 3.13, **officially supported but still optional** since 3.14 (PEP 779). The default build still has the GIL, and some C extensions aren't ready for free-threading yet. Know that it exists, that single-threaded code runs a little slower on it, and that it changes the thread trade-offs in §7: pure-Python CPU work can then scale across threads, so your own locking matters even more.

---

## 7. Threads, processes and the GIL (lesson 27)

### The GIL in one paragraph

In standard CPython, a Global Interpreter Lock lets only one thread execute Python bytecode at a time. Threads still help when they **wait**: network, disk, `time.sleep`, and C extensions that release the GIL (NumPy does for many operations). For **CPU-bound pure Python**, use processes (`multiprocessing`, `ProcessPoolExecutor`), which pay pickling, startup and memory costs, or move the hot loop into NumPy, Numba or C++.

### The GIL doesn't make your code thread-safe

The GIL protects the *interpreter's* internals, not *your* invariants:

- `self.n += 1` is load, add, store. A thread switch can happen between them and lose updates. `LockedCounter` uses a `Lock` (`test_locked_counter`).
- Check-then-act (`if k not in d: d[k] = make()`) races.
- Updating two structures (e.g. a book's level and its id index) needs one lock around both.

### Patterns (`threaded_pipeline`)

- A **bounded `queue.Queue`** between producer and workers gives **backpressure**: a fast producer blocks instead of exhausting memory.
- **One sentinel per worker** for clean shutdown.
- **Exceptions:** capture them in the worker, signal the others, join, then **re-raise in the caller**. A thread that dies silently is a classic production incident.
- Results keyed by input index restore the order.
- **Deadlock avoidance:** acquire locks in a single global order, hold them briefly, and never call unknown code (callbacks) while holding a lock.
- Primitives: `Lock`, `RLock`, `Condition`, `Semaphore`, `Event`, `Barrier`. See [`../../guides/sync-primitives.md`](../../guides/sync-primitives.md). Worked example: [`printer.py`](printer.py), a single-slot `Condition` handshake with clean shutdown (tests in `test_printer.py`).

---

## 8. asyncio and the event loop (lesson 28)

One thread and one **event loop** run many **coroutines** cooperatively. A coroutine runs until it hits an `await` on something that isn't ready, then yields control. That makes it ideal for many concurrent network connections: exchange sessions, market data websockets, REST calls.

Rules:

1. **Never block the loop.** `time.sleep`, a blocking socket, or a 2-second NumPy computation freezes *every* task. Use `await asyncio.sleep`, async libraries, or `await asyncio.to_thread(fn)` / `loop.run_in_executor`.
2. **Between two `await`s your code isn't interleaved** with other tasks on the same loop, so simple shared state needs no lock. Across `await`s it can change.
3. **Structured concurrency:** use `asyncio.TaskGroup` (3.11+). If one task fails, the siblings are cancelled and the errors are raised together as an `ExceptionGroup`.
4. **Cancellation is an exception** (`CancelledError`) delivered at an `await`. Clean up in `try/finally`. Don't swallow it.
5. **Timeouts:** `asyncio.timeout()` / `wait_for`, which in trading doubles as a stale-feed watchdog.
6. **Backpressure:** a bounded `asyncio.Queue`.

`merge_feeds` combines all six: a pump task per feed into a bounded queue, a consumer with an idle timeout, and TaskGroup failure semantics. The tests check per-feed ordering, the timeout and error propagation.

| Use | Choose |
|---|---|
| Many sockets, mostly waiting | asyncio |
| A few blocking libraries, I/O-bound | threads |
| CPU-heavy pure Python | processes (or NumPy/Numba/C++) |
| Lowest latency, deterministic | a single-threaded busy loop, pinned to a core (usually C++) |

---

## 9. Streaming statistics in constant time (lesson 29)

Market data never stops, so statistics must update in O(1) (or O(log W)) per tick with bounded memory.

| Statistic | Structure | Per update | Reference |
|---|---|---|---|
| Running mean/var (all history) | Welford | O(1) | `Welford` |
| Rolling mean/var (last W) | deque + Welford add/remove | O(1) | `RollingStats` |
| Exponential average | one float | O(1) | `EWMA` (α = 1 − 0.5^(1/halflife)) |
| Rolling max/min | monotonic deque | O(1) amortized | `sliding_window_max` (Ch 5) |
| Rolling median/quantile | sorted list + bisect, or two heaps with lazy deletion | O(W) / O(log W) | `RollingMedian` |
| Uniform sample of a stream | reservoir sampling | O(1) | `tradermath_free.reservoir_sample` |
| Approximate distinct counts / quantiles | HyperLogLog, t-digest | O(1) | — |

Notes:

- The rolling running-sum approach (add the new value, subtract the old) drifts with floats over millions of updates. Welford add/remove is stabler, but periodically recomputing from the window is the robust fix.
- `RollingMedian` uses `bisect.insort`. Its O(W) memmove is so fast in C that it beats the two-heap approach in Python for typical windows. **Measure before assuming big-O wins.**
- EWMA's halflife is easier to reason about than α: after one halflife, the old level's weight is 0.5 (`test_ewma_halflife`).
- Time-based windows ("last 5 seconds") need a deque of `(timestamp, value)`, evicting from the left while the timestamp is older than `now − window`.

---

## Exercises

1. **Vectorize** a loop that computes, for each day, each stock's return minus its sector mean (`groupby().transform`). Prove equality with a loop oracle on random data with NaNs.
2. **Lookahead audit:** write `assert_causal(feature_fn, df)`, which perturbs all rows after a random t and asserts the outputs up to t are unchanged. Run it on five feature functions you write, one deliberately broken.
3. **FIFO blotter:** same interface as `Blotter`, but lots are a deque. Check that its realized P&L differs from average cost while the total P&L (with the same marks) is identical.
4. **Asian option Monte Carlo** (arithmetic average) with a geometric-average control variate (which has a closed form). Report the variance reduction factor.
5. **Time-window rolling VWAP** over the last N seconds, with O(1) amortized updates.
6. **`__slots__` experiment:** create 10⁶ `Order` objects with and without slots, and measure with `tracemalloc`. Then store the same data in NumPy structured arrays and compare.
7. **Process pool:** compute Monte Carlo prices for 200 strikes with `ProcessPoolExecutor`, independent RNG streams (`SeedSequence.spawn`), and results identical regardless of worker count.
8. **Async gateway:** simulate an exchange session with heartbeats; if no heartbeat for 3 s, cancel all tasks and reconnect with exponential backoff.

## Mock interview (60 min)

"Here's a pandas backtest a researcher wrote; it shows a Sharpe ratio of 4. Find the bugs." Plant a missing shift, a full-sample z-score, and a `merge_asof` with `direction='nearest'`. (20 min) → "Compute rolling 20-tick mean and std on a live stream in O(1)." (15 min) → "Now the stream comes from 3 websocket feeds; sketch the asyncio structure, including what happens when one feed dies." (15 min) → "Why didn't threads speed up the researcher's CPU-bound loop?" (10 min).
