"""Streaming Variance: Welford and Chan's merge.

Source: https://algo.monster/problems/quant_ps_streaming_variance (C++ original)

Problem
-------
    ADD shard x        Welford: n += 1; d = x - mean; mean += d / n; M2 += d * (x - mean)
    STATS shard        "shard n mean M2/n" (6 decimals), or "shard EMPTY"
    MERGE dst src      Chan: n = na + nb; d = mb - ma; mean = ma + d*nb/n;
                       M2 = M2a + M2b + d*d*na*nb/n; then empty src

C++ -> Python
-------------
Python floats are IEEE doubles, so `sum(x*x)/n - mean**2` breaks the same
way (prices ~1e7 ticks -> squares ~1e14). `statistics.pvariance` is exact
(it uses Fractions internally) but O(n) memory and slow; `np.var` is two-pass
and stable but not streaming. Welford plus Chan is what you put in a
long-running service or a parallel reduction (it's also how Spark/Dask
compute variance).

Approach
--------
Three numbers per shard. Each op is O(1).
"""

from __future__ import annotations

import sys


def process_commands(commands: list[str]) -> list[str]:
    shards: dict[str, list] = {}  # name -> [n, mean, M2]
    out: list[str] = []
    for line in commands:
        p = line.split()
        if p[0] == "ADD":
            s = shards.setdefault(p[1], [0, 0.0, 0.0])
            x = float(int(p[2]))
            s[0] += 1
            delta = x - s[1]
            s[1] += delta / s[0]
            s[2] += delta * (x - s[1])
        elif p[0] == "STATS":
            s = shards.get(p[1])
            if not s or s[0] == 0:
                out.append(f"{p[1]} EMPTY")
            else:
                out.append(f"{p[1]} {s[0]} {s[1]:.6f} {s[2] / s[0]:.6f}")
        else:  # MERGE dst src
            if p[1] == p[2]:
                continue  # self-merge is a no-op, not a wipe
            a = shards.setdefault(p[1], [0, 0.0, 0.0])
            b = shards.get(p[2], [0, 0.0, 0.0])
            if b[0]:
                if a[0] == 0:
                    a[:] = b
                else:
                    n = a[0] + b[0]
                    delta = b[1] - a[1]
                    mean = a[1] + delta * b[0] / n
                    m2 = a[2] + b[2] + delta * delta * a[0] * b[0] / n
                    a[:] = [n, mean, m2]
            shards[p[2]] = [0, 0.0, 0.0]
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """9
ADD aapl 19010
STATS aapl
ADD aapl 19012
STATS aapl
ADD aapl 19011
STATS aapl
ADD aapl 19015
ADD aapl 19009
STATS aapl
"""
SAMPLE_OUT = """aapl 1 19010.000000 0.000000
aapl 2 19011.000000 1.000000
aapl 3 19011.000000 0.666667
aapl 5 19011.400000 4.240000
"""

# Own case: two shards merged equal the "all" shard; src is emptied.
EXTRA_CASES = [
    (
        "11\nADD a 10000001\nADD all 10000001\nADD a 10000003\nADD all 10000003\n"
        "ADD b 10000008\nADD all 10000008\nMERGE a b\nSTATS a\nSTATS all\nSTATS b\nSTATS zz\n",
        "a 3 10000004.000000 8.666667\nall 3 10000004.000000 8.666667\nb EMPTY\nzz EMPTY\n",
    ),
    # Review regression: MERGE A A is a no-op.
    ('4\nADD A 1\nADD A 3\nMERGE A A\nSTATS A\n', 'A 2 2.000000 1.000000\n'),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
