"""Templates, Forwarding, and std::variant.

Source: https://algo.monster/courses/quant/quant_templates_generic_programming
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"How do templates give you polymorphism without virtual calls? What is
perfect forwarding for? When would you use std::variant instead of a class
hierarchy?"

Model
-----
* **Templates are compile-time code generation.** `template <class Handler>
  void run(Handler& h)` is stamped out per concrete type (monomorphization),
  so `h.on_update(u)` is a direct, inlinable call. Costs: compile time and
  code size (i-cache pressure if you instantiate many large functions).
  Errors are clearer with C++20 **concepts** (`template <MarketHandler H>`).
* **CRTP** (`struct Momentum : StrategyBase<Momentum>`) gives static "virtual"
  dispatch: the base calls `static_cast<Derived*>(this)->impl()`.
* **Forwarding references** (`T&&` in a deduced context) plus
  `std::forward<T>(x)` pass arguments on with their value category intact.
  That's how `emplace_back(args...)` constructs in place and how wrappers
  avoid extra copies. Forward each argument once; after you forward, treat it
  as moved-from.
* **`std::variant<A, B, C>`**: a type-safe tagged union. Storage is the
  largest alternative plus a tag, inline with no heap. `std::visit` dispatches
  through a jump table on the tag. Each branch knows its concrete type and can
  be inlined. It's ideal for **closed sets**: message types in a feed
  protocol, order events, strategy kinds known at build time. Watch for size:
  one huge alternative makes every element huge (box the rare big one).
* Choosing:
    - open set, plugins, cold path: virtual;
    - closed set, mixed in one container, hot path: variant + visit;
    - type known at the call site: templates or concepts;
    - you need the abstraction to be erased at a boundary: `std::function`
      or type erasure (lesson 1.8).

C++ -> Python
-------------
* Python generics (`list[T]`, `TypeVar`, `Protocol`) are **erased at
  runtime**. They're checked by mypy/pyright, generate no code, and run no
  faster. `Protocol` is the closest thing to a C++20 concept: structural, no
  inheritance needed.
* variant + visit is a **tagged union of dataclasses plus `match`**, with
  exhaustiveness checked statically via `assert_never`. That's the feed
  decoder shape below.
* Forwarding: `*args, **kwargs` passthrough. There are no value categories to
  preserve; just don't copy mutable arguments by accident.
* Real monomorphization exists in Numba (one compiled specialization per
  argument type signature) and Cython fused types.

Say it out loud
---------------
"Templates stamp out a version per type, so calls are direct and inlinable,
at the cost of compile time and code size. variant stores a closed set inline
with a tag, and visit jumps on the tag to code that knows the concrete type.
I use it for protocol message types. Perfect forwarding keeps value
categories so emplace constructs in place."

Checkpoint
----------
Q: `std::variant<Add, Cancel, Exec>` where Add is 40 bytes and the others 16.
   What's sizeof roughly, and what if you add a 4 KB Snapshot alternative?
A: About 48 (40 + tag, aligned). With Snapshot every element becomes ~4 KB.
   Hold the rare large alternative by pointer or in a separate path.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Union

try:
    from typing import assert_never
except ImportError:  # Python < 3.11
    from typing_extensions import assert_never  # type: ignore


@dataclass(frozen=True, slots=True)
class Add:
    order_id: int
    side: str
    price: int
    qty: int


@dataclass(frozen=True, slots=True)
class Cancel:
    order_id: int


@dataclass(frozen=True, slots=True)
class Exec:
    order_id: int
    qty: int


Message = Union[Add, Cancel, Exec]  # the closed set: std::variant<Add, Cancel, Exec>


class Book:
    def __init__(self) -> None:
        self.orders: dict[int, list] = {}
        self.volume = 0

    def apply(self, msg: Message) -> None:  # std::visit
        match msg:
            case Add(order_id=oid, side=side, price=px, qty=q):
                self.orders[oid] = [side, px, q]
            case Cancel(order_id=oid):
                self.orders.pop(oid, None)
            case Exec(order_id=oid, qty=q):
                self.orders[oid][2] -= q
                self.volume += q
                if self.orders[oid][2] == 0:
                    del self.orders[oid]
            case _:
                assert_never(msg)


class MarketHandler(Protocol):  # a "concept": structural, no base class
    def on_message(self, msg: Message) -> None: ...


class CountingHandler:
    def __init__(self) -> None:
        self.counts: dict[str, int] = {}

    def on_message(self, msg: Message) -> None:
        name = type(msg).__name__
        self.counts[name] = self.counts.get(name, 0) + 1


def run(handler: MarketHandler, msgs: list[Message]) -> None:
    for m in msgs:
        handler.on_message(m)


def emplace(container: list, cls, *args, **kwargs):
    """emplace_back: forward the constructor arguments, build in place."""
    obj = cls(*args, **kwargs)
    container.append(obj)
    return obj


def variant_sizeof(alternatives: dict[str, int], tag: int = 1, align: int = 8) -> int:
    raw = max(alternatives.values()) + tag
    return (raw + align - 1) // align * align


FEED: list[Message] = [Add(1, "B", 19_010, 100), Add(2, "S", 19_012, 50), Exec(1, 40), Cancel(2), Exec(1, 60)]


def main() -> None:
    book = Book()
    for m in FEED:
        book.apply(m)
    print("live orders:", book.orders, "| executed volume:", book.volume)
    h = CountingHandler()
    run(h, FEED)
    print("handler counts:", h.counts)
    print("sizeof variant<Add40, Cancel16, Exec16> ~", variant_sizeof({"Add": 40, "Cancel": 16, "Exec": 16}))
    print("... plus Snapshot 4096 ~", variant_sizeof({"Add": 40, "Snapshot": 4096}))
    msgs: list[Message] = []
    emplace(msgs, Add, 3, "B", price=19_000, qty=10)
    print("emplaced:", msgs)


def check() -> None:
    book = Book()
    for m in FEED:
        book.apply(m)
    assert book.orders == {} and book.volume == 100
    h = CountingHandler()
    run(h, FEED)
    assert h.counts == {"Add": 2, "Exec": 2, "Cancel": 1}
    assert variant_sizeof({"a": 40, "b": 16}) == 48
    msgs: list = []
    assert emplace(msgs, Cancel, order_id=9) == Cancel(9) and msgs == [Cancel(9)]


if __name__ == "__main__":
    main()
