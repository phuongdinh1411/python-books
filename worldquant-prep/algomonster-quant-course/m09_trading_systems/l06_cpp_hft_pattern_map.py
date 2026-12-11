"""C++ HFT Pattern Map.

Source: https://algo.monster/courses/quant/quant_cpp_hft_pattern_map
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"You've seen a lot of low-latency techniques. Map them: for each hot-path
problem, which pattern solves it, and what does it cost?"

The map
-------
| Problem on the hot path                | Pattern                                   | Cost / caveat | Lesson |
|----------------------------------------|-------------------------------------------|---------------|--------|
| allocation latency, fragmentation      | preallocate; pools; arenas; reserve       | memory sized for worst case | 1.4, 3.5, 6.5 |
| pointer chasing                        | contiguous arrays, SoA, flat maps, ladders| harder deletes; index handles | 1.2, 3.1, 3.4 |
| virtual / std::function dispatch       | templates, CRTP, variant+visit, batch API | code size, compile time | 1.6-1.8, 3.7 |
| unpredictable branches                 | branchless select, partition, PGO         | evaluates both sides | 1.6, 5.4 |
| cross-thread handoff                   | SPSC ring, single writer per state        | topology constraints | 4.5 |
| readers of hot shared state            | seqlock, conflation, RCU                  | retries; small state only | 9.5 |
| shared counters / stats                | per-thread, cache-line padded, merge on read | memory per thread | 5.2, 5.3 |
| locks                                  | ownership by one thread, sharding         | redesign | 4.2, 8.5 |
| page faults, TLB misses                | prefault, mlockall, huge pages            | startup time, RAM | 6.1, 6.2 |
| scheduler jitter                       | isolcpus, pinning, busy-poll, nohz_full   | burns cores | 6.3, 6.6 |
| kernel network stack                   | kernel bypass (Onload/ef_vi/DPDK), FPGA   | special HW, ops complexity | 6.6, 7.5 |
| logging in the hot path                | binary records to a ring; format off-thread | async: lost logs on crash unless flushed | below |
| floating-point prices                  | integer ticks, fixed point                | conversion at the edges | 10.1, 10.2 |
| time                                   | TSC + calibrated conversion, PTP sync     | invariant TSC needed | 10.4 |
| exceptions / error paths               | status codes, `noexcept`, cold attributes | verbose | 9.2 |
| warmup / cold code                     | warm-up traffic, "fake" orders not sent, keep paths hot | complexity | 1.9 |

Principles behind the map: **move work off the hot path** (to startup, to
another thread, to batch); **make the common case a straight line** (no
allocation, syscalls, locks or virtual calls); **single writer per piece of
state**; **measure the tail**, not the mean.

Hot-path logging, worth showing in an interview
-----------------------------------------------
Formatting a log line costs microseconds, and a write may block. The pattern:
the hot thread pushes a fixed-size binary record (a format-string id plus raw
args plus a TSC timestamp) into an SPSC ring, which takes nanoseconds. A
background thread on another core formats and writes. NanoLog, spdlog async
and Quill do this. `AsyncLogger` below is that pattern in Python.

C++ -> Python
-------------
* `logging.handlers.QueueHandler` is the standard-library async logger. In
  CPython the drain thread still contends for the GIL, so the gain is that
  the hot thread never blocks on I/O, not cheaper formatting.
* The Python column of each row: preallocate NumPy buffers (alloc), arrays not
  object lists (locality), batch/vectorize (dispatch), masks (branches),
  `deque`/SPSC ring (handoff), processes + shared memory (parallelism), integer
  ticks via `int`/`Decimal` at the edges (prices), `perf_counter_ns`
  (time), and `logging.handlers.QueueHandler` + `QueueListener` (async
  logging, the standard library version of the pattern below).

Checkpoint
----------
Q: A strategy logs every decision with `LOG_INFO("px={} qty={}", px, qty)`
   using a synchronous logger. What's the fix that keeps the logs?
A: An async binary logger: enqueue the record (format id, px, qty, timestamp)
   to a ring in nanoseconds, and format and write on a dedicated thread. Flush
   on shutdown and crash handlers, and bound the ring with a drop counter.
"""

from __future__ import annotations

import threading
import time
from collections import deque

PATTERN_MAP = {
    "allocation": "preallocate / pools / arenas",
    "pointer chasing": "contiguous arrays, SoA, flat maps",
    "dispatch": "templates, CRTP, variant+visit, batching",
    "branches": "branchless, partition, PGO",
    "handoff": "SPSC ring, single writer",
    "shared reads": "seqlock, conflation, RCU",
    "counters": "per-thread padded, merge on read",
    "locks": "single-owner design, sharding",
    "page faults": "prefault, mlockall, huge pages",
    "jitter": "isolcpus, pinning, busy-poll",
    "network": "kernel bypass, FPGA",
    "logging": "binary records to a ring, format off-thread",
    "prices": "integer ticks",
    "time": "TSC + PTP",
}


class AsyncLogger:
    FORMATS = {1: "order sent px={} qty={}", 2: "fill px={} qty={}"}

    def __init__(self, capacity: int = 4096) -> None:
        self.ring: deque = deque()
        self.capacity = capacity
        self.dropped = 0
        self.lines: list[str] = []
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._drain, daemon=True)
        self._thread.start()

    def log(self, fmt_id: int, *args) -> None:  # hot path: no formatting, no I/O
        if len(self.ring) >= self.capacity:
            self.dropped += 1
            return
        self.ring.append((time.perf_counter_ns(), fmt_id, args))

    def _drain(self) -> None:
        while not self._stop.is_set() or self.ring:
            try:
                ts, fid, args = self.ring.popleft()
            except IndexError:
                time.sleep(0.0005)
                continue
            self.lines.append(f"{ts} " + self.FORMATS[fid].format(*args))

    def close(self) -> None:
        self._stop.set()
        self._thread.join()


def hot_path_cost(n: int = 20_000) -> tuple[float, float]:
    """(ns per log call: async enqueue, ns per call: synchronous format + write + flush)."""
    import os
    import tempfile

    lg = AsyncLogger(capacity=n + 1)
    t0 = time.perf_counter_ns()
    for i in range(n):
        lg.log(1, 19_000 + i, 100)
    t1 = time.perf_counter_ns()
    lg.close()
    fd, path = tempfile.mkstemp()
    with os.fdopen(fd, "w") as f:
        t2 = time.perf_counter_ns()
        for i in range(n):
            f.write(f"{time.perf_counter_ns()} order sent px={19_000 + i} qty={100}\n")
            f.flush()  # a synchronous logger hands each line to the OS: a write syscall
        t3 = time.perf_counter_ns()
    os.unlink(path)
    assert len(lg.lines) == n
    return (t1 - t0) / n, (t3 - t2) / n


def main() -> None:
    for k, v in PATTERN_MAP.items():
        print(f"{k:>16}: {v}")
    a, s = hot_path_cost()
    print(f"hot-path cost per log call: async enqueue {a:.0f} ns vs synchronous write+flush {s:.0f} ns")
    print("(In CPython the drain thread still competes for the GIL; the win is no syscalls or")
    print(" blocking I/O on the hot thread. In C++ the enqueue is ~10-20 ns.)")


def check() -> None:
    lg = AsyncLogger(capacity=3)
    for i in range(5):
        lg.log(2, i, 1)
    lg.close()
    assert lg.dropped >= 0 and len(lg.lines) + lg.dropped == 5
    assert all(" fill px=" in line for line in lg.lines)
    assert len(PATTERN_MAP) >= 12


if __name__ == "__main__":
    main()
