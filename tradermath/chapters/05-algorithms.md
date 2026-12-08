# Chapter 5 — Algorithms Under a Complexity Bound

Original teaching material for the topics in Section 5 of the course outline (lessons 15–20). It isn't the course's text.

Reference code is in [`../ch05_algorithms.py`](../ch05_algorithms.py) and tests in [`../tests/test_ch05.py`](../tests/test_ch05.py). Every function is checked against brute force on hundreds of random small inputs.

```bash
uv run python -m unittest tests.test_ch05 -v
```

---

## 1. Reading the constraints (lesson 15)

Constraints tell you the *intended* complexity. Pure Python does roughly 10⁷ simple operations per second, so a 1–2 s limit allows ~10⁷–10⁸ basic steps.

| n | Feasible complexity | Typical technique |
|---|---|---|
| ≤ 10 | O(n!) | permutations, backtracking |
| ≤ 20–25 | O(2ⁿ · n) | subsets, bitmask DP, meet-in-the-middle (n ≤ 40) |
| ≤ 300–500 | O(n³) | interval DP, Floyd–Warshall |
| ≤ 3·10³–10⁴ | O(n²) | pairwise DP, all pairs |
| ≤ 10⁵–10⁶ | O(n log n) or O(n) | sort, heap, two pointers, prefix sums, hashing, monotonic stack |
| ≥ 10⁹ (values) | O(log n) or O(√n) | binary search on the answer, math |

Read the constraints **as clues**:

- "values up to 10⁹" means you can't index an array by value, so use hashing or coordinate compression.
- "values ≥ 0" means two pointers / sliding window probably works. Negative values mean prefix sums + hash map.
- "queries up to 10⁵ on a static array" means precompute (prefix sums, sparse table).
- "return all pairs" means the output itself can be Θ(n²), so no algorithm is faster than that.

Remember that `20! ≈ 2.4·10¹⁸` (impossible) while `2²⁰ ≈ 10⁶` (easy). Mixing these up is a common mistake.

---

## 2. Windows, prefixes and monotonic stacks (lesson 16)

### Prefix sums

`P[i] = a[0] + … + a[i-1]`, so `sum(a[l:r]) = P[r] − P[l]`. That gives O(1) range sums after O(n) setup.

**Counting subarrays with sum = k** (`count_subarrays_with_sum`): as you scan, `prefix − k` must have been seen before. Count occurrences in a dict seeded with `{0: 1}`. It works with negatives. O(n) expected. Variants: sum divisible by k (key = `prefix % k`), equal 0s and 1s (map 0 → −1).

### Sliding window / two pointers

When every element is **non-negative**, growing the window never decreases the sum, so you can move `left` forward monotonically (`longest_window_sum_at_most`). Each index enters and leaves once: O(n). **With negatives this is wrong.** The reference raises rather than return a silently wrong answer.

Template:

```python
left = 0
for right, x in enumerate(a):
    add(x)
    while window_invalid():
        remove(a[left]); left += 1
    update_answer(left, right)
```

### Monotonic deque: sliding window max/min

Keep the indices of a **decreasing** run of values. A new value pops every smaller-or-equal value from the back, since they can never be the max again while the new one is in the window. Pop from the front when it slides out. Each index is pushed and popped once: O(n) (`sliding_window_max`). In trading terms, this is the rolling high/low over the last k ticks.

### Monotonic stack

- **Next greater element / stock span** (`stock_span`): pop while the top ≤ current. What's left on the stack is the previous greater element.
- **Largest rectangle in a histogram** (`largest_rectangle`): when a bar is popped, the current index is its right boundary and the new stack top is its left boundary. A sentinel 0 at the end flushes the stack.

The amortized argument (every element is pushed once and popped at most once, so O(n) total) is what you say out loud.

---

## 3. Intervals and sweep lines (lesson 17)

**Decide the endpoint convention first**, because every interval bug is an endpoint bug:

- **Closed** `[s, e]`: `[1,2]` and `[2,3]` touch, so they merge (`merge_intervals`).
- **Half-open** `[s, e)`: a meeting ending at 3 and one starting at 3 don't overlap (`max_concurrent`). Time ranges should almost always be half-open: durations add up and adjacent ranges don't double-count.

### Sweep line

Turn intervals into events: `(start, +1)` and `(end, −1)`. Sort them, with **ends before starts at equal times** for half-open intervals, then scan with a running count. O(n log n). It answers max concurrency, total covered length, and "the busiest time" questions.

### Room assignment (`assign_rooms`)

Process meetings by start time. A **busy heap** `(end, room)` frees rooms whose meeting has ended, and a **free heap** hands out the lowest-numbered free room, so the output is deterministic. The number of rooms used equals the max concurrency, and the tests verify both that and that no room is double-booked.

Trading uses: max concurrent open orders, session overlaps, consolidating trading halts, and "how many orders were live at time t" (sweep + binary search).

---

## 4. Graphs, trees and search (lesson 18)

| Problem | Algorithm | Cost |
|---|---|---|
| Fewest hops, unweighted | BFS | O(V + E) |
| Connectivity, cycle detection, components | DFS (iterative in Python!) or union-find | O(V + E) / ~O(α) |
| Dependency order | Topological sort (Kahn) | O(V + E), O(… log V) with a heap for a deterministic order |
| Weighted shortest path, w ≥ 0 | Dijkstra with a lazy heap | O((V + E) log V) |
| Negative weights / negative cycles | Bellman–Ford | O(V·E) |
| All pairs, small V | Floyd–Warshall | O(V³) |

### Currency arbitrage (the quant classic, `find_arbitrage`)

A rate `r(a→b)` gives units of b per unit of a. A cycle is profitable if the **product** of its rates is > 1. Take `w = −log r`. Then

  product > 1  ⇔  Σ log r > 0  ⇔  Σ w < 0,

so profit is a **negative cycle**, and Bellman–Ford finds one. Implementation notes:

- Start every node at distance 0 (equivalent to a virtual source connected to all nodes), so a cycle anywhere is found.
- If anything still relaxes on the V-th pass, there's a negative cycle. Walk `parent` back V times to make sure you're *inside* the cycle, then trace it.
- Use a small epsilon so float noise on a break-even loop isn't reported as profit.
- Real-world follow-ups: fees (multiply each rate by (1 − fee)), limited size at each rate, and the fact that the opportunity disappears before you can trade it.

### Topological sort (`topo_order`)

Kahn's algorithm: repeatedly emit nodes with in-degree 0. If some nodes are never emitted, there's a cycle. In trading systems this is how you start services in dependency order and how you detect **deadlocks**: a cycle in a "waits-for" graph.

---

## 5. Dynamic programming: the state you carry (lesson 19)

The recipe:

1. **State:** the minimum information about the past needed to decide the future.
2. **Transition:** how a state is built from smaller states.
3. **Base case and answer.**
4. **Order:** top-down (memoize with `functools.cache`) or bottom-up (a table). Then **compress** if each layer depends only on the previous one.

### Stock trading DPs (very common at these firms)

**At most k round trips** (`max_profit_k_trades`). The state for j = 1..k:
- `buy[j]` = the best cash after the j-th buy
- `sell[j]` = the best cash after the j-th sell

```
buy[j]  = max(buy[j],  sell[j-1] - p)
sell[j] = max(sell[j], buy[j] + p)
```

That's O(n·k). When k ≥ n/2 the limit never binds, so sum all the up-moves in O(n).

**Cooldown + fee** (`max_profit_cooldown`): three states, **hold**, **sold today** (cooldown tomorrow) and **free**. All three update simultaneously from yesterday's values, which is why the reference uses tuple assignment:

```
hold' = max(hold, free - p)
sold' = hold + p - fee
free' = max(free, sold)
```

### Others to know

- **LIS in O(n log n)** (`lis_length`): `tails[i]` = the smallest tail of an increasing subsequence of length i+1. Binary-search where each x goes.
- **Counting compositions** (`count_compositions`): the number of length-n sequences from an allowed set that sum to a target. The state is `(parts used, sum)`. Both dimensions are needed: `[3]` and `[1,1,1]` also sum to 3 but have the wrong length.
- **Probability DPs:** the chance a running sum of die rolls ever hits exactly t is `p[t] = (p[t−1] + … + p[t−6]) / 6` with `p[0] = 1`. It converges to 1/E[roll] = 2/7. Interviewers like to ask *why* (renewal theory: you land on a fraction 1/mean of the integers).
- Knapsack, edit distance, and interval DP (matrix chain, burst balloons).

---

## 6. Talking through complexity in a live round (lesson 20)

Say these explicitly:

- **What n is** (orders? price levels? events?), along with the time **and** space complexity.
- **Expected vs worst case:** dict/set operations are expected O(1), and the worst case is O(n).
- **Amortized:** list append, hash resize, monotonic stack (O(n) total, even though one step can pop many).
- **Hidden costs:** `a[1:]` copies (O(n)); `x in list` is O(n); `list.pop(0)` is O(n); `sorted` is O(n log n); string concatenation in a loop; `sum(window)` per step makes a window algorithm O(n·k); recursion depth.
- **Output size:** returning all pairs or all windows can dominate.
- **Python constants:** an O(n log n) solution in Python can still lose to an O(n) one by 10×. Mention vectorizing with NumPy when relevant.

A good phrase: *"This is O(n log n) time for the sort and O(n) extra space for the heap. The scan itself is O(n) amortized because each element is pushed and popped at most once."*

---

## Exercises

1. Sliding-window **median** in O(n log k) with two heaps and lazy deletion. Compare with `RollingMedian` (Chapter 6).
2. **Max profit with at most k trades** that also returns the trades (indices), not just the profit.
3. **Minimum number of platforms** given separate arrival and departure arrays. Sweep, then the two-pointer variant.
4. **Arbitrage with fees and capacities:** each edge has a fee and a max notional. Find the best cycle among those of length ≤ 4 (brute force is fine) and its executable profit.
5. **Count inversions** in O(n log n) with merge sort, and again with a Fenwick tree over compressed values. ("How unsorted is this tape?")
6. **Shortest path with at most k edges** (Bellman–Ford limited to k rounds), e.g. a route with a limited number of transfers.
7. **Subarray with max sum and length ≥ L** (prefix sums + running min).

## Mock interview (45 min)

"Given a price series and a fee, maximize profit with unlimited trades but at most one share held." (15 min) → "Now you must wait a day after selling." (10 min) → "Now at most k trades." (10 min) → "State the complexity of each version, and what happens if n = 10⁶ and k = 10⁵?" (unbounded-k shortcut, O(n·k) too slow, and the discussion of better methods).
