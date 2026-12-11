"""Branches, Indirect Calls, and Inlining.

Source: https://algo.monster/courses/quant/quant_dispatch_and_branching_costs (C++)

Interview prompt
----------------
"Two O(n) loops with the same iteration count run at very different speeds
when one has an `if` or a callback. Why?"

Model
-----
* The CPU pipeline overlaps fetch, decode, execute and retire. At a
  conditional branch it **predicts** the outcome from history and runs ahead
  speculatively. A wrong guess flushes the pipeline and costs tens of cycles.
  So the cost of a branch depends on the data: 99% `AAPL` is nearly free, and
  a 50/50 random mix mispredicts about half the time.
* A direct call has its target in the instruction. An indirect call (function
  pointer, `std::function`, virtual) loads the target from memory and relies
  on the **BTB** to guess it. Targets that keep changing mispredict.
* The bigger cost of an indirect call: **no inlining**. The compiler can't see
  the callee, so it assumes any memory may change. It spills registers, reloads
  values, and stops optimizing across the call.
* Fixes: branchless selection (`total += buy ? qty : 0` compiles to `cmov`)
  when the data is really random. A predictable branch is often faster than
  `cmov`, because `cmov` always evaluates both sides. You can also sort or
  partition the batch so outcomes come in runs, and keep hot handlers concrete
  (direct calls, templates), leaving virtual or type-erased calls for cold
  paths.

C++ -> Python
-------------
* In pure Python, the interpreter's own dispatch (one indirect jump per
  bytecode) and refcounting dwarf one mispredicted `if`. Shuffled input still
  costs a little: about 25% on the `total_buy_branch` demo (3.12, Apple M-series).
  Branchless pure Python is *slower* because the generator and the multiply are
  extra bytecodes. The effect is large in C-level loops such as NumPy, pandas
  and Numba.
* NumPy's version of "branchless" is a boolean mask or `np.where`: compute both
  sides over the whole array and select. There are no per-element jumps and no
  per-element interpreter work.
* **Every Python call is an indirect call, and CPython 3.12 never inlines.**
  Since 3.11, though, the specializing adaptive interpreter (PEP 659) rewrites
  hot bytecodes with inline caches (`LOAD_ATTR_METHOD_*`,
  `LOAD_GLOBAL_MODULE`). That is CPython's version of a predicted indirect
  call, and it's why hoisting `append = out.append` barely matters on 3.12,
  while it was a real win on 3.10 and earlier. The changes that still pay off:
    - call a builtin that loops in C (`sum`, `map`, `max`, `sorted(key=...)`);
    - batch APIs: one call per array, not one per element (lesson 7's
      "invert the loop");
    - a compiler that does inline (Numba, Cython, mypyc);
    - keep call sites monomorphic. A site that sees many types de-specializes,
      which is the Python form of a BTB miss.
* `TwoBitPredictor` simulates a classic 2-bit saturating counter, which shows
  why sorted data predicts well. Module 5's Branch Predictor Simulator problem
  builds a full one.

Say it out loud
---------------
* "Same logic, one has an `if`, very different time?" -> "Branch prediction:
  predictable keeps the pipeline full, random mispredicts and flushes. I'd
  measure misses on the target machine."
* "Main cost of a function-pointer callback?" -> "Lost inlining: register
  reuse, constant propagation and dead-code removal across the call."
* "When to go branchless?" -> "When the outcome is genuinely unpredictable.
  If it's predictable, the branch is cheaper because it skips the untaken side."

Checkpoint: replacing a direct `apply_update(u)` with `handler(u)` mainly costs
you inlining and cross-call optimization, more than the pointer load.
"""

from __future__ import annotations

import random
import timeit

BUY, SELL = 0, 1


class TwoBitPredictor:
    """States 0,1 predict not-taken; 2,3 predict taken. One counter (no history)."""

    def __init__(self, state: int = 1) -> None:
        self.state = state

    def predict(self) -> bool:
        return self.state >= 2

    def update(self, taken: bool) -> None:
        self.state = min(3, self.state + 1) if taken else max(0, self.state - 1)


def mispredictions(outcomes: list[bool]) -> int:
    p, misses = TwoBitPredictor(), 0
    for taken in outcomes:
        misses += p.predict() != taken
        p.update(taken)
    return misses


def total_buy_branch(sides: list[int], qtys: list[int]) -> int:
    total = 0
    for side, qty in zip(sides, qtys):
        if side == BUY:
            total += qty
    return total


def total_buy_branchless(sides: list[int], qtys: list[int]) -> int:
    # `side == BUY` is a bool, i.e. 0/1, so this multiplies instead of jumping.
    return sum(qty * (side == BUY) for side, qty in zip(sides, qtys))


def total_buy_numpy(sides, qtys) -> int:
    import numpy as np

    return int(np.where(sides == BUY, qtys, 0).sum())  # both sides computed, then selected


def collect_attr_lookup(prices: list[int]) -> list[int]:
    out = []
    for p in prices:
        out.append(p * 2)  # looks up `.append` every iteration
    return out


def collect_hoisted(prices: list[int]) -> list[int]:
    out = []
    append = out.append  # lookup once (manual "inlining" of the dispatch)
    for p in prices:
        append(p * 2)
    return out


def collect_in_c(prices: list[int]) -> list[int]:
    return [p * 2 for p in prices]  # the loop runs in specialized bytecode, no method call


def _bench(fn, *args, number: int = 5) -> float:
    return min(timeit.repeat(lambda: fn(*args), number=number, repeat=5)) / number


def main() -> None:
    n = 200_000
    rng = random.Random(7)
    random_sides = [rng.randrange(2) for _ in range(n)]
    sorted_sides = sorted(random_sides)
    qtys = [rng.randrange(1, 500) for _ in range(n)]

    print("2-bit predictor mispredictions:")
    print(f"  sorted sides: {mispredictions([s == BUY for s in sorted_sides]):7,} of {n:,}")
    print(f"  random sides: {mispredictions([s == BUY for s in random_sides]):7,} of {n:,}")

    assert total_buy_branch(random_sides, qtys) == total_buy_branchless(random_sides, qtys)
    for label, sides in (("sorted", sorted_sides), ("random", random_sides)):
        b = _bench(total_buy_branch, sides, qtys)
        bl = _bench(total_buy_branchless, sides, qtys)
        print(f"pure Python {label}: branch {b / n * 1e9:5.1f} ns  branchless {bl / n * 1e9:5.1f} ns")
    try:
        import numpy as np
    except ImportError:
        pass
    else:
        s, q = np.array(random_sides), np.array(qtys)
        print(f"numpy np.where (random): {_bench(total_buy_numpy, s, q) / n * 1e9:5.2f} ns per element")

    prices = list(range(n))
    for fn in (collect_attr_lookup, collect_hoisted, collect_in_c):
        print(f"{fn.__name__:>20}: {_bench(fn, prices) / n * 1e9:5.1f} ns per element")


if __name__ == "__main__":
    main()
