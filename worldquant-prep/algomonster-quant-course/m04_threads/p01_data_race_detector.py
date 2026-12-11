"""Data Race Detector (vector clocks, the core of ThreadSanitizer).

Source: https://algo.monster/problems/quant_ps_data_race_detector (C++ original)

Problem
-------
Replay a trace of `T OP NAME` lines (numbered from 1) and report each access
that races with an earlier conflicting access (a different thread, at least
one WRITE, and no happens-before between them):

    RACE x line L T OP vs line E U EOP      (E = the most recent racing access)

Edges: program order; UNLOCK m -> later LOCK m; SPAWN -> the child's lines;
the child's lines -> JOIN; ATOMIC_STORE (release) -> an ATOMIC_LOAD (acquire)
that reads it (only the most recent store to that atomic).

C++ -> Python
-------------
Python has no TSan for pure-Python code. The GIL hides many races at the
bytecode level but not at the logic level (read-modify-write across
bytecodes). The vector-clock algorithm is language neutral; it's the same
idea used for causality in distributed systems (Lamport/Fidge clocks,
Dynamo-style versioning).

Approach
--------
Vector clocks: C[T] for each thread, L[m] for each mutex, A[a] for each atomic.
    UNLOCK / ATOMIC_STORE:  L = copy(C[T]); C[T][T] += 1
    LOCK / ATOMIC_LOAD:     C[T] = max(C[T], L) entry by entry (if L exists)
    SPAWN U:                C[U] = copy(C[T]); C[U][U] = 1; C[T][T] += 1
    JOIN U:                 C[T] = max(C[T], C[U])
An earlier access by U in epoch e happens-before T's line iff e <= C[T][U].
Per (variable, thread) keep only the last read and the last write: epochs only
grow, so if U's latest access is ordered, all of U's earlier ones are too,
and if it races, it's U's most recent racer. That makes each access O(P).
"""

from __future__ import annotations

import sys


def detect_races(trace: list[str]) -> list[str]:
    clocks: dict[str, dict[str, int]] = {}
    sync: dict[str, dict[str, int]] = {}  # mutex or atomic -> released clock
    # var -> thread -> {"READ": (line, epoch), "WRITE": (line, epoch)}
    last: dict[str, dict[str, dict[str, tuple[int, int]]]] = {}
    out: list[str] = []

    def clock(t: str) -> dict[str, int]:
        if t not in clocks:
            clocks[t] = {t: 1}
        return clocks[t]

    def join(c: dict[str, int], other: dict[str, int]) -> None:
        for k, v in other.items():
            if v > c.get(k, 0):
                c[k] = v

    for lineno, line in enumerate(trace, 1):
        t, op, name = line.split()
        c = clock(t)
        if op in ("READ", "WRITE"):
            per = last.setdefault(name, {})
            best: tuple[int, str, str] | None = None
            for u, acc in per.items():
                if u == t:
                    continue
                kinds = ("READ", "WRITE") if op == "WRITE" else ("WRITE",)
                for k in kinds:
                    if k in acc:
                        e_line, e_epoch = acc[k]
                        if e_epoch > c.get(u, 0) and (best is None or e_line > best[0]):
                            best = (e_line, u, k)
            if best:
                out.append(f"RACE {name} line {lineno} {t} {op} vs line {best[0]} {best[1]} {best[2]}")
            per.setdefault(t, {})[op] = (lineno, c[t])
        elif op in ("UNLOCK", "ATOMIC_STORE"):
            sync[name] = dict(c)
            c[t] += 1
        elif op in ("LOCK", "ATOMIC_LOAD"):
            if name in sync:
                join(c, sync[name])
        elif op == "SPAWN":
            child = dict(c)
            child[name] = 1
            clocks[name] = child
            c[t] += 1
        elif op == "JOIN":
            join(c, clock(name))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in detect_races(lines[1 : 1 + n]))


SAMPLE_IN = """16
T1 READ count
T2 READ count
T1 WRITE count
T2 WRITE count
T1 READ px
T2 READ px
T1 LOCK m
T1 READ total
T1 WRITE total
T1 UNLOCK m
T2 LOCK m
T2 READ total
T2 WRITE total
T2 UNLOCK m
T2 READ count
T1 READ total
"""
SAMPLE_OUT = """RACE count line 3 T1 WRITE vs line 2 T2 READ
RACE count line 4 T2 WRITE vs line 3 T1 WRITE
RACE total line 16 T1 READ vs line 13 T2 WRITE
"""

# Own cases: spawn/join orders parent and child; release/acquire publishes
# data, but the parent's write after the spawn races with the child.
EXTRA_CASES = [
    (
        "6\nM WRITE x\nM SPAWN W\nW WRITE x\nM WRITE y\nW READ y\nM JOIN W\n",
        "RACE y line 5 W READ vs line 4 M WRITE\n",
    ),
    (
        "4\nA WRITE data\nA ATOMIC_STORE flag\nB ATOMIC_LOAD flag\nB READ data\n",
        "",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
