"""Small-Buffer Callable (a hand-made std::function with SBO).

Source: https://algo.monster/problems/quant_ps_small_buffer_callable (C++ original)

Problem
-------
The C++ task is to write `SmallFunction<R(Args...)>`, a type-erased callable
with a 32-byte inline buffer. A callable type T is stored inline (placement
new into the buffer) only if sizeof(T) <= 32, alignof(T) <= max_align_t and
T's move constructor is noexcept. Otherwise it gets exactly one heap block.
The type-specific operations (call, copy, move, destroy) go through a
hand-written "ops table" of function pointers, with no virtuals and no
std::function.

A hidden driver runs commands on slots named by one letter and prints the
lifecycle events of the `Tracked(id)` inside each callable:

    make s kind id    ctor id / move id / dtor id (moved-from)
    empty s           an empty SmallFunction
    call s x          the callable adds x to its total -> "call s total"
    bool s            "bool s true|false"
    drop s            destroy, the slot becomes absent
    heap              "heap allocs A frees F" (only SmallFunction's own new/delete)
    copy d s          copy-construct (absent d) or copy-assign      (Part 2)
    move d s          move-construct (absent d) or move-assign      (Part 2)
    <end of input>    "end", then destroy the remaining slots in reverse creation order

Kinds: small (16 B) and exact (32 B) are inline. big (40 B), risky (move may
throw) and wide (alignas 32) go on the heap.

Semantics to get right (Part 2):
* copy: a heap callable's copy gets its own new block. The copy starts from
  the source's current total. A copy of an empty object is empty.
* move inline: move-construct into our buffer ("move id"), then destroy the
  source shell ("dtor id (moved-from)"). The source becomes empty.
* move heap: only the pointer changes hands. No events, no allocation.
* assignment: self-assignment does nothing; otherwise destroy the current
  callable first, then copy or move.

C++ -> Python
-------------
Python has no placement new, and every object lives on the heap. CPython does
something close to SBO internally (small ints and the freelists, small-object
arenas in pymalloc, tuples stored inline in some C structs), but you can't
control it from Python code. So this file simulates the hidden driver:
it models storage (inline vs. heap), the ops a SmallFunction performs, and
the events they print. That's the part an interviewer probes ("what happens
on move of an inline vs. a heap callable?").

Approach
--------
A slot holds None (absent) or a `Fn` (possibly empty). `Fn.payload` is
`[kind, id, total, inline]` or None. Counters track allocs/frees.
"""

from __future__ import annotations

import sys

INLINE_KINDS = {"small", "exact"}  # big / risky / wide fail one of the three rules


class Sim:
    def __init__(self) -> None:
        self.out: list[str] = []
        self.allocs = self.frees = 0

    # --- ops-table equivalents -------------------------------------------------
    def construct_from_local(self, kind: str, ident: int):
        self.out += [f"ctor {ident}", f"move {ident}"]  # local f, moved into storage
        inline = kind in INLINE_KINDS
        if not inline:
            self.allocs += 1
        self.out.append(f"dtor {ident} (moved-from)")  # local f dies
        return [kind, ident, 0, inline]

    def destroy(self, payload) -> None:
        if payload is None:
            return
        self.out.append(f"dtor {payload[1]}")
        if not payload[3]:
            self.frees += 1

    def copy(self, payload):
        if payload is None:
            return None
        kind, ident, total, inline = payload
        self.out.append(f"copy {ident}")
        if not inline:
            self.allocs += 1
        return [kind, ident, total, inline]

    def move(self, payload):
        """Returns the new payload; the caller empties the source."""
        if payload is None:
            return None
        if payload[3]:  # inline: move-construct, then destroy the source shell
            self.out += [f"move {payload[1]}", f"dtor {payload[1]} (moved-from)"]
        return payload  # heap: pointer hand-off, no events


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    sim = Sim()
    slots: dict[str, list] = {}  # name -> [payload]; dict order = creation order

    def create(name: str, payload) -> None:
        slots.pop(name, None)
        slots[name] = [payload]

    for line in lines[1 : 1 + n]:
        p = line.split()
        cmd = p[0]
        if cmd == "make":
            create(p[1], sim.construct_from_local(p[2], int(p[3])))
        elif cmd == "empty":
            create(p[1], None)
        elif cmd == "call":
            payload = slots[p[1]][0]
            payload[2] += int(p[2])
            sim.out.append(f"call {p[1]} {payload[2]}")
        elif cmd == "bool":
            sim.out.append(f"bool {p[1]} {'true' if slots[p[1]][0] else 'false'}")
        elif cmd == "drop":
            sim.destroy(slots.pop(p[1])[0])
        elif cmd == "heap":
            sim.out.append(f"heap allocs {sim.allocs} frees {sim.frees}")
        elif cmd in ("copy", "move"):
            d, s = p[1], p[2]
            if d in slots and d == s:
                continue  # self-assignment: nothing
            src = slots[s]
            if d in slots:  # assignment: destroy current first
                sim.destroy(slots[d][0])
                slots[d][0] = None
            if cmd == "copy":
                new = sim.copy(src[0])
            else:
                new = sim.move(src[0])
                src[0] = None
            if d in slots:
                slots[d][0] = new
            else:
                create(d, new)

    sim.out.append("end")
    for name in reversed(list(slots)):
        sim.destroy(slots[name][0])
    return "".join(line + "\n" for line in sim.out)


SAMPLE_IN = """7
make a small 1
make b big 2
call a 5
call b 7
call a 4
drop b
heap
"""
SAMPLE_OUT = """ctor 1
move 1
dtor 1 (moved-from)
ctor 2
move 2
dtor 2 (moved-from)
call a 5
call b 7
call a 9
dtor 2
heap allocs 1 frees 1
end
dtor 1
"""

# Own case (Part 2): copy a heap callable (new block), move an inline one,
# self-move is a no-op, the moved-from slot is empty.
EXTRA_CASES = [
    (
        "8\nmake a big 1\ncall a 3\ncopy b a\ncall b 1\nmake c small 2\nmove d c\nmove d d\nbool c\n",
        "ctor 1\nmove 1\ndtor 1 (moved-from)\ncall a 3\ncopy 1\ncall b 4\n"
        "ctor 2\nmove 2\ndtor 2 (moved-from)\nmove 2\ndtor 2 (moved-from)\n"
        "bool c false\nend\ndtor 2\ndtor 1\ndtor 1\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
