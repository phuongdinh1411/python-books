"""Set-Associative Cache Simulator.

Source: https://algo.monster/problems/quant_ps_cache_simulator (C++ original)

Problem
-------
Simulate an N-way set-associative, write-back cache with LRU replacement and
an optional next-line prefetcher. Input: cache_size, line_size,
associativity, prefetch (0/1), command count, then `R addr` / `W addr`
(hex). num_sets = cache_size / (line_size * ways), line = addr // line_size,
set = line % num_sets, tag = line // num_sets.

    HIT set tag [PREFETCHED]
    MISS set tag [EVICT old [WRITEBACK]]
    PREFETCH set tag [EVICT old [WRITEBACK]]    after a demand miss on L, fill
                                                L+1 if it isn't already cached
    TOTAL hits H misses M evictions E [prefetches P prefetch_hits Q]

A write marks the line dirty (a write miss fills first, then marks it). A
dirty eviction appends WRITEBACK. A prefetched line is clean, becomes MRU,
and its first demand hit prints PREFETCHED.

C++ -> Python
-------------
You can't observe the cache from Python, but you pay for it: iterating a
NumPy array in C order versus with a large stride can differ by 10x.
`functools.lru_cache` and `OrderedDict` are the software versions of one LRU
set.

Approach
--------
One OrderedDict per set (tag -> [dirty, prefetched]), ordered LRU -> MRU.
Each access is O(1).
"""

from __future__ import annotations

import sys
from collections import OrderedDict


def process_commands(cache_size, line_size, associativity, prefetch, commands) -> list[str]:
    num_sets = cache_size // (line_size * associativity)
    sets = [OrderedDict() for _ in range(num_sets)]
    hits = misses = evictions = prefetches = prefetch_hits = 0
    out: list[str] = []

    def fill(line: int, dirty: bool, prefetched: bool) -> str:
        nonlocal evictions
        s, tag = line % num_sets, line // num_sets
        ways = sets[s]
        suffix = ""
        if len(ways) >= associativity:
            old, (old_dirty, _) = ways.popitem(last=False)
            evictions += 1
            suffix = f" EVICT {hex(old)}" + (" WRITEBACK" if old_dirty else "")
        ways[tag] = [dirty, prefetched]
        return suffix

    for cmd in commands:
        op, addr = cmd.split()
        line = int(addr, 16) // line_size
        s, tag = line % num_sets, line // num_sets
        ways = sets[s]
        if tag in ways:
            hits += 1
            entry = ways[tag]
            ways.move_to_end(tag)
            mark = ""
            if entry[1]:
                entry[1] = False
                prefetch_hits += 1
                mark = " PREFETCHED"
            if op == "W":
                entry[0] = True
            out.append(f"HIT {s} {hex(tag)}{mark}")
            continue
        misses += 1
        out.append(f"MISS {s} {hex(tag)}" + fill(line, op == "W", False))
        if prefetch:
            nxt = line + 1
            ns, ntag = nxt % num_sets, nxt // num_sets
            if ntag not in sets[ns]:
                prefetches += 1
                out.append(f"PREFETCH {ns} {hex(ntag)}" + fill(nxt, False, True))

    total = f"TOTAL hits {hits} misses {misses} evictions {evictions}"
    if prefetch:
        total += f" prefetches {prefetches} prefetch_hits {prefetch_hits}"
    out.append(total)
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cs, ls, assoc, pf, n = (int(x) for x in lines[:5])
    return "".join(x + "\n" for x in process_commands(cs, ls, assoc, pf, lines[5 : 5 + n]))


SAMPLE_IN = """128
16
2
0
6
R 0x0
R 0x40
R 0x4
R 0x80
R 0x44
R 0x88
"""
SAMPLE_OUT = """MISS 0 0x0
MISS 0 0x1
HIT 0 0x0
MISS 0 0x2 EVICT 0x1
MISS 0 0x1 EVICT 0x0
HIT 0 0x2
TOTAL hits 2 misses 4 evictions 2
"""

# Own case: a write-back of a dirty line, plus a next-line prefetch and its hit.
EXTRA_CASES = [
    (
        "64\n16\n1\n1\n4\nW 0x0\nR 0x10\nR 0x40\nR 0x0\n",
        "MISS 0 0x0\nPREFETCH 1 0x0\nHIT 1 0x0 PREFETCHED\n"
        "MISS 0 0x1 EVICT 0x0 WRITEBACK\nPREFETCH 1 0x1 EVICT 0x0\n"
        "MISS 0 0x0 EVICT 0x1\nPREFETCH 1 0x0 EVICT 0x1\n"
        "TOTAL hits 1 misses 3 evictions 4 prefetches 3 prefetch_hits 1\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
