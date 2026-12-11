"""Lock Contention Report.

Source: https://algo.monster/problems/quant_ps_lock_contention_report (C++ original)

Problem
-------
Replay `t thread REQUEST|ACQUIRE|RELEASE lock` events (wait = ACQUIRE -
REQUEST, hold = RELEASE - ACQUIRE) and answer:

    t REPORT       one line per lock, sorted by (-total_wait, name):
                   "LOCK name acquisitions contended total_wait max_wait total_hold max_hold"
    t TOP lock     "TOP lock holder hold waiter wait" (the largest per-thread
                   totals; ties go to the smaller name; "- 0" if none is positive)
    t PCT lock p   the nearest-rank percentile of finished waits (zeros included)

Part 3 validates events and prints `INVALID line n reason` for:
    ACQUIRE with no pending request for this lock -> NO_REQUEST
    ACQUIRE while another thread holds the lock   -> ALREADY_HELD
    RELEASE by a non-holder                       -> NOT_HOLDER
A rejected event changes nothing, and a lock named only by rejected events
doesn't appear.

C++ -> Python
-------------
Python has no built-in lock profiler. Wrap `threading.Lock` to time
`acquire()` with `time.perf_counter_ns()` and you get this exact event
stream. `py-spy dump` shows who's blocked in `acquire`. Hold time is the
number to cut: shrink the critical section, shard the lock, or move to a
lock-free handoff (queue).

Approach
--------
Per lock: counters, a sorted wait list (bisect.insort) for PCT, and per-thread
totals. Each event is O(log n) plus the insort shift.
"""

from __future__ import annotations

import bisect
import sys
from collections import defaultdict


class LockStats:
    def __init__(self) -> None:
        self.acq = self.contended = 0
        self.total_wait = self.max_wait = 0
        self.total_hold = self.max_hold = 0
        self.waits: list[int] = []
        self.thread_wait: defaultdict[str, int] = defaultdict(int)
        self.thread_hold: defaultdict[str, int] = defaultdict(int)
        self.holder: str | None = None
        self.acquired_at = 0


def process_commands(commands: list[str]) -> list[str]:
    locks: dict[str, LockStats] = {}
    pending: dict[str, tuple[str, int]] = {}  # thread -> (lock, request time)
    out: list[str] = []

    def top(d: dict[str, int]) -> str:
        best = min(((-v, k) for k, v in d.items() if v > 0), default=None)
        return f"{best[1]} {-best[0]}" if best else "- 0"

    for lineno, line in enumerate(commands, 1):
        p = line.split()
        t = int(p[0])
        if p[1] == "REPORT":
            for name in sorted(locks, key=lambda n: (-locks[n].total_wait, n)):
                s = locks[name]
                out.append(
                    f"LOCK {name} {s.acq} {s.contended} {s.total_wait} {s.max_wait} "
                    f"{s.total_hold} {s.max_hold}"
                )
        elif p[1] == "TOP":
            s = locks[p[2]]
            out.append(f"TOP {p[2]} {top(s.thread_hold)} {top(s.thread_wait)}")
        elif p[1] == "PCT":
            s, pct = locks[p[2]], int(p[3])
            rank = max(1, (pct * len(s.waits) + 99) // 100)
            out.append(f"PCT {p[2]} {pct} {s.waits[rank - 1]}")
        else:
            thread, op, name = p[1], p[2], p[3]
            if op == "REQUEST":
                locks.setdefault(name, LockStats())
                pending[thread] = (name, t)
            elif op == "ACQUIRE":
                req = pending.get(thread)
                if req is None or req[0] != name:
                    out.append(f"INVALID line {lineno} NO_REQUEST")
                    continue
                s = locks[name]
                if s.holder is not None and s.holder != thread:
                    out.append(f"INVALID line {lineno} ALREADY_HELD")
                    continue
                del pending[thread]
                wait = t - req[1]
                s.acq += 1
                s.contended += wait > 0
                s.total_wait += wait
                s.max_wait = max(s.max_wait, wait)
                bisect.insort(s.waits, wait)
                s.thread_wait[thread] += wait
                s.holder, s.acquired_at = thread, t
            else:  # RELEASE
                s = locks.get(name)
                if s is None or s.holder != thread:
                    out.append(f"INVALID line {lineno} NOT_HOLDER")
                    continue
                hold = t - s.acquired_at
                s.total_hold += hold
                s.max_hold = max(s.max_hold, hold)
                s.thread_hold[thread] += hold
                s.holder = None
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """13
0 feed REQUEST book
0 feed ACQUIRE book
100 s1 REQUEST book
150 s2 REQUEST book
400 feed RELEASE book
400 s1 ACQUIRE book
450 feed REQUEST log
450 feed ACQUIRE log
500 feed RELEASE log
700 s1 RELEASE book
700 s2 ACQUIRE book
800 s2 RELEASE book
900 REPORT
"""
SAMPLE_OUT = """LOCK book 3 2 850 550 800 400
LOCK log 1 0 0 0 50 50
"""

# Own case: TOP/PCT, and rejected events (an early acquire, a release by a
# non-holder, a lock never requested).
EXTRA_CASES = [
    (
        "9\n0 a REQUEST m\n0 a ACQUIRE m\n5 b REQUEST m\n6 b ACQUIRE m\n7 b RELEASE m\n"
        "10 a RELEASE m\n10 b ACQUIRE m\n11 c RELEASE z\n12 TOP m\n",
        "INVALID line 4 ALREADY_HELD\nINVALID line 5 NOT_HOLDER\nINVALID line 8 NOT_HOLDER\nTOP m a 10 b 5\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
