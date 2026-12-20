"""A limit order book built step by step, as an object API rather than a stdin solver.

A companion to Problem 9.2 (`p02_limit_order_book.py`): the same price-time
priority matching, written as `OrderBook.add_order(Order) -> list[Trade]` with
partial fills, cancel, spread and depth, input validation and market orders.

Data structures: a dict of `PriceLevel`s per side, each holding an
`OrderedDict` of orders (FIFO, O(1) cancel) and its running volume (fast
depth), plus a max-heap of bid prices and a min-heap of ask prices with lazy
deletion for the best price. `test_order_book.py` checks invariants and runs a
randomized comparison against a reference book. Run this file for a demo.
"""

import heapq
from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum


class Side(Enum):
  BUY = "BUY"
  SELL = "SELL"


@dataclass
class Order:
  id: str
  side: Side
  price: int | None  # None = market order
  quantity: int


@dataclass
class Trade:
  buy_id: str
  sell_id: str
  price: int
  quantity: int


class PriceLevel:
  """FIFO queue of orders at one price, plus their total quantity.

  Invariant: volume == sum of quantity of all orders in the queue.
  Only this class may change volume or a resting order's quantity.
  """

  def __init__(self) -> None:
    self.orders: OrderedDict[str, Order] = OrderedDict()
    self.volume = 0

  def add(self, order: Order) -> None:
    self.orders[order.id] = order
    self.volume += order.quantity

  def head(self) -> Order:
    return next(iter(self.orders.values()))

  def fill_head(self, qty: int) -> None:
    order = self.head()
    order.quantity -= qty
    self.volume -= qty
    if order.quantity == 0:
      self.orders.popitem(last=False)

  def remove(self, order: Order) -> None:
    del self.orders[order.id]
    self.volume -= order.quantity

  def is_empty(self) -> bool:
    return not self.orders


class OrderBook:
  def __init__(self) -> None:
    self.bids: dict[int, PriceLevel] = {}  # price -> level
    self.asks: dict[int, PriceLevel] = {}
    self.orders: dict[str, Order] = {}  # id -> resting order
    self.seen_ids: set[str] = set()  # every id ever accepted
    self.bid_max_heap: list[int] = []
    self.ask_min_heap: list[int] = []

  def add_order(self, order: Order) -> list[Trade]:
    self._validate(order)
    self.seen_ids.add(order.id)
    trades = self._match(order)
    if order.quantity > 0 and order.price is not None:  # market orders never rest
      book = self.bids if order.side == Side.BUY else self.asks
      if order.price not in book:  # push once per new level, not per order
        if order.side == Side.BUY:
          heapq.heappush(self.bid_max_heap, -order.price)
        else:
          heapq.heappush(self.ask_min_heap, order.price)
      book.setdefault(order.price, PriceLevel()).add(order)
      self.orders[order.id] = order
    return trades

  def _validate(self, order: Order) -> None:
    if not isinstance(order.id, str) or not order.id:
      raise ValueError("order id must be a non-empty string")
    if order.id in self.seen_ids:
      raise ValueError(f"duplicate order id: {order.id}")
    if not isinstance(order.side, Side):
      raise ValueError(f"side must be Side.BUY or Side.SELL, got {order.side!r}")
    if order.price is not None and (type(order.price) is not int or order.price <= 0):
      raise ValueError(f"price must be a positive int (ticks), got {order.price!r}")
    if type(order.quantity) is not int or order.quantity <= 0:
      raise ValueError(f"quantity must be a positive int, got {order.quantity!r}")

  def _match(self, order: Order) -> list[Trade]:
    trades = []
    opposite = self.asks if order.side == Side.BUY else self.bids

    while order.quantity > 0:
      best = self.best_ask() if order.side == Side.BUY else self.best_bid()
      if best is None:
        break
      if order.price is not None:  # limit order: respect the price limit
        if order.side == Side.BUY and best > order.price:
          break
        if order.side == Side.SELL and best < order.price:
          break

      level = opposite[best]
      resting = level.head()
      qty = min(order.quantity, resting.quantity)
      order.quantity -= qty
      level.fill_head(qty)

      if order.side == Side.BUY:
        trades.append(Trade(order.id, resting.id, best, qty))
      else:
        trades.append(Trade(resting.id, order.id, best, qty))

      if resting.quantity == 0:
        del self.orders[resting.id]
        if level.is_empty():
          del opposite[best]

    return trades

  def best_bid(self):
    while self.bid_max_heap and -self.bid_max_heap[0] not in self.bids:
      heapq.heappop(self.bid_max_heap)  # stale: that level was emptied
    return -self.bid_max_heap[0] if self.bid_max_heap else None

  def best_ask(self):
    while self.ask_min_heap and self.ask_min_heap[0] not in self.asks:
      heapq.heappop(self.ask_min_heap)
    return self.ask_min_heap[0] if self.ask_min_heap else None

  def cancel(self, id: str) -> bool:
    order = self.orders.pop(id, None)  # remove from the lookup too
    if order is None:
      return False
    book = self.bids if order.side == Side.BUY else self.asks
    level = book[order.price]
    level.remove(order)
    if level.is_empty():
      del book[order.price]
    return True

  def spread(self):
    best_bid, best_ask = self.best_bid(), self.best_ask()

    if best_bid is None or best_ask is None:
      return None
    return best_ask - best_bid

  def depth(self, level: int = 5) -> dict[str, list[tuple[int, int]]]:
    def summarize(book, prices):
      return [(p, book[p].volume) for p in prices]

    top_bid_prices = heapq.nlargest(level, self.bids)
    top_ask_prices = heapq.nsmallest(level, self.asks)

    return {
      "bids": summarize(self.bids, top_bid_prices),
      "asks": summarize(self.asks, top_ask_prices),
    }



if __name__ == "__main__":
  book = OrderBook()
  book.add_order(Order("Ann", Side.SELL, 10050, 100))
  book.add_order(Order("Bob", Side.SELL, 10050, 40))
  book.add_order(Order("Carl", Side.SELL, 10100, 200))
  book.add_order(Order("Fay", Side.BUY, 10000, 150))

  for t in book.add_order(Order("Zoe", Side.BUY, 10100, 250)):
    print(t)
  # Trade(buy_id='Zoe', sell_id='Ann',  price=10050, quantity=100)
  # Trade(buy_id='Zoe', sell_id='Bob',  price=10050, quantity=40)
  # Trade(buy_id='Zoe', sell_id='Carl', price=10100, quantity=110)

  print(book.depth())
  # {'bids': [(10000, 150)], 'asks': [(10100, 90)]}

  print(book.add_order(Order("Yan", Side.BUY, 9975, 50)))

  # --- Step 5: bad input is rejected, book is unchanged ---
  bad_orders = [
    Order("", Side.BUY, 10000, 10),  # empty id
    Order("Yan", Side.BUY, 10000, 10),  # duplicate (resting)
    Order("Ann", Side.BUY, 10000, 10),  # duplicate (already filled)
    Order("X1", "BUY", 10000, 10),  # str instead of Side
    Order("X2", Side.BUY, 100.5, 10),  # float price
    Order("X3", Side.BUY, -1, 10),  # negative price
    Order("X4", Side.BUY, 10000, 0),  # zero quantity
    Order("X5", Side.BUY, 10000, True),  # bool sneaks past isinstance(int)
  ]
  for o in bad_orders:
    try:
      book.add_order(o)
      print("ACCEPTED (bug!):", o)
    except ValueError as e:
      print("rejected:", e)

  print(book.depth())

  # --- cancel twice no longer crashes ---
  print(book.cancel("Yan"), book.cancel("Yan"))  # True False

  # --- Step 6: market orders ---
  book = OrderBook()
  book.add_order(Order("Ann", Side.SELL, 10050, 100))
  book.add_order(Order("Carl", Side.SELL, 10100, 200))
  book.add_order(Order("Eve", Side.SELL, 10500, 300))

  mkt = Order("Kim", Side.BUY, None, 250)  # buy 250 now, any price
  for t in book.add_order(mkt):
    print(t)
  print("unfilled:", mkt.quantity, "| depth:", book.depth())

  mkt = Order("Lee", Side.SELL, None, 50)  # no buyers at all
  print(book.add_order(mkt), "unfilled:", mkt.quantity, "| bids:", book.bids)
