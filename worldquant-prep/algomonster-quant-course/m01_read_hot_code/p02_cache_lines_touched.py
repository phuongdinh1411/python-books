"""Cache Lines Touched: AoS vs SoA.

Source: https://algo.monster/problems/quant_ps_cache_lines_touched (C++ original)

Problem
-------
A record has packed fields (given in declaration order, with byte sizes).
`n` records are stored two ways:

* AoS: one array of whole records. Field f of record r is at
  `m + r*R + offset(f)`, where R = the record size.
* SoA: one array per field. Field f of record r is at `m + r*size(f)` inside
  f's own array. Arrays never share a line.

`m` is the base offset (0 by default; changed by `OFFSET m`). For each loop
command, count the distinct 64-byte lines read under each layout and print
`aos soa winner` (winner = AOS, SOA or TIE):

    SCAN f1,f2          every record
    STRIDE f1,f2 k      records 0, k, 2k, ... < n
    GATHER f1,f2 i...   the listed records (repeats add nothing)
    OFFSET m            set the base offset for later loops

Input: field count, `name size` lines, n, command count, commands.

C++ -> Python
-------------
This is the reasoning behind `std::vector<MarketUpdate>` vs. one vector per
field. In Python the same question shows up as a list of objects (AoS, with
pointer chasing on top) vs. NumPy columns or a structured dtype.

Approach
--------
Turn each loop into byte intervals. For SCAN/STRIDE the intervals come in
increasing address order, so the distinct line count is
    sum(lines per interval) - [first line == last line counted so far]
which needs no set, just one pass and O(1) memory. GATHER dedupes and sorts
its indices first, so it can use the same pass. AoS merges each record's read fields
into touching runs first. Cost: O(records read * fields) per loop.
"""

from __future__ import annotations

import sys


def _count_monotonic(intervals) -> int:
    """Distinct lines touched by intervals given in increasing address order."""
    total, last = 0, -1
    for lo, hi in intervals:
        first, end = lo // 64, hi // 64
        if first <= last:
            first = last + 1
        if end >= first:
            total += end - first + 1
            last = end
    return total


def count_cache_lines(fields: list[tuple[str, int]], n: int, commands: list[str]) -> list[str]:
    size = dict(fields)
    offset, off = {}, 0
    for name, s in fields:
        offset[name] = off
        off += s
    rec = off
    base = 0
    out: list[str] = []

    for cmd in commands:
        parts = cmd.split()
        if parts[0] == "OFFSET":
            base = int(parts[1])
            continue
        names = sorted(parts[1].split(","), key=offset.__getitem__)
        if parts[0] == "SCAN":
            records = range(n)
        elif parts[0] == "STRIDE":
            records = range(0, n, int(parts[2]))
        else:  # GATHER: a repeat adds no lines, and order doesn't matter
            records = sorted(set(map(int, parts[2:])))

        # AoS: merge adjacent read fields of one record into byte runs
        runs: list[list[int]] = []
        for f in names:
            lo, hi = offset[f], offset[f] + size[f] - 1
            if runs and runs[-1][1] + 1 == lo:
                runs[-1][1] = hi
            else:
                runs.append([lo, hi])
        aos_iv = ((base + r * rec + lo, base + r * rec + hi) for r in records for lo, hi in runs)
        aos = _count_monotonic(aos_iv)

        soa = 0
        for f in names:
            s = size[f]
            soa += _count_monotonic((base + r * s, base + r * s + s - 1) for r in records)
        winner = "AOS" if aos < soa else "SOA" if soa < aos else "TIE"
        out.append(f"{aos} {soa} {winner}")
    return out


def solve(text: str) -> str:
    tok = text.split("\n")
    k = int(tok[0])
    fields = [(tok[1 + i].split()[0], int(tok[1 + i].split()[1])) for i in range(k)]
    n = int(tok[1 + k])
    c = int(tok[2 + k])
    cmds = tok[3 + k : 3 + k + c]
    return "".join(line + "\n" for line in count_cache_lines(fields, n, cmds))


SAMPLE_IN = """5
sequence 8
symbol 8
price 8
qty 4
pad 4
8
4
SCAN price
SCAN qty,price
SCAN sequence,symbol,price,qty
SCAN sequence,symbol,price,qty,pad
"""
SAMPLE_OUT = """4 1 SOA
4 2 SOA
4 4 TIE
4 5 AOS
"""

# Own case: 24-byte records straddle lines; offset 60 makes an 8-byte field
# cross a boundary; GATHER duplicates count once.
EXTRA_CASES = [
    (
        "2\na 8\nb 16\n8\n5\nSCAN a\nSTRIDE b 4\nGATHER a 3 3 0\nOFFSET 60\nSCAN a\n",
        "3 1 SOA\n2 2 TIE\n2 1 SOA\n4 2 SOA\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
