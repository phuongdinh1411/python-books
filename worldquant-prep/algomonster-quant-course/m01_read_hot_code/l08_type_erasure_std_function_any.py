"""Type Erasure with std::function and std::any.

Source: https://algo.monster/courses/quant/quant_type_erasure_std_function_any
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"You store strategy callbacks as `std::function<void(const MarketUpdate&)>`.
What does that cost per call, and when does constructing or copying one hit
the heap?"

Model
-----
* **Type erasure** hides a concrete type behind a fixed interface. A
  `std::function` holds two things: storage for the callable and a pointer to
  a small manager/invoker table (a hand-made vtable).
* **Storage**: the implementation reserves an inline buffer (it's
  implementation-defined): 16 bytes in libstdc++, 24 in libc++, and about 56
  in MSVC. Conditions differ too: libstdc++ stores inline only if the callable
  fits *and* is trivially copyable, while libc++/MSVC need it to fit and be
  nothrow-move-constructible. A
  bigger capture, such as a lambda holding a `std::string` and two doubles,
  is heap-allocated at construction **and on every copy**.
* **Call**: an indirect call through the invoker, plus a null check (it throws
  `bad_function_call` when empty). The compiler can't inline it, the same
  barrier as a virtual call (lesson 7).
* **std::any** works the same way for values: a small buffer, a heap fallback,
  and an `any_cast<T>` that compares type ids at runtime.
* Alternatives on the hot path:
    - a template parameter `F&&`: direct call, inlinable (the best option);
    - `function_ref` (C++26 `std::function_ref`): non-owning, never allocates;
    - `std::move_only_function` (C++23): no copy, so no copy-allocations;
    - a fixed-capacity `inplace_function<Sig, N>` that won't compile if the
      callable doesn't fit (this is the Small-Buffer Callable problem,
      `p04_small_buffer_callable.py`);
    - `std::variant` over a closed set of handlers.
* Rule: type-erase at the edges (configuration, wiring, cold paths), and use
  concrete types inside the loop.

C++ shape
---------
    std::function<void(const MarketUpdate&)> cb = [book, &stats](auto& u) {...};
    // sizeof(capture) > SBO  -> new on construction, new on every copy

C++ -> Python
-------------
* **Every Python callable is type-erased.** A call goes through the callee's
  `tp_call` / vectorcall slot, and nothing is inlined. A closure's captures
  live in **cell** objects allocated when the closure is created, so building
  a lambda inside a hot loop allocates every iteration (like re-creating a
  `std::function`).
* `functools.partial` is a C-level type-erased binder. It's usually a bit
  faster to call than an equivalent lambda.
* `typing.Any` erases only the *static* type. There is no runtime cost and no
  runtime check. The Python version of `any_cast` is `isinstance`.
* Build callables once (at subscription time), store them, and call them in
  the loop. Better still, give a handler a batch.

Say it out loud
---------------
* "Cost of std::function?" -> "An indirect call that can't be inlined, plus a
  heap allocation on construction or copy when the callable exceeds the small
  buffer."
* "How do you avoid it?" -> "A template parameter for the hot path,
  function_ref for non-owning callbacks, inplace_function with a static size
  check if I must own it."

Checkpoint
----------
Q: A lambda captures a `std::string` (32 B) and a `double`. Copying the
   `std::function` that holds it into a vector of subscribers: does it
   allocate?
A: Yes, on typical implementations. 40 bytes of capture exceed the inline
   buffer, so every copy heap-allocates a new closure (and copies the string,
   which may allocate again).
"""

from __future__ import annotations

import functools
import timeit
from dataclasses import dataclass

SBO_BYTES = {"libstdc++": 16, "libc++": 24, "MSVC": 56}  # indicative, check your toolchain


@dataclass(frozen=True)
class Capture:
    size: int
    nothrow_move: bool = True
    trivially_copyable: bool = True  # only ints/pointers captured; a std::string capture isn't


def stored_inline(cap: Capture, impl: str = "libstdc++") -> bool:
    if cap.size > SBO_BYTES[impl] or not cap.nothrow_move:
        return False
    # libstdc++ stores locally only "location invariant" (trivially copyable) callables
    return cap.trivially_copyable or impl != "libstdc++"


def allocations(cap: Capture, copies: int, impl: str = "libstdc++") -> int:
    """Heap allocations to construct one std::function and copy it `copies` times."""
    return 0 if stored_inline(cap, impl) else 1 + copies


def apply(book: list[int], px: int) -> None:
    book.append(px)


def main() -> None:
    for label, cap in (("[this] 8 B", Capture(8)), ("[a, b] 16 B", Capture(16)),
                       ("[str, double] 40 B", Capture(40))):
        print(f"{label:>20}: inline={stored_inline(cap)}, allocs for 1 + 9 copies = {allocations(cap, 9)}")

    book: list[int] = []
    lam = lambda px: apply(book, px)  # noqa: E731
    part = functools.partial(apply, book)
    n = 200_000
    for name, stmt in (("direct", lambda: apply(book, 1)), ("lambda", lambda: lam(1)),
                       ("partial", lambda: part(1)),
                       ("lambda built per call", lambda: (lambda px: apply(book, px))(1))):
        book.clear()
        t = min(timeit.repeat(stmt, number=n, repeat=3)) / n
        print(f"{name:>22}: {t * 1e9:5.1f} ns")


def check() -> None:
    assert stored_inline(Capture(16)) and not stored_inline(Capture(17))
    assert not stored_inline(Capture(8, nothrow_move=False))  # throwing move -> heap
    small_string_lambda = Capture(16, trivially_copyable=False)
    assert not stored_inline(small_string_lambda) and stored_inline(small_string_lambda, "libc++")
    assert allocations(Capture(40), 9) == 10 and allocations(Capture(8), 9) == 0
    book: list[int] = []
    functools.partial(apply, book)(3)
    assert book == [3]


if __name__ == "__main__":
    main()
