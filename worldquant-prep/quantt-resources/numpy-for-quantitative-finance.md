# NumPy for Quantitative Finance: A Practical Introduction

> Source: [https://www.quantt.co.uk/resources/numpy-for-quantitative-finance](https://www.quantt.co.uk/resources/numpy-for-quantitative-finance) · Published 2025-12-18 · Python
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_How NumPy array operations power everything from portfolio risk calculations to Monte Carlo simulations — and why it is so much faster than plain Python._

## Why NumPy Exists

Plain Python is slow with numbers. That is not a criticism — it is a deliberate design tradeoff. Python optimises for developer productivity, not raw computation speed. But in quantitative finance, you regularly need to crunch millions of data points, and a `for` loop over a Python list simply will not cut it.

NumPy solves this by giving you arrays stored as contiguous blocks of memory (like C arrays) and operations that execute in optimised, compiled C code behind the scenes. The result: numerical code that runs 10-100x faster than equivalent pure Python — often more.

Every serious numerical library in the Python ecosystem — Pandas, scikit-learn, SciPy, TensorFlow — builds on top of NumPy. Understanding it is not optional if you want to do quantitative work.

---

## Arrays, Not Lists

The fundamental object is the `ndarray`. Think of it as a Python list that only holds numbers and knows how to do maths on all of them simultaneously.

``` python
import numpy as np

# Simulate a year of daily returns
np.random.seed(42)
returns = np.random.normal(0.0005, 0.02, 252)

# Basic statistics — no loops needed
mean_return = returns.mean()
daily_vol = returns.std()
annual_vol = daily_vol * np.sqrt(252)
sharpe = (mean_return * 252) / annual_vol

print(f"Annualised return: {mean_return * 252:.2%}")
print(f"Annualised volatility: {annual_vol:.2%}")
print(f"Sharpe Ratio: {sharpe:.2f}")
```

Each of those method calls — `.mean()`, `.std()` — processes all 252 values in a single optimised operation. No explicit iteration required.

---

## Vectorisation: The Core Concept

Vectorisation means applying an operation to an entire array at once instead of looping element by element. This is the single most important idea in NumPy.

``` python
# Slow: Python loop (~150ms for 1M elements)
prices_list = list(range(1_000_000))
results = [p * 1.02 for p in prices_list]

# Fast: vectorised NumPy (~2ms for 1M elements)
prices_arr = np.arange(1_000_000, dtype=np.float64)
results = prices_arr * 1.02
```

That is roughly a 75x speedup on a simple operation. For complex calculations — matrix multiplications, statistical functions, conditional logic — the gap widens further.

The reason: Python loops have overhead on every iteration (type checking, object creation, interpreter dispatch). NumPy pushes the loop into C, where it runs on raw memory with no overhead.

### Broadcasting

NumPy can operate on arrays of different shapes through a mechanism called broadcasting. This eliminates the need for explicit expansion of dimensions:

``` python
# Normalise each stock's returns by subtracting its mean
# returns_matrix shape: (252, 5) — 252 days, 5 stocks
returns_matrix = np.random.normal(0.001, 0.02, (252, 5))

# means shape: (5,) — one mean per stock
means = returns_matrix.mean(axis=0)

# Broadcasting subtracts each column's mean automatically
demeaned = returns_matrix - means  # Shape: (252, 5)
```

---

## Real Finance Examples

### Portfolio Variance

Given a covariance matrix and weight vector, portfolio variance is a single expression:

``` python
weights = np.array([0.4, 0.3, 0.2, 0.1])

# Covariance matrix (4x4 for 4 assets)
cov_matrix = np.array([
    [0.04, 0.006, 0.002, 0.001],
    [0.006, 0.09, 0.004, 0.002],
    [0.002, 0.004, 0.01, 0.001],
    [0.001, 0.002, 0.001, 0.0225],
])

portfolio_variance = weights @ cov_matrix @ weights
portfolio_vol = np.sqrt(portfolio_variance)
print(f"Portfolio volatility: {portfolio_vol:.2%}")
```

The `@` operator performs matrix multiplication — no loops, no manual summation.

### Monte Carlo Simulation

Need to simulate 10,000 possible price paths over a year? NumPy makes it straightforward:

``` python
S0 = 100        # Starting price
mu = 0.05       # Expected annual return
sigma = 0.2     # Annual volatility
T = 1.0         # 1 year
steps = 252     # Daily steps
n_sims = 10_000

dt = T / steps
Z = np.random.standard_normal((steps, n_sims))

# Geometric Brownian Motion
daily_returns = (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * Z
price_paths = S0 * np.exp(np.cumsum(daily_returns, axis=0))

# Analyse the distribution of final prices
final_prices = price_paths[-1]
print(f"Mean final price: {final_prices.mean():.2f}")
print(f"5th percentile (VaR proxy): {np.percentile(final_prices, 5):.2f}")
print(f"Probability of loss: {(final_prices < S0).mean():.1%}")
```

This runs in milliseconds. An equivalent Python loop would take minutes. Ten thousand paths, 252 steps each — 2.52 million calculations — handled as a few array operations.

### Rolling Calculations

While [Pandas](pandas-for-financial-data-analysis.md) is usually better for rolling windows, NumPy can do them efficiently with stride tricks or simple slicing:

``` python
def rolling_mean(data: np.ndarray, window: int) -> np.ndarray:
    cumsum = np.cumsum(data)
    cumsum[window:] = cumsum[window:] - cumsum[:-window]
    return cumsum[window - 1:] / window

prices = np.array([100, 101, 99, 102, 98, 103, 97, 104])
ma_3 = rolling_mean(prices.astype(float), 3)
```

---

## Performance Tips

1.  **Avoid Python loops over arrays** — if you find yourself writing `for i in range(len(arr))`, there is almost certainly a vectorised way.

2.  **Use appropriate dtypes** — `float32` uses half the memory of `float64` and can be faster for large arrays where double precision is unnecessary.

3.  **Pre-allocate arrays** — instead of appending to a list, create the output array upfront with `np.empty()` or `np.zeros()`.

4.  **Understand memory layout** — NumPy arrays are either C-contiguous (row-major) or Fortran-contiguous (column-major). Operations along the contiguous axis are faster due to CPU cache effects.

For situations where even NumPy is not fast enough, [hardware acceleration techniques](hardware-acceleration-for-quant.md) like Numba JIT compilation or GPU computing can provide another order of magnitude improvement.

---

## From NumPy to Pandas

NumPy handles raw numerical computation. When you need labelled data — dates as indices, named columns, mixed types — that is where [Pandas](pandas-for-financial-data-analysis.md) takes over. Under the hood, every Pandas DataFrame column is a NumPy array, so everything you learn here transfers directly.

Understanding how NumPy stores and processes data also helps you make informed decisions about [data formats](data-formats-for-financial-systems.md) for your pipelines — choosing between CSV, Parquet, and other formats has direct implications for how efficiently NumPy can consume the data.
