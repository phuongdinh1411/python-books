"""Generational Handle Pool.

Source: https://algo.monster/problems/quant_ps_generational_handle_pool (C++ original)

Problem
-------
A slot pool that hands out handles `index:generation`. Input: capacity,
max_generation, command count, commands. Each command prints one line.

    CREATE v       reuse the most recently freed slot (the free list is a stack),
                   else append a new slot at generation 0. Prints the handle,
                   or FULL once `capacity` slots exist and none is free
    GET h          the value, or STALE
    SET h v        OK, or STALE
    DESTROY h      generation += 1 and push onto the free list -> OK. If the
                   generation is already max_generation, retire the slot
                   (never reused) -> RETIRED. Prints STALE for a bad handle
    STATS          "STATS live slots free"
    SCAN           "SCAN h=v h=v ..." in dense-array order, or "SCAN NONE"

A handle is live only if the slot is occupied AND the generations match.
Handles may be arbitrary (never issued, out of range).

Dense array (Part 3): live objects are packed. CREATE appends, DESTROY does a
swap-remove (the last element moves into the hole).

C++ -> Python
-------------
This is the "stable handle" fix for ABA and dangling indices: an `int` index
into a `std::vector` goes stale after erase or reuse. In Python you'd usually
just keep object references, but the pattern still matters for anything
serialized, shared across processes (shared memory, NumPy arrays), or exposed
as an id to clients.

Approach
--------
Per slot: gen, occupied flag, dense position. The dense arrays hold
(slot, value). Every op is O(1). SCAN is O(live).
"""

from __future__ import annotations

import sys


def process_commands(capacity: int, max_generation: int, commands: list[str]) -> list[str]:
    gen: list[int] = []
    pos: list[int] = []  # slot -> index in dense, or -1 when empty
    free: list[int] = []
    dense_slot: list[int] = []
    dense_val: list[int] = []
    out: list[str] = []

    def lookup(h: str) -> int:
        i, g = map(int, h.split(":"))
        if i < len(gen) and pos[i] >= 0 and gen[i] == g:
            return i
        return -1

    for line in commands:
        p = line.split()
        cmd = p[0]
        if cmd == "CREATE":
            if free:
                i = free.pop()
            elif len(gen) < capacity:
                i = len(gen)
                gen.append(0)
                pos.append(-1)
            else:
                out.append("FULL")
                continue
            pos[i] = len(dense_slot)
            dense_slot.append(i)
            dense_val.append(int(p[1]))
            out.append(f"{i}:{gen[i]}")
        elif cmd in ("GET", "SET", "DESTROY"):
            i = lookup(p[1])
            if i < 0:
                out.append("STALE")
            elif cmd == "GET":
                out.append(str(dense_val[pos[i]]))
            elif cmd == "SET":
                dense_val[pos[i]] = int(p[2])
                out.append("OK")
            else:
                k, last = pos[i], len(dense_slot) - 1  # swap-remove
                dense_slot[k], dense_val[k] = dense_slot[last], dense_val[last]
                pos[dense_slot[k]] = k
                dense_slot.pop()
                dense_val.pop()
                pos[i] = -1
                if gen[i] >= max_generation:
                    out.append("RETIRED")  # never wrap: stays at max_generation
                else:
                    gen[i] += 1
                    free.append(i)
                    out.append("OK")
        elif cmd == "STATS":
            out.append(f"STATS {len(dense_slot)} {len(gen)} {len(free)}")
        elif cmd == "SCAN":
            if not dense_slot:
                out.append("SCAN NONE")
            else:
                items = (f"{s}:{gen[s]}={v}" for s, v in zip(dense_slot, dense_val))
                out.append("SCAN " + " ".join(items))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cap, max_gen, n = int(lines[0]), int(lines[1]), int(lines[2])
    return "".join(x + "\n" for x in process_commands(cap, max_gen, lines[3 : 3 + n]))


SAMPLE_IN = """1000
1000000
12
CREATE 300
CREATE 150
CREATE 500
GET 1:0
DESTROY 1:0
GET 1:0
CREATE 200
GET 1:0
GET 1:1
SET 0:0 250
GET 0:0
STATS
"""
SAMPLE_OUT = """0:0
1:0
2:0
150
OK
STALE
1:1
STALE
200
OK
250
STATS 3 3 0
"""

# Own case: capacity 2, max_generation 0 -> every destroy retires; swap-remove
# reorders SCAN; a never-issued handle is STALE.
EXTRA_CASES = [
    (
        "2\n0\n8\nCREATE 10\nCREATE 20\nDESTROY 0:0\nSCAN\nCREATE 30\nSTATS\nGET 5:0\nDESTROY 1:0\n",
        "0:0\n1:0\nRETIRED\nSCAN 1:0=20\nFULL\nSTATS 1 2 0\nSTALE\nRETIRED\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
