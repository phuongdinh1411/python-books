# Coding Exercises — Local Contracts and Solution Guides

[Guide index](README.md) · [Statistical reasoning](quant-research-coding.md) · [Tested reference implementations](week-05-coding.md) · [Practice log](interview-practice.md#progress-tracker)

These fourteen exercises are self-contained practice specifications; no other repository is required. Each solution guide gives an invariant, complexity, and an independent oracle to implement before optimizing.

**Status:** specifications and solution reasoning. Implementing and testing them is your coding work; the documentation harness executes only the weekly chapters' labeled examples. Do about two per week alongside the timed [first-round pattern reps](first-round-coding.md), not every exercise in one session. Scope/provenance notes are centralized in the [guide index](README.md) and [sources](SOURCES.md).

**How to work each exercise:** restate the contract and work the example by hand, write the oracle, implement the solution, then compare the two on random small inputs before claiming the complexity.

## 1. Counting pairs

**Contract:** given integer values and integer k ≥ 0, count unordered index pairs i < j with `abs(values[i] - values[j]) <= k`. Equal values at different indices count separately. Empty/singleton inputs return zero; reject negative k.

**Example:** `[1, 1, 3]`, k = 0 → 1 pair; k = 2 → 3 pairs.

**Solution:** sort a copy, then for each right index advance the left boundary until the difference is ≤ k. All indices from left through right−1 pair with right, contributing `right - left`. Sorting makes the boundary monotone; negative values do not invalidate it.

**Oracle/tests:** enumerate every i < j. Test duplicates, negatives, k = 0, huge k, and no matches. Do not accidentally solve exact-difference counting.

**Complexity:** O(n log n) including sorting, O(n) scan, O(n) storage for a sorted copy.

## 2. Degree of an array

**Contract:** return the length of the shortest contiguous subarray with the same degree as the full array. Degree is the maximum value frequency. Return zero for an empty array.

**Example:** `[1, 2, 2, 3, 1]` → 2, using the two adjacent 2s.

**Solution:** maintain count, first position, and latest position for each value. Among values whose count equals the full degree, minimize `last - first + 1`. Any qualifying subarray must cover every occurrence of at least one maximum-frequency value.

**Oracle/tests:** enumerate subarrays and recompute frequencies. Test all-equal, all-distinct, multiple degree winners, and winners with different spans.

**Complexity:** expected O(n) time with hash tables, O(u) state for u distinct values.

## 3. Sliding-window minimum

**Contract:** for n integers and 1 ≤ k ≤ n, return the minimum of each contiguous k-element window. Reject invalid k. Return n−k+1 values.

**Example:** `[4, 2, 3, 1]`, k = 2 → `[2, 2, 1]`.

**Solution:** store candidate indices in a deque with increasing values. Expire indices before the window's left endpoint. Before appending a new index, remove larger trailing candidates; removing equal values too keeps the newer tied candidate, which expires later. Both policies can work if expiration uses indices consistently.

**Oracle/tests:** call `min` on each slice. Test repeated minima, increasing/decreasing inputs, k = 1, and k = n.

**Complexity:** O(n) total maintenance because each index enters/leaves once; O(k) deque state plus O(n−k+1) returned output.

## 4. Maximum of sliding-window minimums

**Contract:** for one specified k, return the maximum among all k-window minima. This is not the separate problem of computing an answer for every possible window size.

**Example:** `[4, 2, 3, 1]`, k = 2 → 2.

**Solution:** run the preceding monotonic-deque algorithm and maintain one running maximum of produced minima. Initialize from the first actual minimum, not zero: all input values may be negative.

**Oracle/tests:** `max(min(window) for each window)`; include all-negative inputs and tied winning windows. Keep the same k validation as Exercise 3.

**Complexity:** O(n) time, O(k) state when intermediate minima are not collected.

## 5. Rolling rank

**Contract:** for each full k-element window, return the min rank of its newest element: 1 plus the number of strictly smaller values in that window. Ties share the smallest occupied rank. Reject invalid k.

**Example:** `[4, 2, 2, 5]`, k = 3 → `[1, 3]`.

**Solution:** start with a sorted-list multiset and a FIFO eviction buffer. Remove one occurrence of the expired value, insert the new value, then use `bisect_left` to count strictly smaller values. Explain why list insertion/deletion remains O(k) even though the binary search is O(log k).

For offline integer inputs, coordinate compression plus a Fenwick frequency tree supports updates and prefix counts in O(log u). The value universe must be known; arbitrary unseen live values require another structure or a rebuild policy.

**Oracle/tests:** count smaller values directly in every window. Test duplicates, negative values, k = 1, and unseen-value behavior if proposing a live API.

**Complexity:** sorted-list baseline O(nk) time and O(k) state; offline Fenwick approach O(n log n) preprocessing plus O(n log u) updates, O(u+k) state excluding stored input/output.

## 6. Top-k portfolio with a stability constraint

**Contract:** given n finite additive scores, a set H of k distinct valid holding indices, and a nonnegative integer t, choose exactly k indices maximizing total score while introducing at most t indices outside H. Return selected indices and score; define a deterministic tie policy.

**Example:** scores `[1, 2, 8, 7]`, H = `{0, 1}`, t = 1 → `{1, 2}`, total 10. With t = 2, choose `{2, 3}`, total 15.

**Solution:** sort holdings from worst to best and outsiders from best to worst. Pair them and exchange only while the gain is positive, stopping after at most `min(t, k, n-k)` swaps. This is optimal for independent additive scores by an exchange argument. A zero-gain exchange is optional under the chosen tie policy; a negative-gain exchange is never required by an at-most constraint.

**Oracle/tests:** enumerate all k-subsets for small n and filter by `len(selected - H) <= t`. Test t = 0, k = n, negative scores, ties, duplicate/invalid holding indices, and nonfinite scores.

**Complexity:** O(n log n) sorting, O(n) storage. Risk covariance, weights, sector constraints, and nonlinear costs invalidate this simplified model; see [the optimization boundary](quant-research-coding.md#7-portfolio-stability-is-a-simplified-optimization).

## 7. Cross-sectional rank transform

**Contract:** within one date, rank finite eligible values using average ties. Preserve positions of missing/ineligible values as undefined. For m > 1 valid observations, map rank r to `2*(r-1)/(m-1)-1`. Choose zero for a valid singleton; all-missing input produces all undefined values.

**Example:** `[10, 10, 30, None]` → `[-0.5, -0.5, 1.0, None]`.

**Solution:** sort valid `(value, original_index)` pairs, identify equal-value groups, assign the average of their occupied 1-based ranks, normalize, then scatter back to original positions. Eligibility must use information available at the selected date.

**Oracle/tests:** compare each tied group's rank to the average occupied positions in a sorted reference. Test all-equal, singleton, missing, infinities under the declared rejection/exclusion policy, and a changing eligible universe.

**Complexity:** O(m log m) sorting and O(n) output/state. Other tie/normalization conventions are different contracts, not interchangeable implementations.

## 8. Rolling information coefficient

**Contract:** each date provides aligned instrument-level signals and forward-return evaluation labels. Use the same finite eligible pairs to compute daily Pearson IC; dates with fewer than two pairs or a constant series are undefined. For a trailing W-date window, average defined daily ICs only when at least q dates are defined, with 1 ≤ q ≤ W. Before a full W-date window exists, return undefined.

**Example:** two dates with signals `[1, 2]` and returns `[1, 2]`, then `[2, 1]`, have daily ICs +1 and −1. For W = q = 2, the rolling result at the second date is 0.

**Solution:** calculate each date's paired correlation, then keep a W-date deque, valid count, and sum of defined ICs. Remove the outgoing date's contribution before adding the next. Spearman IC first ranks both series within the common date-level population and is a separate option.

**Oracle/tests:** recompute daily IC with a two-pass centered calculation, then recompute each rolling average directly. Test undefined dates, q boundaries, ties, changing universes, and the [daily-versus-pooled counterexample](quant-research-coding.md#5-information-coefficient-daily-versus-pooled).

**Complexity:** Pearson O(p) across p instrument/date observations plus O(d) date updates; O(W) rolling state, excluding date input and returned history. Ranking for Spearman adds per-date sorting. Future returns are labels, never permitted inputs to signal construction.

## 9. Longest consecutive-increasing grid path

**Contract:** in a rectangular integer grid, find the maximum number of cells in an orthogonally adjacent path where each next value is exactly current+1. Return zero for an empty grid; reject ragged rows. Strictly greater without the +1 condition is a different exercise.

**Example:** `[[1, 2], [4, 3]]` → 4; `[[1, 3]]` → 1.

**Solution:** valid edges form a DAG because values strictly increase. Process cells in descending value order and store `dp[cell] = 1 + max(dp[valid successor])`, defaulting to 1 when there is no successor. A memoized DFS has linear graph work but can exceed Python recursion depth; the sorted iterative version avoids that risk.

**Oracle/tests:** enumerate valid paths on tiny grids. Test repeated values, no valid edges, long chains, and ragged/empty inputs.

**Complexity:** sorted iterative version O(v log v) time and O(v) state for v cells; memoized DFS O(v) time with O(v) memo/call-stack space and a recursion-depth limitation.

## 10. Three-way equal-value binary partition

**Contract:** split a binary list of length n ≥ 3 into three nonempty contiguous parts with equal numeric binary values; leading zeros are allowed. Return `[i, j]` for parts `[0:i+1]`, `[i+1:j]`, and `[j:n]`, or `[-1, -1]` if impossible. Reject nonbinary values.

**Example:** `[1, 0, 1, 0, 1]` → `[0, 3]`, giving binary values 1, 01, 01. `[1, 1, 0, 1, 1]` has no equal-value partition despite several possible cuts.

**Solution:** if all bits are zero, `[0, 2]` works. Otherwise, the total number of ones must be divisible by three. Locate the first one in each third of the ones; the suffix starting at the third part's first one defines the significant pattern and trailing-zero count. Match that entire suffix in the first two parts without overlap, then derive cuts. Equal one counts alone do not establish equal bit patterns.

**Oracle/tests:** enumerate every valid pair of cuts and compare numeric values for tiny inputs. Test leading/trailing zeros, all-zero, all-one, invalid bits, insufficient gaps, and large inputs without relying on huge integer conversions in the optimized solution.

**Complexity:** O(n) scan/comparison, O(1) auxiliary state with index comparisons rather than copied slices.

## 11. Online EWMA mean and variance

**Contract:** consume finite observations and finite 0 < alpha < 1. Initialize mean to the first observation and variance to zero. Return each recursive weighted mean and central moment; empty input returns empty histories. These are not automatically unbiased sample estimates.

**Example:** observations `[0, 2]`, alpha = 0.5 → means `[0, 1]`, variances `[0, 1]`.

**Solution:** with `delta = x - mean_old`, set `mean_new = mean_old + alpha*delta`, then `variance_new = (1-alpha)*(variance_old + alpha*delta*delta)`. Compute delta from the old mean, not the updated one.

**Oracle/tests:** expand the recursive weights on tiny inputs and independently calculate the weighted mean/central moment. Test constants, abrupt changes, invalid alpha, missing/nonfinite input, and empty/singleton histories. Compare library output only after matching initialization, adjustment, bias, and missing-value policies.

**Complexity:** O(n) time, O(1) tracker state plus O(n) returned histories. Timestamp-based decay is a different contract; see [EWMA details](quant-research-coding.md#6-ewma-and-cross-sectional-ranking-contracts).

## 12. Rolling correlation with missing values

**Contract:** for aligned x/y sequences and 1 ≤ k ≤ n, return Pearson correlation in each full k-position window using only pairs where both values are finite. Fewer than two valid pairs or zero variance yields undefined, not zero. Missing positions still occupy window slots.

**Example:** x = `[1, 2, None, 4]`, y = `[2, 4, 9, 8]`, k = 3 → `[1.0, 1.0]`; the unpaired 9 must not enter any accumulator.

**Solution:** begin with a two-pass centered O(k)-per-window implementation as the correctness baseline. An optimized add/remove algorithm must maintain every count/moment over the same paired mask and account for long-running floating-point drift. Periodic rebuilds and centered/compensated accumulators are options, not guarantees without numerical testing.

**Oracle/tests:** use independent centered/high-precision calculations for large-offset, tiny-variance windows. Test alternating missing masks, constants, all-missing windows, positive/negative correlation, and long runs. Define error tolerance instead of requiring exact float equality.

**Complexity:** baseline O(nk) time; streaming baseline O(k) window state plus output. Optimized nominal O(n) updates plus rebuild work; rebuilding every R updates adds O(k/R) amortized work. See [stability qualifications](quant-research-coding.md#4-correlation-and-missing-values-specify-the-statistic).

## 13. Minimum swaps to sort

**Contract:** given distinct sortable values, return the minimum number of arbitrary pairwise swaps needed to sort ascending. Empty input returns zero. Reject duplicates under this distinct-identity contract.

**Example:** `[4, 3, 2, 1]` → 2 swaps.

**Solution:** sort `(value, original_index)` pairs to identify each element's destination, then decompose the destination permutation into cycles. A cycle of length L requires exactly L−1 swaps; sum across nontrivial cycles.

**Oracle/tests:** breadth-first search over swap states for tiny permutations. Test already sorted, reversed, one long cycle, and multiple cycles. `[2, 1, 2, 1]` can be sorted with one swap when duplicates are allowed; fixing an arbitrary equal-value matching can incorrectly return three. Supporting duplicates is an extension requiring a different justification.

**Complexity:** O(n log n) sorting, O(n) cycle traversal and state.

## 14. Forbidden-pair interval counting

**Contract:** label items 1 through n. Given undirected forbidden pairs of distinct valid labels, count contiguous intervals that never contain both endpoints of any forbidden pair. Repeated/reversed pairs do not change the result. n = 0 with no pairs returns zero; reject invalid endpoints and self-pairs.

**Example:** n = 4, forbidden pair `(1, 3)` → 8 valid intervals out of 10.

**Solution:** normalize each pair to a < b and store the largest a associated with right endpoint b. Sweep r = 1..n while maintaining `left = max(left, bound[r])`. Every interval ending at r must start after left, so add `r - left`. Earlier constraints remain active as r grows. This is a monotone constraint sweep, not knapsack/DP.

**Oracle/tests:** enumerate every interval and reject it if any forbidden pair lies inside. Test no pairs, adjacent pairs, repeated/reversed pairs, all pairs, n = 0, and invalid labels.

**Complexity:** O(n+m) time and O(n) bound storage for m supplied pairs; the answer can be Θ(n²) even though the sweep is linear.
