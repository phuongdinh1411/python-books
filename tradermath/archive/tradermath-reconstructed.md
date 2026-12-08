# SWE-first Python learning with quant applications

This is an **independent learning guide**, organized around the 33 public lesson titles listed in [`../guides/tradermath-course.md`](../guides/tradermath-course.md). It is not recovered premium content, and none of its prose is advertised as actual Tradermath course text. Hiring formats, performance targets, APIs, and financial conventions below are local teaching choices.

The goal is dependable software engineering: contracts, invariants, tests, ownership, cancellation, numerical assumptions, and point-in-time evaluation. Market data and trading make useful application domains; they do not excuse unclear specifications.

## Files and status

- [`../practice/README.md`](../practice/README.md): summaries of all 34 free Python problem statements, plus a title-only index of the 132 premium ones. A title is not a specification.
- [`../practice/tradermath_free.py`](../practice/tradermath_free.py): solutions following those 34 published statements exactly (standard library + numpy, like the site's judge).
- [`tradermath-additions.md`](tradermath-additions.md): independent, explicitly specified projects and numerical examples, including seven previously missing Python-supported topics.
- [`learning_examples.py`](learning_examples.py): executable standard-library reference implementations for local contracts.
- [`systems_examples.py`](systems_examples.py): executable OS/OOP teaching simulations.
- [`quant_examples.py`](quant_examples.py): executable numerical references with NumPy/pandas/SciPy and optional statsmodels.
- [`printer.py`](printer.py), [`../guides/sync-primitives.md`](../guides/sync-primitives.md): the Condition handshake and synchronization guide.
- [`test_learning.py`](test_learning.py), [`test_quant.py`](test_quant.py): positive regressions, exhaustive small-case comparisons, and lifecycle tests. Passing these does not certify every catalogue problem or production performance.

**Status vocabulary:** a *prompt* leaves implementation to you; a *sketch* omits integration/policies; a *reference* is runnable and tested for specified cases. A deliberate bug is labelled as such and must not be copied as a reference. There is one reference implementation per topic, in the Python modules, rather than incompatible partial classes scattered across Markdown.

Run from the `tradermath/` directory:

```bash
uv run pytest archive -v
```

Python 3.12+ is required; `pyproject.toml` declares numpy, pandas, scipy and statsmodels. `test_free.py` and `test_learning.py` need only numpy. Do not execute arbitrary Markdown with `exec()`; the tests import normal modules.

## Study sequence

1. Algorithms and contracts: prefix sums, windows, monotonic stacks, intervals, hashes, caches.
2. Streams and ownership: bounded ring, rolling statistics, framing, EOF, backpressure.
3. Parsing and replay: exact grammar, sequence/session identity, duplicates, corruption.
4. Domain state: price-time order book, coherent cancel/amend index, average-cost ledger, OMS transitions.
5. Numerical interfaces: stable least squares, streaming variance, European Monte Carlo, paired uncertainty.
6. Point-in-time research: labels, purging, holdings, cost units, walk-forward evaluation.

Defer DSR-based decisions, cointegration trading, continuous-barrier pricing, and lock-free/native-memory claims until these prerequisites and assumptions are understood.

---

## 1. The Online Assessment Funnel

**Prompt:** implement a small specified function under a stated input budget, then explain its contract and failure modes. Do not assume a firm's process, language support, or time limit from this guide. Check your invitation.

Deliver a function, edge cases, complexity argument, and tests. A passing happy-path example is not completion.

## 2. What the Graders Actually Check

**Independent checklist:** exact signature, output ordering, invalid-input behavior, ties, endpoints, mutation, empty inputs, and scale. This is preparation advice, not a claim about unseen proprietary graders.

For `run_program`, `PUSH +5` must fail despite `int('+5')` succeeding. Translating English into tests is as important as selecting a data structure.

## 3. The Take-Home Assignment

**Prompt:** build a bounded stream processor. Specify maximum payload size, error reporting, EOF semantics, and resource ownership before coding. Add a README, deterministic tests, and a reproducible run command.

Do not promise a fixed speedup without a workload, interpreter, machine, and measurements. Profile after correctness; compare equal output contracts.

## 4. Defending a Project You Built

Explain the invariant, a rejected design, and one measured bottleneck. Distinguish logical correctness, operational behavior, and performance evidence. Keep a tiny slow oracle for small inputs.

## 5. The Extension Round

Extend a requirement without silently changing existing semantics. Example: a cache gains expiry. Define the clock, boundary `now >= expiry`, whether expired reads affect recency, and stale-entry reclamation. Tests should retain the old recency behavior for unexpired entries.

## 6. Writing Code Someone Else Will Read

Name quantities by units: `price_ticks`, `timeout_us`, `cost_bps`, signed position, unsigned fill quantity. Comment non-obvious transitions rather than narrating assignments. Avoid a mutable default or hidden module-global lifecycle state.

## 7. The Shape of a Good Solution

Use a narrow public interface with a coherent implementation behind it. Keep one path responsible for deleting an order from both the level and ID index. State costs in terms of input, output, and retained state: materializing m orders costs at least Ω(m), even if live-ID membership is expected O(1).

## 8. Arrays, Nodes and the Cost of a Pointer

References: `tradermath_free.RingBuffer` (Ring Buffer From Scratch) and `tradermath_free.CircularQueue` (Circular Buffer Queue), both following the free statements.

```python
from tradermath_free import RingBuffer
q = RingBuffer(2)
assert [q.push('A'), q.push('B'), q.push('C')] == [True, True, False]
assert q.pop() == 'A'
q.push('C')
assert [q.pop(), q.pop(), q.pop()] == ['B', 'C', None]
```

Both site contracts report full with `False` and empty with `None`, which works because their payloads are integers. If `None` could be a payload, raising on full/empty is the safer contract; that is a design choice to state, not something to switch silently.

Invariant: `0 <= size <= capacity`; logical FIFO indices wrap modulo capacity. Clear a consumed slot so the buffer relinquishes its reference. The backing list never resizes, but Python operations can still allocate objects. This is not a no-allocation or native-inline-storage claim.

## 9. Hash Maps From the Inside

Reference: `learning_examples.HashMap`, a chained map that doubles at load factor >0.75. Updates do not increase size. Missing keys raise `KeyError` so stored `None` is unambiguous.

A resize itself is O(n) under ordinary hashing assumptions; the insertion sequence can have expected amortized O(1) cost. Fixed buckets cannot maintain bounded load as n grows. Collision-heavy/adversarial hashing remains O(n) worst-case lookup. Open addressing with tombstones is a separate prompt, not what this chained implementation teaches.

## 10. Heaps and Priority Queues

Reference application: `schedule_tasks` sorts arrivals and stores ready jobs in a heap keyed by `(duration, arrival, input_index)`. It runs jobs to completion, jumps over idle gaps, and is O(n log n), O(n) space.

**Extension prompt:** indexed decrease-key heap. Maintain item→array-index after every swap, reject duplicate live items, and reject a priority increase in `decrease_key`. Verify heap and index invariants after random operations.

## 11. Caches: LRU, LFU, and What They Are Really Testing

Reference: `tradermath_free.LRUCache`, following the free LRU Cache, Then Extend It statement, uses `OrderedDict`. Successful gets and updates move a key to most-recent; inserting a new key at capacity evicts least-recent first. The "extend" is `get_stale()`: peek at the next eviction victim without touching recency. A miss returns -1, which is unambiguous only because the statement restricts values to nonnegative integers.

**Prompt:** LFU with LRU ties. Specify whether updating a value increments frequency, and when the minimum-frequency bucket changes. Test eviction after an existing-key update, not just new inserts.

## 12. Parsing a Message Stream

Reference: `learning_examples.Framer`: four-byte unsigned big-endian length, payload limit 1,000,000 bytes by default, zero-length messages allowed. `feed(bytes)` returns independent immutable payloads; `finish()` closes the parser and raises on a partial header/body. Oversize frames fail closed; feeding after finish raises.

```python
from learning_examples import Framer
p = Framer(max_payload_bytes=5)
assert p.feed(b'\x00\x00') == []
assert p.feed(b'\x00\x03ab') == []
assert p.feed(b'c') == [b'abc']
p.finish()
```

Input chunks may split headers or contain many frames. Output bytes require payload copies; this is not zero-copy. Internal pending storage is bounded by the header or one permitted payload, while the returned list necessarily scales with emitted output. A views/segmented API would need a different lifetime/ownership contract.

## 13. Cleaning a Feed You Did Not Write

**Prompt:** process records `(session_id, sequence, kind, timestamp, payload, checksum)`. Distinguish exact duplicates, conflicting duplicates, gaps, and corrupt frames. Reset sequence state per session. Define a reorder capacity and timeout; report a gap when exceeded rather than buffer forever.

Do not forward-fill trade quantity: doing so invents traded volume. A carried quote must retain its original timestamp and staleness status. A stale mark affects valuation; it does not inherently change inventory. Invalid records go to an explicit error channel, not silently into a supposedly gapless output.

## 14. Replaying a Log in Order

**Prompt:** merge already sorted streams using `(timestamp, source_priority, source_sequence)` as a deterministic key. Reject or separately repair unsorted sources. Use sequence IDs to establish within-session order; clock order across sources is not necessarily causal truth.

A replay should reproduce accepted state transitions and errors. Keep event IDs, detect duplicate fills, and define late-event handling instead of rewriting history implicitly.

## 15. Reading the Constraints

Constraints inform a candidate complexity, not a universal timing guarantee. `2**20 = 1,048,576`, but `20! ≈ 2.43×10^18`; full permutation enumeration at n=20 is generally infeasible. O(n²) at n=10,000 means roughly 100 million pair operations and needs a budget/measurement, not a blanket endorsement.

Returning every matching pair can have Θ(n²) output. Materializing all length-k windows costs Ω(k(n-k+1)); a view or iterator is a different output contract.

## 16. Windows, Prefixes and Monotonic Stacks

References:

- `longest_subarray(nums,k)`: longest sum≤k window, **nonnegative finite values and nonnegative finite k only**. Empty input gives zero; invalid assumptions raise. `[5,-4],1` requires another algorithm, not this two-pointer method.
- `tradermath_free.count_subarrays(values,target)` (free Subarrays Summing to Target): prefix-frequency counting works with signed values; expected O(n) time, O(n) space. `max_subarray_sum` (Kadane) is the free Quant Dev 50 warm-up.
- `next_greater(nums)`: strictly greater value to the right, -1 if absent. Monotonic decreasing stack; each index pushed/popped at most once.

Tests compare prefix counting and next-greater to brute force on exhaustive small arrays. Sliding-window tests cover zero, repeated values, and rejected negative bounds.

## 17. Intervals and Sweep Lines

References deliberately have different contracts:

- `merge`: **closed** intervals, touching endpoints merge; sorted copy, no mutation; empty input returns []; reversed spans raise. O(n log n).
- `max_overlap`: **half-open** `[start,end)` intervals; zero-length spans ignored; ending events before starting events. O(n log n).

Do not transfer an endpoint convention between functions without saying so. Meeting-room assignment needs both a busy-room heap and available-room ID heap; choose the smallest available room for deterministic output.

## 18. Graphs, Trees and Search

**Prompts:** deadlock cycle detection in a wait-for graph; shortest hops by BFS; camera cover by tree DP; weighted inversions by merge/Fenwick tree. State direction, weights, reachable components, duplicate edges, recursion budget, and exact objective.

For currency arbitrage with `rate(u,v)` units of v per unit u, a profitable cycle has product>1. Use **−log(rate)** to turn it into a negative cycle. `+log(rate)` gives a positive profitable cycle. Fees, executable sizes, and numerical tolerance are separate extensions.

## 19. Dynamic Programming: The State You Carry

**Prompt:** count sequences of exactly n sizes from an allowed set that sum to target. Use `dp[length][sum]`, or one array updated into a fresh array for each length. `dp[0][0]=1`. For n=2, allowed `[1,2,3]`, target=3, only `[1,2]` and `[2,1]` count; `[3]` and `[1,1,1]` have the wrong length.

The free die-hitting problem is different: `p[0]=1`, `p[t]=sum(p[t-d] for d in 1..6 if t>=d)/6`. Positive increments ensure hitting t is counted without repeated visits. Reference: `tradermath_free.probability_hits_total`; O(n) time and O(1) storage with a six-slot window summed afresh each step (a running total would accumulate rounding over 200,000 steps). As n grows, p tends to 2/7: one over the mean roll of 3.5.

## 20. Talking Through Complexity in a Live Round

State the model and hidden costs. Dictionary operations are expected O(1), not guaranteed worst-case O(1). Python big integers are not constant-cost at arbitrary magnitude. Sorting, copying output, and retaining stale entries count. Separate occasional O(n) resize from amortized insertion cost.

## 21. Vectorising Without Losing the Plot

Reference: `quant_examples.rank_vectorized` preserves the strict-less-than loop's tie convention. For `[1,1,2]` it returns `[0,0,1]`, not average ranks `[.25,.25,1]`. NaNs are omitted; singleton valid rows rank zero; all-NaN rows remain NaN. Sorting-based ranks cost O(TN log N), versus O(TN²) comparisons in the original loop.

Reference `zscore_signal` uses the preceding w observations, sample std `ddof=1`, and zero std→0. It uses pandas rolling operations, not a loop labelled vectorized. Output has the original length and leading NaNs until history is complete. Benchmark memory as well as runtime.

## 22. Time Series Alignment and Lookahead

Write down observation, decision, order, execution, and valuation times. A current-timestamp VWAP is a legitimate contemporaneous statistic; whether it leaks depends on its later use. Lag features relative to the actual decision/execution schedule, not by ritual.

Use backward as-of joins only with sorted times and a stale-quote limit. Enforce point-in-time universe membership. Forward labels consume future observations; purge training events whose label horizons overlap test intervals. Prefer half-open training/test slices to avoid a shared boundary observation.

A 2-for-1 split with ratio new/old=2 divides pre-split prices by two and multiplies comparable historical share volumes by two. Compose factors per timestamp; chronological traversal is not itself necessary for multiplying split factors. Dividends require a separate total-return convention.

## 23. A Trade Blotter, End to End

References: `learning_examples.Position` and `tradermath_free.realized_pnl`. Process fills in execution order, separately per symbol. Positive signed quantity buys; negative sells. Same-side extensions blend **absolute** quantities. Opposite-side fills realize `(fill_price-basis)*closed_qty*sign(old_position)`.

Partial close keeps basis; exact close resets it to zero; reversal opens the residual at the new fill price.

```python
from learning_examples import Position
p = Position('X')
p.fill(10, 100)
p.fill(-15, 120)
assert (p.qty, p.avg_price, p.realised_pnl) == (-5, 120, 200)
assert p.unrealised_pnl(120) == 0
p.fill(5, 120)
assert (p.qty, p.avg_price, p.realised_pnl) == (0, 0, 200)
```

This is average-cost accounting, not FIFO lots, cash settlement, tax accounting, or risk management. Use the public blotter contract for sorted per-symbol P&L rounded to cents; do not reorder fills within a symbol.

## 24. Monte Carlo That Converges

Start with a European call under risk-neutral GBM and compare confidence intervals with an analytical benchmark. State time units, discounting, seed, sample count, and the standard-error estimator.

Reference `mc_down_and_out_call` is **discretely monitored** and antithetic: n_paths must be even and ≥4. Independent pair means determine standard error, not all correlated path payoffs treated as IID. A continuous barrier needs between-step treatment (e.g. Brownian-bridge crossing probability); increasing steps alone does not establish unbiased continuous-barrier pricing.

IID bootstrap is an independent-data exercise. Time-dependent returns may require blocks; correlated assets must be resampled jointly. Do not apply IID resampling universally to Sharpe or paired comparisons.

## 25. Numbers That Do Not Lie

Reference `welford_variance`: finite observations, sample variance with n≥2; invalid/small samples raise `ValueError`. Test against a trusted calculation for finite well-scaled data. Numerical stability is not immunity to overflow or arbitrary scaling.

Python evaluates `1_000_000.1 - 1_000_000.0` as `0.09999999997671694`. Use integer ticks or a specified decimal policy for monetary equality; use appropriate tolerances for floating calculations. Don't round intermediate average-cost values when the contract only rounds output.

Reference `ols` uses SVD-based `lstsq`, not explicit inversion of `X.T @ X`. The intercept is returned separately; coefficients correspond to X columns. R² is NaN for a constant target in this local contract; the free OLS From Scratch statement instead defines it as 1.0 and returns intercept-first rounded coefficients (`tradermath_free.ols_fit`). Neither convention is wrong, but they are different contracts.

## 26. What CPython Does With Your Objects

`is` compares identity; `==` compares values. `a=257; b=257` in one compiled code unit can share a constant, so integers above 256 are not necessarily distinct objects. Do not infer a portable interning boundary from one REPL experiment.

Ordinary iteration calls `iter(obj)` once per loop, then `next()` repeatedly until `StopIteration`. Python lists contain object references; Python wrapper/bytearray sizes do not prove a native small-string inline/no-heap layout. No native-memory experiments are claimed here.

## 27. Threads, Processes and the GIL

Read [`../guides/sync-primitives.md`](../guides/sync-primitives.md). In normal GIL-enabled CPython, ordinary built-in list operations do not imply corrupt internal list memory. A check-then-act sequence can still violate your application invariant. Free-threaded CPython and native extensions require their own guarantees.

Use threads for suitable blocking I/O; processes can help Python CPU work but incur serialization/startup and memory costs. No unconditional speedup follows. A semaphore limits concurrent access but uses synchronization internally; it is not a Python-native lock-free atomic counter. A volatile-like flag is not a safe-publication protocol.

Reference `PrimePipeline` protects slot and stop flag with one Condition. Stop drains an already published item and discards unfinished search; the producer checks stop before publication. Fresh instances prevent a previous run's stop flag from poisoning later runs. Tests cover coordinated shutdown and worker failure.

## 28. asyncio and the Event Loop

`await` **may** suspend; an already completed awaitable may return without scheduling another task. Uninterrupted code on one event-loop thread avoids interleaving by other tasks on that loop, not by arbitrary threads/processes. Shared cross-thread state still needs a protocol.

**Prompt:** bounded async queue with producer cancellation, `try/finally` resource cleanup, per-task failures, and explicit EOF. Never block the loop with a synchronous CPU calculation and then claim I/O concurrency.

## 29. Streaming Statistics in Constant Time

Reference `RollingMean` stores a fixed window and maintains finite sum plus NaN/+Inf/−Inf counts. A nonfinite value propagates while in-window, then recovery is possible after eviction. Window must be positive. Ordinary finite summation still has drift/overflow limitations; periodic recomputation is a numerical extension.

For T updates and window W, recomputing every mean is O(TW), not inevitably O(T²). Constant-time updates use O(W) retained storage. Exact sliding-median bounds depend on the key domain/model: bounded integer domains permit fixed counting structures.

Reference `tradermath_free.reservoir_sample(stream, k, seed)` follows the free statement's prescribed Algorithm R exactly: `random.Random(seed)`, no draws for the first k items, then one `rng.randrange(i + 1)` per item. k≥1 (smaller raises); a stream shorter than k returns every item in order. O(N) time/O(k) space, one pass over a possibly one-shot iterator.

## 30. What an Order Book Really Is

Reference `OrderBook` is a **single-threaded teaching book** with integer ticks/lots. It is not an exchange engine. Each side maps price→ordered ID/remaining-quantity entries; the global ID index maps ID→side/price. Duplicate live IDs reject; missing/filled cancel IDs raise `KeyError`.

`add_order` rests without matching. `match` executes against opposite best prices, FIFO within a level, at passive prices, returning fills and unfilled quantity. The caller decides whether to rest the remainder. Unknown risk/session/order-type policies are not implicitly implemented.

## 31. Price-Time Priority in Code

```python
from learning_examples import OrderBook
book = OrderBook()
book.add_order('sell', 101, 3, 1)
book.add_order('sell', 101, 4, 2)
fills, remaining = book.match('buy', 5, 101)
assert fills == [{'price': 101, 'qty': 3, 'passive_id': 1},
                 {'price': 101, 'qty': 2, 'passive_id': 2}]
assert remaining == 0
book.cancel(2)
assert book.best_ask() is None
```

Best-price discovery scans L price levels: O(L). Expected O(1) ID lookup and `OrderedDict` unlink give expected O(1) cancellation, **not** O(1) arbitrary removal from a deque reconstructed by filtering. Matching cost includes price scans and output fills. Replacing the price map with a sorted tree is an explicit extension with its own dependencies and costs.

## 32. Cancels, Amends and the State Machine

All removal paths update both indexes. Filled orders vanish from the live-ID index; partial fills retain ID and reduce quantity. Reducing quantity at the same price preserves FIFO. Increasing quantity or changing price loses priority by cancel-and-reinsert. New quantity must be positive; zero-quantity cancellation uses `cancel()` explicitly.

Test add→partial fill→amend→cancel, duplicate IDs, missing IDs, and complete fills. Assert no empty price levels and exact equality of IDs in the two representations.

## 33. Designing the Objects: an OMS and an Auction

**OMS prompt:** keep order state separate from the position ledger. Specify unique execution IDs, rejection of overfills, cancelled-order late-fill handling, replay idempotence, and terminal states. Maintain live IDs for fast membership; returning all open orders still costs Ω(m).

**Auction prompt:** orders need ID, side, price/type, quantity, and arrival sequence. Define clearing objective, deterministic price ties, and allocation rule. Price-time and pro-rata allocation are distinct policies; do not silently combine them. Risk checks, minimum-fill orders, persistence, and production session semantics are separate extensions.

In-memory copy-on-write rollback is not proof of ACID isolation/durability. To teach transactions, define concurrent-reader visibility, failure recovery, durable logging, and acknowledgement timing explicitly.
