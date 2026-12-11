"""Tests for orderbook.py: unit cases + randomized comparison with a brute-force oracle."""
import random
import unittest

from orderbook import (
    OMS,
    TIF,
    AuctionOrder,
    Fill,
    OrderBook,
    Side,
    State,
    clearing_price,
    uncross,
)

B, S = Side.BUY, Side.SELL


class NaiveBook:
    """Obviously-correct O(n) oracle: a flat list of resting orders with arrival seq."""

    def __init__(self):
        self.rest, self.seq = [], 0  # [id, side, price, qty, seq]

    def _next(self):
        self.seq += 1
        return self.seq

    def submit(self, oid, side, qty, price, tif=TIF.GTC):
        def crosses(r):
            return r[1] != side and (price is None or (r[2] <= price if side is B else r[2] >= price))
        cand = sorted((r for r in self.rest if crosses(r)),
                      key=lambda r: ((r[2] if side is B else -r[2]), r[4]))
        if tif is TIF.FOK and sum(r[3] for r in cand) < qty:
            return [], qty
        fills = []
        for r in cand:
            if not qty:
                break
            t = min(qty, r[3])
            fills.append(Fill(oid, r[0], r[2], t))
            qty -= t
            r[3] -= t
        self.rest = [r for r in self.rest if r[3] > 0]
        if qty and price is not None and tif is TIF.GTC:
            self.rest.append([oid, side, price, qty, self._next()])
        return fills, qty

    def cancel(self, oid):
        self.rest = [r for r in self.rest if r[0] != oid]

    def amend(self, oid, new_qty, new_price):
        r = next(r for r in self.rest if r[0] == oid)
        if new_price == r[2] and new_qty <= r[3]:
            r[3] = new_qty
            return [], new_qty
        self.cancel(oid)
        return self.submit(oid, r[1], new_qty, new_price)

    def depth(self, side):
        agg = {}
        for r in self.rest:
            if r[1] is side:
                agg[r[2]] = agg.get(r[2], 0) + r[3]
        return sorted(agg.items(), reverse=side is B)


class OrderBookUnit(unittest.TestCase):
    def setUp(self):
        self.book = OrderBook()

    def test_price_then_time_priority_and_passive_price(self):
        b = self.book
        b.submit(1, S, 3, 101)
        b.submit(2, S, 4, 101)
        b.submit(3, S, 5, 100)
        r = b.submit(9, B, 10, 101)
        self.assertEqual(r.fills, [Fill(9, 3, 100, 5), Fill(9, 1, 101, 3), Fill(9, 2, 101, 2)])
        self.assertEqual((r.remaining, r.rested), (0, False))
        self.assertEqual(b.depth(), {"bids": [], "asks": [(101, 2)]})
        b.check_invariants()

    def test_remainder_rests_and_market_order_never_rests(self):
        b = self.book
        b.submit(1, S, 2, 100)
        r = b.submit(2, B, 5, 100)
        self.assertEqual((r.remaining, r.rested, b.best_bid()), (3, True, 100))
        r = b.submit(3, S, 10)  # market sell
        self.assertEqual(r.fills, [Fill(3, 2, 100, 3)])
        self.assertEqual((r.remaining, r.rested, b.best_bid()), (7, False, None))
        b.check_invariants()

    def test_ioc_and_fok(self):
        b = self.book
        b.submit(1, S, 5, 100)
        r = b.submit(2, B, 8, 100, TIF.FOK)
        self.assertEqual((r.fills, r.remaining), ([], 8))  # not enough: nothing happens
        self.assertEqual(b.depth()["asks"], [(100, 5)])
        r = b.submit(3, B, 8, 100, TIF.IOC)
        self.assertEqual((sum(f.qty for f in r.fills), r.remaining, r.rested), (5, 3, False))
        self.assertIsNone(b.best_bid())

    def test_cancel(self):
        b = self.book
        b.submit(1, B, 5, 99)
        b.submit(2, B, 5, 98)
        self.assertEqual(b.cancel(1).qty, 5)
        self.assertEqual(b.best_bid(), 98)
        with self.assertRaises(KeyError):
            b.cancel(1)
        b.check_invariants()

    def test_amend_down_keeps_priority_up_loses_it(self):
        b = self.book
        b.submit(1, S, 5, 100)
        b.submit(2, S, 5, 100)
        b.amend(1, 3)  # reduce: stays first
        self.assertEqual(b.submit(9, B, 1, 100).fills[0].passive_id, 1)
        b.amend(1, 10)  # increase: goes behind order 2
        self.assertEqual(b.submit(10, B, 1, 100).fills[0].passive_id, 2)

    def test_amend_price_can_cross(self):
        b = self.book
        b.submit(1, S, 5, 101)
        b.submit(2, B, 5, 99)
        r = b.amend(2, 5, 101)
        self.assertEqual(r.fills, [Fill(2, 1, 101, 5)])
        self.assertEqual(b.depth(), {"bids": [], "asks": []})

    def test_validation(self):
        b = self.book
        b.submit(1, B, 1, 100)
        for args in [(1, B, 1, 100), (2, B, 0, 100), (3, B, 1, 0), (4, B, 1, 100.5),
                     (5, B, True, 100), (6, B, 1, True)]:
            with self.assertRaises(ValueError):
                b.submit(*args)
        with self.assertRaises(ValueError):
            b.amend(1, 0)
        # Invalid amend must be atomic: live order remains untouched in book
        for bad_price in (-5, 0, 100.5, True):
            with self.assertRaises(ValueError):
                b.amend(1, 2, bad_price)
            self.assertIn(1, b.orders)
            self.assertEqual((b.orders[1].qty, b.orders[1].price), (1, 100))
        b.check_invariants()

    def test_filled_id_can_be_reused(self):
        b = self.book
        b.submit(1, S, 1, 100)
        b.submit(2, B, 1, 100)
        b.submit(1, S, 1, 100)  # order 1 is gone, so the id is free again
        b.check_invariants()


class OrderBookHeapBound(unittest.TestCase):
    def test_level_churn_behind_best_does_not_grow_heap(self):
        # Regression: a level created and emptied behind the best price used to push a
        # fresh heap entry each time, so the heap grew with churn, not with live levels.
        b = OrderBook()
        b.submit(1, Side.BUY, 1, 100)
        b.submit(2, Side.SELL, 1, 200)
        for i in range(3, 20_003):
            side, price = (Side.BUY, 90) if i % 2 else (Side.SELL, 210)
            b.submit(i, side, 1, price)
            b.cancel(i)
        b.check_invariants()
        self.assertLessEqual(len(b.bids._heap), 2)
        self.assertLessEqual(len(b.asks._heap), 2)
        self.assertEqual((b.best_bid(), b.best_ask()), (100, 200))

    def test_reused_stale_price_still_found_as_best(self):
        b = OrderBook()
        b.submit(1, Side.BUY, 1, 100)
        b.cancel(1)                      # 100 is now a stale heap entry
        b.submit(2, Side.BUY, 1, 100)    # reuses it instead of pushing a duplicate
        self.assertEqual(b.best_bid(), 100)
        self.assertEqual(len(b.bids._heap), 1)
        b.check_invariants()


class OrderBookRandomized(unittest.TestCase):
    def test_matches_naive_oracle(self):
        rng = random.Random(7)
        for _trial in range(200):
            book, naive, next_id = OrderBook(), NaiveBook(), 1
            for _step in range(60):
                live = list(book.orders)
                op = rng.random()
                if op < 0.15 and live:
                    oid = rng.choice(live)
                    book.cancel(oid)
                    naive.cancel(oid)
                elif op < 0.3 and live:
                    oid = rng.choice(live)
                    q, p = rng.randint(1, 8), rng.choice([None, rng.randint(95, 105)])
                    p = book.orders[oid].price if p is None else p
                    r = book.amend(oid, q, p)
                    nf, _ = naive.amend(oid, q, p)
                    self.assertEqual(r.fills, nf)
                else:
                    side = rng.choice([B, S])
                    qty = rng.randint(1, 10)
                    price = None if rng.random() < 0.1 else rng.randint(95, 105)
                    tif = rng.choice([TIF.GTC, TIF.GTC, TIF.IOC, TIF.FOK])
                    r = book.submit(next_id, side, qty, price, tif)
                    nf, nrem = naive.submit(next_id, side, qty, price, tif)
                    self.assertEqual((r.fills, r.remaining), (nf, nrem))
                    next_id += 1
                book.check_invariants()
                self.assertEqual(book.depth(100)["bids"], naive.depth(B))
                self.assertEqual(book.depth(100)["asks"], naive.depth(S))


class OMSTests(unittest.TestCase):
    def test_lifecycle_duplicates_and_late_fill(self):
        oms = OMS()
        o = oms.new_order("c1", "XYZ", B, 100, 50)
        self.assertEqual(o.state, State.PENDING_NEW)
        self.assertFalse(oms.request_cancel("c1"))  # can't cancel before ack
        oms.on_ack("c1")
        self.assertTrue(oms.on_fill("c1", "e1", 40, 50))
        self.assertFalse(oms.on_fill("c1", "e1", 40, 50))  # duplicate report ignored
        self.assertEqual((o.state, o.filled, o.leaves, oms.position["XYZ"]),
                         (State.PARTIALLY_FILLED, 40, 60, 40))
        self.assertTrue(oms.request_cancel("c1"))
        oms.on_fill("c1", "e2", 10, 50)  # late fill while cancel in flight is real
        self.assertEqual(o.state, State.PENDING_CANCEL)
        oms.on_cancelled("c1")
        self.assertEqual((o.state, o.leaves, oms.position["XYZ"]), (State.CANCELLED, 0, 50))
        with self.assertRaises(ValueError):
            oms.on_fill("c1", "e3", 1, 50)

    def test_cancel_reject_restores_working_state(self):
        oms = OMS()
        a = oms.new_order("a", "XYZ", B, 10, 50)
        oms.on_ack("a")
        oms.request_cancel("a")
        oms.on_cancel_reject("a")                     # nothing filled: back to NEW
        self.assertEqual((a.state, a.leaves), (State.NEW, 10))
        oms.on_fill("a", "e1", 4, 50)
        oms.request_cancel("a")
        oms.on_cancel_reject("a")
        self.assertEqual((a.state, a.leaves), (State.PARTIALLY_FILLED, 6))
        self.assertTrue(oms.request_cancel("a"))      # can try again
        oms.on_fill("a", "e2", 6, 50)                 # filled while the cancel was in flight
        oms.on_cancel_reject("a")                     # "too late to cancel" must not revive it
        self.assertEqual(a.state, State.FILLED)

    def test_overfill_and_full_fill(self):
        oms = OMS()
        oms.new_order("c1", "XYZ", S, 10, 50)
        oms.on_ack("c1")
        with self.assertRaises(ValueError):
            oms.on_fill("c1", "e1", 11, 50)
        oms.on_fill("c1", "e1", 10, 50)
        self.assertEqual((oms.orders["c1"].state, oms.position["XYZ"]), (State.FILLED, -10))

    def test_risk_checks(self):
        oms = OMS(max_order_qty=100, max_abs_position=150)
        self.assertEqual(oms.new_order("a", "X", B, 101, 1).state, State.REJECTED)
        self.assertEqual(oms.new_order("b", "X", B, 100, 1).state, State.PENDING_NEW)
        self.assertEqual(oms.new_order("c", "X", B, 60, 1).state, State.REJECTED)  # 100 live + 60
        self.assertEqual(oms.new_order("d", "X", S, 100, 1).state, State.PENDING_NEW)
        with self.assertRaises(ValueError):
            oms.new_order("b", "X", B, 1, 1)

    def test_risk_allows_reducing_when_over_limit(self):
        oms = OMS(max_order_qty=100, max_abs_position=50)
        oms.position["X"] = 60  # e.g., after an intraday limit reduction
        self.assertEqual(oms.new_order("sell1", "X", S, 10, 100).state, State.PENDING_NEW)
        self.assertEqual(oms.new_order("buy1", "X", B, 1, 100).state, State.REJECTED)


class AuctionTests(unittest.TestCase):
    def test_clearing_price_and_allocation(self):
        orders = [AuctionOrder(1, B, 102, 5, 1), AuctionOrder(2, B, 101, 5, 2),
                  AuctionOrder(3, B, 100, 5, 3), AuctionOrder(4, S, 99, 4, 4),
                  AuctionOrder(5, S, 100, 4, 5), AuctionOrder(6, S, 101, 6, 6)]
        # p=100: demand 15, supply 8 -> 8;  p=101: demand 10, supply 14 -> 10
        self.assertEqual(clearing_price(orders, reference=100), (101, 10))
        price, trades = uncross(orders, reference=100)
        self.assertEqual(price, 101)
        self.assertEqual(trades, [(1, 4, 4), (1, 5, 1), (2, 5, 3), (2, 6, 2)])

    def test_tie_breaks_and_no_cross(self):
        orders = [AuctionOrder(1, B, 101, 5, 1), AuctionOrder(2, S, 99, 5, 2)]
        # 99, 101 both clear 5 with zero imbalance -> closest to reference wins
        self.assertEqual(clearing_price(orders, reference=100.9)[0], 101)
        self.assertEqual(clearing_price(orders, reference=99)[0], 99)
        self.assertEqual(uncross([AuctionOrder(1, B, 98, 5, 1), AuctionOrder(2, S, 99, 5, 2)], 98),
                         (None, []))


if __name__ == "__main__":
    unittest.main()
