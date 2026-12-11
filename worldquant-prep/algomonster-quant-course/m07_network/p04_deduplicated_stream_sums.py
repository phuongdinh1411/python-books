"""Deduplicated Stream Sums.

Source: https://algo.monster/problems/quant_ps_deduplicated_stream_sums (C++ original)

Problem
-------
Keep per-key running sums of event deltas, deduplicating by event id over a
window of the W most recent distinct *applied* ids. Input: W, command
count, commands.

    EVENT id key delta   if id is in the window: DUPLICATE (and the window is
                         unchanged: a duplicate doesn't refresh its id). Else add
                         delta, print "APPLIED sum", push the id as newest, and
                         evict the oldest once the window exceeds W
    QUERY key            the sum (0 if unseen)

C++ -> Python
-------------
This is idempotent consumption of A/B feeds or at-least-once delivery. In
Python: a `deque` of ids plus a `set` for membership (or an OrderedDict
used as a FIFO set). Python ints are arbitrary precision, so "needs int64"
can't overflow, but production code should still match the wire's width.

Approach
--------
A deque for order and a set for O(1) membership. Every op is O(1).
"""

from __future__ import annotations

import sys
from collections import defaultdict, deque


def process_commands(window_size: int, commands: list[str]) -> list[str]:
    sums: defaultdict[str, int] = defaultdict(int)
    order: deque[str] = deque()
    seen: set[str] = set()
    out: list[str] = []
    for line in commands:
        p = line.split()
        if p[0] == "EVENT":
            eid, key, delta = p[1], p[2], int(p[3])
            if eid in seen:
                out.append("DUPLICATE")
                continue
            sums[key] += delta
            out.append(f"APPLIED {sums[key]}")
            order.append(eid)
            seen.add(eid)
            if len(order) > window_size:
                seen.discard(order.popleft())
        else:
            out.append(str(sums.get(p[1], 0)))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    w, n = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_commands(w, lines[2 : 2 + n]))


SAMPLE_IN = """3
6
EVENT 1 x 9
EVENT 2 y -4
QUERY x
EVENT 3 x -10
QUERY x
QUERY y
"""
SAMPLE_OUT = """APPLIED 9
APPLIED -4
9
APPLIED -1
-1
-4
"""

# Own case: W=2; id 1 is a duplicate while in the window, new again once evicted.
EXTRA_CASES = [
    (
        "2\n5\nEVENT 1 a 5\nEVENT 1 a 5\nEVENT 2 a 1\nEVENT 3 a 1\nEVENT 1 b 7\n",
        "APPLIED 5\nDUPLICATE\nAPPLIED 6\nAPPLIED 7\nAPPLIED 7\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
