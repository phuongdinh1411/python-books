"""Benchmarking Without Lying to Yourself.

Source: https://algo.monster/courses/quant/quant_benchmarking_without_lying
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Your benchmark says the new parser is 3x faster. Why should I believe you?"

Model: the ways a benchmark lies
--------------------------------
1. **The work was deleted.** If the result is unused, the optimizer removes
   the loop, and constants fold. Fix: `benchmark::DoNotOptimize(x)` /
   `ClobberMemory()`, or feed inputs the compiler can't see at build time.
2. **Cold vs warm.** First-touch page faults, cold caches and i-cache, lazy
   symbol binding, and (for JITs) tier-up. Warm up, and decide which state
   production runs in. Often that's *cold* for a rare event.
3. **The machine moved.** Turbo or frequency scaling, thermal throttling, SMT
   siblings, noisy neighbours, IRQs on the core. Pin cores, fix frequency,
   isolate CPUs, and run repeats.
4. **The timer is too coarse or too costly.** `clock_gettime` costs about
   20 ns; `rdtsc` is cheaper but needs care (an invariant TSC, serialization
   with `lfence`/`rdtscp`). Time batches, not single operations, and
   subtract the empty-loop cost.
5. **The wrong statistic.** A mean hides the tail. Report min (a capability
   bound), median (typical) and p99/p99.9 (what traders feel), with run-to-run
   spread.
6. **The wrong input.** Synthetic data that is too regular gets perfect branch
   prediction and fits in L1. Replay captured production data (pcap/ITCH).
7. **Coordinated omission.** A closed-loop load generator waits for slow
   responses, so it never records the requests that would have queued behind
   them (Module 8 covers this).
8. **There's no comparison.** Report A/B on the same box in interleaved runs,
   with a confidence interval on the difference, not two numbers from two days.

Python-specific lies
--------------------
* **Laziness**: `map(...)` and `(x for x in data)` do nothing until consumed.
  Timing their creation measures nothing (`lazy_lie` shows this). Consume
  with `collections.deque(it, maxlen=0)` or `sum`.
* **`timeit` disables the GC** by default, which hides allocation-heavy code's
  GC passes (`setup="gc.enable()"`).
* **Specialization warm-up**: CPython 3.11+ rewrites bytecode after a few
  executions, so the first calls are slower.
* `min` from `timeit.repeat` is the right capability number. `pyperf` adds
  calibration, multiple processes and system tuning (`pyperf system tune`).

Say it out loud
---------------
"I keep the result alive so it can't be optimized away, warm up and pin the
core, replay realistic data, report median and p99 over repeated interleaved
runs with a confidence interval on the A/B difference, and confirm with
counters (instructions, cache misses) that the mechanism I claim is the one
that moved."

Checkpoint
----------
Q: A loop computing `sum += price * qty` over a vector benchmarks at 0 ns per
   element. What happened?
A: `sum` was never used, so the compiler deleted the loop (or computed it at
   compile time from constant inputs). Make the result observable with
   DoNotOptimize and feed inputs at runtime.
"""

from __future__ import annotations

import gc
import random
import statistics
import time
from dataclasses import dataclass


@dataclass
class Result:
    min_ns: float
    median_ns: float
    p99_ns: float


def bench(fn, *, inner: int = 1000, repeats: int = 30, warmup: int = 3, keep_gc: bool = True) -> Result:
    """Per-call ns: warm up, time batches, subtract empty-loop overhead."""
    def batch(f) -> float:
        t0 = time.perf_counter_ns()
        for _ in range(inner):
            f()
        return (time.perf_counter_ns() - t0) / inner

    noop = lambda: None  # noqa: E731
    was = gc.isenabled()
    (gc.enable if keep_gc else gc.disable)()
    try:
        for _ in range(warmup):
            batch(fn)
        overhead = min(batch(noop) for _ in range(5))
        samples = sorted(max(0.0, batch(fn) - overhead) for _ in range(repeats))
    finally:
        (gc.enable if was else gc.disable)()
    return Result(samples[0], statistics.median(samples), samples[min(len(samples) - 1, int(0.99 * len(samples)))])


def lazy_lie(n: int) -> tuple[float, float]:
    """(ns to create the generator, ns to actually consume it)."""
    data = list(range(n))
    t0 = time.perf_counter_ns()
    gen = (x * 2 for x in data)  # nothing computed yet
    t1 = time.perf_counter_ns()
    total = sum(gen)
    t2 = time.perf_counter_ns()
    assert total == n * (n - 1)
    return t1 - t0, t2 - t1


def bootstrap_ci(a: list[float], b: list[float], iters: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% CI of median(b) - median(a). If it excludes 0, the change is real."""
    rng = random.Random(seed)
    diffs = sorted(
        statistics.median(rng.choices(b, k=len(b))) - statistics.median(rng.choices(a, k=len(a)))
        for _ in range(iters)
    )
    return diffs[int(0.025 * iters)], diffs[int(0.975 * iters)]


def main() -> None:
    for n in (1_000, 1_000_000):
        make, consume = lazy_lie(n)
        print(f"n={n:>9,}: 'timed' generator {make:>7,} ns   real work {consume:>12,} ns")
    data = list(range(1000))
    for name, fn in (("sum(list)", lambda: sum(data)), ("sorted(list)", lambda: sorted(data))):
        r = bench(fn, inner=200)
        print(f"{name:>12}: min {r.min_ns / 1e3:6.1f} us  median {r.median_ns / 1e3:6.1f} us  p99 {r.p99_ns / 1e3:6.1f} us")
    rng = random.Random(1)
    a = [100 + rng.gauss(0, 5) for _ in range(40)]
    b = [90 + rng.gauss(0, 5) for _ in range(40)]
    print("95%% CI of median change: (%.1f, %.1f) ns" % bootstrap_ci(a, b))


def check() -> None:
    small, _ = lazy_lie(1_000)
    big, work = lazy_lie(200_000)
    assert work > 50 * big  # creating the generator is not the work
    rng = random.Random(2)
    same = [rng.gauss(0, 1) for _ in range(50)]
    lo, hi = bootstrap_ci(same, [x + 10 for x in same])
    assert 8 < lo < hi < 12
    r = bench(lambda: sum(range(100)), inner=50, repeats=5)
    assert 0 <= r.min_ns <= r.median_ns <= r.p99_ns


if __name__ == "__main__":
    main()
