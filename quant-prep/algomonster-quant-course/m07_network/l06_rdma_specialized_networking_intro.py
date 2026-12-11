"""RDMA and Specialized Networking Intro.

Source: https://algo.monster/courses/quant/quant_rdma_specialized_networking_intro
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"What is RDMA, where would a trading firm use it, and what other specialized
networking (FPGAs, microwave) matters for latency?"

Model
-----
* **RDMA** (Remote Direct Memory Access): the NIC reads or writes a
  *remote* machine's registered memory without involving the remote CPU or
  either kernel on the data path.
    - Transports: **InfiniBand** (native), **RoCE v2** (RDMA over UDP/IP
      Ethernet, which needs a lossless network: PFC/ECN), and iWARP.
    - Verbs: memory registration (pin and map pages, get keys), **queue
      pairs** (send/receive queues), completion queues polled from user space.
    - **Two-sided** (SEND/RECV: the receiver posts buffers and gets a
      completion) vs **one-sided** (RDMA WRITE/READ: the remote CPU isn't
      involved at all; atomics too). One-sided writes into a remote ring plus
      a polled sequence number is the fastest cross-host handoff, about 1-2 us
      round trip.
    - Uses: replicating state to a hot standby, distributing risk positions,
      storage (NVMe-oF), ML clusters. Not usually exchange connectivity
      (exchanges speak TCP/UDP).
* **FPGA / SmartNICs**: logic on the NIC parses the feed and fires orders in
  hardware. Tick-to-trade is tens to hundreds of ns, with software setting
  the parameters (prices and triggers). The trade-off is development cost and
  flexibility.
* **Physical layer**: speed of light in fiber ≈ c/1.47 (≈ 4.9 us/km), in air
  ≈ c (≈ 3.34 us/km). Chicago (CME Aurora) to New Jersey (NY4/Carteret) is
  ~1,180 km great-circle: about 5.8 ms one-way in straight fiber (more in real
  routes) vs ~3.9-4 ms over **microwave** or millimeter-wave links (weather
  sensitive, low bandwidth). Hollow-core fiber narrows the gap. At this level
  geography dominates software.
* **Co-location**: servers in the exchange's data centre, with equal-length
  cross-connects so every member gets the same latency. Within the colo,
  switch hops (cut-through switches at ~100-300 ns, Layer 1 switches at
  ~5 ns) and cable length matter.

C++ -> Python
-------------
* `pyverbs` (rdma-core's Python binding) exists for tooling and tests. Python
  isn't on these data paths, but **latency budgeting and venue/route analysis
  is Python work**. `propagation_us` and `rdma_vs_tcp_rtt` below are the
  back-of-envelope models you'd present.

Say it out loud
---------------
"RDMA lets the NIC write directly into registered remote memory, with no
remote CPU or kernel on the path. One-sided writes into a remote ring give
~1-2 us cross-host handoffs, so we'd use it for state replication, not
exchange links. Below that, FPGAs do tick-to-trade in hundreds of ns, and
between cities physics wins: microwave beats fiber by ~30% because light in
glass travels at about c/1.47."

Checkpoint
----------
Q: Why does microwave beat fiber between Chicago and New Jersey despite
   lower bandwidth?
A: Light in fiber travels at ~c/1.47 and fiber routes aren't straight.
   Microwave goes near c along near-great-circle paths, which saves about
   2 ms one way, worth more than bandwidth for small latency-critical
   messages.
"""

from __future__ import annotations

C_KM_PER_US = 0.299_792_458  # km per microsecond in vacuum
FIBER_INDEX = 1.47


def propagation_us(km: float, medium: str = "fiber", route_factor: float = 1.0) -> float:
    speed = C_KM_PER_US / (FIBER_INDEX if medium == "fiber" else 1.0003)
    return km * route_factor / speed


ROUND_TRIP_US = {  # indicative same-rack RTT for a small message
    "TCP kernel sockets": 20.0,
    "TCP with kernel bypass (Onload)": 4.0,
    "RDMA two-sided SEND/RECV": 2.5,
    "RDMA one-sided WRITE + poll": 1.5,
}


def rdma_vs_tcp_rtt() -> list[tuple[str, float]]:
    return sorted(ROUND_TRIP_US.items(), key=lambda kv: kv[1])


def main() -> None:
    km = 1180
    f, m = propagation_us(km, "fiber", 1.1), propagation_us(km, "microwave", 1.01)
    print(f"Chicago-NJ {km} km: fiber (route x1.1) {f / 1e3:.2f} ms vs microwave {m / 1e3:.2f} ms one-way; saves {(f - m) / 1e3:.2f} ms")
    print(f"100 m cross-connect in fiber: {propagation_us(0.1) * 1e3:.0f} ns")
    for name, us in rdma_vs_tcp_rtt():
        print(f"  {name:>34}: ~{us} us RTT")


def check() -> None:
    assert abs(propagation_us(1.0) - 4.903) < 0.01  # ≈4.9 us per km in fiber
    assert abs(propagation_us(1.0, "air") - 3.337) < 0.01
    assert 3.8e3 < propagation_us(1180, "air") < 4.0e3
    assert rdma_vs_tcp_rtt()[0][0].startswith("RDMA one-sided")


if __name__ == "__main__":
    main()
