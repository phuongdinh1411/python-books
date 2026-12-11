"""Ring Buffer Backpressure.

Source: https://algo.monster/problems/quant_ps_ring_buffer_backpressure (C++ original)

Problem
-------
A FIFO of capacity C with one overflow policy for the whole run. Input: C,
policy, command count, commands.

    PUSH x    append. When full:
                DROP_NEW  discard x silently
                DROP_OLD  evict the oldest value, then append x
                BLOCK     print BLOCKED, store nothing (no retry)
    POP       remove and print the oldest value, or EMPTY
    PEEK      print the oldest value, or EMPTY

C++ -> Python
-------------
In C++ this is a single-producer single-consumer (SPSC) ring with
head/tail atomics. Python analogues: `collections.deque(maxlen=C)` is
DROP_OLD built in; `queue.Queue(maxsize=C)` gives BLOCK (`put` waits) or,
with `put_nowait`, raises `queue.Full`; asyncio.Queue is the same thing for
coroutines. Choosing the policy is the real design question: for market data
you usually want DROP_OLD or conflation, and for orders you never drop.

Approach
--------
A hand-rolled ring (head index + size over a fixed list), so every op is
O(1) with no allocation after setup, the same as the C++ version.
"""

from __future__ import annotations

import sys


def process_commands(capacity: int, policy: str, commands: list[str]) -> list[str]:
    buf = [0] * capacity
    head = size = 0
    out: list[str] = []
    for line in commands:
        p = line.split()
        if p[0] == "PUSH":
            if size == capacity:
                if policy == "DROP_NEW":
                    continue
                if policy == "BLOCK":
                    out.append("BLOCKED")
                    continue
                head = (head + 1) % capacity  # DROP_OLD: evict the oldest
                size -= 1
            buf[(head + size) % capacity] = int(p[1])
            size += 1
        elif size == 0:
            out.append("EMPTY")
        else:
            out.append(str(buf[head]))
            if p[0] == "POP":
                head = (head + 1) % capacity
                size -= 1
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cap, policy, n = int(lines[0]), lines[1].strip(), int(lines[2])
    return "".join(x + "\n" for x in process_commands(cap, policy, lines[3 : 3 + n]))


SAMPLE_IN = """2
DROP_NEW
9
PUSH 5
PUSH 6
PUSH 7
POP
PUSH 8
PEEK
POP
POP
POP
"""
SAMPLE_OUT = """5
6
6
8
EMPTY
"""

EXTRA_CASES = [
    ("2\nDROP_OLD\n5\nPUSH 1\nPUSH 2\nPUSH 3\nPOP\nPOP\n", "2\n3\n"),
    ("1\nBLOCK\n3\nPUSH 1\nPUSH 2\nPOP\n", "BLOCKED\n1\n"),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
