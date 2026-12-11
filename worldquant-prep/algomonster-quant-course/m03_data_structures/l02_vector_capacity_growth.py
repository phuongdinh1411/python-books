"""vector Size, Capacity, Growth, and reserve.

Source: https://algo.monster/courses/quant/quant_vector_capacity_growth
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Why is push_back amortized O(1)? Why does MSVC grow by 1.5x and libstdc++ by
2x? What's the difference between reserve and resize?"

Model
-----
* `size` = constructed elements, `capacity` = slots allocated. Growing by a
  constant **factor** f makes the total move work a geometric series:
  n/f + n/f^2 + ... = n/(f-1). That's about n moves for f=2 and 2n for
  f=1.5 (plus n constructions), so O(1) amortized. Growing by a constant *amount* makes it O(n^2).
* **Why 1.5 (or anything under the golden ratio 1.618)**: with factor 2,
  each new block is larger than the sum of every block freed before it, so the
  allocator can never reuse that freed space for the vector's next request.
  With f < phi, after a few growths the freed blocks together are big enough
  (if they're adjacent) to be reused. libstdc++ and libc++ pick 2 (fewer
  reallocations), MSVC and folly pick 1.5 (better reuse).
  `can_reuse_freed_space` computes when this first happens.
* **Peak memory at growth** is old + new capacity, about 3x the size for f=2.
  At 1 GB of ticks that's an OOM risk, and it shows up as a big latency spike
  (fresh pages fault in, see Module 6).
* `reserve(n)`: allocates capacity and constructs nothing. Then use
  `push_back`/`emplace_back`. `resize(n)`: constructs n elements (value-init),
  then you index-assign. Mixing them up (reserve, then `v[i] = x`) is UB.
* `shrink_to_fit` is a non-binding request. `clear()` keeps the capacity.
  `v = {}` or `swap` with an empty vector frees it.
* `emplace_back(args...)` constructs in place. For trivially copyable types
  it's the same as `push_back`.
* Growth invalidates all iterators, pointers and references (lesson 2.7).

C++ -> Python
-------------
* CPython `list` over-allocates with
  `new_allocated = (n + (n >> 3) + 6) & ~3`, about 1.125x plus a constant
  (3.12). `cpython_list_capacity` reproduces it, and `check()` verifies it
  against `sys.getsizeof`. That small factor is more reallocation work per
  append, but each step only copies pointers, and `realloc` can often grow
  in place.
* **`np.append` is not push_back.** It allocates and copies the whole array on
  every call, so a loop of appends is O(n^2). Preallocate (`np.empty(n)`),
  collect into a Python list and convert once, or use chunked buffers.
* `array.array` grows like list. `bytearray` grows by about 1.125x as well.

Say it out loud
---------------
"Geometric growth makes total copying a geometric series: about n moves
at 2x, 2n at 1.5x, so amortized O(1). Factors below phi let freed blocks be reused.
reserve allocates without constructing; resize constructs. On a hot path I
reserve the worst case once, because the growing iteration is a latency spike
and peak memory is old + new."

Checkpoint
----------
Q: You `reserve(1000)` then write `v[0] = x`. What's wrong?
A: The size is still 0, so `v[0]` is out of range (UB). Use push_back after
   reserve, or resize first.
"""

from __future__ import annotations

import sys
import timeit


def total_moves(n: int, factor: float) -> int:
    cap, size, moves = 1, 0, 0
    for _ in range(n):
        if size == cap:
            moves += size
            cap = max(cap + 1, int(cap * factor))
        size += 1
    return moves


def can_reuse_freed_space(factor: float, start: int = 16, steps: int = 40) -> int | None:
    """First growth step whose request fits in all previously freed (adjacent) blocks."""
    caps = [start]
    for step in range(1, steps):
        caps.append(int(caps[-1] * factor))
        freed = sum(caps[:-2])  # every block before the one being copied from
        if freed >= caps[-1]:
            return step
    return None


def cpython_list_capacity(n: int) -> int:
    """Capacity after appending one element to a full list of length n - 1 (CPython 3.12)."""
    return (n + (n >> 3) + 6) & ~3


def measured_capacities(limit: int) -> list[tuple[int, int]]:
    """(length that triggered growth, capacity from getsizeof) for a real list."""
    lst: list[int] = []
    ptr = 8  # bytes per PyObject* slot
    base = sys.getsizeof(lst)
    out, last = [], base
    for i in range(limit):
        lst.append(i)
        size = sys.getsizeof(lst)
        if size != last:
            out.append((len(lst), (size - base) // ptr))
            last = size
    return out


def numpy_append_vs_prealloc(n: int) -> tuple[float, float]:
    import numpy as np

    def appending():
        a = np.empty(0, dtype=np.int64)
        for i in range(n):
            a = np.append(a, i)  # O(n) copy each time
        return a

    def prealloc():
        a = np.empty(n, dtype=np.int64)
        for i in range(n):
            a[i] = i
        return a

    return (min(timeit.repeat(appending, number=1, repeat=3)),
            min(timeit.repeat(prealloc, number=1, repeat=3)))


def main() -> None:
    n = 1_000_000
    for f in (2.0, 1.5, 1.125):
        print(f"factor {f:5}: {total_moves(n, f) / n:4.2f} moves per element; freed space reusable at step {can_reuse_freed_space(f)}")
    print("CPython list growth (len -> capacity):", measured_capacities(100)[:8])
    try:
        a, p = numpy_append_vs_prealloc(5_000)
        print(f"5,000 elements: np.append loop {a * 1e3:6.1f} ms vs preallocated {p * 1e3:5.2f} ms")
    except ImportError:
        pass


def check() -> None:
    assert abs(total_moves(1 << 16, 2.0) / (1 << 16) - 1.0) < 0.01  # about n moves (n/2 + n/4 + ...)
    assert total_moves(10_000, 1.5) > total_moves(10_000, 2.0)
    assert can_reuse_freed_space(2.0) is None and can_reuse_freed_space(1.5) is not None
    if sys.implementation.name == "cpython" and sys.version_info >= (3, 9):
        for length, cap in measured_capacities(200):
            assert cap == cpython_list_capacity(length), (length, cap)


if __name__ == "__main__":
    main()
