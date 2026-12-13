# Chapter 7: Algorithms and Numerical Methods, in Python

Source: Xinfeng Zhou, *A Practical Guide to Quantitative Finance Interviews* (the "Green Book"), Chapter 7, pp. 171–191.
The book gives its answers in C++ and pseudocode. This file restates each problem briefly and gives a Python version.

**Status:** every code block below runs under Python 3.12 with NumPy 2.x. Run them in order in one session, because later blocks reuse `rng` and `bs_call`. Each block ends with `assert` checks. Indices are 0-based, while the book counts from 1.

```python
import math
import random
from fractions import Fraction

import numpy as np

rng = np.random.default_rng(42)
random.seed(42)
```

---

## 7.1 Algorithms

### Complexity recap

- **Big-O**: upper bound. **Ω**: lower bound. **Θ**: tight bound.
- **W(n)** is the worst-case running time. **A(n)** is the average-case running time.
- **Master theorem** for `T(n) = a·T(n/b) + f(n)`:
  - If `f(n) = O(n^(log_b a − ε))`, then `T(n) = Θ(n^(log_b a))`.
  - If `f(n) = Θ(n^(log_b a) · log^k n)`, then `T(n) = Θ(n^(log_b a) · log^(k+1) n)`.
  - If `f(n) = Ω(n^(log_b a + ε))` and `a·f(n/b) ≤ c·f(n)` for some `c < 1`, then `T(n) = Θ(f(n))`.

Binary search has `a=1, b=2, f(n)=Θ(1)`, so case 2 with `k=0` gives `Θ(log n)`.

```python
def binary_search(a: list, x) -> int:
    """Index of x in sorted list a, or -1."""
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == x:
            return mid
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1

assert binary_search([1, 3, 5, 7, 9], 7) == 3
assert binary_search([1, 3, 5, 7, 9], 4) == -1
```

### Number swap

*Swap two integers without a temporary variable.*

In idiomatic Python you write `i, j = j, i`, which uses tuple packing. The book's two tricks still work. Python ints never overflow, so the sum trick is safe here, though it can overflow in C++.

```python
def swap_sum(i: int, j: int) -> tuple[int, int]:
    i = i + j      # store the sum
    j = i - j      # j becomes the old i
    i = i - j      # i becomes the old j
    return i, j

def swap_xor(i: int, j: int) -> tuple[int, int]:
    # uses x ^ x == 0 and 0 ^ x == x
    i = i ^ j
    j = i ^ j      # (i^j)^j == i
    i = i ^ j      # (i^j)^i == j
    return i, j

assert swap_sum(3, 10) == (10, 3)
assert swap_xor(3, 10) == (10, 3)
assert swap_xor(-7, 5) == (5, -7)
```

### Unique elements

*Extract the unique elements from a sorted array.*

In a sorted array, a new value always differs from the element just before it. One pass is O(n).

```python
def unique_sorted(a: list) -> list:
    if not a:
        return []
    out = [a[0]]
    for i in range(1, len(a)):
        if a[i] != a[i - 1]:
            out.append(a[i])
    return out

assert unique_sorted([1, 1, 3, 3, 3, 5, 5, 5, 9, 9, 9, 9]) == [1, 3, 5, 9]
assert unique_sorted([]) == []
# The equivalent of the STL's std::unique is itertools.groupby:
from itertools import groupby
assert [k for k, _ in groupby([1, 1, 3, 5, 5])] == [1, 3, 5]
```

### Horner's algorithm

*Evaluate `y = A0 + A1·x + A2·x² + … + An·xⁿ`.*

The naive method takes O(n²) multiplications. Horner's form `((An·x + An−1)·x + …)·x + A0` needs only n.

```python
def horner(coeffs: list[float], x: float) -> float:
    """coeffs = [A0, A1, ..., An]."""
    b = 0.0
    for a in reversed(coeffs):
        b = b * x + a
    return b

coeffs = [2, -3, 0, 5]                       # 2 - 3x + 5x^3
assert horner(coeffs, 2.0) == 2 - 6 + 40
assert horner(coeffs, 2.0) == np.polyval(coeffs[::-1], 2.0)
```

### Moving average

*Build the n-element moving average of a large array of length m.*

Reuse the running sum: add the new element and subtract the one that left the window. Total cost is O(m).

```python
def moving_average(a: list[float], n: int) -> list[float | None]:
    """b[i] = mean(a[i-n+1 .. i]) for i >= n-1; None before that (the book's NA)."""
    m = len(a)
    b: list[float | None] = [None] * m
    if n > m:
        return b
    s = sum(a[:n])
    b[n - 1] = s / n
    for i in range(n, m):
        s += a[i] - a[i - n]
        b[i] = s / n
    return b

ma = moving_average([1, 2, 3, 4, 5, 6], 3)
assert ma == [None, None, 2.0, 3.0, 4.0, 5.0]
# The vectorised version uses cumulative sums:
x = np.arange(1, 7, dtype=float)
c = np.cumsum(np.insert(x, 0, 0.0))
assert np.allclose((c[3:] - c[:-3]) / 3, ma[2:])
```

> In production code on long float series, the running sum slowly accumulates rounding error. Recompute it from scratch now and then, or use the cumsum version on blocks.

### Sorting algorithms

*Explain three sorting algorithms and their complexity.*

| Algorithm | A(n) | W(n) | Notes |
|---|---|---|---|
| Insertion sort | Θ(n²) | Θ(n²) | Incremental. Fast on small or nearly sorted input |
| Merge sort | Θ(n log n) | Θ(n log n) | Divide and conquer, `T(n)=2T(n/2)+Θ(n)`. Stable. Needs O(n) extra memory |
| Quicksort | Θ(n log n) | Θ(n²) | In place. The worst case (sorted input with a first-element pivot) is avoided by random pivots |

For quicksort's average case, the p-th and q-th smallest elements are ever compared with probability `2/(q−p+1)`. Summing over all pairs gives `A(n) = Θ(n log n)`.

```python
def insertion_sort(a: list) -> list:
    a = list(a)
    for i in range(1, len(a)):
        key, j = a[i], i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
    return a

def merge_sort(a: list) -> list:
    if len(a) <= 1:
        return list(a)
    mid = len(a) // 2
    left, right = merge_sort(a[:mid]), merge_sort(a[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):          # Θ(n) merge
        if left[i] <= right[j]:
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    out.extend(left[i:]); out.extend(right[j:])
    return out

def quicksort(a: list) -> list:
    """In-place randomised quicksort (Lomuto partition) on a copy."""
    a = list(a)

    def _sort(lo: int, hi: int) -> None:
        while lo < hi:
            p = random.randint(lo, hi)               # random pivot defeats sorted input
            a[p], a[hi] = a[hi], a[p]
            pivot, store = a[hi], lo
            for k in range(lo, hi):
                if a[k] < pivot:
                    a[k], a[store] = a[store], a[k]
                    store += 1
            a[store], a[hi] = a[hi], a[store]
            # Recurse on the smaller side and loop on the larger: O(log n) stack.
            if store - lo < hi - store:
                _sort(lo, store - 1); lo = store + 1
            else:
                _sort(store + 1, hi); hi = store - 1

    _sort(0, len(a) - 1)
    return a

data = [random.randint(-100, 100) for _ in range(500)]
for f in (insertion_sort, merge_sort, quicksort):
    assert f(data) == sorted(data)
    assert f([]) == []
assert quicksort(list(range(2000))) == list(range(2000))  # sorted input is fine
```

### Random permutation

**A. Shuffle 52 cards so that every permutation is equally likely.**

- *Sort by random keys*: give each card a uniform random number and sort by it. Θ(n log n).
- *Knuth (Fisher–Yates) shuffle*: `for i in 0..n-1: swap(A[i], A[randint(i, n-1)])`. Θ(n). Each of the n! orderings has probability 1/n!.

```python
def shuffle_by_sort(a: list) -> list:
    keys = [random.random() for _ in a]
    return [x for _, x in sorted(zip(keys, a))]

def knuth_shuffle(a: list) -> list:
    a = list(a)
    n = len(a)
    for i in range(n):
        r = random.randint(i, n - 1)     # inclusive, uniform over i..n-1
        a[i], a[r] = a[r], a[i]
    return a

deck = list(range(52))
assert sorted(knuth_shuffle(deck)) == deck
assert sorted(shuffle_by_sort(deck)) == deck

# Uniformity check on 3 elements: all 6 permutations should be about 1/6 each.
from collections import Counter
counts = Counter(tuple(knuth_shuffle([0, 1, 2])) for _ in range(60_000))
assert len(counts) == 6 and all(abs(c / 60_000 - 1 / 6) < 0.01 for c in counts.values())
```

> A common bug is `r = randint(0, n-1)`, which draws over the whole array at every step. That gives nⁿ equally likely paths, and nⁿ is not divisible by n!, so the shuffle is biased.

**B. Pick one character uniformly from a stream of unknown length.**

This is reservoir sampling. Keep the first character. When the (k+1)-th character arrives, replace the current pick with probability 1/(k+1). By induction, each of the m characters ends up chosen with probability 1/m.

```python
from typing import Iterable, TypeVar
T = TypeVar("T")

def reservoir_pick(stream: Iterable[T]) -> T:
    pick, seen = None, 0
    for item in stream:
        seen += 1
        if random.randrange(seen) == 0:      # probability 1/seen
            pick = item
    if seen == 0:
        raise ValueError("empty stream")
    return pick

def reservoir_sample(stream: Iterable[T], k: int) -> list[T]:
    """The k-item generalisation (Algorithm R)."""
    res: list[T] = []
    for n, item in enumerate(stream):
        if n < k:
            res.append(item)
        else:
            j = random.randrange(n + 1)
            if j < k:
                res[j] = item
    return res

counts = Counter(reservoir_pick(iter("abcde")) for _ in range(50_000))
assert all(abs(c / 50_000 - 0.2) < 0.01 for c in counts.values())
assert len(reservoir_sample(range(1000), 10)) == 10
```

### Search algorithms

**A. Find both the min and the max of n numbers in at most 3n/2 comparisons.**

Compare the elements in pairs, which takes n/2 comparisons. The smaller of each pair can only be the minimum and the larger can only be the maximum. Finding the min of the small ones and the max of the large ones takes about n/2 comparisons each, for roughly 3n/2 in total.

```python
def min_max(a: list[float]) -> tuple[float, float, int]:
    """Returns (min, max, number_of_comparisons)."""
    n = len(a)
    if n == 0:
        raise ValueError("empty")
    comps = 0
    if n % 2:                                # odd: seed with first element
        lo = hi = a[0]; start = 1
    else:
        comps += 1
        lo, hi = (a[0], a[1]) if a[0] < a[1] else (a[1], a[0]); start = 2
    for i in range(start, n - 1, 2):
        x, y = a[i], a[i + 1]
        comps += 1
        if x > y:
            x, y = y, x
        comps += 2
        if x < lo: lo = x
        if y > hi: hi = y
    return lo, hi, comps

arr = [random.random() for _ in range(1001)]
lo, hi, comps = min_max(arr)
assert (lo, hi) == (min(arr), max(arr))
assert comps <= 3 * len(arr) // 2
```

**B. An array starts with zeros and then holds only nonzero values. Its size is unknown. Find the first nonzero.**

Use exponential (galloping) search. Probe indices 1, 2, 4, 8, … until one is nonzero, then binary search inside the last interval. If the answer is at position n, the search costs O(log n).

```python
def first_nonzero(get) -> int:
    """`get(i)` returns element i; the array size is unknown (but a nonzero exists).
    Probes beyond the end raise IndexError, which we treat as 'nonzero / stop'."""
    def nonzero(i: int) -> bool:
        try:
            return get(i) != 0
        except IndexError:
            return True
    if nonzero(0):
        return 0
    lo, hi = 0, 1                     # invariant: a[lo] == 0, answer in (lo, hi]
    while not nonzero(hi):
        lo, hi = hi, hi * 2
    while hi - lo > 1:                # binary search for the first nonzero in (lo, hi]
        mid = (lo + hi) // 2
        if nonzero(mid):
            hi = mid
        else:
            lo = mid
    return hi

for pos in (0, 1, 5, 64, 1000):
    a = [0] * pos + [7] * 3
    assert first_nonzero(a.__getitem__) == pos
```

**C. Find x in an n×n grid whose rows increase left to right and whose columns increase top to bottom.**

Start at the top-right corner. If the value is greater than x, move left, because the whole column below is larger. If it is smaller, move down, because the whole row to the left is smaller. That is at most 2n steps, so O(n). This is the same staircase walk the book describes.

```python
def grid_search(A: list[list[float]], x) -> tuple[int, int] | None:
    if not A or not A[0]:
        return None
    r, c = 0, len(A[0]) - 1
    while r < len(A) and c >= 0:
        v = A[r][c]
        if v == x:
            return r, c
        if v > x:
            c -= 1          # eliminate column c
        else:
            r += 1          # eliminate row r
    return None

G = [[1, 4, 7, 11],
     [2, 5, 8, 12],
     [3, 6, 9, 16],
     [10, 13, 14, 17]]
assert grid_search(G, 9) == (2, 2)
assert grid_search(G, 15) is None
assert all(G[i][j] == v for v in range(1, 18)
           if (pos := grid_search(G, v)) for i, j in [pos])
```

### Fibonacci numbers

*If naive recursive `Fibonacci(n)` takes 100 s, how long does `Fibonacci(n+1)` take? How would you compute Fibonacci numbers?*

The call count satisfies `T(n) = T(n−1) + T(n−2) + 1`, so it grows like `φⁿ` with `φ = (1+√5)/2 ≈ 1.618`. That means `T(n+1) ≈ φ·T(n)`, about **162 seconds**.

Three ways to compute Fₙ:

| Method | Cost |
|---|---|
| Naive recursion | Θ(φⁿ) |
| Bottom-up iteration | Θ(n) |
| Matrix power by repeated squaring, `[[1,1],[1,0]]ⁿ = [[Fₙ₊₁,Fₙ],[Fₙ,Fₙ₋₁]]` | Θ(log n) 2×2 multiplications |

```python
def fib_naive(n: int) -> int:
    if n <= 0:
        return 0
    if n == 1:
        return 1
    return fib_naive(n - 1) + fib_naive(n - 2)

def fib_iter(n: int) -> int:
    a, b = 0, 1
    for _ in range(max(n, 0)):
        a, b = b, a + b
    return a

def _mat_mul(X, Y):
    return ((X[0][0]*Y[0][0] + X[0][1]*Y[1][0], X[0][0]*Y[0][1] + X[0][1]*Y[1][1]),
            (X[1][0]*Y[0][0] + X[1][1]*Y[1][0], X[1][0]*Y[0][1] + X[1][1]*Y[1][1]))

def _mat_pow(A, n: int):
    """A^n by recursive squaring: A^n = A^(n/2)·A^(n/2) [·A if n odd]."""
    if n == 1:
        return A
    half = _mat_pow(A, n // 2)
    sq = _mat_mul(half, half)
    return _mat_mul(sq, A) if n % 2 else sq

def fib_matrix(n: int) -> int:
    if n <= 0:
        return 0
    return _mat_pow(((1, 1), (1, 0)), n)[0][1]

assert [fib_naive(k) for k in range(15)] == [fib_iter(k) for k in range(15)]
assert all(fib_matrix(k) == fib_iter(k) for k in range(300))

# Check the 100 s -> ~162 s claim by counting calls instead of timing.
def calls(n: int) -> int:
    c = [1, 1]
    for _ in range(2, n + 1):
        c.append(c[-1] + c[-2] + 1)
    return c[n]
phi = (1 + 5 ** 0.5) / 2
assert abs(calls(31) / calls(30) - phi) < 1e-6
assert round(100 * phi) == 162
```

### Maximum contiguous subarray

*Find the maximum sum `V(i, j) = A[i] + … + A[j]` over all contiguous subarrays.*

Trading desks use this to compute maximum run-up and maximum drawdown. Let `T(j)` be the prefix sum. Then `V(i, j) = T(j) − T(i−1)`, so the best subarray ending at j is `T(j) − min(T(0..j−1))`. A single pass is O(n). The O(n²) version, which recomputes every `V(i, j)`, is included as a reference.

```python
def max_subarray_brute(A: list[float]) -> tuple[float, int, int]:
    best = (A[0], 0, 0)
    for i in range(len(A)):
        v = 0.0
        for j in range(i, len(A)):
            v += A[j]                         # V(i,j) = V(i,j-1) + A[j]
            if v > best[0]:
                best = (v, i, j)
    return best

def max_subarray(A: list[float]) -> tuple[float, int, int]:
    """Prefix-sum version from the book. Returns (Vmax, i, j), 0-based inclusive."""
    T = 0.0                 # running prefix sum T(k)
    T_min, T_min_idx = 0.0, -1   # min prefix seen so far, T(-1) = 0
    v_max, best_i, best_j = A[0], 0, 0
    for k, a in enumerate(A):
        T += a
        if T - T_min > v_max:
            v_max, best_i, best_j = T - T_min, T_min_idx + 1, k
        if T < T_min:
            T_min, T_min_idx = T, k
    return v_max, best_i, best_j

def kadane(A: list[float]) -> float:
    """The equivalent dynamic-programming form."""
    best = cur = A[0]
    for a in A[1:]:
        cur = max(a, cur + a)
        best = max(best, cur)
    return best

A = [1.0, 2.0, -5.0, 4.0, -3.0, 2.0, 6.0, -5.0, -1.0]
assert max_subarray(A) == (9.0, 3, 6)          # [4, -3, 2, 6], as in the book
assert kadane(A) == 9.0
assert max_subarray([-3.0, -1.0, -2.0]) == (-1.0, 1, 1)   # all negative

for _ in range(200):
    R = [random.randint(-10, 10) for _ in range(random.randint(1, 30))]
    assert max_subarray(R)[0] == max_subarray_brute(R)[0] == kadane(R)
```

> The book's C++ code updates `i` with the expression `(k+1<j) ? (k+1) : j`, which can report the wrong start index on some inputs. The version above stores the index of the minimum prefix and sets `i` only when `Vmax` improves, so `i` and `j` always belong to the same subarray.

Maximum drawdown on a price path is the same problem turned around. It is the largest drop from a running peak:

```python
def max_drawdown(prices: list[float]) -> tuple[float, int, int]:
    """Largest peak-to-trough fall (absolute), with peak and trough indices."""
    peak_idx, best = 0, (0.0, 0, 0)
    for k, p in enumerate(prices):
        if p > prices[peak_idx]:
            peak_idx = k
        dd = prices[peak_idx] - p
        if dd > best[0]:
            best = (dd, peak_idx, k)
    return best

assert max_drawdown([100, 120, 90, 130, 80, 110]) == (50, 3, 4)
```

---

## 7.2 The Power of Two

### Power of 2?

`2ⁿ` has exactly one bit set, and `2ⁿ − 1` has the n bits below it set. The two share no bits, so `x & (x−1) == 0`. You also need `x > 0`, because 0 passes the bit test.

```python
def is_power_of_two(x: int) -> bool:
    return x > 0 and x & (x - 1) == 0

assert [k for k in range(70) if is_power_of_two(k)] == [1, 2, 4, 8, 16, 32, 64]
assert not is_power_of_two(-8)
```

### Multiplication by 7

`(x << 3) − x` equals `8x − x`. In C++ the shift can overflow. Python ints have no fixed width, so it cannot.

```python
def times7(x: int) -> int:
    return (x << 3) - x

assert all(times7(x) == 7 * x for x in range(-1000, 1000))
```

### Probability simulation

*Use a fair coin to win with probability p, 0 < p < 1.*

Write p in binary as `0.p₁p₂p₃…` and treat each toss as a bit s_i, with heads = 1. At each step:

- If `s_i < p_i`, you win.
- If `s_i > p_i`, you lose.
- If they are equal, toss again.

If p's binary expansion ends and every toss has matched so far, you lose. The expected number of tosses is 2. `Fraction` keeps the bits of p exact, which matters for values like 1/3.

```python
def win_with_probability(p: Fraction, toss=lambda: random.getrandbits(1)) -> bool:
    assert 0 < p < 1
    while p > 0:
        p *= 2
        bit = 1 if p >= 1 else 0      # next binary digit of p
        p -= bit
        s = toss()
        if s < bit:
            return True
        if s > bit:
            return False
    return False                      # finite expansion fully matched: loss

for p in (Fraction(1, 3), Fraction(1, 4), Fraction(7, 10)):
    n = 40_000
    wins = sum(win_with_probability(p) for _ in range(n))
    assert abs(wins / n - float(p)) < 0.01, (p, wins / n)

# Exact check for p = 1/4 = 0.01b: only the toss sequence 00 wins.
from itertools import product
outcomes = [win_with_probability(Fraction(1, 4), iter(seq).__next__)
            for seq in product([0, 1], repeat=2)]
assert outcomes == [True, False, False, False]
```

### Poisonous wine

*Use 10 mice to find the one poisoned bottle among 1000, with a single round of testing.*

Number the bottles in binary. Mouse k drinks from every bottle whose bit k is 1. After 18 hours, the dead mice spell out the binary label of the poisoned bottle. Ten bits cover 2¹⁰ = 1024 bottles, so 1000 fits.

```python
def assign_sips(n_bottles: int, n_mice: int) -> list[list[int]]:
    assert n_bottles <= 2 ** n_mice
    return [[b for b in range(1, n_bottles + 1) if b >> k & 1] for k in range(n_mice)]

def identify(dead: list[bool]) -> int:
    return sum(1 << k for k, d in enumerate(dead) if d)

sips = assign_sips(1000, 10)
for poisoned in (1, 352, 777, 1000):
    dead = [poisoned in set(bottles) for bottles in sips]
    assert identify(dead) == poisoned

# The book's example: mice 6, 7 and 9 die (1-based), so the label is 0101100000b = 352.
assert identify([k in (5, 6, 8) for k in range(10)]) == 352
```

---

## 7.3 Numerical Methods

Black–Scholes reference, used by the checks below:

```python
def norm_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))

def bs_call(S, K, r, sigma, T):
    d1 = (math.log(S / K) + (r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return S * norm_cdf(d1) - K * math.exp(-r * T) * norm_cdf(d2)

def bs_delta(S, K, r, sigma, T):
    d1 = (math.log(S / K) + (r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    return norm_cdf(d1)

def bs_gamma(S, K, r, sigma, T):
    d1 = (math.log(S / K) + (r + sigma ** 2 / 2) * T) / (sigma * math.sqrt(T))
    return math.exp(-d1 ** 2 / 2) / math.sqrt(2 * math.pi) / (S * sigma * math.sqrt(T))
```

### A. Monte Carlo pricing of a European call

Simulate the stock under the risk-neutral measure with geometric Brownian motion:

`S_i = S_{i−1} · exp((r − σ²/2)·Δt + σ·√Δt·ε_i)`, with ε_i i.i.d. N(0,1).

The price is the discounted average payoff, `C = e^{−rT} · mean(max(S_T − K, 0))`. A European payoff depends only on S_T, so one step (N = 1) is enough. Path-dependent payoffs need many steps.

```python
def gbm_paths(S0, r, sigma, T, n_steps, n_paths, rng):
    dt = T / n_steps
    eps = rng.standard_normal((n_paths, n_steps))
    log_inc = (r - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * eps
    return S0 * np.exp(np.cumsum(log_inc, axis=1))       # shape (n_paths, n_steps)

def mc_european_call(S0, K, r, sigma, T, n_paths=200_000, n_steps=1, rng=rng):
    ST = gbm_paths(S0, r, sigma, T, n_steps, n_paths, rng)[:, -1]
    disc_payoff = math.exp(-r * T) * np.maximum(ST - K, 0.0)
    price = disc_payoff.mean()
    stderr = disc_payoff.std(ddof=1) / math.sqrt(n_paths)
    return price, stderr

S0, K, r, sigma, T = 100.0, 105.0, 0.05, 0.2, 1.0
price, se = mc_european_call(S0, K, r, sigma, T)
exact = bs_call(S0, K, r, sigma, T)
assert abs(price - exact) < 4 * se, (price, exact, se)

# More time steps give the same answer for a European payoff.
price50, se50 = mc_european_call(S0, K, r, sigma, T, n_paths=50_000, n_steps=50)
assert abs(price50 - exact) < 4 * se50
```

### B. Generating N(μ, σ²) from Uniform(0, 1)

First generate x ~ N(0,1), then scale it to `μ + σx`.

- **Inverse transform**: `X = F⁻¹(U)`. This needs F⁻¹. The normal CDF has no closed-form inverse. You can tabulate F by integrating its pdf with Euler's method, `F(x+h) ≈ F(x) + f(x)·h` starting from `F(0) = 0.5`, then invert the table.
- **Acceptance–rejection**: sample y from an easy density g, draw v ~ U(0,1), and accept y if `v ≤ f(y)/(M·g(y))`. Use the half-normal `f(x) = √(2/π)·e^{−x²/2}` against the Exp(1) density `g(x) = e^{−x}`. Exp(1) is easy to sample by inverse transform, `y = −log(1−u)`. The bound is `M = √(2e/π) ≈ 1.32`. Finally, attach a random sign.

```python
def exp1_inverse_transform(u: np.ndarray) -> np.ndarray:
    return -np.log1p(-u)                         # -log(1 - u)

def normal_inverse_euler(n: int, rng, h: float = 1e-3, x_max: float = 8.0) -> np.ndarray:
    """Inverse transform with an Euler-integrated CDF table."""
    xs = np.arange(0.0, x_max, h)
    pdf = np.exp(-xs ** 2 / 2) / math.sqrt(2 * math.pi)
    F_pos = 0.5 + np.concatenate([[0.0], np.cumsum(pdf[:-1] * h)])   # F on x >= 0
    u = rng.random(n)
    tail = np.where(u >= 0.5, u, 1 - u)          # use symmetry F(-x) = 1 - F(x)
    x = np.interp(tail, F_pos, xs)
    return np.where(u >= 0.5, x, -x)

def normal_accept_reject(n: int, rng) -> np.ndarray:
    M = math.sqrt(2 * math.e / math.pi)          # ~1.3155
    out = np.empty(0)
    while out.size < n:
        m = int((n - out.size) * M * 1.1) + 16   # expected acceptance rate is 1/M
        y = exp1_inverse_transform(rng.random(m))
        v = rng.random(m)
        accept = v <= np.exp(-(y - 1) ** 2 / 2)  # f/(M g) simplifies to this
        out = np.concatenate([out, y[accept]])
    sign = np.where(rng.random(n) < 0.5, -1.0, 1.0)
    return out[:n] * sign

def normal(mu: float, sd: float, n: int, rng, method=normal_accept_reject) -> np.ndarray:
    return mu + sd * method(n, rng)

for method in (normal_accept_reject, normal_inverse_euler):
    z = normal(3.0, 2.0, 200_000, rng, method)
    assert abs(z.mean() - 3.0) < 0.02 and abs(z.std() - 2.0) < 0.02
    assert abs(np.mean(np.abs(z - 3.0) < 2.0) - 0.6827) < 0.005   # ~68% within 1 sd
```

> Interview follow-up: in practice you would use Box–Muller (`√(−2 ln u₁)·cos(2πu₂)`), the Ziggurat method (which NumPy uses), or a rational approximation of Φ⁻¹ such as Acklam's or Wichura's AS241.

### C. Variance reduction

The plain estimator `Ȳ = (1/M)·ΣYᵢ` has variance `σ²/M`. Each technique below lowers that constant for the same number of paths. The tests compare standard errors on the same call option.

```python
def disc_payoff_from_eps(eps, S0=S0, K=K, r=r, sigma=sigma, T=T):
    ST = S0 * np.exp((r - 0.5 * sigma ** 2) * T + sigma * math.sqrt(T) * eps)
    return math.exp(-r * T) * np.maximum(ST - K, 0.0), ST

M_paths = 100_000
eps = rng.standard_normal(M_paths)

# Plain Monte Carlo
Y, ST = disc_payoff_from_eps(eps)
plain, plain_se = Y.mean(), Y.std(ddof=1) / math.sqrt(M_paths)

# 1. Antithetic variables: pair each eps with -eps (negatively correlated payoffs)
Y_anti = 0.5 * (disc_payoff_from_eps(eps)[0] + disc_payoff_from_eps(-eps)[0])
anti, anti_se = Y_anti.mean(), Y_anti.std(ddof=1) / math.sqrt(M_paths)

# 2. Moment matching: rescale the sample to mean 0 and variance 1 exactly
eps_mm = (eps - eps.mean()) / eps.std()
mm = disc_payoff_from_eps(eps_mm)[0].mean()

# 3. Control variate: use the discounted S_T, whose expectation S0 is known.
#    X_cv = X + b (Y_true - Y_hat), with b = Cov(X, Y) / Var(Y) chosen optimally.
ctrl = math.exp(-r * T) * ST
b = np.cov(Y, ctrl)[0, 1] / ctrl.var(ddof=1)
Y_cv = Y + b * (S0 - ctrl)
cv, cv_se = Y_cv.mean(), Y_cv.std(ddof=1) / math.sqrt(M_paths)

exact = bs_call(S0, K, r, sigma, T)
for est, se in ((plain, plain_se), (anti, anti_se), (cv, cv_se)):
    assert abs(est - exact) < 4 * se
assert abs(mm - exact) < 4 * plain_se
assert anti_se < plain_se and cv_se < plain_se
```

**Importance sampling.** For a deep out-of-the-money option, almost every path pays zero. Shift the sampling density toward the strike, drawing ε from N(θ, 1) instead of N(0, 1). Then reweight each path by the likelihood ratio `f(ε)/g(ε) = exp(−θε + θ²/2)` so the estimator stays unbiased.

```python
K_otm = 200.0
exact_otm = bs_call(S0, K_otm, r, sigma, T)

eps = rng.standard_normal(M_paths)
Y_plain = disc_payoff_from_eps(eps, K=K_otm)[0]

theta = (math.log(K_otm / S0) - (r - 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
eps_is = eps + theta                                    # draw from g = N(theta, 1)
weight = np.exp(-theta * eps_is + 0.5 * theta ** 2)     # f/g
Y_is = disc_payoff_from_eps(eps_is, K=K_otm)[0] * weight

se_plain = Y_plain.std(ddof=1) / math.sqrt(M_paths)
se_is = Y_is.std(ddof=1) / math.sqrt(M_paths)
assert abs(Y_is.mean() - exact_otm) < 4 * se_is
assert se_is < se_plain / 5             # an order-of-magnitude-class improvement
```

**Low-discrepancy sequences.** Replace pseudo-random draws with a deterministic sequence that fills [0,1) evenly. Convergence approaches O(1/M), compared with O(1/√M) for random draws. A base-2 van der Corput sequence fed through Φ⁻¹ is the 1-D case of Halton and Sobol sequences.

```python
from statistics import NormalDist

def van_der_corput(n: int, base: int = 2) -> np.ndarray:
    seq = np.empty(n)
    for i in range(n):
        k, f, x = i + 1, 1.0 / base, 0.0
        while k:
            x += f * (k % base)
            k //= base
            f /= base
        seq[i] = x
    return seq

u = van_der_corput(2 ** 14)
eps_qmc = np.array([NormalDist().inv_cdf(x) for x in u])
qmc = disc_payoff_from_eps(eps_qmc)[0].mean()
assert abs(qmc - exact) < 0.01            # far tighter than plain MC at this M
```

### D. Delta and gamma by Monte Carlo (finite differences)

Price the option at `S − δS`, `S` and `S + δS`, reusing the **same** random numbers for all three. With common random numbers, most of the noise cancels in the differences.

- `Δ ≈ (f(S+δS) − f(S−δS)) / (2δS)`
- `Γ ≈ (f(S+δS) − 2f(S) + f(S−δS)) / δS²`

This can fail for discontinuous payoffs such as digitals, where you would need pathwise or likelihood-ratio estimators instead.

```python
def mc_price_with_eps(S, eps, K=K, r=r, sigma=sigma, T=T):
    return disc_payoff_from_eps(eps, S0=S, K=K, r=r, sigma=sigma, T=T)[0].mean()

def mc_delta_gamma(S, dS, n=400_000, rng=rng):
    eps = rng.standard_normal(n)                   # common random numbers
    f_dn, f_0, f_up = (mc_price_with_eps(s, eps) for s in (S - dS, S, S + dS))
    delta = (f_up - f_dn) / (2 * dS)
    gamma = (f_up - 2 * f_0 + f_dn) / dS ** 2
    return delta, gamma

delta, gamma = mc_delta_gamma(S0, dS=1.0)
assert abs(delta - bs_delta(S0, K, r, sigma, T)) < 0.01
assert abs(gamma - bs_gamma(S0, K, r, sigma, T)) < 0.003
```

### E. Estimating π by Monte Carlo

Draw (x, y) uniformly on the unit square. The fraction of points with `x² + y² ≤ 1` estimates π/4.

```python
def estimate_pi(n: int, rng) -> float:
    x, y = rng.random(n), rng.random(n)
    return 4.0 * np.mean(x * x + y * y <= 1.0)

estimates = np.array([estimate_pi(1_000_000, rng) for _ in range(20)])
assert abs(estimates.mean() - math.pi) < 0.002
# The book reports sd ~0.0015 for 1e6 points; theory gives 4*sqrt(p(1-p)/n) with p = pi/4.
theory_sd = 4 * math.sqrt(math.pi / 4 * (1 - math.pi / 4) / 1_000_000)
assert abs(theory_sd - 0.0016) < 0.0002
```

### Finite difference methods

The Black–Scholes PDE becomes the heat equation `∂u/∂τ = ∂²u/∂x²` after a change of variables. Different derivatives differ only in their boundary and initial conditions. Use a grid with `Δτ = T/N` and `Δx = (x_J − x_0)/J`, and let `α = Δτ/Δx²`.

**A. Three schemes.** Each uses a second-order central difference in x.

| Scheme | Time difference | Update | Stability |
|---|---|---|---|
| Explicit | forward at τₙ | `u_j^{n+1} = α·u_{j−1}^n + (1−2α)·u_j^n + α·u_{j+1}^n` | needs α ≤ 1/2 |
| Implicit | backward at τₙ₊₁ | `−α·u_{j−1}^{n+1} + (1+2α)·u_j^{n+1} − α·u_{j+1}^{n+1} = u_j^n` (a tridiagonal solve) | unconditionally stable |
| Crank–Nicolson | central at (τₙ+τₙ₊₁)/2 | the average of explicit and implicit | unconditionally stable, O(Δτ²) |

The test problem is `u(x, 0) = sin(πx)` on [0, 1] with `u = 0` at both ends. Its exact solution is `u = e^{−π²τ}·sin(πx)`.

```python
def thomas(a, b, c, d):
    """Solve a tridiagonal system with sub-diagonal a, diagonal b, super-diagonal c in O(n)."""
    n = len(d)
    cp, dp = np.empty(n), np.empty(n)
    cp[0], dp[0] = c[0] / b[0], d[0] / b[0]
    for i in range(1, n):
        m = b[i] - a[i] * cp[i - 1]
        cp[i] = c[i] / m if i < n - 1 else 0.0
        dp[i] = (d[i] - a[i] * dp[i - 1]) / m
    x = np.empty(n)
    x[-1] = dp[-1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x

def heat_solve(J: int, N: int, T_end: float, theta: float) -> tuple[np.ndarray, np.ndarray]:
    """theta = 0 explicit, 1 implicit, 0.5 Crank-Nicolson. Dirichlet u = 0 at both ends."""
    x = np.linspace(0.0, 1.0, J + 1)
    dx, dt = 1.0 / J, T_end / N
    alpha = dt / dx ** 2
    u = np.sin(np.pi * x)
    m = J - 1                                         # interior points
    a = np.full(m, -theta * alpha)
    b = np.full(m, 1 + 2 * theta * alpha)
    c = np.full(m, -theta * alpha)
    for _ in range(N):
        ui = u[1:-1]
        lap = u[:-2] - 2 * ui + u[2:]                 # u_{j-1} - 2u_j + u_{j+1}
        rhs = ui + (1 - theta) * alpha * lap          # explicit part
        u = np.concatenate([[0.0], thomas(a, b, c, rhs) if theta > 0 else rhs, [0.0]])
    return x, u

T_end = 0.1
for theta in (0.0, 1.0, 0.5):
    x, u = heat_solve(J=50, N=1000, T_end=T_end, theta=theta)    # alpha = 0.25
    exact_u = np.exp(-np.pi ** 2 * T_end) * np.sin(np.pi * x)
    assert np.max(np.abs(u - exact_u)) < 1e-3, theta
```

**B. With the explicit scheme, which is worse: too many time steps or too many space steps?**

Too many **space** steps. Stability needs `α = Δτ/Δx² ≤ 1/2`. Halving Δx divides the bound on Δτ by four. Adding time steps only shrinks α and makes the scheme more stable. The implicit and Crank–Nicolson schemes are stable for any α.

```python
# Same time grid (N = 1000), but finer space: J = 200 gives alpha = 4 > 1/2.
with np.errstate(over="ignore", invalid="ignore"):          # the blow-up is the point
    _, u_explicit = heat_solve(J=200, N=1000, T_end=T_end, theta=0.0)
x, u_cn = heat_solve(J=200, N=1000, T_end=T_end, theta=0.5)
exact_u = np.exp(-np.pi ** 2 * T_end) * np.sin(np.pi * x)
assert not np.all(np.isfinite(u_explicit)) or np.max(np.abs(u_explicit)) > 1e3   # blows up
assert np.max(np.abs(u_cn - exact_u)) < 1e-4                                      # CN is fine

# Explicit with alpha just under 1/2 is stable.
_, u_ok = heat_solve(J=50, N=520, T_end=T_end, theta=0.0)        # alpha ~= 0.48
assert np.max(np.abs(u_ok - np.exp(-np.pi ** 2 * T_end) * np.sin(np.pi * np.linspace(0, 1, 51)))) < 1e-3
```

---

## Quick review

| Problem | Key idea | Cost |
|---|---|---|
| Swap without temp | sum/difference or XOR | O(1) |
| Unique in sorted | compare with previous | O(n) |
| Polynomial | Horner | n multiplications |
| Moving average | rolling sum | O(m) |
| Sort | insertion, merge, quick | n², n log n, n log n avg |
| Shuffle | Fisher–Yates | O(n) |
| Uniform pick from stream | reservoir, keep with probability 1/k | O(n), O(1) memory |
| Min and max | compare in pairs | 3n/2 comparisons |
| First nonzero, unknown size | exponential + binary search | O(log n) |
| Sorted grid search | staircase from top-right | O(n) |
| Fibonacci | iteration, matrix squaring | O(n), O(log n) |
| Max subarray / drawdown | prefix sum minus running min | O(n) |
| Power of 2 | `x & (x-1) == 0` | O(1) |
| Win with probability p | compare coin bits with p's binary digits | 2 expected tosses |
| Poisoned wine | binary labels, one mouse per bit | ⌈log₂ n⌉ mice |
| MC option price | discounted average payoff | stderr ∝ 1/√M |
| Normal from uniform | inverse transform; accept–reject with Exp(1), M ≈ 1.32 | 1/M acceptance |
| Variance reduction | antithetic, moment matching, control variate, importance sampling, QMC | |
| Greeks by MC | central differences, common random numbers | 3 pricings |
| Explicit FD | stable only for Δτ/Δx² ≤ 1/2 | |
