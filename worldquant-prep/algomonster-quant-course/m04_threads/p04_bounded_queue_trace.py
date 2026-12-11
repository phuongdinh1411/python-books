"""Bounded Queue Block/Wake Trace.

Source: https://algo.monster/problems/quant_ps_bounded_queue_trace (C++ original)

Problem
-------
Simulate a bounded queue guarded by a mutex and two condition variables
(`not_full`, `not_empty`), deterministically (waiters wake FIFO). Input: C,
mode (notify_one | notify_all), command count, commands.

    T PUT v / T TAKE    one attempt of the predicate loop:
                        success -> "PUT T v" / "TAKE T v", then notify the
                        other cv; failure -> "BLOCK T", join the back of the cv
    STATE               "STATE queue=[..] not_full=[T:v,..] not_empty=[T,..]"
    SPURIOUS T          T leaves its wait queue ("WAKE T"), re-checks, fails,
                        and rejoins the BACK ("BLOCK T")
    errors              "ERROR T BLOCKED" (a command from a blocked thread),
                        "ERROR T NOT_BLOCKED" (SPURIOUS on a running thread)

A notify wakes the oldest waiter (or all of them, printing every WAKE first).
Woken threads re-check one at a time, in wake order, before the next command.
Their successes notify too.

C++ -> Python
-------------
This is `threading.Condition` exactly: `with cond: while not pred(): cond.wait()`.
`queue.Queue` is built from one Lock and the conditions `not_full`,
`not_empty` and `all_tasks_done`, with `notify()` = notify_one. The
`while` loop (not `if`) is required for the same reasons: notify_all and
spurious wakeups. CPython's Condition wakes waiters FIFO, like this model.

Approach
--------
A deque of threads that still need to re-check. A notify appends the woken
threads to it, and we drain it after every command.
"""

from __future__ import annotations

import sys
from collections import deque


def process_commands(capacity: int, mode: str, commands: list[str]) -> list[str]:
    queue: deque[int] = deque()
    waiters = {"not_full": [], "not_empty": []}  # lists of thread names
    pending: dict[str, tuple[str, int | None]] = {}  # blocked thread -> (op, value)
    where: dict[str, str] = {}  # blocked thread -> cv name
    out: list[str] = []
    recheck: deque[str] = deque()

    def notify(cv: str) -> None:
        w = waiters[cv]
        if not w:
            return
        woken = w[:] if mode == "notify_all" else w[:1]
        del w[: len(woken)]
        for t in woken:
            out.append(f"WAKE {t}")
            del where[t]
            recheck.append(t)

    def attempt(t: str, op: str, v: int | None) -> None:
        if op == "PUT":
            if len(queue) < capacity:
                queue.append(v)
                out.append(f"PUT {t} {v}")
                notify("not_empty")
                return
            cv = "not_full"
        else:
            if queue:
                out.append(f"TAKE {t} {queue.popleft()}")
                notify("not_full")
                return
            cv = "not_empty"
        out.append(f"BLOCK {t}")
        waiters[cv].append(t)
        where[t] = cv
        pending[t] = (op, v)

    def drain() -> None:
        while recheck:
            t = recheck.popleft()
            op, v = pending.pop(t)
            attempt(t, op, v)

    for line in commands:
        p = line.split()
        if p[0] == "STATE":
            q = ",".join(map(str, queue))
            nf = ",".join(f"{t}:{pending[t][1]}" for t in waiters["not_full"])
            ne = ",".join(waiters["not_empty"])
            out.append(f"STATE queue=[{q}] not_full=[{nf}] not_empty=[{ne}]")
        elif p[0] == "SPURIOUS":
            t = p[1]
            if t not in where:
                out.append(f"ERROR {t} NOT_BLOCKED")
                continue
            waiters[where.pop(t)].remove(t)
            out.append(f"WAKE {t}")
            recheck.append(t)
            drain()
        else:
            t, op = p[0], p[1]
            if t in where:
                out.append(f"ERROR {t} BLOCKED")
                continue
            attempt(t, op, int(p[2]) if op == "PUT" else None)
            drain()
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    cap, mode, n = int(lines[0]), lines[1].strip(), int(lines[2])
    return "".join(x + "\n" for x in process_commands(cap, mode, lines[3 : 3 + n]))


SAMPLE_IN = """2
notify_one
10
P1 PUT 10
P1 PUT 11
P2 PUT 12
P2 PUT 13
C1 TAKE
STATE
C1 TAKE
C1 TAKE
C2 TAKE
P1 PUT 14
"""
SAMPLE_OUT = """PUT P1 10
PUT P1 11
BLOCK P2
ERROR P2 BLOCKED
TAKE C1 10
WAKE P2
PUT P2 12
STATE queue=[11,12] not_full=[] not_empty=[]
TAKE C1 11
TAKE C1 12
BLOCK C2
PUT P1 14
WAKE C2
TAKE C2 14
"""

# Own case (notify_all): two consumers wake for one value; the loser re-blocks.
EXTRA_CASES = [
    (
        "1\nnotify_all\n4\nA TAKE\nB TAKE\nP PUT 5\nSTATE\n",
        "BLOCK A\nBLOCK B\nPUT P 5\nWAKE A\nWAKE B\nTAKE A 5\nBLOCK B\n"
        "STATE queue=[] not_full=[] not_empty=[B]\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
