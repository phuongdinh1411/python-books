"""Network Stack Latency.

Source: https://algo.monster/courses/quant/quant_network_stack_latency
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Break down where the microseconds go between a packet hitting the wire and
your code seeing it, and how you'd measure each piece."

Model
-----
* The receive path, with indicative costs on a tuned Linux host:
    1. wire -> NIC: serialization (64 B at 10 Gb/s ≈ 51 ns) plus PHY/MAC;
    2. NIC DMA into a ring buffer in host memory (≈ 0.5-1 us across PCIe);
    3. **interrupt** -> hard IRQ -> **NAPI** softirq polling the ring.
       *Interrupt coalescing* (`ethtool -C rx-usecs`) trades latency for CPU:
       set it to 0-1 us for latency;
    4. IP/UDP/TCP processing, socket lookup, enqueue to the socket buffer
       (≈ 1-2 us);
    5. wake the waiting thread: scheduler + context switch (≈ 2-5 us, and
       the biggest jitter source), unless the thread is already
       busy-polling;
    6. `recv` syscall + copy to user space (≈ 0.5-1 us).
  The transmit path mirrors it: syscall, stack (TCP adds more), qdisc,
  driver doorbell, DMA, wire.
* **Measuring** without lying:
    - **hardware timestamps** (`SO_TIMESTAMPING` with `SOF_TIMESTAMPING_RX_HARDWARE`)
      give NIC-arrival time in the NIC clock, synced via **PTP**;
    - software timestamps at `recv` return; the difference is the host
      stack latency;
    - switch or tap timestamps (a capture appliance) for true wire-to-wire,
      tick-to-trade;
    - report percentiles. The tail comes from interrupts, softirqs on
      the wrong core, wakeups, and C-state exits.
* Reduction options, in order: busy-poll (`SO_BUSY_POLL`, `net.core.busy_read`
  or a spinning `recv` on non-blocking sockets), IRQ and RX queue affinity to
  the same NUMA node and core as the consumer (RSS / flow steering), disable
  coalescing, isolate cores, then kernel bypass (lesson 6.6).
* **Tails compose**: end-to-end p99 isn't the sum of stage p99s, and with
  independent jitters it's usually lower. Rare stalls in any stage show up
  in the end-to-end tail. `compose_percentiles` simulates this.

C++ -> Python
-------------
* `SO_TIMESTAMPING` is accessible through `socket.setsockopt` and `recvmsg`
  ancillary data on Linux (fiddly but possible), so Python analysis tools can
  read hardware timestamps from captures (`pcap` nanosecond format) and
  decompose latency offline.
* `compose_percentiles` is a Monte Carlo of per-stage latency distributions
  (lognormal bodies with rare stalls) to show how stage tails combine.

Say it out loud
---------------
"Wire to user space: DMA, interrupt and NAPI, protocol processing, socket
enqueue, thread wakeup and context switch, then recv and copy, roughly 5-15 us
with the wakeup as the main jitter. I measure with NIC hardware timestamps
synced by PTP versus a timestamp at recv, and cut it with busy-polling, IRQ and
queue affinity, no coalescing, isolated cores, and finally kernel bypass."

Checkpoint
----------
Q: Your p50 is 6 us but p99.9 is 80 us, only during market open. Prime
   suspects?
A: Interrupt and softirq load landing on the consumer's core (or a different
   NUMA node), wakeup latency when the thread blocks, and socket queue
   build-up during bursts. Check IRQ affinity, `/proc/softirqs`, and switch to
   busy-polling.
"""

from __future__ import annotations

import math
import random


def serialization_ns(nbytes: int, gbps: float) -> float:
    return nbytes * 8 / gbps  # bits / (Gb/s) = ns


def percentile(sorted_xs: list[float], p: float) -> float:
    k = max(0, min(len(sorted_xs) - 1, math.ceil(p / 100 * len(sorted_xs)) - 1))
    return sorted_xs[k]


STAGES = {  # (median us, lognormal sigma, stall probability, stall us)
    "dma+irq+napi": (1.5, 0.3, 0.001, 30.0),
    "protocol+socket": (1.2, 0.2, 0.0005, 10.0),
    "wakeup+ctx switch": (3.0, 0.5, 0.002, 60.0),
    "recv+copy": (0.7, 0.2, 0.0, 0.0),
}


def compose_percentiles(n: int = 50_000, seed: int = 7, stages=STAGES) -> dict[str, dict[str, float]]:
    rng = random.Random(seed)
    samples = {name: [] for name in stages}
    total = []
    for _ in range(n):
        s = 0.0
        for name, (med, sigma, p_stall, stall) in stages.items():
            x = med * math.exp(rng.gauss(0, sigma)) + (stall if rng.random() < p_stall else 0.0)
            samples[name].append(x)
            s += x
        total.append(s)
    out = {}
    for name, xs in list(samples.items()) + [("end-to-end", total)]:
        xs.sort()
        out[name] = {p: round(percentile(xs, p), 2) for p in (50, 99, 99.9)}
    return out


def main() -> None:
    for size in (64, 1500):
        print(f"{size:>5} B at 10 Gb/s: {serialization_ns(size, 10):7.1f} ns on the wire; at 25 Gb/s {serialization_ns(size, 25):6.1f} ns")
    res = compose_percentiles()
    for name, ps in res.items():
        print(f"{name:>18}: p50 {ps[50]:6.2f}  p99 {ps[99]:6.2f}  p99.9 {ps[99.9]:6.2f} us")
    s99 = sum(v[99] for k, v in res.items() if k != "end-to-end")
    print(f"sum of stage p99s = {s99:.2f} us vs end-to-end p99 = {res['end-to-end'][99]:.2f} us")


def check() -> None:
    assert abs(serialization_ns(64, 10) - 51.2) < 1e-9
    res = compose_percentiles(20_000)
    e2e = res["end-to-end"]
    assert e2e[50] < e2e[99] < e2e[99.9]
    assert e2e[99.9] > 30  # rare stalls dominate the far tail
    assert e2e[99] < sum(v[99] for k, v in res.items() if k != "end-to-end") + 1


if __name__ == "__main__":
    main()
