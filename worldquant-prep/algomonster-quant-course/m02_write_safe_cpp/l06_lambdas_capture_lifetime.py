"""Lambdas and Capture Lifetime.

Source: https://algo.monster/courses/quant/quant_lambdas_capture_lifetime
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"This timer callback crashes once a week in production:
`timer.schedule([&]{ book.cancel(order_id); });`. Why?"

Model
-----
* A lambda is an unnamed class. Its captures are data members, and its body
  is `operator()`. `sizeof(closure)` is the sum of the captures, which decides
  whether a `std::function` heap-allocates (lesson 1.8).
* Capture modes and their lifetimes:
    - `[x]` / `[=]`: copies at creation. Safe after the scope ends. Note that
      `[=]` inside a member function captures **`this`** (a pointer) and not
      the members (deprecated in C++20; write `[this]` or `[*this]`).
    - `[&x]` / `[&]`: references. They dangle once the enclosing scope ends.
      They're fine only for lambdas that run synchronously (an `std::sort`
      comparator, an immediate `for_each`).
    - `[this]`: a raw pointer to the object. It dangles if the object dies
      before the callback runs, which is the usual async bug.
    - `[*this]` (C++17): copies the object.
    - init-capture `[buf = std::move(buf)]`: moves ownership into the closure.
    - `[self = shared_from_this()]` or `[weak = weak_from_this()]`: keep alive
      vs check alive. Prefer weak plus `lock()` for callbacks that may outlive
      their owner.
* **The rule: any lambda that escapes (stored, queued, sent to another
  thread, scheduled) captures by value or by owning handle, never by
  reference.**
* The weekly crash: `[&]` captured the *local* `order_id` (and `book` by
  reference). The timer fires after the function returned, and reading the
  dead stack slot is UB. It usually reads stale-but-right bytes, which is why
  it's rare.
* `mutable` lets the closure modify its by-value copies. Each copy of the
  closure has its own state.

C++ -> Python
-------------
* Python closures capture **variables, not values** (cells), with late
  binding. `[lambda: i for i in range(3)]` all return 2, which is Python's
  equivalent of a capture-lifetime bug: the loop variable kept changing after
  capture. Fix it with a default argument (`lambda i=i: i`) or
  `functools.partial`.
* There's no dangling, but there is **unintended retention**. A stored
  callback `lambda: self.on_timer()` keeps `self` (and everything it
  references) alive for as long as the scheduler holds it. That's a
  memory-leak pattern in event loops and pub/sub. Use `weakref.WeakMethod`
  for subscriber callbacks, the analogue of `weak_from_this()`.
* Cells make this subtle: `lambda: s.fire()` captures the *variable* `s`,
  so `del s` in the enclosing scope empties the cell and the callback later
  raises `NameError`. A bound method `s.fire` holds the object itself.

Say it out loud
---------------
"Escaping lambdas capture by value or by owning/weak handle. `[&]` is only for
synchronous use. In member functions I write the capture explicitly; `[=]`
quietly captures `this`. For callbacks that may outlive their owner I capture
a weak_ptr and lock() on entry."

Checkpoint
----------
Q: `void Strategy::arm() { timer.after(1ms, [=]{ fire(); }); }` and the
   Strategy is destroyed after 0.5 ms. Safe?
A: No. `[=]` captured `this`, and `fire()` runs on a destroyed object.
   Capture `weak_from_this()` and return early if `lock()` fails, or cancel
   the timer in the destructor.
"""

from __future__ import annotations

import functools
import gc
import weakref


def late_binding() -> list[int]:
    return [f() for f in [lambda: i for i in range(3)]]


def early_binding_default() -> list[int]:
    return [f() for f in [lambda i=i: i for i in range(3)]]


def early_binding_partial() -> list[int]:
    return [f() for f in [functools.partial(lambda i: i, i) for i in range(3)]]


class Scheduler:
    def __init__(self) -> None:
        self.callbacks: list = []

    def after(self, cb) -> None:
        self.callbacks.append(cb)

    def fire_all(self) -> list:
        out = []
        for cb in self.callbacks:
            if isinstance(cb, weakref.WeakMethod):
                method = cb()
                out.append(method() if method is not None else "owner gone, skipped")
            else:
                out.append(cb())
        return out


class Strategy:
    def __init__(self, name: str) -> None:
        self.name = name

    def fire(self) -> str:
        return f"{self.name} fired"


def strong_capture_retains() -> bool:
    sched = Scheduler()
    s = Strategy("strong")
    sched.after(s.fire)  # a bound method owns `self`, like [self = shared_from_this()]
    probe = weakref.ref(s)
    del s
    gc.collect()
    return probe() is not None  # still alive: retained by the scheduler


def weak_capture() -> list:
    sched = Scheduler()
    s = Strategy("weak")
    sched.after(weakref.WeakMethod(s.fire))  # weak_from_this() + lock()
    del s
    gc.collect()
    return sched.fire_all()


def main() -> None:
    print("late binding:   ", late_binding())
    print("default arg fix:", early_binding_default())
    print("partial fix:    ", early_binding_partial())
    print("strong capture keeps the strategy alive after del:", strong_capture_retains())
    print("WeakMethod callback after the strategy died:", weak_capture())


def check() -> None:
    assert late_binding() == [2, 2, 2]
    assert early_binding_default() == early_binding_partial() == [0, 1, 2]
    assert strong_capture_retains()
    assert weak_capture() == ["owner gone, skipped"]


if __name__ == "__main__":
    main()
