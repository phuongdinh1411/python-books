"""Branch Predictor Simulator.

Source: https://algo.monster/problems/quant_ps_branch_predictor (C++ original)

Problem
-------
Simulate 2-bit saturating counters (0..3, starting at 1; 2 and 3 predict T).
Input: predictor (BIMODAL | GSHARE | BOTH), k index bits, h history bits,
entry count, entries (`pc T|N` or `LOOP pc n` = n-1 taken, then one not
taken).

    bimodal index = pc & (2^k - 1)
    gshare  index = (pc ^ history) & (2^k - 1);
            then history = ((history << 1) | bit) & (2^h - 1)

Output per branch: "pc index counter prediction outcome HIT|MISS", or in BOTH
mode "pc outcome bp bres gp gres". Totals: "TOTAL n MISSES m", or
"TOTAL n BIMODAL m1 GSHARE m2".

C++ -> Python
-------------
Branch prediction matters in Python's interpreter loop (computed gotos in
ceval), but from Python code you see it only in NumPy-level tricks:
branchless `np.where`, or sorting data before a filter. The classic
"sorted array is faster" demo is a branch predictor effect.

Approach
--------
A direct simulation. LOOP expands lazily, so each branch costs O(1).
"""

from __future__ import annotations

import sys


class Predictor:
    def __init__(self, k: int, h: int):
        self.mask = (1 << k) - 1
        self.hmask = (1 << h) - 1
        self.table = [1] * (1 << k)
        self.history = 0

    def step(self, pc: int, taken: bool) -> tuple[int, int, str, bool]:
        idx = (pc ^ self.history) & self.mask
        c = self.table[idx]
        pred = c >= 2
        self.table[idx] = min(3, c + 1) if taken else max(0, c - 1)
        self.history = ((self.history << 1) | taken) & self.hmask
        return idx, c, "T" if pred else "N", pred == taken


def simulate_predictor(predictor: str, index_bits: int, history_bits: int, trace) -> list[str]:
    bim = Predictor(index_bits, 0)
    gsh = Predictor(index_bits, history_bits)
    out: list[str] = []
    n = m_b = m_g = 0

    def branches():
        for line in trace:
            p = line.split()
            if p[0] == "LOOP":
                pc, cnt = int(p[1]), int(p[2])
                for i in range(cnt):
                    yield pc, i < cnt - 1
            else:
                yield int(p[0]), p[1] == "T"

    for pc, taken in branches():
        n += 1
        o = "T" if taken else "N"
        if predictor == "BOTH":
            _, _, bp, bh = bim.step(pc, taken)
            _, _, gp, gh = gsh.step(pc, taken)
            m_b += not bh
            m_g += not gh
            out.append(f"{pc} {o} {bp} {'HIT' if bh else 'MISS'} {gp} {'HIT' if gh else 'MISS'}")
        else:
            idx, c, pred, hit = (bim if predictor == "BIMODAL" else gsh).step(pc, taken)
            m_b += not hit
            out.append(f"{pc} {idx} {c} {pred} {o} {'HIT' if hit else 'MISS'}")
    if predictor == "BOTH":
        out.append(f"TOTAL {n} BIMODAL {m_b} GSHARE {m_g}")
    else:
        out.append(f"TOTAL {n} MISSES {m_b}")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    pred, k, h, n = lines[0].strip(), int(lines[1]), int(lines[2]), int(lines[3])
    return "".join(x + "\n" for x in simulate_predictor(pred, k, h, lines[4 : 4 + n]))


SAMPLE_IN = """BIMODAL
2
0
7
1203 N
1203 T
1203 T
1203 T
1203 N
1203 T
1201 T
"""
SAMPLE_OUT = """1203 3 1 N N HIT
1203 3 0 N T MISS
1203 3 1 N T MISS
1203 3 2 T T HIT
1203 3 3 T N MISS
1203 3 2 T T HIT
1201 1 1 N T MISS
TOTAL 7 MISSES 4
"""

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
