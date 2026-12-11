"""Memory Bottleneck Identification.

Source: https://algo.monster/courses/quant/quant_memory_bottleneck_identification
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"This risk calculation over 2 GB of positions takes 400 ms. Is it compute
bound, latency bound or bandwidth bound, and how do you tell?"

Model
-----
* Three regimes need different fixes:
    1. **Compute bound**: the ALUs are busy (high IPC, high retiring). Use
       fewer instructions or SIMD.
    2. **Memory-latency bound**: dependent or random accesses (pointer
       chasing, hash probes, tree walks). Low IPC, high LLC MPKI, and
       bandwidth used is *far below* the machine's peak. Fix locality and
       restructure for MLP (batch independent lookups), or software-prefetch.
    3. **Memory-bandwidth bound**: streaming large arrays. Bandwidth used is
       near the peak (STREAM-like numbers: ~10-25 GB/s per core, 100+ GB/s per
       socket). Move fewer bytes: narrower types (float32/int32, ticks in
       int32), compression, fuse passes (one pass reading 3 arrays instead
       of 3 passes), keep data in cache by blocking or tiling.
* **The roofline model**: attainable FLOP/s = min(peak FLOP/s,
  arithmetic intensity x peak bandwidth), where **arithmetic intensity** =
  FLOPs / bytes moved from memory. The ridge point (peak FLOPs / peak BW) is
  ~5-15 FLOP/byte on modern CPUs. Code below the ridge is memory bound.
  `daxpy` (`y = a*x + y`: 2 FLOPs per 24 bytes, AI ≈ 0.083) is deeply memory
  bound, and a dense matrix multiply is compute bound.
* How to tell in practice:
    - compute AI on paper from the loop: bytes in + out per element vs FLOPs;
    - measure achieved bandwidth (bytes moved / time) against STREAM on the
      same box. Near peak means bandwidth bound; low with high MPKI means
      latency bound;
    - counters: `perf stat` LLC misses, `uncore` memory controller
      read/write bytes (`perf stat -e uncore_imc/...`), Intel MLC/pcm,
      `likwid-perfctr -g MEM`;
    - a scaling test: double the threads. Bandwidth-bound code stops scaling
      at the socket's bandwidth, while latency-bound code keeps scaling (more
      MLP).
* NUMA: memory allocated on the other socket gets roughly half the bandwidth
  and higher latency. Use first-touch on the consuming node, `numactl
  --membind`, and keep threads and data on the same node.

C++ -> Python
-------------
* NumPy work is usually **bandwidth bound**: each ufunc is one pass over
  memory, so `a*x + y` makes two passes plus a temporary. Fuse with
  `numexpr`, numba, or `np.multiply(a, x, out=tmp); tmp += y`. Shrink dtypes
  (`float32`, `int32`), which halves the bytes.
* `achieved_bandwidth` measures `a.copy()` GB/s to calibrate this machine, and
  `roofline` classifies a kernel from its arithmetic intensity.

Say it out loud
---------------
"I compute arithmetic intensity, place the kernel on the roofline, and
compare achieved bandwidth with STREAM on the same machine. Near peak means
bandwidth bound: move fewer bytes, fuse passes, narrow types. Low bandwidth
with high miss rates means latency bound: improve locality and expose MLP.
Thread scaling and NUMA placement confirm which."

Checkpoint
----------
Q: Your loop computes `sum += a[i] * b[i]` over float64 arrays far larger
   than L3. Compute or memory bound?
A: Memory (bandwidth) bound. 2 FLOPs per 16 bytes is AI = 0.125, far below a
   ridge of ~10. It's capped by DRAM bandwidth, not FLOPs. Narrower types or
   fewer passes help, and more FMA units don't.
"""

from __future__ import annotations

import time


def arithmetic_intensity(flops_per_elem: float, bytes_per_elem: float) -> float:
    return flops_per_elem / bytes_per_elem


def roofline(ai: float, peak_gflops: float, peak_gbs: float) -> tuple[float, str]:
    attainable = min(peak_gflops, ai * peak_gbs)
    ridge = peak_gflops / peak_gbs
    return attainable, ("memory bound" if ai < ridge else "compute bound")


def achieved_bandwidth(n_bytes: int = 256 * 1024 * 1024) -> float:
    import numpy as np

    a = np.ones(n_bytes // 8)
    a.copy()  # warm and fault in
    t0 = time.perf_counter()
    b = a.copy()
    dt = time.perf_counter() - t0
    del b
    return 2 * n_bytes / dt / 1e9  # read + write


KERNELS = {  # flops, bytes per element (float64)
    "copy (a = b)": (0, 16),
    "daxpy (y = a*x + y)": (2, 24),
    "dot (sum a*b)": (2, 16),
    "stencil 5-point (cached rows)": (5, 16),
    "matmul 512 tile (per elem of C)": (2 * 512, 24),
}


def main() -> None:
    peak_gflops, peak_gbs = 200.0, 20.0  # an indicative single core with AVX2 FMA vs DRAM bandwidth
    print(f"ridge point: {peak_gflops / peak_gbs:.1f} FLOP/byte")
    for name, (f, b) in KERNELS.items():
        ai = arithmetic_intensity(f, b)
        att, regime = roofline(ai, peak_gflops, peak_gbs)
        print(f"{name:>32}: AI {ai:7.3f} -> attainable {att:6.1f} GFLOP/s ({regime})")
    try:
        print(f"this machine, numpy copy: {achieved_bandwidth():.1f} GB/s")
    except ImportError:
        pass


def check() -> None:
    assert abs(arithmetic_intensity(2, 24) - 1 / 12) < 1e-12
    assert roofline(0.125, 200, 20) == (2.5, "memory bound")
    assert roofline(50, 200, 20) == (200, "compute bound")
    try:
        assert achieved_bandwidth(32 * 1024 * 1024) > 0.5
    except ImportError:
        pass


if __name__ == "__main__":
    main()
