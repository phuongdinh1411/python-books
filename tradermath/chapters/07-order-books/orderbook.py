"""Chapter 7 reference: a single-symbol limit order book, an OMS, and an auction.

Original teaching code (see chapters/07-order-books/README.md). Conventions:

* Prices are positive integer ticks; quantities are positive integer lots.
* Price-time priority: better price first, then earlier arrival.
* Trades execute at the *resting* (passive) order's price.
* Single-threaded. No fees, no self-trade prevention (that's an exercise).
"""
from __future__ import annotations

import heapq
from collections import OrderedDict
from dataclasses import dataclass, field
from enum import StrEnum


class Side(StrEnum):
    BUY = "B"
    SELL = "S"


class TIF(StrEnum):
    GTC = "GTC"  # rest the remainder on the book
    IOC = "IOC"  # fill what crosses now, cancel the remainder
    FOK = "FOK"  # fill completely now, or do nothing


@dataclass(frozen=True)
class Fill:
    aggressor_id: int
    passive_id: int
    price: int
    qty: int


@dataclass
class Order:
    id: int
    side: Side
    price: int
    qty: int  # remaining quantity


@dataclass
class Result:
    fills: list[Fill] = field(default_factory=list)
    remaining: int = 0     # quantity not filled by this action
    rested: bool = False   # remainder now sits on the book


# --------------------------------------------------------------------------- book


class _BookSide:
    """price -> FIFO level, plus a heap of prices with lazy deletion for O(log L) best.

    `_in_heap` holds every price that currently has an entry in `_heap` (live or stale).
    A price is pushed only if it isn't already there, so the heap never holds duplicates
    and its size stays at most (live levels + stale prices not yet popped), each distinct.
    Without it, creating and emptying a level behind the best price over and over would
    push a new copy each time and grow the heap without bound."""

    def __init__(self, is_bid: bool):
        self.is_bid = is_bid
        self.levels: dict[int, OrderedDict[int, Order]] = {}
        self._heap: list[int] = []  # -price for bids so the heap top is the best price
        self._in_heap: set[int] = set()

    def best(self) -> int | None:
        while self._heap:
            price = -self._heap[0] if self.is_bid else self._heap[0]
            if price in self.levels:
                return price
            heapq.heappop(self._heap)  # level emptied earlier: discard stale entry
            self._in_heap.discard(price)
        return None

    def add(self, order: Order) -> None:
        level = self.levels.get(order.price)
        if level is None:
            level = self.levels[order.price] = OrderedDict()
            if order.price not in self._in_heap:  # a stale entry for this price is reused
                heapq.heappush(self._heap, -order.price if self.is_bid else order.price)
                self._in_heap.add(order.price)
        level[order.id] = order  # appended at the back: time priority

    def remove(self, order: Order) -> None:
        level = self.levels[order.price]
        del level[order.id]
        if not level:
            del self.levels[order.price]  # never leave empty levels behind

    def crosses(self, limit: int | None, price: int) -> bool:
        """Would an incoming opposite order with `limit` trade against `price` on this side?"""
        if limit is None:  # market order
            return True
        return limit <= price if self.is_bid else limit >= price

    def level_qty(self, price: int) -> int:
        return sum(o.qty for o in self.levels[price].values())

    def prices_best_first(self) -> list[int]:
        return sorted(self.levels, reverse=self.is_bid)

    def depth(self, n: int) -> list[tuple[int, int]]:
        return [(p, self.level_qty(p)) for p in self.prices_best_first()[:n]]


def _is_pos_int(x: object) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x > 0


class OrderBook:
    def __init__(self) -> None:
        self.bids = _BookSide(is_bid=True)
        self.asks = _BookSide(is_bid=False)
        self.orders: dict[int, Order] = {}  # live resting orders by id

    # ---- queries
    def best_bid(self) -> int | None:
        return self.bids.best()

    def best_ask(self) -> int | None:
        return self.asks.best()

    def depth(self, n: int = 5) -> dict[str, list[tuple[int, int]]]:
        """L2 snapshot: aggregated quantity per price, best first."""
        return {"bids": self.bids.depth(n), "asks": self.asks.depth(n)}

    # ---- commands
    def submit(self, oid: int, side: Side, qty: int, price: int | None = None,
               tif: TIF = TIF.GTC) -> Result:
        """Limit order if `price` is given, market order if None (market never rests)."""
        side, tif = Side(side), TIF(tif)
        if oid in self.orders:
            raise ValueError(f"duplicate live order id {oid}")
        if not _is_pos_int(qty):
            raise ValueError("qty must be a positive int")
        if price is not None and not _is_pos_int(price):
            raise ValueError("price must be a positive int (ticks) or None")
        if price is None and tif is TIF.GTC:
            tif = TIF.IOC

        if tif is TIF.FOK and self._crossable_qty(side, price, qty) < qty:
            return Result(remaining=qty)

        fills, remaining = self._match(oid, side, qty, price)
        rested = remaining > 0 and tif is TIF.GTC
        if rested:
            self._rest(Order(oid, side, price, remaining))
        return Result(fills, remaining, rested)

    def cancel(self, oid: int) -> Order:
        order = self.orders.pop(oid)  # KeyError if unknown / already gone
        self._side(order.side).remove(order)
        return order

    def amend(self, oid: int, new_qty: int, new_price: int | None = None) -> Result:
        """Change remaining qty and/or price.

        Reducing qty at the same price keeps time priority. Anything else
        (qty up, price change) is cancel + resubmit: back of the queue, and it
        can trade immediately if the new price crosses.
        """
        order = self.orders[oid]
        if not _is_pos_int(new_qty):
            raise ValueError("new_qty must be a positive int; use cancel() to remove")
        price = order.price if new_price is None else new_price
        if not _is_pos_int(price):
            raise ValueError("new_price must be a positive int (ticks)")
        if price == order.price and new_qty <= order.qty:
            order.qty = new_qty  # in place: keeps its spot in the FIFO
            return Result(remaining=new_qty, rested=True)
        self.cancel(oid)
        return self.submit(oid, order.side, new_qty, price, TIF.GTC)

    # ---- internals
    def _side(self, side: Side) -> _BookSide:
        return self.bids if side is Side.BUY else self.asks

    def _opposite(self, side: Side) -> _BookSide:
        return self.asks if side is Side.BUY else self.bids

    def _rest(self, order: Order) -> None:
        self._side(order.side).add(order)
        self.orders[order.id] = order

    def _match(self, oid: int, side: Side, qty: int, limit: int | None) -> tuple[list[Fill], int]:
        book = self._opposite(side)
        fills: list[Fill] = []
        while qty:
            best = book.best()
            if best is None or not book.crosses(limit, best):
                break
            level = book.levels[best]
            passive = next(iter(level.values()))  # oldest order at the best price
            take = min(qty, passive.qty)
            fills.append(Fill(oid, passive.id, best, take))
            qty -= take
            passive.qty -= take
            if passive.qty == 0:
                book.remove(passive)
                del self.orders[passive.id]
        return fills, qty

    def _crossable_qty(self, side: Side, limit: int | None, needed: int) -> int:
        book, total = self._opposite(side), 0
        for price in book.prices_best_first():
            if not book.crosses(limit, price):
                break
            total += book.level_qty(price)
            if total >= needed:
                break
        return total

    def check_invariants(self) -> None:
        """Raise AssertionError if the book's internal structures disagree."""
        seen: dict[int, Order] = {}
        for side in (self.bids, self.asks):
            for price, level in side.levels.items():
                assert level, f"empty level {price}"
                for oid, o in level.items():
                    assert oid == o.id and o.price == price and o.qty > 0
                    assert (o.side is Side.BUY) == side.is_bid
                    seen[oid] = o
        assert seen.keys() == self.orders.keys()
        assert all(self.orders[k] is v for k, v in seen.items())
        bb, ba = self.best_bid(), self.best_ask()
        assert bb == max(self.bids.levels, default=None)
        assert ba == min(self.asks.levels, default=None)
        assert bb is None or ba is None or bb < ba, "book is crossed"
        for side in (self.bids, self.asks):
            heap_prices = [-p if side.is_bid else p for p in side._heap]
            assert len(heap_prices) == len(side._in_heap) == len(set(heap_prices))
            assert set(heap_prices) == side._in_heap >= side.levels.keys()


# --------------------------------------------------------------------------- OMS


class State(StrEnum):
    PENDING_NEW = "PENDING_NEW"
    NEW = "NEW"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    PENDING_CANCEL = "PENDING_CANCEL"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


TERMINAL = frozenset({State.FILLED, State.CANCELLED, State.REJECTED})


@dataclass
class ManagedOrder:
    client_id: str
    symbol: str
    side: Side
    qty: int
    price: int
    state: State = State.PENDING_NEW
    filled: int = 0
    exec_ids: set[str] = field(default_factory=set)

    @property
    def leaves(self) -> int:
        return 0 if self.state in TERMINAL else self.qty - self.filled


class OMS:
    """Tracks *our* orders from the exchange's execution reports. Position lives here too,
    but only fills change it; order state and position are updated together per fill."""

    def __init__(self, max_order_qty: int = 10_000, max_abs_position: int = 50_000):
        self.orders: dict[str, ManagedOrder] = {}
        self.position: dict[str, int] = {}
        self.max_order_qty = max_order_qty
        self.max_abs_position = max_abs_position

    def new_order(self, client_id: str, symbol: str, side: Side, qty: int, price: int) -> ManagedOrder:
        if client_id in self.orders:
            raise ValueError("client ids must be unique")
        order = ManagedOrder(client_id, symbol, Side(side), qty, price)
        self.orders[client_id] = order
        if not self._risk_ok(order):
            order.state = State.REJECTED  # pre-trade check: never sent
        return order

    def _risk_ok(self, o: ManagedOrder) -> bool:
        if not _is_pos_int(o.qty) or o.qty > self.max_order_qty:
            return False
        signed = o.qty if o.side is Side.BUY else -o.qty
        # worst case: this order and all our other live orders on the same side fill.
        # Directional check allows risk-reducing orders even if position already exceeds the limit.
        same_side = sum(x.leaves for x in self.orders.values()
                        if x is not o and x.symbol == o.symbol and x.side is o.side)
        pos = self.position.get(o.symbol, 0)
        if signed > 0:
            return pos + signed + same_side <= self.max_abs_position
        return pos + signed - same_side >= -self.max_abs_position

    def on_ack(self, client_id: str) -> None:
        o = self.orders[client_id]
        if o.state is State.PENDING_NEW:
            o.state = State.NEW

    def on_reject(self, client_id: str) -> None:
        o = self.orders[client_id]
        if o.state in (State.PENDING_NEW, State.NEW):
            o.state = State.REJECTED

    def request_cancel(self, client_id: str) -> bool:
        o = self.orders[client_id]
        if o.state in TERMINAL or o.state is State.PENDING_NEW:
            return False
        o.state = State.PENDING_CANCEL
        return True

    def on_cancelled(self, client_id: str) -> None:
        o = self.orders[client_id]
        if o.state not in TERMINAL:
            o.state = State.CANCELLED

    def on_cancel_reject(self, client_id: str) -> None:
        """The exchange refused our cancel (e.g. too late): the order is still working.
        Restore the state it would have without the request. A reject that arrives after
        the order went terminal (filled while the cancel was in flight) changes nothing."""
        o = self.orders[client_id]
        if o.state is State.PENDING_CANCEL:
            o.state = State.PARTIALLY_FILLED if o.filled else State.NEW

    def on_fill(self, client_id: str, exec_id: str, qty: int, price: int) -> bool:
        """Apply a fill. Returns False for a duplicate report. Late fills after a cancel
        request are real trades and are applied; overfills are an error."""
        o = self.orders[client_id]
        if exec_id in o.exec_ids:
            return False  # idempotent replay
        if o.state in TERMINAL or qty <= 0:
            raise ValueError(f"fill on {o.state.value} order {client_id}")
        if o.filled + qty > o.qty:
            raise ValueError("overfill")
        o.exec_ids.add(exec_id)
        o.filled += qty
        sign = 1 if o.side is Side.BUY else -1
        self.position[o.symbol] = self.position.get(o.symbol, 0) + sign * qty
        if o.filled == o.qty:
            o.state = State.FILLED
        elif o.state is not State.PENDING_CANCEL:
            o.state = State.PARTIALLY_FILLED
        return True


# --------------------------------------------------------------------------- auction


@dataclass(frozen=True)
class AuctionOrder:
    id: int
    side: Side
    price: int
    qty: int
    seq: int  # arrival order


def clearing_price(orders: list[AuctionOrder], reference: int) -> tuple[int | None, int]:
    """Single price maximising executed volume. Ties: smallest |imbalance|,
    then closest to `reference`, then the lower price. Returns (price, volume)."""
    best_key: tuple[int, int, int, int] | None = None
    best: tuple[int | None, int] = (None, 0)
    for p in sorted({o.price for o in orders}):
        demand = sum(o.qty for o in orders if o.side is Side.BUY and o.price >= p)
        supply = sum(o.qty for o in orders if o.side is Side.SELL and o.price <= p)
        volume = min(demand, supply)
        if volume == 0:
            continue
        key = (-volume, abs(demand - supply), abs(p - reference), p)
        if best_key is None or key < best_key:
            best_key, best = key, (p, volume)
    return best


def uncross(orders: list[AuctionOrder], reference: int) -> tuple[int | None, list[tuple[int, int, int]]]:
    """Run the auction. Returns (price, [(buy_id, sell_id, qty), ...]) with price-time allocation."""
    price, volume = clearing_price(orders, reference)
    if price is None:
        return None, []
    buys = sorted((o for o in orders if o.side is Side.BUY and o.price >= price),
                  key=lambda o: (-o.price, o.seq))
    sells = sorted((o for o in orders if o.side is Side.SELL and o.price <= price),
                   key=lambda o: (o.price, o.seq))
    trades: list[tuple[int, int, int]] = []
    bi = si = 0
    bleft, sleft = buys[0].qty, sells[0].qty
    while volume:
        q = min(bleft, sleft, volume)
        trades.append((buys[bi].id, sells[si].id, q))
        volume -= q
        bleft -= q
        sleft -= q
        if bleft == 0 and volume:
            bi += 1
            bleft = buys[bi].qty
        if sleft == 0 and volume:
            si += 1
            sleft = sells[si].qty
    return price, trades
