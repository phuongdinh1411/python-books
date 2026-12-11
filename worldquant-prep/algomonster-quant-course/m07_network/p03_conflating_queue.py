"""Conflating Queue.

Source: https://algo.monster/problems/quant_ps_conflating_queue (C++ original)

Problem
-------
Keep only the latest quote per symbol. Input: capacity, policy (DROP_NEW |
EVICT_OLDEST), command count, commands.

    UPDATE sym bid ask   pending -> overwrite in place (conflated += 1, the
                         FIFO position is kept); otherwise append. When full:
                         DROP_NEW discards the update, EVICT_OLDEST drops the
                         front symbol. Either way dropped += 1
    POLL                 "sym bid ask" for the front symbol, or EMPTY
    POLL_ALL             "BATCH n", then n quote lines in FIFO order
    PENDING / CONFLATED / DROPPED    the counters

Invariant: updates = conflated + delivered + dropped + pending.

C++ -> Python
-------------
`dict` keeps insertion order, and assigning to an existing key keeps its
position. So a plain dict *is* a conflating FIFO: `d[sym] = quote`
conflates or appends, and `next(iter(d))` / `d.pop(k)` polls. Every op is O(1).

Approach
--------
As above. `popitem()` is LIFO on a plain dict, so the front comes from
`next(iter(...))`.
"""

from __future__ import annotations

import sys


def process_commands(capacity: int, policy: str, commands: list[str]) -> list[str]:
    pending: dict[str, tuple[str, str]] = {}
    conflated = dropped = 0
    out: list[str] = []
    for line in commands:
        p = line.split()
        cmd = p[0]
        if cmd == "UPDATE":
            sym, quote = p[1], (p[2], p[3])
            if sym in pending:
                pending[sym] = quote  # keeps its FIFO position
                conflated += 1
            elif len(pending) >= capacity:
                dropped += 1
                if policy == "EVICT_OLDEST":
                    del pending[next(iter(pending))]
                    pending[sym] = quote
            else:
                pending[sym] = quote
        elif cmd == "POLL":
            if not pending:
                out.append("EMPTY")
            else:
                sym = next(iter(pending))
                bid, ask = pending.pop(sym)
                out.append(f"{sym} {bid} {ask}")
        elif cmd == "POLL_ALL":
            out.append(f"BATCH {len(pending)}")
            out += [f"{s} {b} {a}" for s, (b, a) in pending.items()]
            pending.clear()
        elif cmd == "PENDING":
            out.append(f"PENDING {len(pending)}")
        elif cmd == "CONFLATED":
            out.append(f"CONFLATED {conflated}")
        elif cmd == "DROPPED":
            out.append(f"DROPPED {dropped}")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cap, policy, n = int(lines[0]), lines[1].strip(), int(lines[2])
    return "".join(x + "\n" for x in process_commands(cap, policy, lines[3 : 3 + n]))


SAMPLE_IN = """100
DROP_NEW
13
UPDATE AAPL 19010 19012
UPDATE MSFT 41250 41252
UPDATE AAPL 19011 19013
PENDING
UPDATE AAPL 19012 19014
POLL
UPDATE MSFT 41251 41253
UPDATE AAPL 19013 19015
POLL
POLL
POLL
PENDING
CONFLATED
"""
SAMPLE_OUT = """PENDING 2
AAPL 19012 19014
MSFT 41251 41253
AAPL 19013 19015
EMPTY
PENDING 0
CONFLATED 3
"""

EXTRA_CASES = [
    (
        "1\nEVICT_OLDEST\n4\nUPDATE A 1 2\nUPDATE B 3 4\nDROPPED\nPOLL_ALL\n",
        "DROPPED 1\nBATCH 1\nB 3 4\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
