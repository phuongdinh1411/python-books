"""Dangling References, string_view, and span.

Source: https://algo.monster/courses/quant/quant_dangling_references_and_views
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"You switched the parser to `std::string_view` and `std::span` for zero-copy.
Name three ways that can dangle."

Model
-----
* A view is `{pointer, length}`. It **borrows** and never owns, so it's valid
  only while the underlying storage is alive and hasn't moved.
* How views dangle:
    1. **A temporary owner**: `string_view sv = make_string();` dies at the `;`.
    2. **Returning a view of a local**: `string_view f() { std::string s; return s; }`.
    3. **Reallocation**: `span<Order> s{vec}; vec.push_back(o);` and the
       buffer moves.
    4. **Stored views**: a member `string_view symbol_` that outlives the
       packet buffer it pointed into, once the receive buffer is reused for
       the next datagram. This is the most common one in feed handlers.
    5. **Lambdas capturing a view** that run later (lesson 2.6).
* Non-dangling pitfalls: `string_view` isn't null-terminated, so passing
  `sv.data()` to a C API reads past the end. `span` has no bounds checking in
  release builds.
* Rules:
    - views as **parameters**: always fine (the caller outlives the call);
    - views as **return values**: only into storage the caller owns;
    - views as **members**: only with a documented owner lifetime, ideally
      re-validated per message;
    - copy out (`std::string(sv)`, or a fixed-size `char[8]` symbol) anything
      that must outlive the buffer.
* Tools: `-fsanitize=address`, `-Wdangling` / `-Wdangling-gsl` (clang), and
  lifetime annotations (`[[clang::lifetimebound]]`).

C++ -> Python
-------------
* `memoryview`, NumPy views and `bytes` slicing are the analogues.
  `bytes[a:b]` **copies**, and `memoryview(b)[a:b]` is a zero-copy view.
* Python views can't dangle: a view holds a reference to its base. That flips
  the failure mode to **memory retention**. A 4-byte view into a 10 MB
  receive buffer pins the whole 10 MB (`pinned_bytes` shows it). Copy out
  small fields (`bytes(view)`) before you keep them.
* While a view is exported, the base can't be resized (`BufferError`), which
  is Python's version of the reallocation hazard turned into an error.
* NumPy: `a[::2]` is a view and `a[[0, 2]]` is a copy. `arr.base is not None`
  tells you that you hold a view.

Say it out loud
---------------
"A view is a borrowed pointer and length. It dangles when the owner dies
(temporaries, returning views of locals), moves (vector growth), or gets
reused (receive buffers). I use views for parameters, copy out anything that
must outlive the buffer, and run ASan in CI."

Checkpoint
----------
Q: A feed handler stores `std::string_view symbol` from each packet in its
   instrument cache. The receive buffer is reused. What happens?
A: Every cached view now points into the *next* packet's bytes. The symbols
   silently change. Store a fixed-size copy (`char[8]`) or an interned id
   instead.
"""

from __future__ import annotations

import gc
import tracemalloc


def pinned_bytes(buffer_size: int = 10_000_000, keep: int = 4) -> tuple[int, int]:
    """Traced bytes still alive after dropping the buffer: (keep a view, keep a copy)."""
    results = []
    for copy_out in (False, True):
        gc.collect()
        tracemalloc.start()
        buf = bytearray(buffer_size)
        field = bytes(memoryview(buf)[:keep]) if copy_out else memoryview(buf)[:keep]
        del buf
        current, _ = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        results.append(current)
        del field
    return results[0], results[1]


def reused_receive_buffer() -> tuple[list[str], list[str]]:
    """Caching views of a reused buffer vs caching copies."""
    rx = bytearray(8)
    views, copies = [], []
    for packet in (b"AAPL    ", b"MSFT    "):
        rx[:] = packet  # the next datagram overwrites the buffer in place
        views.append(memoryview(rx)[:4])
        copies.append(bytes(rx[:4]).decode())
    return [bytes(v).decode() for v in views], copies


def slice_semantics() -> dict[str, bool]:
    data = bytearray(b"AAPL19010")
    mv = memoryview(data)[:4]
    sl = bytes(data[:4])
    data[0:1] = b"X"
    out = {"memoryview sees the write": bytes(mv) == b"XAPL", "bytes slice is a copy": sl == b"AAPL"}
    mv.release()
    return out


def main() -> None:
    view, copy = pinned_bytes()
    print(f"after del buffer: keeping a 4-byte view pins {view:,} B, a 4-byte copy keeps {copy:,} B")
    print("cached views vs copies of a reused rx buffer:", reused_receive_buffer())
    print(slice_semantics())


def check() -> None:
    view, copy = pinned_bytes(1_000_000)
    assert view >= 1_000_000 > 10_000 > copy
    views, copies = reused_receive_buffer()
    assert views == ["MSFT", "MSFT"] and copies == ["AAPL", "MSFT"]  # "dangling" by aliasing
    assert all(slice_semantics().values())


if __name__ == "__main__":
    main()
