"""TCP vs UDP Trade-Offs.

Source: https://algo.monster/courses/quant/quant_tcp_udp_tradeoffs
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Why do exchanges publish market data over UDP multicast but take orders over
TCP? What happens to your feed when one packet is lost under each protocol?"

Model
-----
* **TCP**: reliable, ordered byte stream, flow control (receive window) and
  congestion control.
    - Loss means retransmission after a duplicate-ACK fast retransmit (~1 RTT)
      or an RTO (≥ 200 ms on Linux by default). **Head-of-line blocking**:
      every later byte waits for the missing one, because the kernel delivers
      in order;
    - Nagle + delayed ACK can add up to 40 ms to small writes (TCP_NODELAY,
      TCP_QUICKACK);
    - one-to-one: fanning out to N receivers means N connections and N
      copies.
* **UDP**: datagrams, no ordering, no retransmission, no congestion control.
    - Loss means a **gap** that the application detects with sequence numbers
      and repairs itself, while later packets are processed *immediately*;
    - **multicast**: the switch replicates, so every subscriber gets the same
      packet at the same time with one send. That's fairness and scale for an
      exchange.
* Exchange design (NASDAQ ITCH/MoldUDP64, CME MDP3, and others):
    - market data: **UDP multicast, A and B feeds** on separate networks
      (arbitrate: take whichever copy of seq N arrives first), sequence
      numbers per channel, **gap recovery** via a retransmit request server
      (TCP or UDP) or a periodic **snapshot** channel to rebuild the book
      (`p05_market_data_gap_recovery.py`);
    - order entry: **TCP** (OUCH, FIX, iLink). Every order must arrive exactly
      once, in order, acknowledged, and session-level sequence numbers allow
      resend on reconnect.
* Why not TCP for market data? HOL blocking turns one loss into a latency
  spike for every following update, and fan-out doesn't scale.
* Why not UDP for orders? You'd re-implement reliability, ordering and acks,
  and exchanges need guaranteed delivery.

C++ -> Python
-------------
* Same sockets: `SOCK_DGRAM` with `IP_ADD_MEMBERSHIP` for multicast,
  `SOCK_STREAM` + `TCP_NODELAY` for orders.
* `delivery_times` below is an exact discrete model of one lost packet. TCP
  delivers nothing after the hole until the retransmit lands, while UDP
  delivers everything else on time and flags the gap. `ab_arbitrate` merges
  A/B feeds by sequence number.

Say it out loud
---------------
"Market data is UDP multicast: one send reaches everyone fairly, a loss
creates a gap that sequence numbers detect, and A/B arbitration plus snapshot
or retransmit repairs it without stalling later updates. Orders go over TCP
because they must arrive exactly once and in order, and I disable Nagle."

Checkpoint
----------
Q: Packet 3 of 10 is lost and recovered after 2 ms. Under TCP, when can the
   app process packet 4?
A: Only after the retransmitted packet 3 arrives, at least 2 ms late. Every
   packet behind the hole waits (head-of-line blocking).
"""

from __future__ import annotations


def delivery_times(n: int, lost: set[int], interval_us: float, recover_us: float,
                   protocol: str) -> dict[int, float | None]:
    """Time each sequence number reaches the application (None = gap, UDP)."""
    arrival = {s: s * interval_us for s in range(1, n + 1)}
    if protocol == "UDP":
        return {s: (None if s in lost else t) for s, t in arrival.items()}
    out, ready_at = {}, 0.0
    for s in range(1, n + 1):
        t = arrival[s] + (recover_us if s in lost else 0)
        ready_at = max(ready_at, t)  # in-order delivery: can't pass a hole
        out[s] = ready_at
    return out


def hol_delay(times_tcp: dict[int, float], interval_us: float) -> float:
    return sum(t - s * interval_us for s, t in times_tcp.items())


def ab_arbitrate(feed_a: list[tuple[int, float]], feed_b: list[tuple[int, float]]):
    """Merge (seq, arrival) from two lines; keep the first copy of each seq."""
    best: dict[int, tuple[float, str]] = {}
    for line, feed in (("A", feed_a), ("B", feed_b)):
        for seq, t in feed:
            if seq not in best or t < best[seq][0]:
                best[seq] = (t, line)
    expected = range(1, max(best) + 1) if best else range(0)
    gaps = [s for s in expected if s not in best]
    return {s: best[s][1] for s in sorted(best)}, gaps


def main() -> None:
    tcp = delivery_times(10, {3}, 10, 2000, "TCP")
    udp = delivery_times(10, {3}, 10, 2000, "UDP")
    print("TCP delivery (us):", {k: round(v) for k, v in tcp.items()})
    print("UDP delivery (us):", udp)
    print(f"total extra latency from HOL blocking: {hol_delay(tcp, 10):,.0f} us across 8 packets")
    a = [(1, 5.0), (2, 15.0), (4, 35.0)]  # A lost 3
    b = [(1, 6.0), (3, 26.0), (4, 34.0)]  # B lost 2
    print("A/B arbitration (seq -> line), gaps:", ab_arbitrate(a, b))


def check() -> None:
    tcp = delivery_times(10, {3}, 10, 2000, "TCP")
    assert tcp[2] == 20 and tcp[3] == tcp[4] == tcp[10] == 2030
    udp = delivery_times(10, {3}, 10, 2000, "UDP")
    assert udp[3] is None and udp[4] == 40
    winners, gaps = ab_arbitrate([(1, 5.0), (2, 15.0), (4, 35.0)], [(1, 6.0), (3, 26.0), (4, 34.0)])
    assert winners == {1: "A", 2: "A", 3: "B", 4: "B"} and gaps == []
    _, gaps = ab_arbitrate([(1, 1.0), (4, 2.0)], [(1, 1.5)])
    assert gaps == [2, 3]


if __name__ == "__main__":
    main()
