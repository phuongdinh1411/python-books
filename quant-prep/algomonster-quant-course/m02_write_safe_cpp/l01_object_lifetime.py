"""Object Lifetime: When C++ Objects Begin and End.

Source: https://algo.monster/courses/quant/quant_cpp_lifetime_model (C++)

Interview prompt
----------------
"What happens when a pointer outlives the stack variable it points to?" and
"Why does this `string_view` dangle?"

Model
-----
* On return the stack pointer moves back and the bytes stay where they are.
  A dangling pointer often reads correct-looking data until the next call
  frame overwrites it. That's why the bug passes tests and fails in
  production. Catch it with
  `-fsanitize=address -fsanitize-address-use-after-scope`.
* Locals are destroyed in **reverse construction order (LIFO)**, so an object
  built later (a view or guard) can safely use an earlier one in its
  destructor.
* A temporary dies at the end of its full expression (the `;`):
  `std::string_view sv = build_full_ticker(...);` dangles immediately.
  Binding a temporary directly to a local `const auto&` or `auto&&` extends its
  life, but never across a return and never through a view's constructor.
* Pointers and references are plain addresses with no ownership. Return by
  value instead. C++17 guarantees elision for prvalues (`return parse();`).
  NRVO for named locals is optional, and it falls back to a move.
  `return std::move(x)` blocks NRVO.

C++ -> Python
-------------
CPython frees an object when its **reference count** reaches zero. A name, a
container slot or a view all hold a reference, so there are no dangling
pointers in safe Python. Lifetime bugs come back in other forms:

    C++ hazard                         Python version
    dangling pointer to a dead local   impossible: the reference keeps it alive
    view outliving its buffer          a memoryview/NumPy view *pins* the buffer:
                                       resizing a bytearray with live exports
                                       raises BufferError; v.base keeps arrays alive
    pointer to a moved/freed object    a weakref.ref() returns None after death
    LIFO destructor order              NOT guaranteed for locals: CPython 3.12-3.13
                                       clears a frame's locals in declaration order
                                       (a, then b); 3.14 clears them in reverse. It's
                                       an implementation detail that changed. If order
                                       matters, use `with` / ExitStack (LIFO).
    temporary dies at `;`              an unnamed result's refcount hits 0 right away
    lifetime extension (const auto&)   just bind a name
    deterministic destruction          only without cycles; cycles wait for gc
    stale iterator/index               index into a list that was mutated since
                                       (Module 2's container-invalidation lesson)

So: **don't use `__del__` for cleanup ordering.** Use context managers, which
are Python's RAII and give scoped LIFO teardown, including on exceptions.

Return values: Python returns a reference, so there is no copy and no NRVO
question. Returning a view of a local buffer is safe because the view holds
the buffer.

Say it out loud
---------------
* "Pointer outlives a stack variable?" -> "The address stays, the frame is
  reclaimed, the next call overwrites it. It's UB. ASan with use-after-scope
  catches it."
* "Why LIFO?" -> "Later objects often depend on earlier ones, so the earlier
  ones must outlive them."
* "Where do temporary lifetime bugs bite?" -> "string_view/span bound to a
  by-value return. It dies at the semicolon."
* "Elision vs NRVO?" -> "prvalue returns are guaranteed (works for non-movable
  types). Named returns are optional NRVO with a move fallback."

Checkpoint: returning a `string_view` into a local `std::string` gives the
caller a view of freed storage, which is UB, because views don't own anything.
"""

from __future__ import annotations

import gc
import weakref
from contextlib import ExitStack

LOG: list[str] = []


class Tracer:
    def __init__(self, ident: int) -> None:
        self.ident = ident
        LOG.append(f"construct {ident}")

    def __del__(self) -> None:
        LOG.append(f"destruct {self.ident}")


def make_temp(ident: int) -> Tracer:
    return Tracer(ident)


def local_teardown_order() -> list[str]:
    """Unspecified in Python: CPython 3.12-3.13 frees 1 then 2, 3.14 frees 2 then 1
    (C++ always 2 first). Don't depend on it; use ExitStack."""
    LOG.clear()

    def handle() -> None:
        a = Tracer(1)  # noqa: F841
        b = Tracer(2)  # noqa: F841

    handle()
    return LOG.copy()


def scoped_lifo_order() -> list[str]:
    """ExitStack gives C++'s LIFO teardown explicitly, even on exceptions."""
    order: list[str] = []
    with ExitStack() as stack:
        for name in ("buffer", "view", "guard"):
            order.append(f"acquire {name}")
            stack.callback(order.append, f"release {name}")
    return order


def temporary_lifetime() -> list[str]:
    LOG.clear()
    make_temp(10)  # unnamed result: refcount hits 0 at once (dies "at the ;")
    LOG.append("after temp statement")
    extended = make_temp(20)  # binding a name = lifetime extension
    LOG.append(f"still alive: {extended.ident}")
    del extended
    LOG.append("after del")
    return LOG.copy()


def view_pins_buffer() -> str:
    buf = bytearray(b"AAPL.NASDAQ")
    view = memoryview(buf)[:4]
    try:
        buf.extend(b"!")  # C++: the buffer reallocates and `view` dangles
    except BufferError as exc:
        return f"BufferError: {exc}"
    finally:
        view.release()
    return "resized (no live view)"


def returned_view_is_safe() -> bytes:
    def build_full_ticker(exchange: str, symbol: str) -> memoryview:
        local = bytearray(f"{symbol}.{exchange}".encode())
        return memoryview(local)  # C++: dangling. Python: the view owns a reference

    return bytes(build_full_ticker("NASDAQ", "AAPL"))


def weakref_after_death() -> tuple[bool, bool]:
    t = Tracer(99)
    ref = weakref.ref(t)
    alive_before = ref() is not None
    del t
    return alive_before, ref() is None


def cycle_delays_destruction() -> tuple[bool, bool]:
    class Node:
        pass

    a, b = Node(), Node()
    a.peer, b.peer = b, a  # reference cycle: refcounts never reach 0
    ref = weakref.ref(a)
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        del a, b
        survived_del = ref() is not None
        gc.collect()
        freed_by_gc = ref() is None
    finally:
        if gc_was_enabled:
            gc.enable()
    return survived_del, freed_by_gc


def stale_index() -> str:
    """The Python form of a dangling handle: an index outliving a mutation."""
    orders = ["o101", "o102", "o103"]
    latest = orders.index("o102")  # handle = 1
    orders.pop(0)  # erase shifts elements
    return orders[latest]  # now "o103": no crash, wrong order


def main() -> None:
    print("locals in a function:", local_teardown_order())
    print("ExitStack:           ", scoped_lifo_order())
    print("temporaries:         ", temporary_lifetime())
    print("view vs resize:      ", view_pins_buffer())
    print("returned view:       ", returned_view_is_safe())
    print("weakref alive/dead:  ", weakref_after_death())
    print("cycle (alive after del, freed by gc):", cycle_delays_destruction())
    print("stale index now names:", stale_index())


if __name__ == "__main__":
    main()
