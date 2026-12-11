"""Tick-Indexed Price Ladder.

Source: https://algo.monster/problems/quant_ps_price_ladder (C++ original)

Problem
-------
Keep per-side quantities in an array over a band of `levels` grid prices:
level i holds price base + i*tick. Input: base, tick_size, levels, command
count, commands.

    SET side price qty      replace the quantity (0 empties the level)
    ADD side price delta    add a signed delta
                            (either one prints OUT_OF_BAND if the price is
                            outside the band, and changes nothing)
    BEST                    "BID p:q ASK p:q", NONE for an empty side
    DEPTH side k            the best k non-empty levels, outward from the best
    RECENTER new_base       move the band; levels that fall outside it are
                            dropped -> "DROPPED b a" (non-empty levels lost per side)

The best index is cached. It moves only when a level closer to the spread
becomes non-empty, or when the best itself empties, in which case it scans
outward (bids downward, asks upward).

C++ -> Python
-------------
The C++ point is "array indexed by tick beats std::map": contiguous memory
and O(1) updates. In Python a list of ints is still an array of pointers, but
the indexing trick works the same way. For speed you'd use `array('q')` or a
NumPy int64 array, and `np.flatnonzero` would do the best-level rescan in C.
Prices go up to 10^12, which is no problem for Python ints.

Approach
--------
Per side: a qty list and a cached best index (sentinel -1 for bids and
`levels` for asks when the side is empty). Updates are O(1) amortized, the
rescan is O(distance to the next level), and DEPTH and RECENTER are O(levels).
"""

from __future__ import annotations

import sys


class Ladder:
    def __init__(self, base: int, tick: int, levels: int):
        self.base, self.tick, self.levels = base, tick, levels
        self.qty = {"BID": [0] * levels, "ASK": [0] * levels}
        self.best = {"BID": -1, "ASK": levels}

    def _better(self, side: str, i: int, j: int) -> bool:
        return i > j if side == "BID" else i < j

    def update(self, side: str, price: int, value: int, add: bool) -> str | None:
        i, rem = divmod(price - self.base, self.tick)
        if rem or not 0 <= i < self.levels:
            return "OUT_OF_BAND"
        q = self.qty[side]
        q[i] = q[i] + value if add else value
        best = self.best[side]
        if q[i] > 0 and self._better(side, i, best):
            self.best[side] = i
        elif q[i] == 0 and i == best:
            step = -1 if side == "BID" else 1
            j = i + step
            while 0 <= j < self.levels and q[j] == 0:
                j += step
            self.best[side] = j  # -1 or `levels` when the side is now empty
        return None

    def _fmt(self, i: int, side: str) -> str:
        return f"{self.base + i * self.tick}:{self.qty[side][i]}"

    def depth(self, side: str, k: int) -> list[str]:
        q, out = self.qty[side], []
        step = -1 if side == "BID" else 1
        j = self.best[side]
        while 0 <= j < self.levels and len(out) < k:
            if q[j]:
                out.append(self._fmt(j, side))
            j += step
        return out

    def recenter(self, new_base: int) -> str:
        dropped = {}
        for side in ("BID", "ASK"):
            old, new = self.qty[side], [0] * self.levels
            lost = 0
            for i, v in enumerate(old):
                if v:
                    j = (self.base + i * self.tick - new_base) // self.tick
                    if 0 <= j < self.levels:
                        new[j] = v
                    else:
                        lost += 1
            self.qty[side], dropped[side] = new, lost
        self.base = new_base
        bids = [i for i, v in enumerate(self.qty["BID"]) if v]
        asks = [i for i, v in enumerate(self.qty["ASK"]) if v]
        self.best = {"BID": bids[-1] if bids else -1, "ASK": asks[0] if asks else self.levels}
        return f"DROPPED {dropped['BID']} {dropped['ASK']}"


def process_commands(base: int, tick_size: int, levels: int, commands: list[str]) -> list[str]:
    lad = Ladder(base, tick_size, levels)
    out: list[str] = []
    for line in commands:
        p = line.split()
        if p[0] in ("SET", "ADD"):
            msg = lad.update(p[1], int(p[2]), int(p[3]), add=p[0] == "ADD")
            if msg:
                out.append(msg)
        elif p[0] == "BEST":
            parts = []
            for side in ("BID", "ASK"):
                top = lad.depth(side, 1)
                parts.append(f"{side} {top[0] if top else 'NONE'}")
            out.append(" ".join(parts))
        elif p[0] == "DEPTH":
            lv = lad.depth(p[1], int(p[2]))
            out.append(f"{p[1]} {' '.join(lv) if lv else 'NONE'}")
        elif p[0] == "RECENTER":
            out.append(lad.recenter(int(p[1])))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    base, tick, levels, n = (int(x) for x in lines[:4])
    return "".join(x + "\n" for x in process_commands(base, tick, levels, lines[4 : 4 + n]))


SAMPLE_IN = """19000
5
8
9
SET BID 19010 300
SET BID 19000 100
SET ASK 19020 200
SET ASK 19030 400
BEST
DEPTH ASK 3
ADD BID 19010 -300
BEST
DEPTH BID 2
"""
SAMPLE_OUT = """BID 19010:300 ASK 19020:200
ASK 19020:200 19030:400
BID 19000:100 ASK 19020:200
BID 19000:100
"""

# Own case: an out-of-band set; recentering up drops the 19000 bid.
EXTRA_CASES = [
    (
        "19000\n5\n8\n5\nSET BID 19000 1\nSET BID 19005 2\nSET ASK 19100 3\nRECENTER 19005\nBEST\n",
        "OUT_OF_BAND\nDROPPED 1 0\nBID 19005:2 ASK NONE\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
