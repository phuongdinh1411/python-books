"""Limit Order Book (price-time priority matching).

Source: https://algo.monster/problems/quant_ps_limit_order_book (C++ original)

Problem
-------
    NEW id B|S price qty   match against the opposite side (best price first,
                           FIFO within a level, trading at the RESTING price),
                           printing "TRADE buy_id sell_id price qty" per fill;
                           any remainder rests
    BOOK                   "BOOK bid_price bid_qty ask_price ask_qty" (NONE 0 if empty)
    CANCEL id              remove a resting order's remainder (unknown ids are ignored)

C++ -> Python
-------------
C++ uses `std::map<price, level>` (or a tick array, as in the price ladder)
with an intrusive FIFO per level. Python: a dict price -> deque of order ids
for the FIFO, and a heap of prices for the best level (negated for bids),
with lazy deletion of emptied levels. Cancel marks the order dead (lazy) and
fixes the level total, so it's O(1).

Approach
--------
Matching is O((fills + levels crossed) log L). The deque head skips cancelled
orders lazily.
"""

from __future__ import annotations

import heapq
import sys
from collections import deque


class Side:
    def __init__(self, is_bid: bool):
        self.is_bid = is_bid
        self.levels: dict[int, deque[int]] = {}
        self.totals: dict[int, int] = {}
        self.heap: list[int] = []

    def best(self) -> int | None:
        while self.heap:
            p = -self.heap[0] if self.is_bid else self.heap[0]
            if self.totals.get(p, 0) > 0:
                return p
            heapq.heappop(self.heap)
            self.levels.pop(p, None)
            self.totals.pop(p, None)
        return None

    def add(self, price: int, oid: int, qty: int) -> None:
        if price not in self.levels:
            self.levels[price] = deque()
            self.totals[price] = 0
            heapq.heappush(self.heap, -price if self.is_bid else price)
        self.levels[price].append(oid)
        self.totals[price] += qty


def process_commands(commands: list[str]) -> list[str]:
    bids, asks = Side(True), Side(False)
    orders: dict[int, list] = {}  # id -> [side, price, remaining]
    out: list[str] = []
    for line in commands:
        p = line.split()
        if p[0] == "BOOK":
            parts = []
            for s in (bids, asks):
                b = s.best()
                parts.append("NONE 0" if b is None else f"{b} {s.totals[b]}")
            out.append("BOOK " + " ".join(parts))
        elif p[0] == "CANCEL":
            o = orders.get(int(p[1]))
            if o and o[2] > 0:
                side = bids if o[0] == "B" else asks
                side.totals[o[1]] -= o[2]
                o[2] = 0
        else:
            oid, sd, price, qty = int(p[1]), p[2], int(p[3]), int(p[4])
            if oid in orders and orders[oid][2] > 0:
                continue  # id still resting: reusing it would orphan the old order
            book, opp = (bids, asks) if sd == "B" else (asks, bids)
            while qty > 0:
                best = opp.best()
                if best is None or (best > price if sd == "B" else best < price):
                    break
                q = opp.levels[best]
                if not q:  # defensive: totals and FIFO disagree, drop the level
                    opp.totals[best] = 0
                    continue
                while qty > 0 and q:
                    rid = q[0]
                    rest = orders[rid]
                    if rest[2] == 0:  # cancelled or filled: skip lazily
                        q.popleft()
                        continue
                    fill = min(qty, rest[2])
                    buy, sell = (oid, rid) if sd == "B" else (rid, oid)
                    out.append(f"TRADE {buy} {sell} {best} {fill}")
                    rest[2] -= fill
                    opp.totals[best] -= fill
                    qty -= fill
                    if rest[2] == 0:
                        q.popleft()
            orders[oid] = [sd, price, qty]
            if qty > 0:
                book.add(price, oid, qty)
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """4
NEW 10 S 105 2
NEW 11 S 105 3
NEW 12 B 106 4
BOOK
"""
SAMPLE_OUT = """TRADE 12 10 105 2
TRADE 12 11 105 2
BOOK NONE 0 105 1
"""

# Own case: a cancel in the middle of a level; a sell sweeps two bid levels.
EXTRA_CASES = [
    (
        "6\nNEW 1 B 100 5\nNEW 2 B 101 1\nNEW 3 B 100 2\nCANCEL 1\nNEW 4 S 99 4\nBOOK\n",
        "TRADE 2 4 101 1\nTRADE 3 4 100 2\nBOOK NONE 0 99 1\n",
    ),
    # Review regression: a NEW reusing a live id is ignored (it used to hang the matcher).
    ('4\nNEW 1 B 100 5\nNEW 1 B 99 3\nNEW 2 S 99 8\nBOOK\n', 'TRADE 1 2 100 5\nBOOK NONE 0 99 3\n'),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
