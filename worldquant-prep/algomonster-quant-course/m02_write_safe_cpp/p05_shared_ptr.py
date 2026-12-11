"""SharedPtr and WeakPtr.

Source: https://algo.monster/problems/quant_ps_shared_ptr (C++ original)

Problem
-------
The C++ task is to write reference-counted `SharedPtr<T>` / `WeakPtr<T>` with
a control block holding a strong and a weak count, plus `MakeShared` (one
allocation for the block and the object together). Rules:

* copy: strong += 1. A move changes no count. Release: strong -= 1.
* strong hits 0 -> destroy the object ("dtor id"). Then, if weak == 0, free
  the block ("block id freed"). The object always dies first.
* a WeakPtr counts in `weak` only. It keeps the block alive, not the object.
  Its use_count is the strong count (0 once the object is gone).
  `lock()` gives a new owner, or an empty SharedPtr if the object is gone.

Commands: make s [id], copy d s, move d s, reset s [id] (the new Tracked is
built first), get s ("get s id|null"), use_count s, drop s, allocs; Part 2:
weak w s, expired w, lock d w ("lock d id|null", after any events);
Part 3: makeshared s id. `allocs`: make/reset with id costs 2 (Tracked +
block), makeshared costs 1.

C++ -> Python
-------------
CPython *is* a shared_ptr runtime: every object has `ob_refcnt`, and
`sys.getrefcount` is `use_count() + 1`. `weakref.ref(obj)` is a WeakPtr:
calling it is `lock()`, and it returns None once the object is gone. Most
objects allocate their weakref list inline, which is roughly what
make_shared's single allocation does. The difference is that CPython's
counts aren't atomic; the GIL protects them instead (free-threaded 3.13+
uses biased reference counting).

Approach
--------
Control block = `[id, strong, weak]`. Slots hold ("S" or "W", block or None).
"""

from __future__ import annotations

import sys


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    out: list[str] = []
    log = out.append
    slots: dict[str, list] = {}  # name -> [kind 'S'|'W', block | None]
    allocs = 0

    def new_block(ident: int, cost: int) -> list:
        nonlocal allocs
        allocs += cost
        return [ident, 1, 0]

    def release(kind: str, cb) -> None:
        if cb is None:
            return
        if kind == "S":
            cb[1] -= 1
            if cb[1] == 0:
                log(f"dtor {cb[0]}")
        else:
            cb[2] -= 1
        if cb[1] == 0 and cb[2] == 0:
            log(f"block {cb[0]} freed")

    def acquire(kind: str, cb):
        if cb is not None:
            cb[1 if kind == "S" else 2] += 1
        return cb

    def create(name: str, kind: str, cb) -> None:
        slots.pop(name, None)
        slots[name] = [kind, cb]

    for line in lines[1 : 1 + n]:
        p = line.split()
        cmd, s = p[0], p[1] if len(p) > 1 else ""
        if cmd in ("make", "makeshared"):
            cb = None
            if len(p) > 2:
                log(f"ctor {p[2]}")
                cb = new_block(int(p[2]), 2 if cmd == "make" else 1)
            create(s, "S", cb)
        elif cmd == "weak":
            create(s, "W", acquire("W", slots[p[2]][1]))
        elif cmd in ("copy", "move"):
            d, src = p[1], slots[p[2]]
            kind = src[0]
            if d == p[2]:
                continue  # self copy/move changes nothing
            cb = acquire(kind, src[1]) if cmd == "copy" else src[1]
            if cmd == "move":
                src[1] = None
            if d in slots:
                old, slots[d][1] = slots[d][1], cb
                release(kind, old)
            else:
                create(d, kind, cb)
        elif cmd == "reset":
            kind, old = slots[s]
            cb = None
            if len(p) > 2:
                log(f"ctor {p[2]}")
                cb = new_block(int(p[2]), 2)
            slots[s][1] = cb
            release(kind, old)
        elif cmd == "get":
            cb = slots[s][1]
            log(f"get {s} {cb[0] if cb else 'null'}")
        elif cmd == "use_count":
            cb = slots[s][1]
            log(f"use_count {s} {cb[1] if cb else 0}")
        elif cmd == "expired":
            cb = slots[s][1]
            log(f"expired {s} {'false' if cb and cb[1] else 'true'}")
        elif cmd == "lock":
            d, wcb = p[1], slots[p[2]][1]
            cb = acquire("S", wcb) if wcb and wcb[1] > 0 else None  # temporary owner
            if d in slots:  # d = w.lock(): move-assign from the temporary
                old, slots[d][1] = slots[d][1], cb
                release("S", old)
            else:
                create(d, "S", cb)
            log(f"lock {d} {cb[0] if cb else 'null'}")
        elif cmd == "drop":
            kind, cb = slots.pop(s)
            release(kind, cb)
        elif cmd == "allocs":
            log(f"allocs {allocs}")

    log("end")
    for name in reversed(list(slots)):
        release(*slots[name])
    return "".join(line + "\n" for line in out)


SAMPLE_IN = """6
make a 1
copy b a
use_count a
reset a 2
drop b
allocs
"""
SAMPLE_OUT = """ctor 1
use_count a 2
ctor 2
dtor 1
block 1 freed
allocs 4
end
dtor 2
block 2 freed
"""

# Own case (Part 2): the weak pointer outlives the object, so the block is
# freed only when the weak pointer goes; lock after expiry gives null.
EXTRA_CASES = [
    (
        "7\nmakeshared a 1\nweak w a\nlock b w\nuse_count w\ndrop a\ndrop b\nlock c w\n",
        "ctor 1\nlock b 1\nuse_count w 2\ndtor 1\nlock c null\nend\nblock 1 freed\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
