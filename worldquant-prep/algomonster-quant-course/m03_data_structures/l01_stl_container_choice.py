"""STL Container Choice.

Source: https://algo.monster/courses/quant/quant_stl_container_choice (C++)

Interview prompt
----------------
"Which container would you use here, and why?" (live AAPL orders: cancel by
`id`, publish best price first, and keep a trade tape)

Model
-----
Big-O is the least useful axis, because every mature container hits its
headline complexity. Three questions decide the choice:

1. **Access**: by position (vector/deque index), by key (map), full scan
   (contiguous wins), or sorted walk (ordered containers only).
2. **Mutation**: where you insert or erase, and whether handles must survive
   it. A growing vector relocates and invalidates everything. Node containers
   keep their nodes in place.
3. **Memory behavior**: contiguous (vector) streams through cache lines. Node
   containers (list/map/set) scatter one allocation per element. A deque
   stores fixed-size chunks, contiguous inside a chunk and scattered between
   chunks.

Default to `std::vector` and move off it only when a requirement forces you
to: keyed lookup, stable handles across middle inserts, growth at both ends,
or sorted iteration. The fastest "map" is often still a vector. Dense small
integer keys mean you can index `data[id]` directly. A small set that's built
once and searched often works well as a sorted vector with binary search.

Three jobs, three containers: `unordered_map` by id, `map<price, ...,
greater<>>` for the best-first walk, `vector<Trade>` for the tape.

C++ -> Python
-------------
    C++                          Python                      layout
    std::vector<T> (T scalar)    array / np.ndarray          contiguous values
    std::vector<T*>              list                        contiguous pointers
    std::unordered_map           dict                        open addressing, compact
                                                             entries array (no nodes)
    std::map / std::set          sortedcontainers.SortedDict, or bisect on a sorted list
                                 (no ordered map in the standard library)
    std::deque                   collections.deque           literally blocks of 64
                                                             slots, linked together
    std::list                    rarely needed; OrderedDict / deque cover most uses
    std::priority_queue          heapq on a list

Python-specific differences:
* A CPython `dict` isn't node-based. Its entries live in one dense array plus
  an index table, so it has much better locality than `unordered_map`. It's
  still slower than `list[id]` for dense ints, because every lookup hashes and
  compares.
* `bisect.insort` costs O(n) per insert (memmove) but O(log n) per search on
  contiguous memory. For thousands of price levels, that often beats a tree in
  practice, the same argument as the sorted vector.
* `pick_container` encodes the three questions as a decision function you can
  argue with.

Say it out loud
---------------
* "How do you choose?" -> "Access pattern, mutation pattern, memory behavior.
  Not Big-O."
* "Default, and when do you leave it?" -> "vector. Leave it for keyed lookup,
  stable handles across middle inserts, both-end growth, or sorted iteration."
* "When is the fastest map not a map?" -> "Dense small-int keys: index an
  array. Small and search-heavy: a sorted vector and binary search."

Checkpoint: 64 instruments built once with small integer ids, looked up
millions of times, should use `vector<Record>` indexed by id.
"""

from __future__ import annotations

import bisect
import random
import timeit
from array import array
from dataclasses import dataclass


def pick_container(*, access: str, sorted_walk: bool = False, stable_handles: bool = False,
                   both_ends: bool = False, dense_int_keys: bool = False,
                   build_once: bool = False) -> str:
    """access in {"index", "key", "scan"}. Returns the C++ container to start with."""
    if access == "key":
        if dense_int_keys:
            return "std::vector (index by key)"
        if sorted_walk:
            return "std::map"
        if build_once:
            return "sorted std::vector + binary search"
        return "std::unordered_map"
    if sorted_walk:
        return "std::map" if stable_handles else "sorted std::vector"
    if both_ends:
        return "std::deque"
    if stable_handles:
        return "std::list"
    return "std::vector"


@dataclass
class Order:
    id: int
    price: int
    qty: int


class AaplBook:
    """The lesson's three jobs, each with the container that fits it."""

    def __init__(self) -> None:
        self.by_id: dict[int, Order] = {}  # job 1: cancel by id
        self.neg_prices: list[int] = []  # job 2: sorted, best (highest) first
        self.level_qty: dict[int, int] = {}
        self.tape_px = array("q")  # job 3: append-only, scanned
        self.tape_qty = array("i")

    def add(self, order: Order) -> None:
        self.by_id[order.id] = order
        if order.price not in self.level_qty:
            bisect.insort(self.neg_prices, -order.price)
            self.level_qty[order.price] = 0
        self.level_qty[order.price] += order.qty

    def cancel(self, order_id: int) -> None:
        order = self.by_id.pop(order_id)
        self.level_qty[order.price] -= order.qty
        if self.level_qty[order.price] == 0:
            del self.level_qty[order.price]
            i = bisect.bisect_left(self.neg_prices, -order.price)
            del self.neg_prices[i]

    def quote(self, depth: int = 3) -> list[tuple[int, int]]:
        return [(-p, self.level_qty[-p]) for p in self.neg_prices[:depth]]

    def print_trade(self, price: int, qty: int) -> None:
        self.tape_px.append(price)
        self.tape_qty.append(qty)

    def tape_notional(self) -> int:
        return sum(p * q for p, q in zip(self.tape_px, self.tape_qty))


def main() -> None:
    print("64 instruments, small int ids, built once ->",
          pick_container(access="key", dense_int_keys=True, build_once=True))
    print("cancel by order id                       ->", pick_container(access="key"))
    print("publish best price first, orders churn   ->",
          pick_container(access="key", sorted_walk=True))
    print("trade tape, append + scan                ->", pick_container(access="scan"))
    print("sliding window, push back / pop front    ->", pick_container(access="scan", both_ends=True))

    book = AaplBook()
    for i, px in enumerate((19_010, 19_012, 19_008, 19_012, 19_011)):
        book.add(Order(i, px, 100))
    book.cancel(2)
    print("quote:", book.quote())

    rng = random.Random(5)
    records = [(i, rng.random()) for i in range(64)]
    as_list = [r for _, r in records]
    as_dict = dict(records)
    ids = [rng.randrange(64) for _ in range(200_000)]
    t_list = min(timeit.repeat(lambda: [as_list[i] for i in ids], number=3, repeat=5)) / 3
    t_dict = min(timeit.repeat(lambda: [as_dict[i] for i in ids], number=3, repeat=5)) / 3
    print(f"dense id lookup: list[id] {t_list / len(ids) * 1e9:4.1f} ns, dict[id] {t_dict / len(ids) * 1e9:4.1f} ns")


if __name__ == "__main__":
    main()
