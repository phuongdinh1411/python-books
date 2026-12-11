"""Memory Layout of Vectors and Linked Lists.

Source: https://algo.monster/courses/quant/quant_vector_vs_linked_list_performance (C++)

Interview prompt
----------------
"Scanning std::vector and std::list are both O(n). Why is the vector scan so
much faster?"

Model
-----
* `std::vector<MarketUpdate>`: one contiguous block. Element i+1 starts at
  `p + sizeof(MarketUpdate)`, so the addresses are predictable. A fetched cache
  line already holds the next elements, and the hardware prefetcher runs ahead.
* `std::list<MarketUpdate>`: each node is a separate allocation. The next
  address is known only after the current node is loaded. That's **pointer
  chasing**: one dependent fetch per element.
* `std::vector<MarketUpdate*>`: the pointers are contiguous but the objects
  aren't. Every dereference can land anywhere.

A list still earns its place when you need stable references or O(1) splice or
erase of a known node, and you don't scan it on the hot path.

C++ -> Python (the big one)
---------------------------
**A Python `list` is `std::vector<PyObject*>`, the vector-of-pointers case.**
`list[MarketUpdate]` stores 8-byte pointers contiguously, and every object
(and every `int` field inside it) is a separate heap allocation. To get the
`std::vector<MarketUpdate>` layout in Python you need typed contiguous
storage:

    C++                              Python
    std::vector<int64_t>             array("q") / np.ndarray[int64]
    std::vector<MarketUpdate>        NumPy structured array, or one array per field
    std::vector<MarketUpdate*>       list[MarketUpdate]          <- the default!
    std::list<MarketUpdate>          hand-rolled Node(next=...) chain

In CPython, `id(obj)` is the object's address, so you can see the scatter.
Objects allocated one after another tend to sit close together, and objects
allocated in shuffled order don't. `address_gaps` measures that.

Say it out loud
---------------
* "Why is the vector scan faster?" -> "Its elements are adjacent, so the CPU
  fetches them in a predictable sequence. The list has to load each node to
  learn the next address."
* "When would you use std::list?" -> "When I need stable references or O(1)
  splicing of known nodes, and the hot path doesn't scan it."
* "Does a vector of pointers give locality?" -> "Only to the pointers. The
  objects can be anywhere, and each dereference can miss." In Python, that's
  every list.

Checkpoint: `std::vector<MarketUpdate>` is the only option where the objects
themselves are adjacent.
"""

from __future__ import annotations

import random
import statistics
import timeit
from array import array


class MarketUpdate:
    __slots__ = ("sequence", "symbol", "price", "qty")

    def __init__(self, sequence: int, symbol: str, price: int, qty: int) -> None:
        self.sequence, self.symbol, self.price, self.qty = sequence, symbol, price, qty


class Node:
    """One std::list node: payload plus a pointer to the next node."""

    __slots__ = ("update", "next")

    def __init__(self, update: MarketUpdate, nxt: Node | None = None) -> None:
        self.update, self.next = update, nxt


def make_updates(n: int, seed: int = 1) -> list[MarketUpdate]:
    rng = random.Random(seed)
    return [MarketUpdate(i, "AAPL", 19_000 + rng.randrange(100), 100) for i in range(n)]


def build_linked(updates: list[MarketUpdate], scatter: bool = True, seed: int = 2) -> Node | None:
    """Link nodes in `updates` order. With `scatter`, allocate them in a shuffled
    order first, so list order != allocation order (like a long-lived std::list)."""
    order = list(range(len(updates)))
    if scatter:
        random.Random(seed).shuffle(order)
    nodes: list[Node | None] = [None] * len(updates)
    for i in order:
        nodes[i] = Node(updates[i])
    for i in range(len(nodes) - 1):
        nodes[i].next = nodes[i + 1]
    return nodes[0] if nodes else None


def scan_pointer_vector(updates: list[MarketUpdate]) -> int:
    """std::vector<MarketUpdate*>: contiguous pointers, scattered objects."""
    total = 0
    for u in updates:
        total += u.price
    return total


def scan_linked(head: Node | None) -> int:
    """std::list<MarketUpdate>: each step loads `next` before it can move on."""
    total = 0
    node = head
    while node is not None:
        total += node.update.price
        node = node.next
    return total


def scan_contiguous(prices: array) -> int:
    """std::vector<int64_t>: raw 8-byte values back to back, summed in C."""
    return sum(prices)


def address_gaps(objs: list[object]) -> list[int]:
    """|id(b) - id(a)| for consecutive objects. On CPython id() is the address."""
    return [abs(id(b) - id(a)) for a, b in zip(objs, objs[1:])]


def main() -> None:
    n = 200_000
    updates = make_updates(n)
    head = build_linked(updates, scatter=True)
    nodes, node = [], head
    while node is not None:
        nodes.append(node)
        node = node.next
    prices = array("q", (u.price for u in updates))
    assert scan_pointer_vector(updates) == scan_linked(head) == scan_contiguous(prices)

    print("median address gap between consecutive elements (bytes):")
    print(f"  list[MarketUpdate] objects : {statistics.median(address_gaps(updates)):>12,.0f}")
    print(f"  scattered linked nodes     : {statistics.median(address_gaps(nodes)):>12,.0f}")
    print(f"  array('q') elements        : {prices.itemsize:>12,}")

    cases = {
        "array('q') (vector<int64>)": lambda: scan_contiguous(prices),
        "list of objects (vector<T*>)": lambda: scan_pointer_vector(updates),
        "linked nodes (std::list)": lambda: scan_linked(head),
    }
    for name, fn in cases.items():
        t = min(timeit.repeat(fn, number=3, repeat=5)) / 3
        print(f"{name:>30}: {t / n * 1e9:6.1f} ns per element")
    print("Interpreter overhead is most of the Python numbers; the gap between the")
    print("first row and the rest is what contiguous storage buys you.")


if __name__ == "__main__":
    main()
