"""Timer Scheduler.

Source: https://algo.monster/problems/quant_ps_timer_scheduler (C++ original)

Problem
-------
    ADD id delay name   due at now + delay (delay 0 fires during the ADD itself)
    TICK dt             now += dt, then fire every due timer, ordered by
                        (time, id): "FIRE id name"
    CANCEL id           never fire it (unknown, fired or cancelled ids are ignored)

C++ -> Python
-------------
`heapq` of (due, id) with lazy cancellation is the textbook answer, the
same structure as asyncio's event loop (`loop.call_at` puts TimerHandles in a
heap, and `handle.cancel()` just marks them, with periodic compaction).
`sched.scheduler` in the stdlib is also a heap. For millions of timers with
coarse resolution, a hashed timing wheel gives O(1) add and cancel (Kafka and
Netty use one).

Approach
--------
A min-heap of (due, id) and a dict of live timers. Fire pops while
heap[0].due <= now, skipping cancelled entries. O(log n) per op.
"""

from __future__ import annotations

import heapq
import sys


def process_commands(commands: list[str]) -> list[str]:
    now = 0
    heap: list[tuple[int, int]] = []
    live: dict[int, str] = {}
    due: dict[int, int] = {}  # tid -> deadline, so a stale heap entry can't fire a re-added id
    out: list[str] = []
    for line in commands:
        p = line.split()
        if p[0] == "ADD":
            tid, delay, name = int(p[1]), int(p[2]), p[3]
            if delay == 0:
                out.append(f"FIRE {tid} {name}")
                continue
            live[tid] = name
            due[tid] = now + delay
            heapq.heappush(heap, (now + delay, tid))
        elif p[0] == "TICK":
            now += int(p[1])
            while heap and heap[0][0] <= now:
                t, tid = heapq.heappop(heap)
                if due.get(tid) != t:
                    continue
                del due[tid]
                name = live.pop(tid, None)
                if name is not None:
                    out.append(f"FIRE {tid} {name}")
        elif p[0] == "CANCEL":
            live.pop(int(p[1]), None)
            due.pop(int(p[1]), None)
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """5
ADD 8 7 late
ADD 3 2 early
ADD 1 7 same
TICK 10
TICK 0
"""
SAMPLE_OUT = """FIRE 3 early
FIRE 1 same
FIRE 8 late
"""

EXTRA_CASES = [
    ("5\nADD -1 5 a\nADD 2 0 now\nCANCEL -1\nCANCEL 99\nTICK 5\n", "FIRE 2 now\n"),
    # Review regression: a re-added id fires at its new deadline, not the stale one.
    ('4\nADD 1 10 x\nADD 1 20 y\nTICK 10\nTICK 10\n', 'FIRE 1 y\n'),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
