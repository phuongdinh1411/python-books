"""
run_all.py — Demo script: runs all techniques in sequence, prints memory + timing.

Run:  python run_all.py
"""

import sys
from pathlib import Path

from memory_utils import track_memory, profile_cpu, line_profile, timeit_compare
from readers import chunked_reader, compare_dtypes, generator_reader, pandas_chunked
from transforms import RevenueAggregator, build_pipeline, compare_storage
from pipeline import producer_consumer
from mmap_reader import mmap_parallel_csv, write_binary, compare_csv_vs_binary

DATA_FILE = "data/sales.csv"


def check_data():
    if not Path(DATA_FILE).exists():
        print("Data file not found. Generating it now...")
        from generate_data import generate_large_csv
        generate_large_csv(DATA_FILE, num_rows=3_000_000)


# ══════════════════════════════════════════════════
# SECTION 1 — Readers
# ══════════════════════════════════════════════════

def demo_naive():
    print("\n── 1a. Naive reader (loads ALL rows) ──")
    with track_memory("naive_reader"):
        rows = []
        with open(DATA_FILE) as f:
            import csv
            rows = list(csv.DictReader(f))
        print(f"  Loaded {len(rows):,} rows")
    del rows   # free memory before next demo


def demo_generator():
    print("\n── 1b. Generator reader (one row at a time) ──")
    count = 0
    with track_memory("generator_reader"):
        for _ in generator_reader(DATA_FILE):
            count += 1
    print(f"  Iterated {count:,} rows")


def demo_chunked():
    print("\n── 1c. Chunked reader (10 000 rows/chunk) ──")
    total = 0
    with track_memory("chunked_reader"):
        for chunk in chunked_reader(DATA_FILE, chunk_size=10_000):
            total += len(chunk)
    print(f"  Processed {total:,} rows")


def demo_pandas_chunked():
    print("\n── 1d. Pandas chunked reader with dtype optimisation ──")
    compare_dtypes(DATA_FILE, sample_rows=200_000)

    total = 0
    with track_memory("pandas_chunked"):
        for df in pandas_chunked(DATA_FILE, chunk_size=100_000):
            total += len(df)
    print(f"  Processed {total:,} rows")


# ══════════════════════════════════════════════════
# SECTION 2 — Transforms
# ══════════════════════════════════════════════════

def demo_inflight_pipeline():
    print("\n── 2a. In-flight generator pipeline ──")
    count = 0
    total_revenue = 0.0
    with track_memory("in_flight_pipeline"):
        for processed_row in build_pipeline(generator_reader(DATA_FILE)):
            count += 1
            total_revenue += processed_row["revenue"]
    print(f"  High-value rows : {count:,}")
    print(f"  Total revenue   : ${total_revenue:,.2f}")


def demo_aggregation_python():
    print("\n── 2b. Aggregation — pure Python ──")
    agg = RevenueAggregator()
    with track_memory("aggregation_python"):
        for chunk in chunked_reader(DATA_FILE, chunk_size=50_000):
            agg.update_python(chunk)
    print(agg.result().to_string(index=False))


def demo_aggregation_numpy():
    print("\n── 2c. Aggregation — numpy vectorised ──")
    agg = RevenueAggregator()
    with track_memory("aggregation_numpy"):
        for chunk in chunked_reader(DATA_FILE, chunk_size=50_000):
            agg.update_numpy(chunk)
    print(agg.result().to_string(index=False))


def demo_aggregation_pandas():
    print("\n── 2d. Aggregation — pandas groupby ──")
    agg = RevenueAggregator()
    with track_memory("aggregation_pandas"):
        for df in pandas_chunked(DATA_FILE, chunk_size=100_000):
            agg.update_pandas(df)
    print(agg.result().to_string(index=False))


# ══════════════════════════════════════════════════
# SECTION 3 — Storage comparison
# ══════════════════════════════════════════════════

def demo_storage():
    print("\n── 3. Storage: list vs array.array vs numpy ──")
    compare_storage(n=1_000_000)


# ══════════════════════════════════════════════════
# SECTION 4 — Concurrent pipeline
# ══════════════════════════════════════════════════

def demo_concurrent_pipeline():
    print("\n── 4. Producer–Consumer concurrent pipeline (4 workers) ──")
    with track_memory("producer_consumer"):
        result = producer_consumer(DATA_FILE, num_workers=4, chunk_size=100_000)
    print(result.to_string(index=False))


# ══════════════════════════════════════════════════
# SECTION 5 — mmap + memoryview
# ══════════════════════════════════════════════════

def demo_mmap_parallel():
    print("\n── 5a. mmap parallel CSV reader (4 workers, each owns a byte range) ──")
    with track_memory("mmap_parallel_csv"):
        result = mmap_parallel_csv(DATA_FILE, num_workers=4)
    print(result.to_string(index=False))


def demo_binary_format():
    print("\n── 5b. Binary format: array.array write → mmap + memoryview.cast() read ──")
    write_binary(DATA_FILE)
    compare_csv_vs_binary(DATA_FILE)


# ══════════════════════════════════════════════════
# SECTION 6 — Profiling
# ══════════════════════════════════════════════════

def demo_profiling_memory():
    """Tier 1 — you already know this from every earlier exercise.
    Shown here side-by-side with the other tiers for comparison."""
    print("\n── 6a. Tier 1: track_memory (RSS + tracemalloc) ──")
    agg = RevenueAggregator()
    with track_memory("update_python  50k chunk"):
        for chunk in chunked_reader(DATA_FILE, chunk_size=50_000):
            agg.update_python(chunk)


def demo_profiling_cpu():
    """Tier 2 — cProfile: which function is slow?"""
    print("\n── 6b. Tier 2: cProfile (call graph, cumulative time) ──")
    agg = RevenueAggregator()
    with profile_cpu("update_python full file", top_n=12):
        for chunk in chunked_reader(DATA_FILE, chunk_size=50_000):
            agg.update_python(chunk)


def demo_profiling_lines():
    """Tier 3 — line_profiler: which LINE inside the function?"""
    print("\n── 6c. Tier 3: line_profiler (per-line timing) ──")
    agg = RevenueAggregator()
    with line_profile(agg.update_python, "update_python"):
        for chunk in chunked_reader(DATA_FILE, chunk_size=50_000):
            agg.update_python(chunk)


def demo_profiling_timeit():
    """Bonus — timeit: compare all three aggregation approaches head-to-head."""
    print("\n── 6d. Bonus: timeit_compare (which approach is fastest?) ──")
    import pandas as pd
    # pre-load one chunk so timing is pure compute, not I/O
    chunk = next(chunked_reader(DATA_FILE, chunk_size=50_000))
    df    = next(pandas_chunked(DATA_FILE, chunk_size=50_000))

    timeit_compare({
        "update_python  (pure Python)": lambda: RevenueAggregator().update_python(chunk),
        "update_numpy   (vectorised) ": lambda: RevenueAggregator().update_numpy(chunk),
        "update_pandas  (groupby)    ": lambda: RevenueAggregator().update_pandas(df),
    }, number=10, unit="ms")


# ══════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════

DEMOS = {
    "1a": demo_naive,
    "1b": demo_generator,
    "1c": demo_chunked,
    "1d": demo_pandas_chunked,
    "2a": demo_inflight_pipeline,
    "2b": demo_aggregation_python,
    "2c": demo_aggregation_numpy,
    "2d": demo_aggregation_pandas,
    "3":  demo_storage,
    "4":  demo_concurrent_pipeline,
    "5a": demo_mmap_parallel,
    "5b": demo_binary_format,
    "6a": demo_profiling_memory,
    "6b": demo_profiling_cpu,
    "6c": demo_profiling_lines,
    "6d": demo_profiling_timeit,
}

if __name__ == "__main__":
    check_data()

    # allow running a single demo:  python run_all.py 2c
    keys = sys.argv[1:] if len(sys.argv) > 1 else list(DEMOS.keys())

    for key in keys:
        if key in DEMOS:
            DEMOS[key]()
        else:
            print(f"Unknown demo '{key}'. Choose from: {list(DEMOS.keys())}")
