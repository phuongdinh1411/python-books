"""map, list, and deque Trade-Offs.

Source: https://algo.monster/courses/quant/quant_map_list_deque_tradeoffs
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"You hold price levels for one side of the book. std::map<Price, Level>, a
sorted std::vector, or something else? Defend it with how the book is
actually touched."

Model
-----
* **std::map** (a red-black tree): one node per element holding 3 pointers
  (left, right, parent), a color, and the key/value. That's 32+ bytes of
  overhead plus malloc headers. O(log n) find/insert/erase, ordered
  iteration, `lower_bound`, stable references. Each level of the tree is a
  dependent pointer chase, so a lookup in a 1,000-level tree means about 10
  cache misses when cold.
* **std::list**: 2 pointers per node. O(1) insert/erase/**splice** at a known
  position, stable references, no random access, worst-case locality. It
  earns its place in the per-level FIFO of an order-by-order book only if you
  also need O(1) cancel by handle. An intrusive list (the link lives inside
  the pooled Order) keeps the O(1) with no separate allocation.
* **std::deque**: an index of fixed-size chunks (512 B in libstdc++, so 16
  Orders of 32 B). O(1) push/pop at both ends, random access through two
  indirections, references stable across end pushes. It's a good FIFO for
  per-level queues and sliding windows.
* **What the book actually does**: most adds, cancels and executes land within
  a few ticks of the **top of book**. Store each side as a vector sorted so
  the best price is at the **end** (asks sorted descending, bids ascending).
  An update near the top then shifts only the handful of elements after it:
  O(distance from top), contiguous memory, and branch-predictable.
  `shift_cost` measures this. Further alternatives: a price-indexed array
  around the mid (tick ladder, `p04_price_ladder.py`), or a bitmap of
  non-empty levels to find the next best price.
* Rule: a tree buys O(log n) for *arbitrary* positions. If positions aren't
  arbitrary, a contiguous structure with the right orientation usually wins.

C++ -> Python
-------------
* The standard library has no tree. Options:
    - `bisect` on a sorted list: memmove-based insert. For the
      best-at-the-end layout this is the same top-of-book argument, and it's
      fast in practice.
    - `sortedcontainers.SortedList/SortedDict`: a list of sorted sublists
      (about 1,000 each), O(log n)-ish with great constants. The usual
      production choice.
    - `heapq` gives a best price with lazy deletion (used in `p02_limit_order_book.py`).
* `collections.deque` is a doubly linked list of 64-slot blocks, the same
  design as `std::deque`, and the right FIFO for a price level.
* `OrderedDict` is a dict plus a doubly linked list. O(1) `move_to_end` makes
  it an LRU (`p03_ttl_lru_cache.py`).

Say it out loud
---------------
"Order-book updates cluster at the top of book, so I store each side as a
contiguous array with the best price at the end. An update shifts only a few
elements and stays in cache. A map pays a pointer chase per tree level for
generality I don't use. Per-level FIFOs are an intrusive list or a deque, so
cancel-by-handle is O(1)."

Checkpoint
----------
Q: What does std::deque guarantee that std::vector doesn't when you push at
   the front?
A: O(1) push_front, with references to existing elements staying valid
   (iterators are invalidated). A vector would shift everything and
   reallocate.
"""

from __future__ import annotations

import bisect
import random
import timeit
from collections import deque

NODE_OVERHEAD_BYTES = {  # 64-bit, excluding malloc headers (often +16)
    "std::map node": 32,  # 3 pointers + color (padded)
    "std::list node": 16,  # prev + next
    "std::vector element": 0,
    "std::deque element": 0,  # plus the chunk index
}


def shift_cost(levels: list[int], new_price: int) -> int:
    """Elements moved inserting into a list sorted ascending, best (highest bid) at the end."""
    i = bisect.bisect_left(levels, new_price)
    return len(levels) - i


def simulate_book_inserts(n_levels: int = 1000, n_updates: int = 10_000, seed: int = 4) -> tuple[float, float]:
    """Mean elements shifted per insert: updates near the top vs uniformly anywhere."""
    rng = random.Random(seed)
    base = list(range(0, 2 * n_levels, 2))  # even prices; inserts use odd ones
    near_top = [shift_cost(base, base[-1] - 2 * rng.randrange(5) - 1) for _ in range(n_updates)]
    anywhere = [shift_cost(base, 2 * rng.randrange(n_levels) + 1) for _ in range(n_updates)]
    return sum(near_top) / n_updates, sum(anywhere) / n_updates


def fifo_level() -> list[int]:
    level = deque()
    for oid in (101, 102, 103):
        level.append(oid)  # time priority
    level.popleft()  # 101 fully filled
    level.remove(103)  # cancel: O(n) here; an intrusive list makes it O(1)
    return list(level)


def main() -> None:
    top, anywhere = simulate_book_inserts()
    print(f"sorted array, best at end: {top:5.1f} shifts per update near the top vs {anywhere:6.1f} uniform")
    print("per-element overhead:", NODE_OVERHEAD_BYTES)
    levels = list(range(0, 20_000, 2))
    t = min(timeit.repeat(lambda: bisect.insort(levels.copy(), levels[-1] - 3), number=200, repeat=3)) / 200
    print(f"bisect.insort near the top of 10,000 levels (incl. copy): {t * 1e6:.1f} us")
    print("FIFO level after one fill and one cancel:", fifo_level())


def check() -> None:
    assert shift_cost([1, 3, 5, 7], 6) == 1 and shift_cost([1, 3, 5, 7], 0) == 4
    top, anywhere = simulate_book_inserts()
    assert top < 6 < 400 < anywhere
    assert fifo_level() == [102]


if __name__ == "__main__":
    main()
