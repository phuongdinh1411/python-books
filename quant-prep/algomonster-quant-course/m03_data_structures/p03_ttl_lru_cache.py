"""TTL-Aware LRU Cache.

Source: https://algo.monster/problems/quant_ps_ttl_lru_cache (C++ original)

Problem
-------
Input: capacity, command count, commands. Only GET prints.

    PUT key value ttl   store, refresh recency, expires_at = now + ttl
    GET key             value (and refresh recency) or MISS
    ADVANCE delta       now += delta (the clock starts at 0)

An entry is expired once now >= expires_at. An expired entry is never
returned, and a miss on it doesn't change recency. When a new key would
overflow the capacity, purge the expired entries FIRST, then evict the LRU
only if the cache is still full. That way a live key is never evicted while a
dead one still holds a slot. Replacing an existing (live) key never evicts.

C++ -> Python
-------------
C++ pairs `std::list` (recency) with `unordered_map<key, list::iterator>`.
In Python, `OrderedDict` is exactly that pairing: a hash map plus a doubly
linked list, implemented in C, with `move_to_end` and `popitem(last=False)`.

Approach
--------
OrderedDict for recency, plus a min-heap of (expires_at, key) for the purge.
Heap entries go stale when a key is updated, so the purge checks that the
entry still matches. The purge costs O(k log n) for k expired entries, and
every op is amortized O(log n).
"""

from __future__ import annotations

import heapq
import sys
from collections import OrderedDict


def process_commands(capacity: int, commands: list[str]) -> list[str]:
    data: OrderedDict[str, tuple[int, int]] = OrderedDict()  # key -> (value, expires_at)
    expiry: list[tuple[int, str]] = []
    now = 0
    out: list[str] = []

    def purge() -> None:
        while expiry and expiry[0][0] <= now:
            exp, key = heapq.heappop(expiry)
            entry = data.get(key)
            if entry is not None and entry[1] == exp:
                del data[key]

    for line in commands:
        p = line.split()
        if p[0] == "PUT":
            key, value, exp = p[1], int(p[2]), now + int(p[3])
            entry = data.get(key)
            if entry is not None and now >= entry[1]:
                del data[key]  # expired counts as absent
                entry = None
            if entry is None and len(data) >= capacity:
                purge()
                if len(data) >= capacity:
                    data.popitem(last=False)
            data[key] = (value, exp)
            data.move_to_end(key)
            heapq.heappush(expiry, (exp, key))
        elif p[0] == "GET":
            entry = data.get(p[1])
            if entry is None or now >= entry[1]:
                out.append("MISS")
            else:
                data.move_to_end(p[1])
                out.append(str(entry[0]))
        elif p[0] == "ADVANCE":
            now += int(p[1])
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cap, n = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_commands(cap, lines[2 : 2 + n]))


SAMPLE_IN = """2
7
PUT a 10 5
PUT b 20 10
GET a
PUT c 30 10
GET b
GET a
GET c
"""
SAMPLE_OUT = """10
MISS
10
30
"""

# Own case: `b` (not the LRU) expires, so inserting `c` purges `b`, not `a`.
EXTRA_CASES = [
    (
        "2\n7\nPUT a 1 100\nPUT b 2 3\nGET a\nADVANCE 3\nPUT c 3 10\nGET a\nGET b\n",
        "1\n1\nMISS\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
