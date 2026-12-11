"""Market Data Gap Recovery.

Source: https://algo.monster/problems/quant_ps_market_data_gap_recovery (C++ original)

Problem
-------
Build top of book from snapshots plus sequenced deltas. Input: a line count
(including each snapshot's level lines), then the lines.

    SNAPSHOT seq nb na + nb "B price size" + na "A price size"
                        replace the book, last = seq, feed trusted
    DELTA seq side price size
                        applied only if trusted and seq == last + 1
                        (size 0 removes the level); otherwise print
                        "GAP last+1 seq" and mark the feed gapped. While
                        gapped, every delta is rejected until the next snapshot
    QUERY               no change

After each applied event, print "BID p s | ASK p s" (NONE 0 for an empty side).

C++ -> Python
-------------
This is the core of every feed handler (an A/B arbiter plus snapshot
recovery). In Python, keep levels in a dict and the best price in a lazy
heap, or use `sortedcontainers.SortedDict` for full depth. The key design
point: once one delta is lost, the book is untrustworthy until a snapshot,
even if the missing seq shows up later.

Note: the statement treats a duplicate (seq <= last) as a gap too. A real
A/B arbiter would silently drop duplicates instead (lesson 7.3), so say so
in an interview.

Approach
--------
A dict per side plus a lazy-deletion heap (negated prices for bids). Each
op is O(log n) amortized.
"""

from __future__ import annotations

import heapq
import sys


class Side:
    def __init__(self, bid: bool):
        self.bid = bid
        self.levels: dict[int, int] = {}
        self.heap: list[int] = []

    def set(self, price: int, size: int) -> None:
        if size == 0:
            self.levels.pop(price, None)
        else:
            if price not in self.levels:
                heapq.heappush(self.heap, -price if self.bid else price)
            self.levels[price] = size

    def best(self) -> str:
        while self.heap:
            p = -self.heap[0] if self.bid else self.heap[0]
            if p in self.levels:
                return f"{p} {self.levels[p]}"
            heapq.heappop(self.heap)
        return "NONE 0"


def process_events(lines: list[str]) -> list[str]:
    bids, asks = Side(True), Side(False)
    last = 0  # before any snapshot the feed is untrusted, so a delta reports GAP 1 seq
    trusted = False
    out: list[str] = []

    def top() -> str:
        return f"BID {bids.best()} | ASK {asks.best()}"

    i = 0
    while i < len(lines):
        p = lines[i].split()
        i += 1
        if p[0] == "SNAPSHOT":
            last, nb, na = int(p[1]), int(p[2]), int(p[3])
            bids, asks = Side(True), Side(False)
            for j in range(nb + na):
                _, price, size = lines[i + j].split()
                (bids if j < nb else asks).set(int(price), int(size))
            i += nb + na
            trusted = True
            out.append(top())
        elif p[0] == "QUERY":
            out.append(top())
        else:  # DELTA
            seq = int(p[1])
            if trusted and seq == last + 1:
                (bids if p[2] == "B" else asks).set(int(p[3]), int(p[4]))
                last = seq
                out.append(top())
            else:
                trusted = False
                out.append(f"GAP {last + 1} {seq}")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_events(lines[1 : 1 + n]))


SAMPLE_IN = """8
SNAPSHOT 10 1 1
B 100 5
A 102 3
DELTA 11 B 101 2
DELTA 13 A 102 0
QUERY
SNAPSHOT 14 0 1
A 103 4
"""
SAMPLE_OUT = """BID 100 5 | ASK 102 3
BID 101 2 | ASK 102 3
GAP 12 13
BID 101 2 | ASK 102 3
BID NONE 0 | ASK 103 4
"""

# Own case: once gapped, even the "right" seq is rejected.
EXTRA_CASES = [
    (
        "5\nSNAPSHOT 1 1 0\nB 10 1\nDELTA 3 B 11 1\nDELTA 2 B 11 1\nQUERY\n",
        "BID 10 1 | ASK NONE 0\nGAP 2 3\nGAP 2 2\nBID 10 1 | ASK NONE 0\n",
    ),
    # Review regression: a delta before any snapshot is a gap, not a crash.
    ('1\nDELTA 1 B 10 1\n', 'GAP 1 1\n'),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
