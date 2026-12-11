"""Hierarchical Risk Limits.

Source: https://algo.monster/problems/quant_ps_hierarchical_risk_limits (C++ original)

Problem
-------
Accounts form a tree (trader -> desk -> firm), and any account may hold
positions. direct(a) = sum over symbols of |position| * price.
aggregate(a) = direct(a) + the aggregates of a's children. An account
breaches when aggregate > limit. Input: the accounts (`parent limit`), the
prices (`symbol price`) and the events (`TRADE acct sym delta`,
`PRICE sym p`), each as a count line plus rows. After every event, print
`OK` or `BREACH k a1 .. ak` (ascending).

C++ -> Python
-------------
Same algorithm in any language: apply the change in direct exposure along
the ancestor path (O(depth)) instead of recomputing the whole tree, and keep
the breach set incrementally. Long and short positions never net across
accounts, because gross exposure uses abs().

Approach
--------
* TRADE: the direct change is |new|*p - |old|*p; add it to agg[a] and to
  every ancestor, updating the breach set on the way.
* PRICE: for each holder of the symbol, its change is |pos| * (new - old).
  Holders are tracked per symbol.
Cost: O(depth) per affected account, plus sorting the breach set when printing.
"""

from __future__ import annotations

import sys
from collections import defaultdict


def process_events(accounts: list[list[int]], prices: list[list], events: list[list[str]]) -> list[str]:
    parent = [a[0] for a in accounts]
    limit = [a[1] for a in accounts]
    price = {s: int(p) for s, p in prices}
    pos: dict[tuple[int, str], int] = defaultdict(int)
    holders: defaultdict[str, set[int]] = defaultdict(set)
    agg = [0] * len(accounts)
    breached: set[int] = set()
    out: list[str] = []

    def bump(a: int, d: int) -> None:
        while a != -1 and d:
            agg[a] += d
            if agg[a] > limit[a]:
                breached.add(a)
            else:
                breached.discard(a)
            a = parent[a]

    for ev in events:
        if ev[0] == "TRADE":
            a, sym, delta = int(ev[1]), ev[2], int(ev[3])
            old = pos[(a, sym)]
            new = old + delta
            pos[(a, sym)] = new
            (holders[sym].add if new else holders[sym].discard)(a)
            bump(a, (abs(new) - abs(old)) * price[sym])
        else:  # PRICE
            sym, newp = ev[1], int(ev[2])
            oldp, price[sym] = price[sym], newp
            for a in holders[sym]:
                bump(a, abs(pos[(a, sym)]) * (newp - oldp))
        out.append(
            "OK" if not breached else f"BREACH {len(breached)} " + " ".join(map(str, sorted(breached)))
        )
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    i = 0
    n = int(lines[i]); i += 1  # fmt: skip
    accounts = [list(map(int, lines[i + j].split())) for j in range(n)]
    i += n
    m = int(lines[i]); i += 1  # fmt: skip
    prices = [lines[i + j].split() for j in range(m)]
    i += m
    e = int(lines[i]); i += 1  # fmt: skip
    events = [lines[i + j].split() for j in range(e)]
    return "".join(x + "\n" for x in process_events(accounts, prices, events))


SAMPLE_IN = """3
-1 90
0 60
1 30
1
X 10
3
TRADE 2 X 4
TRADE 1 X 3
TRADE 2 X -2
"""
SAMPLE_OUT = """BREACH 1 2
BREACH 2 1 2
OK
"""

# Own case: a long and a short sibling both add to the parent; a price drop clears it.
EXTRA_CASES = [
    (
        "3\n-1 50\n0 100\n0 100\n1\nX 10\n3\nTRADE 1 X 3\nTRADE 2 X -3\nPRICE X 5\n",
        "OK\nBREACH 1 0\nOK\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
