"""C++ Casts and Type Safety.

Source: https://algo.monster/courses/quant/quant_casts_and_type_safety
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"You parse a binary market-data packet with
`auto* m = reinterpret_cast<const AddOrder*>(buf + off);`. Is that legal C++?
What would you write instead?"

Model: the four casts plus the one you shouldn't use
----------------------------------------------------
* `static_cast<T>`: conversions the compiler can check. Numeric conversions,
  up/down casts in a hierarchy (a downcast is unchecked, so you must *know*
  the type), `void*` back to `T*`. This is your default.
* `dynamic_cast<T*>`: a checked downcast using RTTI. It returns nullptr (or
  throws for references). Costly: it walks type info, and it can't be inlined
  away on mixed hierarchies. Keep it off the hot path, because needing it
  usually means a missing virtual or a variant.
* `const_cast`: adds or removes const. Writing to an object that was
  *originally* const is UB. Legitimate uses are rare (legacy APIs).
* `reinterpret_cast`: reinterprets bits or pointers. Most uses on data are UB
  because of:
    - **strict aliasing**: reading an object through an unrelated type's glvalue
      (char/std::byte excepted) lets the optimizer assume the two don't alias;
    - **alignment**: a packed wire struct at an odd offset is misaligned for
      `uint64_t` (it traps on some ARM cores and is UB everywhere);
    - **object lifetime**: no `AddOrder` object exists at that address.
  Correct: `std::memcpy` into a local (it compiles to the same single load),
  `std::bit_cast<T>(bytes)` (C++20) for same-size values, or
  `std::start_lifetime_as` (C++23).
* **C-style `(T)x`** tries const/static/reinterpret in turn, so it silently
  becomes the dangerous one. Ban it in code review.
* Related traps: narrowing (`int32_t qty = order.size_u64`; use brace-init
  to get a compile error), signed/unsigned comparison (`-1 < 1u` is false),
  and endianness (wire formats are often little-endian like x86, but
  network-byte-order protocols are big-endian, so decode explicitly).

C++ -> Python
-------------
* `struct.unpack_from("<QBiI8s", buf, off)`: explicit endianness, no
  alignment or aliasing issues, and a copy into Python ints. Precompile with
  `struct.Struct`. `p02_binary_market_data_decoder.py` (Module 7) does this.
* `memoryview.cast("Q")` / `np.frombuffer(buf, dtype="<u8")`: a zero-copy
  reinterpret, the moral `reinterpret_cast`. It requires alignment and
  length multiples for `memoryview.cast` (NumPy handles misalignment, more
  slowly).
* `std::bit_cast<uint64_t>(double)` is
  `struct.unpack("<Q", struct.pack("<d", x))`, and in NumPy `arr.view(np.uint64)`.
* Python ints never overflow, but **NumPy integers wrap silently**
  (int32 qty * int32 price overflows), which is the narrowing trap reborn.
* `isinstance` is the `dynamic_cast`. `typing.cast` is a static-only no-op.

Say it out loud
---------------
"static_cast by default, dynamic_cast only at cold boundaries, never C-style
casts. For wire parsing I memcpy or bit_cast into locals: reinterpret_cast of
a byte buffer breaks aliasing, alignment and lifetime rules, and memcpy
compiles to the same load anyway."

Checkpoint
----------
Q: Why does `memcpy(&m, buf + off, sizeof m)` cost the same as the
   reinterpret_cast?
A: Compilers recognize a fixed-size memcpy and emit a plain (unaligned-safe)
   load. You get defined behaviour for free.
"""

from __future__ import annotations

import struct

ADD_ORDER = struct.Struct("<QBiI8s")  # seq, side, price, qty, symbol: 25 bytes, no padding


def encode_add(seq: int, side: int, price: int, qty: int, symbol: str) -> bytes:
    return ADD_ORDER.pack(seq, side, price, qty, symbol.encode().ljust(8))


def decode_at(buf: bytes, off: int) -> tuple[int, int, int, int, str]:
    seq, side, price, qty, sym = ADD_ORDER.unpack_from(buf, off)  # "memcpy into locals"
    return seq, side, price, qty, sym.rstrip(b" ").decode()


def bit_cast_double_to_u64(x: float) -> int:
    return struct.unpack("<Q", struct.pack("<d", x))[0]


def numpy_overflow() -> tuple[int, int]:
    import numpy as np

    price = np.array([2_000_000_000], dtype=np.int32)
    with np.errstate(over="ignore"):
        wrapped = int((price * np.int32(2))[0])
    return wrapped, 2_000_000_000 * 2


def main() -> None:
    pkt = b"\x00" * 3 + encode_add(42, 1, 19_010, 100, "AAPL")  # odd offset: misaligned for u64
    print("decoded at offset 3:", decode_at(pkt, 3))
    print("bit_cast(1.0) = 0x%016x" % bit_cast_double_to_u64(1.0))
    try:
        print("numpy int32 2e9*2 wraps to", numpy_overflow()[0])
    except ImportError:
        pass
    print("C++ (-1 < 1u) is false; Python's -1 < 1 is", -1 < 1)


def check() -> None:
    assert ADD_ORDER.size == 25
    pkt = b"xyz" + encode_add(42, 1, -5, 100, "AAPL")
    assert decode_at(pkt, 3) == (42, 1, -5, 100, "AAPL")
    assert bit_cast_double_to_u64(1.0) == 0x3FF0000000000000
    assert bit_cast_double_to_u64(-0.0) == 1 << 63
    try:
        wrapped, true = numpy_overflow()
        assert wrapped != true and wrapped < 0
    except ImportError:
        pass


if __name__ == "__main__":
    main()
