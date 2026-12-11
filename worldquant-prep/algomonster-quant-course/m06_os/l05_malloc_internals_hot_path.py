"""malloc Internals and the Hot Path.

Source: https://algo.monster/courses/quant/quant_malloc_internals_hot_path
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"What does `malloc(48)` actually do in glibc? Why is it usually 20 ns but
sometimes 50 us? Would you switch to jemalloc, tcmalloc or mimalloc?"

Model
-----
* Allocators share one shape: **size classes** (round the request up),
  **thread-local caches** as the lock-free fast path, a **central/arena**
  layer behind them with locks, and the **OS** behind that (`brk`/`mmap`,
  which means page faults, lesson 6.2).
* glibc ptmalloc2 (malloc(48), roughly):
    1. **tcache** (per thread, 7 chunks per size class by default, 64 classes
       up to ~1 KiB): pop a singly linked list. ~20 ns, no lock;
    2. **fastbins / smallbins** in the thread's **arena** (locked; there are
       multiple arenas to reduce contention, default 8 x cores);
    3. unsorted/large bins with coalescing: searching and splitting;
    4. top chunk extension (`brk`), or `mmap` for requests ≥
       `M_MMAP_THRESHOLD` (128 KiB initially, dynamic). That means a syscall
       plus page faults on touch, and `free` may `munmap` (a TLB shootdown).
* **Tail-latency sources**: tcache miss leading to arena lock contention,
  coalescing and bin searches, the OS calls, `malloc_trim`/top-chunk trimming
  returning memory and faulting it back later, and **remote frees** (memory
  freed by a different thread than the one that allocated it, which in
  ptmalloc goes back to the *owning* arena under its lock).
* Alternatives:
    - **jemalloc**: per-thread caches plus arenas, size-class slabs, good
      fragmentation behaviour, rich stats;
    - **tcmalloc** (Google): per-CPU caches (restartable sequences), very fast
      small allocations;
    - **mimalloc** (Microsoft): free-list sharding per page, excellent
      locality, fast remote frees.
  Switching (via LD_PRELOAD) often gives 5-30% on allocation-heavy services.
  It doesn't remove the tail: **the HFT answer is no malloc on the hot path**.
  Preallocate, use pools and arenas (lesson 3.5), and allocate at startup.
* Tooling: `malloc_stats()`, `MALLOC_ARENA_MAX`, jemalloc `prof`, heaptrack,
  and malloc hooks in tests that **fail if the hot path allocates**.

C++ -> Python
-------------
* CPython: **pymalloc** for requests ≤ 512 bytes, with blocks in 16-byte size
  classes (8 on old versions), grouped in pools (one size class each) inside
  arenas (1 MiB on 64-bit since 3.10, 256 KiB before). Larger requests go to
  the system `malloc`. `PYTHONMALLOC=malloc` switches pymalloc off (needed
  for Valgrind/ASan). `sys._debugmallocstats()` dumps the state.
* Fragmentation: an arena is returned to the OS only when **all** its pools
  are empty, so one surviving object pins 1 MiB. Long-running services with
  churn often show RSS that never shrinks (use jemalloc via LD_PRELOAD and
  avoid long-lived small objects mixed with churn).
* `SizeClassAllocator` below models the tcache/central/OS tiers and counts
  which path each request takes.

Say it out loud
---------------
"malloc rounds to a size class and pops a thread-cache free list, ~20 ns.
Misses go to a locked arena, then to the OS with syscalls and page faults.
Those rare slow paths and remote frees are the tail. jemalloc/tcmalloc/mimalloc
raise the median and reduce contention, but on the hot path we allocate
nothing: everything is pooled or preallocated at startup."

Checkpoint
----------
Q: A producer thread allocates messages and a consumer thread frees them. Why
   can that be slow in ptmalloc, and what would you do?
A: Every free is remote: it returns the chunk to the producer's arena under
   its lock, contending with the producer's allocations, and the consumer's
   tcache fills with memory it never reuses. Recycle through an SPSC "free
   ring" back to the producer, or use a preallocated pool owned by one side.
"""

from __future__ import annotations

from dataclasses import dataclass, field


def size_class(n: int, granularity: int = 16) -> int:
    return max(granularity, (n + granularity - 1) // granularity * granularity)


@dataclass
class SizeClassAllocator:
    tcache_limit: int = 7
    refill: int = 32  # chunks moved from central to the OS-backed slab at a time
    tcache: dict[int, list[int]] = field(default_factory=dict)
    central: dict[int, list[int]] = field(default_factory=dict)
    paths: dict[str, int] = field(default_factory=lambda: {"tcache": 0, "central": 0, "os": 0})
    _next: int = 0

    def malloc(self, n: int) -> int:
        c = size_class(n)
        tc = self.tcache.setdefault(c, [])
        if tc:
            self.paths["tcache"] += 1
            return tc.pop()
        central = self.central.setdefault(c, [])
        if central:
            self.paths["central"] += 1
            return central.pop()
        self.paths["os"] += 1  # grow: carve a new slab of `refill` chunks
        base = self._next
        self._next += c * self.refill
        central.extend(base + i * c for i in range(1, self.refill))
        return base

    def free(self, addr: int, n: int) -> None:
        c = size_class(n)
        tc = self.tcache.setdefault(c, [])
        if len(tc) < self.tcache_limit:
            tc.append(addr)
        else:
            self.central.setdefault(c, []).append(addr)  # locked path


def steady_state(batch: int, rounds: int = 100) -> dict[str, int]:
    """Allocate `batch` 48-byte messages, free them all, repeat."""
    a = SizeClassAllocator()
    for _ in range(rounds):
        addrs = [a.malloc(48) for _ in range(batch)]
        for p in addrs:
            a.free(p, 48)
    return a.paths


def main() -> None:
    print("size classes:", {n: size_class(n) for n in (1, 16, 17, 48, 500)})
    for batch in (4, 7, 50):
        print(f"batches of {batch:2}: {steady_state(batch)}")
    print("Batches above the tcache depth spill to the locked central lists every round.")


def check() -> None:
    assert size_class(1) == 16 and size_class(17) == 32 and size_class(48) == 48
    small = steady_state(5)
    assert small["os"] == 1 and small["central"] == 4 and small["tcache"] == 5 * 100 - 5
    big = steady_state(50)
    assert big["central"] > 40 * 99  # most requests hit the locked layer
    a = SizeClassAllocator()
    p = a.malloc(48)
    a.free(p, 48)
    assert a.malloc(40) == p  # same size class reuses the chunk (LIFO)


if __name__ == "__main__":
    main()
