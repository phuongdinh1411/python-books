"""Lock-Order Deadlock Detector.

Source: https://algo.monster/problems/quant_ps_deadlock_detector (C++ original)

Problem
-------
Build a lock-order graph from a finished trace and find *potential* deadlocks.

    T ACQUIRE m     add the edge h -> m for EVERY mutex h that T holds now
                    (the trace never re-acquires a held mutex; if it did,
                    the code adds no self-edge, so CHECK and ORDER agree)
    T RELEASE m     drop m from T's held set (edges are never removed)
    CHECK           the shortest cycle, ties broken by the lexicographically
                    smallest list, written from its smallest name:
                    "CYCLE a -> b -> a", or NO_CYCLE
    EDGES           "h -> m by t1,t2" sorted by (h, m), or NO_EDGES
    EXPLAIN         the CHECK line, then the EDGES line of each cycle edge
    ORDER           Kahn's topological order, always picking the smallest
                    ready name: "ORDER m1 m2 ..." or NO_ORDER

Names compare as plain strings (ASCII). At most 50 mutexes and 100 queries.

C++ -> Python
-------------
The same tool exists for Python. Lock-order checking is what TSan's deadlock
detector, Linux lockdep and Java's thread-dump analysis do. In Python you
can wrap `threading.Lock` to record (held -> acquiring) edges in tests. The
usual fix is the same in both languages: one global lock order, or acquiring
locks in sorted-id order.

Approach
--------
For the canonical shortest cycle: consider each start s in sorted order and
only allow nodes > s, so s is the cycle's minimum. BFS backwards from s gives
dist[v] = the shortest path from v to s. The cycle length through s is
1 + min dist over s's successors. Among the starts with the minimal length,
the smallest s wins (its list is lexicographically first), and the path is
built greedily: from u with r edges left, take the smallest successor w with
w == s (r == 1) or dist[w] == r - 1. Cost: O(V * (V + E)) per CHECK.
"""

from __future__ import annotations

import heapq
import sys
from collections import deque


def _shortest_cycle(nodes: list[str], adj: dict[str, set[str]]) -> list[str] | None:
    radj: dict[str, set[str]] = {v: set() for v in nodes}
    for u in adj:
        for v in adj[u]:
            radj[v].add(u)
    best: tuple[int, str, dict[str, int]] | None = None
    for s in nodes:
        dist = {s: 0}
        dq = deque([s])
        while dq:
            v = dq.popleft()
            for u in radj[v]:
                if u > s and u not in dist:
                    dist[u] = dist[v] + 1
                    dq.append(u)
        cands = [dist[w] + 1 for w in adj.get(s, ()) if w > s and w in dist]
        if cands and (best is None or min(cands) < best[0]):
            best = (min(cands), s, dist)
    if best is None:
        return None
    length, s, dist = best
    path, u = [s], s
    for r in range(length, 1, -1):
        u = min(w for w in adj[u] if w > s and dist.get(w) == r - 1)
        path.append(u)
    return path


def process_commands(commands: list[str]) -> list[str]:
    held: dict[str, set[str]] = {}
    edges: dict[tuple[str, str], set[str]] = {}
    adj: dict[str, set[str]] = {}
    mutexes: set[str] = set()
    out: list[str] = []

    def edge_line(h: str, m: str) -> str:
        return f"{h} -> {m} by {','.join(sorted(edges[(h, m)]))}"

    def check_line() -> tuple[str, list[str] | None]:
        cyc = _shortest_cycle(sorted(mutexes), adj)
        if cyc is None:
            return "NO_CYCLE", None
        return "CYCLE " + " -> ".join(cyc + [cyc[0]]), cyc

    for line in commands:
        p = line.split()
        if len(p) == 3:
            t, op, m = p
            hs = held.setdefault(t, set())
            if op == "ACQUIRE":
                mutexes.add(m)
                for h in hs - {m}:
                    edges.setdefault((h, m), set()).add(t)
                    adj.setdefault(h, set()).add(m)
                hs.add(m)
            else:
                hs.discard(m)
        elif p[0] == "CHECK":
            out.append(check_line()[0])
        elif p[0] == "EDGES":
            out += [edge_line(h, m) for h, m in sorted(edges)] or ["NO_EDGES"]
        elif p[0] == "EXPLAIN":
            text, cyc = check_line()
            out.append(text)
            if cyc:
                out += [edge_line(cyc[i], cyc[(i + 1) % len(cyc)]) for i in range(len(cyc))]
        elif p[0] == "ORDER":
            indeg = {m: 0 for m in mutexes}
            for _, m in edges:
                indeg[m] += 1
            ready = [m for m, d in indeg.items() if d == 0]
            heapq.heapify(ready)
            order = []
            while ready:
                u = heapq.heappop(ready)
                order.append(u)
                for v in adj.get(u, ()):
                    indeg[v] -= 1
                    if indeg[v] == 0:
                        heapq.heappush(ready, v)
            out.append("ORDER " + " ".join(order) if len(order) == len(mutexes) else "NO_ORDER")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """13
CHECK
feed ACQUIRE AAPL
feed ACQUIRE MSFT
feed RELEASE MSFT
feed RELEASE AAPL
pnl ACQUIRE AAPL
pnl RELEASE AAPL
CHECK
risk ACQUIRE MSFT
risk ACQUIRE AAPL
risk RELEASE AAPL
risk RELEASE MSFT
CHECK
"""
SAMPLE_OUT = """NO_CYCLE
NO_CYCLE
CYCLE AAPL -> MSFT -> AAPL
"""

# Own case: a 3-cycle a -> b -> c -> a recorded by two threads, with d hanging
# off it. EXPLAIN names who built each edge, and ORDER is impossible.
EXTRA_CASES = [
    (
        "16\nt ACQUIRE a\nt ACQUIRE b\nt RELEASE a\nt RELEASE b\n"
        "t ACQUIRE b\nt ACQUIRE c\nt RELEASE b\nt RELEASE c\n"
        "u ACQUIRE c\nu ACQUIRE a\nu ACQUIRE d\nu RELEASE a\nu RELEASE c\n"
        "v ACQUIRE c\nEXPLAIN\nORDER\n",
        "CYCLE a -> b -> c -> a\na -> b by t\nb -> c by t\nc -> a by u\nNO_ORDER\n",
    ),
    # Review regression: re-acquiring a held mutex adds no self-edge; CHECK and ORDER agree.
    ('5\nT1 ACQUIRE A\nT1 ACQUIRE A\nCHECK\nORDER\nEDGES\n', 'NO_CYCLE\nORDER A\nNO_EDGES\n'),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
