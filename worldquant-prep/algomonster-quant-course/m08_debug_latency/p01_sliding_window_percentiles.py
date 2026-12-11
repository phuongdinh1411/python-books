"""Sliding Window Percentiles.

Source: https://algo.monster/problems/quant_ps_sliding_window_percentiles (C++ original)

Problem
-------
Keep the W most recent measurements (id, value) and answer nearest-rank
percentiles: rank = max(1, (p*n + 99) // 100) over the sorted values.

    PUSH id value     add as newest; evict the oldest if the window exceeds W
    QUERY p           the value at that rank, or EMPTY
    UPDATE id value   change the value, keep its age (ignored if absent)
    REMOVE id         delete it (ignored if absent); it no longer counts toward W

C++ -> Python
-------------
C++ would use two indexes over the same records (a FIFO for age plus an
order-statistics tree such as `__gnu_pbds::tree`, or two multisets). Python
has no balanced tree in the stdlib. Options: `sortedcontainers.SortedList`
(the common interview answer), or, since the whole input is known up front,
a Fenwick tree over coordinate-compressed values, used here. For streaming
production metrics you'd use a histogram (next problem), not exact ranks.

Approach
--------
* age: a deque of (serial, id) with lazy deletion. An entry is live while
  its serial matches the id's current serial.
* values: a Fenwick tree of counts over sorted distinct values. The k-th
  smallest comes from a binary-lifting descent, O(log V).
Every op is O(log V) amortized.
"""

from __future__ import annotations

import sys
from collections import deque


class Fenwick:
    def __init__(self, n: int):
        self.n = n
        self.t = [0] * (n + 1)
        self.log = n.bit_length()

    def add(self, i: int, d: int) -> None:  # 0-based index
        i += 1
        while i <= self.n:
            self.t[i] += d
            i += i & -i

    def kth(self, k: int) -> int:  # 1-based rank -> 0-based index
        pos = 0
        for b in range(self.log, -1, -1):
            nxt = pos + (1 << b)
            if nxt <= self.n and self.t[nxt] < k:
                pos = nxt
                k -= self.t[nxt]
        return pos


def process_commands(window_size: int, commands: list[str]) -> list[str]:
    parsed = [c.split() for c in commands]
    values = sorted({int(p[2]) for p in parsed if p[0] in ("PUSH", "UPDATE")})
    index = {v: i for i, v in enumerate(values)}
    fw = Fenwick(max(1, len(values)))
    live: dict[int, tuple[int, int]] = {}  # id -> (serial, value)
    age: deque[tuple[int, int]] = deque()
    serial = 0
    out: list[str] = []

    def drop(mid: int) -> None:
        _, v = live.pop(mid)
        fw.add(index[v], -1)

    for p in parsed:
        cmd = p[0]
        if cmd == "PUSH":
            mid, v = int(p[1]), int(p[2])
            if mid in live:  # re-push of a live id: replace the old sample
                drop(mid)
            serial += 1
            live[mid] = (serial, v)
            age.append((serial, mid))
            fw.add(index[v], 1)
            while len(live) > window_size:
                s, old = age.popleft()
                if old in live and live[old][0] == s:
                    drop(old)
        elif cmd == "QUERY":
            n = len(live)
            if n == 0:
                out.append("EMPTY")
            else:
                rank = max(1, (int(p[1]) * n + 99) // 100)
                out.append(str(values[fw.kth(rank)]))
        elif cmd == "UPDATE":
            mid, v = int(p[1]), int(p[2])
            if mid in live:
                s, old_v = live[mid]
                fw.add(index[old_v], -1)
                fw.add(index[v], 1)
                live[mid] = (s, v)
        elif cmd == "REMOVE":
            mid = int(p[1])
            if mid in live:
                drop(mid)  # its deque entry is now stale and gets skipped later
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    w, n = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_commands(w, lines[2 : 2 + n]))


SAMPLE_IN = """4
7
PUSH 1 900
PUSH 2 1100
PUSH 3 950
PUSH 4 40000
PUSH 5 1000
QUERY 50
QUERY 99
"""
SAMPLE_OUT = """1000
40000
"""

# Own case: REMOVE frees a slot, and a re-pushed id is a fresh measurement.
EXTRA_CASES = [
    (
        "2\n7\nPUSH 1 5\nPUSH 2 9\nREMOVE 1\nPUSH 1 7\nQUERY 0\nPUSH 3 1\nQUERY 100\n",
        "7\n7\n",
    ),
    # Review regression: re-PUSH of a live id replaces its old sample.
    ('3\n4\nPUSH 1 5\nPUSH 1 9\nQUERY 0\nQUERY 100\n', '9\n9\n'),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
