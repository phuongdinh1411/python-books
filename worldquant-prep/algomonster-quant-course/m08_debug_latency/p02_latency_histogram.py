"""Log-Bucketed Latency Histogram (HDR-style).

Source: https://algo.monster/problems/quant_ps_latency_histogram (C++ original)

Problem
-------
Precision m (sub_bits). Bucketing: k = v.bit_length() - 1,
shift = max(0, k - m), index = (shift << m) + (v >> shift). Inverse: for
i >= 2^m, shift = (i >> m) - 1, lo = (i - (shift << m)) << shift,
hi = lo + 2^shift - 1. Input: m, command count, commands.

    RECORD h v           count it
    QUERY h p            nearest-rank percentile -> the bucket's hi, or EMPTY
    COUNT h / MAX h      the sample count / the exact max (EMPTY if none)
    BUCKET v             "index lo hi"
    MERGE dst src        bucket-wise add, max of maxes
    RESET h              empty it
    RECORD_CO h v iv     record v, v-iv, v-2iv, ... while > 0
                         (coordinated-omission correction; note the real
                         HdrHistogram `recordValueWithExpectedInterval`
                         stops at >= iv, so it would skip the final 1 below)

C++ -> Python
-------------
`int.bit_length()` is `std::bit_width`. The Python ecosystem has
`hdrhistogram` (a C extension); `prometheus_client` histograms use fixed
buckets for the same reason: they merge across threads and processes and
use bounded memory. Exact percentiles don't merge, which is why you never
average p99s.

Approach
--------
A dict of bucket -> count per histogram (sparse). QUERY sorts the used
buckets, O(B log B), and there are at most 1000 queries. RECORD_CO adds
samples in a loop, bounded by 10^6 in total.
"""

from __future__ import annotations

import sys
from collections import defaultdict


def process_commands(sub_bits: int, commands: list[str]) -> list[str]:
    m = sub_bits

    def bucket(v: int) -> int:
        k = v.bit_length() - 1
        shift = max(0, k - m)
        return (shift << m) + (v >> shift)

    def bounds(i: int) -> tuple[int, int]:
        if i < (1 << m):
            return i, i
        shift = (i >> m) - 1
        lo = (i - (shift << m)) << shift
        return lo, lo + (1 << shift) - 1

    hists: defaultdict[str, defaultdict[int, int]] = defaultdict(lambda: defaultdict(int))
    count: defaultdict[str, int] = defaultdict(int)
    mx: dict[str, int] = {}
    out: list[str] = []

    def record(h: str, v: int) -> None:
        hists[h][bucket(v)] += 1
        count[h] += 1
        if h not in mx or v > mx[h]:
            mx[h] = v

    for line in commands:
        p = line.split()
        cmd = p[0]
        if cmd == "RECORD":
            record(p[1], int(p[2]))
        elif cmd == "RECORD_CO":
            h, v, iv = p[1], int(p[2]), int(p[3])
            while v > 0:
                record(h, v)
                v -= iv
        elif cmd == "QUERY":
            h, pct = p[1], int(p[2])
            n = count[h]
            if n == 0:
                out.append("EMPTY")
                continue
            rank = max(1, (pct * n + 99) // 100)
            run = 0
            for i in sorted(hists[h]):
                run += hists[h][i]
                if run >= rank:
                    out.append(str(bounds(i)[1]))
                    break
        elif cmd == "COUNT":
            out.append(str(count[p[1]]))
        elif cmd == "MAX":
            out.append(str(mx[p[1]]) if p[1] in mx else "EMPTY")
        elif cmd == "BUCKET":
            i = bucket(int(p[1]))
            lo, hi = bounds(i)
            out.append(f"{i} {lo} {hi}")
        elif cmd == "MERGE":
            dst, src = p[1], p[2]
            for i, c in hists[src].items():
                hists[dst][i] += c
            count[dst] += count[src]
            if src in mx and (dst not in mx or mx[src] > mx[dst]):
                mx[dst] = mx[src]
        elif cmd == "RESET":
            hists[p[1]].clear()
            count[p[1]] = 0
            mx.pop(p[1], None)
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    m, n = int(lines[0]), int(lines[1])
    return "".join(x + "\n" for x in process_commands(m, lines[2 : 2 + n]))


SAMPLE_IN = """2
20
BUCKET 5
BUCKET 8
BUCKET 9
BUCKET 21
BUCKET 100
RECORD A 5
RECORD A 9
RECORD A 21
RECORD A 22
RECORD A 100
COUNT A
QUERY A 0
QUERY A 50
QUERY A 80
QUERY A 81
QUERY A 100
MAX A
QUERY B 50
COUNT B
MAX B
"""
SAMPLE_OUT = """5 5 5
8 8 9
8 8 9
13 20 23
22 96 111
5
5
23
23
111
111
100
EMPTY
0
EMPTY
"""

# Own case: coordinated omission. One 10-unit stall at interval 3 adds 7, 4, 1.
EXTRA_CASES = [
    ("3\n4\nRECORD_CO A 10 3\nCOUNT A\nQUERY A 25\nMAX A\n", "4\n1\n10\n"),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
