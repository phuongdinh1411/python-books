"""Rule-of-Five Buffer.

Source: https://algo.monster/problems/quant_ps_rule_of_five_buffer (C++ original)

Problem
-------
The C++ task is to write `PriceBuffer`, an owning `int*` + size. Size 0 means
`nullptr` and no array. It needs a deep copy, copy assignment with the strong
exception guarantee, noexcept swap/move, and `delete[]` exactly once. A
driver numbers every array allocation and prints:

    new[] #k size n        an allocation
    delete[] #k            a free
    new[] size n fails     the allocation after a `fail` command throws
                           bad_alloc; the driver prints "caught bad_alloc"

Commands: make s n, set s i v, print s ("print s #k [v0 v1 ...]" or
"print s null []"), copy d s, assign d s, selfassign s, swap a b, drop s,
fail, move d s, moveassign d s. End of input: "end", reverse-order
destruction, then "leaked none" (or the numbers of the arrays never freed;
a correct class never leaks, so the "leaked #k ..." format is my guess).

Copy assignment (copy-and-swap order): allocate and fill the new array first,
then take it, then free the old one. So it prints new[] before delete[]. If
the allocation throws, *this is untouched. Assigning from an empty buffer frees
the old array and allocates nothing. A failed make or copy leaves its slot
absent.

C++ -> Python
-------------
Python's version of this is `__copy__`/`__deepcopy__` plus refcounting, with
no destructor you can rely on for ordering. The lesson that carries over is
the *strong exception guarantee*: build the new state completely, then commit
it with one step that can't fail (here, the swap of attributes). That's how
you should write any Python method that mutates several attributes.

Approach
--------
Simulate the allocator: `arrays[k] = values` plus a `freed` set. A buffer is
`[k or None, values-list or None]`. `fail` arms a one-shot exception.
"""

from __future__ import annotations

import sys


class BadAlloc(Exception):
    pass


class Heap:
    def __init__(self) -> None:
        self.out: list[str] = []
        self.next_id = 1
        self.live: dict[int, list[int]] = {}
        self.fail_next = False

    def new(self, values: list[int]) -> int:
        if self.fail_next:
            self.fail_next = False
            self.out.append(f"new[] size {len(values)} fails")
            raise BadAlloc
        k, self.next_id = self.next_id, self.next_id + 1
        self.out.append(f"new[] #{k} size {len(values)}")
        self.live[k] = values
        return k

    def delete(self, k: int | None) -> None:
        if k is not None:
            self.out.append(f"delete[] #{k}")
            del self.live[k]


class PriceBuffer:
    def __init__(self, heap: Heap, n: int = 0, *, copy_of: PriceBuffer | None = None):
        self.heap = heap
        values = list(copy_of.values()) if copy_of is not None else [0] * n
        self.data = heap.new(values) if values else None

    def values(self) -> list[int]:
        return self.heap.live[self.data] if self.data is not None else []

    def assign(self, other: PriceBuffer) -> None:  # strong guarantee
        if other is self:
            return
        new = self.heap.new(list(other.values())) if other.data is not None else None  # may throw
        old, self.data = self.data, new  # commit: cannot fail
        self.heap.delete(old)

    def swap(self, other: PriceBuffer) -> None:
        self.data, other.data = other.data, self.data

    def move_from(self, other: PriceBuffer) -> None:  # operator=(&&)
        self.heap.delete(self.data)
        self.data, other.data = other.data, None

    def destroy(self) -> None:
        self.heap.delete(self.data)


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    heap = Heap()
    out = heap.out
    slots: dict[str, PriceBuffer] = {}

    for line in lines[1 : 1 + n]:
        p = line.split()
        cmd = p[0]
        try:
            if cmd == "make":
                buf = PriceBuffer(heap, int(p[2]))
                slots[p[1]] = buf  # only a successful constructor creates the slot
            elif cmd == "set":
                slots[p[1]].values()[int(p[2])] = int(p[3])
            elif cmd == "print":
                b = slots[p[1]]
                tag = f"#{b.data}" if b.data is not None else "null"
                out.append(f"print {p[1]} {tag} [{' '.join(map(str, b.values()))}]")
            elif cmd == "copy":
                slots[p[1]] = PriceBuffer(heap, copy_of=slots[p[2]])
            elif cmd == "assign":
                slots[p[1]].assign(slots[p[2]])
            elif cmd == "selfassign":
                slots[p[1]].assign(slots[p[1]])
            elif cmd == "swap":
                slots[p[1]].swap(slots[p[2]])
            elif cmd == "drop":
                slots.pop(p[1]).destroy()
            elif cmd == "fail":
                heap.fail_next = True
            elif cmd == "move":
                new = PriceBuffer(heap, 0)
                new.data, slots[p[2]].data = slots[p[2]].data, None
                slots[p[1]] = new
            elif cmd == "moveassign":
                slots[p[1]].move_from(slots[p[2]])
        except BadAlloc:
            out.append("caught bad_alloc")

    out.append("end")
    for name in reversed(list(slots)):
        slots[name].destroy()
    out.append("leaked " + (" ".join(f"#{k}" for k in sorted(heap.live)) or "none"))
    return "".join(line + "\n" for line in out)


SAMPLE_IN = """8
make a 3
set a 0 18950
set a 2 18960
copy b a
set b 1 18955
assign a b
print a
print b
"""
SAMPLE_OUT = """new[] #1 size 3
new[] #2 size 3
new[] #3 size 3
delete[] #1
print a #3 [18950 18955 18960]
print b #2 [18950 18955 18960]
end
delete[] #2
delete[] #3
leaked none
"""

# Own case: a failed assign leaves `a` untouched; fail stays armed through
# allocation-free commands; a moved-from buffer prints as empty.
EXTRA_CASES = [
    (
        "9\nmake a 2\nmake b 1\nfail\nselfassign a\nassign a b\nprint a\nmove c a\nprint a\nprint c\n",
        "new[] #1 size 2\nnew[] #2 size 1\nnew[] size 1 fails\ncaught bad_alloc\n"
        "print a #1 [0 0]\nprint a null []\nprint c #1 [0 0]\nend\ndelete[] #1\n"
        "delete[] #2\nleaked none\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
