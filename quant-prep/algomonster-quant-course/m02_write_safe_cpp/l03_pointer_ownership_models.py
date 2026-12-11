"""Raw Pointers, unique_ptr, shared_ptr, and weak_ptr.

Source: https://algo.monster/courses/quant/quant_pointer_ownership_models
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"When do you use unique_ptr vs shared_ptr vs a raw pointer? What does copying
a shared_ptr cost on a hot path?"

Model
-----
* **Ownership is a design decision.** The pointer type documents it:
    - `T*` / `T&`: non-owning **borrow**. The caller guarantees the lifetime.
      This is the default for function parameters.
    - `unique_ptr<T>`: sole owner, move-only. It's the size of a raw pointer
      (with a stateless deleter) and costs nothing. This is the default for
      owning heap objects.
    - `shared_ptr<T>`: shared ownership through a **control block** holding a
      strong count, a weak count and the deleter. `make_shared` puts the
      object and the control block in one allocation; `shared_ptr<T>(new T)`
      makes two.
    - `weak_ptr<T>`: a non-owning observer of a shared object. `lock()`
      returns a shared_ptr or empty. It breaks cycles (parent owns child,
      child weakly references parent).
* **shared_ptr costs**: every copy and destroy is an **atomic** increment or
  decrement (thread-safe counts). Uncontended that's about 5-20 ns. When
  several cores copy the same shared_ptr, the control block's cache line
  ping-pongs (Module 5 MESI). Passing `shared_ptr<T>` by value into a
  per-message callback is a classic hidden cost. Pass `const T&` or `T*` when
  the callee doesn't need to own it.
* The control block is freed when the weak count reaches 0. The object is
  destroyed when the strong count reaches 0. With `make_shared`, a lingering
  `weak_ptr` keeps the whole allocation (including the object's memory)
  alive.
* HFT guidance: ownership is set up at startup (unique_ptr, or arenas and
  pools), and the hot path passes references and indices. shared_ptr belongs
  to cold paths such as configuration snapshots that are swapped atomically.

C++ -> Python
-------------
* **Every Python reference is a shared_ptr.** `ob_refcnt` is the strong count
  and `sys.getrefcount` shows it. With the GIL the counts aren't atomic,
  because the GIL serializes them. The free-threaded build (3.13t) uses
  *biased* reference counting: non-atomic for the owning thread, atomic for
  everyone else. That's the same trade-off as above.
* `weakref.ref` is `weak_ptr`, and calling it is `lock()`. `weakref.WeakValueDictionary`
  is a cache that doesn't extend lifetimes.
* Cycles: C++ leaks a shared_ptr cycle forever, while Python's cyclic GC
  eventually collects it (at an unpredictable time). Use weakrefs for
  back-pointers in both languages.
* There's no unique_ptr. Single ownership in Python is a convention:
  one owner holds the reference and everyone else gets a weakref, an id, or
  a context manager.

Say it out loud
---------------
"unique_ptr by default, a raw pointer or reference to borrow, shared_ptr only
when lifetime is genuinely shared and unknowable, and weak_ptr to observe or
to break cycles. Copying a shared_ptr is an atomic RMW on a shared cache line,
so on the hot path I pass references."

Checkpoint
----------
Q: A callback `void on_md(std::shared_ptr<Book> b)` is invoked 10M times per
   second from 4 threads. What does it cost, and what's the fix?
A: Two atomic RMWs per call (copy and destroy) on one contended control-block
   line, which ping-pongs between cores. Take `const Book&` and keep
   ownership outside the loop.
"""

from __future__ import annotations

import gc
import sys
import weakref
from dataclasses import dataclass


@dataclass
class ControlBlockModel:
    strong: int = 1
    weak: int = 0
    atomic_ops: int = 0
    object_alive: bool = True
    block_alive: bool = True

    def copy_strong(self) -> None:
        self.strong += 1
        self.atomic_ops += 1

    def drop_strong(self) -> None:
        self.strong -= 1
        self.atomic_ops += 1
        if self.strong == 0:
            self.object_alive = False
            self._maybe_free_block()

    def make_weak(self) -> None:
        self.weak += 1
        self.atomic_ops += 1

    def drop_weak(self) -> None:
        self.weak -= 1
        self.atomic_ops += 1
        self._maybe_free_block()

    def _maybe_free_block(self) -> None:
        if self.strong == 0 and self.weak == 0:
            self.block_alive = False


def callback_cost(calls: int, by_value: bool) -> int:
    cb = ControlBlockModel()
    for _ in range(calls):
        if by_value:
            cb.copy_strong()  # parameter construction
            cb.drop_strong()  # parameter destruction
    return cb.atomic_ops


class Parent:
    def __init__(self) -> None:
        self.children: list[Child] = []


class Child:
    def __init__(self, parent: Parent) -> None:
        self.parent = weakref.ref(parent)  # weak back-pointer: no cycle


def weak_back_pointer_frees_parent() -> bool:
    p = Parent()
    p.children.append(Child(p))
    alive = weakref.ref(p)
    gc.disable()
    try:
        del p
        return alive() is None  # freed by refcount alone, no GC needed
    finally:
        gc.enable()


def main() -> None:
    print("atomic RMWs for 1M callbacks: by value", callback_cost(1_000_000, True),
          "| by const&", callback_cost(1_000_000, False))
    cb = ControlBlockModel()
    cb.make_weak()
    cb.drop_strong()
    print("after last shared_ptr dies with a weak_ptr alive: object", cb.object_alive, "block", cb.block_alive)
    cb.drop_weak()
    print("after the weak_ptr dies: block", cb.block_alive)
    obj = object()
    base = sys.getrefcount(obj)
    refs = [obj, obj, obj]
    print("sys.getrefcount grew by", sys.getrefcount(obj) - base, "for", len(refs), "list slots")
    print("weak back-pointer lets refcounting free the parent:", weak_back_pointer_frees_parent())


def check() -> None:
    assert callback_cost(10, True) == 20 and callback_cost(10, False) == 0
    cb = ControlBlockModel()
    cb.make_weak()
    cb.drop_strong()
    assert not cb.object_alive and cb.block_alive
    cb.drop_weak()
    assert not cb.block_alive
    assert weak_back_pointer_frees_parent()


if __name__ == "__main__":
    main()
