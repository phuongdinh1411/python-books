# Independent SWE/quant projects and corrected references

This supplement contains **local teaching specifications**, not recovered Tradermath statements. Public title/URL metadata inspired the topics; premium contracts were unavailable. The complete Python-supported topic index is [`tradermath-coding-problems.md`](tradermath-coding-problems.md).

The earlier duplicate, contradictory, and C++-only exercises have been replaced rather than retained as supposed solutions. Python cache/MMU simulations are included; C++ object layout, small-string storage, buddy allocator internals, stable native partition, and C++ syscall/lookup exercises are outside this learner path.

**Reference** below means executable code in the named module with positive tests. **Prompt/sketch** means you must implement it and define the remaining policies. No claim is made that every indexed topic has a complete reference. See [`tradermath-reconstructed.md`](tradermath-reconstructed.md) for prerequisites and the 33-lesson sequence.

```bash
uv run python -m unittest discover -s tests -v
```

## Seven previously missing Python-supported topics

These now have independent specifications, examples, and executable references. Each URL is a metadata identity, **not evidence that the local contract matches the premium statement**.

### TLB Hits and Misses — reference

Source identity: https://www.tradermath.org/coding/problems/tlb-hit-simulator

Simulate an LRU translation cache. Input: nonnegative virtual byte addresses, virtual-page→physical-frame map, nonnegative capacity, positive page size (default 4096). A cache hit promotes a page; a miss looks up its PTE and inserts it unless capacity is zero. Missing PTE raises `KeyError`; no silent identity mapping. Return `(physical_addresses,hits,misses)`. O(n) expected time and O(capacity+n) space including output.

```python
from systems_examples import simulate_tlb
physical, hits, misses = simulate_tlb([0, 4096, 4, 8192, 4096], {0:10, 1:11, 2:12}, 2)
assert physical == [40960, 45056, 40964, 49152, 45056]
assert (hits, misses) == (1, 4)
```

This is software state simulation, not a measurement of actual TLB timing or multiprocessor shootdowns. `0x5ABC` is decimal **23228**; dividing by 4096 gives page 5, offset `0xABC`=2748. If page 5 maps to frame 9, physical address is `0x9ABC`.

### Count False Sharing — reference

Source identity: https://www.tradermath.org/coding/problems/false-sharing-count

Independent metric: input write events `(thread_id,byte_address)` in order. Store the last writer and word for each cache line. Count a handoff when the next writer differs **and** its word differs. Same-word handoffs are true sharing and excluded. Default line=64 bytes, word=8; sizes positive and line divisible by word. Return a count; O(n) expected time/O(touched_lines) memory.

```python
from systems_examples import count_false_sharing
assert count_false_sharing([(0,0), (1,8), (0,8), (1,64), (0,72)]) == 2
```

This metric does not model all MESI states, reader sharers, hardware invalidations, or measured contention. Test same-thread, same-word, and different-line writes separately.

### NUMA Placement Cost — reference

Source identity: https://www.tradermath.org/coding/problems/numa-placement-cost

Given `(requesting_node,page)` accesses and page→home-node placement, sum local cost if requester equals home, remote cost otherwise. Nonnegative abstract costs, defaults 1 and 3. Missing placement raises `KeyError`. No migration, page replication, bandwidth, or distance matrix in this base model. O(n) expected time, constant extra state beyond inputs.

```python
from systems_examples import numa_placement_cost
assert numa_placement_cost([(0,7), (1,7), (1,8)], {7:0, 8:1}) == 5
```

**Extension prompt:** choose page homes to minimize a specified node-access cost matrix subject to capacity. Define tie handling and whether moving pages costs anything before calling the result optimal.

### Observer on a Market-Data Bus — reference

Source identity: https://www.tradermath.org/coding/problems/observer-market-data

`MarketDataBus` is synchronous/single-threaded. `subscribe(name,callback)` rejects duplicate names/non-callables; `unsubscribe` on a missing name raises. `publish(event)` snapshots callbacks in registration order. Registration changes during dispatch affect the **next** publish. Callback exceptions propagate and abort remaining callbacks; reentrant publish raises. The event is borrowed shared data: callbacks must not mutate it unless you deliberately choose another contract.

```python
from systems_examples import MarketDataBus
seen = []
bus = MarketDataBus()
bus.subscribe('audit', lambda event: seen.append(event))
bus.publish(('X', 101))
bus.unsubscribe('audit')
assert seen == [('X', 101)]
```

Test subscription changes during dispatch and exception recovery. An asynchronous bus needs queue bounds, ordering, failure policy, and ownership; this reference does not pretend to provide them.

### The Ridge Regression Path — reference

Source identity: https://www.tradermath.org/coding/problems/ridge-regression-path

`ridge_path(X,y,penalties)` minimizes `||y-b-Xw||² + lambda||w||²` per nonnegative lambda. No division by n in this local objective. Center X/y, leave intercept unpenalized, and solve augmented least squares with SVD. Inputs finite and aligned; lambda zero/rank deficiency allowed. Returns weights of shape `(number_of_penalties,p)` and intercepts `(number_of_penalties,)`, in input penalty order. Features are **not automatically standardized**; fitted scaling must be learned on training data if used.

```python
import numpy as np
from quant_examples import ridge_path
weights, intercepts = ridge_path(np.array([[0.],[1.],[2.]]), np.array([1.,3.,5.]), [0.,1.])
np.testing.assert_allclose(weights[:,0], [2., 4/3])
np.testing.assert_allclose(intercepts, [1., 5/3])
```

For p≤n, one straightforward solve costs roughly O(np²+p³) per lambda; this version is not optimized to share a factorization across the path. Choose lambda with a split consistent with the domain, not by evaluating the final test set repeatedly.

### The Best Split for a Regression Tree — reference

Source identity: https://www.tradermath.org/coding/problems/best-tree-split

`best_tree_split(X,y,min_leaf=1)` considers each feature in increasing index and each distinct sorted boundary. Minimize total within-leaf squared error. Both leaves need at least `min_leaf` observations. Return `(feature,threshold,left_mean,right_mean,SSE)` or `None` if no legal split. Equal objective retains the first feature/boundary encountered. Left uses `x <= threshold`.

The local threshold is the **lower observed value**, not a midpoint; both partition the training data but differ on unseen intermediate values. Finite nonempty inputs only; no missing-value policy. Prefix sums after stable sorting give O(p n log n) time/O(n) scratch, with floating cancellation still possible for extreme scales.

```python
from quant_examples import best_tree_split
split = best_tree_split([[0.],[1.],[2.],[3.]], [0.,0.,10.,10.])
assert split == (0, 1., 0., 10., 0.)
```

Compare with a direct SSE oracle on small arrays; include repeated features, constant targets, minimum-leaf rejection, and tied features.

### Gradient Boosting with Stumps — reference

Source identity: https://www.tradermath.org/coding/problems/boosted-stumps

Squared-error boosting starts at target mean; each round fits the reference stump to current residuals and adds `eta * stump_prediction`. `0 < eta <= 1`, nonnegative rounds, finite aligned data. Stop if no legal split. Model is `(intercept,eta,stumps)`; inference uses the same `<=` boundary. No random subsampling or regularization beyond learning rate/minimum leaf. For R rounds, O(R p n log n) training in this simple version.

```python
from quant_examples import fit_boosted_stumps, predict_boosted_stumps
model = fit_boosted_stumps([[0.],[1.],[2.],[3.]], [0.,0.,10.,10.], rounds=1, learning_rate=1.)
assert list(predict_boosted_stumps(model, [[0.],[1.],[2.],[3.]])) == [0.,0.,10.,10.]
```

Test zero rounds, constant features, shrinkage, and training SSE reduction. Generalization requires a separate validation set; improving training error alone is not evidence of forecasting skill.

---

## Foundational streaming and domain projects

### Bounded buffer and rolling statistics — reference + prompt

References: `tradermath_free.RingBuffer`/`CircularQueue`/`reservoir_sample` (site contracts) and `learning_examples.RollingMean`/`welford_variance` (local contracts). Contracts and examples are in lessons 8 and 25/29 of the guide.

- Both buffers clear dequeued slots and never resize backing storage; per the free statements they return `False` when full and `None` when empty.
- Rolling mean keeps finite sum and nonfinite counts; NaN/+Inf/−Inf propagate only while retained. This prevents a single old NaN from poisoning all future output. Window>0; ordinary finite sums still have roundoff/overflow limits.
- Welford computes **sample** variance for finite n≥2; empty/singleton reject.
- Reservoir follows the prescribed Algorithm R draws; k≥1, and a stream shorter than k returns every item.

**Prompt:** rolling sample variance with removals, using a numerically documented update and periodic recomputation. Define warm-up output and n<2; test against a windowed oracle and very large offsets. Do not call it complete because only a signature is present.

### TCP framing and bounded feed repair — reference + prompt

Reference: `Framer`, four-byte big-endian length, explicit size bound, copied bytes output, truncated-EOF error, closed-on-error behavior. Test every split of a valid frame and many frames per chunk. A persistent bytearray returning independent `list[bytes]` is not zero-copy.

**Prompt:** reorder UDP `(session,sequence,payload)` messages with a maximum pending count and monotonic-clock timeout. Define starting sequence, reset, duplicate/conflicting duplicate, missing interval, and whether recovery skips or aborts. Never silently drop corrupted records while promising gapless replay. Capture schema must include session, sequence, length, kind, timestamp, and checksum; document checksum coverage/endianness.

**Prompt:** heartbeat timeout. Decide whether boundary equality expires a session, which clock is used, and whether ordinary data refreshes the heartbeat. For A/B arbitration, use stable session/sequence identity; timestamp proximity alone is not deduplication.

### Exact sliding latency percentiles — prompt

Specify last N valid nonnegative integer microsecond samples and interpolated quantiles at .50/.95/.99. A simple correct baseline stores a bounded FIFO and sorts the window per query, O(N log N). Interpolation index is `(n-1)*q`; for n=100 and P99 it is **98.01**, not exactly the 99th item.

For an exact bounded-domain histogram, retain eviction state as well as counts; an append-only histogram cannot represent the last N samples. One two-heap partition does not simultaneously establish three quantiles plus deletion. Approximate sketches need an explicit error/merge/expiry contract.

### Coherent price-time book and ledger — references

Use `learning_examples.OrderBook` and `Position` as the single reference pair. Book prices/quantities are positive integer ticks/lots; the ledger uses signed fills. Book uses ordered dictionaries inside levels so indexed cancellation does not rebuild a deque. Price discovery scans levels; no fictitious O(1) best-price guarantee.

Amendment policy: quantity reduction at same price retains position; increased quantity or price change loses FIFO. Partial fills maintain the index; full fills/cancels remove from both representations. Tests assert both indexes agree after every transition.

The average-cost ledger handles short extension correctly using absolute quantity, partial closes, exact close, and reversal basis reset. Buying 10@100, selling 15@120, buying 5@120 realizes 200 total and ends flat. There is no sign-flipped average entry rule.

**OMS prompt:** unique order/execution IDs, accepted transition graph, reject/cap overfills (choose one), idempotent replay, cancelled-order late fills, risk check ordering, and persistence boundaries. Live-order ID membership can be expected O(1); returning m orders remains Ω(m).

**Auction prompt:** include IDs, arrival sequence, market/limit flags, and minimum-fill requirement. Choose one allocation policy (e.g. better-price first then FIFO), exact clearing-price objective and deterministic ties. Pro-rata allocation is a separate policy, not universally price-time priority.

### Strategies, approval, and n-dimensional games — prompts

A TWAP schedule for duration 60s and interval 10s uses six slots at t=0,10,...,50 under this independent half-open convention. For 1,000 integer shares: four 167-share slices then two 166-share slices; remainder=833 after the first. Specify remainder placement, empty order, zero duration, strategy-swap ownership, and whether missed slots are caught up.

Risk decorators should delegate the full protocol and make rejection order explicit. Approval workflows need stable request IDs, authorized transitions, duplicate-event behavior, and immutable audit records.

For n-dimensional Connect Four, undirected nonzero unit directions up to sign number `(3**n-1)/2`, not `2**n-1`. Designate one gravity axis and validate all dimensions. A general multidimensional line detector is not automatically a gravity-aware game engine.

### OS/cache models — prompts

With 64-byte lines and four sets, addresses 0,64,128,192 occupy sets 0,1,2,3. Addresses **0,256,512** compete for set 0. Specify associativity, LRU replacement, write policy, and whether output reports hits or evictions. This is an abstract cache, not measured CPU performance.

Copy-on-write simulation counts distinct physical pages and reference counts across fork/write/unmap. It does not establish real process overhead or isolation/durability. Batching syscalls needs max batch size, latency deadline, partial-write/error policy, and output equivalence before benchmarking; no fixed 10× speedup is asserted.

---

## Numerical and point-in-time projects

### Rolling signal and cross-sectional ranks — references

`quant_examples.zscore_signal(prices,w)` compares current value with the **preceding** w values, `ddof=1`, w≥2, zero historical std→0, finite input. For `[100,102,101,103,105,104]`, w=3, output is `[NaN,NaN,NaN,2,3,0.5]` (e.g. index 4: preceding `[102,101,103]` has mean 102 and sample std 1, so (105−102)/1 = 3).

`rank_vectorized` preserves strict-less-than/minimum-rank semantics: `[1,1,2]→[0,0,1]`. NaNs omitted, singleton→0, all NaNs remain NaNs. Sorting-based work O(T N log N), not O(TN) merely because there is no visible Python loop. Average ranks are a different contract. Compare against `rank_loop`, including ties.

### Split adjustment, VWAP, and labels — reference + prompts

For a split factor new/old=2, pre-event prices divide by two and comparable share volumes multiply by two. Products of applicable factors are order-independent, though a traversal algorithm must apply them to the correct dates. Define event-time boundary and dividends separately.

Reference `rolling_vwap` sorts timestamps stably and computes a current-inclusive trade-count rolling VWAP. Warm-up/zero-volume windows give NaN. A contemporaneous VWAP is not inherently lookahead; downstream decision and execution times decide that. Use a lagged feature only when the decision contract requires it.

**Forward-label prompt:** `label[t]=log_price[t+h]-log_price[t]`; last h labels unavailable. **Purging prompt:** remove training events with half-open information intervals intersecting any test information interval; define endpoint adjacency, embargo, and test-event horizons. Ordinary row-disjoint splits can still leak overlapping forward labels.

### Holdings-based walk-forward evaluation — reference

`walk_forward_backtest(prices,signal_fn,train_window,test_window,cost_bps)`:

1. At close t−1, choose targets using only observations through t−2. First return is at t=train_window+1. Retrain/rebalance every test_window returns.
2. Require an exactly indexed finite signal Series. Demean signals, then L1-normalize to gross 1/net 0; constant signals produce all-zero targets.
3. Calculate turnover **across symbols at this rebalance** as `sum(abs(target-current_drifted_weights))`. `Series.diff()` across symbol labels is not temporal turnover.
4. Earn close(t−1)→close(t) returns, deduct one-way cost `cost_bps/10000 * turnover`, and drift holdings by price returns/new NAV between rebalances.

Costs are accrued/deducted at period end; cash earns zero, unrestricted shorts, adjusted prices, idealized close fills, no terminal liquidation. This is a narrow educational execution/accounting contract, not a production backtest. Zero price/nonfinite data, symbol mismatch, duplicate/nonordered dates, negative costs, or NAV≤0 reject.

Tests check column-order invariance, only one cost over a constant-price multi-period holding block, zero exposure for equal signals, held-position drift, fees, and signal timing. Constant targets can require later rebalancing after fees/price drift; not every recurring cost is a bug.

### Least squares and regression optimization — reference + prompts

`ols(X,y)` returns `(weights,intercept,R_squared)`, using SVD least squares with a **prepended** intercept column. Weights correspond only to feature columns; no last-weight bias claim. Constant target R² is NaN in this contract; rank deficiency is allowed.

**Prompt:** mini-batch gradient descent with an explicit loss normalization, feature scaling, initialization, seeded optional shuffling, stopping condition, and learning rate. Lack of shuffling does not inevitably overfit the last batch; it can make ordering effects/optimization convergence worse. Logistic regression should use stable logits/loss and state whether bias is regularized.

ROC AUC and K-Fold/Forward splits are free statements with exact contracts (`tradermath_free.roc_auc`, `kfold_splits`). **Prompts:** calibration (bin edges and empty bins), KNN (distance ties, scaling learned on train), K-means (empty-cluster policy and seed), permutation importance (held-out evaluation and dependence limitations). These are not complete solutions merely from names/signatures.

### PSR and DSR — qualified references

The local `probabilistic_sharpe` uses per-observation `SR=mean(r)/sample_std(r)`, T≥4, empirical skew and **non-excess** kurtosis, assuming an IID/stationary approximation:

`PSR = Phi((SR_hat-SR_0)*sqrt(T-1) / sqrt(1-skew*SR_hat + (kurtosis-1)/4*SR_hat**2))`.

`deflated_sharpe_ratio(returns,n_trials,trial_sr_std,sr_benchmark=0)` sets a selection-adjusted benchmark using expected maximum of effectively independent trial Sharpes. Trial dispersion and benchmark must have the same per-observation scale; n_trials is an explicit assumption, not simply every correlated strategy tried. One trial reduces to PSR. More trials at fixed positive dispersion make the benchmark more demanding.

These are approximate frequentist evidence summaries, **not posterior probabilities that a strategy is real**. Serial dependence, overlapping labels, estimated moments, selection mechanics, and effective trials can invalidate naive interpretation. Formula tests do not validate the financial inference. Treat as an advanced numerical exercise, not a trading approval rule.

### Engle-Granger spread — qualified reference

`engle_granger_spread(y,x,maxlag=0)` requires aligned, unique ordered finite nonconstant observations and estimates a constant-intercept hedge regression. Use `statsmodels.tsa.stattools.coint(...,trend='c',maxlag=maxlag,autolag=None)` for the residual-based test's proper critical values/p-value. An ordinary univariate ADF cutoff such as −2.86 is **not** the correct 5% critical value after estimating the hedge regression.

Returns hedge ratio, intercept, spread, statistic, p-value, 5% critical value, and a p<.05 flag. I(1) assumptions and lag choice still need investigation; rejection is not a profitable trading strategy. The regression test includes an independent-random-walk case rejected by the old incorrect threshold but not by Engle-Granger.

### Antithetic barrier Monte Carlo — qualified reference

`mc_down_and_out_call` simulates GBM, monitors the barrier **only at the specified discrete steps**, discounts call payoffs, and averages antithetic pairs. Require even n_paths≥4; independent pair means determine standard error. Odd counts reject rather than silently create one fewer path and divide by the wrong count.

Continuous barriers need between-step crossing treatment and analytical/independent validation. Test pair-based stderr against a separately constructed payoff oracle, deterministic zero-volatility behavior, and parameter failures.

### Stationary Markov distribution — references with failure contracts

P is finite, nonnegative, square and row-stochastic. `stationary_linear` solves normalized stationary equations and checks residual; nonunique/singular systems reject. `stationary_power` validates uniqueness and raises if iteration does not converge. A periodic chain may have a unique stationary vector while raw powers oscillate; stochasticity alone does not guarantee convergence.

`stationary_eigen` currently delegates to the validated linear reference; it is **not advertised as a separate eigenvector implementation**. Eigenvector selection/normalization with complex/degenerate cases is an extension prompt. Identity matrix with >1 states has many stationary vectors and rejects under the unique-result contract.

### Drawdown, overlap, attribution, and volatility — prompts + references

**Drawdown prompt:** the free Max Drawdown and Recovery statement fixes one exact contract (absolute depth on integer equity, earliest trough, first peak index, recovery at ≥ peak); see `tradermath_free.max_drawdown`. For your own variants, choose either absolute cumulative P&L drop or relative positive-equity drawdown. For cumulative P&L `[0,10,5,20,15,25,10,30]`, maximum absolute drop is 15, not 15%. Define peak ties, recovery at ≥ versus > peak, unrecovered episodes, and zero/negative equity policy. Keep absolute/relative units separate.

`sample_weights_from_overlap` is an explicitly **pairwise-overlap heuristic**, not average per-bar uniqueness. Three mutually overlapping intervals plus one disjoint interval have raw weights `[1/3,1/3,1/3,1]`, normalized to `[1/6,1/6,1/6,1/2]`. For actual uniqueness, integrate inverse concurrency over each event interval under a specified time grid/measure.

`attribute_pnl` for signed portfolio/hedge positions decomposes **gross portfolio P&L + hedge P&L = total**, residual zero in this fixed-price-change model. Long 100, short 80, move +5 gives 500−400=100. A net-position directional term already contains hedge P&L; don't then add the hedge again.

**Variance-signature prompt:** with log-price grid p[t], define horizon-h squared increments `(p[t+h]-p[t])²`, count, overlap, and per-unit-time scaling. Return an explicitly named horizon variance estimate; an ambiguous `r[t+h]-r[t]` with r labelled returns is a different statistic.

IID bootstrap is only an independent-data baseline. Resample paired assets jointly; use block or stationary bootstrap where justified by dependence. Choose estimator, interval method, confidence level, seed, and insufficient-sample behavior.

### Quotes, FX, and schedules — worked checks

For `mid=100`, half-spread=.05, inventory=100, skew=.001 per unit, bid=`mid−half_spread−skew*inventory`=99.85 and ask=`mid+half_spread−skew*inventory`=99.95. A lower bid discourages sellers from selling to you; a lower ask attracts buyers, reducing long inventory. Specify clipping and units.

FX cycle `.920*.860*1.265 = 1.000868`: gross edge **8.68 bps**, before spread/fees. Use executable direction and rate conventions. In graph form, profitable cycles are negative under −log(rate).

**All-pairs two-sum prompt:** if all n values are equal and each pair hits target, there are n(n−1)/2 outputs. Complexity must include output and any sorting; a blanket O(n) promise is false. This is independent of the verified die-hitting exercise.

### SQL queries — explicit prompts, not database-validated references

For logins, schema `(event_id primary key,user_id,country,login_time)`. Pair distinct-country events for the same user within a stated time window, once each. Canonical ID order handles equal timestamps and avoids mirrored pairs:

```sql
SELECT a.user_id, a.event_id AS first_id, b.event_id AS second_id
FROM logins a
JOIN logins b ON a.user_id = b.user_id
 AND a.event_id < b.event_id
 AND a.country <> b.country
 AND ABS(EXTRACT(EPOCH FROM (a.login_time - b.login_time))) <= 3600;
```

This is a PostgreSQL sketch under nonnull country/time assumptions, **not executed validation**. Decide collation/country normalization and indexes before performance claims.

For at most three symbols/day, aggregate `(day,symbol)` volume then `ROW_NUMBER() OVER (PARTITION BY day ORDER BY volume DESC, symbol ASC)`, filter row_number≤3. Use `RANK`/`DENSE_RANK` only if intentionally including ties. `DISTINCT ON(day,rank)` arbitrarily dropping tied symbols is not equivalent.

Customer directory prompts must define duplicate customers, missing orders, nullable amounts, and whether counts count orders or joined line items. Teammate pairs need canonical employee-ID ordering and nonnull same-manager semantics.

## Completion gates

1. Record contract, assumptions, units, ties, empty/invalid/nonfinite policy, mutation, ownership, output bounds, and lifecycle.
2. Implement one coherent module; test a small oracle and edge cases, not just numerical examples copied from prose.
3. Add operational extensions deliberately: bounded buffering, late data, idempotency, cancellation, persistence, and error propagation.
4. Benchmark only after output equivalence; document machine, interpreter, dependencies, workload, and memory.
5. Do not claim premium-source fidelity, statistical validity, or production readiness from metadata coverage or passing local tests.
