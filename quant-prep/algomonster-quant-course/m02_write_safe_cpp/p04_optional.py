"""Optional Without the Heap.

Source: https://algo.monster/problems/quant_ps_optional (C++ original)

Problem
-------
The C++ task is to write `Optional<T>`: aligned raw storage plus an
`engaged_` flag. The value is built with placement new and destroyed with an
explicit `~T()`. There's no heap and no extra copies. A driver prints
`Tracked` events (ctor/copy/move/dtor id, "copyassign old from new",
"moveassign old from new"). Moving from a Tracked sets the source's id to 0.

    make s                  empty
    make s copy id          Tracked t(id); Optional s(t)        ctor id, copy id, dtor id
    make s move id          Optional s(Tracked(id))             ctor id, move id, dtor 0
    emplace s id            destroy old, construct in place     [dtor old], ctor id
    emplace s copy id       ctor id, [dtor old], copy id, dtor id
    emplace s move id       ctor id, [dtor old], move id, dtor 0
    reset s                 [dtor old]
    get s                   "get s id" or "get s empty"
    drop s, allocs ("allocs 0")
    copy d s / move d s     construct (absent d) or assign, as std::optional

Assignment table: both empty -> nothing; only the source engaged -> construct;
only the target engaged -> destroy; both engaged -> T's own copy/move
assignment (no destroy and rebuild). Self-assignment does nothing. A
moved-from Optional STAYS engaged, holding a moved-from value (id 0).

C++ -> Python
-------------
`None` is Python's Optional and costs nothing, because every value is already
a reference. What Python lacks is "construct in place": the lesson worth
taking over is to *count constructions*. Emplace builds the object once from
its arguments, while passing a ready-made object costs a copy or move.
`dataclasses.replace`, `copy.copy` and `__init__` call counts are the Python
equivalents to watch.

Approach
--------
Model each Optional as `[engaged, id]` and print events in the order the C++
argument evaluation and member contracts dictate.
"""

from __future__ import annotations

import sys


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    out: list[str] = []
    log = out.append
    slots: dict[str, list] = {}  # name -> [engaged: bool, id: int]

    def destroy(opt: list) -> None:
        if opt[0]:
            log(f"dtor {opt[1]}")
            opt[0] = False

    for line in lines[1 : 1 + n]:
        p = line.split()
        cmd, s = p[0], p[1]
        if cmd == "make":
            if len(p) == 2:
                slots[s] = [False, 0]
            else:
                ident = int(p[3])
                log(f"ctor {ident}")  # the local t / the temporary
                log(f"{p[2]} {ident}")  # copy- or move-construct into storage
                log(f"dtor {ident if p[2] == 'copy' else 0}")  # the source dies
                slots[s] = [True, ident]
        elif cmd == "emplace":
            opt = slots[s]
            if len(p) == 3:  # emplace(int): the only construction is in place
                destroy(opt)
                ident = int(p[2])
                log(f"ctor {ident}")
            else:
                ident = int(p[3])
                log(f"ctor {ident}")  # argument built before the call
                destroy(opt)
                log(f"{p[2]} {ident}")
                log(f"dtor {ident if p[2] == 'copy' else 0}")
            opt[:] = [True, ident]
        elif cmd == "reset":
            destroy(slots[s])
        elif cmd == "get":
            opt = slots[s]
            log(f"get {s} {opt[1] if opt[0] else 'empty'}")
        elif cmd == "drop":
            destroy(slots.pop(s))
        elif cmd == "allocs":
            log("allocs 0")
        elif cmd in ("copy", "move"):
            d, src = p[1], slots[p[2]]
            if d in slots and d == p[2]:
                continue  # self copy/move: nothing at all
            if d not in slots:  # construction
                if src[0]:
                    log(f"{cmd} {src[1]}")
                    slots[d] = [True, src[1]]
                    if cmd == "move":
                        src[1] = 0  # stays engaged, moved-from
                else:
                    slots[d] = [False, 0]
                continue
            dst = slots[d]
            if not src[0]:
                destroy(dst)
            elif not dst[0]:
                log(f"{cmd} {src[1]}")
                dst[:] = [True, src[1]]
                if cmd == "move":
                    src[1] = 0
            else:
                log(f"{cmd}assign {dst[1]} from {src[1]}")
                dst[1] = src[1]
                if cmd == "move":
                    src[1] = 0

    log("end")
    for name in reversed(list(slots)):
        destroy(slots[name])
    return "".join(line + "\n" for line in out)


SAMPLE_IN = """6
make a move 1
get a
emplace a copy 2
make b
emplace b 3
reset a
"""
SAMPLE_OUT = """ctor 1
move 1
dtor 0
get a 1
ctor 2
dtor 1
copy 2
dtor 2
ctor 3
dtor 2
end
dtor 3
"""

# Own case (Part 2): move-assign between two engaged optionals; the source
# stays engaged with id 0 and still prints a dtor at the end.
EXTRA_CASES = [
    (
        "4\nmake a copy 1\nmake b copy 2\nmove a b\nget b\n",
        "ctor 1\ncopy 1\ndtor 1\nctor 2\ncopy 2\ndtor 2\nmoveassign 1 from 2\nget b 0\nend\ndtor 0\ndtor 2\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
