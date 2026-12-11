"""Market Data Toolkit (four cold-path utilities behind one entry point).

Source: https://algo.monster/problems/quant_ps_market_data_toolkit (C++ original)

Problem
-------
The first line after the count picks the mode:

* INDUSTRY_EXPOSURE: join tickers -> industry, price and qty; print each
  industry's share in tenths of a percent, rounded half up:
  (2000*v + total) // (2*total). "0.0" if total == 0.
* ETF_LIQUIDATE: sell whole ETF shares (each <= held) so that every stock's
  remaining dollar exposure is <= threshold, minimizing the sold value. Ties
  go to the lexicographically smallest vector of sold counts. At most 6 ETFs
  and at most 8 shares each. Prints the value, then the counts.
* NBO_SPREAD: the share of rows where both internal prices are within 10% of
  the NBO, in basis points rounded half up, printed as "66.67".
* TREE_VALIDATE: does the token line equal the preorder serialization
  (`#` = null) of the given tree? VALID / INVALID.

C++ -> Python
-------------
Every number here is an exact integer, so Python's ints need no 64-bit care.
The tree can be a 10^5-deep chain: recursive preorder would hit Python's
recursion limit (~1000), so use an explicit stack, which you'd want in C++
too to avoid stack overflow.

Approach
--------
* ETF: a DFS in lexicographic order with branch-and-bound. Prune when the
  value so far >= the best (an equal value found later is lex-larger), or
  when selling everything that remains still can't fix some stock.
* TREE: an iterative preorder generator compared token by token.
"""

from __future__ import annotations

import sys


def _round_half_up(num: int, den: int) -> int:
    return (2 * num + den) // (2 * den)


def industry_exposure(lines: list[str]) -> list[str]:
    i = 0
    n = int(lines[i]); i += 1  # fmt: skip
    industries = []
    for _ in range(n):
        p = lines[i].split()
        i += 1
        industries.append((p[0], p[2 : 2 + int(p[1])]))
    m = int(lines[i]); i += 1  # fmt: skip
    price = {}
    for _ in range(m):
        t, v = lines[i].split()
        i += 1
        price[t] = int(v)
    h = int(lines[i]); i += 1  # fmt: skip
    held = {}
    for _ in range(h):
        t, q = lines[i].split()
        i += 1
        held[t] = int(q)
    values = [sum(price.get(t, 0) * held.get(t, 0) for t in tickers) for _, tickers in industries]
    total = sum(values)
    out = []
    for (name, _), v in zip(industries, values):
        tenths = _round_half_up(v * 1000, total) if total else 0
        out.append(f"{name} {tenths // 10}.{tenths % 10}")
    return out


def etf_liquidate(lines: list[str]) -> list[str]:
    i = 0
    e = int(lines[i]); i += 1  # fmt: skip
    etfs = []
    for _ in range(e):
        p = lines[i].split()
        i += 1
        k = int(p[1])
        etfs.append((p[0], [(p[2 + 2 * j], int(p[3 + 2 * j])) for j in range(k)]))
    h = int(lines[i]); i += 1  # fmt: skip
    held_by_name = {}
    for _ in range(h):
        name, s = lines[i].split()
        i += 1
        held_by_name[name] = int(s)
    pcount = int(lines[i]); i += 1  # fmt: skip
    price = {}
    for _ in range(pcount):
        s, v = lines[i].split()
        i += 1
        price[s] = int(v)
    threshold = int(lines[i])

    stocks = sorted({s for _, comps in etfs for s, _ in comps})
    sidx = {s: j for j, s in enumerate(stocks)}
    held = [held_by_name.get(name, 0) for name, _ in etfs]
    per_share = []  # exposure vector per share of each ETF
    share_value = []
    for _, comps in etfs:
        vec = [0] * len(stocks)
        for s, q in comps:
            vec[sidx[s]] = q * price[s]
        per_share.append(vec)
        share_value.append(sum(vec))
    exposure = [sum(held[k] * per_share[k][j] for k in range(e)) for j in range(len(stocks))]
    # suffix_max[k][j] = the most exposure ETFs k.. can still remove from stock j
    suffix_max = [[0] * len(stocks) for _ in range(e + 1)]
    for k in range(e - 1, -1, -1):
        suffix_max[k] = [a + held[k] * b for a, b in zip(suffix_max[k + 1], per_share[k])]

    best_value = [None]
    best_vec: list[list[int]] = [[]]
    sold = [0] * e

    def dfs(k: int, value: int, exp: list[int]) -> None:
        if best_value[0] is not None and value >= best_value[0]:
            return
        if any(x - r > threshold for x, r in zip(exp, suffix_max[k])):
            return  # infeasible even if we sell everything left
        if k == e:
            best_value[0], best_vec[0] = value, sold[:]
            return
        for c in range(held[k] + 1):
            sold[k] = c
            dfs(k + 1, value + c * share_value[k], [x - c * y for x, y in zip(exp, per_share[k])])
        sold[k] = 0

    dfs(0, 0, exposure)
    return [str(best_value[0]), " ".join(map(str, best_vec[0]))]


def nbo_spread(lines: list[str]) -> list[str]:
    r = int(lines[0])
    passing = 0
    for row in lines[1 : 1 + r]:
        nb, no, _, ib, io, _ = map(int, row.split())
        if abs(nb - ib) * 10 <= nb and abs(no - io) * 10 <= no:
            passing += 1
    bp = _round_half_up(passing * 10000, r)
    return [f"{bp // 100}.{bp % 100:02d}"]


def tree_validate(lines: list[str]) -> list[str]:
    n = int(lines[0])
    nodes = [tuple(map(int, lines[1 + j].split())) for j in range(n)]
    tokens = lines[1 + n].split() if len(lines) > 1 + n else []

    def preorder():
        stack = [0]
        while stack:
            v = stack.pop()
            if v == -1:
                yield "#"
                continue
            val, left, right = nodes[v]
            yield str(val)
            stack.append(right)
            stack.append(left)

    expected = list(preorder())
    return ["VALID" if expected == tokens else "INVALID"]


MODES = {
    "INDUSTRY_EXPOSURE": industry_exposure,
    "ETF_LIQUIDATE": etf_liquidate,
    "NBO_SPREAD": nbo_spread,
    "TREE_VALIDATE": tree_validate,
}


def run_toolkit(lines: list[str]) -> list[str]:
    return MODES[lines[0].strip()](lines[1:])


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in run_toolkit(lines[1 : 1 + n]))


SAMPLE_IN = """12
INDUSTRY_EXPOSURE
2
Tech 3 Apple GOOG NVDA
Automotive 2 Toyota GM
3
Apple 23
GOOG 17
GM 2
3
Apple 2
GOOG 1
GM 4
"""
SAMPLE_OUT = """Tech 88.7
Automotive 11.3
"""

# Own cases, one per remaining mode.
EXTRA_CASES = [
    # E1 = {X:1}, E2 = {X:1, Y:1}; X = 10, Y = 1; threshold 25 on 2+2 shares.
    # Exposure X = 40 -> sell 2 shares' worth of X; E1 is cheaper (10 < 11).
    ("11\nETF_LIQUIDATE\n2\nE1 1 X 1\nE2 2 X 1 Y 1\n2\nE1 2\nE2 2\n2\nX 10\nY 1\n25\n", "20\n2 0\n"),
    ("5\nNBO_SPREAD\n3\n100 110 0 95 112 0\n100 110 0 80 110 0\n100 110 0 100 121 0\n", "66.67\n"),
    ("6\nTREE_VALIDATE\n3\n1 1 2\n2 -1 -1\n3 -1 -1\n1 2 # # 3 # #\n", "VALID\n"),
    ("4\nTREE_VALIDATE\n1\n5 -1 -1\n5 #\n", "INVALID\n"),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
