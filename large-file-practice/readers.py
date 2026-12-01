"""
readers.py — Four ways to read a large CSV, from worst to best memory usage.

  1. naive_reader        — loads everything into memory at once  ❌
  2. generator_reader    — yields one row at a time              ✅
  3. chunked_reader      — yields lists of N rows                ✅
  4. pandas_chunked      — yields optimised pandas DataFrames    ✅✅

Key tools:
  - csv.DictReader    : stdlib, row-by-row iterator
  - generator / yield : lazy evaluation — only one chunk lives in RAM at a time
  - pandas chunksize  : same idea but returns DataFrames
  - dtype optimisation: tells pandas to use narrower types → less RAM
"""

import csv
from pathlib import Path
from typing import Generator, Iterator

import numpy as np
import pandas as pd

Row = dict[str, str]
Chunk = list[Row]

# ──────────────────────────────────────────────
# 1. Naive — ❌ loads the WHOLE file into a list
# ──────────────────────────────────────────────

def naive_reader(path: str) -> list[Row]:
    """
    Reads all rows at once.
    Fine for small files; catastrophic for GB files — RSS spikes to file size × ~5.
    """
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


# ──────────────────────────────────────────────
# 2. Generator — ✅ one row at a time
# ──────────────────────────────────────────────

def generator_reader(path: str) -> Iterator[Row]:
    """
    Pure generator: yields one dict per row.
    RAM at any point: just the current row + open file handle.

    Useful when downstream can process row-by-row (filter, write, etc.)
    Not useful when you need to aggregate across rows — use chunked_reader then.
    """
    with open(path, newline="") as f:
        yield from csv.DictReader(f)


# ──────────────────────────────────────────────
# 3. Chunked — ✅ yields N rows at a time
# ──────────────────────────────────────────────

def chunked_reader(path: str, chunk_size: int = 10_000) -> Generator[Chunk, None, None]:
    """
    Yields lists of `chunk_size` rows.
    Lets you batch work (e.g. bulk-insert into DB, vectorise with numpy) while
    keeping peak RAM = chunk_size × avg_row_size, not the whole file.

    Why chunk_size matters:
      Too small → Python loop overhead dominates.
      Too large → back to memory problems.
      10 000–100 000 is usually a sweet spot.
    """
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        chunk: Chunk = []
        for row in reader:
            chunk.append(row)
            if len(chunk) >= chunk_size:
                yield chunk
                chunk = []          # ← old chunk is now garbage-collected
        if chunk:
            yield chunk


# ──────────────────────────────────────────────
# 4. Pandas chunked — ✅✅ with dtype optimisation
# ──────────────────────────────────────────────

# Optimised dtypes vs pandas defaults
#   product_id  str  → 'category'  saves ~90 % when cardinality is low
#   category    str  → 'category'
#   amount      f64  → float32     halves float memory (4 B vs 8 B per cell)
#   quantity    i64  → int16       1/4 the memory  (2 B vs 8 B per cell)
#   timestamp   i64  → int32       halves int memory

DTYPE_MAP = {
    "product_id": "category",
    "category":   "category",
    "amount":     "float32",
    "quantity":   "int16",
    "timestamp":  "int32",
}


def pandas_chunked(
    path: str,
    chunk_size: int = 100_000,
    optimise_dtypes: bool = True,
) -> Generator[pd.DataFrame, None, None]:
    """
    Wraps pd.read_csv with chunksize so it returns a TextFileReader iterator.
    Each iteration yields a DataFrame of `chunk_size` rows.

    With optimise_dtypes=True the peak memory per chunk is ~3-4× smaller than
    the default all-object/float64/int64 layout.
    """
    kwargs: dict = {"chunksize": chunk_size}
    if optimise_dtypes:
        kwargs["dtype"] = DTYPE_MAP

    yield from pd.read_csv(path, **kwargs)


# ──────────────────────────────────────────────
# Quick dtype comparison helper (educational)
# ──────────────────────────────────────────────

def compare_dtypes(path: str, sample_rows: int = 200_000) -> None:
    """Print RAM usage of default vs optimised dtypes for the first N rows."""
    default_df = pd.read_csv(path, nrows=sample_rows)
    opt_df     = pd.read_csv(path, nrows=sample_rows, dtype=DTYPE_MAP)

    default_mb = default_df.memory_usage(deep=True).sum() / 1e6
    opt_mb     = opt_df.memory_usage(deep=True).sum() / 1e6

    print(f"\nDtype comparison ({sample_rows:,} rows)")
    print(f"  Default dtypes : {default_mb:.1f} MB")
    print(f"  Optimised dtypes: {opt_mb:.1f} MB")
    print(f"  Saving         : {(1 - opt_mb/default_mb)*100:.0f} %\n")
    print("Default dtypes:")
    print(default_df.dtypes.to_string())
    print("\nOptimised dtypes:")
    print(opt_df.dtypes.to_string())
