"""Order Book API Shape.

Source: https://algo.monster/courses/quant/quant_order_book_api_shape
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Design the API of the order book your feed handler maintains. What
operations, what does each return, and what complexity and memory behaviour
do you promise?"

Model
-----
* Know which book you're building:
    - **L1 / top of book**: best bid/ask with sizes;
    - **L2 / market-by-price (MBP)**: aggregated quantity per price level, N
      levels deep (many feeds publish this directly, e.g. CME MDP3 books);
    - **L3 / market-by-order (MBO)**: every resting order with its id and
      queue position (NASDAQ ITCH). You aggregate MBP from it.
* An MBO book's operations, mirroring feed messages:

      add(order_id, side, price, qty)      -> void / error
      modify(order_id, new_qty)            -> loses priority if qty increases (venue rules!)
      cancel(order_id, qty = all)          -> partial cancel reduces qty
      execute(order_id, qty)               -> resting order traded
      replace(old_id, new_id, price, qty)  -> cancel + add, new priority
      best_bid() / best_ask()              -> (price, qty) or empty
      level(side, k)                       -> k-th level aggregate
      depth(side, n)                       -> span over the first n levels
      queue_position(order_id)             -> qty ahead (for your own orders)

* Data structures: `order_id -> Order*` (a flat hash map, ids are often dense
  per session, or a vector by id), levels as a sorted contiguous array with
  the best at the end, or a tick-indexed ladder (`p04_price_ladder.py`), and
  a FIFO per level (an intrusive list of pooled orders, so cancel is O(1)).
* API design for the hot path:
    - integer prices in ticks, integer quantities, fixed-width ids;
    - **no exceptions** on the hot path: unknown ids happen (packets before
      a snapshot), so return a status code and count it;
    - no allocation per call (pools); `noexcept`, inline-able accessors;
    - **change notifications**: the book returns *what changed* (e.g.
      `TopChanged | LevelChanged(side, price)`) so publishers don't diff;
    - snapshot/rebuild entry points for gap recovery (lesson 7.3), plus a
      consistency check (crossed book = bid ≥ ask means corruption or
      in-flight state).
* `p02_limit_order_book.py` (this module) is the *matching* book (orders
  cross). This lesson is the *mirror* of the exchange's book.

C++ -> Python
-------------
* `MboBook` below: a dict of orders, a dict of level aggregates per side, a
  sorted price list maintained with `bisect`, status codes instead of
  exceptions, and a change flag returned from each mutation.

Say it out loud
---------------
"MBO in, MBP and top of book out. Orders in a flat id map, levels in a
contiguous sorted array with the best at the end, a pooled intrusive FIFO per
level. Every mutation returns a status and what changed, never throws,
never allocates. Prices are integer ticks. Crossed-book checks and a snapshot
rebuild path back up gap recovery."

Checkpoint
----------
Q: A cancel arrives for an order id you've never seen. Throw?
A: No. Return `UnknownOrder` and count it. It happens legitimately around
   snapshots and gaps, and an exception on the hot path is both slow and
   wrong. A rising count is a monitoring signal of book desync.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass
from enum import Enum


class Status(Enum):
    OK = 0
    UNKNOWN_ORDER = 1
    DUPLICATE_ID = 2
    BAD_QTY = 3


@dataclass
class Order:
    side: str
    price: int
    qty: int


class MboBook:
    def __init__(self) -> None:
        self.orders: dict[int, Order] = {}
        self.levels = {"B": {}, "S": {}}  # price -> aggregate qty
        self.prices = {"B": [], "S": []}  # sorted so the best is at the END
        self.unknown = 0

    def _key(self, side: str, price: int) -> int:
        return price if side == "B" else -price  # ascending list; best bid = max, best ask = min

    def _touch(self, side: str, price: int, delta: int) -> bool:
        lv = self.levels[side]
        was_best = self.best(side)
        new = lv.get(price, 0) + delta
        keys = self.prices[side]
        if price not in lv:
            bisect.insort(keys, self._key(side, price))
        if new == 0:
            del lv[price]
            keys.pop(bisect.bisect_left(keys, self._key(side, price)))
        else:
            lv[price] = new
        return self.best(side) != was_best

    def add(self, oid: int, side: str, price: int, qty: int) -> tuple[Status, bool]:
        if oid in self.orders:
            return Status.DUPLICATE_ID, False
        if qty <= 0:
            return Status.BAD_QTY, False
        self.orders[oid] = Order(side, price, qty)
        return Status.OK, self._touch(side, price, qty)

    def reduce(self, oid: int, qty: int | None = None) -> tuple[Status, bool]:
        """cancel (qty=None means all) or execute: same book effect."""
        o = self.orders.get(oid)
        if o is None:
            self.unknown += 1
            return Status.UNKNOWN_ORDER, False
        q = o.qty if qty is None else min(qty, o.qty)
        o.qty -= q
        if o.qty == 0:
            del self.orders[oid]
        return Status.OK, self._touch(o.side, o.price, -q)

    def best(self, side: str) -> tuple[int, int] | None:
        keys = self.prices[side]
        if not keys:
            return None
        px = keys[-1] if side == "B" else -keys[-1]
        return px, self.levels[side][px]

    def depth(self, side: str, n: int) -> list[tuple[int, int]]:
        keys = self.prices[side][::-1][:n]
        return [((k if side == "B" else -k), self.levels[side][k if side == "B" else -k]) for k in keys]

    def crossed(self) -> bool:
        b, a = self.best("B"), self.best("S")
        return bool(b and a and b[0] >= a[0])


def main() -> None:
    book = MboBook()
    for oid, side, px, q in ((1, "B", 19_010, 100), (2, "B", 19_009, 200), (3, "S", 19_012, 50),
                             (4, "S", 19_011, 70), (5, "B", 19_010, 30)):
        st, top = book.add(oid, side, px, q)
        print(f"add {oid} {side} {q}@{px}: {st.name}, top changed={top}")
    print("bids:", book.depth("B", 5), "| asks:", book.depth("S", 5))
    print("execute 4 fully:", book.reduce(4, 70), "-> best ask", book.best("S"))
    print("cancel unknown 99:", book.reduce(99), "| unknown count", book.unknown, "| crossed:", book.crossed())


def check() -> None:
    b = MboBook()
    assert b.add(1, "B", 100, 10) == (Status.OK, True)
    assert b.add(2, "B", 99, 5) == (Status.OK, False)
    assert b.add(3, "B", 100, 7) == (Status.OK, True)  # top size changed
    assert b.add(1, "B", 1, 1)[0] is Status.DUPLICATE_ID
    assert b.best("B") == (100, 17) and b.depth("B", 2) == [(100, 17), (99, 5)]
    b.add(4, "S", 102, 4)
    b.add(5, "S", 101, 6)
    assert b.best("S") == (101, 6) and not b.crossed()
    assert b.reduce(5, 6) == (Status.OK, True) and b.best("S") == (102, 4)
    assert b.reduce(1) == (Status.OK, True) and b.best("B") == (100, 7)
    assert b.reduce(42)[0] is Status.UNKNOWN_ORDER and b.unknown == 1
    b.add(6, "B", 103, 1)
    assert b.crossed()


if __name__ == "__main__":
    main()
