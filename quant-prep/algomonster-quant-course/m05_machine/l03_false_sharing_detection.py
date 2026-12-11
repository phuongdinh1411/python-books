"""False Sharing.

Source: https://algo.monster/courses/quant/quant_false_sharing_detection
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Each worker thread increments its *own* counter in `std::array<Stats, 8>`,
with no sharing at all, and it still doesn't scale. Why, and how would you
find it in a big codebase?"

Model
-----
* Coherence works on **64-byte lines**, not variables. Two independent
  variables written by different cores but sitting on the same line force
  that line to ping-pong exactly as if they were shared (lesson 5.2). That's
  **false sharing**: no logical sharing, full physical contention.
* Typical victims:
    - per-thread counters or stats packed in an array (8-byte longs, 8 per
      line);
    - SPSC ring `head` and `tail` next to each other (lesson 4.5);
    - a hot flag beside a hot mutex, or an object's read-mostly fields beside
      a frequently written field;
    - heap objects from the same size class that land adjacent in memory.
* Fixes:
    - `alignas(64)` / `alignas(std::hardware_destructive_interference_size)`
      on per-thread structs, or pad to 64 (128 on Apple Silicon, whose lines
      are 128 B, and on Intel parts whose adjacent-
      line prefetcher pulls line pairs);
    - keep per-thread data in thread-local storage, or a per-thread arena;
    - group by writer: everything written by thread A together, away from B;
    - split read-mostly fields from frequently written ones (hot/cold
      splitting).
* **Detection**:
    - `perf c2c record/report` (Linux) lists contended lines with HITM
      (hit-modified) counts and the offsets each thread touches. That's the
      canonical tool;
    - Intel VTune memory access analysis, or AMD IBS;
    - symptom: high HITM and RFO counts with low IPC, plus a speedup that gets
      *worse* as threads are added;
    - review: `sizeof` and `alignof` of anything indexed by thread id.
  `p03_false_sharing_finder.py` (this module) is the static version, and
  `falsely_shared` below is a compact checker.

C++ -> Python
-------------
* GIL-bound threads don't run concurrently, so there's no false sharing in
  pure Python. It shows up with **multiprocessing + shared NumPy arrays** (each
  worker updating `counts[worker_id]` in an int64 array, 8 workers per line),
  numba `prange`, or 3.13t. The fix is the same: stride the slots by one
  cache line (8 int64s on x86, 16 on Apple Silicon's 128-byte lines;
  `cache_line_size()` reads it), or give each worker a private
  array and reduce at the end.
* `main(bench=True)` runs a multiprocessing demo of packed vs padded slots.
  It's off by default because process start-up dominates small runs.

Say it out loud
---------------
"Coherence is per line, so independent variables written by different cores
on one line ping-pong like a shared variable. I find them with perf c2c (HITM
on the line and the offsets touched) and fix by aligning per-thread data to 64
or 128 bytes, or keeping it thread-local and reducing at the end."

Checkpoint
----------
Q: `struct Stats { std::atomic<long> n; };  Stats s[8];` with thread i
   touching `s[i]`. How many cache lines are contended?
A: One. sizeof(Stats) is 8, so all eight sit on one 64-byte line (if it's
   aligned). `struct alignas(64) Stats` gives eight lines and no contention.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

LINE = 64  # the model's line; the benchmark uses the machine's real one


def cache_line_size(default: int = 64) -> int:
    """The host's L1D line size: 64 on most x86, 128 on Apple Silicon."""
    import os
    import subprocess

    try:
        if sys.platform == "darwin":
            out = subprocess.run(["sysctl", "-n", "hw.cachelinesize"],
                                 capture_output=True, text=True, timeout=2).stdout
            return int(out.strip())
        return os.sysconf("SC_LEVEL1_DCACHE_LINESIZE") or default
    except (OSError, ValueError, subprocess.SubprocessError):
        return default


@dataclass(frozen=True)
class Field:
    name: str
    offset: int
    size: int
    writer: str  # thread that writes it ("" = read-only)


def lines_of(f: Field, line: int = LINE) -> range:
    return range(f.offset // line, (f.offset + f.size - 1) // line + 1)


def falsely_shared(fields: list[Field], line: int = LINE) -> dict[int, list[str]]:
    """Cache line -> fields, for lines written by 2+ distinct threads."""
    by_line: dict[int, list[Field]] = {}
    for f in fields:
        for ln in lines_of(f, line):
            by_line.setdefault(ln, []).append(f)
    return {ln: [f.name for f in fs] for ln, fs in by_line.items()
            if len({f.writer for f in fs if f.writer}) >= 2}


def per_thread_array(threads: int, elem_size: int, align: int = 8) -> list[Field]:
    stride = (elem_size + align - 1) // align * align
    return [Field(f"s[{t}]", t * stride, elem_size, f"T{t}") for t in range(threads)]


def _worker(args):  # pragma: no cover - only in the optional benchmark
    shm_name, idx, n = args
    import numpy as np
    from multiprocessing import shared_memory

    shm = shared_memory.SharedMemory(name=shm_name)
    arr = np.ndarray((1024,), dtype=np.int64, buffer=shm.buf)
    for _ in range(n):
        arr[idx] += 1
    del arr
    shm.close()


def bench(workers: int = 4, n: int = 2_000_000) -> None:  # pragma: no cover
    import time
    from multiprocessing import Pool, shared_memory

    line = cache_line_size()
    shm = shared_memory.SharedMemory(create=True, size=1024 * 8)
    try:
        with Pool(workers) as pool:
            for stride, label in ((1, "packed (same line)"), (line // 8, f"padded ({line} B apart)")):
                t0 = time.perf_counter()
                pool.map(_worker, [(shm.name, w * stride, n) for w in range(workers)])
                print(f"{label:>22}: {time.perf_counter() - t0:5.2f} s")
    finally:
        shm.close()
        shm.unlink()


def main(bench_run: bool = "--bench" in sys.argv) -> None:
    packed = per_thread_array(8, 8)
    padded = per_thread_array(8, 8, align=64)
    print("Stats s[8], 8 B each   -> contended lines:", falsely_shared(packed))
    print("alignas(64) Stats s[8] -> contended lines:", falsely_shared(padded))
    ring = [Field("head", 0, 8, "consumer"), Field("tail", 8, 8, "producer"), Field("mask", 16, 8, "")]
    print("SPSC head/tail adjacent ->", falsely_shared(ring))
    print("this machine's cache line:", cache_line_size(), "bytes")
    if bench_run:
        bench()
    else:
        print("(run with --bench for the multiprocessing shared-memory demo)")


def check() -> None:
    assert falsely_shared(per_thread_array(8, 8)) == {0: [f"s[{t}]" for t in range(8)]}
    assert falsely_shared(per_thread_array(8, 8, align=64)) == {}
    # 64-byte padding is not enough on 128-byte lines (Apple Silicon)
    assert set(falsely_shared(per_thread_array(8, 8, align=64), line=128)) == {0, 1, 2, 3}
    assert cache_line_size() in (32, 64, 128, 256)
    assert set(falsely_shared(per_thread_array(4, 40))) == {0, 1}  # 40 B stride straddles lines 0-1
    assert falsely_shared([Field("a", 0, 8, "T0"), Field("b", 8, 8, "T0")]) == {}  # same writer
    assert falsely_shared([Field("cfg", 0, 8, ""), Field("n", 8, 8, "T1")]) == {}


if __name__ == "__main__":
    main()
