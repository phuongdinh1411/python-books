import random

import pytest

from order_book_step_by_step import Order, OrderBook, Side, Trade


# ---------- helpers ----------
def buy(oid, price, qty):
  return Order(oid, Side.BUY, price, qty)


def sell(oid, price, qty):
  return Order(oid, Side.SELL, price, qty)


def assert_invariants(book):
  for side in (book.bids, book.asks):
    for price, level in side.items():
      assert not level.is_empty()
      assert level.volume == sum(o.quantity for o in level.orders.values())
      assert all(o.price == price for o in level.orders.values())
  resting = {o.id for s in (book.bids, book.asks) for l in s.values() for o in l.orders.values()}
  assert resting == set(book.orders)


@pytest.fixture
def book():
  b = OrderBook()
  b.add_order(sell("Ann", 10050, 100))
  b.add_order(sell("Bob", 10050, 40))
  b.add_order(sell("Carl", 10100, 200))
  b.add_order(buy("Fay", 10000, 150))
  return b


# ---------- R2/R3: priority ----------
def test_best_price_fills_first(book):
  trades = book.add_order(buy("Zoe", 10100, 10))
  assert trades == [Trade("Zoe", "Ann", 10050, 10)]


def test_same_price_oldest_fills_first(book):
  trades = book.add_order(buy("Zoe", 10050, 120))
  assert [t.sell_id for t in trades] == ["Ann", "Bob"]


# ---------- R4/R5: matching ----------
def test_sweep_multiple_levels(book):
  trades = book.add_order(buy("Zoe", 10100, 250))
  assert trades == [
    Trade("Zoe", "Ann", 10050, 100),
    Trade("Zoe", "Bob", 10050, 40),
    Trade("Zoe", "Carl", 10100, 110),
  ]
  assert book.depth() == {"bids": [(10000, 150)], "asks": [(10100, 90)]}
  assert_invariants(book)


def test_trade_at_resting_price(book):
  (t,) = book.add_order(buy("Zoe", 99999, 10))
  assert t.price == 10050


def test_no_cross_rests(book):
  assert book.add_order(buy("Yan", 10020, 50)) == []
  assert book.best_bid() == 10020


def test_partial_fill_remainder_rests(book):
  book.add_order(buy("Zoe", 10050, 200))       # only 140 available at 10050
  assert book.best_bid() == 10050
  assert book.depth()["bids"][0] == (10050, 60)
  assert_invariants(book)


# ---------- R6: cancel ----------
def test_cancel_removes_and_keeps_queue_order(book):
  assert book.cancel("Ann") is True
  (t,) = book.add_order(buy("Zoe", 10050, 10))
  assert t.sell_id == "Bob"
  assert_invariants(book)


@pytest.mark.parametrize("oid", ["Nope", "Ann"])
def test_cancel_unknown_or_twice(book, oid):
  if oid == "Ann":
    book.cancel("Ann")
  assert book.cancel(oid) is False


def test_cancel_filled_order(book):
  book.add_order(buy("Zoe", 10050, 100))       # fills Ann
  assert book.cancel("Ann") is False


def test_cancel_after_partial_fill_updates_depth(book):
  book.add_order(buy("Zoe", 10050, 30))        # Ann 100 -> 70
  book.cancel("Ann")
  assert book.depth()["asks"][0] == (10050, 40)
  assert_invariants(book)


# ---------- R7/R8: market data ----------
def test_empty_book():
  b = OrderBook()
  assert (b.best_bid(), b.best_ask(), b.spread()) == (None, None, None)
  assert b.depth() == {"bids": [], "asks": []}


def test_spread_and_depth(book):
  assert book.spread() == 50
  assert book.depth(1) == {"bids": [(10000, 150)], "asks": [(10050, 140)]}


# ---------- R9: validation ----------
@pytest.mark.parametrize(
  "order",
  [
    Order("", Side.BUY, 10000, 1),
    Order("Ann", Side.BUY, 10000, 1),          # duplicate
    Order("X", "BUY", 10000, 1),
    Order("X", Side.BUY, 100.5, 1),
    Order("X", Side.BUY, 0, 1),
    Order("X", Side.BUY, 10000, 0),
    Order("X", Side.BUY, 10000, True),
  ],
)
def test_rejects_bad_orders_without_changing_book(book, order):
  before = book.depth(10)
  with pytest.raises(ValueError):
    book.add_order(order)
  assert book.depth(10) == before


def test_reused_id_of_filled_order_rejected(book):
  book.add_order(buy("Zoe", 10050, 100))
  with pytest.raises(ValueError):
    book.add_order(buy("Ann", 9000, 1))


# ---------- R10: market orders ----------
def test_market_order_sweeps_and_never_rests(book):
  mkt = Order("Kim", Side.BUY, None, 1000)
  trades = book.add_order(mkt)
  assert sum(t.quantity for t in trades) == 340
  assert mkt.quantity == 660
  assert book.best_ask() is None and "Kim" not in book.orders


def test_market_order_into_empty_side():
  b = OrderBook()
  assert b.add_order(Order("Lee", Side.SELL, None, 50)) == []
  assert b.bids == {}


# ---------- randomized: compare with a simple reference ----------
class ReferenceBook:
  """Slow but obviously-correct book: a flat list in arrival order."""

  def __init__(self):
    self.resting = []

  def add(self, o):
    trades = []
    while o.quantity > 0:
      others = [r for r in self.resting if r.side != o.side]
      if not others:
        break
      if o.side == Side.BUY:
        best = min(r.price for r in others)
        if o.price is not None and best > o.price:
          break
      else:
        best = max(r.price for r in others)
        if o.price is not None and best < o.price:
          break
      r = next(r for r in self.resting if r.side != o.side and r.price == best)
      q = min(o.quantity, r.quantity)
      o.quantity -= q
      r.quantity -= q
      b, s = (o, r) if o.side == Side.BUY else (r, o)
      trades.append(Trade(b.id, s.id, best, q))
      if r.quantity == 0:
        self.resting.remove(r)
    if o.quantity > 0 and o.price is not None:
      self.resting.append(o)
    return trades

  def cancel(self, oid):
    for r in self.resting:
      if r.id == oid:
        self.resting.remove(r)
        return True
    return False


@pytest.mark.parametrize("seed", range(5))
def test_matches_reference_on_random_flow(seed):
  rng = random.Random(seed)
  book, ref = OrderBook(), ReferenceBook()
  for i in range(2000):
    if rng.random() < 0.3 and book.orders:
      oid = rng.choice(list(book.orders))
      assert book.cancel(oid) == ref.cancel(oid)
    else:
      side = rng.choice([Side.BUY, Side.SELL])
      price = None if rng.random() < 0.05 else rng.randint(9900, 10100)
      qty = rng.randint(1, 50)
      assert book.add_order(Order(f"o{i}", side, price, qty)) == ref.add(
        Order(f"o{i}", side, price, qty)
      )
  assert_invariants(book)
