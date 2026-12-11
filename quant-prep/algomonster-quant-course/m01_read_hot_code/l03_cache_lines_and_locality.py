"""Cache Lines, Locality, and Pointer Chasing.

Source: https://algo.monster/courses/quant/quant_cache_lines_and_locality (C++)

Interview prompt
----------------
"You said nearby memory is cheaper. How does the hardware make adjacent
elements faster?"

Model
-----
* A cache miss fetches the whole **64-byte line** that contains the address
  (x86-64). A read of `0x1000` brings in `0x1000..0x103F`, so a following read
  of `0x1008` hits.
* **Spatial locality** means touching nearby bytes close together in time, so
  one fetched line serves many loads.
* Row-major `arr[i][j]` with the inner loop over `j` walks one line at a time.
  An inner loop over `i` jumps a whole row per step and can miss on every
  access. The lesson's widget uses a 4x16 int grid (one row = one 64-byte line)
  and a 1-slot cache: row-major gets 4 misses and 60 hits, column-major gets
  64 misses and 0 hits. `trace_2d` reproduces it.
* `MarketUpdate` is 32 bytes, so a 64-byte line holds two of them when the
  buffer is 64-byte aligned. Otherwise some updates straddle two lines.
* List nodes: the processor has to load the current node before it knows the
  next address, so a miss on one node delays every later step.

Designing for locality: arrange data around the access pattern. If a loop
reads every field, use an array of compact structs. If it reads only `price`,
a dense `price[]` array puts 8 values in each line (structure of arrays).

C++ -> Python
-------------
* NumPy arrays are C-ordered (row-major) by default. `a[i, :]` is contiguous
  and `a[:, j]` strides by a whole row, the same trap as the inner `i` loop.
  `arr.strides` tells you the step in bytes. `np.ascontiguousarray` or
  `order="F"` changes the layout.
* For struct-of-arrays vs array-of-structs in Python, compare a NumPy
  structured dtype (AoS) with separate column arrays (SoA, how pandas and Arrow
  store data). Columnar storage is this lesson applied to analytics.
* Pure-Python objects have no layout you control. Locality only becomes
  something you can tune once data is in typed buffers.

Say it out loud
---------------
* "Why can vector traversal beat list traversal?" -> "Adjacent addresses: one
  line serves several loads and the prefetcher sees the sequence. A list must
  load each link before it knows the next address."
* "What's pointer chasing?" -> "Using a value you just loaded as the next
  address. A miss on the current object stalls the next request."
* "Two hot fields out of many?" -> "Group them, or split them into dense
  arrays, then measure."

Checkpoint: `0x1008` is inside the line `0x1000..0x103F` that the first read
fetched, so it hits.
"""

from __future__ import annotations

import timeit
from collections import OrderedDict

LINE = 64


def line_of(addr: int, line_size: int = LINE) -> int:
    return addr // line_size


def same_line(a: int, b: int, line_size: int = LINE) -> bool:
    return line_of(a, line_size) == line_of(b, line_size)


def lines_spanned(start: int, size: int, line_size: int = LINE) -> int:
    """Cache lines covered by the byte range [start, start + size)."""
    return line_of(start + size - 1, line_size) - line_of(start, line_size) + 1


def trace_2d(rows: int, cols: int, int_size: int = 4, line_size: int = LINE,
             cache_slots: int = 1, order: str = "row_major") -> tuple[int, int]:
    """Replay the lesson's traversal widget. Returns (misses, hits).

    `arr` is row-major starting at address 0. The cache holds `cache_slots` lines
    with LRU eviction.
    """
    cache: OrderedDict[int, None] = OrderedDict()
    misses = hits = 0
    if order == "row_major":
        coords = ((i, j) for i in range(rows) for j in range(cols))
    elif order == "column_major":
        coords = ((i, j) for j in range(cols) for i in range(rows))
    else:
        raise ValueError(order)
    for i, j in coords:
        line = line_of((i * cols + j) * int_size, line_size)
        if line in cache:
            hits += 1
            cache.move_to_end(line)
        else:
            misses += 1
            cache[line] = None
            if len(cache) > cache_slots:
                cache.popitem(last=False)
    return misses, hits


def updates_straddling(count: int, sizeof: int = 32, base: int = 0) -> int:
    """How many of `count` adjacent structs cross a 64-byte boundary."""
    return sum(lines_spanned(base + k * sizeof, sizeof) > 1 for k in range(count))


def main() -> None:
    for order in ("row_major", "column_major"):
        misses, hits = trace_2d(4, 16, order=order)
        print(f"4x16 int grid, 1-slot cache, {order:>12}: {misses:2} misses {hits:2} hits")
    print("0x1000 and 0x1008 share a line:", same_line(0x1000, 0x1008))
    print("1000 MarketUpdates, aligned buffer, straddling:", updates_straddling(1000))
    print("1000 MarketUpdates, buffer at +16, straddling: ", updates_straddling(1000, base=16))

    try:
        import numpy as np
    except ImportError:
        return
    a = np.zeros((4096, 4096), dtype=np.int32)  # 64 MiB, row-major
    print("strides (bytes):", a.strides, "-> a[i, :] steps 4 B, a[:, j] steps 16 KiB")
    row = min(timeit.repeat(lambda: [a[i, :].sum() for i in range(0, 4096, 8)], number=1, repeat=5))
    col = min(timeit.repeat(lambda: [a[:, j].sum() for j in range(0, 4096, 8)], number=1, repeat=5))
    print(f"512 row sums: {row * 1e3:6.1f} ms   512 column sums: {col * 1e3:6.1f} ms (same element count)")


if __name__ == "__main__":
    main()
