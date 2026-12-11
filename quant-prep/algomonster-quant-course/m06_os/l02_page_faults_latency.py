"""Page Faults and Latency.

Source: https://algo.monster/courses/quant/quant_page_faults_latency
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"The first order of the day is 50 us slower than every other order. Nothing
is cold in the cache. What's going on?"

Model
-----
* `malloc`/`mmap`/`new` of a large block only reserves **virtual** address
  space. Physical frames are assigned lazily on **first touch**: the first
  write to each page raises a **page fault**, and the kernel zeroes a frame
  and maps it.
    - **minor fault**: no I/O (zero-fill, COW, already in the page cache),
      about 0.5-2 us each, plus TLB and cache effects;
    - **major fault**: the data must be read from disk (swap, file-backed
      mmap): milliseconds.
* Fault sources on a trading path:
    - first touch of freshly allocated buffers (the "first order is slow"
      bug, also every new day's vectors);
    - **copy-on-write** after `fork()`: both processes share pages read-only,
      and the first write by either copies the 4 KiB page;
    - memory the kernel reclaimed or swapped (`vm.swappiness`), file-backed
      mmaps (logs, reference data) evicted from the page cache;
    - THP compaction and `madvise(MADV_DONTNEED)` / `malloc_trim` returning
      memory (and faulting it back in later);
    - stack growth into new pages.
* Prevention, the standard startup ritual:
    - **pre-fault**: write every page of every hot buffer at startup (memset,
      or `MAP_POPULATE`). Pre-size all containers;
    - **`mlockall(MCL_CURRENT | MCL_FUTURE)`**: pin the process's pages in
      RAM so nothing is reclaimed or swapped (needs `RLIMIT_MEMLOCK`);
    - swap off on trading hosts, huge pages (fewer faults: one per 2 MiB),
      no `fork` after startup, and allocators configured not to return memory
      to the OS (`M_TRIM_THRESHOLD`, jemalloc `retain`);
    - measure: `perf stat -e page-faults,minor-faults,major-faults`,
      `/proc/<pid>/stat` fields, `getrusage().ru_minflt`.

C++ -> Python
-------------
* `np.empty(n)` (and often `np.zeros`, which uses `calloc` and lazily zeroed
  pages) **doesn't touch the memory**, so the faults land on your first
  computation. `first_touch_faults` measures it with
  `resource.getrusage(RUSAGE_SELF).ru_minflt`. Pre-fault with `a.fill(0)` or
  `a[:] = 0` at startup.
* **Refcounts break copy-on-write**: after `os.fork()` (the multiprocessing
  "fork" start method), merely *reading* a Python object in the child writes
  its refcount, which dirties the page and copies it. Children of a big
  parent slowly copy the whole heap. Mitigations are `gc.freeze()` before
  fork (keeps GC from touching the objects) and immortal objects in 3.12
  (PEP 683) for some objects. NumPy array *data* is safe because reading it
  doesn't write.

Say it out loud
---------------
"Allocation reserves virtual memory, and the first touch of each page is a
minor fault of around a microsecond. So the first order pays for every new
page it writes. At startup we pre-fault every hot buffer, mlockall, run
without swap and use huge pages, then watch page-fault counters stay flat
during the session."

Checkpoint
----------
Q: You `reserve()`d a 100 MB vector at startup. Can the first `push_back` of
   each page still fault?
A: Yes. reserve allocates virtual memory but doesn't touch it, so each new
   4 KiB page faults on first write. Pre-fault with a write pass (or resize
   and then clear) at startup.
"""

from __future__ import annotations

import resource


def minflt() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_minflt


def first_touch_faults(n_bytes: int = 64 * 1024 * 1024) -> dict[str, int]:
    """Minor faults for: allocating, then touching, then touching again.

    Uses a fresh anonymous mmap: a freed-and-reused malloc block may already be
    mapped (which is exactly why pre-faulting at startup works).
    """
    import mmap

    import numpy as np

    f0 = minflt()
    region = mmap.mmap(-1, n_bytes)  # reserve virtual memory only
    a = np.frombuffer(region, dtype=np.int64)
    f1 = minflt()
    a.fill(1)  # first touch: one fault per page (or per huge page)
    f2 = minflt()
    a.fill(2)  # already mapped
    f3 = minflt()
    del a
    region.close()
    return {"allocate": f1 - f0, "first write": f2 - f1, "second write": f3 - f2}


def expected_faults(n_bytes: int, page: int) -> int:
    return -(-n_bytes // page)


def fault_cost_us(n_bytes: int, page: int = 4096, us_per_fault: float = 1.0) -> float:
    return expected_faults(n_bytes, page) * us_per_fault


def main() -> None:
    try:
        r = first_touch_faults()
        print("64 MiB fresh mmap minor faults:", r, f"(≈{expected_faults(64 * 1024**2, resource.getpagesize()):,} pages)")
    except ImportError:
        pass
    for page in (4096, 2 * 1024**2):
        print(f"pre-faulting 1 GiB with {page // 1024:>5} KiB pages ≈ {fault_cost_us(1024**3, page) / 1e3:8.1f} ms at 1 us/fault")


def check() -> None:
    assert expected_faults(1024**3, 4096) == 262_144
    assert expected_faults(1024**3, 2 * 1024**2) == 512
    try:
        r = first_touch_faults(32 * 1024 * 1024)
    except ImportError:
        return
    assert r["first write"] > r["second write"]  # faults happen on first touch, not on allocation


if __name__ == "__main__":
    main()
