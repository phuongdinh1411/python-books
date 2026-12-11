"""Chained Hash Map.

Source: https://algo.monster/problems/quant_ps_chained_hash_map (C++ original)

Problem
-------
Build a separate-chaining hash map over int keys without dict/set.
Input: bucket_count B, command count, commands.

    PUT k v     replace in place, or append to the back of bucket k mod n
    GET k       value or NOT_FOUND
    REMOVE k    delete if present (the chain keeps its order)
    SIZE        distinct keys, O(1)
    BUCKETS     current bucket count
    CHAIN b     bucket b's keys front to back, or EMPTY

Growth: right after a PUT adds a NEW key, if size > n, double the buckets and
reinsert by walking the old buckets 0..n-1, each chain front to back, appending
to the new chains. The table never shrinks.

C++ -> Python
-------------
`k mod n` for a negative k: C++ `%` truncates, Python `%` floors, so Python's
`k % n` already gives 0..n-1. CPython's own `dict` is open addressing, not
chaining. It keeps a compact, insertion-ordered entries array plus a sparse
index table, so you'd rarely write this in production Python. Interviewers
still ask for it to see that you understand load factor and amortized
rehashing.

Approach
--------
`buckets: list[list[[key, value]]]`. Ops are expected O(1), and a rehash is
O(n) but amortized O(1) because the table doubles.
"""

from __future__ import annotations

import sys


def process_commands(bucket_count: int, commands: list[str]) -> list[str]:
    buckets: list[list[list[int]]] = [[] for _ in range(bucket_count)]
    size = 0
    out: list[str] = []

    def find(chain: list[list[int]], key: int) -> int:
        for i, entry in enumerate(chain):
            if entry[0] == key:
                return i
        return -1

    for line in commands:
        p = line.split()
        cmd = p[0]
        if cmd == "PUT":
            k, v = int(p[1]), int(p[2])
            chain = buckets[k % len(buckets)]
            i = find(chain, k)
            if i >= 0:
                chain[i][1] = v
                continue
            chain.append([k, v])
            size += 1
            if size > len(buckets):  # max load factor 1
                n2 = 2 * len(buckets)
                new: list[list[list[int]]] = [[] for _ in range(n2)]
                for old_chain in buckets:
                    for entry in old_chain:
                        new[entry[0] % n2].append(entry)
                buckets = new
        elif cmd == "GET":
            k = int(p[1])
            chain = buckets[k % len(buckets)]
            i = find(chain, k)
            out.append(str(chain[i][1]) if i >= 0 else "NOT_FOUND")
        elif cmd == "REMOVE":
            k = int(p[1])
            chain = buckets[k % len(buckets)]
            i = find(chain, k)
            if i >= 0:
                del chain[i]
                size -= 1
        elif cmd == "SIZE":
            out.append(str(size))
        elif cmd == "BUCKETS":
            out.append(str(len(buckets)))
        elif cmd == "CHAIN":
            chain = buckets[int(p[1])]
            out.append(" ".join(str(e[0]) for e in chain) if chain else "EMPTY")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    b, n = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_commands(b, lines[2 : 2 + n]))


SAMPLE_IN = """2
8
PUT 8 80
PUT 0 5
GET 0
PUT 3 30
BUCKETS
CHAIN 0
CHAIN 1
CHAIN 3
"""
SAMPLE_OUT = """5
4
8 0
EMPTY
3
"""

EXTRA_CASES = [
    ("5\n5\nPUT -1 7\nPUT 4 8\nCHAIN 4\nREMOVE -1\nSIZE\n", "-1 4\n1\n"),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
