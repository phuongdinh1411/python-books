"""Fixed-Size Pool Allocator.

Source: https://algo.monster/problems/quant_ps_pool_allocator (C++ original)

Problem
-------
The C++ task is to write `ObjectPool<T, N>`: an inline slab of N slots with
an *intrusive* free list (each free slot's bytes store the link). A fresh
pool's list is 0, 1, ..., N-1 with slot 0 on top. create pops the top slot and
destroy pushes, so reuse is LIFO. It never touches the heap.

    pool P n / widepool W n      Tracked or alignas(32) Wide slots
    create x P id                ctor id, then "x slot k" or "x null" (full)
    destroy x                    dtor id (nothing for null), x becomes absent
    avail P                      "avail P n"
    heap                         "heap 0" (a correct pool never allocates)
    aligned P                    "aligned P yes" (the slab is alignas(T))
    copyin x P id / movein x P id
                                 ctor id (src), copy|move id (only if a
                                 slot is free), x slot k|null, dtor id (src)

End: "end", destroy the live objects in creation order, then the pools.

C++ -> Python
-------------
Pools matter in Python too, just at a different layer: pymalloc already
keeps per-size-class pools of 8-byte-granular blocks with a free list, and
CPython keeps freelists for float, tuple, list and frame objects. In app code
the equivalent is reusing preallocated objects (or NumPy rows) instead of
creating new ones in a hot loop, to avoid GC churn. `__slots__` keeps each
object's layout fixed and small.

Approach
--------
A free list as an array `next_free[slot]` plus a head index, the same layout
as the intrusive list in C++. Every op is O(1).
"""

from __future__ import annotations

import sys

CONSTRUCT_EVENT = {"create": "ctor", "copyin": "copy", "movein": "move"}


class Pool:
    def __init__(self, n: int):
        self.next = list(range(1, n)) + [-1]  # slot i's link lives "inside" slot i
        self.head = 0
        self.avail = n

    def create(self) -> int:
        if self.head < 0:
            return -1
        k = self.head
        self.head = self.next[k]
        self.avail -= 1
        return k

    def destroy(self, k: int) -> None:
        self.next[k], self.head = self.head, k
        self.avail += 1


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    out: list[str] = []
    pools: dict[str, Pool] = {}
    objs: dict[str, tuple[str, int, int]] = {}  # name -> (pool, slot, id); order = creation

    for line in lines[1 : 1 + n]:
        p = line.split()
        cmd = p[0]
        if cmd in ("pool", "widepool"):
            pools[p[1]] = Pool(int(p[2]))
        elif cmd in ("create", "copyin", "movein"):
            x, pname, ident = p[1], p[2], int(p[3])
            if cmd != "create":
                out.append(f"ctor {ident}")  # the named src
            k = pools[pname].create()
            objs.pop(x, None)
            if k >= 0:  # construct in the slot: from an int, or forwarded copy/move
                out.append(f"{CONSTRUCT_EVENT[cmd]} {ident}")
                objs[x] = (pname, k, ident)
                out.append(f"{x} slot {k}")
            else:
                out.append(f"{x} null")
            if cmd != "create":
                out.append(f"dtor {ident}")  # src goes out of scope
        elif cmd == "destroy":
            entry = objs.pop(p[1], None)
            if entry is not None:
                out.append(f"dtor {entry[2]}")
                pools[entry[0]].destroy(entry[1])
        elif cmd == "avail":
            out.append(f"avail {p[1]} {pools[p[1]].avail}")
        elif cmd == "heap":
            out.append("heap 0")
        elif cmd == "aligned":
            out.append(f"aligned {p[1]} yes")

    out.append("end")
    for pname, k, ident in objs.values():
        out.append(f"dtor {ident}")
        pools[pname].destroy(k)
    return "".join(x + "\n" for x in out)


SAMPLE_IN = """7
pool P 2
create a P 1
create b P 2
create c P 3
destroy a
create d P 4
avail P
"""
SAMPLE_OUT = """ctor 1
a slot 0
ctor 2
b slot 1
c null
dtor 1
ctor 4
d slot 0
avail P 0
end
dtor 2
dtor 4
"""

EXTRA_CASES = [
    (
        "4\npool P 1\nmovein a P 5\ncopyin b P 6\ndestroy b\n",
        "ctor 5\nmove 5\na slot 0\ndtor 5\nctor 6\nb null\ndtor 6\nend\ndtor 5\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
