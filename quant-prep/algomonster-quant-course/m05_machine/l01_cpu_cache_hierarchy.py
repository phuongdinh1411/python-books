"""The CPU Cache Hierarchy.

Source: https://algo.monster/courses/quant/quant_cpu_cache_hierarchy (C++)

Interview prompt
----------------
"Why does a cache miss cost so much more than a hit?", "How does a cache map
an address to a slot?" and "How big is this working set?"

Model
-----
* The CPU computes only on registers. Each level below is bigger and slower:
  L1 (private, tens of KB, a few cycles), L2 (private, hundreds of KB to a
  couple of MB), L3 (shared, MBs to tens of MBs), DRAM (GBs, roughly 100x an L1
  hit). This exists because of the **memory wall**: cores got faster much
  sooner than DRAM did.
* A miss walks down the levels until one has the line, paying each level it
  visits. The unit that moves is the 64-byte line.
* Size the working set by multiplying: 1,000 x 32-byte `MarketUpdate` = 32 KB
  (about L1), 10,000 = 320 KB (L2), 1,000,000 = 32 MB (L3 or DRAM). The same
  `for` loop lands in different hardware.
* **Set-associative lookup**: address = tag | set index | offset. For a 32 KB,
  8-way cache with 64 B lines: 512 lines, 64 sets, offset = bits 5..0,
  set = bits 11..6, tag = the rest. `0x1048` -> offset 8, set 1. The hardware
  goes straight to one set and compares its 8 tags in parallel.
* **Conflict misses**: the set bits repeat every 64 x 64 = 4096 bytes, so a
  4 KiB stride puts every access in set 0. Nine such lines (576 bytes, under
  2% of L1) thrash an 8-way set while the other 63 sets sit empty. Avoid
  power-of-two strides (pad rows, for example).
* The lesson's pointer-chase benchmark (`p = next[p]` over a shuffled cycle)
  shows ns-per-hop rising in steps as the array outgrows L1, L2 and L3. At
  16 MB, TLB misses (Module 6) add to it.

C++ -> Python
-------------
* `split_address` and `SetAssocCache` are exact models and don't depend on
  the language. Module 5's Set-Associative Cache Simulator problem builds the
  full version: `p01_cache_simulator.py` in this module.
* Measuring the hierarchy from pure Python is hard. Each `p = nxt[p]` is about
  20-40 ns of interpreter work, so the L1 and L2 steps disappear and only the
  DRAM step shows. `chase_ns` uses NumPy for the index array and still steps
  in Python, so read the numbers for their shape, not their size.
* The power-of-two trap is real in NumPy. `a[:, j]` on a `(N, 1024)` float32
  array strides exactly 4 KiB. Padding the row to 1040 columns spreads the
  accesses across sets. `main()` times both.
* Get real cache counters with `perf stat -e cache-misses` (Linux) around a
  Python process, or with Instruments on macOS.

Say it out loud
---------------
* "Miss vs hit?" -> "A hit is L1 in nanoseconds. A miss walks L2, L3, DRAM,
  and DRAM is about 100x."
* "Address to slot?" -> "tag | set | offset. Index one set, compare its tags
  in parallel. Power-of-two strides pile into one set, giving conflict misses."
* "Working-set sizing?" -> "struct size x hot count. 1,000 x 32 B = 32 KB
  fits L1, a million = 32 MB spills to L3 or DRAM."

Checkpoint: the vector beats the list because its records share lines that
stream into L1, while the list's scattered nodes miss toward DRAM.
"""

from __future__ import annotations

import random
import time
from collections import OrderedDict


def split_address(addr: int, cache_bytes: int = 32 * 1024, line: int = 64,
                  ways: int = 8) -> tuple[int, int, int]:
    """(tag, set_index, offset) for a set-associative cache. Sizes are powers of 2."""
    sets = cache_bytes // line // ways
    offset_bits = line.bit_length() - 1
    set_bits = sets.bit_length() - 1
    offset = addr & (line - 1)
    set_index = (addr >> offset_bits) & (sets - 1)
    tag = addr >> (offset_bits + set_bits)
    return tag, set_index, offset


class SetAssocCache:
    """LRU per set. `access(addr)` returns True on a hit."""

    def __init__(self, cache_bytes: int = 32 * 1024, line: int = 64, ways: int = 8) -> None:
        self.cache_bytes, self.line, self.ways = cache_bytes, line, ways
        self.sets: dict[int, OrderedDict[int, None]] = {}
        self.hits = self.misses = 0

    def access(self, addr: int) -> bool:
        tag, s, _ = split_address(addr, self.cache_bytes, self.line, self.ways)
        ways = self.sets.setdefault(s, OrderedDict())
        if tag in ways:
            ways.move_to_end(tag)
            self.hits += 1
            return True
        self.misses += 1
        ways[tag] = None
        if len(ways) > self.ways:
            ways.popitem(last=False)
        return False


def strided_loop(stride: int, n_lines: int = 9, rounds: int = 10, **cache_kw) -> SetAssocCache:
    """Touch n_lines addresses `stride` apart, `rounds` times."""
    cache = SetAssocCache(**cache_kw)
    for _ in range(rounds):
        for k in range(n_lines):
            cache.access(k * stride)
    return cache


TYPICAL_LEVELS = (("L1", 48 * 1024), ("L2", 2 * 1024 * 1024), ("L3", 32 * 1024 * 1024))


def working_set(count: int, sizeof: int = 32, levels=TYPICAL_LEVELS) -> tuple[int, str]:
    """Bytes touched and the first level that fits them (sizes are assumptions)."""
    total = count * sizeof
    for name, size in levels:
        if total <= size:
            return total, name
    return total, "DRAM"


def chase_ns(n_bytes: int, hops: int = 300_000, seed: int = 12345) -> float:
    """Pointer chase over a random cycle stored in a NumPy uint32 array."""
    import numpy as np

    n = n_bytes // 4
    perm = np.random.default_rng(seed).permutation(n).astype(np.uint32)
    nxt = np.empty(n, dtype=np.uint32)
    nxt[perm[:-1]] = perm[1:]
    nxt[perm[-1]] = perm[0]
    step = memoryview(nxt)  # indexes the raw buffer: no list of boxed ints
    p = 0
    for _ in range(min(n, hops)):  # warm-up
        p = step[p]
    t0 = time.perf_counter_ns()
    for _ in range(hops):
        p = step[p]
    return (time.perf_counter_ns() - t0) / hops


def main() -> None:
    print("split 0x1048 (32 KiB, 8-way, 64 B):", dict(zip(("tag", "set", "offset"), split_address(0x1048))))
    for stride in (4096, 4096 + 64):
        c = strided_loop(stride)
        print(f"9 lines x 10 rounds, stride {stride:4}: {c.misses:2} misses {c.hits:2} hits")
    for count in (1_000, 10_000, 1_000_000):
        total, level = working_set(count)
        print(f"{count:>9,} MarketUpdates = {total:>11,} B -> fits {level}")

    try:
        import numpy as np
    except ImportError:
        return
    print("pointer chase from Python (interpreter overhead hides L1/L2):")
    for kb in (16, 256, 4096, 65536):
        print(f"  {kb:6} KB: {chase_ns(kb * 1024):5.1f} ns per hop")

    rows = 4096
    for cols in (1024, 1040):  # 1024 float32 = 4 KiB rows: every column access hits one set
        a = np.ones((rows, cols), dtype=np.float32)
        t0 = time.perf_counter()
        for j in range(0, 1024, 4):
            a[:, j].sum()
        print(f"column sums, row = {cols * 4} B: {(time.perf_counter() - t0) * 1e3:6.1f} ms")


if __name__ == "__main__":
    main()
