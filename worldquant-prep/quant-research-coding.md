# CSES Algorithms and Quant-Research Coding Companion

[Guide index](README.md) · [Local reference solutions](week-05-coding.md) · [CSES study plan](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/worldquant_study_plan.md)

The companion repository has fourteen WorldQuant-labeled problem analyses, algorithm-pattern guides, and system-design exercises. Keep their full statements and implementations there; use this chapter to connect them to the engineering roadmap. A directory label or historical candidate report does not establish that a problem will appear in your interview.

**Status:** curated practice map and additional reasoning. The local documentation harness tests the examples in the six weekly guides; it does **not** execute or certify the linked CSES implementations. The analyses were inspected to match problem contracts and routes, not exhaustively audited.

## 1. Choose practice by invariant, not by company tag

At a 10-hour weekly budget, choose 2–3 full problems per week, including any timed mixed set. Spend the remaining coding time on counterexamples, complexity, and spaced recall. A two-problem set is two of those problems, not an extra session added on top.

For a new pattern, first solve untimed and build a brute-force oracle. For a known pattern, spend about 5 minutes clarifying contracts/invariants, 20–25 implementing, and the remainder testing/explaining. A 45-minute two-medium mock is optional speed practice after correctness is reliable; “solve any medium in 20 minutes” is not a realistic universal readiness criterion.

## 2. All fourteen companion analyses

Links use the repository's actual file names, which sometimes differ from site permalinks.

| Analysis | Invariant/technique | Contract or counterexample to explain | Platform connection |
|---|---|---|---|
| [Counting pairs](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/counting_pairs.md) | Sort + two pointers for absolute difference ≤ k | Count index pairs, including duplicates; exact difference is a different problem | Threshold comparisons and batch oracles |
| [Degree of an array](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/degree_of_an_array.md) | Frequency plus first/last positions | Among maximum-frequency values, minimize covering span | Compact keyed summaries |
| [Sliding-window minimum](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/sliding_window_minimum.md) | Monotonic deque of candidate indices | Expire by index, not value; repeated minima need a stated tie policy | Ordered-stream bounded state |
| [Maximum of sliding-window minimums](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/maximum_of_sliding_window_minimums_analysis.md) | Same deque, running maximum over fixed-k results | This is for one given window size, not the harder all-window-sizes problem | Compose aggregates without retaining every result |
| [Rolling rank](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/rolling_rank_in_a_sliding_window.md) | Ordered multiset / compressed Fenwick counts | Min rank = 1 + strictly smaller count; list insertion remains O(k) | Dynamic distribution summaries |
| [Top-k portfolio with stability constraint](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/top_k_portfolio_selection_with_stability_constraint.md) | Exchange worst holdings for best outsiders | At most t replacements; make only positive-gain swaps under additive scores | Explain the optimization model's limits |
| [Cross-sectional rank transform](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/cross_sectional_rank_transform.md) | Sort valid values and group equal values | Average/min/max/dense ranks differ; missing and singleton policies | Date-level factor transforms |
| [Rolling information coefficient](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/rolling_information_coefficient_at_scale.md) | Per-date correlation then rolling aggregation | Pooled correlation and mean daily IC are not interchangeable | Research metric definition and leakage |
| [Longest consecutive-increasing grid path](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/longest_consecutive_increasing_path_in_a_grid.md) | DAG dynamic programming | Adjacent value must be exactly +1, not merely greater; recursion depth | Dependencies and critical-path reasoning |
| [Three-way equal-value binary partition](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/three_way_equal_value_partition.md) | Count ones, then match significant bit patterns | Equal one counts alone are insufficient; leading/trailing zeros differ | Representation-sensitive contracts |
| [Online EWMA mean and variance](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/online_ewma_mean_and_variance.md) | Recursive weighted mean/central moment | Initialization, alpha, gaps, and bias correction affect equivalence | Online statistics with O(1) update state |
| [Rolling correlation with missing values](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/rolling_correlation_with_missing_values.md) | Add/remove paired observations | Same validity mask for every accumulator; constant windows undefined | Stable rolling numerical computation |
| [Minimum swaps to sort by popularity](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/minimum_swaps_to_sort_by_popularity.md) | Permutation cycle decomposition | L−1 swaps is exact for a fixed distinct-value target; duplicates change it | Identity versus equal-valued representations |
| [Biological Hazards](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/biological_hazards.md) | Monotone left boundary; count valid intervals | At right endpoint r, starts must be after all active forbidden-pair lower bounds | Constraint sweep, **not** a knapsack/DP exercise |

Useful pattern references: [decision map](https://github.com/phuongdinh1411/cses-analyses/blob/main/pattern/DecisionMap.md), [sliding windows](https://github.com/phuongdinh1411/cses-analyses/blob/main/pattern/SlidingWindow.md), [heaps](https://github.com/phuongdinh1411/cses-analyses/blob/main/pattern/Heap.md), [graphs](https://github.com/phuongdinh1411/cses-analyses/blob/main/pattern/Graph.md), [DP](https://github.com/phuongdinh1411/cses-analyses/blob/main/pattern/DP.md), [Fenwick trees](https://github.com/phuongdinh1411/cses-analyses/blob/main/pattern/FenwickTree.md), and [segment trees](https://github.com/phuongdinh1411/cses-analyses/blob/main/pattern/SegmentTree.md).

## 3. Rolling windows: ordering and state size

A deque can evict old observations cheaply only when the eviction key advances monotonically. For event-time windows, reorder before eviction or choose a state structure that tolerates late inserts/corrections. [Week 5 VWAP](week-05-coding.md#3-time-window-vwap-and-out-of-order-events) explicitly distinguishes a finite oracle from a live bounded consumer.

A monotonic deque stores only candidates that can still become the minimum. An incoming smaller value makes older larger candidates irrelevant; each index enters and leaves at most once, so maintenance is amortized O(1) per observation. Candidate memory is O(k) for a fixed-count window, but collecting n output values adds O(n) output storage.

For rolling rank, `bisect_left` finds a position in O(log k), but insertion/deletion in a Python list shifts elements and costs O(k). A coordinate-compressed Fenwick tree supports count updates and prefix counts in O(log U), where U is the distinct-value universe. Offline compression needs the universe in advance; it is not automatically a solution for arbitrary unseen live values. Memory includes the O(U) tree and any O(k) eviction buffer.

## 4. Correlation and missing values: specify the statistic

For a window, include a pair only when both x and y satisfy the chosen validity policy. Non-NaN is not the same as finite; decide whether infinity is rejected. Maintain count n and sums Sx, Sy, Sxx, Syy, Sxy over **the same paired population**:

```text
Cxy = Sxy − Sx·Sy/n
Cxx = Sxx − Sx²/n
Cyy = Syy − Sy²/n
rho = Cxy / sqrt(Cxx·Cyy)
```

Return an explicitly undefined result if too few pairs remain or either series has zero variance. Do not turn undefined correlation into zero silently. Independently dropping missing x and missing y destroys pair alignment.

Large offsets with tiny variation can make raw-square subtraction catastrophic. Centered accumulators, compensated sums, stable add/remove moment algorithms, and periodic rebuilding are alternatives to compare. Rebuilding every R updates costs O(k/R) amortized extra work per update; state still includes an eviction buffer. Clamping rho to [−1, 1] can handle tiny rounding excursions, but it cannot repair a fundamentally wrong variance computation.

**Proposed oracle:** use small windows and an independent two-pass centered computation (and high precision for difficult cases). Test identical sequences, negative correlation, constants, all-missing windows, alternating masks, large offsets, and long-running drift. Record absolute/relative error; exact float equality is not the acceptance criterion.

## 5. Information coefficient: daily versus pooled

A common research definition is the cross-sectional correlation between a signal and a future return across instruments **at one date**. A rolling mean aggregates those date-level ICs; it needs an explicit minimum-valid-date policy.

Pooling all instrument/date pairs into one correlation defines a different statistic: it mixes within-date and between-date effects and weights dates differently. A hand-checkable counterexample is two dates whose signals are `[1, 2]` on each date, with returns `[1, 2]` and `[2, 1]`. Their daily correlations are +1 and −1, averaging to 0. Now add 100 to both signals and returns on the second date: daily correlations remain +1/−1, but the pooled correlation is dominated by the between-date offset and is near +1.

For Spearman IC, rank each date's signal and return within the chosen common eligible population, then correlate ranks. Define ties, missing values, minimum sample count, universe membership, and forward-return horizon. A rank computed using a later survivor universe is still leakage, even if the ranking code is correct.

Joining future returns as evaluation labels is expected; using those returns, later corrections, or future universe membership in the signal computation is not. Pin release identities and [availability semantics](week-03-ingestion-correctness.md), and separate train/validation/test periods with a horizon-aware leakage policy.

## 6. EWMA and cross-sectional ranking contracts

For recursive EWMA initialized with mean = first observation and variance = 0:

```text
delta = x − mean_old
mean_new = mean_old + alpha·delta
variance_new = (1−alpha)·(variance_old + alpha·delta²)
```

This maintains a recursively weighted central moment, not automatically an unbiased sample variance or every library's `ewm` result. `adjust`, bias correction, missing-value handling, and initialization matter. Finite 0 < alpha < 1 is the companion exercise's contract. A live tracker keeps O(1) state; an implementation that returns all means/variances uses O(n) output space.

Fixed alpha weights observations, not elapsed seconds. For irregular timestamps, a decay such as `alpha(dt) = 1 − exp(−dt/tau)` may fit a continuous-time model, but define what gaps and missing observations mean before selecting it. Check the recurrence against explicit weights on a tiny sequence, then test constants and abrupt jumps.

For a cross-sectional rank, `[10, 10, 30]` has min ranks `[1, 1, 3]`, max `[2, 2, 3]`, average `[1.5, 1.5, 3]`, and dense `[1, 1, 2]`. A percentile denominator based on valid count is not the same as one based on distinct count. Singleton/all-equal/missing populations need explicit policies; do not claim every convention spans [−1, 1] or produces zero mean. For example, mapping average ranks with `2·(rank−1)/(m−1)−1` yields a centered valid population when m > 1, whereas min/dense ranks need not.

## 7. Portfolio stability is a simplified optimization

Under additive per-asset scores, equal-sized holdings, and an at-most-t replacement limit, exchanging the best outsiders for the worst holdings while gains remain positive is optimal by an exchange argument. Negative gains need not be taken: the constraint is **at most**, not exactly, t replacements.

It is not a full portfolio optimizer. Correlated risk, weights, sector caps, liquidity, nonlinear transaction costs, and market impact can invalidate that greedy argument. A turnover cap is not automatically the same as a cost penalty. Test tiny cases by exhaustive enumeration of all admissible subsets, including t = 0, k = n, ties, negative scores, and invalid indices.

## 8. Connect coding to design and leadership

Use the companion [data pipeline](https://github.com/phuongdinh1411/cses-analyses/blob/main/system_design/design-data-pipeline.md), [message queue](https://github.com/phuongdinh1411/cses-analyses/blob/main/system_design/design-message-queue.md), [object storage](https://github.com/phuongdinh1411/cses-analyses/blob/main/system_design/design-s3-object-storage.md), and [observability](https://github.com/phuongdinh1411/cses-analyses/blob/main/system_design/design-observability-platform.md) prompts as interview scaffolds. Add the deeper temporal, resource, and publication guarantees from Weeks 1–4 rather than assuming a generic diagram proves them.

Keep a shared mistake/evidence log:

| Date | Route/week | Exercise or design | Contract missed | Failing counterexample | Fix and retest | Measured evidence / next review |
|---|---|---|---|---|---|---|
| | | | | | | |

A good review can explain the invariant without the code, demonstrate a counterexample, defend actual complexity including retained output/state, and connect one algorithm assumption to a production failure. Use [Week 6](week-06-leadership.md) to distinguish a completed local exercise from genuine production ownership.
