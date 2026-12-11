"""Atomics and Memory Ordering Intro.

Source: https://algo.monster/courses/quant/quant_atomics_memory_order_intro
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"What do `memory_order_acquire` and `release` guarantee? Can x86 reorder
memory operations? Show me an outcome that's impossible under sequential
consistency but happens on real hardware."

Model
-----
* `std::atomic<T>` makes individual loads, stores and RMWs (`fetch_add`,
  `exchange`, `compare_exchange_*`) **indivisible** and race-free. Ordering is
  a separate question: what other memory effects become visible, and when.
* Orders:
    - `relaxed`: atomicity only. Fine for counters and statistics.
    - `release` (store) / `acquire` (load): if the acquire load reads the value
      written by the release store, **everything the writer did before the
      store is visible** to the reader after the load. This is the
      message-passing pattern: write the payload, then store `ready=1`
      (release). The reader loads `ready` (acquire), then reads the payload.
      SPSC rings are built on exactly this (lesson 4.5).
    - `seq_cst` (the default): acquire/release plus a single global order of
      all seq_cst operations. It costs a full fence on stores on x86
      (`xchg`/`mfence`). On ARMv8, seq_cst loads and stores use the same
      `ldar`/`stlr` as acquire/release, and those are RCsc so they don't
      reorder with each other.
* Hardware: **x86 is TSO**. Each core has a FIFO **store buffer**, so a
  core's later *load* can complete before its earlier *store* becomes
  visible (store->load reordering). All other orders hold, so acquire/release
  cost nothing extra on x86. **ARM/POWER are weakly ordered** and need real
  barriers (`ldar`/`stlr`). Code that "works on x86" breaks on Graviton or
  Apple Silicon.
* The classic litmus test, **store buffering (SB)**:

      T0: x = 1; r0 = y;        T1: y = 1; r1 = x;

  Under SC at least one thread sees the other's store, so `r0 = r1 = 0` is
  **impossible**. Under TSO both stores can sit in store buffers while both
  loads read the old values, so `r0 = r1 = 0` **happens**. `seq_cst` (an
  `mfence` between the store and the load) forbids it again.
  `sb_outcomes` enumerates both models exactly.
* Costs: an uncontended `lock xadd` is about 5-20 ns. Contended, the line
  ping-pongs (about 50-100+ ns per transfer). Atomics aren't "free locks":
  a hot shared atomic counter doesn't scale. Use per-thread counters and sum
  them.
* CAS loops: `while (!a.compare_exchange_weak(expected, f(expected))) {}`. The
  `weak` form may fail spuriously (LL/SC on ARM), so loop.

C++ -> Python
-------------
* Python exposes no memory orders. The GIL acts as a full barrier at every
  switch, so pure-Python code sees a sequentially consistent world. The
  free-threaded build keeps that illusion for built-in containers with
  internal per-object locks.
* What still matters in Python: **atomicity of compound operations**
  (lesson 4.1). A single bytecode on a builtin (`list.append`, `dict[k]=v`,
  `next(itertools.count())`) is effectively atomic under the GIL; `x += 1` is
  not. On the free-threaded build, `list`/`dict` keep per-object locks, but
  `itertools.count` isn't guaranteed thread-safe (use a `Lock`).
* Shared memory between processes (`multiprocessing.shared_memory` + NumPy)
  is real hardware memory with real orderings. Python can't issue fences, so
  use locks or `multiprocessing.Value` (which has a lock).

Say it out loud
---------------
"Atomic means indivisible, and ordering is separate. Release on the
publishing store and acquire on the observing load gives a happens-before
edge, so the payload is visible. x86 is TSO: only store-then-load to
different addresses can reorder, through the store buffer. That's why the
store-buffering test can return 0/0 without seq_cst."

Checkpoint
----------
Q: On x86, a writer stores `payload` then `ready` (both relaxed) and a reader
   spins on `ready` then reads `payload`. Correct on x86? On ARM?
A: It happens to work on x86 at the hardware level (TSO keeps store-store
   and load-load order), but the *compiler* may still reorder relaxed
   operations, and ARM hardware will. Use release/acquire, which compiles to
   plain moves on x86 anyway.
"""

from __future__ import annotations

import itertools
from collections import Counter

# A program is a list of ops per thread: ("st", var, value) | ("ld", var, reg) | ("fence",)
SB_TEST = [
    [("st", "x", 1), ("ld", "y", "r0")],
    [("st", "y", 1), ("ld", "x", "r1")],
]
SB_FENCED = [
    [("st", "x", 1), ("fence",), ("ld", "y", "r0")],
    [("st", "y", 1), ("fence",), ("ld", "x", "r1")],
]


def sb_outcomes(program, model: str = "SC") -> Counter[tuple]:
    """Every reachable (r0, r1) under SC or TSO (per-thread FIFO store buffers)."""
    results: Counter[tuple] = Counter()

    def explore(pcs, mem, bufs, regs):
        moved = False
        for t, ops in enumerate(program):
            # action 1: execute the next instruction
            if pcs[t] < len(ops):
                op = ops[pcs[t]]
                kind = op[0]
                if kind == "fence" and bufs[t]:
                    pass  # a fence waits until this thread's buffer is drained
                else:
                    npcs = list(pcs)
                    npcs[t] += 1
                    nmem, nbufs, nregs = dict(mem), [list(b) for b in bufs], dict(regs)
                    if kind == "st":
                        if model == "SC":
                            nmem[op[1]] = op[2]
                        else:
                            nbufs[t].append((op[1], op[2]))
                    elif kind == "ld":
                        forwarded = [v for var, v in bufs[t] if var == op[1]]  # store forwarding
                        nregs[op[2]] = forwarded[-1] if forwarded else mem[op[1]]
                    moved = True
                    explore(tuple(npcs), nmem, nbufs, nregs)
            # action 2 (TSO): drain the oldest buffered store to memory
            if bufs[t]:
                nmem, nbufs = dict(mem), [list(b) for b in bufs]
                var, v = nbufs[t].pop(0)
                nmem[var] = v
                moved = True
                explore(pcs, nmem, nbufs, regs)
        if not moved:
            results[(regs.get("r0"), regs.get("r1"))] += 1

    explore((0,) * len(program), {"x": 0, "y": 0}, [[] for _ in program], {})
    return results


def atomic_ticket_counter(n: int) -> list[int]:
    """next() on itertools.count is a single C call: effectively atomic under the GIL
    (an implementation detail; not guaranteed on the free-threaded build)."""
    import threading

    counter, seen, lock = itertools.count(), [], threading.Lock()

    def worker():
        local = [next(counter) for _ in range(n)]
        with lock:
            seen.extend(local)

    ts = [threading.Thread(target=worker) for _ in range(4)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return sorted(seen)


def main() -> None:
    for name, prog, model in (("SB under SC", SB_TEST, "SC"), ("SB under TSO", SB_TEST, "TSO"),
                              ("SB + fences under TSO", SB_FENCED, "TSO")):
        print(f"{name:>22}: reachable (r0, r1) = {sorted(sb_outcomes(prog, model))}")
    tickets = atomic_ticket_counter(1000)
    print("4 threads x 1000 tickets from itertools.count, unique:", len(set(tickets)) == len(tickets) == 4000)


def check() -> None:
    assert set(sb_outcomes(SB_TEST, "SC")) == {(0, 1), (1, 0), (1, 1)}
    assert (0, 0) in sb_outcomes(SB_TEST, "TSO")
    assert set(sb_outcomes(SB_FENCED, "TSO")) == {(0, 1), (1, 0), (1, 1)}
    assert atomic_ticket_counter(200) == list(range(800))


if __name__ == "__main__":
    main()
