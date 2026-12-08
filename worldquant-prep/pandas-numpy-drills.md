# pandas and NumPy Drills — Grouped, Time-Aware, and Vectorized Code

[Guide index](README.md) · [Python performance](week-02-python-performance.md) · [SQL drills](sql-drills.md) · [Practice log](interview-practice.md#progress-tracker)

Research data in Python usually means pandas and NumPy, and live questions on them test whether you keep groups, time, and missing values straight while writing vectorized code. Each drill below runs in the documentation harness with the shared setup, against pandas 3.1 and NumPy 2.5 (pinned in the repository's `pyproject.toml`). Drills 4 and 5 use the same trades and quotes as the [SQL drills](sql-drills.md), so you can compare the two engines.

## In 60 seconds

- **Sort, then group:** `shift`, `pct_change`, and `rolling` follow row order. Sort by `(instrument, time)` and operate inside `groupby("instrument")`, or values leak across instruments.
- **`transform` keeps the shape, `agg` collapses it:** use `transform` for cross-sectional features such as demeaning by date; use `agg` for one row per group.
- **Rows or time:** `rolling(3)` means three rows; `rolling("3D")` means a half-open three-day window and behaves differently around missing days.
- **As-of joins look backward:** `merge_asof(direction="backward")` with a `tolerance`; `"nearest"` can attach a future quote.
- **Missing values change types:** a `NaN` turns an integer column into `float64`; use the nullable `Int64` when integers must stay exact.
- **pandas 3 uses Copy-on-Write:** chained assignment such as `df[mask]["col"] = x` never modifies `df`; use one `.loc[mask, "col"] = x`.

**Do not confuse**

| Pair | Difference |
|---|---|
| `transform` vs `agg` | Result aligned to every input row vs one row per group |
| `rolling(3)` vs `rolling("3D")` | Last three rows (needs three by default) vs rows in `(t - 3 days, t]` (needs one) |
| `merge_asof` `"backward"` vs `"nearest"` | Latest row at or before the key vs closest row in either direction, including the future |
| `count` vs `size` | Non-missing values vs all rows |
| NumPy slice vs fancy index | `a[1:3]` is a view sharing memory; `a[[1, 2]]` is a copy |
| `memory_usage()` vs `memory_usage(deep=True)` | Buffer sizes only vs including the Python string objects (for `object` columns; Arrow-backed strings report the same either way) |

**Priority:** Must — Drills 1, 2, 3, 4, 8 · Should — 5, 6, 7 · Later — the follow-ups

> **Say this in the interview:** "I'll sort by instrument and time first and keep every shift and rolling window inside the instrument group, so nothing leaks across instruments or from the future."

## How to practise

Run the setup block once in a REPL or notebook. For each drill, read the task and expected result, write your solution under the setup, and only then open the reference solution. Each solution starts with `# solution` and builds new columns on copies, so the drills are independent. Drills 6–8 make their own data.

## Shared setup

```python
# setup
import numpy as np
import pandas as pd

closes = pd.DataFrame({  # deliberately unsorted
    "instrument": ["B", "A", "A", "B", "A"],
    "day": [1, 1, 2, 2, 3],
    "close": [50.0, 100.0, 110.0, 45.0, 99.0],
})
dated = pd.DataFrame({  # A and B both skip 2026-01-08; B also skips 01-07
    "instrument": ["A"] * 4 + ["B"] * 3,
    "date": pd.to_datetime(["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-09",
                            "2026-01-05", "2026-01-06", "2026-01-09"]),
    "close": [10.0, 11.0, 12.0, 13.0, 20.0, 22.0, 24.0],
})
signals = pd.DataFrame({
    "day": [1, 1, 1, 2, 2, 2],
    "instrument": ["A", "B", "C", "A", "B", "C"],
    "signal": [3.0, 1.0, 2.0, 5.0, 5.0, np.nan],
})
trades = pd.DataFrame({  # the SQL drills' trades; ts = seconds since the open
    "trade_id": [1, 2, 3, 4, 5, 6, 7, 8, 9],
    "instrument": ["A", "A", "A", "A", "A", "B", "B", "B", "B"],
    "ts": [10, 10, 45, 70, 130, 5, 20, 95, 100],
    "price": [10000, 10010, 10020, 9990, 10030, 5000, 5010, 4990, 5000],
    "qty": [5, 3, 4, 2, 4, 10, 10, 1, 7],
})
quotes = pd.DataFrame({
    "instrument": ["A", "A", "A", "A", "B", "B"],
    "ts": [0, 10, 60, 200, 10, 90],
    "bid": [9995, 10000, 9985, 10020, 4995, 4985],
    "ask": [10005, 10010, 9995, 10040, 5005, 4995],
})
```

## 1. Returns per instrument

**Task:** from `closes`, compute each instrument's simple daily return, and a forward return (the next day's return) to use as a research label.

**Expected:** after sorting by `(instrument, day)`, `ret` is `[NaN, 0.10, -0.10, NaN, -0.10]` and `next_ret` for `A` day 1 is `0.10`.

<details><summary>Solution</summary>

```python
# solution
px = closes.sort_values(["instrument", "day"], ignore_index=True)
px["ret"] = px.groupby("instrument")["close"].pct_change()
px["next_ret"] = px.groupby("instrument")["ret"].shift(-1)

assert np.allclose(px["ret"], [np.nan, 0.10, -0.10, np.nan, -0.10], equal_nan=True)
assert np.isclose(px.loc[0, "next_ret"], 0.10) and np.isnan(px.loc[2, "next_ret"])
leaky = px["close"].pct_change()  # no groupby: B's first day uses A's last close
assert np.isclose(leaky[3], 50.0 / 99.0 - 1)
```

**Why it works:** sorting fixes the order and `groupby` restarts the calculation for each instrument, so each first day is `NaN`.

**Trap:** without `groupby`, `B` day 1 gets a return of about −49% computed from `A`'s last close. `shift(-1)` looks into the future by design: a forward return is a label, never a feature.

</details>

**Follow-up:** apply the [SQL drill 7](sql-drills.md#7-day-over-day-change-with-an-explicit-gap-policy) gap policy: set the return to `NaN` when the previous row is not the previous trading day.

## 2. Rolling windows: rows versus time

**Task:** from `dated`, compute a three-row rolling mean of `close` and a three-calendar-day rolling mean per instrument, both aligned to the original rows.

**Expected:**

| instrument | date | mean_3rows | mean_3d |
|---|---|---:|---:|
| A | 2026-01-05 | NaN | 10.0 |
| A | 2026-01-06 | NaN | 10.5 |
| A | 2026-01-07 | 11.0 | 11.0 |
| A | 2026-01-09 | 12.0 | 12.5 |
| B | 2026-01-05 | NaN | 20.0 |
| B | 2026-01-06 | NaN | 21.0 |
| B | 2026-01-09 | 22.0 | 24.0 |

<details><summary>Solution</summary>

```python
# solution
px = dated.sort_values(["instrument", "date"], ignore_index=True)
px["mean_3rows"] = px.groupby("instrument")["close"].transform(lambda s: s.rolling(3).mean())
by_time = (px.set_index("date").groupby("instrument")["close"]
           .rolling("3D").mean().rename("mean_3d").reset_index())
px = px.merge(by_time, on=["instrument", "date"], how="left", validate="one_to_one")

assert np.allclose(px["mean_3rows"], [np.nan, np.nan, 11, 12, np.nan, np.nan, 22], equal_nan=True)
assert np.allclose(px["mean_3d"], [10, 10.5, 11, 12.5, 20, 21, 24])
```

**Why it works:** on `A` 2026-01-09, three rows reach back to 01-06, while `"3D"` keeps only `(01-06, 01-09]`, that is 01-07 and 01-09. The grouped time-based result is indexed by `(instrument, date)`, so it is merged back on that key; `validate` proves the key is unique.

**Trap:** assigning the grouped rolling result straight into the frame fails or misaligns because its index differs from the frame's. Count windows require a full window by default (`min_periods` = window), time windows only one row, so early values differ.

</details>

**Follow-up:** a 20-day rolling volatility where days with fewer than 15 observations give `NaN` (`min_periods=15`).

## 3. Cross-sectional features: demean and rank by date

**Task:** from `signals`, subtract each day's mean signal, and compute each instrument's percentile rank within its day.

**Expected:** `demeaned` is `[1, -1, 0, 0, 0, NaN]`; `pct_rank` is `[1, 1/3, 2/3, 0.75, 0.75, NaN]`.

<details><summary>Solution</summary>

```python
# solution
by_day = signals.groupby("day")["signal"]
features = signals.assign(
    demeaned=signals["signal"] - by_day.transform("mean"),
    pct_rank=by_day.rank(pct=True),  # ties share the average rank
)

assert np.allclose(features["demeaned"], [1, -1, 0, 0, 0, np.nan], equal_nan=True)
assert np.allclose(features["pct_rank"], [1, 1 / 3, 2 / 3, 0.75, 0.75, np.nan], equal_nan=True)
assert by_day.agg(["mean", "count", "size"]).loc[2].tolist() == [5.0, 2, 3]
```

**Why it works:** `transform("mean")` broadcasts each day's mean back to that day's rows. `rank(pct=True)` divides by the number of non-missing values, so day 2's tied pair gets 1.5 / 2 = 0.75.

**Trap:** a z-score on day 2 divides by a standard deviation of 0 and returns `NaN`: a constant cross-section has no ranking information. Decide explicitly whether such days are skipped, as the [daily IC contract](quant-research-coding.md) does.

</details>

**Follow-up:** winsorize each day's signal at its 5th and 95th percentiles before ranking (`transform` with `clip` and `quantile`).

## 4. As-of join: trades to quotes without look-ahead

**Task:** attach to each trade the latest quote at or before it for the same instrument, treating quotes older than 30 seconds as missing. Keep integer prices exact.

**Expected,** in `trade_id` order: quote times `[10, 10, missing, 60, missing, missing, 10, 90, 90]`, and `bid` keeps an integer dtype.

<details><summary>Solution</summary>

```python
# solution
exact = quotes.astype({"bid": "Int64", "ask": "Int64"}).assign(quote_ts=quotes["ts"])
joined = pd.merge_asof(
    trades.sort_values("ts"), exact.sort_values("ts"),
    on="ts", by="instrument", direction="backward", tolerance=30,
).sort_values("trade_id", ignore_index=True)

assert joined["quote_ts"].isna().tolist() == [False, False, True, False, True,
                                              True, False, False, False]
assert joined["quote_ts"].dropna().astype(int).tolist() == [10, 10, 60, 10, 90, 90]
assert joined["bid"].dtype == "Int64"

nearest = pd.merge_asof(trades.sort_values("ts"), exact.sort_values("ts"),
                        on="ts", by="instrument", direction="nearest")
assert (nearest["quote_ts"] > nearest["ts"]).sum() == 2  # trades 3 and 6 see the future
try:
    pd.merge_asof(trades, exact, on="ts", by="instrument")  # trades is not sorted by ts
except ValueError:
    pass
else:
    raise AssertionError("unsorted keys accepted")
```

**Why it works:** `merge_asof` needs both sides sorted by the `on` key and matches within each `by` group. `"backward"` with `allow_exact_matches=True` (the default) picks the latest quote with `quote.ts <= trade.ts`, and `tolerance` rejects stale ones.

**Trap:** `"nearest"` gives trade 3 the quote at 60 and trade 6 the quote at 10, both after the trade. Without the nullable `Int64`, the missing matches turn `bid` into `float64`.

</details>

**Follow-up:** compute each trade's signed side from the quote midpoint (above the mid is a buy) and decide what to do with trades exactly at the mid.

## 5. Bars from ticks, including empty buckets

**Task:** turn `trades` into 30-second OHLCV bars per instrument on one session grid from a 09:30 open to a 09:32:30 close, keeping empty bars. Trades with the same timestamp keep `trade_id` order.

**Expected:** `A` volumes `[8, 4, 2, 0, 4]` and `B` volumes `[20, 0, 0, 8, 0]`; empty bars have `NaN` prices and zero volume.

<details><summary>Solution</summary>

```python
# solution
session_open = pd.Timestamp("2026-01-05 09:30")
ticks = (trades.assign(time=session_open + pd.to_timedelta(trades["ts"], unit="s"))
         .sort_values(["instrument", "time", "trade_id"])
         .set_index("time"))
grouped = ticks.groupby("instrument")
bars = grouped["price"].resample("30s").ohlc()
bars["volume"] = grouped["qty"].resample("30s").sum()

# resample only spans each instrument's own first..last trade; put every
# instrument on the same session grid so late starts and early stops show up.
session_close = session_open + pd.Timedelta(seconds=150)
grid = pd.date_range(session_open, session_close, freq="30s", inclusive="left")
full_index = pd.MultiIndex.from_product(
    [sorted(trades["instrument"].unique()), grid], names=["instrument", "time"])
bars = bars.reindex(full_index)
bars["volume"] = bars["volume"].fillna(0).astype("int64")

assert bars.loc["A", "volume"].tolist() == [8, 4, 2, 0, 4]
assert bars.loc["B", "volume"].tolist() == [20, 0, 0, 8, 0]
assert bars.loc["B"].index[-1] == pd.Timestamp("2026-01-05 09:32:00")
assert bars.loc["A"].iloc[0].tolist() == [10000, 10010, 10000, 10010, 8]
assert bars.loc["A", "open"].isna().tolist() == [False, False, False, True, False]
```

**Why it works:** `resample` creates every bin between each group's first and last trade, which is not the session: an instrument whose first trade is at 09:30:40 would get no 09:30:00 bar. Reindexing onto one session-wide grid fixes both ends. Bins are closed on the left and labelled by their start, so 09:30:00 covers `[09:30:00, 09:30:30)`; `first` and `last` follow row order, which is why the sort includes `trade_id`.

**Trap:** an empty bar's prices are `NaN`, so the price columns become `float64`. Forward-filling the close is a modelling decision (a stale price), not a default.

</details>

**Follow-up:** compare the one-minute version with [SQL drill 4](sql-drills.md#4-one-minute-ohlcv-bars); they should agree bar for bar.

## 6. Vectorize a loop: drawdown, rules, and rolling sums

**Task:** replace three loops with NumPy: the maximum drawdown of a price path, a position rule (+1 above 2, −1 below −2, else 0), and a rolling three-element sum. Check each against a plain loop.

**Expected:** the drawdown of `[100, 120, 90, 130]` is −0.25, and vectorized results match the loops on random paths.

<details><summary>Solution</summary>

```python
# solution
def max_drawdown_loop(prices):
    peak, worst = prices[0], 0.0
    for price in prices:
        peak = max(peak, price)
        worst = min(worst, price / peak - 1)
    return worst

def max_drawdown(prices):
    prices = np.asarray(prices, dtype=float)
    return float((prices / np.maximum.accumulate(prices) - 1).min())

rng = np.random.default_rng(7)
for _ in range(20):
    path = 100 * np.cumprod(1 + rng.normal(0, 0.01, 500))
    assert np.isclose(max_drawdown(path), max_drawdown_loop(path))
assert max_drawdown([100, 120, 90, 130]) == -0.25

signal = np.array([-2.5, -0.5, 0.0, 0.7, 3.1])
position = np.select([signal > 2, signal < -2], [1, -1], default=0)
assert position.tolist() == [-1, 0, 0, 0, 1]

values = rng.normal(size=50)
windows = np.lib.stride_tricks.sliding_window_view(values, 3).sum(axis=1)
running = np.cumsum(values)
via_cumsum = running[2:] - np.concatenate(([0.0], running[:-3]))
loop = [sum(values[i:i + 3]) for i in range(len(values) - 2)]
assert np.allclose(windows, loop) and np.allclose(via_cumsum, loop)
```

**Why it works:** `np.maximum.accumulate` is the running peak, so drawdown becomes two whole-array operations. `np.select` applies conditions in order. A sliding-window view sums without copying the windows.

**Trap:** the cumulative-sum trick is O(n) but subtracts two large running totals, so floating-point error grows with the series length; prefer exact window sums or periodic recomputation (see [numerical stability](quant-research-coding.md)). Every vectorized step allocates a full-length temporary, which matters at the [Week 2 memory limit](week-02-python-performance.md#6-design-a-10-gb-workload-under-a-2-gib-limit).

</details>

**Follow-up:** return the peak and trough dates of the maximum drawdown, not just its size (`argmax` on the running peak up to the trough).

## 7. Memory: dtypes, categories, and chunked reading

**Task:** cut the memory of a 30,000-row trade frame by at least ten times without losing information, then compute per-instrument volume from a CSV read in 5,000-row chunks.

**Expected:** `qty` becomes `int8`, `instrument` becomes `category`, and the chunked totals equal the full-frame totals.

<details><summary>Solution</summary>

```python
# solution
import io

rng = np.random.default_rng(0)
n = 30_000
# object dtype pins the demo: with pyarrow installed, pandas 3 would default to
# Arrow-backed strings, which are already compact and report no deep overhead.
big = pd.DataFrame({"instrument": pd.Series(rng.choice(["AAPL", "MSFT", "NVDA"], n), dtype=object),
                    "qty": rng.integers(1, 100, n)})
before = big.memory_usage(deep=True).sum()
slim = big.assign(instrument=big["instrument"].astype("category"),
                  qty=pd.to_numeric(big["qty"], downcast="integer"))
assert slim["qty"].dtype == np.int8 and slim["instrument"].dtype == "category"
assert slim.memory_usage(deep=True).sum() * 10 < before
assert big.memory_usage().sum() < before  # without deep=True, string objects are not counted

source = io.StringIO(big.to_csv(index=False))
partials = [chunk.groupby("instrument")["qty"].sum()
            for chunk in pd.read_csv(source, chunksize=5_000, usecols=["instrument", "qty"])]
totals = pd.concat(partials).groupby(level=0).sum()
assert totals.to_dict() == big.groupby("instrument")["qty"].sum().to_dict()
```

**Why it works:** a category column stores each string once plus small integer codes; `downcast` picks the smallest integer type that holds the observed range. Sums are decomposable, so per-chunk partial sums combine into the exact total while only one chunk is in memory.

**Trap:** the tenfold saving is against Python string objects. pandas 3 uses Arrow-backed strings when pyarrow is installed, and those are already compact, so measure your actual dtypes before claiming a saving. Medians, distinct counts, and percentiles are not decomposable, so per-chunk results cannot simply be combined. Downcasting to fit today's data can overflow tomorrow's; choose dtypes from the contract (the maximum valid quantity), not only from a sample.

</details>

**Follow-up:** compute an exact per-instrument median from chunks (keep per-instrument values or a histogram) and state the memory it needs.

## 8. Correctness traps: Copy-on-Write, row-multiplying merges, and missing keys

**Task:** show and fix four silent bugs: an assignment that does nothing, a merge that duplicates positions, a `groupby` that drops a missing key, and an unexpected NumPy copy.

**Expected:** each assertion in the solution documents one bug and its fix.

<details><summary>Solution</summary>

```python
# solution
import warnings

orders = pd.DataFrame({"qty": [1, 10, 3], "flag": [False, False, False]})
with warnings.catch_warnings():
    warnings.simplefilter("ignore")  # pandas 3 emits ChainedAssignmentError here
    orders[orders["qty"] > 5]["flag"] = True  # modifies a temporary, not orders
assert not orders["flag"].any()
orders.loc[orders["qty"] > 5, "flag"] = True
assert orders["flag"].tolist() == [False, True, False]

positions = pd.DataFrame({"instrument": ["A", "B"], "qty": [100, 50]})
sectors = pd.DataFrame({"instrument": ["A", "A", "B"], "sector": ["Tech", "Software", "Banks"]})
assert len(positions.merge(sectors, on="instrument")) == 3  # A's position is now counted twice
try:
    positions.merge(sectors, on="instrument", validate="many_to_one")
except pd.errors.MergeError:
    pass
else:
    raise AssertionError("duplicate reference keys accepted")
checked = positions.merge(pd.DataFrame({"instrument": ["A"], "sector": ["Tech"]}),
                          on="instrument", how="left", indicator=True)
assert checked["_merge"].tolist() == ["both", "left_only"]

fills = pd.DataFrame({"account": ["X", None, "X"], "qty": [1, 2, 3]})
assert fills.groupby("account")["qty"].sum().to_dict() == {"X": 4}  # 2 shares vanished
assert fills.groupby("account", dropna=False)["qty"].sum().sum() == 6

base = np.arange(6)
assert np.shares_memory(base, base[1:3]) and not np.shares_memory(base, base[[1, 2]])
```

**Why it works:** under Copy-on-Write, every indexing result behaves as a new object, so only a single `.loc` call writes to the original. `validate` turns a hidden many-to-many join into an error, and `indicator=True` shows unmatched rows.

**Trap:** each bug runs without an exception and returns plausible numbers. In data platforms these are worse than crashes: position totals double, or 2 shares disappear from a report.

</details>

**Follow-up:** write a reconciliation check that compares row counts and quantity totals before and after every join in a pipeline.

## Sources

- pandas: [group by and `transform`](https://pandas.pydata.org/docs/user_guide/groupby.html), [windowing operations](https://pandas.pydata.org/docs/user_guide/window.html), [`merge_asof`](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html), [resampling](https://pandas.pydata.org/docs/user_guide/timeseries.html#resampling), [Copy-on-Write](https://pandas.pydata.org/docs/user_guide/copy_on_write.html), [nullable integers](https://pandas.pydata.org/docs/user_guide/integer_na.html), [scaling to large datasets](https://pandas.pydata.org/docs/user_guide/scale.html).
- NumPy: [copies and views](https://numpy.org/doc/stable/user/basics.copies.html), [`sliding_window_view`](https://numpy.org/doc/stable/reference/generated/numpy.lib.stride_tricks.sliding_window_view.html).
