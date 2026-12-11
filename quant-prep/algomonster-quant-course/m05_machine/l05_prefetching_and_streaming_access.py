"""Prefetching and Streaming Access.

Source: https://algo.monster/courses/quant/quant_prefetching_and_streaming_access
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Why does a sequential scan of 1 GB run near memory bandwidth while a random
gather over the same data is 10-50x slower? When would you use
`__builtin_prefetch`?"

Model
-----
* **Hardware prefetchers** watch the miss stream and fetch ahead:
    - next-line / adjacent-line (pairs of 64 B lines);
    - **stride** prefetchers per load instruction (constant +k bytes);
    - **stream** prefetchers that detect ascending/descending runs and ramp up
      their distance.
  They usually **don't cross 4 KiB page boundaries** (the physical address of
  the next page is unknown), so huge pages help long streams.
* Sequential or constant-stride access lets the prefetcher hide DRAM latency,
  making you bandwidth-bound (tens of GB/s). Random gathers, pointer chasing
  and hash probes can't be predicted, so every access pays full latency,
  limited by how many misses the core keeps in flight (about 10-20 line
  fill buffers per core).
* **Memory-level parallelism (MLP)**: independent misses overlap and dependent
  ones (pointer chasing) don't. Batch your lookups: compute all hash slots
  first, then probe. That turns a dependent chain into parallel misses.
* **Software prefetch** (`__builtin_prefetch(addr, rw, locality)`) helps when
  you know addresses ahead but the hardware can't predict them: walking an
  index array, hash probes for the next batch, or a tree's next level.
  Prefetch distance = latency / time per iteration (for example 100 ns /
  5 ns = about 20 iterations ahead). Too early and the line gets evicted; too
  late and it's useless. Measure, because it's often a no-op or a loss.
* **Streaming stores** (`_mm_stream_si128`, non-temporal) bypass the cache
  for write-once bulk data, so the cache isn't polluted. They're for large
  copies and logging buffers.
* Order-book relevance: a ladder array scanned from the top of book streams,
  while a tree or map walk doesn't.

C++ -> Python
-------------
* NumPy shows it directly: `a.sum()` (streaming) vs `a[idx].sum()` with
  random `idx` (gather) vs sorted `idx` (gather with forward strides, so the
  prefetchers partly work). `main()` measures all three.
* Practical Python lever: **sort your indices** before fancy-indexing a large
  array or joining against it (pandas `merge` on a sorted key, `np.take` with
  `np.sort(idx)`).
* `stride_prefetcher` below is an exact toy model: it detects a stride after
  2 equal deltas and fetches `degree` lines ahead.

Say it out loud
---------------
"Sequential and constant-stride access is predicted, so DRAM latency is hidden
and I'm bandwidth-bound. Random gathers pay full latency, limited by
outstanding misses. I batch independent lookups to overlap misses, sort
indices to restore locality, and use software prefetch only for known-ahead
irregular addresses, at distance latency/iteration time, then verify it
helps."

Checkpoint
----------
Q: Why can a sequential scan still take a hit every 4 KiB?
A: Hardware prefetchers generally stop at page boundaries, so the first lines
   of each new page can miss (and may also need a TLB walk). Huge pages
   reduce both.
"""

from __future__ import annotations

import random
import time

LINE = 64


def stride_prefetcher(addresses: list[int], degree: int = 4, line: int = LINE,
                      page: int = 4096, cache_lines: int = 64) -> tuple[int, int]:
    """(hits, misses) for a cache fed by a single stride prefetcher."""
    from collections import OrderedDict

    cache: OrderedDict[int, None] = OrderedDict()

    def insert(ln: int) -> None:
        cache[ln] = None
        cache.move_to_end(ln)
        if len(cache) > cache_lines:
            cache.popitem(last=False)

    hits = misses = 0
    last_addr, last_delta, confident = None, None, False
    for a in addresses:
        ln = a // line
        if ln in cache:
            hits += 1
            cache.move_to_end(ln)
        else:
            misses += 1
            insert(ln)
        if last_addr is not None:
            delta = a - last_addr
            confident = delta == last_delta and delta != 0
            last_delta = delta
            if confident:
                for k in range(1, degree + 1):
                    target = a + k * delta
                    if target // page == a // page:  # don't cross the page
                        insert(target // line)
        last_addr = a
    return hits, misses


def numpy_access_patterns(n: int = 8_000_000) -> dict[str, float]:
    import numpy as np

    a = np.arange(n, dtype=np.float64)
    rng = np.random.default_rng(0)
    rand_idx = rng.integers(0, n, n // 8)
    sorted_idx = np.sort(rand_idx)
    out = {}
    for name, fn in (("sequential a[:n/8]", lambda: a[: n // 8].sum()),
                     ("sorted gather", lambda: a[sorted_idx].sum()),
                     ("random gather", lambda: a[rand_idx].sum())):
        fn()
        t0 = time.perf_counter()
        for _ in range(3):
            fn()
        out[name] = (time.perf_counter() - t0) / 3 / (n // 8) * 1e9
    return out


def main() -> None:
    seq = [i * 8 for i in range(20_000)]
    strided = [i * 256 for i in range(20_000)]
    rng = random.Random(1)
    rand = [rng.randrange(0, 1 << 30) & ~7 for _ in range(20_000)]
    for name, trace in (("sequential 8 B", seq), ("stride 256 B", strided), ("random", rand)):
        h, m = stride_prefetcher(trace)
        print(f"{name:>15}: hits {h:6} misses {m:6}")
    try:
        for k, v in numpy_access_patterns().items():
            print(f"{k:>20}: {v:5.2f} ns per element")
    except ImportError:
        pass


def check() -> None:
    seq = [i * 8 for i in range(8000)]
    _, misses = stride_prefetcher(seq)
    assert misses <= 8000 // 512 + 3  # roughly one miss per 4 KiB page
    stride = [i * 256 for i in range(4000)]
    h, m = stride_prefetcher(stride)
    assert m < 4000 // 16 + 5 and h > 3000
    rng = random.Random(2)
    rand = [rng.randrange(1 << 30) for _ in range(4000)]
    assert stride_prefetcher(rand)[1] > 3900


if __name__ == "__main__":
    main()
