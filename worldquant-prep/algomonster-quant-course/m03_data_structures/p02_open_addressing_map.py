"""Open-Addressing Map with Tombstones.

Source: https://algo.monster/problems/quant_ps_open_addressing_map (C++ original)

Problem
-------
A linear-probing hash map over int keys. The capacity is a power of two and
home = key & (cap - 1). Input: capacity, command count, commands.

    PUT k v     walk from home until the key or an EMPTY slot; remember the
                first TOMBSTONE. Found: replace in place. Not found: store in
                the first tombstone, else in the EMPTY slot
    GET k       walk past LIVE and TOMBSTONE slots until the key or EMPTY
    REMOVE k    a found slot becomes a TOMBSTONE
    PROBES      slots looked at by the last PUT/GET/REMOVE, including the
                stopping slot (0 before any)
    SLOTS       one token per slot: '.' empty, 'T' tombstone, else the key

Growth: after a PUT stores a new key, if 4*used > 3*cap (used = live +
tombstones), double the capacity and reinsert the live keys by scanning the
old slots 0..cap-1. Tombstones are dropped. PROBES still reports the old walk.

C++ -> Python
-------------
`key & (cap - 1)` works for negative ints in Python too, because Python ints
behave like infinite two's complement. This is the same design as CPython's
dict index table (it uses perturbed probing, not linear) and its DKIX_DUMMY
tombstones.

Approach
--------
Three parallel lists: state, keys, values. PROBES counts the walk.
"""

from __future__ import annotations

import sys

EMPTY, LIVE, TOMB = 0, 1, 2


def process_commands(capacity: int, commands: list[str]) -> list[str]:
    state = [EMPTY] * capacity
    keys = [0] * capacity
    vals = [0] * capacity
    used = 0
    probes = 0
    out: list[str] = []

    def walk(key: int) -> tuple[int, int, int]:
        """-> (index of the key or of the stopping EMPTY slot, first tombstone or -1, probes)"""
        cap = len(state)
        i, first_tomb, count = key & (cap - 1), -1, 0
        while True:
            count += 1
            s = state[i]
            if s == EMPTY or (s == LIVE and keys[i] == key):
                return i, first_tomb, count
            if s == TOMB and first_tomb < 0:
                first_tomb = i
            i = (i + 1) & (cap - 1)

    for line in commands:
        p = line.split()
        cmd = p[0]
        if cmd == "PUT":
            k, v = int(p[1]), int(p[2])
            i, tomb, probes = walk(k)
            if state[i] == LIVE:
                vals[i] = v
                continue
            if tomb >= 0:  # reuse the tombstone: `used` unchanged, never grows
                i = tomb
            else:
                used += 1
            state[i], keys[i], vals[i] = LIVE, k, v
            if 4 * used > 3 * len(state):
                old = list(zip(state, keys, vals))
                cap = 2 * len(state)
                state, keys, vals = [EMPTY] * cap, [0] * cap, [0] * cap
                used = 0
                for s, ok, ov in old:
                    if s == LIVE:
                        j = ok & (cap - 1)
                        while state[j] != EMPTY:
                            j = (j + 1) & (cap - 1)
                        state[j], keys[j], vals[j] = LIVE, ok, ov
                        used += 1
        elif cmd == "GET":
            i, _, probes = walk(int(p[1]))
            out.append(str(vals[i]) if state[i] == LIVE else "NOT_FOUND")
        elif cmd == "REMOVE":
            i, _, probes = walk(int(p[1]))
            if state[i] == LIVE:
                state[i] = TOMB
        elif cmd == "PROBES":
            out.append(str(probes))
        elif cmd == "SLOTS":
            out.append(" ".join("." if s == EMPTY else "T" if s == TOMB else str(k)
                                for s, k in zip(state, keys)))  # fmt: skip
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cap, n = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_commands(cap, lines[2 : 2 + n]))


SAMPLE_IN = """8
9
PUT 3 30
PUT 11 110
PUT 19 190
PUT 4 40
PROBES
GET 27
PROBES
GET 11
SLOTS
"""
SAMPLE_OUT = """3
NOT_FOUND
5
110
. . . 3 11 19 4 .
"""

# Own case: remove 11 -> tombstone; GET 19 walks past it; a new key 27 lands
# in the tombstone, but PROBES counts the whole walk to the EMPTY slot.
EXTRA_CASES = [
    (
        "8\n8\nPUT 3 1\nPUT 11 2\nPUT 19 3\nREMOVE 11\nGET 19\nPUT 27 4\nPROBES\nSLOTS\n",
        "3\n4\n. . . 3 27 19 . .\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
