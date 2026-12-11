"""SIMD and Vectorization.

Source: https://algo.monster/courses/quant/quant_simd_vectorization_intro
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"What stops the compiler from auto-vectorizing this loop? Why does
`-ffast-math` change the answer of a float sum?"

Model
-----
* SIMD registers process several lanes per instruction: SSE/NEON 128-bit
  (2 doubles or 4 floats/int32), AVX2 256-bit (4 doubles), AVX-512 512-bit
  (8 doubles, with masks, though wide AVX-512 can lower clocks on some
  parts). Ideal speedup = lanes. Realistic speedups are smaller because of
  memory bandwidth and the remainder loop.
* **Auto-vectorization needs**:
    - a countable loop (trip count known on entry), no early `break` or
      `return`;
    - **no aliasing**: if `out` might overlap `in`, the compiler must emit a
      runtime check or give up (`__restrict`, or separate arrays);
    - contiguous (unit-stride) access, so SoA helps and AoS gathers hurt
      (lesson 1.3);
    - no opaque function calls in the body (inline them);
    - branches it can turn into masks or blends (`if (x>0) s+=x` becomes
      select);
    - for **floating-point reductions**, permission to reassociate. IEEE
      addition isn't associative, and vectorizing changes the order, so the
      compiler only does it under `-ffast-math`/`-fassociative-math` or an
      `#pragma omp simd reduction(+:s)`. Integers vectorize freely.
* Check what happened: `-fopt-info-vec-missed` (GCC), `-Rpass-missed=loop-vectorize`
  (clang), or read the asm (`vaddpd ymm`).
* HFT uses: batch computations over many instruments (signals, risk), parsing
  (`simdjson`, finding delimiters with SIMD compares), memcpy/memcmp, and
  book-level scans. Branchy per-message state machines rarely vectorize.

C++ -> Python
-------------
* **NumPy ufuncs are the vectorized loops.** They're compiled with SIMD
  dispatch for SSE/AVX2/AVX-512/NEON chosen at runtime
  (`np.show_config()` / `np.show_runtime()` lists the "SIMD Extensions").
  The Python-level rule is the C++ one in disguise: express the work as whole
  array operations over contiguous, well-typed (float64/int64) arrays, and
  avoid object dtype and per-element Python.
* **Reassociation is visible**: a naive loop, `np.sum` (pairwise and SIMD
  accumulators), `sum()` and `math.fsum` (exactly rounded) can all differ in
  the last bits. Note that since **Python 3.12 the built-in `sum()` of floats
  uses Neumaier compensated summation**, so `sum([1e16, 1.0, -1e16])` is 1.0,
  while a naive `for` loop gives 0.0. `reassociation_demo` shows the classic non-associativity. Never
  compare float reductions across implementations with `==`.
* Numba `@njit(fastmath=True)` is the Python way to grant the compiler
  `-ffast-math`.

Say it out loud
---------------
"Vectorization needs a countable loop, unit-stride access, no aliasing, no
opaque calls, and branches convertible to masks. Float reductions also need
reassociation permission, because changing the summation order changes the
result. I check compiler remarks or the asm. In Python that means NumPy
array operations on contiguous typed arrays."

Checkpoint
----------
Q: `void add(float* a, float* b, int n) { for (i..n) a[i] += b[i]; }` doesn't
   vectorize at -O2 (or carries a runtime check). Why?
A: `a` and `b` may alias (`b = a + 1` would make the result order-dependent).
   Mark them `__restrict` or guarantee non-overlap.
"""

from __future__ import annotations

import math
import random
import time

LANES = {"SSE/NEON": {"f64": 2, "f32": 4}, "AVX2": {"f64": 4, "f32": 8}, "AVX-512": {"f64": 8, "f32": 16}}


def vector_ops(n: int, isa: str, dtype: str = "f64") -> tuple[int, int]:
    """(full vector iterations, scalar remainder iterations)."""
    lanes = LANES[isa][dtype]
    return n // lanes, n % lanes


def blockers(*, countable: bool, may_alias: bool, unit_stride: bool, opaque_call: bool,
             float_reduction: bool, fast_math: bool) -> list[str]:
    out = []
    if not countable:
        out.append("trip count unknown / early exit")
    if may_alias:
        out.append("possible aliasing (use __restrict or a runtime check)")
    if not unit_stride:
        out.append("non-unit stride / gather (AoS)")
    if opaque_call:
        out.append("opaque function call")
    if float_reduction and not fast_math:
        out.append("FP reduction needs reassociation (-ffast-math / omp simd reduction)")
    return out


def reassociation_demo() -> tuple[float, float]:
    return (0.1 + 0.2) + 0.3, 0.1 + (0.2 + 0.3)


def naive_sum(xs: list[float]) -> float:
    s = 0.0
    for x in xs:
        s += x
    return s


def sum_variants(xs: list[float]) -> dict[str, float]:
    out = {"naive loop": naive_sum(xs), "sum() (3.12+: compensated)": sum(xs), "math.fsum": math.fsum(xs)}
    try:
        import numpy as np

        out["np.sum (pairwise/SIMD)"] = float(np.sum(np.array(xs)))
    except ImportError:
        pass
    return out


def main() -> None:
    print("1003 doubles on AVX2 ->", vector_ops(1003, "AVX2"), "(vector iterations, scalar tail)")
    print("blockers for an AoS float sum without fast-math:",
          blockers(countable=True, may_alias=False, unit_stride=False, opaque_call=False,
                   float_reduction=True, fast_math=False))
    print("(0.1+0.2)+0.3 vs 0.1+(0.2+0.3):", reassociation_demo())
    rng = random.Random(3)
    xs = [rng.uniform(-1, 1) * 10 ** rng.randint(-8, 8) for _ in range(100_000)]
    for k, v in sum_variants(xs).items():
        print(f"{k:>28}: {v!r}")
    try:
        import numpy as np

        a = np.random.default_rng(0).random(5_000_000)
        lst = a.tolist()
        t0 = time.perf_counter()
        sum(x * 2.0 for x in lst)
        t1 = time.perf_counter()
        (a * 2.0).sum()
        t2 = time.perf_counter()
        print(f"5M elements x2 and sum: Python {(t1 - t0) * 1e3:6.0f} ms | NumPy SIMD {(t2 - t1) * 1e3:5.1f} ms")
    except ImportError:
        pass


def check() -> None:
    assert vector_ops(1003, "AVX2") == (250, 3)
    assert vector_ops(16, "AVX-512", "f32") == (1, 0)
    l, r = reassociation_demo()
    assert l != r and l == 0.6000000000000001 and r == 0.6
    ok = blockers(countable=True, may_alias=False, unit_stride=True, opaque_call=False,
                  float_reduction=True, fast_math=True)
    assert ok == []
    xs = [1e16, 1.0, -1e16]
    assert naive_sum(xs) == 0.0 and math.fsum(xs) == 1.0
    import sys

    if sys.version_info >= (3, 12):
        assert sum(xs) == 1.0  # Neumaier-compensated builtin sum


if __name__ == "__main__":
    main()
