"""Virtual Functions and Vtables.

Source: https://algo.monster/courses/quant/quant_virtual_functions_vtables (C++)

Interview prompt
----------------
"How does C++ pick which `on_update` to call for `s->on_update(update)`, and
what does that cost in a tight loop?"

Model
-----
* Each polymorphic class has one **vtable**, a static array of function
  pointers in `.rodata`. Each object carries a hidden 8-byte **vptr** at offset
  0. A class whose only member is an `int` grows from 4 to 16 bytes once it has
  a virtual method (4 + 8, padded to 16).
* A call is three steps: load the vptr from `*s`, load `vtable[slot]`, then
  `call *reg`. Lookup is by a fixed index, never a search by name. Both loads
  usually hit L1.
* The costs that matter are BTB mispredicts when consecutive objects have
  different types, and above all **lost inlining**. That means register
  spills, no constant propagation, and no auto-vectorization across the call.
* Fixes, from most to least static:
    1. templates: `run_strategy<Impl>(...)` is a direct call and can be inlined;
    2. `std::variant` + `std::visit`: a closed set of types stored inline,
       dispatched with a tag switch or jump table, and each branch can be
       inlined;
    3. invert the loop: one virtual `process_batch(updates)` per batch, with a
       direct inner loop.

C++ -> Python
-------------
* Python has no vtable. It has `type(obj).__mro__` plus a per-type attribute
  cache, and on 3.11+ an inline cache at each call site. A call site that sees
  one type stays specialized. A polymorphic site falls back to the generic
  lookup, which is the Python analog of the BTB problem.
* The per-object cost is the `__dict__` rather than a vptr. A plain instance
  carries a pointer to a separate dict. `__slots__` stores fields inline and
  drops the dict, which matters for millions of small objects.
* The three fixes translate as:
    1. templates -> nothing at runtime. The closest are code generation and
       Numba specializing a jitted function per argument type.
    2. variant/visit -> a type tag plus `match` or a dict of handlers keyed by
       type (`functools.singledispatch` is the library version);
    3. invert the loop -> this one carries over best. One call per batch, with
       the inner loop in NumPy or C. In Python it's often a 10-100x win.
* `run_virtual`, `run_tagged` and `run_batched` below compute identical results.

Say it out loud
---------------
* "What does a virtual call compile to?" -> "Load the vptr from offset 0, load
  the function pointer at a fixed vtable index, indirect call."
* "Why avoid virtuals on HFT hot paths?" -> "No inlining, so the call is an
  optimization barrier, and mixed types in a container mispredict the target."
* "Layout impact?" -> "8-byte vptr first, possibly more padding. One shared
  vtable per class in .rodata."
* "Polymorphism without virtuals?" -> "templates for compile-time types,
  variant + visit for a closed set."

Checkpoint: beyond the two loads, a virtual call is slow mainly because the
callee can't be inlined.
"""

from __future__ import annotations

import timeit
import tracemalloc
from functools import singledispatch


class Strategy:
    __slots__ = ("signal",)

    def __init__(self) -> None:
        self.signal = 0

    def on_update(self, price: int) -> None:  # the "virtual" method
        raise NotImplementedError

    def process_batch(self, prices) -> None:  # the inverted loop
        for p in prices:
            self.on_update(p)


class Momentum(Strategy):
    __slots__ = ()

    def on_update(self, price: int) -> None:
        self.signal += 1 if price > 19_050 else -1

    def process_batch(self, prices) -> None:
        try:
            import numpy as np
        except ImportError:
            return super().process_batch(prices)
        arr = np.asarray(prices)
        self.signal += int((arr > 19_050).sum() * 2 - arr.size)


class MeanReversion(Strategy):
    __slots__ = ()

    def on_update(self, price: int) -> None:
        self.signal += 1 if price < 19_050 else -1

    def process_batch(self, prices) -> None:
        try:
            import numpy as np
        except ImportError:
            return super().process_batch(prices)
        arr = np.asarray(prices)
        self.signal += int((arr < 19_050).sum() * 2 - arr.size)


def run_virtual(strategies: list[Strategy], prices: list[int]) -> list[int]:
    for p in prices:
        for s in strategies:
            s.on_update(p)  # dynamic dispatch per update per strategy
    return [s.signal for s in strategies]


def _momentum(s: Strategy, p: int) -> None:
    s.signal += 1 if p > 19_050 else -1


def _mean_rev(s: Strategy, p: int) -> None:
    s.signal += 1 if p < 19_050 else -1


HANDLERS = {Momentum: _momentum, MeanReversion: _mean_rev}  # a hand-made "vtable"


def run_tagged(strategies: list[Strategy], prices: list[int]) -> list[int]:
    """variant + visit: resolve the handler once per object, not per update."""
    bound = [(HANDLERS[type(s)], s) for s in strategies]
    for p in prices:
        for handler, s in bound:
            handler(s, p)
    return [s.signal for s in strategies]


def run_batched(strategies: list[Strategy], prices: list[int]) -> list[int]:
    for s in strategies:
        s.process_batch(prices)  # one dynamic call per batch
    return [s.signal for s in strategies]


@singledispatch
def describe(s: Strategy) -> str:
    return "generic strategy"


@describe.register
def _(s: Momentum) -> str:
    return "momentum"


@describe.register
def _(s: MeanReversion) -> str:
    return "mean reversion"


class PlainPoint:
    def __init__(self) -> None:
        self.x = 0


class SlottedPoint:
    __slots__ = ("x",)

    def __init__(self) -> None:
        self.x = 0


def per_object_bytes(cls: type, n: int = 10_000) -> float:
    """Average traced bytes per instance. (getsizeof(obj.__dict__) would force
    3.12's lazily created dict into existence and overstate the cost.)"""
    tracemalloc.start()
    objs = [cls() for _ in range(n)]
    size, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    del objs
    return size / n


def fresh() -> list[Strategy]:
    return [Momentum(), MeanReversion(), Momentum(), MeanReversion()]


def main() -> None:
    import random

    rng = random.Random(3)
    prices = [19_000 + rng.randrange(100) for _ in range(50_000)]
    results = {fn.__name__: fn(fresh(), prices) for fn in (run_virtual, run_tagged, run_batched)}
    assert len({tuple(r) for r in results.values()}) == 1, results
    print("signals:", results["run_virtual"])
    for fn in (run_virtual, run_tagged, run_batched):
        t = min(timeit.repeat(lambda: fn(fresh(), prices), number=3, repeat=3)) / 3
        print(f"{fn.__name__:>12}: {t * 1e3:7.2f} ms for {len(prices):,} updates x 4 strategies")
    print("singledispatch:", [describe(s) for s in fresh()[:2]])
    print(f"bytes per object: plain {per_object_bytes(PlainPoint):.0f}, __slots__ {per_object_bytes(SlottedPoint):.0f}")


if __name__ == "__main__":
    main()
