"""MESI Coherence Simulator.

Source: https://algo.monster/problems/quant_ps_mesi_simulator (C++ original)

Problem
-------
Simulate MESI over private, unlimited caches. Input: core count, command
count, commands.

    Ck READ x    hit if M/E/S; else BusRd -> E (no other valid copy) or S
    Ck WRITE x   M: nothing; E -> M silently; S: BusUpgr; I: BusRdX
    Ck EVICT x   -> I (a writeback if it was M); never sends a bus message
    STATS        "STATS: BusRd=a BusRdX=b BusUpgr=c invalidations=i writebacks=w"
    LOOP n Ck OP x ...   run the body n times silently, then print the
                         counters this loop added

Snoops: BusRd turns M into S (with a writeback) and E into S. BusRdX turns
M into I (with a writeback) and E/S into I. BusUpgr turns S into I.
Report: "<cmd>: <msg>, Cj X->Y[ writeback], ..." for every core whose state
changed, in core order.

C++ -> Python
-------------
MESI is why "one shared counter incremented by N threads" doesn't scale in
any language: each increment needs the line in M on that core. In Python use
per-thread or per-process partial counts and merge them at the end.
`multiprocessing.Value` with a lock is the slow shared-counter version.

Approach
--------
state[line] = a list of per-core states. Each op is O(cores).
"""

from __future__ import annotations

import sys

KEYS = ("BusRd", "BusRdX", "BusUpgr", "invalidations", "writebacks")


def process_commands(cores: int, commands: list[str]) -> list[str]:
    state: dict[str, list[str]] = {}
    stats = dict.fromkeys(KEYS, 0)
    out: list[str] = []

    def op(core: int, kind: str, x: str) -> str:
        st = state.setdefault(x, ["I"] * cores)
        old = st[:]
        wb = [False] * cores
        msg = "none"
        me = st[core]
        if kind == "READ":
            if me == "I":
                msg = "BusRd"
                others_valid = any(s != "I" for j, s in enumerate(st) if j != core)
                for j in range(cores):
                    if j != core and st[j] in ("M", "E"):
                        wb[j] = st[j] == "M"
                        st[j] = "S"
                st[core] = "S" if others_valid else "E"
        elif kind == "WRITE":
            if me in ("S", "I"):
                msg = "BusUpgr" if me == "S" else "BusRdX"
                for j in range(cores):
                    if j != core and st[j] != "I":
                        wb[j] = st[j] == "M"
                        st[j] = "I"
                        stats["invalidations"] += 1
            st[core] = "M"
        else:  # EVICT
            wb[core] = me == "M"
            st[core] = "I"
        if msg != "none":
            stats[msg] += 1
        stats["writebacks"] += sum(wb)
        parts = [msg]
        for j in range(cores):
            if old[j] != st[j]:
                parts.append(f"C{j} {old[j]}->{st[j]}" + (" writeback" if wb[j] else ""))
        return ", ".join(parts)

    def fmt(d: dict[str, int]) -> str:
        return " ".join(f"{k}={d[k]}" for k in KEYS)

    for line in commands:
        p = line.split()
        if p[0] == "STATS":
            out.append("STATS: " + fmt(stats))
        elif p[0] == "LOOP":
            before = dict(stats)
            body = [(int(p[i][1:]), p[i + 1], p[i + 2]) for i in range(2, len(p), 3)]
            for _ in range(int(p[1])):
                for c, kind, x in body:
                    op(c, kind, x)
            out.append(f"{line}: " + fmt({k: stats[k] - before[k] for k in KEYS}))
        else:
            out.append(f"{line}: " + op(int(p[0][1:]), p[1], p[2]))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cores, n = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_commands(cores, lines[2 : 2 + n]))


SAMPLE_IN = """2
11
C0 READ a
C0 READ a
C1 READ a
C1 WRITE a
C1 WRITE a
C0 READ a
C0 WRITE a
C1 WRITE a
C1 READ b
C1 WRITE b
C0 READ b
"""
SAMPLE_OUT = """C0 READ a: BusRd, C0 I->E
C0 READ a: none
C1 READ a: BusRd, C0 E->S, C1 I->S
C1 WRITE a: BusUpgr, C0 S->I, C1 S->M
C1 WRITE a: none
C0 READ a: BusRd, C0 I->S, C1 M->S writeback
C0 WRITE a: BusUpgr, C0 S->M, C1 S->I
C1 WRITE a: BusRdX, C0 M->I writeback, C1 I->M
C1 READ b: BusRd, C1 I->E
C1 WRITE b: none, C1 E->M
C0 READ b: BusRd, C0 I->S, C1 M->S writeback
"""

# Own case: ping-pong on one line (false sharing) vs. two separate lines.
EXTRA_CASES = [
    (
        "2\n2\nLOOP 3 C0 WRITE x C1 WRITE x\nLOOP 3 C0 WRITE a C1 WRITE b\n",
        "LOOP 3 C0 WRITE x C1 WRITE x: BusRd=0 BusRdX=6 BusUpgr=0 invalidations=5 writebacks=5\n"
        "LOOP 3 C0 WRITE a C1 WRITE b: BusRd=0 BusRdX=2 BusUpgr=0 invalidations=0 writebacks=0\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
