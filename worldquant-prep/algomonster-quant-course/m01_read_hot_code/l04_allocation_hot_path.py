"""Allocation in the Hot Path.

Source: https://algo.monster/courses/quant/quant_allocation_hot_path (C++)

Interview prompt
----------------
"There's no `new` in this function. Can `recent_updates.push_back(update)`
still allocate, and why does it matter on a hot path?"

Model
-----
* Locals use automatic storage: a stack-pointer bump on entry, released on
  return. Heap blocks come from the allocator and live until freed.
* The allocator's fast path pops a chunk off a per-size-class free list. The
  slow path (empty list, cross-thread refill, OS pages) can be 100-1000x
  slower. You can't tell from the source line which path you'll get. Those
  rare slow calls are your **latency tail**, and mixed sizes cause
  **fragmentation**.
* `std::vector` is `{size, capacity, data*}`. While `size < capacity`,
  `push_back` writes in place. At `size == capacity` it allocates a bigger
  buffer, moves every element, frees the old buffer, and then writes. Amortized
  O(1) is an average. The iteration that triggers growth pays O(n).
* Hidden allocators: container growth, `unordered_map` node insert and rehash,
  string concatenation, `std::function` with a large capture.
* Fix: `reserve(n)` before the loop, and reuse the buffer across batches with
  `clear()`, which keeps the capacity. Each `push_back` still copies its
  element. `reserve` removes only the reallocate-and-move work.

C++ -> Python
-------------
* `list.append` is `push_back` with roughly 1.125x over-allocation instead of
  2x, so it grows more often with smaller steps. `cpython_list_growth` finds
  the lengths where the buffer was reallocated, using `sys.getsizeof`.
* **Gotcha:** `list.clear()` frees the buffer (getsizeof goes back to the
  empty size), unlike `std::vector::clear()`. To reuse capacity, preallocate
  `[None] * n` or an `array`/NumPy buffer and keep your own length index.
  `PreallocatedTape` does that.
* There's no `reserve` for list. `[None] * n` or `np.empty(n)` is the
  equivalent.
* In Python, nearly every iteration allocates (ints above 256, floats, tuples,
  bound methods). pymalloc's free lists keep that cheap. The practical goal is
  fewer allocations per update, and `tracemalloc` counts them.
* Python's own tail-latency source is the **cyclic GC**. Through 3.13,
  every 700 net container allocations (tuples, lists, dicts, objects) trigger
  a gen-0 collection, and some of those escalate to full collections (3.14's
  incremental GC uses a 2000 threshold and smaller old-gen steps). `main()` counts
  them with `gc.callbacks`. Hot services often call `gc.freeze()` after
  startup, raise thresholds, or disable the GC around the hot loop.
  Note that `timeit` disables the GC by default, which hides this cost
  (a cost-model Q6 trap). `setup="gc.enable()"` brings it back.
* The demo also shows that the allocation-free version isn't automatically
  faster in CPython. A method call per row costs more than a tuple from the
  free list. The fastest option moves the whole loop into C (NumPy) and does
  both.

Say it out loud
---------------
* "What can allocate in this loop?" -> "container growth, map insert/rehash,
  string building, type-erased callables."
* "How do you remove vector growth from the hot path?" -> "reserve up front,
  reuse the buffer across batches."
* "Does reserve make push_back free?" -> "No, it still constructs or copies
  the element. It only removes the reallocation."

Checkpoint: at `size == capacity`, `push_back` allocates a bigger buffer and
moves every existing element before inserting the new one.
"""

from __future__ import annotations

import gc
import sys
import timeit
import tracemalloc
from array import array
from dataclasses import dataclass, field


@dataclass
class VectorModel:
    """Counts what std::vector<T>::push_back does to the allocator."""

    growth: float = 2.0
    size: int = 0
    capacity: int = 0
    allocations: int = 0
    frees: int = 0
    element_moves: int = 0
    growth_at: list[int] = field(default_factory=list)  # sizes that triggered growth

    def _reallocate(self, new_cap: int) -> None:
        self.allocations += 1
        if self.capacity:
            self.frees += 1
        self.element_moves += self.size
        self.capacity = new_cap

    def reserve(self, n: int) -> None:
        if n > self.capacity:
            self._reallocate(n)

    def push_back(self) -> None:
        if self.size == self.capacity:
            self.growth_at.append(self.size)
            # at least +1, or growth < 2 stalls at capacity 1 (MSVC 1.5: 1 -> 2)
            self._reallocate(max(self.capacity + 1, int(self.capacity * self.growth)))
        self.size += 1

    def clear(self) -> None:  # destroys elements, keeps the buffer
        self.size = 0


def simulate(n: int, reserve: int = 0, growth: float = 2.0) -> VectorModel:
    v = VectorModel(growth=growth)
    if reserve:
        v.reserve(reserve)
    for _ in range(n):
        v.push_back()
    return v


def cpython_list_growth(n: int) -> list[int]:
    """List lengths at which `append` reallocated the buffer (CPython detail)."""
    lst: list[int] = []
    last, grew_at = sys.getsizeof(lst), []
    for i in range(n):
        lst.append(i)
        size = sys.getsizeof(lst)
        if size != last:
            grew_at.append(len(lst))
            last = size
    return grew_at


class PreallocatedTape:
    """reserve() + clear()-keeps-capacity, which plain `list` can't give you."""

    def __init__(self, capacity: int) -> None:
        self.prices = array("q", bytes(8 * capacity))  # one allocation, up front
        self.qtys = array("i", bytes(4 * capacity))
        self.size = 0

    def push(self, price: int, qty: int) -> None:
        if self.size == len(self.prices):
            raise OverflowError("tape full: size it for the worst batch")
        self.prices[self.size] = price
        self.qtys[self.size] = qty
        self.size += 1

    def clear(self) -> None:
        self.size = 0  # keep the buffers


def allocations_in(fn, *args) -> int:
    """Number of live blocks `fn` leaves allocated (tracemalloc snapshot diff)."""
    tracemalloc.start()
    before = tracemalloc.take_snapshot()
    result = fn(*args)
    after = tracemalloc.take_snapshot()
    tracemalloc.stop()
    del result
    return sum(s.count_diff for s in after.compare_to(before, "filename") if s.count_diff > 0)


def main() -> None:
    for label, v in (("no reserve", simulate(1000)), ("reserve(1000)", simulate(1000, reserve=1000))):
        print(f"vector {label:>14}: allocations={v.allocations:2} moves={v.element_moves:4}")
    print("std::vector (2x) grows at sizes:", simulate(100).growth_at)
    print("CPython list grows at lengths:  ", cpython_list_growth(100))
    lst = list(range(1000))
    lst.clear()
    print(f"list.clear() -> getsizeof {sys.getsizeof(lst)} == empty {sys.getsizeof([])}: buffer freed")

    n = 100_000

    def grow() -> list[tuple[int, int]]:
        out = []
        for i in range(n):
            out.append((19_000 + i, 100))  # a tuple and an int per row, plus growth
        return out

    tape = PreallocatedTape(n)

    def reuse() -> PreallocatedTape:
        tape.clear()
        for i in range(n):
            tape.push(19_000 + i, 100)
        return tape

    def reuse_inline() -> PreallocatedTape:
        prices, qtys = tape.prices, tape.qtys  # hoist lookups (lesson 6)
        for i in range(n):
            prices[i] = 19_000 + i
            qtys[i] = 100
        tape.size = n
        return tape

    print(f"blocks left by list-of-tuples batch: {allocations_in(grow):,}")
    print(f"blocks left by preallocated tape:    {allocations_in(reuse):,}")
    for fn in (grow, reuse, reuse_inline):
        gc_runs = []
        cb = lambda phase, info: phase == "start" and gc_runs.append(info["generation"])  # noqa: E731
        gc.callbacks.append(cb)
        t = min(timeit.repeat(fn, setup="gc.enable()", number=1, repeat=5))  # timeit disables GC by default
        gc.callbacks.remove(cb)
        print(f"{fn.__name__:>12}: {t / n * 1e9:5.1f} ns per row, {len(gc_runs):3} GC passes in 5 runs")
    try:
        import numpy as np
    except ImportError:
        return
    buf = np.empty(n, dtype=np.int64)  # reserve
    t = min(timeit.repeat(lambda: np.add(np.arange(n), 19_000, out=buf), number=1, repeat=5))
    print(f"{'numpy out=':>12}: {t / n * 1e9:5.1f} ns per row (no per-row objects, no Python loop)")


if __name__ == "__main__":
    main()
