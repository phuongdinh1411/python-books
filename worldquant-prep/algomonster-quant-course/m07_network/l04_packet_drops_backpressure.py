"""Packet Drops and Backpressure.

Source: https://algo.monster/courses/quant/quant_packet_drops_backpressure
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"At the open your feed handler loses packets even though average CPU is 30%.
Where can packets be dropped, how do you prove which one, and how do you
design for bursts?"

Model
-----
* **Averages lie: bursts drop packets.** The opening auction, index
  rebalances and news produce microbursts at 10-100x the average rate for
  milliseconds. Every buffer on the path must absorb the burst, or drop.
* Where drops happen (and the counter that proves it):
    1. switch port buffers: switch counters / telemetry;
    2. **NIC RX ring** full (the driver didn't drain fast enough):
       `ethtool -S eth0` (`rx_missed_errors`, `rx_no_buffer_count`). Fix with
       bigger rings (`ethtool -G`), more queues, or bypass;
    3. kernel backlog (`netdev_max_backlog`): `/proc/net/softnet_stat`;
    4. **socket receive buffer** full: `netstat -su` "receive buffer errors",
       `/proc/net/udp` drops column. Fix with `SO_RCVBUF` (+ `net.core.rmem_max`)
       and draining faster;
    5. **application queues** between threads (your own ring overflowing):
       your own counters.
  Sequence gaps tell you *that* you lost data; the counters tell you *where*.
* Backpressure is a policy choice per edge, and UDP has none, so you choose:
    - **block/backpressure** the producer: lossless, but pushes the problem
      upstream (to the NIC, which then drops). Fine for TCP (the window
      shrinks), wrong for a multicast receive thread;
    - **drop newest / drop oldest**: bounded latency, but data is lost (a
      gap means a book rebuild);
    - **conflate**: keep only the latest state per key (top of book per
      symbol). There's no loss *of meaning* for state consumers, and the
      queue is bounded by the number of keys. The right answer for slow
      strategy consumers of book state (`p03_conflating_queue.py`);
    - **shed by priority**: drop analytics before trading.
* Sizing: buffer ≥ burst_rate x burst_duration - drain_rate x burst_duration.
  `queue_sim` below runs bursts through each policy.
* `p05_ring_buffer_backpressure.py` (Module 4) has exact policy semantics to
  practise on.

C++ -> Python
-------------
* `sock.setsockopt(SOL_SOCKET, SO_RCVBUF, n)` (Linux caps the request at
  `rmem_max`, then doubles it for bookkeeping overhead; read it back with
  `getsockopt` to see what you got).
* `queue_sim` is a discrete-time model you can tune live in an interview:
  arrivals per tick (with a burst), service per tick, capacity, and a policy.
  It returns drops, max queue depth, and max queueing delay.

Say it out loud
---------------
"Drops come from bursts, not averages. I locate them by counter (switch, NIC
ring via ethtool, softnet backlog, socket buffer via netstat -su, my own
queues), size buffers for burst rate times duration minus drain, and choose a
policy per edge: conflate state for slow consumers, never block the multicast
receive thread, and treat any gap as a book-integrity event."

Checkpoint
----------
Q: Raising SO_RCVBUF to 256 MB made drops disappear but p99 latency got
   worse. Why?
A: The data now waits in a deep queue instead of being dropped, so latency =
   queue depth / drain rate. The real fix is faster draining (or conflation),
   with the buffer sized for the burst, not "as big as possible".
"""

from __future__ import annotations

from collections import OrderedDict, deque


def arrivals(ticks: int = 200, base: int = 2, burst: tuple[int, int, int] = (50, 70, 20)) -> list[list[tuple[str, int]]]:
    """Per tick, a list of (symbol, seq). Burst = (start, end, per_tick)."""
    out, seq = [], 0
    for t in range(ticks):
        n = burst[2] if burst[0] <= t < burst[1] else base
        tick = []
        for _ in range(n):
            seq += 1
            tick.append((f"S{seq % 8}", seq))
        out.append(tick)
    return out


def queue_sim(arr, service: int, capacity: int, policy: str) -> dict[str, int]:
    q: deque | OrderedDict = OrderedDict() if policy == "conflate" else deque()
    enq_time: dict[int, int] = {}
    drops = max_depth = max_delay = 0
    for t, tick in enumerate(arr):
        for sym, seq in tick:
            if policy == "conflate":
                if sym in q:
                    del enq_time[q.pop(sym)]  # older update superseded, not lost
                q[sym] = seq
                enq_time[seq] = t
                continue
            if len(q) >= capacity:
                if policy == "drop_newest":
                    drops += 1
                    continue
                if policy == "drop_oldest":
                    old = q.popleft()
                    del enq_time[old[1]]
                    drops += 1
            q.append((sym, seq))
            enq_time[seq] = t
        max_depth = max(max_depth, len(q))
        for _ in range(min(service, len(q))):
            if policy == "conflate":
                _, seq = q.popitem(last=False)
            else:
                _, seq = q.popleft()
            max_delay = max(max_delay, t - enq_time.pop(seq))
    return {"drops": drops, "max_depth": max_depth, "max_delay_ticks": max_delay}


def required_buffer(burst_rate: float, drain_rate: float, burst_ticks: int) -> int:
    return max(0, int((burst_rate - drain_rate) * burst_ticks))


def main() -> None:
    arr = arrivals()
    print("burst of 20/tick for 20 ticks, drain 4/tick, buffer 64:")
    for policy in ("unbounded", "drop_newest", "drop_oldest", "conflate"):
        cap = 10**9 if policy == "unbounded" else 64
        print(f"  {policy:>11}: {queue_sim(arr, 4, cap, policy)}")
    print("buffer needed to absorb it losslessly:", required_buffer(20, 4, 20))


def check() -> None:
    arr = arrivals()
    unb = queue_sim(arr, 4, 10**9, "unbounded")
    assert unb["drops"] == 0 and unb["max_depth"] >= required_buffer(20, 4, 20)
    newest = queue_sim(arr, 4, 64, "drop_newest")
    assert newest["drops"] > 0 and newest["max_depth"] <= 64 + 20
    conf = queue_sim(arr, 4, 64, "conflate")
    assert conf["drops"] == 0 and conf["max_depth"] <= 8  # bounded by number of symbols
    assert conf["max_delay_ticks"] < unb["max_delay_ticks"]


if __name__ == "__main__":
    main()
