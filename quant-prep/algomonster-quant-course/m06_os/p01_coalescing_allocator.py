"""Coalescing Memory Allocator.

Source: https://algo.monster/problems/quant_ps_coalescing_allocator (C++ original)

Problem
-------
Manage one arena [0, N). Input: N, command count, commands.

    ALLOC size   first fit by address: carve from the start of the
                 lowest-addressed free block that fits, and print the address
                 (or FAIL)
    FREE addr    release that allocation (the allocator remembers its size)
                 and coalesce it with touching free neighbours, so no two
                 free blocks ever touch

C++ -> Python
-------------
This is a miniature malloc with boundary-tag coalescing. CPython's pymalloc
avoids most of this work by using size-class pools for objects of 512 bytes
or less and handing larger ones to the system malloc. Python code meets the
same ideas when it manages a `bytearray` / `mmap` / shared-memory arena by
hand, e.g. a ring of message slots or an Arrow buffer pool.

Approach
--------
Keep the free blocks as sorted parallel lists (starts, ends) and use `bisect`
for the neighbours on FREE. ALLOC's first-fit scan is O(#free blocks), the
honest cost of first fit. A segment tree over the max free length would make
it O(log n).
"""

from __future__ import annotations

import bisect
import sys


def process_commands(arena_size: int, commands: list[str]) -> list[str]:
    starts, ends = [0], [arena_size]  # free blocks [start, end), sorted, never touching
    sizes: dict[int, int] = {}
    out: list[str] = []
    for line in commands:
        op, arg = line.split()
        x = int(arg)
        if op == "ALLOC":
            for i, (s, e) in enumerate(zip(starts, ends)):
                if e - s >= x:
                    if e - s == x:
                        del starts[i], ends[i]
                    else:
                        starts[i] = s + x
                    sizes[s] = x
                    out.append(str(s))
                    break
            else:
                out.append("FAIL")
        else:  # FREE
            s, e = x, x + sizes.pop(x)
            i = bisect.bisect_left(starts, s)
            if i < len(starts) and starts[i] == e:  # merge with the right neighbour
                e = ends[i]
                del starts[i], ends[i]
            if i > 0 and ends[i - 1] == s:  # merge with the left neighbour
                ends[i - 1] = e
            else:
                starts.insert(i, s)
                ends.insert(i, e)
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n, q = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_commands(n, lines[2 : 2 + q]))


SAMPLE_IN = """6
4
ALLOC 4
ALLOC 3
ALLOC 2
ALLOC 1
"""
SAMPLE_OUT = """0
FAIL
4
FAIL
"""

EXTRA_CASES = [
    ("7\n5\nALLOC 3\nALLOC 4\nFREE 0\nFREE 3\nALLOC 7\n", "0\n3\n0\n"),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
