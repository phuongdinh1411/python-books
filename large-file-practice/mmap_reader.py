"""
mmap_reader.py — Two concrete applications of mmap + memoryview in this project.

──────────────────────────────────────────────────────────────────
 First, understand what each tool actually does to memory:

  open() + read()
    OS reads file pages into kernel page cache
    then copies them onto the Python process heap (a bytes object)
    ─────────────────────────────────────────────────────────────
    kernel page cache:  [file bytes]
    process heap:       [file bytes]   ← second copy, Python owns it
    ─────────────────────────────────────────────────────────────
    Two copies of the data in RAM.

  mmap
    OS maps the kernel page cache pages *directly* into the process's
    virtual address space — no copy to the heap.
    Pages are loaded on demand as you access them (demand paging).
    ─────────────────────────────────────────────────────────────
    kernel page cache / process virtual memory: [file bytes]
    ─────────────────────────────────────────────────────────────
    One copy.  Lazy.  Process and kernel share the same physical pages.

  memoryview
    A Python object that holds a pointer into an existing buffer
    (bytes, bytearray, array.array, mmap, numpy array...) — no copy.
    .cast('f') reinterprets the same bytes as a different element type.
    Zero allocation when chained with mmap.
──────────────────────────────────────────────────────────────────

APPLICATION 1 — mmap_parallel_csv()
  Problem:  our producer-consumer pipeline has ONE producer reading
            sequentially.  Workers stall while waiting for chunks.
  Fix:      mmap the whole file, split it into N byte ranges at line
            boundaries, give each worker its own range.  N threads
            read and parse simultaneously — no queue, no coordination.

APPLICATION 2 — write_binary() / compare_csv_vs_binary()
  Problem:  CSV text is slow to parse.  "312.50" is 6 characters of
            text that must be found, copied, and converted to a float.
  Fix:      store the value as 4 raw bytes (float32).  Read back with
            mmap + memoryview.cast('f') — zero parsing, zero allocation.
"""

import array
import csv
import io
import mmap
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

from transforms import RevenueAggregator


# ═══════════════════════════════════════════════════════════
# APPLICATION 1 — Parallel CSV reading
# ═══════════════════════════════════════════════════════════

def _next_line_start(mv: memoryview, pos: int) -> int:
    """
    Scan forward from pos until we find a newline, return the position
    of the first byte of the NEXT line.

    mv[i] on a bytes memoryview returns an int (the raw byte value).
    ord('\\n') == 10, so we look for the integer 10.

    This is index-based access — safe to call from multiple threads
    simultaneously because it does not move any file cursor.
    """
    n = len(mv)
    while pos < n and mv[pos] != 10:   # 10 == ord('\n')
        pos += 1
    return min(pos + 1, n)


def _split_ranges(
    mv: memoryview, header_end: int, n: int
) -> list[tuple[int, int]]:
    """
    Divide [header_end, len(mv)] into n (start, end) byte pairs,
    each boundary snapped forward to the next complete line.

    Without snapping we would split mid-row and csv.DictReader would
    get a partial first line and misparse the rest.
    """
    total  = len(mv) - header_end
    approx = total // n

    bounds = [header_end]
    for i in range(1, n):
        pos = _next_line_start(mv, header_end + i * approx)
        bounds.append(pos)
    bounds.append(len(mv))

    return [(bounds[i], bounds[i + 1]) for i in range(n)]


def _csv_worker(header: bytes, data_mv: memoryview) -> dict:
    """
    Parse one byte-range slice as CSV and return partial aggregation.

    data_mv is a zero-copy memoryview slice of the mmap region.
    bytes(data_mv) makes ONE copy — the minimum unavoidable cost because
    csv.reader needs a text stream, not raw memory.

    What is and isn't zero-copy here:
      ✅  memoryview(mm)        — view of the mmap, no copy
      ✅  mv[start:end]         — slice of the view, no copy
      ❌  bytes(mv[start:end])  — one copy, required by csv.reader
    """
    buf    = io.BytesIO(header + bytes(data_mv))
    reader = csv.DictReader(io.TextIOWrapper(buf, encoding="utf-8"))

    agg   = RevenueAggregator()
    chunk = []
    for row in reader:
        chunk.append(row)
        if len(chunk) >= 10_000:
            agg.update_numpy(chunk)
            chunk = []
    if chunk:
        agg.update_numpy(chunk)

    return agg.totals


def mmap_parallel_csv(path: str, num_workers: int = 4) -> pd.DataFrame:
    """
    Map the entire file into virtual memory, split it into num_workers
    independent byte ranges, parse each range in its own thread.

    Why this beats producer-consumer for pure parsing throughput:
      Producer-consumer:  one thread reads sequentially → queue → workers
      mmap parallel:      N threads each access their own byte range at the
                          same time — the OS handles loading pages for each
                          independently.

    Why threads and not processes?
      Threads share the process virtual address space.  memoryview slices
      of the mmap are truly zero-copy across threads — all threads read
      from the same physical memory pages the OS already loaded.
      With ProcessPoolExecutor each worker would receive its own copy of
      the byte range (pickle → send → unpickle), negating the benefit.
    """
    with open(path, "rb") as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:

            mv         = memoryview(mm)                 # zero-copy view of whole file
            header_end = bytes(mv).find(b"\n") + 1
            header     = bytes(mv[:header_end])         # tiny copy: just the header row
            ranges     = _split_ranges(mv, header_end, num_workers)

            # Materialise each slice to bytes inside the with block.
            # mv[s:e] is zero-copy (a view); bytes(mv[s:e]) makes one copy —
            # the minimum unavoidable cost for CSV parsing.
            # We do it here, while mm is open, before handing to threads.
            byte_ranges = [bytes(mv[s:e]) for s, e in ranges]

            # Release the memoryview BEFORE the mmap context exits.
            # A live memoryview holds an "exported pointer" on the mmap buffer;
            # mmap.close() raises BufferError if any exported pointers exist.
            mv.release()

        # mm closes here cleanly — no live memoryview references.

    with ThreadPoolExecutor(max_workers=num_workers) as pool:
        futures = [
            pool.submit(_csv_worker, header, memoryview(data))
            for data in byte_ranges
        ]
        results = [f.result() for f in as_completed(futures)]

    # merge partial aggregation results
    merged: dict[str, list] = {}
    for totals in results:
        for cat, vals in totals.items():
            if cat not in merged:
                merged[cat] = [0.0, 0]
            merged[cat][0] += vals[0]
            merged[cat][1] += vals[1]

    rows = [
        {"category": cat, "total_revenue": v[0], "row_count": v[1]}
        for cat, v in merged.items()
    ]
    return pd.DataFrame(rows).sort_values("total_revenue", ascending=False)


# ═══════════════════════════════════════════════════════════
# APPLICATION 2 — Binary format with mmap + memoryview
# ═══════════════════════════════════════════════════════════

BINARY_PATH = Path("data/amounts.bin")


def write_binary(csv_path: str, bin_path: str = str(BINARY_PATH)) -> int:
    """
    Read the 'amount' column from CSV, write it as raw float32 binary.

    array.array('f', values).tofile() writes 4 bytes per value —
    no delimiters, no newlines, no text.  Compare:

      CSV:    "312.50\\n"   →  7 bytes of text  (must parse on read)
      Binary: 0x43 0x9C 0x00 0x00  →  4 bytes   (memcpy on read)
    """
    amounts = pd.read_csv(csv_path, usecols=["amount"])["amount"].astype("float32")
    arr     = array.array("f", amounts)
    with open(bin_path, "wb") as f:
        arr.tofile(f)

    n       = len(arr)
    size_mb = Path(bin_path).stat().st_size / 1e6
    print(f"  Wrote {n:,} float32 values → {bin_path}  ({size_mb:.1f} MB, 4 B/value)")
    return n


def compare_csv_vs_binary(
    csv_path: str,
    bin_path: str = str(BINARY_PATH),
) -> None:
    """
    Time reading the 'amount' column from CSV vs binary mmap + memoryview.

    CSV path:
      open file → read text → find delimiter → copy substring → strtod()
      (repeated 3 million times)

    Binary path:
      mmap file → memoryview(mm).cast('f')
      The OS maps the file pages.  .cast('f') reinterprets the byte layout
      as float32 — no iteration, no parsing, no allocation beyond the mmap.
      This is exactly the same mechanism as frombytes() in fluent-python.

      memoryview(mm)          → format 'B', itemsize 1  (raw bytes)
      memoryview(mm).cast('f')→ format 'f', itemsize 4  (same bytes, float lens)

    Both produce the same float values.  Only the path to get there differs.
    """
    # ── CSV ──────────────────────────────────────────────────
    t0 = time.perf_counter()
    csv_values = (
        pd.read_csv(csv_path, usecols=["amount"], dtype={"amount": "float32"})
        ["amount"]
        .to_numpy()
    )
    csv_time = time.perf_counter() - t0

    # ── Binary mmap + memoryview ──────────────────────────────
    t0 = time.perf_counter()
    with open(bin_path, "rb") as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            mv         = memoryview(mm).cast("f")   # reinterpret bytes as float32 — zero-copy
            bin_values = np.array(mv)               # materialise to numpy for fair comparison
            mv.release()                            # release before mmap closes
    bin_time = time.perf_counter() - t0

    # ── Report ───────────────────────────────────────────────
    csv_mb = Path(csv_path).stat().st_size / 1e6
    bin_mb = Path(bin_path).stat().st_size / 1e6

    print(f"\n  {'Source':<26}  {'Size':>8}  {'Time':>8}  {'Notes'}")
    print(f"  {'─'*26}  {'─'*8}  {'─'*8}  {'─'*30}")
    print(f"  {'CSV (text)':<26}  {csv_mb:>7.0f}M  {csv_time:>7.3f}s  parse + strtod × 3M")
    print(f"  {'Binary mmap+memoryview':<26}  {bin_mb:>7.0f}M  {bin_time:>7.3f}s  reinterpret bytes, no parsing")
    print(f"\n  Speedup        : {csv_time / bin_time:.1f}×")
    print(f"  Disk saving    : {(1 - bin_mb/csv_mb)*100:.0f}% smaller")
    print(f"  Values match   : {np.allclose(csv_values, bin_values, atol=0.01)}")

    _explain_memoryview_cast(mm_size=Path(bin_path).stat().st_size, n=len(bin_values))


def _explain_memoryview_cast(mm_size: int, n: int) -> None:
    """Print a visual of what .cast('f') does to the byte layout."""
    print(f"""
  What memoryview.cast('f') does:
  ┌────────────────────────────────────────────────────────┐
  │  mmap maps {mm_size:,} bytes of raw file into process memory  │
  │                                                        │
  │  memoryview(mm)         → [{mm_size:,} × 'B']  (bytes)      │
  │                              ↓ same memory, new lens   │
  │  memoryview(mm).cast('f')→ [{n:,} × 'f'] (float32)   │
  │                                                        │
  │  No data moved.  Only the Python-level interpretation  │
  │  of the element size changed: 1 byte → 4 bytes.        │
  └────────────────────────────────────────────────────────┘""")
