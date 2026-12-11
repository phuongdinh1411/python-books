"""Scheduler Simulator (round robin, simplified CFS, SCHED_FIFO real-time).

Source: https://algo.monster/problems/quant_ps_scheduler_simulator (C++ original)

Problem
-------
One CPU. Input: policy (RR | CFS), time_slice, task count, then
`NAME arrival burst weight` (weight = RT marks a real-time task).

At every decision point t: (1) settle the task that just ran (CFS charges
ran*1024//weight), (2) admit arrivals <= t in input order, (3) RR: requeue
the settled task at the BACK (behind newcomers), or at the FRONT if a
real-time arrival interrupted it, (4) pick and run one slice
min(slice, remaining), or idle until the next arrival.

* RR: FIFO queue. An interrupted quantum continues with only its unused part.
* CFS: smallest vruntime first (ties by input order). A newcomer starts at
  the minimum vruntime of the runnable normal tasks (0 if there are none).
* RT: runs before everything, FIFO, for its whole burst. An RT arrival
  strictly inside a normal slice interrupts it (a preemption). Arriving
  exactly at a slice end interrupts nothing.

Output: timeline segments `start end NAME|idle` (back-to-back runs of the
same task merge), `NAME done C wait W` per task, then
`switches S preemptions P`.

C++ -> Python
-------------
Python threads are OS threads scheduled by the kernel (CFS/EEVDF on Linux),
plus the GIL hand-off every `sys.getswitchinterval()` (5 ms by default). That
interval is the Python-level time slice. `os.sched_setscheduler(0,
os.SCHED_FIFO, ...)` and `os.sched_setaffinity` are the real-time and pinning
knobs that latency-sensitive Python services use.

Approach
--------
An event loop over decision points. There are at most 50 tasks and each slice
is one step, so a direct simulation is fast.
"""

from __future__ import annotations

import sys
from collections import deque


def simulate_scheduler(policy: str, time_slice: int, tasks: list[str]) -> list[str]:
    names, arrival, burst, weight, rt = [], [], [], [], []
    for line in tasks:
        n, a, b, w = line.split()
        names.append(n)
        arrival.append(int(a))
        burst.append(int(b))
        rt.append(w == "RT")
        weight.append(0 if w == "RT" else int(w))
    n = len(names)
    remaining = burst[:]
    done = [None] * n
    vr = [0] * n
    quantum_left = [0] * n  # RR: unused part of an interrupted quantum (0 = full)
    admitted = [False] * n
    ready: deque[int] = deque()  # RR queue
    runnable: list[int] = []  # CFS runnable normal tasks
    rtq: deque[int] = deque()
    segments: list[list] = []  # [start, end, task index | None]
    switches = 0
    last_ran: int | None = None

    t = 0
    settled: tuple[int, int, bool] | None = None  # (task, ran, interrupted)
    while True:
        # 1. settle
        if settled is not None:
            i, ran, interrupted = settled
            if not rt[i]:
                if policy == "CFS":
                    vr[i] += ran * 1024 // weight[i]
                if remaining[i] == 0:
                    done[i] = t
            else:
                done[i] = t
        if all(d is not None for d in done):
            break
        # 2. admit
        for j in range(n):
            if not admitted[j] and arrival[j] <= t:
                admitted[j] = True
                if rt[j]:
                    rtq.append(j)
                elif policy == "RR":
                    ready.append(j)
                else:
                    pool = runnable + (
                        [settled[0]] if settled and not rt[settled[0]] and done[settled[0]] is None else []
                    )
                    vr[j] = min((vr[k] for k in pool), default=0)
                    runnable.append(j)
        # 3. requeue the settled normal task
        if settled is not None:
            i, _, interrupted = settled
            if not rt[i] and done[i] is None:
                if policy == "RR":
                    ready.appendleft(i) if interrupted else ready.append(i)
                else:
                    runnable.append(i)
        settled = None
        # 4. pick
        if rtq:
            i = rtq.popleft()
            run, interrupted = remaining[i], False
        elif policy == "RR" and ready:
            i = ready.popleft()
            q = quantum_left[i] or time_slice
            run = min(q, remaining[i])
        elif policy == "CFS" and runnable:
            i = min(runnable, key=lambda k: (vr[k], k))
            runnable.remove(i)
            run = min(time_slice, remaining[i])
        else:  # idle until the next arrival
            nxt = min(arrival[j] for j in range(n) if not admitted[j])
            segments.append([t, nxt, None])
            t = nxt
            continue
        interrupted = False
        if not rt[i]:  # an RT arrival strictly inside the slice interrupts it
            cut = [arrival[j] for j in range(n) if rt[j] and not admitted[j] and t < arrival[j] < t + run]
            if cut:
                ran = min(cut) - t
                interrupted = True
                if policy == "RR":
                    quantum_left[i] = (quantum_left[i] or time_slice) - ran
            else:
                ran = run
                if policy == "RR":
                    quantum_left[i] = 0
        else:
            ran = run
        if last_ran is not None and last_ran != i:
            switches += 1
        last_ran = i
        remaining[i] -= ran
        if segments and segments[-1][2] == i and segments[-1][1] == t:
            segments[-1][1] = t + ran
        else:
            segments.append([t, t + ran, i])
        t += ran
        settled = (i, ran, interrupted)

    out = []
    preemptions = 0
    for s, e, i in segments:
        out.append(f"{s} {e} {'idle' if i is None else names[i]}")
        if i is not None and e < done[i]:
            preemptions += 1
    for i in range(n):
        out.append(f"{names[i]} done {done[i]} wait {done[i] - arrival[i] - burst[i]}")
    out.append(f"switches {switches} preemptions {preemptions}")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    policy, ts, n = lines[0].strip(), int(lines[1]), int(lines[2])
    return "".join(x + "\n" for x in simulate_scheduler(policy, ts, lines[3 : 3 + n]))


SAMPLE_IN = """RR
2
3
A 0 5 1024
B 1 3 1024
C 2 1 1024
"""
SAMPLE_OUT = """0 2 A
2 4 B
4 5 C
5 7 A
7 8 B
8 9 A
A done 9 wait 4
B done 8 wait 4
C done 5 wait 2
switches 5 preemptions 3
"""

# Own cases. CFS: weight 2048 is charged half per unit, so after the 0-0 tie
# (input order picks A) A's vruntime grows 1 per slice versus B's 2. RR + RT: R interrupts A's 4-unit quantum after 1 unit, and A then
# finishes the remaining 3 units of that quantum.
EXTRA_CASES = [
    (
        "CFS\n2\n2\nA 0 6 2048\nB 0 4 1024\n",
        "0 2 A\n2 4 B\n4 8 A\n8 10 B\nA done 8 wait 2\nB done 10 wait 6\nswitches 3 preemptions 2\n",
    ),
    (
        "RR\n4\n2\nA 0 6 1024\nR 1 2 RT\n",
        "0 1 A\n1 3 R\n3 8 A\nA done 8 wait 2\nR done 3 wait 0\nswitches 2 preemptions 1\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
