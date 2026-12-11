"""The CPU Pipeline and Branch Prediction.

Source: https://algo.monster/courses/quant/quant_cpu_pipeline_branch_prediction
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"What is instruction-level parallelism? How does a modern branch predictor
learn patterns a 2-bit counter can't? What does a misprediction actually
throw away?"

Model
-----
* A modern core is **superscalar and out-of-order**. It fetches and decodes
  4-8 instructions per cycle, renames registers to remove false dependencies,
  and keeps a few hundred instructions in flight in the **reorder buffer
  (ROB)**. Each instruction executes when its inputs are ready, and they
  retire in program order. Throughput is limited by:
    - **dependency chains** (latency-bound: `sum += a[i]` has a 1-chain add;
      four independent accumulators can run about 4x faster, which is what
      compilers do with `-ffast-math` or what you do by hand);
    - execution ports and front-end bandwidth;
    - memory: a cache miss parks the ROB, and when it fills, everything stops.
* **Speculation**: at a branch, the front end predicts and keeps going. A
  misprediction flushes everything younger than the branch (potentially
  hundreds of instructions of work) and restarts fetch: about 15-20 cycles
  plus the lost work.
* Predictors, in increasing power:
    - **bimodal**: a 2-bit saturating counter per PC (lesson 1.6). It learns
      bias, not patterns. Alternating T,N,T,N defeats it;
    - **gshare**: index the counter table with PC XOR **global history** (the
      last h outcomes), so it learns patterns and correlations between
      branches. `gshare` below learns the alternating pattern perfectly;
    - **TAGE** (modern cores): several tables with geometric history lengths
      plus tags, picking the longest matching history. It learns long loops
      and correlated branches;
    - **BTB** (targets of taken/indirect branches), **RAS** (return address
      stack), and loop predictors.
  `p02_branch_predictor.py` (this module) is the full simulator problem.
* What you control: data-dependent unpredictable branches (sort or partition
  the data, go branchless), `[[likely]]`/`[[unlikely]]` for code layout (it
  doesn't change the dynamic predictor), PGO/BOLT for hot-path layout, and
  fewer, more predictable branches in hot loops. Spectre exists because of
  speculation, and its mitigations (retpolines, IBRS) make indirect branches
  slower.

C++ -> Python
-------------
* The CPython eval loop is one giant indirect dispatch (computed gotos) whose
  pattern depends on your bytecode. Interpreter-level branch behaviour is
  mostly outside your control, which is another reason heavy loops belong in
  NumPy or compiled code.
* ILP is visible in NumPy: `np.sum` uses pairwise summation with unrolled
  SIMD accumulators, much faster *and* more accurate than a naive dependent
  chain.
* `bimodal` vs `gshare` below are exact models you can reason with in an
  interview.

Say it out loud
---------------
"An out-of-order core keeps hundreds of instructions in flight and runs them
as dependencies allow, so dependency chains and cache misses set the speed.
Branches are predicted. gshare/TAGE use global history, so they learn
patterns that a per-branch counter can't. A misprediction flushes all younger
in-flight work, about 15-20 cycles plus what was thrown away."

Checkpoint
----------
Q: A branch alternates taken/not-taken forever. Which predictor gets ~100%?
A: History-based ones (gshare, TAGE). A 2-bit counter oscillates and can be
   wrong every time.
"""

from __future__ import annotations

import random


def bimodal(trace: list[bool], entries: int = 1024, pc: int = 0x40) -> int:
    table = [1] * entries
    misses = 0
    for taken in trace:
        i = pc % entries
        misses += (table[i] >= 2) != taken
        table[i] = min(3, table[i] + 1) if taken else max(0, table[i] - 1)
    return misses


def gshare(trace: list[bool], history_bits: int = 8, pc: int = 0x40) -> int:
    size = 1 << history_bits
    table, history, misses = [1] * size, 0, 0
    for taken in trace:
        i = (pc ^ history) & (size - 1)
        misses += (table[i] >= 2) != taken
        table[i] = min(3, table[i] + 1) if taken else max(0, table[i] - 1)
        history = ((history << 1) | taken) & (size - 1)
    return misses


def loop_trace(trip: int, repeats: int) -> list[bool]:
    """Inner loop branch: taken trip-1 times, then not taken (exit), repeated."""
    return ([True] * (trip - 1) + [False]) * repeats


def dependent_chain_sum(xs: list[float]) -> float:
    s = 0.0
    for x in xs:
        s += x  # every add waits for the previous one
    return s


def four_accumulators(xs: list[float]) -> float:
    a = b = c = d = 0.0
    n = len(xs) - len(xs) % 4
    for i in range(0, n, 4):  # four independent chains (ILP)
        a += xs[i]
        b += xs[i + 1]
        c += xs[i + 2]
        d += xs[i + 3]
    return (a + b) + (c + d) + sum(xs[n:])


def main() -> None:
    rng = random.Random(9)
    traces = {
        "always taken": [True] * 10_000,
        "alternating": [i % 2 == 0 for i in range(10_000)],
        "loop trip 5": loop_trace(5, 2_000),
        "random": [rng.random() < 0.5 for _ in range(10_000)],
    }
    for name, t in traces.items():
        print(f"{name:>13}: bimodal {bimodal(t):5} misses | gshare {gshare(t):5} misses (of {len(t)})")
    xs = [rng.random() for _ in range(100_000)]
    print("chain vs 4 accumulators (float results differ slightly: reassociation):",
          dependent_chain_sum(xs), four_accumulators(xs))


def check() -> None:
    alt = [i % 2 == 0 for i in range(1000)]
    assert bimodal(alt) >= 450 and gshare(alt) <= 10
    loop = loop_trace(5, 200)
    assert bimodal(loop) >= 190 and gshare(loop) <= 20
    assert bimodal([True] * 100) <= 1
    xs = [float(i) for i in range(1001)]
    assert dependent_chain_sum(xs) == four_accumulators(xs) == 500500.0


if __name__ == "__main__":
    main()
