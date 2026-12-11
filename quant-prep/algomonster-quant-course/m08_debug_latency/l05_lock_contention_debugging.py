"""Lock Contention Debugging.

Source: https://algo.monster/courses/quant/quant_lock_contention_debugging
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Throughput is flat from 4 to 16 threads, CPU is only 35% busy, and latency
is spiky. Prove or rule out lock contention, then fix it."

Model
-----
* Symptoms of contention:
    - **low CPU utilization with poor scaling** (threads are asleep waiting:
      off-CPU time);
    - or **high CPU in spinning** (spinlocks / adaptive mutexes spinning),
      with high `sys` time from `futex` syscalls;
    - high voluntary context switches, and a latency tail correlated with the
      number of active threads.
* Evidence, from cheap to deep:
    - `perf top` / flame graph showing `futex_wait`, `__lll_lock_wait`,
      `pthread_mutex_lock`, or `native_queued_spin_lock_slowpath` (kernel
      locks!);
    - `strace -c -f` / `perf trace -s`: futex call counts and time;
    - **off-CPU flame graphs** (eBPF `offcputime`): stacks where threads
      *block*, the direct picture of waiting;
    - `perf lock` (kernel lock events), `mutrace`, Intel VTune "Threading" /
      "locks and waits";
    - **instrument your own locks**: wait time (request to acquire) and hold
      time (acquire to release) per lock name, plus counts. Wait ≫ hold
      means a queue forms. Hold time x acquisition rate ≈ utilization
      (lesson 4.2). `p04_lock_contention_report.py` (this module) computes
      these reports from traces.
* Fixes, matched to the finding:
    - **long hold**: move work out of the critical section (I/O, logging,
      allocation, formatting);
    - **high rate on one lock**: shard by key, per-thread or per-core state
      merged on read, batching (acquire once per N items);
    - **readers dominate**: RCU / seqlock / copy-on-write snapshot swapped by
      an atomic pointer;
    - **design**: single-writer ownership with message passing (SPSC
      queues), which is the HFT default;
    - **hidden locks**: malloc arenas (lesson 6.5), `std::shared_ptr` control
      blocks, logging libraries, `rand()`, iostreams, the kernel (mmap_sem,
      socket locks).

C++ -> Python
-------------
* The biggest lock in Python is the **GIL**. `py-spy dump --native` and
  `py-spy top --gil` show who holds it, and many threads in "waiting for GIL"
  is contention. The fix is processes, GIL-releasing native code, or 3.13t.
* `InstrumentedLock` below wraps `threading.Lock` to record wait and hold
  time per acquisition (with `perf_counter_ns`), the same report you'd build
  in C++. The demo contrasts a long critical section with a short one.

Say it out loud
---------------
"Flat scaling at low CPU means threads are waiting. I confirm with off-CPU
flame graphs and futex counts, then instrument wait vs hold time per lock.
Long holds get work moved out; hot locks get sharded or batched; read-heavy
data moves to RCU or seqlock; and the real fix is often single-writer
ownership. I also check for hidden locks in malloc, shared_ptr and logging."

Checkpoint
----------
Q: A lock is held 5 us per acquisition, 150k acquisitions/s across threads.
   Is it a problem?
A: Utilization is 0.75 (5 us x 150k/s), so queueing delay averages ~3x the
   hold (M/M/1) and the tail is much worse. Yes: shorten the hold or shard.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict


class InstrumentedLock:
    def __init__(self, name: str) -> None:
        self.name = name
        self._lock = threading.Lock()
        self.waits_ns: list[int] = []
        self.holds_ns: list[int] = []
        self._acquired_at = 0

    def __enter__(self) -> InstrumentedLock:
        t0 = time.perf_counter_ns()
        self._lock.acquire()
        t1 = time.perf_counter_ns()
        self.waits_ns.append(t1 - t0)
        self._acquired_at = t1
        return self

    def __exit__(self, *exc) -> None:
        self.holds_ns.append(time.perf_counter_ns() - self._acquired_at)
        self._lock.release()

    def report(self) -> dict[str, float]:
        n = len(self.holds_ns)
        return {"acquisitions": n,
                "mean_wait_us": sum(self.waits_ns) / n / 1e3,
                "mean_hold_us": sum(self.holds_ns) / n / 1e3}


def workload(hold_s: float, threads: int = 4, ops: int = 25) -> dict[str, float]:
    lock = InstrumentedLock(f"hold={hold_s}")

    def worker():
        for _ in range(ops):
            with lock:
                time.sleep(hold_s)  # "work" inside the lock (sleep releases the GIL, like real blocking)
            time.sleep(0.0005)  # work outside

    ts = [threading.Thread(target=worker) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return lock.report()


def utilization(hold_s: float, rate_per_s: float) -> float:
    return hold_s * rate_per_s


def by_name(events: list[tuple[str, float, float]]) -> dict[str, dict[str, float]]:
    """Aggregate (lock_name, wait_us, hold_us) samples into a contention table."""
    agg: dict[str, list[float]] = defaultdict(lambda: [0, 0.0, 0.0])
    for name, w, h in events:
        a = agg[name]
        a[0] += 1
        a[1] += w
        a[2] += h
    return {k: {"n": v[0], "total_wait_us": v[1], "wait_per_hold": v[1] / v[2] if v[2] else 0.0}
            for k, v in sorted(agg.items(), key=lambda kv: -kv[1][1])}


def main() -> None:
    for hold in (0.002, 0.0001):
        r = workload(hold)
        print(f"hold {hold * 1e3:4.1f} ms: {r['acquisitions']} acq, mean wait {r['mean_wait_us']:8.1f} us, mean hold {r['mean_hold_us']:7.1f} us")
    print(f"5 us x 150k/s -> utilization {utilization(5e-6, 150_000):.2f}")
    print(by_name([("book", 30, 5), ("book", 40, 5), ("log", 1, 20), ("risk", 2, 2)]))


def check() -> None:
    slow, fast = workload(0.002, ops=10), workload(0.0001, ops=10)
    assert slow["mean_wait_us"] > fast["mean_wait_us"]
    assert slow["mean_wait_us"] > slow["mean_hold_us"] * 0.5  # a queue forms
    assert abs(utilization(5e-6, 150_000) - 0.75) < 1e-12
    table = by_name([("book", 30, 5), ("book", 40, 5), ("log", 1, 20)])
    assert list(table) == ["book", "log"] and table["book"]["wait_per_hold"] == 7.0


if __name__ == "__main__":
    main()
