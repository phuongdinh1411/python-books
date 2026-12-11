"""pmr, Allocators, and Object Pools.

Source: https://algo.monster/courses/quant/quant_pmr_allocators_pools
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Every message builds a few small vectors and strings. How do you take malloc
off the hot path without rewriting every container?"

Model
-----
* **Polymorphic memory resources** (`<memory_resource>`, C++17): containers
  in `std::pmr::` (`pmr::vector`, `pmr::string`, `pmr::unordered_map`) take a
  `memory_resource*` at construction and allocate through it. The allocator
  type doesn't change the container type, so APIs stay simple. It costs one
  virtual call per *allocation*, not per element access.
* Standard resources:
    - `monotonic_buffer_resource`: a **bump allocator**. Allocate = align the
      pointer and advance it. Deallocate = no-op. `release()` frees everything
      at once. Give it a stack/static buffer and per-message work never
      touches malloc. Perfect for "parse a message, compute, discard".
    - `unsynchronized_pool_resource` / `synchronized_pool_resource`: size-class
      pools with free lists, for long-lived mixed objects (single-thread vs
      locked).
    - `null_memory_resource()` as the upstream: throws if the buffer
      overflows, a cheap way to *prove* no hidden heap use in tests.
* **Object pools / free lists**: a fixed-size `Order` pool preallocated at
  startup. Alloc pops the head, free pushes it back. O(1), no locks for a
  single thread, contiguous chunks, stable addresses. This is
  `p06_pool_allocator.py` in this module.
* **Arenas per batch or session**: allocate freely during the unit of work,
  then reset. Lifetimes must be tied to the arena. A pointer that escapes into
  longer-lived state dangles after `release()`, so that's the review checklist.
* Allocator propagation: nested pmr containers pass the resource to their
  elements (`uses_allocator` construction), so `pmr::vector<pmr::string>`
  stays in the arena.

C++ -> Python
-------------
* You can't swap the allocator under `list` or `dict`. CPython already does
  the same job: **pymalloc** serves objects ≤ 512 bytes from per-size-class
  pools inside arenas (bump-like free lists). Type-specific **free lists**
  (floats, tuples, frames, dicts) recycle objects without going back to it.
* The arena pattern in Python is one **preallocated buffer per batch**
  (`bytearray`/NumPy) with a write offset. `BumpArena` below models
  `monotonic_buffer_resource` exactly (alignment included), and `FreeListPool`
  models an object pool over indices.
* Manual object pooling of Python objects rarely helps, because the free lists
  already do it. Reuse *buffers*, not small objects.

Say it out loud
---------------
"Per-message containers draw from a monotonic arena over a preallocated
buffer: allocation is a pointer bump, deallocation a no-op, and release()
resets everything at batch end. Long-lived fixed-size objects come from a
free-list pool. A null upstream in tests proves the hot path never reaches
malloc."

Checkpoint
----------
Q: What does `deallocate` do on a monotonic_buffer_resource?
A: Nothing. Memory is reclaimed only by `release()` or destruction. That's
   why it's fast, and why it's wrong for long-lived churn.
"""

from __future__ import annotations

from dataclasses import dataclass, field


class ArenaExhausted(MemoryError):
    pass


@dataclass
class BumpArena:
    """monotonic_buffer_resource over a fixed buffer with a null upstream."""

    capacity: int
    offset: int = 0
    allocations: int = 0
    buffer: bytearray = field(init=False)

    def __post_init__(self) -> None:
        self.buffer = bytearray(self.capacity)

    def allocate(self, size: int, align: int = 8) -> int:
        start = (self.offset + align - 1) & ~(align - 1)
        if start + size > self.capacity:
            raise ArenaExhausted(f"need {size} at {start}, capacity {self.capacity}")
        self.offset = start + size
        self.allocations += 1
        return start

    def deallocate(self, _offset: int) -> None:
        pass  # monotonic: no-op

    def release(self) -> None:
        self.offset = 0


class FreeListPool:
    """Fixed-size object pool: slot indices threaded through a free list."""

    def __init__(self, slots: int) -> None:
        self.next_free = list(range(1, slots)) + [-1]
        self.head = 0
        self.live = 0

    def alloc(self) -> int:
        if self.head == -1:
            raise MemoryError("pool exhausted")
        slot, self.head = self.head, self.next_free[self.head]
        self.live += 1
        return slot

    def free(self, slot: int) -> None:
        self.next_free[slot], self.head = self.head, slot
        self.live -= 1


def per_message(arena: BumpArena, n_fields: int) -> int:
    for _ in range(n_fields):
        arena.allocate(24)  # e.g. a small pmr::string header
        arena.allocate(1, align=1)
    used = arena.offset
    arena.release()
    return used


def main() -> None:
    arena = BumpArena(4096)
    print("bytes used per 10-field message:", per_message(arena, 10), "| offset after release:", arena.offset)
    print("offsets for sizes 1, 8, 3, 16 (align 8):", [arena.allocate(s) for s in (1, 8, 3, 16)])
    pool = FreeListPool(4)
    a, b = pool.alloc(), pool.alloc()
    pool.free(a)
    print("pool slots:", a, b, "| reused after free:", pool.alloc())


def check() -> None:
    arena = BumpArena(64)
    assert [arena.allocate(s) for s in (1, 8, 3, 16)] == [0, 8, 16, 24]
    assert arena.allocate(1, align=1) == 40
    try:
        arena.allocate(32)
        raise AssertionError("expected exhaustion")
    except ArenaExhausted:
        pass
    arena.release()
    assert arena.allocate(64) == 0
    pool = FreeListPool(2)
    s0, s1 = pool.alloc(), pool.alloc()
    try:
        pool.alloc()
        raise AssertionError
    except MemoryError:
        pass
    pool.free(s0)
    assert pool.alloc() == s0 and pool.live == 2 and s1 == 1


if __name__ == "__main__":
    main()
