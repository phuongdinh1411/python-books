"""Vector Growth Tracker.

Source: https://algo.monster/problems/quant_ps_vector_growth (C++ original)

Problem
-------
The C++ task is to write `Vector<T>` over raw storage (operator new +
placement new) so that a driver can print every allocation and element
event:

    alloc k / free k          a buffer of k elements
    ctor id / copy id / move id / dtor id     (a move zeroes the source's id)

Commands: make s nothrow|throwing, push s id (copy), pushmove s id (move),
emplace s id (ctor), emplacemove s id (move), dup s i (push_back(s[i]):
copy), pop s, clear s, get s i ("s[i] = id"), size s ("s size n cap c"),
drop s, reserve s n, shrink s. End: "end", vectors die in reverse creation
order, then "allocs A frees F".

Growth when full: new capacity = 1 if 0, else 2x. Order matters:
  1. allocate the new buffer
  2. construct the NEW element first (so `dup s 0` still reads a live s[0])
  3. relocate the old elements 0..n-1 with move_if_noexcept: `move` for
     Nothrow, `copy` for Throwing
  4. destroy the old elements 0..n-1 (dtor 0 for moved-from ones)
  5. free the old buffer (if any)
reserve(n) and shrink_to_fit do steps 1, 3, 4, 5 to an exact capacity.
shrink on an empty vector only frees.

C++ -> Python
-------------
CPython's `list` over-allocates by about 1.125x plus a constant, not 2x
(see `list_resize` in listobject.c). It moves *pointers* with `memcpy`, so
elements are never copied or moved, and there's no move_if_noexcept question.
The lesson that carries over is amortized O(1) append and the cost of the
occasional O(n) resize. `[None] * n` preallocation is the Python `reserve`.

Approach
--------
Model the buffer as (capacity, list of ids). The event order follows the
steps above exactly.
"""

from __future__ import annotations

import sys


class Vec:
    def __init__(self, nothrow: bool, sim: Sim):
        self.nothrow, self.sim = nothrow, sim
        self.cap = 0
        self.ids: list[int] = []

    def _relocate_to(self, new_cap: int, new_elem: tuple[str, int] | None) -> None:
        log = self.sim.log
        self.sim.alloc(new_cap)  # 1
        if new_elem is not None:  # 2
            log(f"{new_elem[0]} {new_elem[1]}")
        verb = "move" if self.nothrow else "copy"
        for ident in self.ids:  # 3
            log(f"{verb} {ident}")
        for ident in self.ids:  # 4
            log(f"dtor {0 if self.nothrow else ident}")
        if self.cap:  # 5
            self.sim.free(self.cap)
        self.cap = new_cap

    def append(self, event: str, ident: int) -> None:
        if len(self.ids) == self.cap:
            self._relocate_to(1 if self.cap == 0 else 2 * self.cap, (event, ident))
        else:
            self.sim.log(f"{event} {ident}")
        self.ids.append(ident)

    def destroy_all(self) -> None:
        for ident in self.ids:
            self.sim.log(f"dtor {ident}")
        self.ids.clear()

    def reserve(self, n: int) -> None:
        if n > self.cap:
            self._relocate_to(n, None)

    def shrink(self) -> None:
        if self.cap == len(self.ids):
            return
        if not self.ids:
            self.sim.free(self.cap)
            self.cap = 0
        else:
            self._relocate_to(len(self.ids), None)


class Sim:
    def __init__(self) -> None:
        self.out: list[str] = []
        self.allocs = self.frees = 0

    def log(self, s: str) -> None:
        self.out.append(s)

    def alloc(self, k: int) -> None:
        self.allocs += 1
        self.log(f"alloc {k}")

    def free(self, k: int) -> None:
        self.frees += 1
        self.log(f"free {k}")


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    sim = Sim()
    vecs: dict[str, Vec] = {}
    for line in lines[1 : 1 + n]:
        p = line.split()
        cmd, s = p[0], p[1]
        if cmd == "make":
            vecs[s] = Vec(p[2] == "nothrow", sim)
            continue
        v = vecs[s]
        if cmd == "push":
            v.append("copy", int(p[2]))
        elif cmd in ("pushmove", "emplacemove"):
            v.append("move", int(p[2]))
        elif cmd == "emplace":
            v.append("ctor", int(p[2]))
        elif cmd == "dup":
            v.append("copy", v.ids[int(p[2])])
        elif cmd == "pop":
            sim.log(f"dtor {v.ids.pop()}")
        elif cmd == "clear":
            v.destroy_all()
        elif cmd == "get":
            sim.log(f"{s}[{p[2]}] = {v.ids[int(p[2])]}")
        elif cmd == "size":
            sim.log(f"{s} size {len(v.ids)} cap {v.cap}")
        elif cmd == "drop":
            v.destroy_all()
            if v.cap:
                sim.free(v.cap)
            del vecs[s]
        elif cmd == "reserve":
            v.reserve(int(p[2]))
        elif cmd == "shrink":
            v.shrink()
    sim.log("end")
    for name in reversed(list(vecs)):
        v = vecs[name]
        v.destroy_all()
        if v.cap:
            sim.free(v.cap)
    sim.log(f"allocs {sim.allocs} frees {sim.frees}")
    return "".join(x + "\n" for x in sim.out)


SAMPLE_IN = """7
make a nothrow
emplace a 1
pushmove a 2
make b throwing
emplace b 1
pushmove b 2
size b
"""
SAMPLE_OUT = """alloc 1
ctor 1
alloc 2
move 2
move 1
dtor 0
free 1
alloc 1
ctor 1
alloc 2
move 2
copy 1
dtor 1
free 1
b size 2 cap 2
end
dtor 1
dtor 2
free 2
dtor 1
dtor 2
free 2
allocs 4 frees 4
"""

# Own case: dup of element 0 while full builds the copy BEFORE relocating;
# reserve 3 then growth doubles to 6; shrink trims to size.
EXTRA_CASES = [
    (
        "6\nmake a nothrow\nemplace a 7\ndup a 0\nreserve a 3\nshrink a\nsize a\n",
        "alloc 1\nctor 7\nalloc 2\ncopy 7\nmove 7\ndtor 0\nfree 1\n"
        "alloc 3\nmove 7\nmove 7\ndtor 0\ndtor 0\nfree 2\n"
        "alloc 2\nmove 7\nmove 7\ndtor 0\ndtor 0\nfree 3\n"
        "a size 2 cap 2\nend\ndtor 7\ndtor 7\nfree 2\nallocs 4 frees 4\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
