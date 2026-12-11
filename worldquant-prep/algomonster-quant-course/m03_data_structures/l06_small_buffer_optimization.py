"""Small Buffer Optimization.

Source: https://algo.monster/courses/quant/quant_small_buffer_optimization
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Does constructing `std::string sym = "AAPL";` allocate? What about a
40-character client order id? What's the trade-off of SSO?"

Model
-----
* **Small buffer optimization**: the object reserves inline storage, and a
  value that fits lives there instead of on the heap. A flag (or a
  pointer-equals-buffer check) tells the two modes apart.
* `std::string` SSO capacity (64-bit): **libstdc++ 15 chars** (sizeof 32),
  **libc++ 22 chars** (sizeof 24), **MSVC 15** (sizeof 32). Tickers, venue
  codes and most ISINs (12) fit. A 36-char UUID client order id doesn't.
* Other SBO types: `std::function` (lesson 1.8), `std::any`, LLVM/folly/boost
  `small_vector<T, N>`, C++26 `std::inplace_vector<T, N>` (inline *only*,
  fixed capacity, never allocates).
* Trade-offs:
    - every object grows (sizeof 24-32 even for an empty string), so fewer
      fit per cache line;
    - **a move becomes a copy** of the inline bytes, and moved-from SSO
      strings aren't necessarily empty;
    - every access branches on small vs large (predictable in practice);
    - the threshold is a cliff: one extra character and every copy
      allocates. Benchmarks with short test data hide it.
* HFT practice: fixed-width `char sym[8]` or an integer instrument id, so
  there are no strings on the hot path at all. Where variable data is
  unavoidable, use an `inplace_vector`/fixed-capacity buffer sized to the
  protocol maximum. Overflow then becomes an explicit error, not a hidden
  allocation.

C++ -> Python
-------------
* CPython `str` has no SSO, but it uses a **compact layout**: header and
  characters in one allocation, 1 byte per char for ASCII
  (`sys.getsizeof("AAPL")` is 45 on 3.12: a 41-byte header + 4). There's always exactly one
  allocation, never two.
* **Small int cache**: -5..256 are preallocated singletons, so `x = 100`
  allocates nothing and `x = 1000` allocates (unless it's a constant in the
  same code object). That's Python's "small-value optimization".
* **Interning**: identifier-like string literals and `sys.intern(s)` make
  equal strings the same object. Dict lookups can then short-circuit on
  identity. Intern symbols once at decode time.
* Zero-length and 1-char latin-1 strings are singletons too.

Say it out loud
---------------
"SSO stores short strings inline: 15 chars in libstdc++, 22 in libc++. It
saves the allocation but makes objects bigger and turns moves into copies.
Crossing the threshold is a cliff, so on hot paths I use fixed-width symbols
or integer ids instead of strings."

Checkpoint
----------
Q: Copying `std::string id = "ORD-2024-000000123456"` (21 chars) one million
   times: how many heap allocations on libstdc++ vs libc++?
A: libstdc++: 1,000,000 (21 > 15). libc++: 0 (21 ≤ 22).
"""

from __future__ import annotations

import sys

SSO_CAPACITY = {"libstdc++": 15, "libc++": 22, "MSVC": 15}
SIZEOF_STRING = {"libstdc++": 32, "libc++": 24, "MSVC": 32}


def string_allocates(length: int, impl: str) -> bool:
    return length > SSO_CAPACITY[impl]


def copies_allocations(text: str, copies: int, impl: str) -> int:
    return copies if string_allocates(len(text), impl) else 0


def per_line(impl: str, line: int = 64) -> int:
    return line // SIZEOF_STRING[impl]


def small_int_cached(value: int) -> bool:
    a = int(str(value))  # build at runtime so constant folding can't share objects
    b = int(str(value))
    return a is b


def main() -> None:
    for text in ("AAPL", "US0378331005", "ORD-2024-000000123456", "6f1c2a8e-4b0a-4c7e-9d0e-2f3a4b5c6d7e"):
        row = {impl: copies_allocations(text, 1_000_000, impl) for impl in SSO_CAPACITY}
        print(f"{text!r:42} ({len(text):2} chars): allocations per 1M copies {row}")
    print("std::strings per 64 B line:", {impl: per_line(impl) for impl in SIZEOF_STRING})
    print("sys.getsizeof('AAPL') =", sys.getsizeof("AAPL"), "| 'AAPL' * 10 ->", sys.getsizeof("AAPL" * 10))
    print("small int cache: 256 shared?", small_int_cached(256), "| 257 shared?", small_int_cached(257))
    a, literal = "".join(["AA", "PL"]), "AAPL"
    print("runtime-built 'AAPL' is the literal?", a is literal, "| after sys.intern:", sys.intern(a) is literal)


def check() -> None:
    assert not string_allocates(15, "libstdc++") and string_allocates(16, "libstdc++")
    assert not string_allocates(22, "libc++") and string_allocates(23, "libc++")
    assert copies_allocations("ORD-2024-000000123456", 10, "libstdc++") == 10
    assert copies_allocations("ORD-2024-000000123456", 10, "libc++") == 0
    if sys.implementation.name == "cpython":
        assert small_int_cached(256) and not small_int_cached(257)
        assert sys.getsizeof("AAPL" * 10) - sys.getsizeof("AAPL") == 36  # 1 byte per ASCII char
    a = "".join(["AA", "PL"])
    assert sys.intern(a) is sys.intern("AAPL")


if __name__ == "__main__":
    main()
