"""Profiling the Hot Path.

Source: https://algo.monster/courses/quant/quant_profiling_hot_path_method
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Tick-to-trade regressed 30% after last week's release. Walk me through how
you find the cause. Not 'I'd use a profiler', the actual method."

Model: the method
-----------------
1. **Reproduce and quantify**: same build, same replayed market data (pcap),
   same machine config. Get a baseline distribution (p50/p99) for the old and
   new builds, interleaved runs. No reproduction means no investigation.
2. **Bisect what changed**: release diff, config, kernel, BIOS, NIC firmware,
   data (market regime). `git bisect` with the replay benchmark as the test
   is often faster than profiling.
3. **Profile the right thing**:
    - **sampling** profilers (`perf record -g`, VTune, py-spy) have low
      overhead and are statistically right for where *CPU* time goes;
    - **instrumentation** (tracepoints, manual timestamps at stage
      boundaries) for per-event latency and rare tails, which sampling
      averages away;
    - **off-CPU** analysis (`perf sched`, `offcputime` / eBPF) for time spent
      *blocked* (locks, I/O, page faults). A latency problem is often off-CPU;
    - visualize with **flame graphs** (width = samples). Diff flame graphs
      between builds.
4. **Form a mechanism hypothesis**: a new allocation, a lost inline, a
   cache-line split, an extra branch, a lock. Predict which **counter** moves
   (lesson 8.3).
5. **Change one thing, re-measure the distribution**, confirm the counter
   moved as predicted. Keep a log of hypotheses and results.
6. **Prevent recurrence**: a latency benchmark in CI on replay data with
   thresholds on p99, plus allocation and syscall counters asserted to be zero
   on the hot path.
* Tooling pitfalls: frame pointers (`-fno-omit-frame-pointer`) or DWARF/LBR
  unwinding for usable stacks, symbols for inlined functions, and profiling
  an optimized build (not debug), pinned, on the production CPU model.

C++ -> Python
-------------
* **cProfile** is deterministic instrumentation. Its overhead distorts
  short-function-heavy code, but it's good for call counts and cumulative
  time. `pstats` sorts them. **py-spy** samples a live process without
  changes (`py-spy top`, `record -o flame.svg`, `--gil`, `--idle`).
  **Scalene** separates Python/native/system time and memory.
  **line_profiler** times per line.
* **Python 3.12 supports Linux `perf` natively**: `python -X perf` (or
  `PYTHONPERFSUPPORT=1`) emits perf maps, so `perf record` shows Python
  function names interleaved with C frames.
* `profile_pipeline` below profiles a toy tick pipeline with cProfile and
  extracts the top function by self time. It's the script form of step 3.

Say it out loud
---------------
"Reproduce on replayed data with interleaved A/B runs, bisect the change set,
then sample-profile CPU, instrument stage latencies and check off-CPU time.
Form a mechanism hypothesis with a counter prediction, change one thing,
re-measure the distribution, and lock it in with a CI latency gate."

Checkpoint
----------
Q: The sampling profile of old and new builds looks identical, but p99 is
   worse. What next?
A: The regression is in the tail or off-CPU, which sampling CPU profiles
   average away or miss. Instrument per-event stage timestamps, look at
   off-CPU (blocking, page faults, context switches), and compare
   distributions per stage.
"""

from __future__ import annotations

import cProfile
import io
import pstats


def decode(n: int) -> list[tuple[int, int]]:
    return [(19_000 + i % 50, 1 + i % 7) for i in range(n)]


def slow_signal(ticks: list[tuple[int, int]]) -> float:
    s = 0.0
    for i in range(len(ticks)):
        window = ticks[max(0, i - 50):i + 1]  # O(window) copy per tick: the planted regression
        s += sum(p * q for p, q in window) / sum(q for _, q in window)
    return s


def send(n: int) -> int:
    return sum(range(n))


def pipeline(n: int = 5_000) -> float:
    ticks = decode(n)
    sig = slow_signal(ticks)
    send(n)
    return sig


def profile_pipeline(n: int = 5_000) -> tuple[str, str]:
    """(our hottest function by cumulative time, excluding the root; report head)."""
    prof = cProfile.Profile()
    prof.enable()
    pipeline(n)
    prof.disable()
    stats = pstats.Stats(prof)
    ours = {k: v for k, v in stats.stats.items() if k[0] == __file__}  # (file, line, name) -> (cc, nc, tt, ct, callers)
    top = max(ours.items(), key=lambda kv: kv[1][3] if kv[0][2] != "pipeline" else -1)  # cumulative, excluding the root
    buf = io.StringIO()
    pstats.Stats(prof, stream=buf).sort_stats("tottime").print_stats(5)
    return top[0][2], buf.getvalue()


def main() -> None:
    name, report = profile_pipeline()
    print("hottest function (cumulative, below the root):", name)
    print("\n".join(line for line in report.splitlines() if line.strip())[:1500])


def check() -> None:
    name, _ = profile_pipeline(2_000)
    assert name == "slow_signal"  # the planted regression


if __name__ == "__main__":
    main()
