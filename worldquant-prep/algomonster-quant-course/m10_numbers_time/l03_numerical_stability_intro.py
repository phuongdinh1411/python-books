"""Numerical Stability Intro.

Source: https://algo.monster/courses/quant/quant_numerical_stability_intro
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Your rolling volatility on a price series around 19,000 sometimes comes out
negative, or as NaN after a sqrt. Why, and how do you compute it robustly?"

Model
-----
* **Catastrophic cancellation**: subtracting two nearly equal rounded
  numbers keeps their *absolute* error but destroys the *relative* precision.
  The textbook variance `E[x^2] - E[x]^2` on prices near 19,000 with tiny
  moves subtracts two numbers around 3.6e8 that agree in about 10 digits, so
  the result is noise and can go negative. Then sqrt gives NaN.
* Stable alternatives:
    - **Welford's online algorithm**: update the mean and M2 incrementally
      (`delta = x - mean; mean += delta/n; M2 += delta*(x - mean)`). Stable
      and one pass. **Chan's formula** merges two partial results (parallel
      or streaming windows). `p03_streaming_variance.py` (this module) is the
      graded problem;
    - **shift the data**: subtract a reference (the first price, or the
      previous close) before the naive formula. That works because variance
      is shift-invariant;
    - **two-pass** (mean first, then squared deviations), when the data fits.
* Summation error: naive summation error grows as O(n·eps). **Kahan/Neumaier
  compensated summation** keeps a running correction term (O(eps)), and
  **pairwise** summation is O(log n · eps) (NumPy's `sum`).
* Other classics:
    - `log(sum(exp(x)))` overflows, so use the **log-sum-exp trick**
      (subtract the max);
    - `log(1+x)` and `exp(x)-1` for small x: use `log1p` and `expm1` (log
      returns of tiny moves);
    - compounding returns: sum log returns instead of multiplying many
      (1+r);
    - comparisons: relative and absolute tolerances, never `==`;
    - **condition number**: some problems amplify input error no matter the
      algorithm (ill-conditioned regressions with collinear factors). Use
      regularization or QR/SVD instead of the normal equations.
* Rolling windows: adding and removing in Welford form drifts over millions of
  updates. Periodically recompute from the window, or use exact integer
  accumulators of ticks (sum and sum of squares in int, exact in Python, or
  int128 in C++) and convert at the end.

C++ -> Python
-------------
* The same IEEE doubles, so every example below reproduces in C++. Python
  helpers: `math.fsum` (exact rounding), `math.log1p`/`expm1`,
  `statistics.variance` (computes exactly via fractions, which is slow but a
  great oracle), and `numpy.var` (two-pass).
* `naive_var`, `shifted_var`, `welford_var`, `int_tick_var` and `kahan_sum`
  below are compared on adversarial data.

Say it out loud
---------------
"E[x²] − E[x]² on prices near 19,000 cancels catastrophically: two huge,
nearly equal numbers subtracted leave rounding noise, possibly negative. I use
Welford (with Chan merges for windows), or shift by a reference price, or
exact integer tick accumulators, plus compensated summation, log1p for small
returns and log-sum-exp for softmax-like terms."

Checkpoint
----------
Q: Why does subtracting the first price before computing variance fix the
   naive formula?
A: Variance doesn't change under a shift, but the shifted values are small,
   so x² and mean² are small and no longer cancel. The rounding error was
   proportional to the magnitude squared.
"""

from __future__ import annotations

import math
import random
import statistics
from fractions import Fraction


def naive_var(xs: list[float]) -> float:
    n = len(xs)
    s = sum(xs)
    s2 = 0.0
    for x in xs:
        s2 += x * x
    return (s2 - s * s / n) / (n - 1)


def shifted_var(xs: list[float]) -> float:
    k = xs[0]
    return naive_var([x - k for x in xs])


def welford_var(xs: list[float]) -> float:
    n, mean, m2 = 0, 0.0, 0.0
    for x in xs:
        n += 1
        d = x - mean
        mean += d / n
        m2 += d * (x - mean)
    return m2 / (n - 1)


def int_tick_var(ticks: list[int], tick: float) -> float:
    n, s, s2 = len(ticks), sum(ticks), sum(t * t for t in ticks)  # exact Python ints
    return float(Fraction(n * s2 - s * s, n * (n - 1))) * tick * tick


def kahan_sum(xs: list[float]) -> float:
    s, c = 0.0, 0.0
    for x in xs:
        y = x - c
        t = s + y
        c = (t - s) - y
        s = t
    return s


def logsumexp(xs: list[float]) -> float:
    m = max(xs)
    return m + math.log(sum(math.exp(x - m) for x in xs))


def adversarial_prices(n: int = 10_000, seed: int = 11) -> tuple[list[float], list[int]]:
    rng = random.Random(seed)
    ticks = [190_000_000 + rng.randint(-3, 3) for _ in range(n)]  # 19,000.0000 ± 0.0003 at a 1e-4 tick
    return [t * 1e-4 for t in ticks], ticks


def main() -> None:
    xs, ticks = adversarial_prices()
    exact = float(statistics.variance([Fraction(t, 10_000) for t in ticks]))
    rows = {"naive E[x²]-E[x]²": naive_var(xs), "shifted": shifted_var(xs), "welford": welford_var(xs),
            "int ticks": int_tick_var(ticks, 1e-4), "exact (Fraction)": exact}
    for k, v in rows.items():
        rel = abs(v - exact) / exact
        print(f"{k:>20}: {v: .6e}  rel.err {rel:.1e}")
    small = [0.1] * 1_000_000
    print(f"sum 0.1 x 1e6: naive loop err {abs(_naive(small) - 1e5):.2e}, "
          f"kahan err {abs(kahan_sum(small) - 1e5):.2e}, fsum err {abs(math.fsum(small) - 1e5):.2e}")
    print("log(1+1e-12): log", math.log(1 + 1e-12), "| log1p", math.log1p(1e-12))
    print("logsumexp([1000, 1000]):", logsumexp([1000.0, 1000.0]), "(naive exp overflows)")


def _naive(xs: list[float]) -> float:
    s = 0.0
    for x in xs:
        s += x
    return s


def check() -> None:
    xs, ticks = adversarial_prices(5_000)
    exact = float(statistics.variance([Fraction(t, 10_000) for t in ticks]))
    assert abs(naive_var(xs) - exact) / exact > 1e-3  # garbage
    for f in (shifted_var(xs), welford_var(xs), int_tick_var(ticks, 1e-4)):
        assert abs(f - exact) / exact < 1e-6
    small = [0.1] * 100_000
    assert abs(kahan_sum(small) - 1e4) < abs(_naive(small) - 1e4)
    assert math.log1p(1e-12) != math.log(1 + 1e-12)
    assert abs(logsumexp([1000.0, 1000.0]) - (1000 + math.log(2))) < 1e-9


if __name__ == "__main__":
    main()
