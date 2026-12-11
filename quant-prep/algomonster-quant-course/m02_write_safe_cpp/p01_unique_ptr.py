"""UniquePtr with a Custom Deleter.

Source: https://algo.monster/problems/quant_ps_unique_ptr (C++ original)

Problem
-------
The C++ task is to write a move-only `UniquePtr<T, Deleter>`: it is empty or
owns one object, frees it exactly once (always through the stored deleter),
and can't be copied. A hidden driver runs commands on one-letter slots and
prints `Tracked` events:

    make s / make s id         empty, or owning a new Tracked(id) ("ctor id")
    move d s                   move-construct (absent d) or move-assign
                               (frees d's old object; a self-move is a no-op)
    reset s / reset s id       store the new pointer FIRST, then free the old one
    release s                  hand the raw pointer to the driver, which
                               deletes it at the end. Prints "release s id|null"
    get s / bool s / deref s   "get s id|null", "bool s true|false", "deref s id"
    drop s                     destructor; the slot becomes absent
    watch s                    later "dtor" lines also show what s holds:
                               "dtor id (s holds k)" or "dtor id (s empty)"
    allocs                     UniquePtr's own heap allocations -> always "allocs 0"
    makewith s name [id]       with a LogDeleter (Part 2), which prints
                               "deleter name frees id" before "dtor id"
    getdeleter s               "getdeleter s name"

End of input: "end", watch off, slots die in reverse creation order, then
released pointers are deleted oldest first ("dtor id").

Interpretation: `drop s` on the watched slot runs the destructor while `s`
still exists, so that dtor line still reads "(s holds k)". The watch turns off
afterwards. The statement doesn't pin this down.

C++ -> Python
-------------
Python has no single ownership. Every reference is a shared, refcounted
pointer, so "move" and "release" have no built-in meaning. The closest
idioms are a context manager (`with` = scope-bound cleanup, which is RAII),
`weakref.finalize` (a custom deleter), and `contextlib.ExitStack.pop_all()`
(that is `release()`: transfer the cleanup duty to someone else). Below is a
real `UniquePtr` class with explicit `move_from` / `release` / `reset`, plus
the driver.

Approach
--------
The whole point is ordering. `reset` swaps the pointer in before it calls the
deleter, so a deleter that looks back at the owner (the `watch` command)
sees the new state. That's exactly what `std::unique_ptr::reset` guarantees.
"""

from __future__ import annotations

import sys
from collections.abc import Callable


class Tracked:
    def __init__(self, ident: int, log: Callable[[str], None]):
        self.id, self.log = ident, log
        log(f"ctor {ident}")


class UniquePtr:
    def __init__(self, ptr: Tracked | None = None, deleter=None, on_dtor=None):
        self.ptr = ptr
        self.deleter = deleter  # None means the default deleter
        self._on_dtor = on_dtor  # driver hook: prints "dtor id ..."

    def _free(self, p: Tracked | None, deleter=None) -> None:
        if p is None:
            return
        if deleter is not None:
            p.log(f"deleter {deleter} frees {p.id}")
        self._on_dtor(p)

    def move_from(self, other: UniquePtr) -> None:  # operator=(UniquePtr&&)
        if other is self:
            return
        old, old_deleter = self.ptr, self.deleter
        self.ptr, self.deleter = other.ptr, other.deleter  # the deleter travels too
        other.ptr = None
        self._free(old, old_deleter)  # old object, freed with *our old* deleter

    def release(self) -> Tracked | None:
        p, self.ptr = self.ptr, None
        return p

    def reset(self, p: Tracked | None = None) -> None:
        old, self.ptr = self.ptr, p  # store first ...
        self._free(old, self.deleter)  # ... then destroy the old object

    def destroy(self) -> None:  # ~UniquePtr
        self._free(self.ptr, self.deleter)


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    out: list[str] = []
    log = out.append
    slots: dict[str, UniquePtr] = {}
    watched: list[str | None] = [None]
    released: list[Tracked] = []

    def on_dtor(p: Tracked) -> None:
        w = watched[0]
        if w is None:
            log(f"dtor {p.id}")
        else:
            held = slots[w].ptr
            log(f"dtor {p.id} ({w} " + (f"holds {held.id})" if held else "empty)"))

    for line in lines[1 : 1 + n]:
        p = line.split()
        cmd, s = p[0], p[1] if len(p) > 1 else None
        if cmd == "make":
            ptr = Tracked(int(p[2]), log) if len(p) > 2 else None
            slots.pop(s, None)
            slots[s] = UniquePtr(ptr, on_dtor=on_dtor)
        elif cmd == "makewith":
            ptr = Tracked(int(p[3]), log) if len(p) > 3 else None
            slots.pop(s, None)
            slots[s] = UniquePtr(ptr, deleter=p[2], on_dtor=on_dtor)
        elif cmd == "move":
            d, src = p[1], slots[p[2]]
            if d in slots:
                slots[d].move_from(src)
            else:
                new = UniquePtr(None, deleter=src.deleter, on_dtor=on_dtor)
                new.ptr, src.ptr = src.ptr, None
                slots[d] = new
        elif cmd == "reset":
            slots[s].reset(Tracked(int(p[2]), log) if len(p) > 2 else None)
        elif cmd == "release":
            ptr = slots[s].release()
            if ptr is not None:
                released.append(ptr)
            log(f"release {s} {ptr.id if ptr else 'null'}")
        elif cmd == "get":
            ptr = slots[s].ptr
            log(f"get {s} {ptr.id if ptr else 'null'}")
        elif cmd == "bool":
            log(f"bool {s} {'true' if slots[s].ptr else 'false'}")
        elif cmd == "deref":
            log(f"deref {s} {slots[s].ptr.id}")
        elif cmd == "drop":
            slots[s].destroy()  # the destructor runs while s still exists
            del slots[s]
            if watched[0] == s:
                watched[0] = None
        elif cmd == "watch":
            watched[0] = s
        elif cmd == "allocs":
            log("allocs 0")  # moving pointers never allocates
        elif cmd == "getdeleter":
            log(f"getdeleter {s} {slots[s].deleter}")

    log("end")
    watched[0] = None
    for name in reversed(list(slots)):
        slots[name].destroy()
    for ptr in released:
        log(f"dtor {ptr.id}")
    return "".join(line + "\n" for line in out)


SAMPLE_IN = """6
make a 1
make b 2
move b a
get a
reset b 3
release b
"""
SAMPLE_OUT = """ctor 1
ctor 2
dtor 2
get a null
ctor 3
dtor 1
release b 3
end
dtor 3
"""

# Own case: watch shows reset's order (new pointer stored before the delete);
# a move carries the deleter along with the pointer.
EXTRA_CASES = [
    (
        "6\nmake a 1\nwatch a\nreset a 2\nmakewith b x 3\nmove c b\ngetdeleter c\n",
        "ctor 1\nctor 2\ndtor 1 (a holds 2)\nctor 3\ngetdeleter c x\nend\n"
        "deleter x frees 3\ndtor 3\ndtor 2\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
