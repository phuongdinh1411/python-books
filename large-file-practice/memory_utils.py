"""
memory_utils.py — Three tiers of profiling, from coarse to precise.

  Tier 1 — What (memory): track_memory / @profile_memory
            Tells you HOW MUCH memory a block used and when it peaked.
            Tools: tracemalloc (Python heap) + psutil (OS RSS)

  Tier 2 — Where (CPU): profile_cpu / @profile_cpu
            Tells you WHICH FUNCTION is consuming the time.
            Tool: cProfile (call graph, counts, cumulative time)

  Tier 3 — Which line (CPU): line_profile / @line_profile
            Tells you WHICH LINE inside the function is the bottleneck.
            Tool: line_profiler (per-line timing)

  Bonus   — Compare two approaches: timeit_compare
            Tells you which of two snippets is faster and by how much.
            Tool: timeit

Diagnostic workflow:
  1. track_memory   → "is memory the problem, or is it time?"
  2. profile_cpu    → "which function takes the most time?"
  3. line_profile   → "which line inside that function?"
  4. timeit_compare → "is my fix actually faster?"
"""

import cProfile
import io
import os
import pstats
import timeit
import tracemalloc
from contextlib import contextmanager
from functools import wraps
from time import perf_counter

import psutil

_PROCESS = psutil.Process(os.getpid())


# ═══════════════════════════════════════════════════════════
# TIER 1 — MEMORY:  track_memory / @profile_memory
# ═══════════════════════════════════════════════════════════
#
# Two complementary metrics:
#
#   RSS (psutil)
#     Resident Set Size — how many bytes of physical RAM the OS has
#     allocated to this process right now.
#     Includes everything: Python objects, numpy/pandas C buffers,
#     loaded shared libraries, mmap regions.
#     → "What does this process actually cost the machine?"
#
#   Traced (tracemalloc)
#     Counts only Python-level memory.alloc() calls.
#     Misses: numpy/pandas C buffers, C extension allocations.
#     But gives you the HIGH-WATER MARK and can be used to find
#     which Python line/file caused the allocation.
#     → "Which Python code is responsible?"
#
#   Use both: RSS for the real total, tracemalloc to find the culprit.

def _rss_mb() -> float:
    return _PROCESS.memory_info().rss / 1024 / 1024


def _print_memory_stats(label: str, mem_before: float, elapsed: float) -> None:
    mem_after        = _rss_mb()
    current, peak    = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"\n{'─' * 56}")
    print(f"  [{label}]")
    print(f"  Elapsed          : {elapsed:>8.2f} s")
    print(f"  RSS before       : {mem_before:>8.1f} MB")
    print(f"  RSS after        : {mem_after:>8.1f} MB")
    print(f"  RSS delta        : {mem_after - mem_before:>+8.1f} MB   ← OS total (incl. C buffers)")
    print(f"  Traced current   : {current / 1e6:>8.1f} MB   ← Python heap now")
    print(f"  Traced peak      : {peak / 1e6:>8.1f} MB   ← Python heap high-water mark")
    print(f"{'─' * 56}\n")


@contextmanager
def track_memory(label: str = "block"):
    """
    Context manager — wraps a block and prints RSS + tracemalloc stats.

    Usage:
        with track_memory("my operation"):
            do_work()
    """
    tracemalloc.start()
    mem_before = _rss_mb()
    t0 = perf_counter()
    try:
        yield
    finally:
        _print_memory_stats(label, mem_before, perf_counter() - t0)


def profile_memory(label: str | None = None):
    """
    Decorator — same as track_memory but wraps a whole function.

    Usage:
        @profile_memory("load csv")
        def load():
            ...
    """
    def decorator(fn):
        lbl = label or fn.__name__

        @wraps(fn)
        def wrapper(*args, **kwargs):
            with track_memory(lbl):
                return fn(*args, **kwargs)

        return wrapper
    return decorator


# ═══════════════════════════════════════════════════════════
# TIER 2 — CPU / CALL GRAPH:  profile_cpu / @profile_cpu
# ═══════════════════════════════════════════════════════════
#
# cProfile instruments every function call.
# After the block it prints a table sorted by cumulative time:
#
#   ncalls  tottime  percall  cumtime  percall  filename:lineno(function)
#      300    0.002    0.000    0.812    0.003  readers.py:45(chunked_reader)
#        1    0.001    0.001    0.810    0.810  transforms.py:88(update_python)
#
# Columns:
#   ncalls   — how many times the function was called
#   tottime  — time spent INSIDE the function (excluding callees)
#   cumtime  — total time INCLUDING all functions it called
#
# Start here when you know something is slow but don't know where.
# The function at the top of the cumtime column is your first suspect.

@contextmanager
def profile_cpu(label: str = "block", top_n: int = 15, sort_by: str = "cumulative"):
    """
    Context manager — runs cProfile over a block and prints the top N
    functions by cumulative time.

    Usage:
        with profile_cpu("aggregation", top_n=10):
            agg.update_python(chunk)

    sort_by options: "cumulative", "tottime", "ncalls", "pcalls"
    """
    pr = cProfile.Profile()
    pr.enable()
    try:
        yield
    finally:
        pr.disable()
        buf = io.StringIO()
        ps  = pstats.Stats(pr, stream=buf).sort_stats(sort_by)
        ps.print_stats(top_n)
        print(f"\n{'─' * 56}")
        print(f"  [cProfile: {label}]  top {top_n} by {sort_by}")
        print('─' * 56)
        # strip the absolute path prefix from filenames for readability
        output = buf.getvalue()
        cwd    = os.getcwd() + "/"
        print(output.replace(cwd, ""))
        print('─' * 56)


def profile_cpu_dec(label: str | None = None, top_n: int = 15):
    """
    Decorator form of profile_cpu.

    Usage:
        @profile_cpu_dec("my function")
        def heavy():
            ...
    """
    def decorator(fn):
        lbl = label or fn.__name__

        @wraps(fn)
        def wrapper(*args, **kwargs):
            with profile_cpu(lbl, top_n=top_n):
                return fn(*args, **kwargs)

        return wrapper
    return decorator


# ═══════════════════════════════════════════════════════════
# TIER 3 — PER-LINE CPU:  line_profile / @line_profile
# ═══════════════════════════════════════════════════════════
#
# cProfile shows you WHICH FUNCTION is slow.
# line_profiler shows you WHICH LINE inside the function.
#
# Output format:
#   Line #   Hits    Time   Per Hit  % Time  Line Contents
#   ──────────────────────────────────────────────────────
#       88   3000   810.2     0.27    68.3   revenue = float(row["amount"]) * ...
#       89   3000   374.1     0.12    31.5   self.totals[cat][0] += revenue
#
# "% Time" is the most useful column — it shows what fraction of the
# function's total time each line consumes.

@contextmanager
def line_profile(fn, label: str | None = None):
    """
    Context manager — profiles a specific function line-by-line.

    The function must be passed explicitly because line_profiler needs to
    inject instrumentation before the code runs.

    Usage:
        from transforms import RevenueAggregator
        agg = RevenueAggregator()

        with line_profile(agg.update_python, "update_python"):
            for chunk in chunked_reader(path, 50_000):
                agg.update_python(chunk)

    Note: the function called inside the with block must be the SAME
    object passed as fn — line_profiler wraps that exact object.
    """
    try:
        from line_profiler import LineProfiler
    except ImportError:
        print("line_profiler not installed — run:  uv add line-profiler")
        yield
        return

    lp  = LineProfiler()
    lp.add_function(fn)
    lp.enable_by_count()
    try:
        yield
    finally:
        lp.disable_by_count()
        lbl = label or getattr(fn, "__name__", str(fn))
        print(f"\n{'─' * 56}")
        print(f"  [line_profiler: {lbl}]")
        print('─' * 56)
        lp.print_stats(output_unit=1e-3)   # times in milliseconds
        print('─' * 56)


def profile_lines(label: str | None = None):
    """
    Decorator form of line_profile.

    Usage:
        @profile_lines("update_python")
        def update_python(self, chunk):
            ...
    """
    def decorator(fn):
        lbl = label or fn.__name__

        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                from line_profiler import LineProfiler
            except ImportError:
                return fn(*args, **kwargs)

            lp = LineProfiler()
            lp.add_function(fn)
            result = lp(fn)(*args, **kwargs)
            print(f"\n{'─' * 56}")
            print(f"  [line_profiler: {lbl}]")
            print('─' * 56)
            lp.print_stats(output_unit=1e-3)
            print('─' * 56)
            return result

        return wrapper
    return decorator


# ═══════════════════════════════════════════════════════════
# BONUS — MICRO-BENCHMARK:  timeit_compare
# ═══════════════════════════════════════════════════════════
#
# Use this after you have a fix to verify it is actually faster.
# timeit runs the callable N times and reports mean ± stddev.
#
# Why timeit and not time.perf_counter()?
#   timeit disables garbage collection between runs (consistent timing),
#   warms up the CPU cache (first run is slower), and reports statistics
#   over many runs rather than a single noisy measurement.

def timeit_compare(
    cases: dict[str, callable],
    number: int = 5,
    unit: str = "ms",
) -> None:
    """
    Time multiple callables and print a comparison table.

    Args:
        cases:  dict mapping label → zero-argument callable
        number: how many times to run each callable
        unit:   "ms" (milliseconds) or "s" (seconds)

    Usage:
        timeit_compare({
            "pure python": lambda: agg_py.update_python(chunk),
            "numpy":       lambda: agg_np.update_numpy(chunk),
            "pandas":      lambda: agg_pd.update_pandas(df_chunk),
        }, number=20)
    """
    divisor = 1_000 if unit == "ms" else 1
    suffix  = "ms" if unit == "ms" else "s"

    results: dict[str, tuple[float, float]] = {}
    for label, fn in cases.items():
        times = timeit.repeat(fn, number=number, repeat=5)
        per_call = [t / number * divisor for t in times]
        results[label] = (sum(per_call) / len(per_call), min(per_call))

    # rank by mean time
    ranked  = sorted(results.items(), key=lambda x: x[1][0])
    fastest = ranked[0][1][0]

    print(f"\n{'─' * 60}")
    print(f"  timeit_compare  ({number} runs × 5 repeats, unit={suffix})")
    print(f"  {'Label':<28}  {'Mean':>8}  {'Best':>8}  {'vs fastest':>10}")
    print(f"  {'─'*28}  {'─'*8}  {'─'*8}  {'─'*10}")
    for label, (mean, best) in ranked:
        ratio = f"{mean / fastest:.1f}×" if mean > fastest * 1.01 else "fastest"
        print(f"  {label:<28}  {mean:>7.2f}{suffix}  {best:>7.2f}{suffix}  {ratio:>10}")
    print(f"{'─' * 60}\n")
