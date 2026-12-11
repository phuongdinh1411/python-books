"""Copies, Moves, and Object Layout.

Source: https://algo.monster/courses/quant/quant_copy_move_and_object_layout (C++)

Interview prompt
----------------
"When you pass `MarketUpdate` or `Order` by value, what gets copied, and why
is `sizeof(MarketUpdate)` 32 and not 28?"

Model
-----
* `void on_update(MarketUpdate u)` creates a new object: it copies from an
  lvalue, can move from `std::move(x)`, and builds a prvalue in place.
  `const MarketUpdate&` binds to the caller's object.
* Layout: each field starts at a multiple of its alignment. alignof(struct) is
  the largest field alignment, and sizeof rounds up to it. `MarketUpdate` has
  fields ending at 8, 16, 24, 28, plus 4 bytes of tail padding, so 32. One
  extra int32 fits in that tail padding. A second one pushes the size to 40.
* `sizeof` lies once a type owns heap data. `Order{id, vector<Fill>}` has the
  same sizeof with 3 fills or 1,000, but its copy constructor allocates a new
  buffer and copies every Fill (a **deep copy**).
* A move steals the buffer pointer in O(1). The source is "valid but
  unspecified". `std::move` is only a cast to an xvalue, and the move
  constructor does the actual work. `const` objects silently copy.
* `return tmp;` uses NRVO or an implicit move. Don't write `return std::move(tmp)`,
  because that blocks NRVO.
* `for (Order o : orders)` deep-copies every element. Use `const Order&`.

C++ -> Python
-------------
Python is the mirror image: **nothing copies unless you ask.**

    C++                               Python
    pass by value (copy)              never happens implicitly
    const T& (borrow)                 every argument and every `for x in xs`
    T b = a;   (copy)                 b = a  -> alias, NOT a copy
    shallow copy                      copy.copy(a), a[:], list(a), dict(a)
    deep copy (copy ctor)             copy.deepcopy(a)  (cost ~ object graph)
    T b = std::move(a);               b = a; a = <fresh/empty>  (see move_order)
    sizeof / offsetof                 ctypes.sizeof / Struct.field.offset

So C++'s performance trap (accidental copies) turns into Python's correctness
trap: **accidental sharing**. A callee that mutates `u.price` changes the
caller's object. Value semantics come from immutable types (`tuple`,
`NamedTuple`, `@dataclass(frozen=True)`).

Layout gotcha: `struct.calcsize("@Q8sqi")` is **28**. The struct module adds
alignment padding between fields but no tail padding. Append `0q` to force
alignment to 8 and you get the real 32. `ctypes.Structure` does apply the C
ABI, so `ctypes.sizeof` gives 32 directly.

Say it out loud
---------------
* "Is pass-by-value expensive?" -> "Check sizeof and what the copy ctor does.
  Flat struct: copy inline bytes. Owns a vector: allocate and copy every
  element."
* "What does std::move do?" -> "It's a cast to an xvalue so the move overload
  can be chosen. The move constructor does the transfer."
* "Why is sizeof bigger than the fields?" -> "Alignment padding: 28 bytes of
  fields plus 4 bytes of tail padding."
* "`for (Order o : orders)`?" -> "A copy per iteration. Bind `const Order&`."

Checkpoint: `Order b = std::move(a)` with 1,000 fills transfers the buffer in
O(1) and leaves `a` valid but unspecified.
"""

from __future__ import annotations

import copy
import ctypes
import struct
import timeit
from dataclasses import dataclass, field


class MarketUpdate(ctypes.Structure):
    _fields_ = [
        ("sequence", ctypes.c_uint64),
        ("symbol", ctypes.c_char * 8),
        ("price", ctypes.c_int64),
        ("qty", ctypes.c_int32),
    ]


class MarketUpdatePlusOne(ctypes.Structure):
    _fields_ = MarketUpdate._fields_ + [("exchange_id", ctypes.c_int32)]


class MarketUpdatePlusTwo(ctypes.Structure):
    _fields_ = MarketUpdatePlusOne._fields_ + [("venue_id", ctypes.c_int32)]


def layout(cls: type[ctypes.Structure]) -> list[tuple[str, int, int]]:
    """(name, offset, size) for every field, plus ('<pad>', offset, size) gaps."""
    out, end = [], 0
    for name, _ in cls._fields_:
        desc = getattr(cls, name)
        if desc.offset > end:
            out.append(("<pad>", end, desc.offset - end))
        out.append((name, desc.offset, desc.size))
        end = desc.offset + desc.size
    if ctypes.sizeof(cls) > end:
        out.append(("<pad>", end, ctypes.sizeof(cls) - end))
    return out


# The struct-module trap: native mode pads between fields but not at the tail.
STRUCT_FMT_NO_TAIL = "@Q8sqi"
STRUCT_FMT_WITH_TAIL = "@Q8sqi0q"  # "0q" = align the end to int64


@dataclass
class Fill:
    price: int
    qty: int


@dataclass
class Order:
    id: int
    fills: list[Fill] = field(default_factory=list)


def make_order(n_fills: int) -> Order:
    return Order(7, [Fill(19_010 + i, 100) for i in range(n_fills)])


def copy_order(a: Order) -> Order:
    """C++ `Order b = a;`: new buffer and a copy of every Fill. O(fills)."""
    return copy.deepcopy(a)


def move_order(a: Order) -> Order:
    """C++ `Order b = std::move(a);`: steal the buffer, leave `a` valid. O(1)."""
    b = Order(a.id, a.fills)
    a.fills = []  # Python has no moved-from state; we choose "empty"
    return b


def on_update_mutates(u: dict) -> None:
    u["price"] = 0  # Python passes a reference: this edits the caller's dict


def main() -> None:
    for cls in (MarketUpdate, MarketUpdatePlusOne, MarketUpdatePlusTwo):
        print(f"{cls.__name__:>20}: sizeof {ctypes.sizeof(cls):2} alignof {ctypes.alignment(cls)}")
    for row in layout(MarketUpdate):
        print("   ", row)
    print(f"struct.calcsize({STRUCT_FMT_NO_TAIL!r}) = {struct.calcsize(STRUCT_FMT_NO_TAIL)}  (no tail padding!)")
    print(f"struct.calcsize({STRUCT_FMT_WITH_TAIL!r}) = {struct.calcsize(STRUCT_FMT_WITH_TAIL)}")

    for n in (3, 1000):
        a = make_order(n)
        t_copy = min(timeit.repeat(lambda: copy_order(a), number=20, repeat=3)) / 20
        t_move = min(timeit.repeat(lambda: move_order(Order(a.id, a.fills)), number=20, repeat=3)) / 20
        print(f"{n:5} fills: deep copy {t_copy * 1e6:8.1f} us   move {t_move * 1e6:6.2f} us")

    u = {"price": 19_010}
    on_update_mutates(u)
    print("caller's update after callee mutated its 'copy':", u)


if __name__ == "__main__":
    main()
