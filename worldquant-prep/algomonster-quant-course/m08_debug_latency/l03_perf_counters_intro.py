"""Performance Counters Intro.

Source: https://algo.monster/courses/quant/quant_perf_counters_intro
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"`perf stat` says IPC 0.4, 30% LLC miss ratio, 1% branch misses. What's the
bottleneck and what would you try?"

Model
-----
* The CPU's **PMU** counts hardware events. `perf stat -e
  cycles,instructions,branches,branch-misses,cache-references,cache-misses,
  L1-dcache-load-misses,LLC-load-misses,dTLB-load-misses ./app` gives the
  totals. `perf record -e <event>` samples where they happen.
* Derived metrics worth knowing:
    - **IPC** = instructions / cycles. A modern core retires up to 4-6 per
      cycle. IPC < 1 usually means it's stalled on memory, and > 2 means
      compute-dense;
    - branch-miss rate = branch-misses / branches. Under 1% is fine, and 5%+
      in a hot loop is a problem (lesson 1.6);
    - **MPKI** (misses per kilo-instruction) for L1, L2 and LLC, which
      normalizes across runs better than ratios;
    - dTLB misses (lesson 6.1), page-faults and context-switches (software
      events, but in the same tool).
* **Top-down microarchitecture analysis** (Intel TMA; `perf stat --topdown`,
  `toplev`, VTune) splits pipeline slots into four buckets:
    - **Retiring**: useful work. To go faster, do less work (algorithms,
      SIMD);
    - **Bad speculation**: mispredicts and machine clears. Fix branches;
    - **Frontend bound**: i-cache/iTLB misses, decode. Code layout, PGO/BOLT,
      less code bloat;
    - **Backend bound**, split into **memory bound** (cache/DRAM latency or
      bandwidth: locality, prefetch, layout) or **core bound** (execution
      ports, dividers, dependency chains).
  `topdown_diagnosis` below encodes this decision tree.
* Caveats: **multiplexing** (more events than hardware counters means scaled
  estimates; perf prints the percentage), virtual machines often hide PMUs,
  events differ by microarchitecture, and counters say *what*, so pair them
  with a sampling profile for *where*.

C++ -> Python
-------------
* Run `perf stat python script.py` (Linux). For pure-Python code you'll mostly
  see the interpreter's own profile: high instruction counts with decent IPC,
  because the cost is *instructions per useful operation*. Moving to NumPy
  cuts instructions by 10-100x, which counters show immediately.
* Python wrappers exist (`perf`-based tools, `pyperf`'s `--track-memory`,
  `likwid` bindings), but the CLI is the standard.
* `topdown_diagnosis` and `derive` turn raw counts into the interview
  answer.

Say it out loud
---------------
"IPC first: under 1 suggests stalls. Then top-down: retiring, bad speculation,
frontend, backend memory or core bound. Each bucket maps to a fix family. I
confirm with MPKI and branch-miss rates, and a sampling profile on the
offending event finds the code."

Checkpoint
----------
Q: IPC 0.4, LLC MPKI 25, branch-miss rate 0.5%. Diagnosis?
A: Backend memory bound: most cycles wait on last-level-cache misses.
   Branches are fine. Work on data layout and locality, the working-set size,
   prefetching or batching (MLP), and huge pages if dTLB misses are also high.
"""

from __future__ import annotations


def derive(c: dict[str, float]) -> dict[str, float]:
    kilo = c["instructions"] / 1000
    return {
        "ipc": round(c["instructions"] / c["cycles"], 2),
        "branch_miss_rate": round(c["branch-misses"] / c["branches"], 4),
        "llc_mpki": round(c["LLC-load-misses"] / kilo, 2),
        "l1_mpki": round(c["L1-dcache-load-misses"] / kilo, 2),
    }


def topdown_diagnosis(retiring: float, bad_spec: float, frontend: float, backend: float,
                      memory_share_of_backend: float) -> str:
    """Slot fractions summing to ~1. Returns the dominant bucket and the fix family."""
    buckets = {
        "retiring": (retiring, "do less work: better algorithm, SIMD, fewer instructions"),
        "bad speculation": (bad_spec, "fix unpredictable branches: branchless, sort/partition, PGO"),
        "frontend bound": (frontend, "code layout: PGO/BOLT, less bloat, hot/cold splitting"),
    }
    mem = backend * memory_share_of_backend
    buckets["backend: memory bound"] = (mem, "locality: layout/SoA, smaller working set, prefetch, huge pages")
    buckets["backend: core bound"] = (backend - mem, "break dependency chains, avoid divides, vectorize")
    name, (_, fix) = max(buckets.items(), key=lambda kv: kv[1][0])
    return f"{name} -> {fix}"


EXAMPLE = {
    "cycles": 10_000_000_000, "instructions": 4_000_000_000,
    "branches": 800_000_000, "branch-misses": 4_000_000,
    "L1-dcache-load-misses": 300_000_000, "LLC-load-misses": 100_000_000,
}


def main() -> None:
    print("derived:", derive(EXAMPLE))
    print("top-down (0.2 retiring, 0.05 bad spec, 0.1 frontend, 0.65 backend, 80% memory):")
    print("  ", topdown_diagnosis(0.2, 0.05, 0.1, 0.65, 0.8))
    print("top-down (0.3, 0.35, 0.1, 0.25, 0.5):")
    print("  ", topdown_diagnosis(0.3, 0.35, 0.1, 0.25, 0.5))


def check() -> None:
    d = derive(EXAMPLE)
    assert d == {"ipc": 0.4, "branch_miss_rate": 0.005, "llc_mpki": 25.0, "l1_mpki": 75.0}
    assert topdown_diagnosis(0.2, 0.05, 0.1, 0.65, 0.8).startswith("backend: memory bound")
    assert topdown_diagnosis(0.3, 0.35, 0.1, 0.25, 0.5).startswith("bad speculation")
    assert topdown_diagnosis(0.7, 0.05, 0.05, 0.2, 0.5).startswith("retiring")


if __name__ == "__main__":
    main()
