"""
transforms.py — Two families of transformations on a stream of CSV chunks.

A. In-flight transforms
   Each row/chunk passes through a pipeline and is immediately consumed.
   RAM stays constant — you never need more than one chunk in memory.

B. Aggregations
   Need to accumulate state across ALL chunks (e.g. group-by totals).
   We keep only the aggregated state (tiny) not the raw rows (huge).

Optimisation techniques shown here:
  - Generator pipelines     : lazy, zero-copy chaining
  - array.array             : C-level homogeneous array — tighter than a Python list
  - numpy vectorisation     : replace Python loops with C loops
  - pandas apply vs vectorise: show the difference in speed
"""

import array
from typing import Generator, Iterable, Iterator

import numpy as np
import pandas as pd

Row   = dict[str, str]
Chunk = list[Row]


# ═══════════════════════════════════════════════════════════
# A. IN-FLIGHT TRANSFORMS  (generator pipeline)
# ═══════════════════════════════════════════════════════════

def parse_row(row: Row) -> dict:
    """Cast strings to proper Python types — do this once, early."""
    return {
        "product_id": row["product_id"],
        "category":   row["category"],
        "amount":     float(row["amount"]),
        "quantity":   int(row["quantity"]),
        "timestamp":  int(row["timestamp"]),
    }


def filter_high_value(rows: Iterable[dict], threshold: float = 500.0) -> Iterator[dict]:
    """Keep only rows where amount > threshold."""
    return (r for r in rows if r["amount"] > threshold)


def add_revenue(rows: Iterable[dict]) -> Iterator[dict]:
    """In-flight derived column: revenue = amount × quantity."""
    for r in rows:
        r["revenue"] = r["amount"] * r["quantity"]
        yield r


def build_pipeline(rows: Iterable[Row]) -> Iterator[dict]:
    """
    Chain transforms into a single lazy pipeline.
    At any moment only ONE row exists in RAM between steps.

              raw rows
                 │  parse_row
                 │  filter_high_value
                 │  add_revenue
                 ▼
            processed rows

    The for-loop in the caller pulls one item at a time — nothing is buffered.
    """
    parsed    = (parse_row(r) for r in rows)
    filtered  = filter_high_value(parsed, threshold=500.0)
    enriched  = add_revenue(filtered)
    return enriched


# ═══════════════════════════════════════════════════════════
# B. AGGREGATION  (accumulate state, discard raw rows)
# ═══════════════════════════════════════════════════════════

class RevenueAggregator:
    """
    Streams chunks, keeps only per-category totals in RAM.

    State size = number_of_categories × constant  (5 categories → tiny)
    regardless of how many billions of rows the file has.

    Three implementations of the per-chunk update — compare their speed:
      update_python  : plain Python dict  (slowest)
      update_numpy   : numpy vectorised   (fast for large chunks)
      update_pandas  : pandas groupby     (clean, similar speed to numpy)
    """

    def __init__(self):
        # Accumulator: category → (total_revenue, row_count)
        self.totals: dict[str, list[float, int]] = {}

    # ── Option 1: pure Python ───────────────────────────────
    def update_python(self, chunk: Chunk) -> None:
        for row in chunk:
            cat     = row["category"]
            revenue = float(row["amount"]) * int(row["quantity"])
            if cat not in self.totals:
                self.totals[cat] = [0.0, 0]
            self.totals[cat][0] += revenue
            self.totals[cat][1] += 1

    # ── Option 2: numpy — vectorise the arithmetic ──────────
    def update_numpy(self, chunk: Chunk) -> None:
        """
        Convert chunk columns to numpy arrays first, then operate on vectors.
        Avoids Python-level per-element loops for the math.
        """
        cats      = np.array([r["category"] for r in chunk])          # str array
        amounts   = np.array([r["amount"]   for r in chunk], dtype=np.float32)
        quantities= np.array([r["quantity"] for r in chunk], dtype=np.int16)

        revenues  = amounts * quantities   # vectorised multiply — C speed

        for cat in np.unique(cats):
            mask    = cats == cat
            rev_sum = float(revenues[mask].sum())
            count   = int(mask.sum())
            if cat not in self.totals:
                self.totals[cat] = [0.0, 0]
            self.totals[cat][0] += rev_sum
            self.totals[cat][1] += count

    # ── Option 3: pandas groupby — most readable ────────────
    def update_pandas(self, df: pd.DataFrame) -> None:
        """
        Accepts a pre-loaded DataFrame chunk.
        groupby + agg runs in C — very fast and readable.
        """
        df = df.copy()
        df["revenue"] = df["amount"].astype("float32") * df["quantity"].astype("int16")
        grouped = df.groupby("category", observed=True)["revenue"].agg(["sum", "count"])

        for cat, row in grouped.iterrows():
            if cat not in self.totals:
                self.totals[cat] = [0.0, 0]
            self.totals[cat][0] += float(row["sum"])
            self.totals[cat][1] += int(row["count"])

    def result(self) -> pd.DataFrame:
        rows = [
            {"category": cat, "total_revenue": vals[0], "row_count": vals[1],
             "avg_revenue": vals[0] / vals[1]}
            for cat, vals in self.totals.items()
        ]
        return pd.DataFrame(rows).sort_values("total_revenue", ascending=False)


# ═══════════════════════════════════════════════════════════
# C. MEMORY-EFFICIENT NUMERIC STORAGE  (array.array vs list)
# ═══════════════════════════════════════════════════════════

def compare_storage(n: int = 1_000_000) -> None:
    """
    Show the memory difference between:
      - Python list of floats
      - array.array of floats  (C-level, homogeneous)
      - numpy array of float32
    """
    import sys

    data = [float(i) * 0.1 for i in range(n)]

    py_list   = data
    arr_array = array.array("d", data)          # 'd' = double (8 bytes each)
    arr_f32   = array.array("f", data)          # 'f' = float  (4 bytes each)
    np_f64    = np.array(data, dtype=np.float64)
    np_f32    = np.array(data, dtype=np.float32)

    # sys.getsizeof underestimates list (doesn't count element objects)
    # For list, true size ≈ getsizeof(list) + n * getsizeof(float)
    list_mb   = (sys.getsizeof(py_list) + n * sys.getsizeof(1.0)) / 1e6
    arr_d_mb  = arr_array.buffer_info()[1] * arr_array.itemsize / 1e6
    arr_f_mb  = arr_f32.buffer_info()[1]   * arr_f32.itemsize   / 1e6
    np64_mb   = np_f64.nbytes / 1e6
    np32_mb   = np_f32.nbytes / 1e6

    print(f"\nStorage comparison for {n:,} floats:")
    print(f"  Python list (float objects) : {list_mb:6.1f} MB  ← object overhead kills you")
    print(f"  array.array 'd' (float64)   : {arr_d_mb:6.1f} MB  ← C array, 8 B/elem")
    print(f"  array.array 'f' (float32)   : {arr_f_mb:6.1f} MB  ← C array, 4 B/elem")
    print(f"  numpy float64               : {np64_mb:6.1f} MB")
    print(f"  numpy float32               : {np32_mb:6.1f} MB  ← best for numeric work")
