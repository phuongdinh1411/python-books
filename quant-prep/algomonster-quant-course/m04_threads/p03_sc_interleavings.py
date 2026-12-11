"""Interleavings Under Sequential Consistency.

Source: https://algo.monster/problems/quant_ps_sc_interleavings (C++ original)

Problem
-------
Enumerate every interleaving of a few tiny threads (program order kept, each
instruction one indivisible seq_cst step) and report the final outcomes.

    LOAD r x | STORE x v | STORE x r | ADD r v | FADD r x v (fetch_add)

Input: the thread count, one line per thread (instructions separated by
';'), the query count, the queries. Output:

    INTERLEAVINGS n
    name=value ... : count     one line per outcome; names sorted as strings,
                               lines sorted by the values as integers
    CAN a=1 b=0 ...      -> "YES <smallest matching schedule>" or NO
    ALWAYS a=1 ...       -> YES, or "NO <smallest non-matching schedule>"

A schedule is the thread numbers in execution order, e.g. "1212".

C++ -> Python
-------------
Python threads under the GIL run one bytecode at a time, which looks
sequentially consistent at the bytecode level. But `x += 1` is several
bytecodes (LOAD, BINARY_OP, STORE), so the lost update in Part 3 happens in
CPython too, and the GIL doesn't make it atomic. In free-threaded 3.13t you
lose even that bytecode-level interleaving guarantee. `FADD` corresponds to
holding a `threading.Lock` around read-modify-write, or using
`itertools.count()` (its `next` is atomic under the GIL).

Approach
--------
DFS that always tries the lowest thread number first, so schedules are
visited in lexicographic order and the first match for each query is the
smallest. At most 25,200 interleavings of at most 10 steps each.
"""

from __future__ import annotations

import sys


def _is_int(tok: str) -> bool:
    return tok[0].isdigit() or tok[0] == "-"


def explore_interleavings(program: list[str], queries: list[str]) -> list[str]:
    threads = [[ins.split() for ins in line.split(";") if ins.strip()] for line in program]
    names: set[str] = set()
    for th in threads:
        for ins in th:
            names.update(t for t in ins[1:] if not _is_int(t))
    order = sorted(names)

    parsed_q = []
    for q in queries:
        kind, *conds = q.split()
        parsed_q.append((kind, [(c.split("=")[0], int(c.split("=")[1])) for c in conds]))
    answers: list[str | None] = [None] * len(parsed_q)

    counts: dict[tuple[int, ...], int] = {}
    total = 0
    state = {n: 0 for n in names}
    pcs = [0] * len(threads)
    sched: list[str] = []

    def step(ins: list[str]) -> None:
        op = ins[0]
        if op == "LOAD":
            state[ins[1]] = state[ins[2]]
        elif op == "STORE":
            state[ins[1]] = int(ins[2]) if _is_int(ins[2]) else state[ins[2]]
        elif op == "ADD":
            state[ins[1]] += int(ins[2])
        elif op == "FADD":
            state[ins[1]] = state[ins[2]]
            state[ins[2]] += int(ins[3])

    def dfs() -> None:
        nonlocal total
        progressed = False
        for t, th in enumerate(threads):
            if pcs[t] < len(th):
                progressed = True
                saved = dict(state)
                step(th[pcs[t]])
                pcs[t] += 1
                sched.append(str(t + 1))
                dfs()
                sched.pop()
                pcs[t] -= 1
                state.clear()
                state.update(saved)
        if progressed:
            return
        total += 1
        key = tuple(state[n] for n in order)
        counts[key] = counts.get(key, 0) + 1
        for i, (kind, conds) in enumerate(parsed_q):
            if answers[i] is not None:
                continue
            match = all(state[n] == v for n, v in conds)
            if kind == "CAN" and match:
                answers[i] = "YES " + "".join(sched)
            elif kind == "ALWAYS" and not match:
                answers[i] = "NO " + "".join(sched)

    dfs()
    out = [f"INTERLEAVINGS {total}"]
    for key in sorted(counts):
        out.append(" ".join(f"{n}={v}" for n, v in zip(order, key)) + f" : {counts[key]}")
    for (kind, _), ans in zip(parsed_q, answers):
        out.append(ans if ans is not None else ("NO" if kind == "CAN" else "YES"))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    t = int(lines[0])
    program = lines[1 : 1 + t]
    q = int(lines[1 + t])
    queries = lines[2 + t : 2 + t + q]
    return "".join(x + "\n" for x in explore_interleavings(program, queries))


SAMPLE_IN = """2
STORE x 1; LOAD r1 y
STORE y 1; LOAD r2 x
0
"""
SAMPLE_OUT = """INTERLEAVINGS 6
r1=0 r2=1 x=1 y=1 : 1
r1=1 r2=0 x=1 y=1 : 1
r1=1 r2=1 x=1 y=1 : 4
"""

# Own case: the racy counter loses an update (c=1); fetch_add never does.
EXTRA_CASES = [
    (
        "2\nLOAD r1 c; ADD r1 1; STORE c r1\nLOAD r2 c; ADD r2 1; STORE c r2\n2\nCAN c=1\nALWAYS c=2\n",
        "INTERLEAVINGS 20\nc=1 r1=1 r2=1 : 18\nc=2 r1=1 r2=2 : 1\nc=2 r1=2 r2=1 : 1\nYES 112122\nNO 112122\n",
    ),
    (
        "2\nFADD r1 c 1\nFADD r2 c 1\n1\nALWAYS c=2\n",
        "INTERLEAVINGS 2\nc=2 r1=0 r2=1 : 1\nc=2 r1=1 r2=0 : 1\nYES\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
