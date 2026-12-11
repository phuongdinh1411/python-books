"""Context Switching and the Scheduler.

Source: https://algo.monster/courses/quant/quant_context_switching_scheduler
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Your strategy thread's p99 jumps when the logging thread is busy. What does
a context switch cost, and how do you keep the scheduler off your hot core?"

Model
-----
* A **context switch** saves one thread's registers, switches the kernel stack
  (and the address space if it's another process) and restores another's.
  Costs:
    - direct: ~1-3 us including the syscall/interrupt entry and the
      scheduler decision;
    - **indirect** (often larger): the new thread evicts L1/L2 and TLB
      entries, so the old thread returns to a cold cache. Tens of us of
      slowdown afterwards.
* Kinds: **voluntary** (blocking on a lock, futex, I/O, `sleep`) vs
  **involuntary** (preempted when the time slice expires or a higher-priority
  thread wakes). Measure with `/proc/<pid>/status`
  (`voluntary_ctxt_switches`), `getrusage` (`ru_nvcsw`/`ru_nivcsw`),
  `perf sched`, `perf stat -e context-switches,cpu-migrations`.
* The Linux scheduler (CFS, and EEVDF since 6.6) shares CPU fairly by virtual
  runtime, with time slices of a few ms. Fairness is the opposite of what a
  latency-critical thread wants.
* Keeping the hot thread undisturbed:
    - **dedicated cores**: `isolcpus=`/cpusets so nothing else is scheduled
      there, `nohz_full=` (no scheduler tick), `rcu_nocbs=`, IRQ affinity
      away from them;
    - **pin** each hot thread to its core (`pthread_setaffinity_np`,
      `taskset`). No migrations, warm caches;
    - **busy-poll** instead of blocking: never voluntarily switch;
    - real-time policy (`SCHED_FIFO`) if you share a core, with care, because
      it can starve kernel threads (lesson 6.6);
    - background threads (logging, telemetry) on other cores, fed by SPSC
      rings.
* The round-robin model `round_robin` shows the queueing cost of time
  slicing: a short job behind long ones waits for many slices.

C++ -> Python
-------------
* `resource.getrusage(RUSAGE_SELF)` exposes `ru_nvcsw` / `ru_nivcsw` (filled
  on Linux; macOS reports 0).
  `os.sched_setaffinity(0, {3})` pins on Linux (not available on macOS).
  `os.sched_setscheduler` sets SCHED_FIFO on Linux.
* The GIL adds its own scheduler: a thread wanting the GIL asks the holder to
  drop it after **`sys.getswitchinterval()` = 5 ms**. A CPU-bound Python
  thread can therefore delay a latency-sensitive one by up to 5 ms, the
  in-process version of being preempted. Keep latency-sensitive Python in its
  own process.
* `pingpong_switches` makes two threads hand a token back and forth with
  `threading.Event`, and counts the voluntary switches.

Say it out loud
---------------
"A switch costs a few microseconds directly and more indirectly through cold
caches and TLB. Hot threads get isolated cores (isolcpus, nohz_full, IRQs
moved), are pinned, and busy-poll so they never block. Everything else runs
elsewhere and talks through rings."

Checkpoint
----------
Q: Your pinned hot thread shows involuntary context switches on an isolated
   core. What would you check?
A: Kernel threads or IRQs still landing on that core (IRQ affinity,
   rcu_nocbs, nohz_full), other processes allowed onto it (cpuset leak), and
   the thread blocking somewhere (those switches are voluntary: look for
   syscalls with strace or perf trace).
"""

from __future__ import annotations

import resource
import sys
import threading


def round_robin(bursts: dict[str, int], quantum: int) -> dict[str, int]:
    """Completion time per job (all arrive at t=0) under round-robin."""
    remaining = dict(bursts)
    order = list(bursts)
    t, done = 0, {}
    while order:
        name = order.pop(0)
        run = min(quantum, remaining[name])
        t += run
        remaining[name] -= run
        if remaining[name]:
            order.append(name)
        else:
            done[name] = t
    return done


def voluntary_switches() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_nvcsw


def pingpong_switches(rounds: int = 2000) -> int:
    ping, pong = threading.Event(), threading.Event()

    def other():
        for _ in range(rounds):
            ping.wait()
            ping.clear()
            pong.set()

    t = threading.Thread(target=other)
    before = voluntary_switches()
    t.start()
    for _ in range(rounds):
        ping.set()
        pong.wait()
        pong.clear()
    t.join()
    return voluntary_switches() - before


def main() -> None:
    print("RR quantum 10, jobs A=100 B=100 C=5:", round_robin({"A": 100, "B": 100, "C": 5}, 10))
    print("RR quantum 1000 (≈FIFO):            ", round_robin({"A": 100, "B": 100, "C": 5}, 1000))
    print(f"{2000} ping-pong handoffs -> voluntary context switches: {pingpong_switches()}")
    print("GIL switch interval:", sys.getswitchinterval(), "s")
    print("pinning available:", hasattr(__import__("os"), "sched_setaffinity"))


def check() -> None:
    assert round_robin({"A": 100, "B": 100, "C": 5}, 10) == {"C": 25, "A": 195, "B": 205}
    assert round_robin({"A": 100, "B": 100, "C": 5}, 1000)["C"] == 205  # stuck behind the long jobs
    switches = pingpong_switches(500)
    if sys.platform.startswith("linux"):
        assert switches > 0  # macOS getrusage leaves ru_nvcsw at 0
    else:
        assert switches >= 0
    assert sys.getswitchinterval() > 0


if __name__ == "__main__":
    main()
