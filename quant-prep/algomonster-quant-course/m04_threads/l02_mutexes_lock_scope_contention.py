"""Mutexes, Lock Scope, and Contention.

Source: https://algo.monster/courses/quant/quant_mutexes_lock_scope_contention
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"You put a mutex around the shared position map and throughput halved with 8
threads. What does a mutex cost, and how do you get the speed back?"

Model
-----
* **Uncontended lock/unlock** is one atomic RMW each (CAS or xchg) on the
  mutex's cache line: about 15-25 ns, mostly the full barrier.
* **Contended**: the loser spins briefly, then sleeps in the kernel
  (`futex(FUTEX_WAIT)` on Linux). The unlocker makes a `FUTEX_WAKE` syscall,
  and the waiter needs a context switch to run again. That's microseconds,
  plus cold caches afterwards. The mutex's cache line also ping-pongs between
  cores (MESI, Module 5).
* **Amdahl/serialization**: if a fraction `s` of each operation holds the lock,
  N threads can't go faster than 1/s, whatever N is. As a queueing model
  (`lock_utilization`), utilization rho = arrival rate x hold time, and waiting
  explodes as rho approaches 1. Halved throughput means the critical section
  is the bottleneck.
* Getting it back, in order:
    1. **Shrink the critical section**: compute outside, lock only to
       publish. Never do I/O, logging, allocation or a syscall while holding
       a lock.
    2. **Shard**: N locks over N partitions (per symbol or per account). The
       contention probability drops by about 1/N.
    3. **Change ownership**: one thread owns the state and others send it
       messages over SPSC queues (lesson 4.5). No locks on the hot path.
    4. Reader-heavy: `shared_mutex` (but its reader count is itself a
       contended atomic), RCU, seqlock (Module 9).
    5. Atomics for single words (lesson 4.4).
* Correctness rules: RAII guards (`lock_guard`, `scoped_lock` for several
  locks with deadlock avoidance), and a **global lock order** if you must
  hold several (`p02_deadlock_detector.py` finds violations). Use
  `unique_lock` only when you need to unlock early or hand it to a condition
  variable.

C++ -> Python
-------------
* `threading.Lock` is a futex-backed (or pthread) mutex, and **the GIL is
  itself one big lock**. Pure-Python CPU work doesn't scale with threads at
  all. Threads help with I/O-bound or GIL-releasing work (NumPy, hashlib,
  zlib, socket I/O), and true parallelism needs processes or 3.13t.
* The scope rule is identical: `with lock:` around the minimal update and
  nothing slow inside. `critical_section_demo` holds a lock across a simulated
  I/O call and compares it with publishing only, and the GIL-releasing
  `time.sleep` makes the contention real.
* Sharding works the same way: `ShardedCounter` keeps one lock per stripe.

Say it out loud
---------------
"Uncontended a mutex is two atomics, about 20 ns. Contended it means futex
syscalls, context switches and a ping-ponging cache line. The serial fraction
caps speedup at 1/s, so I shrink the critical section to a publish, shard the
state, or give it a single owner fed by queues."

Checkpoint
----------
Q: Each request holds the lock for 2 us. What is the max throughput across
   any number of threads?
A: 500k requests/s (1 / 2 us). Beyond that, waiting grows without bound.
"""

from __future__ import annotations

import threading
import time


def max_throughput(hold_seconds: float) -> float:
    return 1.0 / hold_seconds


def amdahl_speedup(serial_fraction: float, threads: int) -> float:
    return 1.0 / (serial_fraction + (1 - serial_fraction) / threads)


def lock_utilization(arrivals_per_s: float, hold_s: float) -> float:
    return arrivals_per_s * hold_s


def mm1_wait_factor(rho: float) -> float:
    """Mean queueing delay as a multiple of hold time (M/M/1): rho / (1 - rho)."""
    if rho >= 1:
        return float("inf")
    return rho / (1 - rho)


class ShardedCounter:
    def __init__(self, shards: int = 16) -> None:
        self.locks = [threading.Lock() for _ in range(shards)]
        self.values = [0] * shards

    def add(self, key: int, n: int = 1) -> None:
        i = key % len(self.locks)
        with self.locks[i]:
            self.values[i] += n

    def total(self) -> int:
        return sum(self.values)


def critical_section_demo(threads: int = 4, ops: int = 20, io_s: float = 0.002) -> tuple[float, float]:
    """(seconds with I/O inside the lock, seconds with I/O outside)."""
    def run(io_inside: bool) -> float:
        lock, state = threading.Lock(), {"n": 0}

        def worker() -> None:
            for _ in range(ops):
                if io_inside:
                    with lock:
                        time.sleep(io_s)  # "write the audit log" while holding it
                        state["n"] += 1
                else:
                    time.sleep(io_s)
                    with lock:
                        state["n"] += 1

        ts = [threading.Thread(target=worker) for _ in range(threads)]
        t0 = time.perf_counter()
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        assert state["n"] == threads * ops
        return time.perf_counter() - t0

    return run(True), run(False)


def main() -> None:
    print(f"2 us hold -> max {max_throughput(2e-6):,.0f} ops/s")
    for s in (0.01, 0.1, 0.5):
        print(f"serial fraction {s:4}: speedup with 8 threads {amdahl_speedup(s, 8):4.2f}, with 64 {amdahl_speedup(s, 64):5.2f}")
    for rate in (100_000, 400_000, 480_000):
        rho = lock_utilization(rate, 2e-6)
        print(f"{rate:>7,}/s at 2 us hold: rho={rho:.2f}, mean wait = {mm1_wait_factor(rho):5.1f} x hold")
    inside, outside = critical_section_demo()
    print(f"I/O inside the lock: {inside * 1e3:5.0f} ms | outside: {outside * 1e3:5.0f} ms")


def check() -> None:
    assert max_throughput(2e-6) == 500_000
    assert abs(amdahl_speedup(0.1, 10**9) - 10) < 1e-6
    assert mm1_wait_factor(0.5) == 1.0 and mm1_wait_factor(1.0) == float("inf")
    c = ShardedCounter(4)
    ts = [threading.Thread(target=lambda k=k: [c.add(k) for _ in range(500)]) for k in range(8)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert c.total() == 4000
    inside, outside = critical_section_demo(threads=4, ops=5, io_s=0.002)
    assert inside > 2 * outside  # serialization through the lock


if __name__ == "__main__":
    main()
