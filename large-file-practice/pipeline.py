"""
pipeline.py — Concurrent processing of large files.

Two concurrency models, chosen by workload type:

  ThreadPoolExecutor  (threads)
    ✅ I/O-bound work: reading files, network, DB writes
    ❌ CPU-bound work: Python GIL blocks true parallelism for pure Python

  ProcessPoolExecutor (processes)
    ✅ CPU-bound work: heavy transforms, encoding, compression
    ❌ Has process-spawn overhead + data must be picklable

Pattern used here: Producer–Consumer with a Queue
  ┌──────────┐   chunks    ┌──────────────┐   results    ┌────────────┐
  │ Producer │ ──────────► │ Worker Pool  │ ───────────► │ Aggregator │
  │ (reader) │   Queue     │ (transforms) │   Queue      │ (totals)   │
  └──────────┘             └──────────────┘              └────────────┘

Why a Queue?
  - Decouples reading speed from processing speed
  - Applies natural backpressure (maxsize limits RAM by bounding queued chunks)
"""

import queue
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

import pandas as pd

from memory_utils import track_memory
from readers import chunked_reader, pandas_chunked
from transforms import RevenueAggregator, build_pipeline


# ═══════════════════════════════════════════════════════════
# 1. SIMPLE PARALLEL FILE PROCESSING  (many small files)
# ═══════════════════════════════════════════════════════════

def _process_file_chunk(args: tuple[str, int, int]) -> dict:
    """
    Worker function (must be top-level for pickle-ability in ProcessPool).
    Reads one file, returns partial aggregation result.
    """
    path, start_row, end_row = args
    agg = RevenueAggregator()
    for chunk in chunked_reader(path, chunk_size=50_000):
        agg.update_numpy(chunk)
    return agg.totals


def parallel_files(paths: list[str], max_workers: int = 4) -> pd.DataFrame:
    """
    Process multiple files in parallel using threads (I/O-bound).
    Each file is read + aggregated independently, then merged.
    """
    merged: dict[str, list] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_aggregate_one_file, p): p for p in paths}

        for future in as_completed(futures):
            path   = futures[future]
            totals = future.result()
            print(f"  ✓ {Path(path).name} done")

            # merge partial results
            for cat, vals in totals.items():
                if cat not in merged:
                    merged[cat] = [0.0, 0]
                merged[cat][0] += vals[0]
                merged[cat][1] += vals[1]

    rows = [{"category": cat, "total_revenue": v[0], "row_count": v[1]}
            for cat, v in merged.items()]
    return pd.DataFrame(rows).sort_values("total_revenue", ascending=False)


def _aggregate_one_file(path: str) -> dict:
    agg = RevenueAggregator()
    for chunk in chunked_reader(path, chunk_size=50_000):
        agg.update_numpy(chunk)
    return agg.totals


# ═══════════════════════════════════════════════════════════
# 2. PRODUCER–CONSUMER  (one big file, overlapped I/O + CPU)
# ═══════════════════════════════════════════════════════════

_SENTINEL = None   # signals workers that the queue is exhausted


def _producer(path: str, q: queue.Queue, chunk_size: int) -> None:
    """Reads file in chunks and puts them on the queue."""
    for chunk in pandas_chunked(path, chunk_size=chunk_size):
        q.put(chunk)          # blocks if queue is full → backpressure
    q.put(_SENTINEL)          # signal end-of-stream


def _worker(in_q: queue.Queue, out_q: queue.Queue) -> None:
    """
    Takes a DataFrame chunk, runs aggregation, puts partial result on out_q.
    Runs in a thread (I/O-bound: waiting on queue) but the pandas math
    releases the GIL inside C extensions → effective parallelism.
    """
    while True:
        chunk = in_q.get()
        if chunk is _SENTINEL:
            in_q.put(_SENTINEL)   # re-queue so other workers also stop
            break

        agg = RevenueAggregator()
        agg.update_pandas(chunk)
        out_q.put(agg.totals)


def producer_consumer(
    path: str,
    num_workers: int = 4,
    chunk_size: int = 100_000,
    queue_maxsize: int = 8,         # ← limits RAM: at most 8 chunks in flight
) -> pd.DataFrame:
    """
    Overlaps disk I/O (producer) with CPU work (workers).

    queue_maxsize controls the memory ceiling:
      peak_RAM ≈ queue_maxsize × chunk_size × avg_row_bytes
      e.g.  8 × 100 000 × ~200 B ≈ 160 MB ceiling regardless of file size
    """
    work_q   = queue.Queue(maxsize=queue_maxsize)
    result_q = queue.Queue()

    with ThreadPoolExecutor(max_workers=num_workers + 1) as pool:
        # 1 producer thread
        prod_future = pool.submit(_producer, path, work_q, chunk_size)

        # N worker threads
        worker_futures = [
            pool.submit(_worker, work_q, result_q)
            for _ in range(num_workers)
        ]

        # wait for all workers to finish
        prod_future.result()
        for f in worker_futures:
            f.result()

    # merge all partial results
    merged: dict[str, list] = {}
    while not result_q.empty():
        for cat, vals in result_q.get().items():
            if cat not in merged:
                merged[cat] = [0.0, 0]
            merged[cat][0] += vals[0]
            merged[cat][1] += vals[1]

    rows = [{"category": cat, "total_revenue": v[0], "row_count": v[1],
             "avg_revenue": v[0] / v[1]}
            for cat, v in merged.items()]
    return pd.DataFrame(rows).sort_values("total_revenue", ascending=False)


# ═══════════════════════════════════════════════════════════
# 3. CPU-BOUND: ProcessPoolExecutor
#    Use when transforms are heavy pure-Python (bypasses GIL)
# ═══════════════════════════════════════════════════════════

def _cpu_heavy_transform(chunk_rows: list[dict]) -> list[dict]:
    """Simulate a CPU-heavy per-row transform (top-level for pickling)."""
    result = []
    for r in chunk_rows:
        # e.g. complex feature engineering, encoding, etc.
        revenue = float(r["amount"]) * int(r["quantity"])
        result.append({**r, "revenue": revenue, "revenue_log": revenue ** 0.5})
    return result


def process_pool_example(path: str, max_workers: int = 4) -> int:
    """
    Demonstrates ProcessPoolExecutor for CPU-bound chunk processing.
    Returns total rows processed.
    """
    futures = []
    total_rows = 0

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        for chunk in chunked_reader(path, chunk_size=50_000):
            futures.append(pool.submit(_cpu_heavy_transform, chunk))

        for f in as_completed(futures):
            total_rows += len(f.result())

    return total_rows
