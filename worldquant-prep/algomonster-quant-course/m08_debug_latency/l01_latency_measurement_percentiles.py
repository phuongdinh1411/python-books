"""Latency Measurement and Percentiles.

Source: https://algo.monster/courses/quant/quant_latency_measurement_percentiles
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Your load test reports p99 = 40 us. The desk says orders sometimes take
5 ms. Who's right, and how should you measure?"

Model
-----
* **Report distributions, not means.** Latency is right-skewed with rare huge
  outliers. Report p50, p90, p99, p99.9, p99.99 and **max** for a fixed
  window, with the count. A mean of 12 us can hide a 5 ms max. Traders feel
  the tail, because the slow order is the one that got picked off.
* **Where you measure** defines the number: wire-to-wire (tap/switch
  timestamps, the truth for tick-to-trade), host-internal (NIC hardware
  timestamp to send), or per stage. State the endpoints every time.
* **Clocks**: monotonic clocks for intervals (`CLOCK_MONOTONIC`,
  `steady_clock`), never wall clock (NTP slews and steps it). TSC (`rdtsc`)
  for ns-cheap reads on invariant-TSC CPUs, with per-core skew in mind across
  machines. **PTP** to sync hosts and NIC clocks for cross-machine latency
  (lesson 10.4).
* **Coordinated omission** (Gil Tene): a closed-loop load generator sends the
  next request only after the previous reply. When the system stalls for 5 ms,
  the generator also stops, so you record *one* slow sample instead of the
  ~5 ms / interval requests that would have queued. The p99 looks great and
  the users don't. Fix: an open-loop (fixed-rate) generator, or correct by
  measuring from the **intended** send time (HdrHistogram's
  `recordValueWithExpectedInterval`). `coordinated_omission` shows both.
* **Storage**: you can't keep every sample at 1M/s. Use **HDR / log-bucketed
  histograms** (fixed relative precision, mergeable across threads and
  hosts), per thread, merged by a reporter thread. `p02_latency_histogram.py`
  in this module builds one, and `p01_sliding_window_percentiles.py` handles
  windowed exact percentiles.
* Percentiles don't average: the mean of per-host p99s isn't the fleet p99.
  Merge histograms instead.

C++ -> Python
-------------
* `time.perf_counter_ns()` (monotonic, highest resolution) for intervals, and
  `time.monotonic_ns()` for timeouts. `time.time_ns()` only for wall-clock
  stamps.
* `statistics.quantiles(data, n=1000)` or `numpy.percentile(..., method=...)`.
  The quantile *definition* differs between libraries (nearest-rank vs
  interpolated), so state it for p99.9 on small samples. `nearest_rank` below
  is the simple, explainable one.
* The **HdrHistogram** Python package implements the C version, including
  coordinated-omission correction.

Say it out loud
---------------
"I report p50 through p99.99 and max over a fixed window with counts,
measured with monotonic clocks at stated endpoints. Load tests are open-loop,
or corrected from the intended send time, to avoid coordinated omission.
Samples go into mergeable HDR histograms per thread, because percentiles can't
be averaged."

Checkpoint
----------
Q: A closed-loop tester sends 1 request every 100 us. One 10 ms stall
   happens in a 10 s test. How many samples should be ≥ 5 ms, versus how many
   the naive tester records?
A: About 50 requests intended during the first half of the stall wait
   ≥ 5 ms, and more while the backlog drains: with 20 us service time the
   model gives 63. The naive tester records exactly 1.
"""

from __future__ import annotations

import math


def nearest_rank(sorted_xs: list[float], p: float) -> float:
    k = max(1, math.ceil(p / 100 * len(sorted_xs)))
    return sorted_xs[k - 1]


def summarize(xs: list[float]) -> dict[str, float]:
    s = sorted(xs)
    out = {f"p{p:g}": nearest_rank(s, p) for p in (50, 90, 99, 99.9)}
    out["max"] = s[-1]
    out["mean"] = sum(s) / len(s)
    return out


def coordinated_omission(duration_us: int = 10_000_000, interval_us: int = 100,
                         service_us: float = 20.0, stall_at_us: int = 5_000_000,
                         stall_us: int = 10_000) -> tuple[list[float], list[float]]:
    """(naive closed-loop samples, corrected samples measured from the intended send time)."""
    naive, corrected = [], []
    t = 0.0  # time the system becomes free
    stall_done = False
    for k in range(duration_us // interval_us):
        intended = k * interval_us
        start = max(intended, t)
        svc = service_us
        if not stall_done and start >= stall_at_us:
            svc += stall_us
            stall_done = True
        t = start + svc
        corrected.append(t - intended)  # what a user arriving on schedule experiences
        naive.append(svc)  # closed loop: timed from when it actually sent
    return naive, corrected


def main() -> None:
    naive, corrected = coordinated_omission()
    print("naive (closed loop):", {k: round(v, 1) for k, v in summarize(naive).items()})
    print("corrected          :", {k: round(v, 1) for k, v in summarize(corrected).items()})
    slow = sum(x >= 5000 for x in corrected)
    print(f"requests that really waited >= 5 ms: {slow} (naive tester saw {sum(x >= 5000 for x in naive)})")


def check() -> None:
    assert nearest_rank(list(range(1, 101)), 99) == 99
    assert nearest_rank([1.0, 2.0], 50) == 1.0
    naive, corrected = coordinated_omission()
    assert sum(x >= 5000 for x in naive) == 1
    assert 55 <= sum(x >= 5000 for x in corrected) <= 70  # ~50 from the stall, more while the backlog drains
    assert summarize(corrected)["p99.9"] > summarize(naive)["p99.9"]


if __name__ == "__main__":
    main()
