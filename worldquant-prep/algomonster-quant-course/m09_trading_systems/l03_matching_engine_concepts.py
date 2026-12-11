"""Matching Engine Concepts.

Source: https://algo.monster/courses/quant/quant_matching_engine_concepts
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"How does an exchange decide who trades with whom? Explain price-time
priority, order types like IOC and post-only, and how the opening auction
picks its price."

Model
-----
* **Continuous double auction** with **price-time priority** (most equity
  venues): an incoming order matches against the best opposite price first,
  and within a level **first come, first served**. The trade prints at the
  **resting** order's price, so the aggressor gets price improvement if it
  crossed further.
* Other allocation rules: **pro-rata** (many futures, e.g. some CME
  interest-rate contracts: fills split by size, sometimes with a
  top-order/FIFO component) rewards size over speed; size-time hybrids.
* Order types and instructions:
    - **limit** (rests if it doesn't cross), **market** (takes liquidity at
      any price, usually protected by collars);
    - **IOC** (immediate-or-cancel: fill what you can, cancel the rest) and
      **FOK** (fill fully at once or cancel entirely);
    - **post-only** (reject or reprice if it would take liquidity: a maker
      guarantee for rebates);
    - hidden/iceberg (display qty < total; the refill usually loses time
      priority), stop orders, pegged orders;
    - **self-trade prevention** (cancel newest/oldest/both if buy and sell
      come from the same firm or account).
* **Auctions** (open, close, after halts): collect orders without matching,
  then choose one **clearing price** that **maximizes executed volume**.
  Tie-breakers minimize the imbalance, then go nearest to a reference
  price. Everything trades at that single price. `auction_price` below
  implements the volume maximization with an imbalance tie-break.
* Engine properties: **deterministic** (the same input sequence gives the
  same output), a **single-threaded matcher per instrument** (a sequencer
  orders all inputs, so no locks are needed), journaling of the input stream
  for replay and failover, and market-data output generated from the same
  event stream.
* `p02_limit_order_book.py` in this module implements continuous matching.

C++ -> Python
-------------
* `match_ioc` below is the continuous matching loop for an aggressive IOC
  against a price-time book (levels as dict of deques), and `auction_price`
  is the uncross algorithm. They're compact, exact, and good to rehearse.

Say it out loud
---------------
"Price-time priority: the best price first, then arrival order, and trades
print at the resting price. IOC fills what it can and cancels the rest; FOK is
all or nothing; post-only never takes. Auctions pick the single price that
maximizes matched volume, breaking ties by minimum imbalance and then by
reference price. The matcher is a deterministic single writer behind a
sequencer."

Checkpoint
----------
Q: Asks: 100 @ 10.01 (A, first), 200 @ 10.01 (B), 50 @ 10.02. An IOC buys
   250 @ 10.02. Fills?
A: 100 from A @ 10.01, then 150 from B @ 10.01. Everything prints at 10.01
   (the resting price). B keeps 50 at the front of its level, and 10.02 is
   untouched.
"""

from __future__ import annotations

from collections import deque


def match_ioc(asks: dict[int, deque], side_px_limit: int, qty: int) -> list[tuple[str, int, int]]:
    """Aggressive buy IOC against asks {price: deque[[owner, qty], ...]}. Returns fills (owner, px, qty)."""
    fills = []
    for px in sorted(asks):
        if px > side_px_limit or qty == 0:
            break
        level = asks[px]
        while level and qty:
            owner_qty = level[0]
            take = min(qty, owner_qty[1])
            fills.append((owner_qty[0], px, take))
            owner_qty[1] -= take
            qty -= take
            if owner_qty[1] == 0:
                level.popleft()
        if not level:
            del asks[px]
    return fills  # any remaining qty is cancelled (IOC)


def auction_price(bids: list[tuple[int, int]], asks: list[tuple[int, int]],
                  reference: int) -> tuple[int, int, int] | None:
    """(price, executed volume, imbalance) maximizing volume; ties -> min imbalance -> nearest reference."""
    candidates = sorted({p for p, _ in bids} | {p for p, _ in asks})
    best = None
    for p in candidates:
        demand = sum(q for bp, q in bids if bp >= p)
        supply = sum(q for ap, q in asks if ap <= p)
        vol = min(demand, supply)
        if vol == 0:
            continue
        key = (vol, -abs(demand - supply), -abs(p - reference))
        if best is None or key > best[0]:
            best = (key, (p, vol, demand - supply))
    return best[1] if best else None


def fok_ok(asks: dict[int, deque], limit: int, qty: int) -> bool:
    available = sum(q for px, lv in asks.items() if px <= limit for _, q in lv)
    return available >= qty


def book() -> dict[int, deque]:
    return {1001: deque([["A", 100], ["B", 200]]), 1002: deque([["C", 50]])}


def main() -> None:
    asks = book()
    print("IOC buy 250 @ 10.02:", match_ioc(asks, 1002, 250), "| remaining asks:", {k: list(v) for k, v in asks.items()})
    print("FOK buy 400 @ 10.02 possible?", fok_ok(book(), 1002, 400))
    bids = [(1003, 300), (1002, 200), (1001, 100)]
    offers = [(1000, 150), (1001, 250), (1002, 300)]
    print("opening auction (price, volume, imbalance):", auction_price(bids, offers, reference=1001))


def check() -> None:
    asks = book()
    assert match_ioc(asks, 1002, 250) == [("A", 1001, 100), ("B", 1001, 150)]
    assert list(asks[1001]) == [["B", 50]] and 1002 in asks
    asks = book()
    assert match_ioc(asks, 1000, 10) == []  # doesn't cross
    assert fok_ok(book(), 1002, 350) and not fok_ok(book(), 1002, 351)
    bids = [(1003, 300), (1002, 200), (1001, 100)]
    offers = [(1000, 150), (1001, 250), (1002, 300)]
    assert auction_price(bids, offers, 1001) == (1002, 500, -200)
    assert auction_price([(99, 10)], [(100, 10)], 100) is None


if __name__ == "__main__":
    main()
