"""FX Rates and Arbitrage.

Source: https://algo.monster/problems/quant_ps_fx_rates_and_arbitrage (C++ original)

Problem
-------
A directed graph of FX quotes. Input: the currency codes on one line, the
command count, commands.

    RATE A B r     set A -> B (B -> A is a separate quote)
    QUERY A B      the best product of rates along any path, printed with 6
                   decimals; UNREACHABLE; or (Part 2) UNBOUNDED if a
                   profitable cycle is reachable from A and can reach B
    ARBITRAGE      YES if any cycle has product > 1, else NO

C++ -> Python
-------------
`f"{x:.6f}"` rounds the double correctly, and the tests leave a 1e-7 margin
for that. `fractions.Fraction` would be exact but much slower. The usual
textbook move is Bellman-Ford on -log(rate) to find a negative cycle. Here
Floyd-Warshall on products with max/× is simpler and gives all pairs at once.

Approach
--------
Max-product Floyd-Warshall, O(C^3), recomputed only after a RATE, then
cached. Node k is on a profitable cycle iff best[k][k] > 1 + 1e-9. Values
are clamped at 1e300, so a cycle can't overflow to inf (0 * inf would give
nan). Each row update is a list comprehension, which keeps the C^3 loop fast
enough in Python.
"""

from __future__ import annotations

import sys

BIG = 1e300
EPS = 1 + 1e-9


def process_commands(currencies: list[str], commands: list[str]) -> list[str]:
    idx = {c: i for i, c in enumerate(currencies)}
    n = len(currencies)
    rate = [[0.0] * n for _ in range(n)]
    best: list[list[float]] | None = None
    pos_cycle: list[int] = []
    out: list[str] = []

    def compute() -> None:
        nonlocal best, pos_cycle
        d = [row[:] for row in rate]
        for i in range(n):
            d[i][i] = max(d[i][i], 1.0)  # the empty path
        for k in range(n):
            dk = d[k]
            for i in range(n):
                dik = d[i][k]
                if dik > 0.0:
                    row = d[i]
                    d[i] = [a if a >= (c := min(dik * b, BIG)) else c for a, b in zip(row, dk)]
        best = d
        pos_cycle = [k for k in range(n) if d[k][k] > EPS]

    for line in commands:
        p = line.split()
        if p[0] == "RATE":
            rate[idx[p[1]]][idx[p[2]]] = float(p[3])
            best = None
            continue
        if best is None:
            compute()
        if p[0] == "ARBITRAGE":
            out.append("YES" if pos_cycle else "NO")
        else:
            a, b = idx[p[1]], idx[p[2]]
            if any(best[a][k] > 0 and best[k][b] > 0 for k in pos_cycle):
                out.append("UNBOUNDED")
            elif best[a][b] == 0.0:
                out.append("UNREACHABLE")
            else:
                out.append(f"{best[a][b]:.6f}")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cur = lines[0].split()
    n = int(lines[1])
    return "".join(x + "\n" for x in process_commands(cur, lines[2 : 2 + n]))


SAMPLE_IN = """USD EUR JPY
4
RATE USD EUR 0.900000
RATE EUR JPY 130.000000
RATE USD JPY 110.000000
QUERY USD JPY
"""
SAMPLE_OUT = """117.000000
"""

# Own cases: an exactly-1 cycle is not arbitrage; a profitable one makes
# downstream queries UNBOUNDED but leaves an unrelated pair alone.
EXTRA_CASES = [
    (
        "USD EUR GBP JPY\n9\nRATE USD EUR 0.8\nRATE EUR GBP 0.8\nRATE GBP USD 1.5625\nARBITRAGE\n"
        "QUERY USD GBP\nRATE GBP USD 1.6\nRATE JPY USD 0.01\nQUERY JPY EUR\nQUERY USD JPY\n",
        "NO\n0.640000\nUNBOUNDED\nUNREACHABLE\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
