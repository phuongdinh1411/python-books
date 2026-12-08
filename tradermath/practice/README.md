# Tradermath Python exercise index

## Scope and provenance

Source: https://www.tradermath.org/coding and https://www.tradermath.org/coding/quant-dev-50. Catalogue snapshot: [`../data/tradermath-catalogue.json`](../data/tradermath-catalogue.json) (240 problems). **166 advertise Python support; 34 of those are free** and their full statements are public. The other 132 are premium; only their title, category, language and firm tags are known here.

- **Free statements (34):** every free Python problem page was read on 2026-04-12 and is summarized below with its exact function name, contract, tie rules and published examples. Wording is condensed, not copied; the problem page is authoritative.
- **Reference solutions:** [`tradermath_free.py`](tradermath_free.py) implements all 34 using only the standard library and numpy, which is what the site's Python judge offers (CPython 3.12, numpy 2, pandas 2; no SciPy). [`test_free.py`](test_free.py) checks every published example, edge cases named in the statements, and brute-force oracles. Passing them is not a claim about the site's hidden tests.
- **Premium titles (132):** indexed only. No API, example, constraint or solution policy is claimed. Do not mistake a title match for a specification.
- C++-only entries (74) are excluded by language metadata. All 50 Quant Dev 50 URLs also appear in the main catalogue: 12 are free with Python (all summarized below), 18 are premium with Python, and 20 are C++-only (C++ internals, concurrency, compile-time, and Matching Under Input Pressure).

The earlier-pass learner path is in [`../archive/tradermath-reconstructed.md`](../archive/tradermath-reconstructed.md); independent projects for premium topics are in [`../archive/tradermath-additions.md`](../archive/tradermath-additions.md).

```bash
uv run pytest practice -v
```

## The 34 free statements

QD50 = position in the Quant Dev 50 track.

### Order Books

**[Top-of-Book Ticker](https://www.tradermath.org/coding/problems/top-of-book-ticker)** (QD50 #25) — `top_of_book(events)`. Events are `("add", order_id, side, price, qty)` with side `"B"`/`"S"`, or `("cancel", order_id)`; cancelling an unknown or already-cancelled ID is a no-op. Return `(best_bid, best_ask)` after every event, `None` for an empty side. Orders never match: the book may stay crossed. Quantity is irrelevant. Up to 10^5 events; rescanning live orders each event is too slow (use heaps with lazy deletion or a sorted structure).
`[("add",1,"B",100,5),("add",2,"S",102,3),("add",3,"B",101,2),("cancel",3)]` → `[(100,None),(100,102),(101,102),(100,102)]`.

**[Fills Against a Resting Book](https://www.tradermath.org/coding/problems/limit-order-fills)** — `fill_order(levels, qty, limit_price, side)`. `levels` is the opposite side, best first, as `(price, available)`. Walk levels, taking what is still needed, stop at the first level beyond the limit (buy: price > limit; sell: price < limit). Return `(fills, remaining)`; never emit zero-quantity fills; nothing traded returns `([], qty)`.
`fill_order([(100,5),(101,10),(102,7)], 12, 101, "B")` → `([(100,5),(101,7)], 0)`; `fill_order([(100,5),(101,10)], 20, 100, "B")` → `([(100,5)], 15)`.

### Data Structures

**[Circular Buffer Queue](https://www.tradermath.org/coding/problems/circular-buffer-queue)** (QD50 #1) — class `RingBuffer(capacity)` (named `CircularQueue` locally) over one fixed list; no `deque`/`queue`. `enqueue(item)` → `True`, or `False` when full (unchanged); `dequeue()`/`peek()` → oldest item or `None` when empty; `size()`. Driver `run_ops(capacity, ops)`. Capacity 1–30,000; 2×10^5 ops, all O(1).
`run_ops(2, [("enqueue",7),("enqueue",8),("enqueue",9),("size",),("peek",),("dequeue",),("dequeue",),("dequeue",)])` → `[True,True,False,2,7,7,8,None]`.

**[Ring Buffer From Scratch](https://www.tradermath.org/coding/problems/ring-buffer-from-scratch)** (QD50 #6) — class `RingBuffer(capacity)` with `push(value)` (False when full), `pop()`/`front()` (`None` when empty), `size()`, `empty()`, `full()`. No `deque`, `list.pop(0)` or `insert(0, …)`. Driver `run_ring_buffer(capacity, ops)` also supports `("rotate", v)` (push, popping the head first if full; outputs the popped value or `None`) and `("swap", v)` (pop then push; outputs the popped value). Capacity up to 10^5; 200,000 ops.
`run_ring_buffer(2, [("push",7),("push",8),("pop",),("push",9),("pop",),("pop",)])` → `[True,True,7,True,8,9]`.

**[LRU Cache, Then Extend It](https://www.tradermath.org/coding/problems/lru-cache-then-extend)** (QD50 #5) — class `LRUCache(capacity)`: `get(key)` (value and refresh, or -1), `put(key, value)` (an update refreshes; inserting a new key at capacity evicts the LRU key first), and the extension **`get_stale()`**: the key `put` would evict next, without evicting or changing recency; -1 if empty. Keys/values nonnegative; capacity ≥ 1; every op O(1). Driver `run_ops`.
`run_ops(2, [("put",1,10),("put",2,20),("get",1),("get_stale",),("put",3,30),("get",2),("get",3)])` → `[None,None,10,2,None,-1,30]`.

### Parsing & Data

**[Command Interpreter](https://www.tradermath.org/coding/problems/command-interpreter)** (QD50 #10) — `run_program(lines)`, an integer stack machine. `PUSH n` takes exactly one argument matching optional `-` then digits (`-4`, `007` valid; `+5`, `1_0`, `x` invalid); `POP`, `DUP` need 1 value; `SWAP`, `ADD`, `SUB`, `MUL` need 2 (pop `a` then `b`, push `b+a`, `b-a`, `b*a`). Blank line, unknown/lower-case command, wrong arity, bad argument or underflow → `("ERROR", line_number)` (1-based). Success → `("OK", stack_tuple_bottom_to_top)`; empty program → `("OK", ())`. Up to 2×10^5 lines.
`run_program(["PUSH 5","DUP","SUB","POP","POP"])` → `("ERROR", 5)`.

**[Trading-Term Parser](https://www.tradermath.org/coding/problems/trading-term-parser)** (QD50 #3) — `parse_order(s)`: exactly `SIDE QTY SYMBOL @ PRICE`, single spaces, no leading/trailing whitespace. SIDE `B`/`S` → `"BUY"`/`"SELL"`; QTY digits with no leading zero, > 0; SYMBOL 1–6 of `A`–`Z`; PRICE `MKT` (→ `None`) or digits with optional `.` and 1–2 decimals, value > 0 (`152.35`, `7`, `0.50` valid; `.35`, `152.`, `152.345`, `0`, `0.00` invalid). Anything else → `None`.
`parse_order("S 5 MSFT @ 401.10")` → `("SELL", 5, "MSFT", 401.1)`; `parse_order("B 100 aapl @ 152.35")` → `None`.

**[Validate an Email Address](https://www.tradermath.org/coding/problems/email-address-regex)** — `is_valid_email(s)`. Exactly one `@`. Local part 1–64 chars of letters, digits, `.`, `_`, `+`; starts and ends alphanumeric; no `..`. Domain: ≥ 2 labels separated by single dots, each 1–63 chars of letters/digits/`-`, not starting or ending with `-`; final label letters only, ≥ 2 long. No whitespace, ASCII only, case-insensitive. Hidden tests include a trailing newline (so use `fullmatch`, not `$`) and an accented letter (so use explicit ASCII classes, not `\w`). The page's example addresses are hidden by Cloudflare email obfuscation; the local tests use addresses built from the rules.

**[Detect Gaps in a UDP Feed](https://www.tradermath.org/coding/problems/sequence-gap-detector)** — `find_gaps(seqs, first_seq)` → `(missing, duplicates, received)`. `missing` is inclusive `(low, high)` ranges from `first_seq` to the highest sequence received (nothing beyond it); `duplicates` counts repeat arrivals; `received` counts distinct sequences. Up to 5×10^5 arrivals, 64-bit sequence numbers with huge holes: nothing may scale with the sequence span (no bitmap or `range` over it).
`find_gaps([7,8,8,9,7,12], 7)` → `([(10,11)], 2, 4)`.

**[Teammates Under One Manager in SQL](https://www.tradermath.org/coding/problems/sql-employee-pairs)** — SQLite query for `employee_pairs(conn)` over `employees(employee_id, first_name, last_name, manager_id, end_date)`. One row `(manager_id, manager_name, employee_1_id, employee_1_name, employee_2_id, employee_2_name)` per pair of current employees (`end_date IS NULL`) with the same manager, `employee_1_id < employee_2_id`, names `first || ' ' || last`. A manager who has left still heads pairs; NULL manager forms no pairs. Order by manager, employee 1, employee 2. Local query: `tradermath_free.EMPLOYEE_PAIRS_QUERY`.

### Intervals & Scheduling

**[Single-CPU Task Scheduler](https://www.tradermath.org/coding/problems/single-cpu-task-scheduler)** (QD50 #15) — `schedule_tasks(tasks)` with `(arrival_time, duration)`; index is the ID. Non-preemptive shortest-job-first: when free at t, pick among arrived tasks by smallest duration, then earliest arrival, then smallest index; if none has arrived, jump to the next arrival. Return `(index, completion_time)` in completion order; `[]` for empty input. Up to 10^5 tasks; use a heap.
`schedule_tasks([(5,2),(0,4)])` → `[(1,4),(0,7)]`.

### Algorithms

**[Custom-Encoded String Decode](https://www.tradermath.org/coding/problems/custom-encoded-string-decode)** (QD50 #13) — `decode_feed(encoded)`. Repeat token: digits, `~`, maximal lowercase run → run × count. Shift token: `^` plus one digit 1–9 → previous token's whole emission shifted forward, wrapping `z`→`a`; that becomes the new previous emission. Input always valid and starts with a repeat. Not nested `k[...]` decoding.
`decode_feed("2~ab^1^1")` → `"ababbcbccdcd"`; `decode_feed("1~zq2~x")` → `"zqxx"`.

**[Max-Sum Subarray, Then Variants](https://www.tradermath.org/coding/problems/max-sum-subarray)** (QD50 #2) — `max_subarray_sum(values)`: max sum of a non-empty contiguous slice; all-negative input returns its largest element. Up to 2×10^5 values; one pass (Kadane). Ungraded follow-ups: return the run's endpoints, max drawdown of a price series, cap the run at k days, streaming with constant state, best single buy-then-sell profit.
`max_subarray_sum([-2,1,-3,4,-1,2,1,-5,4])` → `6`.

**[Subarrays Summing to Target](https://www.tradermath.org/coding/problems/subarrays-summing-target)** — `count_subarrays(values, target)`: number of non-empty contiguous slices summing to target, counted by position. Negatives and zeros rule out a sliding window; use prefix-sum counts. Up to 2×10^5 values.
`count_subarrays([3,4,7,2,-3,1,4,2], 7)` → `4`; `count_subarrays([0,0,0], 0)` → `6`.

**[Days Between Dates](https://www.tradermath.org/coding/problems/days-between-dates)** — `days_between(start, end)` for `"YYYY-MM-DD"` strings, signed (negative if end is earlier), **without `datetime`** or any calendar library. Gregorian leap rule (÷4, except centuries unless ÷400). Years 1583–9999.
`days_between("2024-02-28","2024-03-01")` → `2`; `days_between("2026-03-01","2026-02-01")` → `-28`.

**[Top K Symbols by Traded Volume](https://www.tradermath.org/coding/problems/top-k-symbols-by-volume)** — `top_k_symbols(trades, k)` over `(symbol, qty)` pairs: rank by total quantity descending, ties alphabetical; return the top k (all if fewer). Up to 5×10^5 trades, 10^5 symbols; picking the max k times is too slow — use a size-k heap or a full sort.
`top_k_symbols([("XOM",10),("BP",10),("SHEL",5)], 2)` → `["BP","XOM"]`.

**[Max Events in Any 60-Second Window](https://www.tradermath.org/coding/problems/max-events-in-window)** — `max_events_in_window(timestamps, window)`: sorted (non-decreasing) integer seconds; max count inside any half-open `[t, t+window)`, where t may be any time. Empty → 0. Up to 2×10^6 timestamps; two pointers.
`max_events_in_window([5,5,30,64,65,100], 60)` → `4`.

**[Group Anagrams](https://www.tradermath.org/coding/problems/group-anagrams)** — `group_anagrams(words)`: groups ordered by first appearance, words in input order, repeats kept as separate entries, empty string valid. Up to 2×10^5 words of ≤ 12 letters; key each word once.
`group_anagrams(["ab","ba","ab"])` → `[["ab","ba","ab"]]`.

**[Search a Sorted Grid](https://www.tradermath.org/coding/problems/sorted-grid-search)** — `search_sorted_grid(grid, target)`: rows and columns non-decreasing; empty grid or empty rows contain nothing. O(R+C) staircase search from a corner; R, C ≤ 2000, many queries.

**[Cheapest Path Down a Grid](https://www.tradermath.org/coding/problems/cheapest-descent-path)** — `min_descent_cost(grid)`: start anywhere in the top row, move down to column c−1, c or c+1, end on the bottom row; cost is the sum of visited cells (may be negative). Row-by-row DP; R, C ≤ 500.
Example grids → `7` and `-13`.

**[Cheapest Way Across the Pond](https://www.tradermath.org/coding/problems/min-cost-lily-pads)** — `min_crossing_cost(costs)`: jumps of 1 or 2 positions from the near bank (before pad 0) to the far bank (after pad n−1); pay for pads landed on; banks free. No pads or one pad → 0. Iterative DP (recursion exceeds Python's depth limit at n = 10^5).
`min_crossing_cost([10,15,20])` → `15`.

### Quant Python

**[Hitting a Total](https://www.tradermath.org/coding/problems/dice-hitting-a-total)** (QD50 #4) — `probability_hits_total(n)`: probability a running total of fair-die rolls ever equals n, `round(p, 6)`, 1 ≤ n ≤ 200,000. `p[0]=1`, `p[t]=Σ p[t−d]/6` for d = 1..6 with t ≥ d; linear time. The statement asks you to notice large n: p tends to 2/7 ≈ 0.285714 (one over the mean roll, 3.5).
`[probability_hits_total(n) for n in (1,2,7)]` → `[0.166667, 0.194444, 0.253604]`.

**[Reservoir Sampling Stream](https://www.tradermath.org/coding/problems/reservoir-sampling-stream)** (QD50 #24) — `reservoir_sample(stream, k, seed)`, Algorithm R prescribed exactly: `rng = random.Random(seed)`; first k items appended with no draws; for i ≥ k draw `j = rng.randrange(i + 1)` and replace `reservoir[j]` if `j < k`; return in slot order. `k ≥ 1`; fewer than k items returns them all; the stream may be a one-shot generator (no `len`, `list`, or second pass).
`reservoir_sample(range(10), 3, 42)` → `[4, 1, 9]`.

**[PnL From a Trade Blotter](https://www.tradermath.org/coding/problems/pnl-from-trade-blotter)** (QD50 #20) — `realized_pnl(trades)` over `{"symbol","side":"B"|"S","qty":int,"price":float}` in execution order, average-cost accounting per symbol. Opening/extending blends `avg = (avg*|pos| + price*|q|)/(|pos|+|q|)`; closing realizes `(price−avg)*closed`, sign of the closed position, leaving avg unchanged; flipping opens the excess at the trade price. Return sorted `(symbol, round(pnl, 2))`, including zero-P&L symbols. Never reorder a symbol's trades.
Short 50@80, buy 80@78, sell 30@77, plus NG → `[("CL",70.0),("NG",0.0)]`.

**[Rank a Factor Cross-Sectionally](https://www.tradermath.org/coding/problems/cross-sectional-rank)** — `rank_cross_section(rows)` over `(symbol, date, value|None)`: within each date only, dense rank descending (largest = 1; ties share; next value takes the next rank); `None` excluded. Return `(date, symbol, rank)` sorted by date then symbol. Ranking the whole panel at once leaks other days.
`[("A",1,5),("B",1,5),("C",1,1)]` → `[(1,"A",1),(1,"B",1),(1,"C",2)]`.

**[Cost of Crossing the Spread](https://www.tradermath.org/coding/problems/spread-crossing-cost)** — `crossing_cost(fills)` over `(symbol, side, qty, price, mid2)` with `mid2` = twice the mid. Cost per unit in half-ticks: buy `2*price − mid2`, sell `mid2 − 2*price`; times qty; negative is price improvement. Return sorted `(symbol, total)`. Integers only; never divide by two.
`[("ES","B",10,5000,9998),("ES","S",10,5000,10002)]` → `[("ES",40)]`.

**[Max Drawdown and Recovery](https://www.tradermath.org/coding/problems/drawdown-and-recovery)** — `max_drawdown(equity)` → `(depth, peak_index, trough_index, recovery_index)`. Depth = max running-peak-minus-value; recovery = first index after the trough with value ≥ peak, else −1. No fall or empty → `(0,−1,−1,−1)`. Ties: earliest trough; repeated peak value uses its first index. One pass; values may be negative.
`max_drawdown([100,120,90,130])` → `(30,1,2,3)`; `max_drawdown([100,90,80,70])` → `(30,0,3,−1)`.

**[Chunk a Parent Order](https://www.tradermath.org/coding/problems/order-chunking-schedule)** — `chunk_order(total, weights)` by largest remainder: floor `total*w_i // W`, then give leftover lots to the largest fractional parts, compared exactly as `(total*w_i) % W`, earlier bucket wins ties. Must sum to total. Empty or all-zero weights → zeros (no division by zero); zero weight → 0.
`chunk_order(10, [1,1,1,1])` → `[3,3,2,2]`.

**[A Paper Sharpe After Costs](https://www.tradermath.org/coding/problems/cost-adjusted-backtest)** — `net_backtest(returns_bp, positions, cost_bp)` → `(gross, cost, net, turnover)`, all integers. Position at close t−1 earns return t (day 0 earns nothing); starts flat; turnover `Σ|p_t − p_{t−1}|` with `p_{−1}=0`; cost = turnover × cost_bp. Pairing `p_t` with `r_t` is the lookahead bug the hidden tests catch. Empty → `(0,0,0,0)`.
`net_backtest([5,20,-30,40], [1,-1,1,0], 5)` → `(90,30,60,6)`.

**[OLS From Scratch](https://www.tradermath.org/coding/problems/ols-from-scratch)** — `ols_fit(X, y)` with numpy, intercept added: X rows without an intercept column (or a flat list for one feature). Return `(coeffs, r2)`, coefficients intercept-first, each `round(float(x), 4)`. **Constant y defines R² = 1.0.** Collinear columns allowed: use `numpy.linalg.lstsq` (minimum-norm), not an inverse.
`ols_fit([[1,2],[2,1],[3,4],[4,3]], [10,11,20,21])` → `([3.0,3.0,2.0], 1.0)`.

**[A Matrix Class](https://www.tradermath.org/coding/problems/matrix-class)** — class `Matrix(rows)` without numpy: stores a copy; `matmul(other)` (new Matrix, `ValueError` on inner-dimension mismatch), `transpose()` (new Matrix), `trace()` (`ValueError` if not square), `tolist()`. Calls chain; a hidden test multiplies 100×100 matrices.
`Matrix([[1,2],[3,4]]).matmul(Matrix([[5],[6]])).tolist()` → `[[17],[39]]`.

**[Expected Stopping Time of a Random Walk, by Simulation](https://www.tradermath.org/coding/problems/random-walk-stopping-time)** — `expected_exit_time(up, down, p_bp, n_paths, seed)` → `(mean_exit_time, prob_exit_up)`, rounded to 4. Exact draw order is prescribed: `rng = numpy.random.default_rng(seed)`; while paths are live, draw `rng.random((m, up+down)) < p` for the m live paths in index order, cumulative-sum onto each level, stop each path at its first boundary hit, carry survivors. Vectorize over paths, loop over blocks.
`expected_exit_time(3, 2, 5000, 20000, 1)` → `(5.9588, 0.4023)` (closed form: 6 steps, 2/5).

### Machine Learning

**[ROC AUC from Scores](https://www.tradermath.org/coding/problems/roc-auc-from-scores)** — `roc_auc(scores, labels)`: P(random positive outscores random negative), ties count ½; `round(float(x), 4)`; no positives or no negatives → `None`. n up to 200,000 with many ties: O(n log n) via average ranks.
`roc_auc([0.5,0.5,0.2,0.8], [1,0,0,1])` → `0.875`.

**[K-Fold and Forward Splits](https://www.tradermath.org/coding/problems/k-fold-split)** — `kfold_splits(n, k, mode)`, never shuffling: k contiguous blocks of `n//k`, the first `n%k` one larger. `"standard"`: test = each block, train = all other indices (k splits). `"forward"`: for every block after the first, train = all indices before it (k−1 splits). `ValueError` if k < 2, k > n, or a bad mode.
`kfold_splits(7, 3, "forward")` → `[([0,1,2],[3,4]), ([0,1,2,3,4],[5,6])]`.

## Premium Python-supported index (132)

Generated from the catalogue snapshot. Titles only: **no statement, API or example is known for these.** Quant Dev 50 members are marked.

### Order Books (13)

- [Price-Time Priority Book](https://www.tradermath.org/coding/problems/price-time-priority-book) — QD50 #26
- [Cancel/Replace Storm](https://www.tradermath.org/coding/problems/cancel-replace-storm) — QD50 #27
- [Iceberg Orders](https://www.tradermath.org/coding/problems/iceberg-orders) — QD50 #28
- [Auction Clearing Engine](https://www.tradermath.org/coding/problems/auction-clearing-engine) — QD50 #31
- [Pre-Trade Limit Checks](https://www.tradermath.org/coding/problems/position-limit-checker)
- [Book Imbalance Signal](https://www.tradermath.org/coding/problems/book-imbalance-signal)
- [Stop Order Triggers](https://www.tradermath.org/coding/problems/stop-order-triggers)
- [Pro-Rata Fill Allocation](https://www.tradermath.org/coding/problems/pro-rata-allocation)
- [Opening Auction Cross](https://www.tradermath.org/coding/problems/opening-auction-cross)
- [Self-Trade Prevention](https://www.tradermath.org/coding/problems/self-trade-prevention)
- [Snapshot Plus Increments](https://www.tradermath.org/coding/problems/book-snapshot-diff)
- [Order Interval Cancellation](https://www.tradermath.org/coding/problems/order-interval-cancel)
- [Route Across Venues](https://www.tradermath.org/coding/problems/smart-order-router)

### Data Structures (12)

- [LFU Cache Variant](https://www.tradermath.org/coding/problems/lfu-cache) — QD50 #9
- [Hand-Rolled Hash Map](https://www.tradermath.org/coding/problems/hand-rolled-hash-map) — QD50 #7
- [Binary Heap With Decrease-Key](https://www.tradermath.org/coding/problems/binary-heap-decrease-key) — QD50 #8
- [Open-Addressing Hash Map](https://www.tradermath.org/coding/problems/open-addressing-map)
- [Block-Based Deque](https://www.tradermath.org/coding/problems/deque-from-blocks)
- [Trailing Volume Tracker](https://www.tradermath.org/coding/problems/trailing-volume-tracker)
- [Queue With a Running Mean](https://www.tradermath.org/coding/problems/queue-with-running-mean)
- [Merge k Sorted Streams](https://www.tradermath.org/coding/problems/k-way-stream-merge)
- [Displayed Nodes in a Tree View](https://www.tradermath.org/coding/problems/displayed-tree-nodes)
- [LRU Cache With Expiry](https://www.tradermath.org/coding/problems/lru-cache-with-ttl)
- [Ticker Autocomplete](https://www.tradermath.org/coding/problems/ticker-autocomplete)
- [Running VWAP With Sequence Numbers](https://www.tradermath.org/coding/problems/sequenced-weighted-average)

### Parsing & Data (2)

- [Execution Log Replay](https://www.tradermath.org/coding/problems/execution-log-replay) — QD50 #11
- [Dedup and Repair Feed](https://www.tradermath.org/coding/problems/dedup-and-repair-feed) — QD50 #12

### Intervals & Scheduling (4)

- [Max Concurrent Orders](https://www.tradermath.org/coding/problems/max-concurrent-orders) — QD50 #14
- [Meeting-Room Exchanges](https://www.tradermath.org/coding/problems/meeting-room-exchanges)
- [Round Robin With Quanta](https://www.tradermath.org/coding/problems/round-robin-quantum)
- [Priority Scheduling With Aging](https://www.tradermath.org/coding/problems/priority-aging-scheduler)

### Algorithms (24)

- [K-Deletion Smallest String](https://www.tradermath.org/coding/problems/k-deletion-smallest-string) — QD50 #16
- [Weighted Inversion Count](https://www.tradermath.org/coding/problems/weighted-inversion-count) — QD50 #18
- [Tree Camera Cover](https://www.tradermath.org/coding/problems/tree-camera-cover) — QD50 #19
- [BFS Meets Binary Search](https://www.tradermath.org/coding/problems/bfs-meets-binary-search) — QD50 #17
- [Running Median of a Price Stream](https://www.tradermath.org/coding/problems/streaming-median)
- [Rolling Maximum Over a Window](https://www.tradermath.org/coding/problems/sliding-window-maximum)
- [Median of Two Sorted Arrays](https://www.tradermath.org/coding/problems/median-of-two-sorted-arrays)
- [Container Grouping + Binary Search](https://www.tradermath.org/coding/problems/container-grouping-search)
- [Two-Player Card Game Score](https://www.tradermath.org/coding/problems/two-player-card-score)
- [In-Memory Key-Value Store](https://www.tradermath.org/coding/problems/in-memory-kv-store)
- [Mock Transactional Bank](https://www.tradermath.org/coding/problems/mock-transactional-bank)
- [Web-Request Throttler](https://www.tradermath.org/coding/problems/web-request-throttler)
- [Fewest Edits So No Two Neighbours Match](https://www.tradermath.org/coding/problems/no-adjacent-repeats)
- [Depth of an n-ary Tree Without Recursion](https://www.tradermath.org/coding/problems/tree-depth-iterative)
- [Size Times the Lowest Taste](https://www.tradermath.org/coding/problems/size-times-lowest-taste)
- [Small Towns on a Tree Path](https://www.tradermath.org/coding/problems/tree-path-population-count)
- [Two Rate Limits at Once](https://www.tradermath.org/coding/problems/dual-window-rate-limit)
- [Cheapest Capable Model Sets](https://www.tradermath.org/coding/problems/capable-model-sets)
- [Square Root to d Decimal Places](https://www.tradermath.org/coding/problems/square-root-to-precision)
- [Fancy Numbers in Base 4](https://www.tradermath.org/coding/problems/base-four-fancy-numbers)
- [Count the Digits 0, 1 and 4](https://www.tradermath.org/coding/problems/count-digits-zero-one-four)
- [Find an Arbitrage Cycle](https://www.tradermath.org/coding/problems/currency-arbitrage-cycle)
- [Count Order Size Sequences](https://www.tradermath.org/coding/problems/order-size-sequences)
- [Shortest Substring With k Ones](https://www.tradermath.org/coding/problems/shortest-substring-k-ones)

### OOP Design (7)

- [Order Management System](https://www.tradermath.org/coding/problems/order-management-system) — QD50 #30
- [Swap a Strategy at Runtime](https://www.tradermath.org/coding/problems/strategy-swap-at-runtime)
- [Observer on a Market-Data Bus](https://www.tradermath.org/coding/problems/observer-market-data)
- [Stack Risk Checks as Decorators](https://www.tradermath.org/coding/problems/decorator-risk-checks)
- [Fix the Position Book](https://www.tradermath.org/coding/problems/fix-the-position-book)
- [Transaction Approval System](https://www.tradermath.org/coding/problems/transaction-approval-system)
- [Connect Four in n Dimensions](https://www.tradermath.org/coding/problems/n-dimensional-connect-four)

### Quant Python (47)

- [Monte Carlo Option Pricer](https://www.tradermath.org/coding/problems/monte-carlo-option-pricer) — QD50 #23
- [Rolling-Window Signal](https://www.tradermath.org/coding/problems/rolling-window-signal) — QD50 #21
- [Vectorize This Loop](https://www.tradermath.org/coding/problems/vectorize-this-loop) — QD50 #22
- [Tick Bars From a Trade Feed](https://www.tradermath.org/coding/problems/tick-bars-from-trades)
- [Prevailing Quote at Trade Time](https://www.tradermath.org/coding/problems/prevailing-quote-join)
- [Back-Adjust for Splits](https://www.tradermath.org/coding/problems/corporate-action-adjust)
- [Point-in-Time Universe Size](https://www.tradermath.org/coding/problems/point-in-time-universe)
- [Scrub a Returns Panel](https://www.tradermath.org/coding/problems/scrub-returns-panel)
- [Kelly Sizing With a Cap](https://www.tradermath.org/coding/problems/kelly-bet-sizing)
- [Triangular Arbitrage Scan](https://www.tradermath.org/coding/problems/triangular-arb-scan)
- [Skew a Quote by Inventory](https://www.tradermath.org/coding/problems/inventory-skew-quote)
- [The Variance Signature Plot](https://www.tradermath.org/coding/problems/sampling-frequency-vol)
- [Range Against Close-to-Close](https://www.tradermath.org/coding/problems/range-vs-close-vol)
- [Attribute a Hedged P&L](https://www.tradermath.org/coding/problems/delta-hedge-attribution)
- [Dependent but Uncorrelated](https://www.tradermath.org/coding/problems/dependent-uncorrelated)
- [Invert a Monotone Pricer](https://www.tradermath.org/coding/problems/invert-monotone-pricer)
- [Barrier Option by Monte Carlo](https://www.tradermath.org/coding/problems/barrier-option-mc)
- [MLE From Arrival Times](https://www.tradermath.org/coding/problems/mle-exponential-arrivals)
- [Simulate the Expected Maximum](https://www.tradermath.org/coding/problems/simulate-expected-maximum)
- [Bootstrap Confidence Interval](https://www.tradermath.org/coding/problems/bootstrap-confidence-interval)
- [Summarise an Arbitrary Dataset](https://www.tradermath.org/coding/problems/dataset-summary-stats)
- [Outer Join With Zero Fill](https://www.tradermath.org/coding/problems/zero-fill-outer-join)
- [Forward Return Labels](https://www.tradermath.org/coding/problems/forward-return-labels)
- [The Autocorrelation Function](https://www.tradermath.org/coding/problems/autocorrelation-function)
- [Sample Weights From Overlap](https://www.tradermath.org/coding/problems/overlap-sample-weights)
- [Purged Cross-Validation Splitter](https://www.tradermath.org/coding/problems/purged-cv-splitter)
- [Walk-Forward Backtest Loop](https://www.tradermath.org/coding/problems/walk-forward-backtest)
- [The Probabilistic Sharpe Ratio](https://www.tradermath.org/coding/problems/probabilistic-sharpe)
- [Fix the Rolling VWAP](https://www.tradermath.org/coding/problems/fix-the-rolling-vwap)
- [Top Symbols by Day in SQL](https://www.tradermath.org/coding/problems/sql-top-symbols-by-day)
- [Rolling Mean and Variance in O(1)](https://www.tradermath.org/coding/problems/rolling-stats-in-constant-time)
- [The First Principal Component of Returns](https://www.tradermath.org/coding/problems/principal-component-of-returns)
- [Stationary Distribution of a Markov Chain](https://www.tradermath.org/coding/problems/markov-stationary-distribution)
- [Mixture of Gaussians: Density and Moments](https://www.tradermath.org/coding/problems/gaussian-mixture-moments)
- [The Deflated Sharpe Ratio](https://www.tradermath.org/coding/problems/deflated-sharpe-ratio)
- [An Engle-Granger Pairs Spread](https://www.tradermath.org/coding/problems/cointegration-pairs-spread)
- [Survivorship Bias, Measured](https://www.tradermath.org/coding/problems/survivorship-bias-universe)
- [A Kalman Filter for a Time-Varying Beta](https://www.tradermath.org/coding/problems/kalman-beta)
- [EWMA Covariance with a Shrinkage Target](https://www.tradermath.org/coding/problems/ewma-covariance-shrinkage)
- [Minimum-Variance Weights, Long Only](https://www.tradermath.org/coding/problems/min-variance-long-only)
- [A Dickey-Fuller Statistic by Hand](https://www.tradermath.org/coding/problems/adf-test-statistic)
- [Alpha Decay: Information Coefficient by Horizon](https://www.tradermath.org/coding/problems/alpha-decay-curve)
- [The n Largest Drawdowns](https://www.tradermath.org/coding/problems/n-largest-drawdowns)
- [Logins From Two Countries in SQL](https://www.tradermath.org/coding/problems/sql-multi-country-logins)
- [Participation-Rate Child Orders](https://www.tradermath.org/coding/problems/participation-rate-execution)
- [Largest Market Share and Its Imbalance](https://www.tradermath.org/coding/problems/market-share-imbalance)
- [Customer Directory in SQL](https://www.tradermath.org/coding/problems/sql-customer-directory)

### Networking & Protocols (6)

- [Percentiles From a Latency Stream](https://www.tradermath.org/coding/problems/latency-histogram)
- [Session Heartbeat Timeouts](https://www.tradermath.org/coding/problems/heartbeat-timeout)
- [Arbitrate the A and B Feeds](https://www.tradermath.org/coding/problems/arbitrate-ab-feeds)
- [Validate and Replay a Capture](https://www.tradermath.org/coding/problems/checksum-and-replay)
- [Decode a Binary Message](https://www.tradermath.org/coding/problems/sbe-decoder)
- [Reframe a TCP Byte Stream](https://www.tradermath.org/coding/problems/length-prefixed-framing)

### OS & Memory (7)

- [Walk a Page Table](https://www.tradermath.org/coding/problems/virtual-address-translate)
- [TLB Hits and Misses](https://www.tradermath.org/coding/problems/tlb-hit-simulator)
- [LRU Set-Associative Cache](https://www.tradermath.org/coding/problems/cache-line-eviction)
- [Count False Sharing](https://www.tradermath.org/coding/problems/false-sharing-count)
- [Copy-on-Write Page Counts](https://www.tradermath.org/coding/problems/copy-on-write-pages)
- [NUMA Placement Cost](https://www.tradermath.org/coding/problems/numa-placement-cost)
- [Batch the Syscalls](https://www.tradermath.org/coding/problems/syscall-batching)

### Concurrency (1)

- [Deadlock in a Wait-For Graph](https://www.tradermath.org/coding/problems/deadlock-detect-graph)

### Machine Learning (9)

- [Regression by Gradient Descent](https://www.tradermath.org/coding/problems/gradient-descent-regression)
- [Logistic Regression from Scratch](https://www.tradermath.org/coding/problems/logistic-regression-from-scratch)
- [The Ridge Regression Path](https://www.tradermath.org/coding/problems/ridge-regression-path)
- [A Calibration Table for Predicted Probabilities](https://www.tradermath.org/coding/problems/calibration-table)
- [The Best Split for a Regression Tree](https://www.tradermath.org/coding/problems/best-tree-split)
- [Gradient Boosting with Stumps](https://www.tradermath.org/coding/problems/boosted-stumps)
- [Permutation Feature Importance](https://www.tradermath.org/coding/problems/permutation-importance)
- [K-Means from Scratch](https://www.tradermath.org/coding/problems/k-means-from-scratch)
- [K-Nearest Neighbours from Scratch](https://www.tradermath.org/coding/problems/knn-from-scratch)
