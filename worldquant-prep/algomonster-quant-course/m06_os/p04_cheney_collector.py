"""Cheney's Copying Collector.

Source: https://algo.monster/problems/quant_ps_cheney_collector (C++ original)

Problem
-------
A semispace heap where each object is `addr k T1 v1 ... Tk vk` (a header plus
k fields, each `I value` or `P address`, with P -1 = null). Forward the roots
left to right (copy each object to `free` and advance it by 1 + k), then scan
the copies in order and forward every non-null pointer field. Copy each
object once: the old header keeps a forwarding address, which also handles
sharing and cycles. Output: cells used, the rewritten roots, the copy count,
then each copy as `new_addr k fields...`.

C++ -> Python
-------------
CPython doesn't move objects. It uses refcounting plus a non-moving cycle
collector, which is why `id(obj)` (an address) is stable and C extensions
can hold raw pointers. PyPy, the JVM, .NET and V8 use moving collectors like
this one, which is why they need handles or forwarding. Cheney's BFS is also
a neat "graph copy with a visited map" interview question.

Approach
--------
`forward[old_addr] = new_addr`. The to-space list is itself the BFS queue,
and the scan pointer walks it. O(live cells).
"""

from __future__ import annotations

import sys


def cheney_gc(heap_size: int, root_count: int, roots: list[int], objects: list[str]):
    objs: dict[int, list[tuple[str, int]]] = {}
    for row in objects:
        t = row.split()
        addr, k = int(t[0]), int(t[1])
        objs[addr] = [(t[2 + 2 * i], int(t[3 + 2 * i])) for i in range(k)]

    forward: dict[int, int] = {}
    copies: list[list] = []  # [new_addr, fields] in copy order
    free = 0

    def fwd(addr: int) -> int:
        nonlocal free
        if addr == -1:
            return -1
        if addr not in forward:  # record forwarding BEFORE scanning fields
            forward[addr] = free
            copies.append([free, list(objs[addr])])
            free += 1 + len(objs[addr])
        return forward[addr]

    new_roots = [fwd(r) for r in roots[:root_count]]
    scan = 0
    while scan < len(copies):
        fields = copies[scan][1]
        for i, (typ, v) in enumerate(fields):
            if typ == "P":
                fields[i] = ("P", fwd(v))
        scan += 1

    out = [str(free), " ".join(map(str, new_roots)), str(len(copies))]
    for addr, fields in copies:
        out.append(" ".join([str(addr), str(len(fields))] + [f"{t} {v}" for t, v in fields]))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    h, r = int(lines[0]), int(lines[1])
    roots = [int(x) for x in lines[2].split()] if r else []
    rest = lines[3:] if r else lines[2:]
    # with R = 0 the roots line may be empty or missing
    if r == 0 and rest and not rest[0].strip():
        rest = rest[1:]
    n = int(rest[0])
    return "".join(x + "\n" for x in cheney_gc(h, r, roots, rest[1 : 1 + n]))


SAMPLE_IN = """20
2
0 9
4
0 2 P 6 I 7
6 1 P -1
9 1 I 42
12 1 I 99
"""
SAMPLE_OUT = """7
0 3
3
0 2 P 5 I 7
3 1 I 42
5 1 P -1
"""

# Own case (Part 2): a self-loop and a shared child reached twice.
EXTRA_CASES = [
    (
        "20\n2\n0 0\n2\n0 2 P 0 P 5\n5 1 I 1\n",
        "5\n0 0\n2\n0 2 P 0 P 3\n3 1 I 1\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
